"""Diagnostik setelah penguncian. Tidak digunakan untuk memilih konfigurasi."""

import csv
import json
from collections import defaultdict
from itertools import combinations, pairwise
from statistics import median

import numpy as np

from ..detector import retrace
from ..study import digest
from .calibrate import locked, save
from .compare import observations
from .detector import RULES, proposals, select
from .panels import OUT, base

SEED = 31503
REPEATS = 5000


def paired(block, old):
    by_asset = defaultdict(lambda: np.zeros(4, dtype=int))
    for row in block:
        y = int(row["label"])
        for i, m in enumerate((old, "HS-03")):
            z = int(row[m])
            by_asset[row["asset"]][2 * i : 2 * i + 2] += (2 * y * z, y + z)
    x = np.stack([by_asset[a] for a in sorted(by_asset)])
    weights = np.random.default_rng(SEED).multinomial(len(x), np.full(len(x), 1 / len(x)), REPEATS)
    a, b, c, d = (weights @ x).T
    valid = (b > 0) & (d > 0)
    lo, hi = np.quantile(c[valid] / d[valid] - a[valid] / b[valid], [0.025, 0.975])
    a, b, c, d = x.sum(axis=0)
    return {
        "rule": block[0]["rule"],
        "old": old,
        "assets": len(x),
        "seed": SEED,
        "repeats": REPEATS,
        "valid": int(valid.sum()),
        "f1_delta": c / d - a / b,
        "low": lo,
        "high": hi,
    }


def geometry(y):
    """Pemeriksaan perlu tanpa filter kualitas, hanya untuk diagnosis FN."""
    d = len(y) - 1
    if y[d] >= y[d - 1]:
        return "last_step"
    peaks = [i for i in range(5, d) if y[i - 1] <= y[i] > y[i + 1]]
    stage = "pivots"
    for a, c, e in combinations(peaks, 3):
        if y[c] <= max(y[a], y[e]) or max(y[e + 1 :]) > y[e]:
            continue
        b = min(range(a + 1, c), key=y.__getitem__)
        f = min(range(c + 1, e), key=y.__getitem__)
        if min(y[a] - y[b], y[e] - y[f]) <= 0:
            continue
        stage = "first_cross"
        h = y[c] - min(y[b], y[f])
        slope = (y[f] - y[b]) / (f - b)
        gaps = [(y[b] - y[i] + slope * (i - b)) / h for i in range(e, d + 1)]
        if max(gaps[:-1]) <= 1e-10 and gaps[-1] > 1e-10:
            return "other_filters"
    return stage


def features(x, y, pivots):
    """Bandingkan pivot model yang memicu sinyal saat keputusan berbeda."""
    days = [str(b.date) for b in x]
    a, b, c, f, e = (days.index(d) for d in pivots.split())
    h = y[c] - min(y[b], y[f])
    left = (y[a] - y[b]) / (y[c] - y[b])
    right = (y[e] - y[f]) / (y[c] - y[f])
    return {
        "tilt": abs(y[b] - y[f]) / h,
        "asymmetry": abs(y[a] - y[e]) / h,
        "depth": min(left, right, 1 - left, 1 - right),
        "trend": (y[a] - median(y[a - 5 : a])) / h,
        "noise": max(
            retrace(y, i, j) * abs(y[i] - y[j]) / h
            for i, j in pairwise((a, b, c, f, e, len(y) - 1))
        ),
        "duration": (len(y) - 1 - e) / (e - c),
    }


def diagnose(data):
    cfg = locked()
    lookup = {(r["panel"], r["case"], r["rule"]): r for r in data}
    for panel, key, group, asset, x, labels in observations():
        if panel == "dev":
            continue
        candidates = list(proposals(x, asof=x[-1].close_at))
        events = list(select(candidates, cfg))
        for r, label in labels.items():
            if label < 0:
                continue
            row = lookup[panel, key, r]
            at = x[-1].date
            live = [v for t, d, _, v in candidates if t == r and d == at]
            accepted = [v for v in live if v.accepts(cfg)]
            hit = any(t == r and d == at for t, d, _ in events)
            if int(row["HS-03"]) != hit:
                raise ValueError("Prediksi berubah")
            if not hit and not label and row["HS-02"] == "0":
                continue
            if hit:
                stage = "TP" if label else "FP"
            elif not live:
                stage = "no_proposal"
            elif not accepted:
                stage = "profile"
            else:
                stage = "locked_head"
            prev = [(at - d).days for t, d, _ in events if t == r and d < at]
            y = [b.close if r == RULES[0] else -b.close for b in x]
            source = "HS-03" if hit else "HS-02" if row["HS-02"] == "1" else None
            detail = (
                features(x, y, row[source + "_pivots"])
                if source
                else dict.fromkeys(("tilt", "asymmetry", "depth", "trend", "noise", "duration"))
            )
            yield {
                k: row[k]
                for k in (
                    "panel",
                    "case",
                    "group",
                    "asset",
                    "D",
                    "rule",
                    "label",
                    "3.1.5",
                    "HS-02",
                    "HS-03",
                )
            } | {
                "stage": stage,
                "no_proposal_detail": geometry(y) if stage == "no_proposal" else None,
                "pivot_source": source,
                **detail,
                "proposals": len(live),
                "accepted": len(accepted),
                "closest_prior_days": min(prev, default=None),
                "over_tilt": sum(v.tilt > cfg.tilt and not v.strong for v in live),
                "over_asymmetry": sum(v.asymmetry > cfg.asymmetry for v in live),
                "over_noise": sum(v.noise > cfg.noise for v in live),
            }


def main():
    file = OUT / "decisions.csv"
    if (
        digest(file)
        != json.loads((OUT / "proof.json").read_bytes())["outputs"][
            file.relative_to(base.ROOT).as_posix()
        ]
    ):
        raise ValueError("Keputusan berubah")
    with file.open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    deltas = []
    for r in RULES:
        block = [
            z
            for z in rows
            if z["rule"] == r and z["panel"] in ("v2-test", "314") and z["label"] != "-1"
        ]
        for m in ("3.1.5", "HS-02"):
            deltas.append(paired(block, m))
    save("paired", deltas)
    save("diagnosis", list(diagnose(rows)))


if __name__ == "__main__":
    main()
