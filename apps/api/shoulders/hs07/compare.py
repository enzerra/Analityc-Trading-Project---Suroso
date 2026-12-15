"""Evaluasi per jenis pada D persis. Data arah tidak diperlukan."""

from collections import defaultdict
from datetime import timedelta

from ..hs06 import detector as base
from ..study import scores
from .detector import confirmed, evidence, grade, retimed, scan, select
from .panel import SOURCE, read

MODELS = ("HS-06", "timing", "filter", "HS-07")


def methods(engine, cfg):
    eng, gates, geometry = engine
    return {
        "HS-06": lambda x: base.scan(x, eng, gates, geometry, asof=x[-1].close_at),
        "HS-07": lambda x: scan(x, engine, cfg, asof=x[-1].close_at),
    }


def index(events):
    idx = {(r, d): p for r, d, p in events}
    if len(idx) != len(events) or len({(r, p[2]) for r, _, p in events}) != len(events):
        raise ValueError("Sinyal berulang")
    return idx


def replay(x, engine, cfg, methods):
    rows = list(evidence(x, engine, asof=x[-1].close_at))
    gates = engine[1]
    runs = {m: index(fn(x)) for m, fn in methods.items()}
    control = {
        (r, d): v.anchors for r, d, v in base.select(((r, d, f) for r, d, f, _ in rows), gates)
    }
    chosen = {(r, d): (s, t, w) for r, d, s, t, w in select(rows, gates, cfg)}
    if control != runs["HS-06"] or {k: v[0].anchors for k, v in chosen.items()} != runs["HS-07"]:
        raise ValueError("Jalur diagnosis berbeda dari detector")
    runs["timing"] = index(
        [(r, d, v.anchors) for r, d, v in base.select(retimed(rows, cfg), gates)]
    )
    runs["filter"] = index(
        [(r, d, s.anchors) for r, d, s, _, _ in select(rows, gates, cfg, use_timing=False)]
    )
    return runs, chosen, {(r, d): row for row in rows for r, d, _, _ in [row]}


def text_pivots(p):
    return " ".join(map(str, p))


def record(meta, r, y, x, result, engine, cfg, trace):
    panel, key, asset, group = meta
    runs, chosen, by_day = result
    d = x[-1].date
    ids = {
        "panel": panel,
        "case": key,
        "asset": asset,
        "group": group,
        "rule": r,
        "D": str(d),
        "label": y,
    }
    old = runs["HS-06"]
    current = runs["HS-07"]
    anchor = current.get((r, d))
    row = by_day.get((r, d))
    old_count = new_count = n_pass = 0
    if row:
        _, _, f, features = row
        old_count = len(f.anchors())
        timed = confirmed(row, cfg)
        new_count = len(timed)
        gate = engine[1].ordinary if r == base.HS else engine[1].inverse
        for p, s in features.items():
            stage = grade(s, gate, cfg.compensate)
            n_pass += int(p in timed and stage in ("core", "compensated"))
            v = s.swing
            trace.append(
                ids
                | {
                    "pivots": text_pivots(p),
                    "scales": s.scales,
                    "cross": str(d - timedelta(days=v.lag)),
                    "lag": v.lag,
                    "zone": cfg.zone(s.vol),
                    "gap": s.gaps[-1],
                    "lead": v.lead,
                    "clarity": v.clarity,
                    "skew": v.skew,
                    "noise": v.retracement,
                    "original": int(p in f.anchors()),
                    "timing": timed.get(p),
                    "filter": stage,
                    "earlier_head": next(
                        (
                            str(t)
                            for (typ, t), q in current.items()
                            if typ == r and t < d and q[2] == p[2]
                        ),
                        None,
                    ),
                    "chosen": int(p == anchor),
                }
            )
    old_lag = by_day[r, d][3][old[r, d]].swing.lag if (r, d) in old else None
    shape, level, why = chosen.get((r, d), (None, None, None))
    lag = shape.swing.lag if shape else None
    if anchor:
        outcome = "detected"
    elif not new_count:
        outcome = "timing" if row and row[3] else "no_break"
    else:
        outcome = "head_lock" if n_pass else "filter"

    def earlier(run):
        t = max((day for typ, day in run if typ == r and day < d), default=None)
        return str(t) if t else None

    return (
        ids
        | {m: int((r, d) in runs[m]) for m in MODELS}
        | {
            "n06": old_count,
            "n07": new_count,
            "n_pass": n_pass,
            "stage": outcome,
            "HS-06_pivots": text_pivots(old.get((r, d), ())),
            "HS-07_pivots": text_pivots(anchor or ()),
            "lag06": old_lag,
            "lag07": lag,
            "first_break07": str(d - timedelta(days=lag)) if anchor else None,
            "timing07": why,
            "filter07": level,
            "prior06": earlier(old),
            "prior07": earlier(current),
            "same_pivots_earlier06": next(
                (str(t) for (typ, t), p in old.items() if t < d and typ == r and p == anchor), None
            ),
        }
    )


def verify(records):
    archive = {
        (v["case"], v["rule"]): v for v in read(SOURCE) if v["panel"] in ("dev", "v2-test", "314")
    }
    used = set()
    for v in records:
        if v["panel"] == "stress":
            continue
        key = v["case"], v["rule"]
        if key in used:
            raise ValueError("Grafik ganda")
        used.add(key)
        a = archive[key]
        if any(
            str(v[k]) != a[k]
            for k in ("asset", "group", "D", "label", "HS-06", "HS-06_pivots", "n06")
        ):
            raise ValueError("Arsip HS-06 berbeda")
    if len(used) != 2 * (88 + 59):
        raise ValueError("Panel berubah")
    return len(used)


def aggregate(records):
    groups = defaultdict(list)
    for v in records:
        groups[v["panel"], v["rule"]].append(v)
    for (panel, rule), group in groups.items():
        for m in MODELS:
            known = [v for v in group if v["label"] >= 0]
            stats = scores([(v["label"], v[m]) for v in known])
            tp0 = late = None
            if m in ("HS-06", "HS-07"):
                lags = [v["lag" + m[-2:]] for v in known if v[m] and v["label"]]
                tp0 = lags.count(0)
                late = len(lags) - tp0
            yield {
                "panel": panel,
                "rule": rule,
                "model": m,
                "n": len(known),
                "unknown": len(group) - len(known),
                "tp_first_break": tp0,
                "tp_follow_up": late,
                **stats,
            }
