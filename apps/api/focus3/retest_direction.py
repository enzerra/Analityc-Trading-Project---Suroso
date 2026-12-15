"""Daily SOL/USD retests. Only confirmation-time information enters a decision."""

from dataclasses import dataclass
from datetime import date
from itertools import combinations, pairwise
from statistics import median

from app.engine.presets import METHOD_PROFILES, eligible, find_rules
from app.market import Bar
from app.schemas import DAY

CONTROL = "3.1.5"
STRICT = "retest-20"
WIDE = "retest-20-wide"
HISTORY = 37


@dataclass(frozen=True)
class Setup:
    first: date
    second: date
    breakout: date
    low: float
    high: float


def new_high(past: list[Bar], bar: Bar) -> bool:
    """Compare the breakout close with the 20 completed days *before* it."""
    return (
        len(past) >= 20
        and bar.date - past[-20].date == 20 * DAY
        and bar.close >= max(b.close for b in past[-20:])
    )


def standard(bars: list[Bar], days: set[date]):
    """Re-use 3.1.5 exactly. Do not change its zone, precedence or first-touch rule."""
    baseline, selected = {}, {}
    index = {b.date: i for i, b in enumerate(bars)}
    for _, bar, evidence in find_rules(
        bars, "bullish_retest", METHOD_PROFILES[CONTROL], days, lambda: None
    ):
        a, b = evidence.pivots
        level = evidence.zone
        j = index[evidence.breakout_date]
        setup = Setup(a.date, b.date, bars[j].date, level.lower, level.upper)
        baseline[bar.date] = setup
        if new_high(bars[j - 20 : j], bars[j]):
            selected[bar.date] = setup
    return baseline, selected


def breakout(past: list[Bar], bar: Bar) -> Setup | None:
    """Exploratory variant: one local peak and a later test, separated by a pullback."""
    unit = median(c.high - c.low for c in past[-14:])
    if unit <= 0 or bar.close <= bar.open or not new_high(past, bar):
        return None
    # Latest contact first. The second high need not be a confirmed swing.
    for j, i in combinations(reversed(range(1, len(past))), 2):
        if j - i < 3 or past[i].high < max(past[i - 1].high, past[i + 1].high):
            continue
        # A completely flat three-bar shelf has no local peak at its centre.
        if past[i - 1].high == past[i].high == past[i + 1].high:
            continue
        high = max(past[i].high, past[j].high)
        low = min(past[i].high, past[j].high)
        if high - low > 0.65 * unit or bar.close <= high + 0.25 * unit:
            continue
        if min(b.low for b in past[i + 1 : j]) > low - 0.5 * unit:
            continue
        if any(b.close > high for b in past[i:]):
            continue
        return Setup(past[i].date, past[j].date, bar.date, low - 0.32 * unit, high + 0.25 * unit)
    return None


def wide(bars: list[Bar], days: set[date]):
    out = {}
    pending = []
    for i, bar in enumerate(bars):
        if i and bar.date != bars[i - 1].date + DAY:
            pending.clear()
        if i < 30 or bar.date - bars[i - 30].date != 30 * DAY:
            continue
        keep = []
        for zone in pending:
            age = (bar.date - zone.breakout).days
            if age > 7:
                continue
            if bar.low > zone.high:
                if age < 7:
                    keep.append(zone)
            elif bar.low >= zone.low and bar.close > zone.high and bar.date in days:
                # Any touch consumes the attempt. Newest valid setup wins a tie.
                out[bar.date] = zone
        pending = keep
        found = breakout(bars[i - 30 : i], bar)
        if found:
            pending.append(found)
    return out


def detect(bars: list[Bar]):
    if any(a.date >= b.date for a, b in pairwise(bars)):
        raise ValueError("Candle dates must be unique and increasing")
    days = eligible(bars, HISTORY)
    baseline, selected = standard(bars, days)
    return days, {CONTROL: baseline, STRICT: selected, WIDE: wide(bars, days)}
