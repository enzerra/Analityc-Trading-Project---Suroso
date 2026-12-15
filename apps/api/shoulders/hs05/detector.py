"""HS-05. Evaluasi kandidat HS-02 dan Inverse HS-04 tanpa informasi aset."""

from dataclasses import dataclass, replace
from datetime import UTC, datetime, time
from itertools import pairwise
from math import isfinite
from statistics import median

from .. import detector as standard
from .. import local
from ..detector import DAY, RULES, WIDTH, retrace
from ..hs04 import detector as adaptive

HS, IH = RULES


@dataclass(frozen=True)
class Gate:
    lead: float
    clarity: float
    skew: float
    retracement: float


# Tidak ada syarat tambahan. Dipakai untuk uji kesamaan dengan kedua baseline.
OPEN = Gate(-1e9, 0.0, 1e9, 0.35)


@dataclass(frozen=True)
class Settings:
    ordinary: Gate
    inverse: Gate


@dataclass(frozen=True)
class Candidate:
    branch: str
    quality: float
    anchors: tuple
    lead: float
    clarity: float
    skew: float
    retracement: float
    lag: int

    def passes(self, g):
        return (
            self.lead >= g.lead
            and self.clarity >= g.clarity
            and self.skew <= g.skew
            and (self.branch == "inverse" or self.retracement <= g.retracement)
        )


def context(y, idx):
    """Tiga ukuran bebas skala. Tidak ada observasi sesudah bahu kanan."""
    a, b, c, f, e = idx
    h = y[c] - min(y[b], y[f])
    before = y[a - 5 : a]
    lead = min(y[a] - median(before[:3]), y[c] - max(before)) / h
    unit = max(0.35 * h, median(abs(t - s) for s, t in pairwise(y[a - 5 : e + 1])))
    clarity = min(y[c] - max(y[a], y[e]), y[a] - y[b], y[e] - y[f]) / unit
    skew = (abs(y[a] - y[e]) + 0.5 * abs(y[b] - y[f])) / h
    return lead, clarity, skew


def candidates(y, rule, engines):
    profile, cfg, inv = engines
    if rule == HS:
        # Bentuk set kandidat maksimum sekali. Batas tiap profil diterapkan sebelum ranking.
        wide = replace(profile, noise=0.50)
        for item in standard.shapes(y, HS):
            if item.accepts(wide):
                yield (
                    "standard",
                    item.depth - item.imbalance - item.noise,
                    item.anchors,
                    item.noise,
                    0,
                )
        for quality, idx in local.extra(y, HS, wide, cfg):
            loss = max(retrace(y, i, j) for i, j in pairwise((*idx, len(y) - 1)))
            yield "local", quality, idx, loss, 0
    else:
        for item in adaptive.shapes(y):
            if item.accepts(inv):
                yield "inverse", item.quality, item.anchors, 0.0, item.lag


def stream(bars, engines, *, asof):
    if asof.tzinfo is None or asof.utcoffset() is None:
        raise ValueError("Zona waktu cutoff diperlukan")
    first = 0
    for i, bar in enumerate(bars):
        if (
            not isfinite(bar.close)
            or bar.close <= 0
            or bar.close_at != datetime.combine(bar.date + DAY, time.min, UTC)
            or bar.close_at > asof
        ):
            raise ValueError("Close tidak sah atau candle belum tutup")
        if i and bar.date <= bars[i - 1].date:
            raise ValueError("Tanggal ganda atau tidak urut")
        if i and bar.date != bars[i - 1].date + DAY:
            first = i
        start = max(first, i - WIDTH + 1)
        if i - start < 10 or bar.close == bars[i - 1].close:
            continue
        rule = IH if bar.close > bars[i - 1].close else HS
        y = [-b.close if rule == IH else b.close for b in bars[start : i + 1]]
        options = []
        for branch, quality, idx, loss, lag in candidates(y, rule, engines):
            dates = tuple(bars[start + j].date for j in idx)
            options.append(Candidate(branch, quality, dates, *context(y, idx), loss, lag))
        if options:
            yield rule, bar.date, tuple(options)


def select(events, settings):
    """Pertahankan dua tingkat deduplikasi HS-02 dan satu tingkat pada Inverse."""
    regular = set()
    seen = set()

    def best(items):
        return max(items, key=lambda v: (v.quality, v.anchors), default=None)

    for rule, d, options in events:
        if rule == HS:
            passed = [v for v in options if v.passes(settings.ordinary)]
            choice = best(v for v in passed if v.branch == "standard")
            if choice and choice.anchors[2] not in regular:
                regular.add(choice.anchors[2])
            else:
                choice = best(v for v in passed if v.branch == "local")
        else:
            choice = best(
                v
                for v in options
                if (rule, v.anchors[2]) not in seen and v.passes(settings.inverse)
            )
        if choice:
            key = rule, choice.anchors[2]
            if key not in seen:
                seen.add(key)
                yield rule, d, choice


def scan(bars, engines, settings, *, asof):
    return [(r, d, v.anchors) for r, d, v in select(stream(bars, engines, asof=asof), settings)]
