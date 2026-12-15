"""Run the locked three-rule experiment. Keep consecutive and enriched data separate."""

import json
from collections import Counter
from dataclasses import replace
from datetime import date

from recognition316.inputs import DAY, RULES, day, validate
from recognition316.metrics import save, score
from stage1.ballots import sha
from stage1.engine import historical
from stage1.evaluate import ids, matches, verdict
from stage1.fit import load_profile
from stage1.sensitivity import paired

from .engine import KEYS, latest
from .packet import LOCAL3, OUT, history
from .study import LOCK, locked, panel, passed, predict


def replay(rows, params):
    control = load_profile()
    hits = {}
    window = []
    for c in validate(rows, DAY, rows[-1].time + DAY):
        if window and window[-1].time + DAY != c.time:
            window.clear()
        window = (window + [c])[-38:]
        for k, z in latest(window, params, asof=c.time + DAY, control=control).items():
            if z.state != "CONFIRMED":
                continue
            if not z.anchors or max(z.anchors) > c.time:
                raise ValueError("Future reference")
            if k == 8 and not 1 <= (c.time - z.anchors[-1]) // DAY <= 7:
                raise ValueError("Retest age")
            hits[k, c.time] = z
    return hits


def compare_history(rows, params):
    found = replay(rows, params)
    cut = 32
    end = rows[-cut].time
    before = {key: v for key, v in found.items() if key[1] < end}
    changed = [
        replace(c, open=2 * c.open, high=2 * c.high, low=2 * c.low, close=2 * c.close)
        for c in rows[-cut:]
    ]
    modified = replay(rows[:-cut] + changed, params)
    if before != {key: v for key, v in modified.items() if key[1] < end}:
        raise ValueError("Prefix changed")
    old = {
        (e.k, e.at - DAY)
        for e in historical(rows, load_profile())
        if e.k in KEYS and e.state == "CONFIRMED"
    }
    report = {
        "start": day(rows[0].time),
        "end": day(rows[-1].time),
        "candles": len(rows),
        "missing": (rows[-1].time - rows[0].time) // DAY + 1 - len(rows),
        "future_bars_changed": cut,
        "prefix_mismatches": 0,
        "profile": sha(LOCK),
    }
    for k in KEYS:
        base = {d for rule, d in old if rule == k}
        current = {d for rule, d in found if rule == k}
        report[RULES[k]] = {
            "stage1": len(base),
            "focus3": len(current),
            "retained": len(base & current),
        }
    return found, old, report


def cell(r, k, opt, *, revised=None):
    t = r["rows"][-1].time
    y, a, b = r["votes"][k]
    out = {key: r[key] for key in ("day", "id", "fold", "stratum", "reviewers")}
    out.update(
        rule=RULES[k],
        label=y,
        a=a[0],
        b=b[0],
        a_marks=ids(a[1]),
        b_marks=ids(b[1]),
        a_note=r["notes"][0],
        b_note=r["notes"][1],
    )
    bands = {}
    current = predict(r, k, opt) if revised is None else revised
    for key, z in (("old", r["old"][k]), ("new", current)):
        hit = z.state == "CONFIRMED"
        anchors = [38 - (t - stamp) // DAY for stamp in z.anchors if stamp < t]
        out[key] = int(hit)
        out[key + "_outcome"] = verdict(y, hit)
        out[key + "_marks"] = ids(anchors)
        out[key + "_aligned"] = (
            int(all(matches(k, anchors, v[1]) for v in (a, b))) if y == 1 and hit else None
        )
        out[key + "_reason"] = z.reason
        bands[key] = [z.line - z.width, z.line + z.width] if z.line is not None else None
    out.update(state=current.state, reason=current.reason)
    return out, {"old_band": bands["old"], "band": bands["new"]}


def summarize(records):
    for fold in dict.fromkeys(r["fold"] for r in records):
        group = [r for r in records if r["fold"] == fold]
        subsets = {"all": group}
        if fold in ("dev", "validation", "test"):
            subsets.update(
                random=[r for r in group if r["stratum"] == "random"],
                enriched=[r for r in group if r["stratum"] != "random"],
            )
        for subset, rows in subsets.items():
            for rule in [*(RULES[k] for k in KEYS), "micro"]:
                cells = [r for r in rows if rule == "micro" or rule == r["rule"]]
                if not cells:
                    continue
                labels = {i: r["label"] for i, r in enumerate(cells)}
                blocks = {
                    i: date.fromisoformat(r["day"]).toordinal() // 38 for i, r in enumerate(cells)
                }
                lo, hi = paired(cells)
                for key, engine in (("old", "stage1"), ("new", "focus3")):
                    hits = [i for i, r in enumerate(cells) if r[key]]
                    values = score(labels, hits, clusters=blocks)
                    yield {
                        "fold": fold,
                        "subset": subset,
                        "rule": rule,
                        "engine": engine,
                        "total": len(cells),
                        "unknown": len(cells) - values["n"],
                        "excluded_detections": len(hits) - values["detected"],
                        **values,
                        "pivot_both": sum(r[key + "_aligned"] or 0 for r in cells),
                        "target": int(passed(values)) if rule != "micro" else None,
                        "paired_low": lo if key == "new" else None,
                        "paired_high": hi if key == "new" else None,
                    }


def run():
    params = locked()
    found, old, report = compare_history(history(), params)
    rows = panel({"dev", "validation", "test", "extension"}) + panel({"retune", "challenge"}, True)
    if len({r["day"] for r in rows}) != 540:
        raise ValueError("Duplicate endpoint")
    records = []
    images = []
    for r in rows:
        t = r["rows"][-1].time
        details = []
        for k in KEYS:
            decision, extra = cell(r, k, params[k])
            if (
                decision["new"] != int((k, t) in found)
                or decision["old"] != int((k, t) in old)
                or (decision["new"] and found[k, t] != predict(r, k, params[k]))
            ):
                raise ValueError("Stream mismatch")
            records.append(decision)
            details.append(decision | extra)
        images.append({"bars": r["bars"], "details": details})
    report["compared"] = len(records)
    report["stream_mismatches"] = 0
    report["labels"] = dict(Counter(r["label"] for r in records))
    save(OUT / "decisions.csv", records)
    save(OUT / "metrics.csv", summarize(records))
    save(
        OUT / "errors.csv",
        (r for r in records if {"FP", "FN"} & {r["old_outcome"], r["new_outcome"]}),
    )
    (OUT / "replay.json").write_bytes((json.dumps(report, indent=2) + "\n").encode())
    (LOCAL3 / "visual.json").write_bytes(json.dumps(images, ensure_ascii=False).encode())
    print(report)


if __name__ == "__main__":
    run()
