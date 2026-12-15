"""Exact one-to-one scoring on explicit review cells only."""

import csv
from collections import Counter
from math import sqrt

import numpy as np


def ratio(a, b):
    return a / b if b else None


def wilson(a, n):
    # https://itl.nist.gov/div898/handbook/prc/section2/prc241.htm
    if not n:
        return None, None
    z = 1.95996398454
    p = a / n
    center = (a + z * z / 2) / (n + z * z)
    margin = z * sqrt(n * p * (1 - p) + z * z / 4) / (n + z * z)
    return max(0, center - margin), min(1, center + margin)


def score(labels, hits, *, continuous=False, clusters=None):
    known = {k: v for k, v in labels.items() if v in (0, 1)}
    seen = Counter(k for k in hits if k in known)
    tp = sum(known[k] for k in seen)
    fp = len(seen) - tp
    fn = sum(known.values()) - tp
    n = len(known)
    tn = n - tp - fp - fn
    dup = sum(seen.values()) - len(seen)
    pl, ph = wilson(tp, tp + fp)
    rl, rh = wilson(tp, tp + fn)
    fl = fh = None
    if clusters and tp + fp + fn:
        counts = {}
        for k, y in known.items():
            row = counts.setdefault(clusters[k], [0, 0])
            row[0] += 2 * (y and k in seen)
            row[1] += y + (k in seen)
        if len(counts) >= 2:
            x = np.array(list(counts.values()))
            weights = np.random.default_rng(316).multinomial(
                len(x), np.full(len(x), 1 / len(x)), 1000
            )
            a, b = (weights @ x).T
            if (b > 0).sum() >= 500:
                fl, fh = np.quantile(a[b > 0] / b[b > 0], [0.025, 0.975])
    return {
        "n": n,
        "positive": tp + fn,
        "detected": tp + fp,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
        "precision_low": pl,
        "precision_high": ph,
        "recall_low": rl,
        "recall_high": rh,
        "f1_low": fl,
        "f1_high": fh,
        "delay_bars": 0 if tp else None,
        "fp_per30": ratio(30 * fp, n) if continuous and n == len(labels) else None,
        "duplicates": dup,
        "duplicate_rate": ratio(dup, sum(seen.values())),
    }


def save(path, rows):
    rows = list(rows)
    if not rows:
        raise ValueError(f"Empty output {path.name}")
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        for r in rows:
            writer.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in r.items()})
