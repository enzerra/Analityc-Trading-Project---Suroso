"""Offline sketch-to-stock retrieval. Read only coordinate fields, emit aggregates only."""

import csv
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path

import numpy as np
from study import save, sketch

HERE = Path(__file__).resolve().parent
LOCAL = HERE.parents[1] / ".local"
METHODS = ("DTW3", "MAE", "DTW6", "ADTW", "SHAPE", "SMOOTH")
TARGETS = {
    "hasb": ("AMZN", "1999-10-01", "2000-03-31", 150),
    "ihas": ("ALK", "1998-08-01", "1998-12-31", 108),
    "cwh": ("AMZN", "1999-07-01", "1999-11-30", 95),
}
HASH = {
    "AMZN": "6498f97718cc3e91220d3e585ef276105a2fbf5466b2270669c99e8099ce8782",
    "ALK": "b42578b7b2103b6a254be7d7053a072433178dba9971b205a7951beed0d07801",
    "sketch": "a0bb41e03dadfafbda9a2d95074750ac3b91c7dd5d94a0b624333f0239634c30",
}


def elastic(q, w, band=3, penalty=0.0, local=False):
    """Replicate production tie order. Only enable changes requested by a method."""
    count, n = w.shape
    prev = np.full((n + 1, count), np.inf)
    prev[0] = 0
    steps = np.zeros_like(prev, dtype=int)
    if local:
        a = np.pad(q, 2, mode="edge")
        b = np.pad(w.T, ((2, 2), (0, 0)), mode="edge")
    for i in range(1, n + 1):
        cost = np.full_like(prev, np.inf)
        length = np.zeros_like(steps)
        for j in range(max(1, i - band), min(n, i + band) + 1):
            vertical = prev[j] + penalty < prev[j - 1]
            best = np.where(vertical, prev[j] + penalty, prev[j - 1])
            size = np.where(vertical, steps[j], steps[j - 1])
            horizontal = cost[j - 1] + penalty < best
            if local:
                diff = np.abs(a[i - 1 : i + 4, None] - b[j - 1 : j + 4]).mean(axis=0)
            else:
                diff = np.abs(q[i - 1] - w[:, j - 1])
            cost[j] = np.where(horizontal, cost[j - 1] + penalty, best) + diff
            length[j] = 1 + np.where(horizontal, length[j - 1], size)
        prev, steps = cost, length
    return prev[n] / steps[n]


def scale(x):
    span = np.ptp(x, axis=-1, keepdims=True)
    if np.any(span == 0):
        raise ValueError("Flat input")
    return (x - x.min(axis=-1, keepdims=True)) / span


def smooth(w):
    x = np.pad(w, ((0, 0), (1, 1)), mode="edge")
    return scale((x[:, :-2] + 2 * w + x[:, 2:]) / 4)


def distances(q, windows, method):
    if method == "MAE":
        return np.abs(q - windows).mean(axis=1)
    if method == "SMOOTH":
        return elastic(smooth(q[None, :])[0], smooth(windows))
    return elastic(
        q,
        windows,
        band=6 if method == "DTW6" else 3,
        penalty=0.03 if method == "ADTW" else 0.0,
        local=method == "SHAPE",
    )


def overlap(start, target, width):
    shared = max(0, width - abs(start - target))
    return shared / (2 * width - shared)


def ranking(d, width):
    keep = []
    for j in np.argsort(d, kind="stable"):
        if all(overlap(int(j), i, width) < 0.5 for i in keep):
            keep.append(int(j))
            if len(keep) == 5:
                break
    return keep


def verify(path, key):
    if sha256(path.read_bytes()).hexdigest() != HASH[key]:
        raise ValueError(f"Source mismatch: {key}")


def gallery(code, duration):
    name, first, last, days = TARGETS[code]
    path = LOCAL / "stockquery" / f"{name} Prices.csv"
    verify(path, name)
    with path.open(encoding="utf-8") as f:
        rows = sorted(
            (date.fromisoformat(r["Date"]), float(r["Adj Close"]))
            for r in csv.DictReader(f)
        )
    assert len({d for d, _ in rows}) == len(rows)
    left, right = date.fromisoformat(first), date.fromisoformat(last)
    if duration == "center":
        left += timedelta(days=((right - left).days + 1 - days) // 2)
        right = left + timedelta(days=days - 1)
    positions = [i for i, (d, _) in enumerate(rows) if left <= d <= right]
    width = len(positions)
    raw = np.lib.stride_tricks.sliding_window_view(
        np.array([p for _, p in rows]), width
    )
    windows = scale(
        np.array(
            [np.interp(np.linspace(0, width - 1, 32), np.arange(width), r) for r in raw]
        )
    )
    return windows, positions[0], width


def measure(qs, code, duration):
    windows, start, width = gallery(code, duration)
    print(code, duration, len(windows), width, flush=True)
    rows, scores = [], {}
    for method in METHODS:
        values = []
        for q in qs:
            dist = distances(q, windows, method)
            ix = ranking(dist, width)
            iou = [overlap(j, start, width) for j in ix]
            values.append(
                (
                    iou[0] >= 0.5,
                    max(iou) >= 0.5,
                    iou[0] >= 0.7,
                    max(iou) >= 0.7,
                    100 * (1 - dist[ix[0]]) >= 85,
                )
            )
        a, b, c, d, e = np.array(values).T
        rows.append(
            {
                "duration": duration,
                "target": code,
                "model": method,
                "width": width,
                "windows": len(windows),
                "n": len(a),
                "hit1": a.sum(),
                "hit5": b.sum(),
                "strict1": c.sum(),
                "strict5": d.sum(),
                "above85": e.sum() if method == "DTW3" else "",
                "miss1_above85": (e & ~a).sum() if method == "DTW3" else "",
            }
        )
        scores[method] = np.column_stack((a, b, c, d)).astype(float)
    return rows, scores


def main():
    path = LOCAL / "Batch_2634095_batch_results.csv"
    verify(path, "sketch")
    with path.open(encoding="utf-8", newline="") as f:
        samples = [
            [sketch(row[f"Answer.{code}-drawpts"]) for code in TARGETS]
            for row in csv.DictReader(f)
        ]
    assert np.shape(samples) == (150, 3, 32)
    ix = np.random.default_rng(141).integers(0, 150, (5000, 150))
    results, summary = [], []
    for duration in ("months", "center"):
        groups = []
        for code, queries in zip(TARGETS, zip(*samples), strict=True):
            rows, scores = measure(queries, code, duration)
            groups.append(scores)
            results.extend(rows)
        average = {m: np.mean([g[m] for g in groups], axis=0) for m in METHODS}
        for m, s in average.items():
            delta = s[:, 1] - average["DTW3"][:, 1]
            low, high = np.quantile(delta[ix].mean(axis=1), [0.025, 0.975])
            summary.append(
                {
                    "duration": duration,
                    "model": m,
                    "hit1": s[:, 0].mean(),
                    "hit5": s[:, 1].mean(),
                    "strict1": s[:, 2].mean(),
                    "strict5": s[:, 3].mean(),
                    "delta5": delta.mean(),
                    "lo": low,
                    "hi": high,
                }
            )
    save(HERE / "retrieval_by_target.csv", results)
    save(HERE / "retrieval.csv", summary)


if __name__ == "__main__":
    main()
