"""HS-08. Peringkat kandidat yang telah lolos timing HS-07 dan filter HS-06."""

from collections import defaultdict
from dataclasses import astuple, dataclass, replace
from itertools import pairwise
from math import fsum

from ..hs06 import detector as base
from ..hs07 import detector as prior

WEIGHTS = {
    "balanced": (20, 20, 20, 15, 10, 15),
    "shape": (35, 15, 15, 15, 10, 10),
    "stability": (20, 30, 15, 10, 5, 20),
}


@dataclass(frozen=True)
class Profile:
    recipe: str
    threshold: int


@dataclass(frozen=True)
class Quality:
    form: float
    duration: float
    clean: float
    trend: float
    breakout: float
    support: float

    def score(self, profile):
        return fsum(w * v for w, v in zip(WEIGHTS[profile.recipe], astuple(self), strict=True))


@dataclass(frozen=True)
class Proposal:
    shape: prior.Shape
    timing: str
    branches: tuple
    accepted: tuple
    components: Quality

    @property
    def anchors(self):
        return self.shape.anchors


@dataclass(frozen=True)
class Result:
    proposals: tuple
    passed: tuple
    qualified: tuple
    available: tuple
    chosen: Proposal | None


def clip(v):
    return min(1.0, max(0.0, v))


def efficiency(prices, i, j):
    length = fsum(abs(prices[k] - prices[k - 1]) for k in range(i + 1, j + 1))
    return clip(abs(prices[j] - prices[i]) / length) if length else 0.0


def quality(prices, idx, shape, zone, votes):
    a, _, c, _, e = idx
    arms = (c - a, e - c)
    path = fsum(efficiency(prices, i, j) for i, j in pairwise((*idx, len(prices) - 1))) / 5
    v = shape.swing
    return Quality(
        form=(clip(v.clarity) + clip(1 - 2 * v.skew)) / 2,
        duration=min(arms) / max(arms),
        clean=(path + clip(1 - v.retracement)) / 2,
        trend=clip(v.lead / 0.75),
        breakout=clip(shape.gaps[-1] / (2 * zone)),
        support=votes / len(base.SCALES),
    )


def expand(engine):
    """Hanya kontrol Wide. Skala mentah tidak ikut memberi suara."""
    eng, gates, geo = engine
    return eng, gates, replace(geo, span=base.WIDTH, scales=(*geo.scales, 0.0))


def prepare(bars, engine, clock, *, asof, wide=False):
    """Satu usulan per lima pivot. Simpan semua jalur filter yang mengizinkannya."""
    parent = expand(engine) if wide else engine
    gates = parent[1]
    end = 0
    for row in prior.evidence(bars, parent, asof=asof):
        rule, day, source, shapes = row
        _, _, f = next(prior.retimed([row], clock))
        if not (f.legacy or f.additions):
            continue
        gate = gates.ordinary if rule == base.HS else gates.inverse
        while bars[end].date < day:
            end += 1
        left = max(0, end + 1 - base.WIDTH)
        prices = [b.close for b in bars[left : end + 1]]
        pool = defaultdict(list)
        for v in (*f.legacy, *f.additions.values()):
            pool[v.anchors].append(v)
        confirmed = prior.confirmed(row, clock)
        group = []
        for anchors, paths in sorted(pool.items()):
            shape = shapes[anchors]
            idx = tuple(end - left - (day - t).days for t in anchors)
            votes = len(set(base.SCALES).intersection(source.levels.get(anchors, ())))
            components = quality(prices, idx, shape, clock.zone(shape.vol), votes)
            group.append(
                Proposal(
                    shape,
                    confirmed[anchors],
                    tuple(sorted(v.branch for v in paths)),
                    tuple(sorted(v.branch for v in paths if v.passes(gate))),
                    components,
                )
            )
        yield rule, day, tuple(group)


def choose(proposals, profile, locked):
    """Kunci hanya diperbarui setelah pemilihan, tanpa mengganti sinyal lama."""
    passed = tuple(v for v in proposals if v.accepted)
    scored = {v.anchors: v.components.score(profile) for v in passed}
    qualified = tuple(v for v in passed if scored[v.anchors] >= profile.threshold)
    available = tuple(v for v in qualified if v.anchors[2] not in locked)
    chosen = max(
        available, key=lambda v: (scored[v.anchors], v.shape.swing.quality, v.anchors), default=None
    )
    return Result(proposals, passed, qualified, available, chosen)


def select(rows, profile):
    locked = defaultdict(set)
    for rule, day, proposals in rows:
        decision = choose(proposals, profile, locked[rule])
        if decision.chosen:
            locked[rule].add(decision.chosen.anchors[2])
        yield rule, day, decision


def scan(bars, engine, clock, profile, *, asof, wide=False):
    rows = prepare(bars, engine, clock, asof=asof, wide=wide)
    return [(r, d, v.chosen.anchors) for r, d, v in select(rows, profile) if v.chosen]
