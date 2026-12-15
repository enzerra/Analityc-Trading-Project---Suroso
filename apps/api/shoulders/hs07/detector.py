"""HS-07. Deteksi pada prefix tertutup tanpa akses label, aset atau outcome."""

from dataclasses import dataclass
from itertools import pairwise
from statistics import median

from ..detector import retrace
from ..hs04.detector import EPS
from ..hs05.detector import Candidate, context
from ..hs06 import detector as base


@dataclass(frozen=True)
class Profile:
    band: float
    wait: int
    compensate: bool

    def zone(self, vol):
        return min(0.25, max(0.05, self.band * vol))


@dataclass(frozen=True)
class Shape:
    swing: Candidate
    scales: int
    trend: float
    vol: float
    gaps: tuple
    steps: tuple

    @property
    def anchors(self):
        return self.swing.anchors


def timing(gaps, steps, vol, cfg):
    """Hitung dari tembus mentah pertama. Keputusan lama tidak dapat diterbitkan ulang."""
    if gaps[0] > EPS or gaps[-1] <= EPS or steps[-1] <= 0:
        return None
    first = next(j for j, g in enumerate(gaps) if g > EPS)
    lag = len(gaps) - 1 - first
    if lag > cfg.wait:
        return None
    zone = cfg.zone(vol)
    for j in range(first, len(gaps)):
        if j > first and gaps[j] <= gaps[j - 1] + EPS:
            return None
        impulse = (
            j == first
            and -gaps[j - 1] >= zone
            and steps[j - 1] >= max(0.15, 1.5 * vol)
            and gaps[j] >= 0.05
        )
        if gaps[j] >= zone or impulse:
            if j != len(gaps) - 1 or steps[j - 1] <= 0:
                return None
            return "follow" if lag else "direct" if gaps[j] >= zone else "impulse"
    return None


def grade(s, gate, compensate):
    if not s.scales:
        return "no_scale"
    v = s.swing
    if v.passes(gate):
        return "core"
    weak = sum((v.lead < gate.lead, v.clarity < gate.clarity, v.skew > gate.skew))
    if (
        compensate
        and weak == 1
        and v.lead >= 0.10
        and v.clarity >= 0.30
        and v.skew <= 0.30
        and v.retracement <= 0.35
        and s.trend >= 0.35
        and s.gaps[-1] >= 0.15
        and (s.scales >= 2 or v.clarity >= 0.75)
    ):
        return "compensated"
    return "rejected"


def describe(y, idx, anchors, scales):
    a, b, c, f, e = idx
    h = y[c] - min(y[b], y[f])
    rate = (y[f] - y[b]) / (f - b)
    gaps = tuple((y[b] - y[i] + (i - b) * rate) / h for i in range(e, len(y)))
    if gaps[0] > EPS or gaps[-1] <= EPS:
        return None
    steps = tuple((y[i - 1] - y[i]) / h for i in range(e + 1, len(y)))
    vol = median(abs(y[i] - y[i - 1]) for i in range(a - 4, e + 1)) / h
    noise = max(retrace(y, i, j) for i, j in pairwise((*idx, len(y) - 1)))
    depth = min(y[a] - y[b], y[e] - y[f], y[c] - max(y[a], y[e])) / h
    q = depth - abs(y[a] - y[e]) / h - noise
    first = next(i for i, g in enumerate(gaps) if g > EPS)
    swing = Candidate("swing", q, anchors, *context(y, idx), noise, len(gaps) - 1 - first)
    return Shape(swing, scales, (y[a] - min(y[a - 5 : a])) / h, vol, gaps, steps)


def evidence(bars, parent, *, asof):
    """Pemetaan indeks hanya melangkah sampai hari yang diberikan stream HS-06."""
    eng, _, geometry = parent
    end = 0
    for r, d, frame in base.stream(bars, eng, geometry, asof=asof):
        while bars[end].date < d:
            end += 1
        if not frame.forms:
            continue
        start = max(0, end + 1 - base.WIDTH)
        sign = 1 if r == base.HS else -1
        y = [b.close * sign for b in bars[start : end + 1]]
        shapes = {}
        for dates in sorted(frame.forms):
            idx = tuple(end - start - (d - t).days for t in dates)
            s = describe(y, idx, dates, len(frame.levels.get(dates, ())))
            if s:
                shapes[dates] = s
        if not frame.anchors() <= shapes.keys():
            raise ValueError("Kandidat HS-06 tanpa tembus mentah")
        yield r, d, frame, shapes


def confirmed(row, cfg, use_timing=True):
    _, _, f, features = row
    if not use_timing:
        return {k: "original" for k in f.anchors()}
    return {k: why for k, s in features.items() if (why := timing(s.gaps, s.steps, s.vol, cfg))}


def retimed(rows, cfg):
    """Kontrol timing dengan seleksi, filter dan deduplikasi asli."""
    for row in rows:
        r, d, f, features = row
        keys = confirmed(row, cfg)
        legacy = tuple(v for v in f.legacy if v.anchors in keys)
        additions = {k: features[k].swing for k in keys if k in f.levels}
        yield r, d, base.Frame(legacy, f.forms, additions, f.levels)


def choose(options):
    return max(
        options,
        key=lambda item: (
            item[1] == "core",
            item[0].scales,
            item[0].swing.quality,
            item[0].anchors,
        ),
        default=None,
    )


def select(rows, gates, cfg, *, use_timing=True):
    seen = set()
    for row in rows:
        r, d, _, features = row
        gate = gates.ordinary if r == base.HS else gates.inverse
        options = []
        for key, why in confirmed(row, cfg, use_timing).items():
            shape = features[key]
            level = grade(shape, gate, cfg.compensate)
            if level in ("core", "compensated") and (r, key[2]) not in seen:
                options.append((shape, level, why))
        win = choose(options)
        if win:
            seen.add((r, win[0].anchors[2]))
            yield r, d, *win


def scan(bars, parent, cfg, *, asof):
    rows = evidence(bars, parent, asof=asof)
    return [(r, d, s.anchors) for r, d, s, _, _ in select(rows, parent[1], cfg)]
