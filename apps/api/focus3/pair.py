"""Check an exact first touch of a defended local pair inside the visible window."""

from recognition316.core import Decision
from recognition316.inputs import DAY
from stage1.engine import volatility

from .engine import Retest, breakout
from .recovery import latest as previous


def latest(rows, *, asof):
    out = previous(rows, asof=asof)
    if out[8].state == "CONFIRMED":
        return out
    b = rows[-38:]
    d = b[-1]
    p = Retest(0.48, 0.10, 0.06, 0.32, 0.05)
    for j in range(len(b) - 2, max(29, len(b) - 9), -1):
        if d.time - b[j - 30].time != (len(b) - j + 29) * DAY:
            break
        start = j - 30
        while start and b[start].time == b[start - 1].time + DAY:
            start -= 1
        z = breakout(b[start : j + 1], p)
        if z is None:
            continue
        u = volatility(b[j - 30 : j], 0.5)
        # Use observed highs directly so equality counts as contact even at fractional prices.
        high = max(c.high for c in b[start:j] if c.time in z.anchors[:2])
        bottom = z.line - z.width
        if z.scale < 3 or not bottom <= d.low <= high:
            continue
        if any(c.low <= high for c in b[j + 1 : -1]):
            continue
        if d.close <= high + 0.10 * u or min(d.close, d.open) - d.low < 0.10 * (d.high - d.low):
            continue
        out[8] = Decision(
            "CONFIRMED",
            "first exact retest",
            z.anchors,
            (high + bottom) / 2,
            (high - bottom) / 2,
            z.score,
            z.scale,
        )
        break
    return out
