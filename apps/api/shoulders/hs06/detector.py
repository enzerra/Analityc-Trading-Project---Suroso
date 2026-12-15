"""HS-06. Kombinasi swing kausal, tanpa mengubah definisi konfirmasi lama."""

from dataclasses import dataclass
from datetime import UTC, datetime, time
from itertools import pairwise, product
from math import isfinite
from statistics import median

from ..detector import DAY, RULES, WIDTH, retrace
from ..hs04.detector import EPS, confirmed
from ..hs05 import detector as old

HS, IH = RULES
SCALES = (0.35, 0.80, 1.40)


@dataclass(frozen=True)
class Profile:
    span: int
    balance: float
    tolerance: float
    scales: tuple = SCALES


@dataclass(frozen=True)
class Pivot:
    index: int
    sign: int
    known: int


def units(x):
    """Volatilitas dibekukan saat ekstrem muncul. Jendela pendek berawal di prefix."""
    moves = []
    ranges = []
    out = [0.0]
    for j in range(1, len(x)):
        b = x[j]
        last = x[j - 1].close
        moves.append(abs(b.close - last))
        ranges.append(max(b.high, last) - min(b.low, last))
        tr = ranges[-7:]
        out.append(max(median(moves[-7:]), 0.5 * sum(tr) / len(tr)))
    return out


def pivots(prices, vol, scale):
    """Ekstrem plateau terakhir. Hanya terbit setelah ada pembalikan yang cukup."""
    hi = lo = direction = 0
    for i, v in enumerate(prices):
        if v >= prices[hi]:
            hi = i
        if v <= prices[lo]:
            lo = i
        if direction >= 0 and v < prices[hi] and prices[hi] - v >= scale * vol[hi]:
            yield Pivot(hi, 1, i)
            direction = -1
            lo = i
        elif direction <= 0 and v > prices[lo] and v - prices[lo] >= scale * vol[lo]:
            yield Pivot(lo, -1, i)
            direction = 1
            hi = i


def combinations_at(y, turns, rule, cfg):
    """Iterasi atas puncak yang telah dikonfirmasi di skala ini."""
    sign = 1 if rule == HS else -1
    peaks = [t.index for t in turns if t.sign == sign and t.index >= 5]
    d = len(y) - 1
    for k in range(2, len(peaks)):
        e = peaks[k]
        if max(y[e + 1 :]) > y[e]:
            continue
        for j in range(max(1, k - cfg.span), k):
            c = peaks[j]
            if y[c] <= y[e] or d - e > 2 * (e - c):
                continue
            for i in range(max(0, j - cfg.span), j):
                a = peaks[i]
                if y[c] <= y[a] or max(y[a : e + 1]) > y[c]:
                    continue
                if max(c - a, e - c) > 5 * min(c - a, e - c):
                    continue
                left = min(range(a + 1, c), key=y.__getitem__)
                right = min(range(c + 1, e), key=y.__getitem__)
                h = y[c] - min(y[left], y[right])
                if h <= 0 or abs(y[a] - y[e]) > cfg.balance * h:
                    continue
                before = y[a - 5 : a]
                if y[a] <= median(before) or y[a] - min(before) < 0.20 * h:
                    continue

                # Lembah alternatif harus juga sudah dikonfirmasi pada skala terkait.
                def valleys(start, end, deep, slack=cfg.tolerance * h):
                    options = [
                        t.index
                        for t in turns
                        if t.sign == -sign
                        and start < t.index < end
                        and y[t.index] <= y[deep] + slack
                    ]
                    return sorted(options, key=lambda t: (y[t], t))[: (2 if slack > 0 else 1)]

                for b, f in product(valleys(a, c, left), valleys(c, e, right)):
                    if min(y[a] - y[b], y[e] - y[f], y[c] - max(y[a], y[e])) < 0.08 * h:
                        continue
                    if abs(y[b] - y[f]) > 0.5 * h:
                        continue
                    yield a, b, c, f, e


def evidence(y, idx, rule, engines):
    a, b, c, f, e = idx
    h = y[c] - min(y[b], y[f])
    slope = (y[f] - y[b]) / (f - b)
    d = len(y) - 1
    gaps = tuple((y[b] - y[i] + slope * (i - b)) / h for i in range(e, d + 1))
    if gaps[0] > EPS or gaps[-1] <= EPS or y[d] >= y[d - 1]:
        return None
    if rule == HS:
        if max(gaps[:-1]) > EPS or (
            gaps[-1] < engines[0].margin and (y[d - 1] - y[d]) / h < engines[1].step
        ):
            return None
        lag = 0
    else:
        vol = median(abs(y[i] - y[i - 1]) for i in range(a - 4, e + 1)) / h
        steps = tuple((y[i - 1] - y[i]) / h for i in range(e + 1, d + 1))
        if not confirmed(gaps, steps, vol, engines[2]):
            return None
        lag = d - next(i + e for i, g in enumerate(gaps) if g > EPS)
    seq = (*idx, d)
    noise = max(retrace(y, i, j) for i, j in pairwise(seq))
    depth = min(y[a] - y[b], y[e] - y[f], y[c] - max(y[a], y[e])) / h
    quality = depth - abs(y[a] - y[e]) / h - noise
    return quality, noise, lag


@dataclass
class Frame:
    legacy: tuple
    forms: set
    additions: dict
    levels: dict

    def anchors(self):
        return {v.anchors for v in self.legacy} | self.additions.keys()


def day_options(x, engines, cfg, *, both=False):
    prices = [b.close for b in x]
    vol = units(x)
    turns = {s: list(pivots(prices, vol, s)) for s in cfg.scales}
    for r in RULES:
        inverse = r == IH
        forward = prices[-1] > prices[-2] if inverse else prices[-1] < prices[-2]
        if not both and not forward:
            continue
        y = [-v for v in prices] if inverse else prices

        def dates(idx, window=x):
            return tuple(window[i].date for i in idx)

        legacy = (
            tuple(
                old.Candidate(branch, q, dates(idx), *old.context(y, idx), loss, lag)
                for branch, q, idx, loss, lag in old.candidates(y, r, engines)
            )
            if forward
            else ()
        )
        forms = {v.anchors for v in legacy}
        levels = {}
        additions = {}
        for scale, t in turns.items():
            for idx in combinations_at(y, t, r, cfg):
                anchors = dates(idx)
                if anchors in levels:
                    levels[anchors].add(scale)
                    continue
                levels[anchors] = {scale}
                forms.add(anchors)
                result = evidence(y, idx, r, engines)
                if result is not None:
                    quality, loss, lag = result
                    additions[anchors] = old.Candidate(
                        "swing", quality, anchors, *old.context(y, idx), loss, lag
                    )
        yield r, Frame(legacy, forms, additions, levels)


def stream(bars, engines, cfg, *, asof, both=False):
    if asof.tzinfo is None or asof.utcoffset() is None:
        raise ValueError("Zona waktu cutoff diperlukan")
    start = 0
    for i, b in enumerate(bars):
        if (
            not all(isfinite(price) and price > 0 for price in (b.high, b.low, b.close))
            or not b.low <= b.close <= b.high
            or b.close_at > asof
            or b.close_at != datetime.combine(b.date + DAY, time.min, UTC)
        ):
            raise ValueError("Candle tidak valid atau belum tutup")
        if i and b.date <= bars[i - 1].date:
            raise ValueError("Duplikasi atau tanggal tidak urut")
        if i and b.date != bars[i - 1].date + DAY:
            start = i
        start = max(start, i - WIDTH + 1)
        if i - start >= 10:
            for r, frame in day_options(bars[start : i + 1], engines, cfg, both=both):
                yield r, b.date, frame


def best(group):
    return max(group, key=lambda opt: (opt.quality, opt.anchors), default=None)


def select(frames, gates):
    """Dahulukan baseline pada D, kunci kepala yang sudah dipilih."""
    seen = set()
    regular = set()
    for r, d, f in frames:
        gate = gates.ordinary if r == HS else gates.inverse

        valid = [v for v in f.legacy if v.passes(gate)]
        if r == HS:
            choice = best(v for v in valid if v.branch == "standard")
            if choice and choice.anchors[2] not in regular:
                regular.add(choice.anchors[2])
            else:
                choice = best(v for v in valid if v.branch == "local")
        else:
            choice = best(v for v in valid if (r, v.anchors[2]) not in seen)
        if not choice or (r, choice.anchors[2]) in seen:
            choice = best(
                v for v in f.additions.values() if v.passes(gate) and (r, v.anchors[2]) not in seen
            )
        if choice:
            seen.add((r, choice.anchors[2]))
            yield r, d, choice


def scan(x, engines, gates, cfg, *, asof):
    return [(r, d, v.anchors) for r, d, v in select(stream(x, engines, cfg, asof=asof), gates)]
