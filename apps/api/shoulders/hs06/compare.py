"""Replay HS-06 dan ablation pada tanggal yang sama. Tanpa tuning ulang."""

import csv
import json
from collections import defaultdict
from dataclasses import replace

from .. import replay
from ..calibrate import EXTRA, additional
from ..hs03.compare import observations, predict
from ..hs05.detector import scan as original
from ..hs05.detector import select as select05
from ..study import scores
from ..synthetic import STRESS, bars, cases
from .calibrate import OUT, locked, previous
from .detector import RULES, Frame, day_options, scan, select, stream

MODELS = ("HS-05", "HS-06")
STAGES = ("form", "candidate05", "candidate06")
PRIMARY = ("v2-test", "314")


def methods():
    engines, gates, cfg = locked()
    models = {
        "HS-05": lambda x: original(x, engines, gates, asof=x[-1].close_at),
        "HS-06": lambda x: scan(x, engines, gates, cfg, asof=x[-1].close_at),
    }
    return engines, gates, cfg, models


def inspect(x, engines, gates, cfg, models):
    runs = predict(x, models)
    events = list(stream(x, engines, cfg, asof=x[-1].close_at, both=True))
    sources = {(r, d): f for r, d, f in events}
    ctrl = {
        (r, d): v.anchors for r, d, v in select05(((r, d, f.legacy) for r, d, f in events), gates)
    }
    hits = {(r, d): v for r, d, v in select(events, gates)}
    if ctrl != runs["HS-05"] or {key: v.anchors for key, v in hits.items()} != runs["HS-06"]:
        raise ValueError("Jalur diagnosis dan detector berbeda")
    return runs, sources, hits


def explain(v, gate):
    if v is None:
        return {}
    flags = [k for k in ("lead", "clarity") if getattr(v, k) < getattr(gate, k)]
    if v.skew > gate.skew:
        flags.append("skew")
    if v.branch != "inverse" and v.retracement > gate.retracement:
        flags.append("retracement")
    if v.passes(gate) != (not flags):
        raise ValueError("Diagnostik dan filter berbeda")
    return {
        "rejected_by": " ".join(flags),
        "lead": v.lead,
        "clarity": v.clarity,
        "skew": v.skew,
        "retracement": v.retracement if v.branch != "inverse" else None,
    }


def record(meta, r, d, y, result, trace, gates=None):
    panel, k, group, a = meta
    runs, src, hits = result
    row = replay.row(panel, k, group, r, d, y, runs)
    row["asset"] = a
    for m in MODELS:
        row[m + "_pivots"] = " ".join(map(str, runs[m].get((r, d), ())))
    f = src.get((r, d), Frame((), set(), {}, {}))
    chosen = hits.get((r, d))
    legacy = {v.anchors for v in f.legacy}
    pool = f.anchors()
    if panel in PRIMARY:
        gate = gates.ordinary if r == RULES[0] else gates.inverse
        prior = {
            v.anchors: day
            for (rule, day), frame in src.items()
            if rule == r and day < d
            for v in frame.legacy
        }
        for piv in sorted(f.forms):
            opt = f.additions.get(piv) or next((v for v in f.legacy if v.anchors == piv), None)
            context = explain(opt, gate)
            trace.append(
                {
                    "panel": panel,
                    "case": k,
                    "asset": a,
                    "rule": r,
                    "D": str(d),
                    "label": y,
                    "pivots": " ".join(map(str, piv)),
                    "legacy": int(piv in legacy),
                    "scales": " ".join(map(str, sorted(f.levels.get(piv, ())))),
                    "swing_confirmed": int(piv in f.additions),
                    "candidate06": int(piv in pool),
                    "chosen": int(bool(chosen and chosen.anchors == piv)),
                    "prior_candidate05": prior.get(piv),
                    "prior_signal05": next(
                        (
                            day
                            for (rule, day), anchors in runs["HS-05"].items()
                            if rule == r and day < d and anchors == piv
                        ),
                        None,
                    ),
                    "branch_inspected": opt.branch if opt else None,
                    **{
                        key: context.get(key)
                        for key in ("rejected_by", "lead", "clarity", "skew", "retracement")
                    },
                }
            )
    return row | {
        "form": int(bool(f.forms)),
        "candidate05": int(bool(legacy)),
        "candidate06": int(bool(pool)),
        "n_forms": len(f.forms),
        "n05": len(legacy),
        "n06": len(pool),
        "new": len(pool - legacy),
        "branch": chosen.branch if chosen else None,
        "lag": chosen.lag if chosen else None,
    }


def variants(x, engines, cfg, labels, ab):
    for name, profile in [
        ("full", cfg),
        ("raw", replace(cfg, scales=(0.0,))),
        ("adjacent", replace(cfg, span=1)),
        ("one_valley", replace(cfg, tolerance=0.0)),
        *((f"scale_{s}", replace(cfg, scales=(s,))) for s in cfg.scales),
    ]:
        for r, f in day_options(x, engines, profile, both=True):
            if labels[r] >= 0:
                ab[name, r].append(
                    (labels[r], int(bool(f.forms)), len(f.anchors()), len(f.additions))
                )


def ablation(ab):
    for (name, r), values in ab.items():
        s = scores([(y, int(n > 0)) for y, _, n, _ in values])
        del s["meets"]
        yield {
            "variant": name,
            "rule": r,
            "forms_tp": sum(y * f for y, f, _, _ in values),
            "forms_fp": sum((1 - y) * f for y, f, _, _ in values),
            "unique": sum(n for _, _, n, _ in values),
            "swing": sum(n for *_, n in values),
            "swing_tp": sum(y for y, _, _, n in values if n),
            "swing_fp": sum(1 - y for y, _, _, n in values if n),
            **s,
        }


def decisions(x, labels, engines, gates, cfg, models, trace, ab):
    used = set()
    for panel, key, group, a, part, known in observations():
        dates = {(a, b.date) for b in part}
        if len(dates) != 38 or dates & used or (part[-1].date - part[0].date).days != 37:
            raise ValueError("Gap atau overlap")
        used.update(dates)
        result = inspect(part, engines, gates, cfg, models)
        if panel in PRIMARY:
            variants(part, engines, cfg, known, ab)
        for r, y in known.items():
            yield record((panel, key, group, a), r, part[-1].date, y, result, trace, gates)
    for part in ([b for b in x if b.date.year < 2025], [b for b in x if b.date.year == 2025]):
        result = inspect(part, engines, gates, cfg, models)
        for r in RULES:
            for b in part:
                d = str(b.date)
                y = 1 if d in labels[r]["positive"] else 0 if d in labels[r]["negative"] else -1
                yield record(("T35", "SOL", "selected", "SOL"), r, b.date, y, result, trace)
    for panel, gen in (("stress", cases(STRESS)), ("extra", additional(EXTRA))):
        for r, group, i, y, values in gen:
            sample = bars(values)
            result = inspect(sample, engines, gates, cfg, models)
            yield record(
                (panel, f"{r}-{group}-{i}", group, ""), r, sample[-1].date, y, result, trace
            )


def key_of(v):
    return v["panel"], str(v["case"]), v["rule"], v["D"]


def read(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def verify(rows):
    def extract(source):
        values = {}
        for v in source:
            if v["panel"] == "T35" and int(v["label"]) < 0 and not int(v["HS-05"]):
                continue
            key = key_of(v)
            if key in values:
                raise ValueError("Kunci ganda")
            values[key] = (
                int(v["label"]),
                v["asset"],
                v["group"],
                int(v["HS-05"]),
                v["HS-05_pivots"],
            )
        return values

    old = extract(read(previous.OUT / "decisions.csv"))
    if extract(rows) != old:
        raise ValueError("Perubahan label atau deteksi baseline")
    known = {
        key_of(v): int(int(v["pre_gate"]) > 0)
        for v in read(previous.OUT / "coverage.csv")
        if v["panel"] in PRIMARY
    }
    now = {
        key_of(v): int(v["candidate05"])
        for v in rows
        if v["panel"] in PRIMARY and int(v["label"]) == 1
    }
    if known != now:
        raise ValueError("Perubahan cakupan kandidat sebelumnya")
    return len(old)


def recovery(rows):
    missed = {
        key_of(v): v
        for v in rows
        if v["panel"] in PRIMARY and v["label"] == 1 and not v["candidate05"]
    }
    audit = read(OUT / "audit.csv")
    if set(missed) != {key_of(v) for v in audit}:
        raise ValueError("Daftar audit tidak sama")
    for v in audit:
        row = missed[key_of(v)]
        yield {k: v[k] for k in ("case", "asset", "rule", "D", "stage", "prior_proposal_days")} | {
            k: row[k] for k in ("n_forms", "n06", "HS-06", "branch")
        }


def aggregate(rows):
    dev = set(json.loads(previous.LOCK.read_bytes())["assets"])
    blocks = defaultdict(list)
    for v in rows:
        panels = [v["panel"]]
        if v["panel"] in PRIMARY:
            panels.extend(["comparison", "seen" if v["asset"] in dev else "outside"])
        for panel in panels:
            for group in ("all", v["group"]):
                blocks[panel, group, v["rule"]].append(v)
    for (panel, group, r), items in blocks.items():
        for m in STAGES + MODELS:
            known = [(v["label"], v[m]) for v in items if v["label"] >= 0]
            s = scores(known)
            if m not in MODELS:
                del s["meets"]
            cnt = {"candidate05": "n05", "candidate06": "n06", "form": "n_forms"}.get(m, m)
            yield {
                "panel": panel,
                "group": group,
                "rule": r,
                "model": m,
                "assets": len({v["asset"] for v in items if v["asset"]}),
                "n": len(known),
                "unknown_rows": len(items) - len(known),
                "unknown_hits": sum(v[m] for v in items if v["label"] < 0),
                "instances": sum(v[cnt] for v in items if v["label"] >= 0),
                "negative_instances": sum(v[cnt] for v in items if v["label"] == 0),
                "meets": s.pop("meets", None),
                "target95": (
                    s["recall"] >= 0.95
                    if m in ("candidate05", "candidate06") and s["recall"] is not None
                    else None
                ),
                **s,
            }
