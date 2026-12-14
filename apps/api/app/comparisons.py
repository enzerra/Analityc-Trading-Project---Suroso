"""Read-only comparisons of completed backtests. Never run a new scan here."""

from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel
from sqlalchemy import select

from app.engine.evaluate import Match, Summary, aggregate
from app.engine.matching import lengths
from app.engine.presets import METHOD_PROFILES, PRESET, eligible, lookback
from app.errors import ApiError, invalid
from app.market import MarketSeries
from app.runs import RunConfig, read_run
from app.schemas import DAY
from app.session import Owner
from app.strategy import PatternSnapshot
from app.tables import matches, run_patterns, runs

router = APIRouter()


class ComparisonItem(BaseModel):
    run_id: UUID
    strategy_id: UUID
    name: str
    eligible_days: int
    full: Summary
    full_warnings: list[str]
    common: Summary
    common_warnings: list[str]


class Comparison(BaseModel):
    dataset_hash: str
    engine_version: str
    common_dates: list[date]
    items: list[ComparisonItem]


def signature(row):
    cfg = RunConfig(**row.config)
    return (
        row.dataset_hash,
        row.engine_version,
        cfg.coin_id,
        cfg.timeframe,
        cfg.start_date,
        cfg.end_date,
        cfg.horizon_days,
        cfg.min_move_pct,
        cfg.algorithm,
        cfg.similarity_threshold,
        cfg.directions,
    )


@router.get("/comparisons")
def compare(
    request: Request, owner: Owner, run_id: Annotated[list[UUID], Query(min_length=2, max_length=9)]
) -> Comparison:
    if len(set(run_id)) != len(run_id):
        raise invalid("run_id")
    with request.app.state.db.begin() as conn:
        rows = [read_run(conn, owner, rid) for rid in run_id]
        if any(r.status != "completed" for r in rows):
            raise ApiError(409, "RUN_NOT_COMPLETE", "Semua pengujian perlu selesai.")
        if len({r.strategy_id for r in rows}) != len(rows):
            raise invalid("run_id")
        first = rows[0]
        key = signature(first)
        if any(signature(r) != key for r in rows[1:]):
            raise ApiError(409, "INCOMPATIBLE_RUNS", "Samakan data, mesin dan parameter pengujian.")
        cfg = RunConfig(**first.config)
        series = MarketSeries.model_validate(
            conn.scalar(select(runs.c.dataset_snapshot).where(runs.c.id == first.id))
        )
        dates = {b.date for b in series.bars}
        common = {d for d in dates if d + DAY * cfg.horizon_days in dates}
        calendars = {}
        for r in rows:
            data = conn.scalar(
                select(run_patterns.c.pattern_snapshot)
                .where(run_patterns.c.backtest_id == r.id)
                .order_by(run_patterns.c.direction)
                .limit(1)
            )
            pattern = PatternSnapshot.model_validate(data)
            if pattern.type != "builtin":
                raise invalid("run_id")
            # Both directions in each immutable family have identical history requirements.
            prior = (
                min(lengths(pattern.duration_days)) - 1
                if r.engine_version == "1.0.0"
                else lookback(pattern.rule_type, METHOD_PROFILES.get(r.engine_version, PRESET))
            )
            days = eligible(series.bars, prior)
            calendars[r.id] = (pattern.name, len(days))
            common.intersection_update(days)
        items = []
        for r in rows:
            name, coverage = calendars[r.id]
            events = [
                Match(**m)
                for m in conn.execute(select(matches).filter_by(backtest_id=r.id)).mappings()
                if m["confirmation_date"] in common
            ]
            summary, warnings = aggregate(events, cfg.directions)
            items.append(
                ComparisonItem(
                    run_id=r.id,
                    strategy_id=r.strategy_id,
                    name=name,
                    eligible_days=coverage,
                    full=r.summary,
                    full_warnings=r.warnings,
                    common=summary,
                    common_warnings=warnings,
                )
            )
        return Comparison(
            dataset_hash=first.dataset_hash,
            engine_version=first.engine_version,
            common_dates=sorted(common),
            items=items,
        )
