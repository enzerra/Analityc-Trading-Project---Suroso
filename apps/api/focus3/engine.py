"""Closed-candle SOL/USD research rules. No production registration."""

from collections import Counter
from dataclasses import dataclass
from itertools import combinations, pairwise

from recognition316.core import Decision, reject
from recognition316.inputs import DAY, validate
from stage1.engine import DEFAULT, historical, turns, volatility

KEYS = (4, 5, 8)


@dataclass(frozen=True, slots=True)
class Response:
    reach: float = 0.28
    recovery: float = 0.25
    clearance: float = 0.10
    breach: float = 0.24
    prominence: float = 0.45
    body: float = 0.0


@dataclass(frozen=True, slots=True)
class Retest:
    distance: float = 0.45
    margin: float = 0.25
    pad: float = 0.06
    depth: float = 0.24
    wick: float = 0.10
    ceiling: int = 0


def respond(bars, k, p):
    """One-sided approach, pivot integrity and wick recovery use distinct thresholds."""
    if len(bars) < 31:
        return reject("warmup")
    sign = 1 if k == 4 else -1
    past = bars[:-1]
    d = bars[-1]
    span = d.high - d.low
    unit = volatility(past, 0.5)
    if unit <= 0 or span <= 0:
        return reject("flat range")

    def edge(c):
        return c.low if sign == 1 else -c.high

    tip = edge(d)
    end = sign * d.close
    wick = min(sign * d.open, end) - tip
    if (end - tip) < p.recovery * span:
        return reject("weak recovery")
    if wick < 0.10 * span and wick < 0.14 * unit:
        return reject("no rejection wick")
    failures = Counter()
    best = None
    for point in turns(past, sign, DEFAULT):
        start = point.pos
        base = edge(past[start])
        # A long shadow has a body-facing edge, capped to avoid credit for remote touches.
        inner = min(sign * past[start].open, sign * past[start].close)
        line = base + min((inner - base) * p.body, 0.25 * unit)
        delta = (tip - line) / unit
        if delta > p.reach or delta < -0.6:
            failures["far"] += 1
            continue
        path = past[start + 1 :]
        if (
            min(edge(b) for b in path) < base - p.breach * unit
            or min(sign * b.close for b in path) < base - 0.10 * unit
        ):
            failures["breached"] += 1
            continue
        if (
            end <= line + p.clearance * unit
            or end <= base
            or (delta < -0.25 and (wick < span * 0.30 or end - tip < span * 0.55))
        ):
            failures["weak close"] += 1
            continue
        approach = (sign * past[-1].close - line) / unit
        # A pivot can recover on its own close, before the next day's pullback.
        prominence = (max(sign * b.close for b in past[start:]) - base) / unit
        if approach < 0.04 or prominence < p.prominence or sign * past[-1].close <= tip:
            failures["approach"] += 1
            continue
        quality = (
            min(prominence, 2) * 0.18 + 0.09 * point.radius - abs(delta) - (len(past) - start) / 50
        )
        if best is None or quality > best.score:
            best = Decision(
                "CONFIRMED",
                "intact pivot recovery",
                (past[start].time, d.time),
                line * sign,
                p.reach * unit,
                quality,
                point.radius,
            )
    return best or reject(
        ", ".join(f"{reason}={count}" for reason, count in failures.items()) or "no pivot"
    )


def breakout(bars, p):
    """Choose the intact local peak pair at the close of the break, before seeing its retest."""
    past = bars[:-1]
    candle = bars[-1]
    unit = volatility(past, 0.5)
    if unit <= 0:
        return None
    best = None
    for a, b in combinations(turns(past, -1, DEFAULT), 2):
        if b.pos - a.pos < 3 or abs(a.price - b.price) > p.distance * unit:
            continue
        high = max(a.price, b.price)
        low = min(a.price, b.price)
        if candle.close <= high + max(p.margin, p.pad) * unit or candle.close <= past[-1].close:
            continue
        if p.ceiling and max(c.high for c in past[-p.ceiling :]) > high + 0.35 * unit:
            continue
        if max(c.close for c in past[a.pos :]) > high + 0.05 * unit:
            continue
        if max(c.high for c in past[a.pos :]) > high + 0.35 * unit:
            continue
        if min(c.low for c in past[a.pos + 1 : b.pos]) >= low - 0.45 * unit:
            continue
        if past[-1].close > high:
            continue
        # Prefer the uppermost recently defended shelf over a lower, already traversed level.
        score = (
            (high - candle.close) / unit
            - 0.025 * (len(past) - b.pos)
            - 0.35 * (high - low) / unit
            - 0.01 * (b.pos - a.pos)
        )
        if best is None or score > best.score:
            top = high + p.pad * unit
            bottom = low - p.depth * unit
            best = Decision(
                "FORMING",
                "pair broken",
                (past[a.pos].time, past[b.pos].time, candle.time),
                (top + bottom) / 2,
                (top - bottom) / 2,
                score,
                max(a.radius, b.radius),
            )
    return best


def pullback(bars, p):
    if len(bars) < 32:
        return reject("warmup")
    current = bars[-1]
    waiting = None
    reason = "no recent breakout"
    for i in range(len(bars) - 2, max(29, len(bars) - 9), -1):
        zone = breakout(bars[max(0, i - 30) : i + 1], p)
        if zone is None:
            continue
        top = zone.line + zone.width
        if any(c.low <= top for c in bars[i + 1 : -1]):
            reason = "earlier contact"
            continue
        if current.low > top:
            waiting = waiting or zone
            continue
        if current.low < zone.line - zone.width or current.close <= top:
            reason = "failed first contact"
            continue
        if min(current.open, current.close) - current.low < p.wick * (current.high - current.low):
            reason = "weak retest wick"
            continue
        return Decision(
            "CONFIRMED",
            "first held pair retest",
            zone.anchors,
            zone.line,
            zone.width,
            zone.score,
            zone.scale,
        )
    return waiting or reject(reason)


def baseline(rows, cfg):
    at = rows[-1].time + DAY
    result = {}

    def log(k, t, z):
        if t == at and k in KEYS:
            result[k] = z

    historical(rows, cfg, logger=log)
    return result


def latest(rows, params, *, asof, control=None):
    bars = validate(rows[-38:], DAY, asof)
    if not bars or len(bars) != min(len(rows), 38):
        raise ValueError("Expected a closed final candle")
    bars_after_gap = 0
    for i, (a, b) in enumerate(pairwise(bars)):
        if b.time - a.time != DAY:
            bars_after_gap = i + 1
    bars = bars[bars_after_gap:]
    old = {}
    if any(params[k] is None for k in KEYS):
        if control is None:
            raise ValueError("Stage 1 profile is required for control rules")
        old = baseline(bars, control)
    return {
        k: old[k]
        if params[k] is None
        else pullback(bars, params[k])
        if k == 8
        else respond(bars, k, params[k])
        for k in KEYS
    }
