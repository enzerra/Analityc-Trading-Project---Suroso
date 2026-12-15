"""One closed daily candle. Keep 3.1.5 intact and expose a symmetric research rule."""

from datetime import UTC, datetime, time, timedelta
from math import isfinite

from app.engine.presets import METHOD_PROFILES, candle, dimensions
from app.market import Bar

CONTROL = "3.1.5"
NAME = "pin-wick-v1"
RULES = ("bullish_pin_bar", "bearish_pin_bar")


def classify(bar: Bar, *, asof: datetime) -> tuple[str | None, str | None]:
    """Return (3.1.5, candidate) using only this day's OHLC. None means no signal."""
    expected = datetime.combine(bar.date + timedelta(days=1), time.min, UTC)
    if asof.utcoffset() is None or bar.close_at != expected or expected > asof:
        raise ValueError("Expected a completed UTC day")
    if not all(isfinite(v) for v in (bar.open, bar.high, bar.low, bar.close)) or not (
        0 < bar.low <= min(bar.open, bar.close) <= max(bar.open, bar.close) <= bar.high
    ):
        raise ValueError("Invalid OHLC")
    body, upper, lower, span = dimensions(bar)
    if upper == lower:
        return None, None
    bullish = lower > upper
    rule = RULES[0 if bullish else 1]
    if candle([bar], 0, rule, bullish, METHOD_PROFILES[CONTROL]) is not None:
        return rule, rule
    # Near the old short-wick cutoff, require stronger evidence on the other side.
    # Products of exact decimal prices keep equality at 4%, 1/3, 70% and 20% inclusive.
    long, short = (lower, upper) if bullish else (upper, lower)
    if (
        body > 0
        and 25 * body >= span
        and 3 * body <= span
        and 10 * long >= 7 * span
        and 5 * short <= span
    ):
        return None, rule
    return None, None
