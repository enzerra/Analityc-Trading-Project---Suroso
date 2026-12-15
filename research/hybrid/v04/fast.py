"""Jalur CPU untuk Qetch-inspired. Geometri dan kandidat diverifikasi terhadap v03."""

from functools import lru_cache
from itertools import pairwise
from math import exp, isfinite, log

import numpy as np

import geometry as g
from detector import Profile, intersects


@lru_cache(maxsize=180)
def grid(width):
    # Semua panjang berupa bilangan bulat. 17 sampel memberi langkah biner eksak.
    return tuple(divmod(j * width, 16) for j in range(17))


def turns(y):
    indices = [0]
    prev = 0
    for i in range(1, len(y)):
        if y[i] == y[i - 1]:
            continue
        sign = 1 if y[i] > y[i - 1] else -1
        if prev and sign != prev:
            indices.append(i - 1)
        prev = sign
    if prev:
        indices.append(len(y) - 1)
    return indices if prev else []


def query(tpl):
    _, points, idx = tpl
    u, z = points.T
    sections = []
    for a, b in pairwise(idx):
        samples = np.interp(np.linspace(u[a], u[b], 17), u, z) - z[a]
        sections.append((float(u[b] - u[a]), float(z[b] - z[a]), samples.tolist()))
    return sections, float(np.ptp(z))


def compare(reference, y, idx):
    segments, span = reference
    height = max(y) - min(y)
    gy = height / span
    if not height:
        return None
    trace = []
    for (dx, dy, samples), (a, b) in zip(segments, pairwise(idx), strict=True):
        rise = y[b] - y[a]
        if not rise or not dy:
            return None
        rx = (b - a) / ((len(y) - 1) * dx)
        ry = abs(rise) / (gy * abs(dy))
        factor = gy * ry
        error = 0.0
        for (j, rem), expected in zip(grid(b - a), samples, strict=True):
            v = y[a + j]
            if rem:
                v += (y[a + j + 1] - v) * (rem / 16)
            error += abs(expected * factor - (v - y[a]))
        trace.append((rx, ry, log(rx) ** 2 + log(ry) ** 2, error / (17 * height)))
    cost = sum(t[2] + t[3] for t in trace)
    if not isfinite(cost):
        raise ValueError("invalid cost")
    return trace, cost


def candidates(values, runs, tpl, source=None):
    if (
        len(values) != len(runs)
        or g.DEFAULT.samples != 17
        or g.DEFAULT.sign_limit != 0.5
    ):
        raise ValueError("unsupported profile")
    profile = Profile(tpl, "ED", 5)
    ref = query(tpl)
    size = len(ref[0]) + 1
    history = []
    for d, run in enumerate(runs):
        if run == 1:
            history = []
        elif not d or run != runs[d - 1] + 1:
            raise ValueError("invalid run")
        val = float(values[d])
        if not isfinite(val):
            raise ValueError("invalid close")
        history.append(val)
        if len(history) > g.DEFAULT.lmax:
            history.pop(0)
        if len(history) < max(size, g.DEFAULT.lmin):
            continue
        for alpha in g.DEFAULT.alpha:
            if alpha == 1:
                y = history
            else:
                y = [history[0]]
                for v in history[1:]:
                    y.append(v * alpha + (1 - alpha) * y[-1])
            indices = turns(y)[-size:]
            if len(indices) != size:
                continue
            start = indices[0]
            n = len(y) - start
            if n < g.DEFAULT.lmin:
                continue
            # Kedua urutan berganti tanda di setiap ruas. Cukup bandingkan arah pertama.
            if (y[indices[1]] > y[start]) != (ref[0][0][1] > 0):
                continue
            first = d - n + 1
            context = first if alpha == 1 else d - len(history) + 1
            if source is not None and intersects((context, d), source):
                continue
            idx = tuple(i - start for i in indices)
            result = compare(ref, y[start:], idx)
            if result is None:
                continue
            trace, cost = result
            raw = history[start:]
            low = min(raw)
            height = max(raw) - low
            if not height:
                continue
            pts = np.array(
                [(j / (n - 1), (v - low) / height) for j, v in enumerate(raw)]
            )
            pivots = g.pips(pts, "ED", 5)["points"]
            p, _ = g.alignment(profile.ref["points"], pivots)
            s, mask = g.structure(profile.attrs, g.features(pivots))
            yield {
                "d": d,
                "start": first,
                "input_start": context,
                "id": f"{d}-{first}-{alpha}",
                "alpha": alpha,
                "cost": cost,
                "q": exp(-cost / len(trace)),
                "p": p,
                "s": s,
                "sections": trace,
                "mask": mask,
                "checks": {},
                "pivots": pivots,
            }
