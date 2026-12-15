"""Second round: distinguish a local turn from a prominent or repeatedly defended level."""

from itertools import combinations

from recognition316.core import Decision, reject
from recognition316.inputs import DAY, validate
from stage1.engine import DEFAULT, turns, volatility

from .engine import Retest, breakout


def reaction(bars, k):
    if len(bars) < 31:
        return reject("warmup")
    past = bars[:-1]
    d = bars[-1]
    unit = volatility(past, 0.5)
    span = d.high - d.low
    if span <= 0 or unit <= 0:
        return reject("flat range")
    sign = 1 if k == 4 else -1

    def edge(c):
        return c.low if sign == 1 else -c.high

    price = edge(d)
    close = sign * d.close
    rebound = (close - price) / span
    wick = (min(sign * d.open, close) - price) / span
    pivots = turns(past, sign, DEFAULT)
    best = None
    reason = "no nearby pivot"
    for pivot in pivots:
        level = sign * pivot.price
        delta = (price - level) / unit
        if abs(delta) > 0.60:
            continue
        intervening = past[pivot.pos + 1 :]
        if (
            min(sign * b.close for b in intervening) < level - 0.1 * unit
            or min(edge(b) for b in intervening) < level - 0.42 * unit
        ):
            reason = "breached"
            continue
        repeated = any(
            abs(other.pos - pivot.pos) >= 3
            and abs(other.price - pivot.price) <= 0.25 * unit
            and min(edge(c) for c in past[min(other.pos, pivot.pos) :]) >= level - 0.42 * unit
            for other in pivots
        )
        major = pivot.radius >= 3 or (pivot.radius >= 2 and repeated)
        reach = 0.38 if major else 0.16
        if delta > reach or delta < (-0.60 if major else -0.26):
            continue
        if close <= level + 0.08 * unit or rebound < (0.32 if major else 0.58):
            reason = "weak close"
            continue
        previous = sign * past[-1].close
        excursion = max(sign * c.close for c in past[pivot.pos :]) - level
        if previous <= max(price, level + 0.04 * unit) or excursion < 0.45 * unit:
            reason = "approach"
            continue
        if delta < -0.22 and (wick < 0.20 or rebound < 0.56):
            reason = "weak sweep"
            continue
        # A candle opening on the level can still reject it through its real body.
        if wick < 0.10 and (delta < -0.05 or rebound < (0.46 if major else 0.65)):
            reason = "no rejection wick"
            continue
        quality = 0.1 * pivot.radius + 0.15 * repeated - abs(delta) - (len(past) - pivot.pos) / 60
        if best is None or quality > best.score:
            best = Decision(
                "CONFIRMED",
                "intact pivot recovery",
                (past[pivot.pos].time, d.time),
                pivot.price,
                reach * unit,
                quality,
                pivot.radius,
            )
    return best or reject(reason)


def cleared_wick(prefix, unit, p):
    """A single excursion between two peaks is admissible only after a close over that wick."""
    past = prefix[:-1]
    d = prefix[-1]
    if d.close <= max(c.high for c in past[-20:]):
        return None
    choices = []
    for a, b in combinations(turns(past, -1, DEFAULT), 2):
        if b.pos - a.pos < 4 or min(a.radius, b.radius) < 2:
            continue
        high = max(a.price, b.price)
        low = min(a.price, b.price)
        zone = past[a.pos :]
        if high - low > p.distance * unit or max(c.close for c in zone) > high:
            continue
        spikes = [j for j in range(a.pos + 1, len(past)) if past[j].high > high + 0.35 * unit]
        if len(spikes) != 1 or spikes[0] >= b.pos:
            continue
        if not high + 0.35 * unit < max(c.high for c in zone) < min(d.close, high + unit):
            continue
        if min(c.low for c in past[a.pos + 1 : b.pos]) >= low - 0.45 * unit:
            continue
        top = high + p.pad * unit
        bottom = low - p.depth * unit
        choices.append(
            Decision(
                "FORMING",
                "cleared isolated wick",
                (past[a.pos].time, past[b.pos].time, d.time),
                (top + bottom) / 2,
                (top - bottom) / 2,
                high,
                max(a.radius, b.radius),
            )
        )
    return max(choices, key=lambda z: z.line, default=None)


def retest(bars):
    if len(bars) < 32:
        return reject("warmup")
    d = bars[-1]
    reason = "no recent breakout"
    waiting = None
    for j in range(len(bars) - 2, max(29, len(bars) - 9), -1):
        prefix = bars[j - 30 : j + 1]
        p = Retest(0.48, 0.1, 0.06, 0.32, 0.05)
        unit = volatility(prefix[:-1], 0.5)
        if unit <= 0:
            continue
        z = breakout(prefix, p) or cleared_wick(prefix, unit, p)
        if not z:
            continue
        high = z.line + z.width - p.pad * unit
        ceiling = max(c.high for c in prefix[-21:-1])
        if (
            z.reason == "pair broken"
            and ceiling > high + 0.35 * unit
            and (
                ceiling > high + 2 * unit
                or z.scale < 4
                or max(c.high for c in prefix[-13:-1]) > high + 0.35 * unit
            )
        ):
            reason = "secondary highs"
            continue
        # The close at the break bounds the expanded upper edge; no later bar sets it.
        reach = 0.15 if ceiling <= high + 0.35 * unit and z.scale >= 4 else p.pad
        top = min(high + reach * unit, bars[j].close - 0.02 * unit)
        bottom = z.line - z.width
        if any(c.low <= top for c in bars[j + 1 : -1]):
            reason = "earlier contact"
            continue
        if d.low > top:
            waiting = waiting or Decision(
                "FORMING",
                "pair broken",
                z.anchors,
                (top + bottom) / 2,
                (top - bottom) / 2,
                z.score,
                z.scale,
            )
            continue
        if d.low < bottom or d.close <= high + 0.05 * unit:
            reason = "failed first contact"
            continue
        if min(d.open, d.close) - d.low < p.wick * (d.high - d.low):
            reason = "weak retest wick"
            continue
        return Decision(
            "CONFIRMED",
            "first held pair retest",
            z.anchors,
            (top + bottom) / 2,
            (top - bottom) / 2,
            z.score,
            z.scale,
        )
    return waiting or reject(reason)


def latest(rows, *, asof):
    bars = validate(rows[-38:], DAY, asof)
    if not bars or len(bars) != min(len(rows), 38):
        raise ValueError("Expected closed history")
    start = len(bars) - 1
    while start and bars[start].time - bars[start - 1].time == DAY:
        start -= 1
    bars = bars[start:]
    return {4: reaction(bars, 4), 5: reaction(bars, 5), 8: retest(bars)}
