"""Recognize a confirmed response at a floor after a local undercut."""

from recognition316.core import Decision, reject
from recognition316.inputs import DAY
from stage1.engine import DEFAULT, turns, volatility

from .support_reclaim import latest as previous


def level_response(bars, u):
    past = bars[:-1]
    d = bars[-1]
    body = (d.close - d.open) / u
    wick = (min(d.close, d.open) - d.low) / u
    gain = (d.close - d.low) / u
    lows = turns(past, 1, DEFAULT)
    for p in reversed(lows):
        level = p.price
        distance = (d.low - level) / u
        if not -0.17 <= distance <= 0.18:
            continue
        path = past[p.pos + 1 :]
        separation = (max(c.close for c in path) - level) / u
        recent = (past[-1].close - level) / u
        if recent < -0.04 or min(c.close for c in path) < level - 0.16 * u:
            continue
        if min(c.low for c in path) < level - 0.75 * u:
            continue
        double_test = abs(d.low - past[-1].low) <= 0.06 * u
        fresh = p.radius == 1 and len(path) <= 4 and abs(distance) <= 0.06 and separation >= 0.65
        sustained = p.radius == 1 and double_test and separation >= 1.8 and recent >= 0.25
        sharp_body = body >= 1.0 and gain >= 0.74 * (d.high - d.low) / u and (fresh or sustained)
        clear_wick = (
            p.radius >= 2
            and wick >= 0.50
            and gain >= 0.64
            and recent >= 0.30
            and separation >= 0.90
        )
        repeated = any(
            abs(p.pos - q.pos) >= 3
            and abs(q.price - level) <= 0.16 * u
            and max(p.radius, q.radius) >= 3
            for q in lows
        )
        retest = (
            repeated
            and abs(distance) <= 0.08
            and wick >= 0.19
            and body >= 0.24
            and gain >= 0.50
            and separation >= 1.2
        )
        if sharp_body or clear_wick or retest:
            return Decision(
                "CONFIRMED",
                "clear response at defended low",
                (past[p.pos].time, d.time),
                level,
                0.18 * u,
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
    u = volatility(bars[:-1], 0.5)
    if u <= 0:
        return result
    d = bars[-1]
    z = result[4]
    if z.state == "CONFIRMED":
        if z.reason == "defended floor recovery" and bars[-2].close < z.line:
            result[4] = reject("prior day closed below floor")
        elif (
            z.scale < 4
            and z.reason != "wick sweep reclaimed"
            and d.open - d.close > 0.45 * u
            and d.close - d.low < 0.44 * (d.high - d.low)
        ):
            result[4] = reject("selloff closed weakly")
        elif (
            z.scale == 1
            and (z.anchors[0] - bars[0].time) // DAY >= 35
            and d.high < max(c.low for c in bars[-6:-3])
            and not any(
                p.pos < len(bars) - 6 and abs(p.price - z.line) <= 0.22 * u
                for p in turns(bars[:-1], 1, DEFAULT)
            )
        ):
            result[4] = reject("minor floor in a fresh decline")
    else:
        result[4] = level_response(bars, u) or z
    return result
