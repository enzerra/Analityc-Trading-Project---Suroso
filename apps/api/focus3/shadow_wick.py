"""Confirm a wick through an intact level when the candle closes back inside."""

from recognition316.core import Decision
from recognition316.inputs import DAY
from stage1.engine import DEFAULT, turns, volatility

from .shadow_refine import latest as previous


def sweep(bars, k):
    support = k == 4
    sign = 1 if support else -1
    past = bars[:-1]
    d = bars[-1]
    unit = volatility(past, 0.5)
    if unit <= 0:
        return None
    tip = d.low if support else -d.high
    close = sign * d.close
    wick = (min(sign * d.open, close) - tip) / unit
    if wick < (0.65 if support else 0.35):
        return None
    for p in reversed(turns(past, sign, DEFAULT)):
        level = sign * p.price
        penetration = (level - tip) / unit
        if not 0.035 <= penetration <= 0.70:
            continue
        path = past[p.pos + 1 :]
        if min(sign * c.close for c in path) < level or sign * past[-1].close <= level:
            continue
        if min(c.low if support else -c.high for c in path) < level - 0.10 * unit:
            continue
        separating = (max(sign * c.close for c in path) - level) / unit
        if separating < 0.45 or (p.radius < 2 and (support or len(path) > 3)):
            continue
        if close < level + (0.20 if support else 0.05) * unit:
            continue
        return Decision(
            "CONFIRMED",
            "wick sweep reclaimed",
            (past[p.pos].time, d.time),
            p.price,
            0.10 * unit,
            None,
            p.radius,
        )
    return None


def latest(rows, *, asof):
    out = previous(rows, asof=asof)
    bars = rows[-38:]
    start = len(bars) - 1
    while start > 0 and bars[start].time - bars[start - 1].time == DAY:
        start -= 1
    bars = bars[max(0, start) :]
    if len(bars) >= 31:
        for k in (4, 5):
            if out[k].state != "CONFIRMED":
                out[k] = sweep(bars, k) or out[k]
    return out
