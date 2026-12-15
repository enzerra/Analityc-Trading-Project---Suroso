"""Support and resistance confirmation against defended, observable prices."""

from recognition316.core import Decision, reject
from recognition316.inputs import DAY
from stage1.engine import DEFAULT, turns, volatility

from .recovery import latest as previous


def support_recovery(bars, unit, wick, gain):
    past = bars[:-1]
    d = bars[-1]
    if wick < 0.18 or gain < 0.85 or d.close - d.open < 0.60 * unit:
        return None
    for pivot in reversed(turns(past, 1, DEFAULT)):
        if pivot.radius < 3 or abs(d.low - pivot.price) > 0.10 * unit:
            continue
        level = pivot.price
        path = past[pivot.pos + 1 :]
        if min(c.close for c in path) < level - 0.12 * unit:
            continue
        if min(c.low for c in path) < level - 1.30 * unit:
            continue
        if past[-1].close < level + 0.10 * unit:
            continue
        if max(c.close for c in path) < level + 0.85 * unit or d.close < level + 0.70 * unit:
            continue
        return Decision(
            "CONFIRMED",
            "restored floor retest",
            (past[pivot.pos].time, d.time),
            level,
            0.10 * unit,
            None,
            pivot.radius,
        )
    return None


def latest(rows, *, asof):
    out = previous(rows, asof=asof)
    bars = rows[-38:]
    start = len(bars) - 1
    while start > 0 and bars[start].time - bars[start - 1].time == DAY:
        start -= 1
    bars = bars[max(0, start) :]
    if len(bars) < 31:
        return out
    d = bars[-1]
    unit = volatility(bars[:-1], 0.5)
    if unit <= 0:
        return out

    wick = (min(d.open, d.close) - d.low) / unit
    gain = (d.close - d.low) / unit
    support = out[4]
    if support.state == "CONFIRMED":
        delta = (d.low - support.line) / unit
        pivot = (support.anchors[0] - bars[0].time) // DAY
        separation = (max(c.close for c in bars[pivot + 1 : -1]) - support.line) / unit
        displaced = (d.low - min(c.low for c in bars[-5:-1])) / unit
        if (
            (delta > 0.22 and (separation < 1.10 or wick < 0.30))
            or (support.scale < 2 and wick < 0.45 and separation < 0.50)
            or (wick < 0.22 and gain < 0.85 and (separation < 1.05 or displaced > 0.20))
        ):
            out[4] = reject("support contact or recovery too weak")
    else:
        out[4] = support_recovery(bars, unit, wick, gain) or support

    resistance = out[5]
    if resistance.state == "CONFIRMED":
        delta = (resistance.line - d.high) / unit
        wick = (d.high - max(d.open, d.close)) / unit
        gain = (d.high - d.close) / unit
        pivot = (resistance.anchors[0] - bars[0].time) // DAY
        separation = (resistance.line - min(c.close for c in bars[pivot + 1 : -1])) / unit
        if delta > 0.10 and wick < 0.30 and gain < 0.85 and separation < 2.0:
            out[5] = reject("resistance approached without a convincing rejection")
    return out
