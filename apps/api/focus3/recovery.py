"""Additional confirmations at an established floor. Other rules remain locked."""

from recognition316.core import Decision
from recognition316.inputs import DAY
from stage1.engine import DEFAULT, turns, volatility

from .finalist import latest as previous


def latest(rows, *, asof):
    out = previous(rows, asof=asof)
    if out[4].state == "CONFIRMED" or len(rows) < 31:
        return out
    bars = rows[-38:]
    start = len(bars) - 1
    while start and bars[start].time - bars[start - 1].time == DAY:
        start -= 1
    past = bars[start:-1]
    if len(past) < 30:
        return out
    d = bars[-1]
    u = volatility(past, 0.5)
    span = d.high - d.low
    if u <= 0 or span < 0.5 * u or d.low >= past[-1].close:
        return out
    wick = (min(d.close, d.open) - d.low) / u
    gain = (d.close - d.low) / u
    for p in reversed(turns(past, 1, DEFAULT)):
        if p.radius < 2:
            continue
        path = past[p.pos + 1 :]
        delta = (d.low - p.price) / u
        if min(c.close for c in path) <= p.price or max(c.close for c in path) < p.price + 0.5 * u:
            continue
        dip = (p.price - min(c.low for c in path)) / u
        if dip > 0.75:
            continue
        # A deep sweep today requires an unbroken major low and a decisive lower shadow.
        sweep = (
            p.radius == 5
            and dip <= 0.1
            and -0.8 <= delta < -0.2
            and wick >= 0.6
            and gain >= 1
            and d.close > p.price + 0.25 * u
        )
        touch = (
            abs(delta) <= 0.18
            and gain >= 0.32
            and d.close >= p.price + 0.2 * u
            and (wick >= 0.18 or gain >= 0.8)
        )
        if (sweep or touch) and d.close - d.low >= 0.55 * span:
            out[4] = Decision(
                "CONFIRMED",
                "sweep reclaimed" if sweep else "held closing floor",
                (past[p.pos].time, d.time),
                p.price,
                0.18 * u,
                None,
                p.radius,
            )
            break
    return out
