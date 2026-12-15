"""Retest after the second rejection forms the day before breakout."""

from recognition316.core import Decision
from recognition316.inputs import DAY
from stage1.engine import DEFAULT, turns, volatility

from .retest_width import latest as previous


def latest(rows, *, asof):
    out = previous(rows, asof=asof)
    bars = rows[-38:]
    if out[8].state == "CONFIRMED" or len(bars) < 31:
        return out
    d = bars[-1]
    for j in range(len(bars) - 2, max(29, len(bars) - 9), -1):
        if d.time - bars[j - 30].time != (len(bars) - j + 29) * DAY:
            break
        lead, broken = bars[j - 1 : j + 1]
        past = bars[j - 30 : j - 1]
        unit = volatility(past + [lead], 0.5)
        if unit <= 0 or lead.high <= max(c.high for c in past[-2:]):
            continue
        if lead.high - max(lead.open, lead.close) < 0.30 * unit:
            continue
        for p in reversed(turns(past, -1, DEFAULT)):
            if p.radius < 2 or len(past) - p.pos < 4 or abs(lead.high - p.price) > 0.35 * unit:
                continue
            high = max(p.price, lead.high)
            low = min(p.price, lead.high)
            between = past[p.pos + 1 :]
            if (
                max(c.high for c in between) > high
                or min(c.low for c in between) > low - 0.50 * unit
            ):
                continue
            if broken.close <= high + 0.02 * unit or broken.close - broken.open < 0.35 * unit:
                continue
            if any(c.low <= high for c in bars[j + 1 : -1]):
                continue
            if not low - 0.32 * unit <= d.low <= high or d.close < high + 0.40 * unit:
                continue
            if min(d.open, d.close) - d.low < 0.15 * unit:
                continue
            floor = low - 0.32 * unit
            out[8] = Decision(
                "CONFIRMED",
                "last rejection before breakout",
                (past[p.pos].time, lead.time, broken.time),
                (high + floor) / 2,
                (high - floor) / 2,
                None,
                p.radius,
            )
            return out
    return out
