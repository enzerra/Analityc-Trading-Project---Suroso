"""Confirm a retest after a previously broken support level is reclaimed."""

from recognition316.core import Decision
from recognition316.inputs import DAY
from stage1.engine import DEFAULT, turns, volatility

from .support_response import latest as previous


def restored_low(bars, u, allow_shallow=False):
    past = bars[:-1]
    d = bars[-1]
    span = d.high - d.low
    wick = min(d.open, d.close) - d.low
    gain = d.close - d.low
    body = d.close - d.open
    strong_body = body >= 0.55 * u and gain >= 0.76 * span
    long_wick = wick >= 0.62 * u and gain >= 0.54 * span
    shallow_body = allow_shallow and body >= 0.60 * u and gain >= 0.68 * span
    if not (strong_body or long_wick or shallow_body):
        return None
    pivots = turns(past, 1, DEFAULT)
    for p in reversed(pivots):
        level = p.price
        offset = (d.low - level) / u
        if d.close < level + 0.54 * u:
            continue
        path = past[p.pos + 1 :]
        prior_close = (path[-1].close - level) / u
        similar = [
            q
            for q in pivots
            if abs(p.pos - q.pos) >= 3
            and abs(q.price - level) <= 0.18 * u
            and max(p.radius, q.radius) >= 2
        ]
        sharp_local = (
            len(path) <= 4
            and -0.56 <= offset <= 0.10
            and prior_close >= 0.10
            and strong_body
            and wick >= 0.45 * u
            and gain >= 1.0 * u
        )
        if sharp_local:
            return Decision(
                "CONFIRMED",
                "strong local floor recovery",
                (past[p.pos].time, d.time),
                level,
                0.18 * u,
                None,
                p.radius,
            )
        if not -0.25 <= offset <= 0.18 or (p.radius < 2 and not similar):
            continue
        closing_break = (level - min(c.close for c in path)) / u
        rebound = (max(c.close for c in path) - level) / u
        shallow = (
            shallow_body
            and closing_break <= 0.04
            and offset <= 0.02
            and prior_close >= -0.04
            and p.radius >= 2
            and rebound >= 0.95
        )
        recent_low = (past[-1].low - level) / u
        restored = closing_break >= 0.15 and prior_close >= -0.02 and rebound > 1.10
        # A prior breakdown requires direct evidence that price has tested the reclaimed floor.
        paired = (
            any(q.pos >= len(past) - 4 for q in similar)
            and offset <= -0.05
            and body >= 0.85 * u
            and abs(recent_low) <= 0.40
            and prior_close < 0.10
        )
        retouch = (
            strong_body
            and abs(offset) <= 0.05
            and abs(recent_low) <= 0.08
            and d.close - d.open >= u
        )
        prior_sweep = (
            strong_body
            and 0.06 <= offset
            and recent_low <= -0.30
            and prior_close >= 0.20
            and d.close > level + 0.85 * u
            and p.radius >= 2
            and past[-2].close >= level + 0.15 * u
        )
        if shallow or (restored and (paired or retouch or prior_sweep)):
            return Decision(
                "CONFIRMED",
                "retested restored support",
                (past[p.pos].time, d.time),
                level,
                0.18 * u,
                None,
                p.radius,
            )
    return None


def latest(rows, *, asof):
    result = previous(rows, asof=asof)
    z = result[4]
    if z.state == "CONFIRMED":
        return result
    bars = rows[-38:]
    start = len(bars) - 1
    while start > 0 and bars[start].time - bars[start - 1].time == DAY:
        start -= 1
    bars = bars[max(0, start) :]
    if len(bars) < 31:
        return result
    unit = volatility(bars[:-1], 0.5)
    if unit > 0:
        result[4] = restored_low(bars, unit, z.reason == "prior day closed below floor") or z
    return result
