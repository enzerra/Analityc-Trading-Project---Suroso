"""Score exact day and rule identities against explicit consensus only."""

import json
from datetime import date

from recognition316.diagnose import explain
from recognition316.inputs import DAY, iso, original
from recognition316.metrics import ratio, save, score

from .ballots import panel
from .engine import KEYS, Live, historical
from .fit import load_profile
from .panels import DIR, NAMES, PRIVATE, start


def verdict(y, hit):
    if y not in (0, 1):
        return "?"
    return ("FP", "TP")[y] if hit else ("TN", "FN")[y]


def matches(k, anchors, marks):
    if k == 8:
        if not anchors or not marks or abs(anchors[-1] - marks[-1]) > 1:
            return False
        anchors, marks = anchors[:-1], marks[:-1]
    # Monotone one-to-one matching with a tolerance of one bar.
    i = j = hits = 0
    while i < len(anchors) and j < len(marks):
        if abs(anchors[i] - marks[j]) <= 1:
            hits += 1
            i += 1
            j += 1
        elif anchors[i] < marks[j]:
            i += 1
        else:
            j += 1
    return hits >= (1 if k < 6 else 2)


def ids(xs):
    return ",".join(map(str, xs))


def day_result(r, cfg):
    rows = r["rows"]
    t = rows[-1].time
    begin = start(r)
    baseline = original(rows, DAY, KEYS)
    reasons = {}

    def log(k, at, z):
        if at == t + DAY:
            reasons[k] = z

    s = Live(cfg, logger=log)
    for c in rows:
        s.push(c, asof=c.time + DAY)
    if historical(rows, cfg) != s.events:
        raise ValueError("Replay mismatch")
    current = {e.k: e for e in s.events if e.at == t + DAY and e.state == "CONFIRMED"}
    for k, rule in zip(KEYS, NAMES, strict=True):
        old = baseline.get((k, t))
        candidate = current.get(k)
        z = reasons[k]
        votes = r["votes"][k]
        truth = r["truth"][k]
        pair = (
            "RS"
            if r["fold"] != "audit"
            else "TU"
            if k >= 6
            else "PQ"
            if r["stratum"] == "check"
            else "MN"
        )
        data = {key: r[key] for key in ("fold", "stratum", "id", "day")}
        data.update(
            origin=r.get("number", ""), rule=rule, reviewers=pair, label=truth, at=iso(t + DAY)
        )
        for key, (y, points, note) in zip(("a", "b"), votes, strict=True):
            data.update({key: y, key + "_marks": ids(points), key + "_note": note})
        old_marks = []
        old_band = None
        if old:
            ev = old.evidence
            old_marks = sorted((p.date - begin).days + 1 for p in ev.pivots)
            if k == 8 and ev.breakout_date:
                old_marks.append((ev.breakout_date - begin).days + 1)
            if ev.zone:
                old_band = [ev.zone.lower, ev.zone.upper]
        refs = [(x - rows[0].time) // DAY + 1 for x in z.anchors if x < t]
        for engine, signal, marks in (("old", old, old_marks), ("new", candidate, refs)):
            hit = signal is not None
            data[engine] = int(hit)
            data[engine + "_outcome"] = verdict(truth, hit)
            data[engine + "_marks"] = ids(marks)
            data[engine + "_aligned"] = (
                int(all(matches(k, marks, v[1]) for v in votes)) if truth == 1 and hit else None
            )
        data["old_trace"] = ""
        if data["old_outcome"] in ("FP", "FN"):
            why = explain(rows, k)
            if why["accepted"] != bool(old):
                raise ValueError("Trace mismatch")
            data["old_trace"] = why["path"]
        duplicate = z.state == "CONFIRMED" and not candidate
        data.update(
            state="SUPPRESSED" if duplicate else z.state,
            reason="duplicate structure" if duplicate else z.reason,
            first_seen=iso(candidate.first_seen) if candidate else None,
            lead_bars=(candidate.at - candidate.first_seen) // DAY if candidate else None,
            anchor_age=38 - refs[-1] if candidate and refs else None,
            strength=z.score,
            radius=z.scale,
        )
        yield (
            data,
            {
                "old_band": old_band,
                "band": [z.line - z.width, z.line + z.width] if z.line is not None else None,
            },
        )


def summary(records, engine, review="label"):
    truth = {i: r[review] for i, r in enumerate(records)}
    hits = [i for i, r in enumerate(records) if r[engine]]
    blocks = {i: date.fromisoformat(r["day"]).toordinal() // 38 for i, r in enumerate(records)}
    result = score(truth, hits, clusters=blocks)
    common = sum(r["a"] == r["b"] and r["a"] >= 0 for r in records)
    aligned = sum(r[engine + "_aligned"] or 0 for r in records)
    result.update(
        total=len(records),
        unknown=len(records) - result["n"],
        excluded_detections=len(hits) - result["detected"],
        agreement=ratio(common, len(records)),
        ambiguous=sum(min(r["a"], r["b"]) == -1 for r in records),
        disagreement=sum({r["a"], r["b"]} == {0, 1} for r in records),
        pivot_both=aligned if review == "label" else None,
        aligned_rate=ratio(aligned, result["tp"]) if review == "label" else None,
    )
    for name, minimum in (("target", (0.85, 0.80, 0.82)), ("ideal", (0.95, 0.90, 0.92))):
        result[name] = int(
            all(
                (result[x] or 0) >= threshold
                for x, threshold in zip(("precision", "recall", "f1"), minimum, strict=True)
            )
        )
    return result


def metrics(rows):
    for fold in ("dev", "validation", "test", "new", "audit"):
        group = [r for r in rows if r["fold"] == fold or (fold == "new" and r["fold"] != "audit")]
        if not group:
            continue
        subsets = {"all": group}
        if fold != "audit":
            subsets.update(
                random=[r for r in group if r["stratum"] == "random"],
                enriched=[r for r in group if r["stratum"] != "random"],
            )
        else:
            for key in ("pilot", "additional", "check"):
                subsets[key] = [r for r in group if r["stratum"] == key]
        for subset, records in subsets.items():
            for rule in (*NAMES, "micro"):
                pool = records if rule == "micro" else [r for r in records if r["rule"] == rule]
                if not pool:
                    continue
                for review in ("label", "a", "b") if subset == "all" else ("label",):
                    base = summary(pool, "old", review)
                    new = summary(pool, "new", review)
                    for engine, values in (("3.1.5", base), ("stage1", new)):
                        record = {
                            "fold": fold,
                            "subset": subset,
                            "rule": rule,
                            "review": review,
                            "engine": engine,
                            **values,
                        }
                        for stat in ("tp", "fp", "fn", "precision", "recall", "f1"):
                            record["delta_" + stat] = (
                                values[stat] - base[stat]
                                if base[stat] is not None and values[stat] is not None
                                else None
                            )
                        yield record


def run():
    cfg = load_profile()
    rows = []
    visuals = []
    for r in [*panel("new", ("dev", "validation", "test")), *panel("audit", ("audit",))]:
        details = []
        for cell, extra in day_result(r, cfg):
            rows.append(cell)
            details.append(cell | extra)
        visuals.append({"bars": r["bars"], "details": details})
    if len({(r["rule"], r["day"]) for r in rows}) != 1800:
        raise ValueError("Incomplete evaluation")
    save(DIR / "decisions.csv", rows)
    save(
        DIR / "errors.csv", (r for r in rows if {r["old_outcome"], r["new_outcome"]} & {"FP", "FN"})
    )
    save(DIR / "metrics.csv", metrics(rows))
    PRIVATE.mkdir(exist_ok=True, parents=True)
    (PRIVATE / "visual.json").write_bytes(json.dumps(visuals, ensure_ascii=False).encode())
    print(len(rows), "cells")


if __name__ == "__main__":
    run()
