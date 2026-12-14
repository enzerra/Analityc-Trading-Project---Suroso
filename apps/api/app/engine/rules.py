from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas import DAY


class Level(BaseModel):
    date: date
    price: float


class Pivot(Level):
    kind: Literal["peak", "trough"]
    confirmed_on: date | None = Field(default=None, exclude_if=lambda v: v is None)


class Zone(BaseModel):
    center: float
    half_width: float
    lower: float
    upper: float


class CandleSize(BaseModel):
    date: date
    body: float
    upper_wick: float
    lower_wick: float
    span: float


def absent(value):
    return value is None


class Evidence(BaseModel):
    pivots: list[Pivot] = []
    neckline: list[Level] = []
    dc_step: float | None = Field(default=None, exclude_if=lambda v: v is None)
    rule: str | None = Field(None, exclude_if=absent)
    reason: str | None = Field(None, exclude_if=absent)
    zone: Zone | None = Field(None, exclude_if=absent)
    breakout_date: date | None = Field(None, exclude_if=absent)
    candles: list[CandleSize] | None = Field(None, exclude_if=absent)


class DoubleRules(BaseModel, frozen=True, extra="forbid"):
    """Frozen in the run snapshot, independent of later server settings."""

    method: Literal["directional_change"]
    reversal_fraction: float = Field(gt=0, le=1)
    symmetry_fraction: float = Field(ge=0, lt=1)


V3_DOUBLE = DoubleRules(
    method="directional_change", reversal_fraction=1 / 8, symmetry_fraction=1 / 4
)


def directional_changes(values, step):
    """Yield (extreme, kind, confirmation) for this window's fixed reversal size."""
    high = low = trend = 0
    for i, price in enumerate(values[1:], 1):
        if trend >= 0 and price > values[high]:
            high = i
        if trend <= 0 and price < values[low]:
            low = i
        if trend >= 0 and values[high] - price >= step:
            if high:
                yield high, "peak", i
            trend, low = -1, i
        elif trend <= 0 and price - values[low] >= step:
            if low:
                yield low, "trough", i
            trend, high = 1, i


def confirm_double(
    rule: str, values: list[float], start: date, rules: DoubleRules
) -> Evidence | None:
    """Use the original closes. D can confirm a pivot but cannot change the step."""
    prior = values[:-1]
    step = (max(prior) - min(prior)) * rules.reversal_fraction
    if not step:
        return None
    turns = list(directional_changes(values, step))[-3:]
    bullish = rule == "double_bottom"
    if len(turns) != 3 or turns[0][1] != ("trough" if bullish else "peak"):
        return None
    first, neck, last = [values[i] for i, _, _ in turns]
    span = max(first, neck, last) - min(first, neck, last)
    if abs(first - last) > rules.symmetry_fraction * span:
        return None
    sign = 1 if bullish else -1
    if sign * (values[-1] - neck) <= 0:
        return None
    if any(sign * (p - neck) > 0 for p in values[turns[-1][0] : -1]):
        return None
    end = start + (len(values) - 1) * DAY
    return Evidence(
        dc_step=step,
        pivots=[
            Pivot(date=start + i * DAY, kind=k, price=values[i], confirmed_on=start + j * DAY)
            for i, k, j in turns
        ],
        neckline=[Level(date=d, price=neck) for d in (end - DAY, end)],
    )


def pivots(values):
    points = []
    for i in range(1, len(values) - 1):
        left, mid, right = values[i - 1 : i + 2]
        if left < mid > right:
            kind = "peak"
        elif left > mid < right:
            kind = "trough"
        else:
            continue
        if points and points[-1][1] == kind:
            last = values[points[-1][0]]
            if (kind == "peak" and mid <= last) or (kind == "trough" and mid >= last):
                continue
            points.pop()
        points.append((i, kind))
    return points


def confirm(
    rule: str, values: list[float], start: date, *, adaptive: bool = False
) -> Evidence | None:
    bullish = rule in ("double_bottom", "inverse_head_shoulders")
    size = 3 if rule.startswith("double") else 5
    recent = pivots(values)[-size:]
    if len(recent) < size or recent[0][1] != ("trough" if bullish else "peak"):
        return None
    first, last = recent[0][0], recent[-1][0]
    if adaptive:
        # A breakout or pre-pattern spike must not inflate the tolerance.
        levels = [values[i] for i, _ in recent]
        tolerance = (max(levels) - min(levels)) / 8
    else:
        tolerance = 0.05 * (max(values) - min(values))
    if abs(values[first] - values[last]) > tolerance:
        return None
    sign = 1 if bullish else -1
    base = recent[1][0]
    slope = 0.0
    if size == 5:
        head = values[recent[2][0]]
        if any(sign * (head - values[i]) >= 0 for i in (first, last)):
            return None
        other = recent[3][0]
        slope = (values[other] - values[base]) / (other - base)

    def line(i):
        return values[base] + slope * (i - base)

    end = len(values) - 1
    if sign * (values[end] - line(end)) <= 0:
        return None
    if any(sign * (values[i] - line(i)) > 0 for i in range(last, end)):
        return None
    return Evidence(
        pivots=[Pivot(date=start + i * DAY, price=values[i], kind=k) for i, k in recent],
        neckline=[Level(date=start + i * DAY, price=line(i)) for i in (end - 1, end)],
    )
