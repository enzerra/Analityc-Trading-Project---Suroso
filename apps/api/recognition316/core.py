"""Causal research scanner. A pivot may be old. Its decision never predates its right neighbours."""

from dataclasses import dataclass
from functools import cached_property, lru_cache
from itertools import combinations, pairwise
from statistics import median

import numpy as np

WINDOWS = (10, 15, 20, 30, 45, 60, 90, 120)


@dataclass(frozen=True, slots=True)
class Trial:
    window: int = 120
    volatility: str = "blend"
    mode: str = "geometry"
    threshold: int = 85

    def __post_init__(self):
        if (
            self.threshold not in (75, 80, 85, 90)
            or self.window not in WINDOWS
            or self.volatility not in ("blend", "atr", "median", "percent")
            or self.mode not in ("geometry", "pivot", "free", "band", "bank")
        ):
            raise ValueError("Unsupported recognition profile")

    def bounce(self, view, unit):
        """Preserve the frozen profile unless a research trial explicitly overrides it."""
        return view.zone(2, self, unit)


@dataclass(frozen=True, slots=True)
class Decision:
    state: str
    reason: str
    anchors: tuple = ()
    line: float | None = None
    width: float | None = None
    score: float | None = None
    scale: int | None = None


def reject(reason):
    return Decision("REJECTED", reason)


def extrema(x, rad, end):
    # At most end (inclusive) is available now. Keep the last point of a plateau.
    return [
        j
        for j in range(rad, end - rad + 1)
        if x[j] >= max(x[j - rad : j]) and x[j] > max(x[j + 1 : j + rad + 1])
    ]


def range_unit(bars, method):
    past = bars[-15:-1]
    if not past:
        return bars[-1].close * 0.01
    if method == "percent":
        return past[-1].close * 0.025
    typical = median(v.high - v.low for v in past[-14:])
    if method == "median":
        return typical
    atr = (
        sum(max(v.high, u.close) - min(v.low, u.close) for u, v in pairwise(past)) / (len(past) - 1)
        if len(past) > 1
        else typical
    )
    return atr if method == "atr" else (typical + atr) / 2


@lru_cache(maxsize=2)
def templates(size):
    # Time and amplitude perturbations preserve alternating shoulders and head.
    base = [0, 1, 0] if size == 3 else [0.48, 1, 0, 1, 0.48]
    grid = np.linspace(0, 1, 32)
    vectors = []
    for power, amplitude, noise in (
        (1, 0, 0),
        (0.72, 0, 0),
        (1.42, 0, 0),
        (1, 0.12, 0),
        (1, -0.12, 0),
        (1, 0, 0.035),
    ):
        y = np.array(base, dtype=float)
        if amplitude > 0:
            y[-1] += amplitude
        else:
            y[0] -= amplitude
        vec = np.interp(grid, np.linspace(0, 1, len(y)) ** power, y) + noise * np.sin(
            10 * np.pi * grid
        )
        vectors.append(tuple((vec - vec.min()) / np.ptp(vec)))
    for power in (0.66, 1.6):
        # Vary the width of the central crest/trough without moving the ends.
        vec = np.interp(grid, np.linspace(0, 1, len(base)), base) ** power
        vectors.append(tuple((vec - vec.min()) / np.ptp(vec)))
    return vectors


def distance(a, b, band):
    # Cumulative L1, path-length normalisation and diagonal tie preference as in matching.dtw.
    inf = (float("inf"), 0)
    prev = [(0.0, 0)] + [inf] * len(b)
    for i, v in enumerate(a, 1):
        row = [inf] * (len(b) + 1)
        for j in range(max(1, i - band), min(i + band, len(b)) + 1):
            best = prev[j - 1]
            if prev[j][0] < best[0]:
                best = prev[j]
            if row[j - 1][0] < best[0]:
                best = row[j - 1]
            row[j] = (best[0] + abs(v - b[j - 1]), best[1] + 1)
        prev = row
    return prev[-1][0] / prev[-1][1]


@lru_cache(maxsize=8192)
def similarity(values, size, mode):
    scaled = np.interp(np.linspace(0, len(values) - 1, 32), np.arange(len(values)), values)
    if not np.ptp(scaled):
        return 0.0
    scaled = tuple(((scaled - scaled.min()) / np.ptp(scaled)).tolist())
    bank = templates(size)
    best = min(
        distance(a, scaled, 32 if mode == "free" else 3)
        for a in (bank if mode == "bank" else bank[:1])
    )
    return float(100 * (1 - best))


class View:
    """All calculations in a bullish frame, mirrored once for bearish rules."""

    def __init__(self, bars, sign):
        self.rows = bars
        self.d = len(bars) - 1
        self.sign = sign
        self.c = [v.close * sign for v in bars]
        self.h = [v.high if sign > 0 else -v.low for v in bars]
        self.l = [v.low if sign > 0 else -v.high for v in bars]
        self.o = [v.open * sign for v in bars]

    @cached_property
    def turns(self):
        # Only closed candles before D are used for the radius-two OHLC references.
        return (extrema([-v for v in self.l], 2, self.d - 1), extrema(self.h, 2, self.d - 1))

    @cached_property
    def swings(self):
        points = []
        for radius in (1, 2, 4, 8):
            lows = extrema([-v for v in self.c], radius, self.d)
            highs = extrema(self.c, radius, self.d)
            points.append((lows, highs))
        return points

    def signal(self, ids, reason, confirmed, line=None, width=None, score=None):
        age = self.d - ids[0]
        return Decision(
            "CONFIRMED" if confirmed else "FORMING",
            reason,
            tuple(self.rows[j].time for j in ids),
            line * self.sign if line is not None else None,
            width,
            score,
            next((w for w in WINDOWS if w >= age), 120),
        )

    def reversal(self, shoulders, opt, u):
        c, d = self.c, self.d
        need = 3 if shoulders else 2
        reason = "not enough confirmed turns"
        pending = None
        seen = set()
        for lows, highs in self.swings:
            lows = [j for j in lows if j >= max(3, d - opt.window)]
            if len(lows) < need:
                continue
            # Last actual trough can have minor internal excursions after it.
            for v in range(len(lows) - 1, max(need - 2, len(lows) - 3), -1):
                right = lows[v]
                if min(c[right:]) < c[right]:
                    continue
                for lefts in combinations(lows[max(0, v - 3) : v], need - 1):
                    li = (*lefts, right)
                    if li in seen:
                        continue
                    seen.add(li)
                    mid = [max(range(a + 1, b), key=c.__getitem__) for a, b in pairwise(li)]
                    if not all(j in highs or c[j] >= max(c[j - 1], c[j + 1]) for j in mid):
                        continue
                    first = li[0]
                    ids = (
                        (first, mid[0], li[1], mid[1], right)
                        if shoulders
                        else (first, mid[0], right)
                    )
                    h = max(c[j] for j in mid) - min(c[j] for j in li)
                    if (
                        h <= 0
                        or min(c[j] - max(c[a], c[b]) for j, a, b in zip(mid, li, li[1:])) <= 0
                    ):
                        continue
                    trend = c[max(0, first - max(5, (right - first) // 2)) : first]
                    if max(trend) - c[first] < 0.35 * h or c[first] >= median(trend):
                        reason = "missing incoming decline/rally"
                        continue
                    if shoulders and c[li[1]] >= min(c[first], c[right]):
                        reason = "head not distinct"
                        continue
                    if opt.mode != "pivot":
                        if h < 0.22 * u or abs(c[first] - c[right]) > min(
                            0.38 * h, 0.24 * h + 0.20 * u
                        ):
                            reason = "height or endpoint imbalance"
                            continue
                        if shoulders:
                            l, r = li[1] - first, right - li[1]
                            prominence = min(c[first] - c[li[1]], c[right] - c[li[1]])
                            if (
                                max(l, r) > 4 * min(l, r)
                                or prominence < 0.19 * h
                                or min(c[mid[0]] - c[first], c[mid[1]] - c[right]) < 0.19 * h
                            ):
                                reason = "shoulder duration or prominence"
                                continue
                        # Each interior leg must remain within the endpoints with a small noise budget.
                        if any(
                            min(c[a : b + 1]) < min(c[a], c[b]) - 0.10 * h
                            or max(c[a : b + 1]) > max(c[a], c[b]) + 0.10 * h
                            for a, b in pairwise(ids)
                        ):
                            reason = "interior leg exceeds envelope"
                            continue
                    slope = (c[mid[-1]] - c[mid[0]]) / (mid[-1] - mid[0]) if shoulders else 0.0
                    neck = c[mid[0]] + slope * (d - mid[0])
                    if neck <= c[right] or any(
                        c[j] > neck - slope * (d - j) for j in range(right, d)
                    ):
                        reason = "neckline expired or already crossed"
                        continue
                    if c[d] <= neck:
                        pending = pending or self.signal(
                            ids, "awaiting first neckline close", False, neck
                        )
                        continue
                    if opt.mode != "pivot" and c[d] - neck < 0.025 * h:
                        reason = "marginal break"
                        continue
                    val = None
                    if opt.mode in ("free", "band", "bank"):
                        val = similarity(tuple(c[first : right + 1]), len(ids), opt.mode)
                        if val < opt.threshold:
                            reason = f"score {val:.3f} below {opt.threshold}"
                            continue
                    return self.signal(ids, "first close across neckline", True, neck, score=val)
        return pending or reject(reason)

    def candle(self, pin, opt):
        o, h, l, c = self.o, self.h, self.l, self.c
        span = h[-1] - l[-1]
        body = abs(o[-1] - c[-1])
        if not span or not body:
            return reject("zero range or doji")
        if pin:
            dominant = min(o[-1], c[-1]) - l[-1]
            other = h[-1] - max(o[-1], c[-1])
            if not (
                0.04 <= body / span <= 1 / 3
                and dominant >= 0.65 * span
                and other <= span / 6
                and c[-1] >= l[-1] + 0.65 * span
            ):
                return reject("pin body/wick/close ratios")
            if opt.mode != "pivot" and (self.d < 4 or c[-2] >= median(c[-5:-2])):
                return reject("no prior directional pressure")
            return self.signal([self.d], "dominant wick and visible body", True)
        if self.d < 5:
            return reject("trend warmup")
        if not (
            o[-2] > c[-2]
            and o[-1] < c[-1]
            and o[-1] <= c[-2]
            and c[-1] >= o[-2]
            and body > o[-2] - c[-2]
        ):
            return reject("no body engulfment")
        if min(body / span, (o[-2] - c[-2]) / (h[-2] - l[-2])) < 0.1 or body / span < 0.30:
            return reject("bodies too small")
        if opt.mode != "pivot" and not (c[-2] < median(c[-6:-2]) or c[-3] < c[-4] < c[-5]):
            return reject("trend absent")
        return self.signal([self.d - 1, self.d], "opposite body enveloped after impulse", True)

    def zone(self, family, opt, u):
        c, h, l, d = self.c, self.h, self.l, self.d
        low, high = self.turns
        left = d - opt.window
        w = 0.25 * u
        if family == 2:
            for j in reversed(low):
                if j < left:
                    break
                center = l[j]
                if abs(l[d] - center) > w or c[d] <= center + w:
                    continue
                if min(c[j + 1 : d]) < center - w or min(l[j + 1 : d]) < center - 2 * w:
                    continue
                if not (
                    c[d - 1] > center + w or (c[d - 1] >= center - w and c[d - 2] > center + w)
                ):
                    continue
                if (c[d] - l[d]) < 0.2 * (h[d] - l[d]):
                    continue
                return self.signal([j, d], "held level and closed away", True, center, w)
            return reject("no intact support/resistance retouch")
        pending = None
        for b, a in combinations(reversed([j for j in high if j >= left][-6:]), 2):
            if b - a < 3 or abs(h[a] - h[b]) > 2 * w:
                continue
            center = (h[a] + h[b]) / 2
            if max(c[a:d]) > center + w:
                continue
            if family == 3:
                if c[d] > center + w:
                    if c[d] - center < 1.2 * w:
                        continue
                    return self.signal([a, b], "first clear break", True, center, w)
                if center - 3 * w <= c[d] <= center + w:
                    pending = pending or self.signal(
                        [a, b], "intact two-touch boundary", False, center, w
                    )
                continue
            for e, j in combinations(reversed([t for t in low if t >= left][-6:]), 2):
                if not (j < a < e < b or a < j < b < e):
                    continue
                slope = (l[e] - l[j]) / (e - j)
                if (
                    slope * (e - j) <= w
                    or h[b] - l[e] >= h[a] - l[j]
                    or l[e] >= center - w
                    or l[j] + slope * (d - j) >= center
                ):
                    continue
                if min(c[t] - l[j] - slope * (t - j) for t in range(j, d)) < 0:
                    continue
                if opt.mode != "pivot" and (
                    max(h[a:d]) > center + 3 * w
                    or min(l[t] - l[j] - slope * (t - j) for t in range(j, d)) < -2 * w
                ):
                    continue
                ids = sorted([a, b, j, e])
                if c[d] > center + w:
                    return self.signal(ids, "converging edges before apex", True, center, w)
                pending = pending or self.signal(
                    ids, "converging, awaiting break", False, center, w
                )
        return pending or reject(
            "no intact pair" if family == 3 else "no contained converging edges"
        )

    def triple(self, opt, u):
        c, h, l, d = self.c, self.h, self.l, self.d
        low, _ = self.turns
        pending = None
        for f, m, a in combinations(reversed([j for j in low if j >= d - opt.window][-7:]), 3):
            gaps = m - a, f - m
            if min(gaps) < 3 or max(gaps) > 3 * min(gaps):
                continue
            floor = min(l[a], l[m], l[f])
            ceil = max(l[a], l[m], l[f])
            if ceil - floor > 0.8 * u or min(l[a:f]) < floor:
                continue
            p = max(range(a + 1, m), key=h.__getitem__)
            q = max(range(m + 1, f), key=h.__getitem__)
            neck = max(h[p], h[q])
            depth = min(h[p], h[q]) - ceil
            if depth < max(0.75 * u, 1.5 * (ceil - floor), 0.4 * (neck - ceil)):
                continue
            if opt.mode != "pivot" and min(p - a, m - p, q - m, f - q) < 2:
                continue
            if max(c[f:d]) > neck or min(c[f + 1 : d]) < floor - 0.1 * u:
                continue
            # A wick is a fourth test only if the market first left the zone.
            if any(l[t] <= ceil and max(c[f + 1 : t]) > ceil + 0.5 * u for t in range(f + 3, d)):
                continue
            ids = [a, p, m, q, f]
            if c[d] > neck + 0.025 * depth:
                return self.signal(
                    ids, "three visits, both extremes cleared", True, neck, 0.5 * (ceil - floor)
                )
            pending = pending or self.signal(ids, "three visits, awaiting break", False, neck)
        return pending or reject("no balanced independent triple")


def frame(bars, opt=Trial(), indices=range(18), *, breaks=None):
    """Inspect one contiguous prefix through its final completed candle."""
    history = bars[-133:]
    bars = history[-126:]
    if not bars:
        raise ValueError("empty prefix")
    answers = {}
    views = {}
    units = {}
    for k in indices:
        config = opt if isinstance(opt, Trial) else opt[k]
        sign = 1 if k % 2 == 0 else -1
        if sign not in views:
            views[sign] = View(bars, sign)
        v = views[sign]
        mode = config.volatility
        if mode not in units:
            units[mode] = range_unit(bars, mode)
        u = units[mode]
        family = k // 2
        if family >= 7:
            result = v.candle(family == 8, config)
        elif v.d < 4 or u <= 0:
            result = reject("warmup or flat")
        elif family <= 1:
            result = v.reversal(family == 1, config, u)
        elif family == 2:
            result = config.bounce(v, u)
        elif family == 4:
            if breaks is None:
                candidates = []
                for i in range(max(4, len(history) - 8), len(history) - 1):
                    past = history[max(0, i - 125) : i + 1]
                    z = frame(past, config, [k - 2])[k - 2]
                    if z.state == "CONFIRMED":
                        candidates.append((history[i].time, z))
            else:
                candidates = breaks[k]
            result = retest(v, candidates)
        elif family == 6:
            result = v.triple(config, u)
        else:
            result = v.zone(family, config, u)
        answers[k] = result
    return answers


def retest(v, candidates):
    pending = None
    for stamp, z in reversed(candidates):
        level = z.line * v.sign
        w = z.width
        if any(v.l[j] <= level + w for j in range(max(0, v.d - 6), v.d) if v.rows[j].time > stamp):
            continue
        reach = v.l[-1] <= level + w
        if reach and (v.l[-1] < level - w or v.c[-1] <= level + w):
            continue
        ans = Decision(
            "CONFIRMED" if reach else "FORMING",
            "first held retest" if reach else "break awaiting first retest",
            (*z.anchors, stamp),
            z.line,
            w,
            None,
            z.scale,
        )
        if reach:
            return ans
        pending = pending or ans
    return pending or reject("no unspent breakout within seven candles")
