"""Profil 0.4b untuk sketsa dengan sembilan titik balik termasuk kedua ujung."""

from dataclasses import dataclass
from math import exp

import numpy as np

import geometry as g
from detector import Profile, intersects
from v03.core import prepare
from v04.core import Variant, select
from v04.core import detect as pilot04
from v04.fast import compare, query, turns


@dataclass(frozen=True)
class Options:
    prominence: float
    trim: bool
    metric: str
    timing: float

    def __post_init__(self):
        if (
            self.metric not in ("ED", "VD")
            or not 0 <= self.prominence < 1
            or not 0 <= self.timing <= 1
        ):
            raise ValueError("invalid options")


def swings(y, fraction):
    if not fraction:
        return turns(y)
    # Ambang relatif hanya memakai konteks yang tersedia sampai D.
    limit = (max(y) - min(y)) * fraction
    if not limit:
        return []
    a = b = 0
    direction = 0
    out = []
    for i, p in enumerate(y):
        if direction == 0:
            if p <= y[a]:
                a = i
            if p >= y[b]:
                b = i
            if y[b] - y[a] >= limit:
                direction = 1 if b > a else -1
                out.append(min(a, b))
        elif direction == 1:
            if p >= y[b]:
                b = i
            elif y[b] - p >= limit:
                out.append(b)
                a = i
                direction = -1
        elif p <= y[a]:
            a = i
        elif p - y[a] >= limit:
            out.append(a)
            b = i
            direction = 1
    return out + [len(y) - 1] if out else []


def windows(y, runs, tpl, opts, source=None):
    if len(y) != len(runs) or len(tpl[2]) != 9:
        raise ValueError("nine pivots required")
    ref = query(tpl)
    dx, dy, _ = ref[0][0]
    profile = Profile(tpl, opts.metric, 9 if opts.metric == "VD" else 5)
    context = []
    for d, run in enumerate(runs):
        if run == 1:
            context = []
        elif not d or run != runs[d - 1] + 1:
            raise ValueError("run")
        x = float(y[d])
        if not np.isfinite(x):
            raise ValueError("close")
        context.append(x)
        if len(context) > 180:
            context.pop(0)
        first = d - len(context) + 1
        if len(context) < 9 or (source is not None and intersects((first, d), source)):
            continue
        for alpha in g.DEFAULT.alpha:
            path = context
            if alpha == 0.5:
                path = [context[0]]
                for p in context[1:]:
                    path.append(0.5 * (path[-1] + p))
            idx = swings(path, opts.prominence)[-9:]
            if len(idx) != 9 or (path[idx[1]] > path[idx[0]]) != (dy > 0):
                continue
            starts = [idx[0]]
            if opts.trim:
                # Estimasi durasi awal dari sketsa, terbatas pada ruas pertama.
                a = idx[1] - max(1, round(dx / (1 - dx) * (idx[-1] - idx[1])))
                if a > idx[0] and (path[idx[1]] > path[a]) == (dy > 0):
                    starts.append(a)
            for start in starts:
                bounds = (0, *(j - start for j in idx[1:]))
                measurement = compare(ref, path[start:], bounds)
                if measurement is None:
                    continue
                trace, cost = measurement
                raw = context[start:]
                height = max(raw) - min(raw)
                if not height:
                    continue
                curve = g.curve(raw)
                pivots = g.pips(curve, profile.metric, profile.k)["points"]
                p, _ = g.alignment(profile.ref["points"], pivots)
                s, mask = g.structure(profile.attrs, g.features(pivots))
                event = {
                    "d": d,
                    "start": first + start,
                    "id": f"{d}-{first + start}-{alpha}",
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
                    prepare((event,))[0],
                    shortfall=0.0,
                    last=0.0,
                    input_start=first,
                    trimmed=start != idx[0],
                )


def run(y, runs, form, c, v, opts, source=None, template=None):
    if template is None or len(template[2]) != 9:
        return pilot04(y, runs, form, c, v, source, template)
    return select(
        windows(y, runs, template, opts, source), c, Variant(opts.timing), True
    )
