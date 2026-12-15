"""Check that a rebound-high test actually reverses on the closing candle."""

from recognition316.core import Decision, reject
from recognition316.inputs import DAY
from stage1.engine import DEFAULT, turns, volatility

from .resistance_context import latest as previous


def red_rebound(bars, unit):
    past = bars[:-1]
    d = bars[-1]
    wick = d.high - d.open
    if (
        d.open - d.close < 0.12 * unit
        or wick < 0.35 * unit
        or d.high - d.close < 0.55 * (d.high - d.low)
    ):
        return None
    for p in reversed(turns(past, -1, DEFAULT)):
        if len(past) - p.pos > 7:
            break
        h = p.price
        if not -0.22 * unit <= d.high - h <= 0.55 * unit or d.close > h - 0.40 * unit:
            continue
        path = past[p.pos + 1 :]
        if p.radius == 1 and len(path) <= 2 and wick < 0.60 * unit:
            continue
        if (
            max(c.high for c in path) > h + 0.40 * unit
            or max(c.close for c in path) > h - 0.18 * unit
        ):
            continue
        if min(c.low for c in path) > h - 0.75 * unit:
            continue
        return Decision(
            "CONFIRMED",
            "red rebound-high rejection",
            (past[p.pos].time, d.time),
            h,
            0.22 * unit,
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
    d = bars[-1]
    unit = volatility(bars[:-1], 0.5)
    if unit <= 0:
        return result
    z = result[5]
    if z.state == "CONFIRMED":
        body = d.close - d.open
        wick = d.high - max(d.open, d.close)
        if (
            body > 1.25 * unit
            and wick < 0.65 * body
            and d.close >= d.low + 0.65 * (d.high - d.low)
            and z.line - d.close < 0.70 * unit
            and d.high - z.line < 0.55 * unit
        ):
            result[5] = reject("upward continuation")
        elif (
            z.scale <= 3
            and d.high < bars[-2].high - 0.10 * unit
            and d.high - d.low < 0.9 * unit
            and d.high < z.line
        ):
            result[5] = reject("reaction inside prior candle")
    else:
        result[5] = red_rebound(bars, unit) or z
    return result
