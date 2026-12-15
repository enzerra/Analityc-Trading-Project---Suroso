"""Third round. Reject weak inside moves and recognize a precise, intact wick retouch."""

from recognition316.core import Decision, reject
from recognition316.inputs import DAY
from stage1.engine import DEFAULT, turns, volatility

from .revised import latest as second


def refine(bars, k, initial):
    past = bars[:-1]
    d = bars[-1]
    unit = volatility(past, 0.5)
    span = d.high - d.low
    if unit <= 0 or span <= 0:
        return reject("flat range")
    sign = 1 if k == 4 else -1

    def edge(c):
        return c.low if k == 4 else -c.high

    tip = edge(d)
    close = sign * d.close
    recent = min(edge(c) for c in past[-4:])
    recovery = close - tip
    if span < 0.5 * unit or tip > recent + 0.38 * unit:
        return reject("small or displaced response")
    if initial.state == "CONFIRMED":
        if (span < 0.70 * unit and recovery < 0.35 * unit) or (
            initial.scale == 1 and recovery < 0.55 * unit
        ):
            return reject("weak recovery")
        return initial
    # A clear wick at the exact defended price may close below the usual recovery fraction.
    wick = min(close, sign * d.open) - tip
    if wick < 0.25 * unit or recovery < max(0.55 * unit, 0.4 * span):
        return initial
    for pivot in reversed(turns(past, sign, DEFAULT)):
        level = sign * pivot.price
        reach = {1: 0.12, 2: 0.22, 3: 0.38, 5: 0.42}[pivot.radius]
        if not -0.12 * unit <= tip - level <= reach * unit or close <= level + 0.10 * unit:
            continue
        path = past[pivot.pos + 1 :]
        if min(edge(c) for c in path) < level - 0.18 * unit:
            continue
        if min(sign * c.close for c in path) <= level or sign * past[-1].close <= tip:
            continue
        if max(sign * c.close for c in path) < level + 0.45 * unit:
            continue
        return Decision(
            "CONFIRMED",
            "precise retouch",
            (past[pivot.pos].time, d.time),
            pivot.price,
            reach * unit,
            None,
            pivot.radius,
        )
    return initial


def latest(rows, *, asof):
    result = second(rows, asof=asof)
    bars = rows[-38:]
    if len(bars) < 31 or bars[-1].time - bars[-31].time != 30 * DAY:
        return result
    while bars[-1].time - bars[0].time != (len(bars) - 1) * DAY:
        bars = bars[1:]
    for k in (4, 5):
        result[k] = refine(bars, k, result[k])
    return result
