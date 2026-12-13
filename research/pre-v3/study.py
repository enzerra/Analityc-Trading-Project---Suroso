"""Independent, read-only study. Run under the BackSketch API venv with PYTHONPATH pointing to apps/api."""

import csv
import hashlib
import itertools
import os
import re
from pathlib import Path

import numpy as np
from app.engine.matching import dtw
from app.engine.rules import pivots


def pip_indices(v, n, allowed=None):
    # Endpoints plus maximum vertical interpolation errors, earliest tie.
    selected = [0, len(v) - 1]
    pool = set(range(1, len(v) - 1) if allowed is None else allowed)
    while len(selected) < n and pool:
        best = (-1, 0)
        for a, b in itertools.pairwise(selected):
            for i in range(a + 1, b):
                if i in pool:
                    err = abs(v[i] - (v[a] + (v[b] - v[a]) * (i - a) / (b - a)))
                    best = max(best, (err, -i))
        idx = -best[1]
        selected.append(idx)
        pool.remove(idx)
        selected.sort()
    return selected


def dc(v):
    step = (max(v[:-1]) - min(v[:-1])) / 8
    if not step:
        return []
    out = []
    hi = lo = trend = 0
    for i, x in enumerate(v[1:], 1):
        if trend >= 0 and x > v[hi]:
            hi = i
        if trend <= 0 and x < v[lo]:
            lo = i
        if trend >= 0 and v[hi] - x >= step:
            if hi:
                out.append((hi, "peak"))
            trend, lo = -1, i
        elif trend <= 0 and x - v[lo] >= step:
            if lo:
                out.append((lo, "trough"))
            trend, hi = 1, i
    return out


def confirm(v, code, method, tol):
    n = 3 if code in ("DB", "DT") else 5
    sign = 1 if code in ("DB", "IH") else -1
    if method == "DC":
        selected = dc(v)[-n:]
    elif method == "LOCAL":
        selected = pivots(v)[-n:]
    elif method == "PIP":
        lookup = dict(pivots(v))
        selected = [(i, lookup[i]) for i in pip_indices(v, n + 2, lookup)[1:-1]]
    else:
        raise ValueError(method)
    if len(selected) != n:
        return False
    if any(
        (kind == "trough") != (sign * (-1) ** j == 1)
        for j, (_, kind) in enumerate(selected)
    ):
        return False
    indices = [i for i, k in selected]
    _first, base, last = indices[0], indices[1], indices[-1]
    y = [v[i] for i in indices]
    # Keep alternating geometry even if the PIP selector skipped turns.
    if method == "PIP" and any(
        sign * (-1) ** i * (b - a) <= 0
        for i, (a, b) in enumerate(itertools.pairwise(y))
    ):
        return False
    if abs(y[0] - y[-1]) > tol * (max(y) - min(y)):
        return False
    slope = 0.0
    if n == 5:
        if any(sign * (y[2] - shoulder) >= 0 for shoulder in (y[0], y[4])):
            return False
        slope = (y[3] - y[1]) / (indices[3] - base)

    def crossed(i):
        return sign * (v[i] - (v[base] + slope * (i - base))) > 0

    return crossed(len(v) - 1) and not any(crossed(i) for i in range(last, len(v) - 1))


def save(name, items):
    with open(name, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(items[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(items)


def sketch(text):
    coords = {}
    for x, y in re.findall(r"\((-?\d+),(-?\d+)\)", text):
        coords.setdefault(int(x), []).append(-int(y))
    if len(coords) < 2:
        raise ValueError("invalid sketch")
    x = sorted(coords)
    # NumPy interp requires strictly increasing x. Repeated x is handled above.
    y = np.interp(np.linspace(x[0], x[-1], 32), x, [np.mean(coords[i]) for i in x])
    if not np.ptp(y):
        raise ValueError("flat sketch")
    return (y - y.min()) / np.ptp(y)


def rank_scores(dist):
    """Expectations under uniform tie-breaking within a gallery of eight."""
    correct = dist.diagonal(axis1=-2, axis2=-1)[..., None]
    better = (dist < correct).sum(-1)
    equal = (dist == correct).sum(-1)
    harmonic = np.r_[0, np.cumsum(1 / np.arange(1, 9))]
    return (better == 0) / equal, (harmonic[better + equal] - harmonic[better]) / equal


def qetch():
    path = Path(os.environ["QETCH_CSV"])
    assert (
        hashlib.sha256(path.read_bytes()).hexdigest()
        == "a0bb41e03dadfafbda9a2d95074750ac3b91c7dd5d94a0b624333f0239634c30"
    )
    keys = ["cwh", "fp", "hasb", "ihas", "rb", "sd", "sp", "sr"]
    with path.open(encoding="utf-8", newline="") as f:
        curves = np.array(
            [sketch(r[f"Answer.{k}-drawpts"]) for r in csv.DictReader(f) for k in keys]
        )
    assert curves.shape == (1200, 32)
    idx = np.arange(32)
    reduced = []
    for v in curves:
        take = pip_indices(v, 7)
        reduced.append(np.interp(idx, take, v[take]))
    reduced = np.asarray(reduced)
    n = len(curves) // 8
    mae = np.array([np.mean(np.abs(v - curves), axis=1) for v in curves])

    def distance(matrix):
        costs = []
        for v in matrix:
            total, steps = dtw(v, matrix)
            costs.append(total / steps)
        return np.array(costs)

    constrained = distance(curves)
    mask = ~np.eye(n, dtype=bool)
    counts = np.random.default_rng(41).multinomial(n, [1 / n] * n, size=2000)

    def sample(mat):
        m = mat.copy()
        np.fill_diagonal(m, 0)
        return ((counts @ m) * counts).sum(1) / (n * n - (counts**2).sum(1))

    report = []
    grouped = []
    for method, dist in [
        ("DTW", constrained),
        ("MAE", mae),
        ("MIX", 0.5 * (mae + constrained)),
        ("PIP7-DTW", distance(reduced)),
    ]:
        scores, recip = rank_scores(dist.reshape(n, 8, n, 8).transpose(0, 2, 1, 3))
        for j, k in enumerate(keys):
            grouped.append(
                {
                    "method": method,
                    "prompt": k,
                    "top1": scores[:, :, j][mask].mean(),
                    "MRR": recip[:, :, j][mask].mean(),
                }
            )
        top = scores.mean(2)
        if method == "DTW":
            ref = top
        delta = sample(top - ref)
        lo, hi = np.quantile(delta, [0.025, 0.975])
        report.append(
            {
                "method": method,
                "queries": n * 8 * (n - 1),
                "top1": top[mask].mean(),
                "MRR": recip[mask].mean(),
                "delta_vs_dtw": (top - ref)[mask].mean(),
                "delta_p025": lo,
                "delta_p975": hi,
            }
        )
        print(method, report[-1], flush=True)
    save("sketch.csv", report)
    save("sketch_by_task.csv", grouped)


if __name__ == "__main__":
    qetch()
