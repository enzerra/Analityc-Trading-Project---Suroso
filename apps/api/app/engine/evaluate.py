from calendar import isleap
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, localcontext
from heapq import heappop, heappush
from statistics import mean, median
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from app.engine.matching import Signal
from app.schemas import DAY, Direction


class Match(Signal):
    id: UUID = Field(default_factory=uuid4)
    evaluation_date: date
    evaluation_price: float | None = None
    return_pct: float | None = None
    outcome: Literal["correct", "incorrect", "unresolved"] = "unresolved"
    reason: Literal["MISSING_TARGET", "OUTSIDE_PERIOD"] | None = None
    in_sample: bool = False
    conflict: bool = False


class Totals(BaseModel):
    found: int
    evaluated: int
    correct: int
    incorrect: int
    unresolved: int
    accuracy_pct: float | None


class Stats(Totals):
    mean_return_pct: float | None
    median_return_pct: float | None


class Baseline(BaseModel):
    hits: int
    days: int
    rate_pct: float | None
    difference_pp: float | None


class AnnualStats(Totals):
    baseline: Baseline


class YearPerformance(BaseModel):
    year: int
    partial: bool
    directions: dict[Direction, AnnualStats]


class Summary(BaseModel):
    bullish: Stats | None = None
    bearish: Stats | None = None
    overall: Totals | None = None
    overlap_pairs: int
    conflict_dates: int
    in_sample_count: int
    baseline: dict[Direction, Baseline] | None = Field(None, exclude_if=lambda v: v is None)
    yearly_performance: list[YearPerformance] | None = Field(None, exclude_if=lambda v: v is None)


def _movement(start_price, end_price, limit):
    """Use one strict threshold test for signals and eligible calendar days."""
    with localcontext() as ctx:
        ctx.prec = 50
        base = Decimal(str(start_price))
        diff = 100 * (Decimal(str(end_price)) - base)
        threshold = Decimal(str(limit)) * base
        direction = "bullish" if diff > threshold else "bearish" if diff < -threshold else None
        return direction, float(diff / base)


def evaluate(signal, prices, end, horizon, limit, source=None):
    target = signal.confirmation_date + horizon * DAY
    row = Match(**signal.model_dump(), evaluation_date=target)
    if source:
        row.in_sample = signal.start_date <= source[1] and target >= source[0]
    if target > end:
        row.reason = "OUTSIDE_PERIOD"
    elif prices.get(target) is None:
        row.reason = "MISSING_TARGET"
    else:
        row.evaluation_price = prices[target]
        moved, row.return_pct = _movement(signal.confirmation_price, prices[target], limit)
        row.outcome = "correct" if moved == signal.direction else "incorrect"
    return row


def stats(rows, *, overall=False):
    returns = [r.return_pct for r in rows if r.return_pct is not None]
    count = len(returns)
    correct = sum(r.outcome == "correct" for r in rows)
    values = {
        "found": len(rows),
        "evaluated": count,
        "correct": correct,
        "incorrect": count - correct,
        "unresolved": len(rows) - count,
        "accuracy_pct": round(100 * correct / count, 2) if count else None,
    }
    if overall:
        return Totals(**values)
    return Stats(
        **values,
        mean_return_pct=mean(returns) if count else None,
        median_return_pct=median(returns) if count else None,
    )


def aggregate(rows, directions):
    groups = {d: stats([r for r in rows if r.direction == d]) for d in directions}
    totals = stats(rows, overall=True)
    by_date = defaultdict(set)
    ends = []
    overlaps = 0
    for r in sorted(rows, key=lambda r: r.start_date):
        by_date[r.confirmation_date].add(r.direction)
        while ends and ends[0] < r.start_date:
            heappop(ends)
        overlaps += len(ends)
        heappush(ends, r.confirmation_date)
    conflicts = {d for d, values in by_date.items() if len(values) > 1}
    for r in rows:
        r.conflict = r.confirmation_date in conflicts
    summary = Summary(
        **groups,
        overall=totals if len(groups) == 2 else None,
        conflict_dates=len(conflicts),
        overlap_pairs=overlaps,
        in_sample_count=sum(r.in_sample for r in rows),
    )
    warnings = []
    if not rows:
        warnings.append("NO_MATCHES")
    elif totals.evaluated == 0:
        warnings.append("NO_EVALUABLE_MATCHES")
    if any(0 < group.evaluated < 30 for group in groups.values()):
        warnings.append("LOW_SAMPLE_SIZE")
    if summary.in_sample_count:
        warnings.append("IN_SAMPLE")
    if conflicts:
        warnings.append("DIRECTION_CONFLICT")
    return summary, warnings


def _baseline(totals, hits, days):
    n = totals.evaluated
    return Baseline(
        hits=hits,
        days=days,
        rate_pct=round(100 * hits / days, 2) if days else None,
        # Subtract the two exact ratios before rounding either one.
        difference_pp=round(100 * (totals.correct * days - hits * n) / (days * n), 2)
        if days and n
        else None,
    )


def market_context(summary, rows, prices, eligible_dates, directions, start, end, horizon, limit):
    """Group by confirmation day D, even if the target closes in the next year."""
    coverage = Counter(d.year for d in prices)
    days = Counter()
    hits = defaultdict(Counter)
    for d in eligible_dates:
        target = d + horizon * DAY
        if target > end or target not in prices:
            continue
        moved, _ = _movement(prices[d], prices[target], limit)
        days[d.year] += 1
        if moved:
            hits[moved][d.year] += 1

    events = defaultdict(list)
    for row in rows:
        events[row.confirmation_date.year, row.direction].append(row)
    years = []
    for year in range(start.year, end.year + 1):
        groups = {}
        for side in directions:
            totals = stats(events[year, side], overall=True)
            groups[side] = AnnualStats(
                **totals.model_dump(), baseline=_baseline(totals, hits[side][year], days[year])
            )
        years.append(
            YearPerformance(
                year=year, partial=coverage[year] < 365 + isleap(year), directions=groups
            )
        )
    summary.yearly_performance = years
    summary.baseline = {
        side: _baseline(getattr(summary, side), sum(hits[side].values()), sum(days.values()))
        for side in directions
    }
