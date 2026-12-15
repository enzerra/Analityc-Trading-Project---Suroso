"""Bullish retest of a wider pair of established swing highs."""

from recognition316.core import Decision
from recognition316.inputs import DAY
from stage1.engine import DEFAULT, turns, volatility

from .engine import Retest, breakout
from .pair import latest as previous

PARAMETERS = Retest(0.65, 0.10, 0.06, 0.32, 0.05)


def latest(rows, *, asof):
    out = previous(rows, asof=asof)
    if out[8].state == "CONFIRMED" or not rows:
        return out
    bars = rows[-38:]
    current = bars[-1]
    for j in range(len(bars) - 2, max(29, len(bars) - 9), -1):
        if current.time - bars[j - 30].time != (len(bars) - j + 29) * DAY:
            break
        start = j - 30
        while start and bars[start].time == bars[start - 1].time + DAY:
            start -= 1
        prefix = bars[start:j]
        unit = volatility(prefix, 0.5)
        band = breakout([*prefix, bars[j]], PARAMETERS)
        if band is None:
            continue
        peaks = {prefix[p.pos].time: p for p in turns(prefix, -1, DEFAULT)}
        a, b = [peaks[t] for t in band.anchors[:2]]
        high = max(a.price, b.price)
        if min(a.radius, b.radius) < 2 or max(a.radius, b.radius) < 3:
            continue
        if not band.line - band.width <= current.low <= high:
            continue
        if any(c.low <= high for c in bars[j + 1 : -1]):
            continue
        wick = min(current.open, current.close) - current.low
        if current.close <= high + 0.10 * unit or wick < 0.10 * (current.high - current.low):
            continue
        floor = band.line - band.width
        out[8] = Decision(
            "CONFIRMED",
            "wider swing pair retest",
            band.anchors,
            (high + floor) / 2,
            (high - floor) / 2,
            band.score,
            band.scale,
        )
        break
    return out
