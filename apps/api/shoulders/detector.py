"""Lima ekstrem close dan penembusan pertama pada prefix kontinu sampai D."""

from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from itertools import combinations, pairwise
from math import isfinite
from statistics import median

DAY = timedelta(days=1)
RULES = ("head_shoulders", "inverse_head_shoulders")
WIDTH = 38


@dataclass(frozen=True)
class Profile:
    depth: float
    imbalance: float
    noise: float
    margin: float


@dataclass(frozen=True)
class Evidence:
    anchors: tuple[int, ...]
    depth: float
    imbalance: float
    noise: float
    margin: float

    def accepts(self, p):
        return (
            self.depth >= p.depth
            and self.imbalance <= p.imbalance
            and self.noise <= p.noise
            and self.margin >= p.margin
        )


def retrace(y, a, b):
    """Fraksi retracement terbesar pada ruas. Kedua ujung harus ekstrem."""
    sign = 1 if y[b] > y[a] else -1
    lo, hi = sign * y[a], sign * y[b]
    extreme, loss = lo, 0.0
    if hi == lo:
        return 1.0
    for i in range(a + 1, b):
        v = sign * y[i]
        if not lo <= v <= hi:
            return 1.0
        loss = max(loss, extreme - v)
        extreme = max(extreme, v)
    return loss / (hi - lo)


def shapes(values, rule):
    """Indeks relatif terhadap awal input. Harga H&S dibuat berorientasi kepala di atas."""
    if rule not in RULES or len(values) > WIDTH:
        raise ValueError("rule/window")
    sign = 1 if rule == RULES[0] else -1
    y = [sign * p for p in values]
    d = len(y) - 1
    if d < 10 or y[d] >= y[d - 1]:
        return
    # Untuk plateau pilih titik terakhir, dengan sisi kanan yang sudah ditutup.
    peaks = [i for i in range(5, d) if y[i - 1] <= y[i] > y[i + 1]]
    for a, c, e in combinations(peaks, 3):
        if y[c] <= max(y[a], y[e]) or max(y[e + 1 :]) > y[e]:
            continue
        if max(c - a, e - c) > 4 * min(c - a, e - c) or d - e > e - c:
            continue
        b = min(range(a + 1, c), key=y.__getitem__)
        f = min(range(c + 1, e), key=y.__getitem__)
        height = y[c] - min(y[b], y[f])
        slope = (y[f] - y[b]) / (f - b)
        if height <= 0 or abs(y[f] - y[b]) > 0.45 * height:
            continue
        prior = y[a - 5 : a]
        if y[a] <= median(prior) or y[a] - min(prior) < 0.35 * height:
            continue

        def level(i, anchor=b, rate=slope):
            return y[anchor] + rate * (i - anchor)

        # Bandingkan bahu mentah dan bahu relatif terhadap leher miring.
        left, head, right = (y[i] - level(i) for i in (a, c, e))
        if min(left, right) <= 0 or head <= max(left, right):
            continue
        if any(y[i] < level(i) - 1e-10 * height for i in range(e, d)):
            continue
        margin = (level(d) - y[d]) / height
        if margin <= 0:
            continue
        anchors = (a, b, c, f, e)
        noise = max(retrace(y, i, j) for i, j in pairwise((*anchors, d)))
        depth = min(y[c] - max(y[a], y[e]), y[a] - y[b], y[e] - y[f]) / height
        imbalance = (abs(y[a] - y[e]) + abs(left - right)) / (2 * height)
        yield Evidence(anchors, depth, imbalance, noise, margin)


def best(options, profile):
    return max(
        (v for v in options if v.accepts(profile)),
        key=lambda v: (v.depth - v.imbalance - v.noise, v.anchors),
        default=None,
    )


def detect(bars, profile, *, asof):
    """Kunci sinyal ke kepala per jenis. Tidak ada pemeringkatan ulang dengan suffix."""
    if asof.tzinfo is None:
        raise ValueError("UTC cutoff")
    seen = set()
    first = 0
    result = []
    for end, bar in enumerate(bars):
        if (
            not isfinite(bar.close)
            or bar.close <= 0
            or bar.close_at != datetime.combine(bar.date + DAY, time.min, UTC)
            or bar.close_at > asof
        ):
            raise ValueError("invalid or open bar")
        if end and bar.date <= bars[end - 1].date:
            raise ValueError("duplicate or unordered day")
        if end and bar.date != bars[end - 1].date + DAY:
            first = end
        start = max(first, end - WIDTH + 1)
        prices = [r.close for r in bars[start : end + 1]]
        for rule in RULES:
            opt = best(shapes(prices, rule), profile)
            if opt is None:
                continue
            anchors = tuple(bars[start + i].date for i in opt.anchors)
            key = (rule, anchors[2])
            if key in seen:
                continue
            seen.add(key)
            result.append((rule, bar.date, anchors))
    return result
