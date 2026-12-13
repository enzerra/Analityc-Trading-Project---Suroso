from datetime import date
from typing import Literal

from pydantic import BaseModel

from app.schemas import DAY


class Level(BaseModel):
    date: date
    price: float


class Pivot(Level):
    kind: Literal["peak", "trough"]


class Evidence(BaseModel):
    pivots: list[Pivot] = []
    neckline: list[Level] = []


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
