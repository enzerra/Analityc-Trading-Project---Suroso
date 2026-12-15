"""HS-04. Konfirmasi kausal dengan zona tetap per susunan pivot."""

from dataclasses import dataclass
from datetime import UTC, datetime, time
from itertools import combinations, pairwise
from math import isfinite
from statistics import median

from ..detector import DAY, RULES, WIDTH, retrace
from ..hs03.detector import select

EPS = 1e-10


@dataclass(frozen=True)
class Profile:
    band: float
    allowance: float
    balance: float
    adaptive: bool = True
    strict: bool = False
    adjusted: bool = True


def threshold(volatility, cfg):
    return min(0.15, max(0.02, cfg.band * volatility))


def confirmed(gaps, steps, volatility, cfg):
    """Mulai di bahu kanan. Gaps positif di sisi breakout, langkah dalam satuan H."""
    if gaps[0] > EPS or gaps[-1] <= EPS or steps[-1] <= 0:
        return False
    if not cfg.adaptive:
        return max(gaps[:-1]) <= EPS and (gaps[-1] >= 0.05 or steps[-1] >= 0.10)
    zone = threshold(volatility, cfg)
    first = next(i for i, v in enumerate(gaps) if v > EPS)
    d = len(gaps) - 1
    if (cfg.strict and first != d) or d - first > 2:
        return False
    for i in range(first, d + 1):
        # Penetrasi dangkal batal jika harga kembali atau tidak berlanjut.
        if gaps[i] <= EPS or (i > first and (steps[i - 1] <= 0 or gaps[i] <= gaps[i - 1])):
            return False
        # Hanya crossing pertama yang boleh melewati zona melalui impuls.
        impulse = i == first and steps[i - 1] >= 0.10 and -gaps[i - 1] >= 1.5 * zone
        # Tiga langkah berturut yang cukup kuat juga mendukung tembus bertahap.
        steady = i >= 3 and gaps[i] >= 0.05 and min(steps[i - 3 : i]) >= max(0.05, 0.5 * volatility)
        if gaps[i] >= zone or impulse or steady:
            return i == d and steps[i - 1] > 0
    return False


@dataclass(frozen=True)
class Evidence:
    anchors: tuple[int, ...]
    raw: float
    local: float
    tilt: float
    depth: float
    trend: float
    noise: float
    volatility: float
    gaps: tuple[float, ...]
    steps: tuple[float, ...]

    @property
    def balance(self):
        return 0.65 * self.raw + 0.35 * self.local

    @property
    def quality(self):
        return self.depth - self.raw - self.noise - 0.5 * self.tilt

    @property
    def lag(self):
        return len(self.gaps) - 1 - next(i for i, v in enumerate(self.gaps) if v > EPS)

    def accepts(self, cfg):
        if cfg.adjusted:
            if self.balance > cfg.balance or self.raw > 0.32:
                return False
            if self.tilt > 0.25 and self.raw > 0.12 and self.trend < 1:
                return False
        elif self.raw > 0.20 or (self.tilt > 0.20 and (self.trend < 1 or self.depth < 0.20)):
            return False
        solid = (
            self.trend >= 0.30
            and self.depth >= 0.18
            and self.tilt <= 0.25
            and (self.raw <= 0.12 or self.local <= 0.12)
        )
        limit = 0.20 + cfg.allowance if solid else 0.20
        return self.noise <= limit and confirmed(self.gaps, self.steps, self.volatility, cfg)


def shapes(y):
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
        left, right = y[a] - y[b], y[e] - y[f]
        if min(left, right) <= 0:
            continue
        h = y[c] - min(y[b], y[f])
        tilt = abs(y[b] - y[f]) / h
        raw = abs(y[a] - y[e]) / h
        if tilt > 0.45 or raw > 0.32:
            continue
        lft, rgt = left / (y[c] - y[b]), right / (y[c] - y[f])
        depth = min(lft, rgt, 1 - lft, 1 - rgt)
        if depth < 0.10 or (depth < 0.20 and raw > 0.15):
            continue
        prior = y[a - 5 : a]
        trend = (y[a] - median(prior)) / h
        if trend <= 0 or y[a] - min(prior) < 0.35 * h or y[a] <= median(prior[:3]):
            continue
        if trend < 0.20 and max(raw, tilt) > 0.10:
            continue
        slope = (y[f] - y[b]) / (f - b)
        gaps = tuple((y[b] - y[i] + slope * (i - b)) / h for i in range(e, d + 1))
        if gaps[0] > EPS or gaps[-1] <= EPS or (gaps[-1] > 1 and trend < 0.50):
            continue
        idx = (a, b, c, f, e)
        noise = 0.0
        for i, j in pairwise((*idx, d)):
            loss = retrace(y, i, j)
            # Harga di luar ujung ruas memberi retrace 1.
            if loss > 0.60:
                break
            sign = 1 if y[j] > y[i] else -1
            adverse = sum(max(0, sign * (y[k - 1] - y[k])) for k in range(i + 1, j + 1))
            if adverse > 0.50 * h:
                break
            noise = max(noise, loss * abs(y[j] - y[i]) / h)
        else:
            if trend < 0.20 and noise > 0.10:
                continue
            vol = median(abs(y[i] - y[i - 1]) for i in range(a - 4, e + 1)) / h
            steps = tuple((y[i - 1] - y[i]) / h for i in range(e + 1, d + 1))
            yield Evidence(
                idx, raw, abs(left - right) / h, tilt, depth, trend, noise, vol, gaps, steps
            )


def proposals(bars, *, asof):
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
            raise ValueError("Candle tidak valid atau belum tutup")
        if i and bar.date <= bars[i - 1].date:
            raise ValueError("Tanggal ganda atau tidak urut")
        if i and bar.date != bars[i - 1].date + DAY:
            first = i
        start = max(first, i - WIDTH + 1)
        if i - start < 10:
            continue
        inverse = bar.close > bars[i - 1].close
        y = [-b.close if inverse else b.close for b in bars[start : i + 1]]
        for shape in shapes(y):
            anchors = tuple(bars[start + j].date for j in shape.anchors)
            yield RULES[inverse], bar.date, anchors, shape


def scan(bars, cfg, *, asof):
    return list(select(proposals(bars, asof=asof), cfg))
