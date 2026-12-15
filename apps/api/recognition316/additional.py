"""Post-lock diagnostics only. Never select a configuration here."""

from collections import Counter, defaultdict
from dataclasses import replace
from datetime import date

import numpy as np

from .core import WINDOWS, View, range_unit
from .diagnose import explain
from .fit import load_csv, load_profile
from .inputs import DAY, LOCAL, OUT, RULES, archive, day, gecko
from .metrics import ratio, save
from .stream import Scanner


def delta(sample):
    counts = defaultdict(lambda: [0, 0, 0, 0])
    multi = len({r["asset"] for r in sample}) > 1
    for r in sample:
        y = int(r["label"])
        if y not in (0, 1):
            continue
        key = r["asset"] if multi else date.fromisoformat(r["date"]).toordinal() // 7
        for col, engine in [(0, "baseline"), (2, "candidate")]:
            hit = int(r[engine])
            counts[key][col] += 2 * hit * y
            counts[key][col + 1] += hit + y
    result = {"blocks": len(counts), "diff": None, "low": None, "high": None, "usable": 0}
    if not counts:
        return result
    x = np.array(list(counts.values()))
    a, b, c, d = x.sum(axis=0)
    if not b or not d:
        return result
    result["diff"] = float(c / d - a / b)
    if len(counts) < 2:
        return result
    weights = np.random.default_rng(316).multinomial(len(x), np.full(len(x), 1 / len(x)), 1000)
    a, b, c, d = (weights @ x).T
    ok = (b > 0) & (d > 0)
    result["usable"] = int(ok.sum())
    if ok.sum() >= 500:
        result["low"], result["high"] = np.quantile(c[ok] / d[ok] - a[ok] / b[ok], [0.025, 0.975])
    return result


def uncertainty():
    rows = load_csv(LOCAL / "decisions.csv")
    result = []
    for source in ("T35", "T40", "T41", "SOL-38", "2026", "holdout315"):
        subset = [
            r
            for r in rows
            if r["panel"] == source
            or (
                source == "2026"
                and r["panel"] in ("v2", "holdout314", "holdout315")
                and r["date"] >= "2026-02-07"
            )
        ]
        for group in ("all", *sorted({r["group"] for r in subset})):
            result.append(
                {"panel": source, "group": group}
                | delta([r for r in subset if group == "all" or group == r["group"]])
            )
    save(OUT / "paired.csv", result)


def scales():
    rows = gecko()
    cfg = load_profile()
    stats = []
    for w in WINDOWS:
        opt = {k: replace(v, window=w) for k, v in cfg.items()}
        stream = Scanner("gecko", DAY, opt, indices=range(14))
        for c in rows:
            stream.push(c, asof=c.time + DAY)
        counts = Counter()
        for e in stream.events:
            if e.state == "CONFIRMED":
                age = (e.at - min(e.anchors)) // DAY - 1
                counts[e.k, "short" if age <= 15 else "medium" if age <= 45 else "long"] += 1
        for k, rule in enumerate(RULES[:14]):
            stats.append(
                {
                    "window": w,
                    "rule": rule,
                    **{q: counts[k, q] for q in ("short", "medium", "long")},
                }
            )
    save(OUT / "scales.csv", stats)


def summary():
    rows = load_csv(OUT / "walk.csv")
    totals = []

    def add(name, subset):
        tp, fp, fn = [sum(int(r[k]) for r in subset) for k in ("tp", "fp", "fn")]
        totals.append(
            {
                "name": name,
                "n": sum(int(r["n"]) for r in subset),
                "tp": tp,
                "fp": fp,
                "fn": fn,
                "precision": ratio(tp, tp + fp),
                "recall": ratio(tp, tp + fn),
                "f1": ratio(2 * tp, 2 * tp + fp + fn),
            }
        )

    for year in ("2023", "2024", "2025", "all"):
        for baseline in (True, False):
            add(
                year + ("/old" if baseline else "/new"),
                [
                    r
                    for r in rows
                    if (year == "all" or r["year"] == year)
                    and (r["method"] == "315/85") == baseline
                ],
            )
    grid = [
        r for r in load_csv(OUT / "ablation.csv") if r["group"] == "all" and r["rule"] in RULES[:4]
    ]
    for mode in sorted({r["method"] for r in grid}):
        add(mode, [r for r in grid if r["method"] == mode])
    save(OUT / "summary.csv", totals)


def detail(rows, k, opt):
    """Explain distances from the frozen rule. Does not affect any decision."""
    v = View(rows, -1 if k % 2 else 1)
    o, c, h, l, d = v.o, v.c, v.h, v.l, v.d
    if k in (4, 5):
        w = 0.25 * range_unit(rows, opt.volatility)
        pivots = [j for j in v.turns[0] if j >= d - opt.window]
        held = [j for j in pivots if abs(l[d] - l[j]) <= w and c[d] > l[j] + w]
        intact = [
            j for j in held if min(c[j + 1 : d]) >= l[j] - w and min(l[j + 1 : d]) >= l[j] - 2 * w
        ]
        approach = [
            j
            for j in intact
            if c[d - 1] > l[j] + w or (c[d - 1] >= l[j] - w and c[d - 2] > l[j] + w)
        ]
        return (
            f"pivots={len(pivots)} retouch_and_close={len(held)} intact={len(intact)} "
            f"approach={len(approach)} recovery_fraction={(c[d] - l[d]) / (h[d] - l[d]):.4f} "
            + "eligible_dates="
            + " ".join(day(rows[j].time) for j in approach)
        )
    if k in (14, 15):
        return f"open_margin={c[-2] - o[-1]:.4f} close_margin={c[-1] - o[-2]:.4f}"
    if k in (16, 17):
        length = h[-1] - l[-1]
        return (
            f"body={abs(o[-1] - c[-1]) / length:.4f} dominant={(min(c[-1], o[-1]) - l[-1]) / length:.4f} "
            f"other={(h[-1] - max(o[-1], c[-1])) / length:.4f}"
        )
    return ""


def pilot_audit():
    candles = archive("coinbase_SOL_USD_1d")
    positions = {day(c.time): i for i, c in enumerate(candles)}
    errors = []
    cfg = load_profile()
    for r in load_csv(OUT / "errors.csv"):
        if r["panel"] != "SOL-38":
            continue
        index = positions[r["date"]]
        trace = explain(candles[index - 37 : index + 1], RULES.index(r["rule"]))
        if int(trace["accepted"]) != int(r["baseline"]):
            raise ValueError("Pilot replay changed")
        k = RULES.index(r["rule"])
        errors.append(
            r
            | {
                "diagnostic": detail(candles[index - 37 : index + 1], k, cfg[k]),
                "trace315": trace["path"],
            }
        )
    save(OUT / "pilot-errors.csv", errors)


if __name__ == "__main__":
    pilot_audit()
    uncertainty()
    summary()
    scales()
