"""Kontrol E01-E03. Batch jendela yang berakhir di hari yang sama atau berbeda."""

import numpy as np

M = 65
BAND = 7
GRID = np.linspace(0, 1, M)


def grid(query):
    return np.interp(GRID, *query.T)


def windows(raw, starts, ends):
    idx = np.asarray(starts)[:, None]
    t = idx + (np.asarray(ends)[:, None] - idx) * GRID
    lo = t.astype(int)
    hi = np.ceil(t).astype(int)
    x = raw[lo] + (t - lo) * (raw[hi] - raw[lo])
    span = np.ptp(x, axis=1, keepdims=True)
    return (x - x.min(axis=1, keepdims=True)) / np.where(span > 0, span, 1), span[
        :, 0
    ] > 0


def warped(q, y, shape=False):
    """Biaya minimum dulu. Panjang jalur mengikuti tie diagonal, vertikal, horizontal."""
    batch = y.shape[1]
    prev = np.full((M + 1, batch), np.inf)
    plen = np.zeros((M + 1, batch), dtype=np.int16)
    prev[0] = 0
    if shape:
        q = np.pad(q, (2, 2), mode="edge")
        y = np.pad(y, ((2, 2), (0, 0)), mode="edge")
    for i in range(1, M + 1):
        curr = np.full_like(prev, np.inf)
        clen = np.zeros_like(plen)
        for j in range(max(1, i - BAND), min(i + BAND, M) + 1):
            best = prev[j - 1]
            count = plen[j - 1]
            valid = prev[j] < best
            count = np.where(valid, plen[j], count)
            best = np.minimum(best, prev[j])
            count = np.where(curr[j - 1] < best, clen[j - 1], count)
            best = np.minimum(best, curr[j - 1])
            diff = (q[i - 1] - y[j - 1]) ** 2
            if shape:
                for offset in range(1, 5):
                    diff += (q[i - 1 + offset] - y[j - 1 + offset]) ** 2
                diff /= 5
            curr[j] = best + diff
            clen[j] = count + 1
        prev, plen = curr, clen
    return np.exp(-np.sqrt(prev[M] / plen[M]))


def scores(q, segments):
    y = np.ascontiguousarray(segments.T)
    return np.column_stack(
        (
            np.exp(-np.sqrt(np.mean((q[:, None] - y) ** 2, axis=0))),
            warped(q, y),
            warped(q, y, True),
        )
    )


def exhaustive(raw, run_length, templates, limit=180, batch_size=8192):
    starts = []
    ends = []
    for i, n in enumerate(run_length):
        for size in range(5, min(n, limit) + 1):
            starts.append(i + 1 - size)
            ends.append(i)
    starts = np.array(starts, dtype=int)
    ends = np.array(ends, dtype=int)
    out = np.empty((len(templates), len(starts), 3))
    for left in range(0, len(starts), batch_size):
        sl = slice(left, left + batch_size)
        sample, valid = windows(raw, starts[sl], ends[sl])
        for t, q in enumerate(templates):
            out[t, sl] = np.where(valid[:, None], scores(grid(q), sample), -1)
    return starts, ends, out
