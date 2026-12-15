"""Confirm resistance with evidence that the tested high was actually defended."""

from recognition316.core import Decision
from recognition316.inputs import DAY
from stage1.engine import DEFAULT, turns, volatility

from .shadow_refine import latest as first
from .shadow_wick import sweep


def defended_high(bars):
    past = bars[:-1]
    d = bars[-1]
    unit = volatility(past, 0.5)
    if unit <= 0:
        return None
    wick = (d.high - max(d.open, d.close)) / unit
    if wick < 0.27:
        return None
    peaks = turns(past, -1, DEFAULT)
    for p in reversed(peaks):
        level = p.price
        touch = (d.high - level) / unit
        retreat = (level - d.close) / unit
        if not -0.08 <= touch <= 0.70 or retreat < 0.10:
            continue
        path = past[p.pos + 1 :]
        if past[-1].close > level - 0.25 * unit or max(c.close for c in path) > level:
            continue
        if level - min(c.close for c in path) < 0.45 * unit:
            continue
        excursion = (max(c.high for c in path) - level) / unit
        if excursion > 0.10 and (excursion > 0.50 or wick < 0.75 or retreat < 0.70):
            continue

        repeated = any(
            p.pos - q.pos >= 3
            and abs(level - q.price) <= 0.36 * unit
            and max(p.radius, q.radius) >= 2
            and min(c.low for c in past[q.pos + 1 : p.pos]) < min(level, q.price) - 0.40 * unit
            and max(c.close for c in past[q.pos + 1 : p.pos]) <= max(level, q.price)
            for q in peaks
            if q.pos < p.pos
        )
        # An old isolated price needs a clearer retest than a freshly formed pivot.
        if not repeated and len(path) > 12 and touch < 0.04 and retreat < 0.45:
            continue
        overhead = any(
            2 <= p.pos - q.pos <= 20 and q.radius >= 2 and q.price > d.high + 0.10 * unit
            for q in peaks
        )
        minor_pivot = (
            p.radius == 1
            and len(path) <= 3
            and 0.015 <= touch <= 0.12
            and retreat >= 0.24
            and wick >= 0.34
            and max(c.high for c in past[-8:]) <= d.high + 0.70 * unit
            and (overhead or wick > abs(d.open - d.close) / unit)
        )
        if repeated or (p.radius >= 2 and overhead and retreat >= 0.18) or minor_pivot:
            return Decision(
                "CONFIRMED",
                "defended resistance retest",
                (past[p.pos].time, d.time),
                level,
                0.08 * unit,
                None,
                p.radius,
            )
    return None


def latest(rows, *, asof):
    result = first(rows, asof=asof)
    bars = rows[-38:]
    start = len(bars) - 1
    while start > 0 and bars[start].time - bars[start - 1].time == DAY:
        start -= 1
    bars = bars[max(0, start) :]
    if len(bars) >= 31:
        if result[4].state != "CONFIRMED":
            result[4] = sweep(bars, 4) or result[4]
        if result[5].state != "CONFIRMED":
            result[5] = defended_high(bars) or result[5]
    return result
