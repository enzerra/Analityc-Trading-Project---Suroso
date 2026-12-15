"""SOL/USD Bullish Retest. Compare v1 and v2 on the same closed 38-day window."""

from itertools import combinations
from math import isclose

from recognition316.core import Decision, reject
from recognition316.inputs import DAY
from stage1.engine import DEFAULT, turns, volatility

from . import retest_shape

NAME = "retest-tight-v2"


def tight_breakout(past, broken):
    """Select one band from 30 pre-break candles. Never use D to pick the pair."""
    unit = volatility(past, 0.5)
    if unit <= 0 or broken.close - broken.open < 0.35 * unit:
        return None
    candidates = []
    for a, b in combinations(turns(past, -1, DEFAULT), 2):
        gap = b.pos - a.pos
        if gap < 2 or max(a.radius, b.radius) < 3:
            continue
        low, high = sorted((a.price, b.price))
        if high - low > 0.25 * unit or broken.close < high + 0.25 * unit:
            continue
        if max(c.high for c in past[a.pos :]) > high:
            continue
        if min(c.low for c in past[a.pos + 1 : b.pos]) >= low - 0.75 * unit:
            continue
        # Closely spaced highs must have two separate visible upper wicks.
        if gap == 2 and any(
            c.high - max(c.open, c.close) < 0.25 * unit for c in (past[a.pos], past[b.pos])
        ):
            continue
        # Prefer the highest intact level, then peaks with broader support and separation.
        rank = (high, min(a.radius, b.radius), gap, b.pos)
        candidates.append((rank, a, b))
    if not candidates:
        return None
    _, a, b = max(candidates, key=lambda item: item[0])
    return a, b, unit


def direct_touch(window):
    """The fallback only applies the day after the breakout, so D is the first test."""
    past, broken, d = window[-32:-2], window[-2], window[-1]
    band = tight_breakout(past, broken)
    if not band:
        return None
    a, b, unit = band
    low, high = sorted((a.price, b.price))
    floor = low - 0.20 * unit
    top = high + 0.10 * unit
    compact = b.pos - a.pos == 2
    minimum = high + 0.35 * unit if compact else top
    if not floor <= d.low <= high or d.close <= minimum or isclose(d.close, minimum, rel_tol=1e-12):
        return None
    if min(d.close, d.open) - d.low < 0.15 * unit or d.close - d.low < 0.30 * (d.high - d.low):
        return None
    return Decision(
        "CONFIRMED",
        "compact highs with two rejections" if compact else "direct retest of tight highs",
        (past[a.pos].time, past[b.pos].time, broken.time),
        (top + floor) / 2,
        (top - floor) / 2,
        scale=max(a.radius, b.radius),
    )


def refine(window, prior):
    if prior.state != "CONFIRMED":
        return direct_touch(window) or prior
    # Apply the same minimum reaction even when an older fallback classified a
    # near miss as a touch. A real touch of the higher high is unaffected.
    a, b, j = [(t - window[0].time) // DAY for t in prior.anchors]
    d = window[-1]
    peak = max(window[a].high, window[b].high)
    if d.low > peak:
        unit = volatility(window[j - 30 : j], 0.5)
        if (
            window[j].close - peak < 0.25 * unit
            or min(d.open, d.close) - d.low < 0.15 * unit
            or d.close - d.low < 0.25 * (d.high - d.low)
        ):
            return reject("weak reaction without direct contact")
    return prior


def classify(window, *, asof):
    _, prior = retest_shape.classify(window, asof=asof)
    return prior, refine(window, prior)
