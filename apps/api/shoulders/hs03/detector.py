"""HS-03. Nilai struktur pada prefix sebelum mengunci satu sinyal per kepala."""

from dataclasses import dataclass
from datetime import UTC, datetime, time
from itertools import combinations, pairwise
from math import isfinite
from statistics import median

from ..detector import DAY, RULES, WIDTH, retrace


@dataclass(frozen=True)
class Profile:
    asymmetry: float
    tilt: float
    noise: float
    duration: float


@dataclass(frozen=True)
class Shape:
    anchors: tuple[int, ...]
    asymmetry: float
    tilt: float
    noise: float
    duration: float
    quality: float
    strong: bool

    def accepts(self, cfg):
        return (
            self.asymmetry <= cfg.asymmetry
            and (self.strong or self.tilt <= cfg.tilt)
            and self.noise <= cfg.noise
            and self.duration <= cfg.duration
        )


def shapes(y):
    """Close sudah dicerminkan. Tidak memakai hari, aset, label atau outcome."""
    d = len(y) - 1
    if d < 10 or y[d] >= y[d - 1]:
        return
    peaks = [i for i in range(5, d) if y[i - 1] <= y[i] > y[i + 1]]
    for a, c, e in combinations(peaks, 3):
        if y[c] <= max(y[a], y[e]) or max(y[e + 1 :]) > y[e]:
            continue
        if max(c - a, e - c) > 4 * min(c - a, e - c) or 2 * (d - e) > 3 * (e - c):
            continue
        b = min(range(a + 1, c), key=y.__getitem__)
        f = min(range(c + 1, e), key=y.__getitem__)
        h = y[c] - min(y[b], y[f])
        # Datar di sisi yang berlawanan tidak membentuk bahu.
        if min(y[a] - y[b], y[e] - y[f]) <= 0:
            continue
        tilt = abs(y[b] - y[f]) / h
        asym = abs(y[a] - y[e]) / h
        if tilt > 0.45 or asym > 0.25:
            continue
        lft = (y[a] - y[b]) / (y[c] - y[b])
        rgt = (y[e] - y[f]) / (y[c] - y[f])
        depth = min(lft, rgt, 1 - lft, 1 - rgt)
        if depth < 0.10 or (depth < 0.20 and asym > 0.15):
            continue
        prior = y[a - 5 : a]
        trend = (y[a] - median(prior)) / h
        if trend <= 0 or y[a] - min(prior) < 0.35 * h:
            continue
        # Cegah tren berlawanan dan breakout besar yang menutupi setup lemah.
        if y[a] <= median(prior[:3]) or (trend < 0.20 and max(asym, tilt) > 0.10):
            continue
        slope = (y[f] - y[b]) / (f - b)
        gaps = [(y[b] - y[i] + slope * (i - b)) / h for i in range(e, d + 1)]
        if max(gaps[:-1]) > 1e-10 or gaps[-1] <= 1e-10:
            continue
        if gaps[-1] < 0.05 and (y[-2] - y[-1]) / h < 0.10:
            continue
        if gaps[-1] > 1 and trend < 0.50:
            continue
        idx = (a, b, c, f, e)
        legs = [(retrace(y, i, j), abs(y[j] - y[i]) / h) for i, j in pairwise((*idx, d))]
        # retrace mengembalikan 1 bila ujung ruas bukan ekstrem.
        if max(r for r, _ in legs) > 0.60:
            continue
        noise = max(r * span for r, span in legs)
        if trend < 0.20 and noise > 0.10:
            continue
        quality = depth - asym - noise - tilt / 2
        yield Shape(
            idx, asym, tilt, noise, (d - e) / (e - c), quality, trend >= 1 and depth >= 0.20
        )


def proposals(bars, *, asof):
    if asof.tzinfo is None or asof.utcoffset() is None:
        raise ValueError("Cutoff harus menyertakan zona waktu")
    first = 0
    for i, bar in enumerate(bars):
        if (
            not isfinite(bar.close)
            or bar.close <= 0
            or bar.close_at != datetime.combine(bar.date + DAY, time.min, UTC)
            or bar.close_at > asof
        ):
            raise ValueError("Candle belum ditutup atau tidak valid")
        if i and bar.date <= bars[i - 1].date:
            raise ValueError("Tanggal ganda atau tidak urut")
        if i and bar.date != bars[i - 1].date + DAY:
            first = i
        start = max(i - WIDTH + 1, first)
        close = [b.close for b in bars[start : i + 1]]
        if len(close) < 11 or close[-1] == close[-2]:
            continue
        # Hanya satu orientasi yang mungkin dengan langkah close terakhir ini.
        rule = RULES[int(close[-1] > close[-2])]
        for item in shapes(close if rule == RULES[0] else [-v for v in close]):
            yield rule, bar.date, tuple(bars[start + j].date for j in item.anchors), item


def select(candidates, cfg):
    from itertools import groupby

    seen = set()
    for (rule, day), group in groupby(candidates, key=lambda event: event[:2]):
        best = max(
            (
                (shape.quality, anchors)
                for _, _, anchors, shape in group
                if shape.accepts(cfg) and (rule, anchors[2]) not in seen
            ),
            default=None,
        )
        if best:
            anchors = best[1]
            seen.add((rule, anchors[2]))
            yield rule, day, anchors


def scan(bars, cfg, *, asof):
    return list(select(proposals(bars, asof=asof), cfg))
