"""Read support from defended closes when a candle has a strong recovery."""

from recognition316.core import Decision, reject
from recognition316.inputs import DAY
from stage1.engine import DEFAULT, turns, volatility

from .shadow_wick import latest as previous


def defended_floor(bars, unit):
    past = bars[:-1]
    d = bars[-1]
    gain = d.close - d.low
    body = d.close - d.open
    if d.high - d.low < 0.50 * unit or body < 0.25 * unit:
        return None
    lows = turns(past, 1, DEFAULT)
    for p in reversed(lows):
        level = p.price
        offset = (d.low - level) / unit
        if not -0.25 <= offset <= 0.18 or d.close < level + 0.50 * unit:
            continue
        path = past[p.pos + 1 :]
        if min(c.close for c in path) < level - 0.10 * unit:
            continue
        separation = (max(c.close for c in path) - level) / unit
        if separation < 0.95:
            continue
        shadow = (level - min(c.low for c in path)) / unit
        displaced = (d.low - min(c.low for c in past[-4:])) / unit
        if displaced > 0.22 and shadow <= 0.45 and separation < 1.60:
            continue
        repeated = any(
            abs(q.pos - p.pos) >= 3
            and abs(q.price - level) <= 0.20 * unit
            and max(c.close for c in past[min(q.pos, p.pos) + 1 : max(q.pos, p.pos)])
            >= level + 0.5 * unit
            for q in lows
        )
        recovered = (
            body >= 0.60 * unit
            and gain >= 0.75 * unit
            and gain >= 0.65 * (d.high - d.low)
            and (repeated or (p.radius >= 2 and (shadow > 0.45 or offset < -0.14)))
        )
        clean = (
            p.radius >= 3
            and shadow <= 0.30
            and path[-1].close >= level + 0.22 * unit
            and gain >= 0.45 * unit
            and min(d.open, d.close) - d.low >= 0.12 * unit
        )
        if (recovered and shadow <= 1.40) or clean:
            return Decision(
                "CONFIRMED",
                "defended floor recovery",
                (past[p.pos].time, d.time),
                level,
                0.18 * unit,
                None,
                p.radius,
            )
    return None


def latest(rows, *, asof):
    result = previous(rows, asof=asof)
    bars = rows[-38:]
    start = len(bars) - 1
    while start > 0 and bars[start].time - bars[start - 1].time == DAY:
        start -= 1
    bars = bars[max(0, start) :]
    if len(bars) < 31:
        return result
    unit = volatility(bars[:-1], 0.5)
    if unit <= 0:
        return result
    d = bars[-1]
    z = result[4]
    if z.state != "CONFIRMED":
        result[4] = defended_floor(bars, unit) or z
    elif (
        z.reason == "wick sweep reclaimed"
        and d.close < d.open
        and d.close < z.line + 0.32 * unit
        and d.high - d.low < 1.5 * unit
    ):
        result[4] = reject("weak close after support sweep")
    return result
