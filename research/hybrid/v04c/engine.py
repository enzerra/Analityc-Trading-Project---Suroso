"""Pilot 0.4c. Skala lokal kausal untuk sketsa sembilan batas ruas."""

from itertools import pairwise
from math import exp, hypot, isfinite

import geometry as g
from detector import Profile, intersects
from v03.core import prepare
from v04.complex import run as pilot_b
from v04.complex import swings
from v04.core import Variant, select
from v04.fast import compare, query, turns


def span(seq):
    return max(seq) - min(seq)


def scales(path, fraction, local=True):
    """Kembalikan paling banyak satu segmentasi tambahan per (D, alpha)."""
    full = span(path)
    if not full:
        return
    original = swings(path, fraction)[-9:]
    if len(original) == 9:
        yield "global", original, full * fraction
    if not local:
        return
    raw = turns(path)[-9:]
    if len(raw) != 9:
        return
    size = span(path[raw[0] :])
    # Batas naik ketat setiap iterasi dan hanya berasal dari rentang suffix
    # terbatas. Jangan menerima jendela yang memakai rentang terlalu kecil.
    while 0 < size < full:
        pivots = swings(path, fraction * size / full)[-9:]
        if len(pivots) != 9 or pivots == original:
            return
        required = span(path[pivots[0] :])
        if required <= size:
            yield "local", pivots, fraction * size
            return
        size = required


def ed5(raw):
    """PIP-ED fixed K=5. Hindari evaluasi residu VD yang tidak dibutuhkan."""
    low = min(raw)
    height = max(raw) - low
    if len(raw) < 5 or not height:
        raise ValueError("insufficient points")
    end = len(raw) - 1
    x = [i / end for i in range(len(raw))]
    y = [(a - low) / height for a in raw]
    chosen = [0, end]
    while len(chosen) < 5:
        best = -1.0
        pick = None
        for i, j in pairwise(chosen):
            for k in range(i + 1, j):
                score = hypot(x[k] - x[i], y[k] - y[i]) + hypot(
                    x[j] - x[k], y[j] - y[k]
                )
                if score > best:
                    best = score
                    pick = k
        chosen.append(pick)
        chosen.sort()
    return [[x[i], y[i]] for i in chosen]


def windows(y, runs, tpl, opts, source=None, local=True):
    if len(y) != len(runs) or len(tpl[2]) != 9 or opts.metric != "ED":
        raise ValueError("profile ED5, nine pivots")
    ref = query(tpl)
    dx, dy, _ = ref[0][0]
    profile = Profile(tpl, "ED", 5)
    history = []
    for d, run in enumerate(runs):
        if run == 1:
            history = []
        elif not d or runs[d - 1] + 1 != run:
            raise ValueError("run")
        value = float(y[d])
        if not isfinite(value):
            raise ValueError("invalid close")
        history.append(value)
        if len(history) > g.DEFAULT.lmax:
            history.pop(0)
        first = d - len(history) + 1
        if len(history) < 9 or (source is not None and intersects((first, d), source)):
            continue
        attributes = {}
        for alpha in g.DEFAULT.alpha:
            path = history
            if alpha == 0.5:
                path = [history[0]]
                for q in history[1:]:
                    path.append(0.5 * (path[-1] + q))
            seen = set()
            for scale, idx, limit in scales(path, opts.prominence, local):
                if (path[idx[1]] > path[idx[0]]) != (dy > 0):
                    continue
                starts = [idx[0]]
                if opts.trim:
                    cut = idx[1] - max(1, round(dx / (1 - dx) * (idx[-1] - idx[1])))
                    if cut > idx[0] and (path[idx[1]] > path[cut]) == (dy > 0):
                        starts.append(cut)
                for start in starts:
                    pivots = (start, *idx[1:])
                    if pivots in seen:
                        continue
                    seen.add(pivots)
                    measured = compare(
                        ref, path[start:], tuple(i - start for i in pivots)
                    )
                    if measured is None or not span(history[start:]):
                        continue
                    trace, cost = measured
                    if start not in attributes:
                        pip = ed5(history[start:])
                        p, _ = g.alignment(profile.ref["points"], pip)
                        s, mask = g.structure(profile.attrs, g.features(pip))
                        attributes[start] = (p, s, mask)
                    p, s, mask = attributes[start]
                    key = f"{d}-{first + start}-{alpha}" + (
                        "-local" if scale == "local" else ""
                    )
                    row = {
                        "d": d,
                        "start": first + start,
                        "id": key,
                        "alpha": alpha,
                        "cost": cost,
                        "q": exp(-cost / len(trace)),
                        "p": p,
                        "s": s,
                        "sections": trace,
                        "mask": mask,
                        "checks": {},
                    }
                    yield dict(
                        prepare((row,))[0],
                        shortfall=0.0,
                        last=0.0,
                        input_start=first,
                        trimmed=start != idx[0],
                        scale=scale,
                        bounds=tuple(i + first for i in pivots),
                        relative_limit=limit / span(path[start:]),
                    )


def detect(y, runs, form, c, v, opts, source=None, template=None, *, local=True):
    if template is None or len(template[2]) != 9:
        return pilot_b(y, runs, form, c, v, opts, source=source, template=template)
    return select(
        windows(y, runs, template, opts, source, local), c, Variant(opts.timing), True
    )
