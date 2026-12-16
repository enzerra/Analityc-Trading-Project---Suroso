import logging
from datetime import timedelta
from time import monotonic
from typing import Literal, get_args
from uuid import UUID, uuid4

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert

from app.common import digest
from app.config import EngineVersion
from app.engine.evaluate import Summary, aggregate, evaluate, market_context
from app.engine.matching import Counts, check_time, scan
from app.engine.presets import METHOD_PROFILES, RULES, RuleProfile, eligible, lookback
from app.engine.rules import V3_DOUBLE, DoubleRules
from app.errors import ApiError, Problem, forbidden, missing
from app.market import Coverage, MarketSeries, load_series
from app.schemas import Direction, RequestKey, RunRequest, UtcTimestamp
from app.session import Owner
from app.strategy import PatternSnapshot, get_strategy, key_conflict, resolve
from app.tables import matches, run_patterns, runs

router = APIRouter(prefix="/backtests")
logger = logging.getLogger("uvicorn.error")
RUN_FIELDS = [c for c in runs.c if c.name != "dataset_snapshot"]


class RunConfig(RunRequest):
    algorithm: Literal["mae", "dtw"]
    match_mode: Literal["similarity", "rule"] = "similarity"
    rule_profile: RuleProfile | None = Field(default=None, exclude_if=lambda v: v is None)
    double_rules: DoubleRules | None = Field(default=None, exclude_if=lambda v: v is None)


class RunResult(BaseModel):
    id: UUID
    status: Literal["running", "failed", "completed"]
    strategy_id: UUID
    directions: list[Direction]
    config: RunConfig
    pattern_versions: dict[Direction, int]
    engine_version: str
    dataset_hash: str | None
    price_kind: Literal["ohlc_close"] = "ohlc_close"
    coverage: Coverage | None
    summary: Summary | None
    counts: dict[Direction, Counts]
    warnings: list[str]
    created_at: UtcTimestamp
    finished_at: UtcTimestamp | None
    error: Problem | None


def result(row):
    return RunResult(
        id=row.id,
        status=row.status,
        strategy_id=row.strategy_id,
        directions=row.config["directions"],
        config=row.config,
        pattern_versions=row.pattern_versions or {},
        engine_version=row.engine_version,
        dataset_hash=row.dataset_hash,
        coverage=row.coverage,
        summary=row.summary,
        counts=row.counts or {},
        warnings=row.warnings or [],
        created_at=row.created_at,
        finished_at=row.finished_at,
        error=row.error["problem"] if row.error else None,
    )


def expired():
    return ApiError(503, "BACKTEST_TIMEOUT", "Backtest timed out.")


def pending(row):
    return update(runs).where(
        runs.c.id == row.id, runs.c.attempt_id == row.attempt_id, runs.c.status == "running"
    )


def mark_failed(conn, row, error):
    payload = {
        "problem": error.problem.model_dump(mode="json"),
        "status": error.status,
        "retry_after": error.retry_after,
    }
    conn.execute(
        pending(row).values(status="failed", error=payload, finished_at=func.clock_timestamp())
    )


def read_run(conn, owner, rid):
    stmt = select(*RUN_FIELDS).where(runs.c.id == rid)
    row = conn.execute(stmt).first()
    if not row:
        raise missing()
    if row.owner_id != owner:
        raise forbidden()
    if row.status == "running" and row.deadline_at <= conn.scalar(select(func.clock_timestamp())):
        mark_failed(conn, row, expired())
        row = conn.execute(stmt).one()
    return row


def claim(db, owner, key, body, settings, remaining):
    config = RunConfig(
        **body.model_dump(),
        algorithm=settings.algorithm,
        double_rules=V3_DOUBLE
        if settings.matching_engine_version in ("3.0.0", *METHOD_PROFILES)
        else None,
    )
    checksum = digest(body.model_dump(mode="json"))
    with db.begin() as conn:
        stmt = (
            insert(runs)
            .values(
                id=uuid4(),
                owner_id=owner,
                strategy_id=body.strategy_id,
                idempotency_key=key,
                request_hash=checksum,
                attempt_id=uuid4(),
                status="running",
                deadline_at=func.clock_timestamp() + timedelta(seconds=remaining),
                engine_version=settings.matching_engine_version,
                config=config.model_dump(mode="json"),
            )
            .on_conflict_do_nothing(index_elements=["owner_id", "idempotency_key"])
            .returning(*RUN_FIELDS)
        )
        # Authorize before attempting the strategy FK. Never call the provider while holding a lock.
        get_strategy(conn, owner, body.strategy_id)
        row = conn.execute(stmt).first()
        if row:
            templates = resolve(conn, owner, body.strategy_id, body.directions)
            if templates[0].rule_type in RULES:
                if row.engine_version not in METHOD_PROFILES:
                    raise ApiError(422, "UNSUPPORTED_METHOD", "This method requires engine 3.1.x.")
                config.match_mode = "rule"
                config.rule_profile = METHOD_PROFILES[row.engine_version]
                row = conn.execute(
                    pending(row)
                    .values(config=config.model_dump(mode="json"))
                    .returning(*RUN_FIELDS)
                ).one()
            return row, templates
        rid = conn.scalar(select(runs.c.id).filter_by(owner_id=owner, idempotency_key=key))
        previous = read_run(conn, owner, rid)
    if previous.request_hash != checksum:
        raise key_conflict()
    if previous.status == "running":
        raise ApiError(409, "RUN_IN_PROGRESS", "Backtest in progress.", {"id": str(previous.id)})
    if previous.status == "failed":
        error = previous.error
        raise ApiError(error["status"], **error["problem"], retry_after=error["retry_after"])
    return previous, None


def compute(series, templates, config, deadline, engine_version: EngineVersion):
    if engine_version not in get_args(EngineVersion):
        raise ValueError("Unsupported engine version")
    profile = METHOD_PROFILES.get(engine_version)
    if (engine_version == "3.0.0" or profile is not None) != (config.double_rules is not None):
        raise ValueError("Inconsistent engine and double rules")
    rule_mode = config.match_mode == "rule"
    if (
        rule_mode != (config.rule_profile is not None)
        or rule_mode
        and config.rule_profile != profile
        or any(
            (p.rule_type in RULES) != rule_mode or p.match_mode != config.match_mode
            for p in templates
        )
    ):
        raise ValueError("Inconsistent engine and rule profile")
    rows = []
    counts = {}
    prices = {bar.date: bar.price for bar in series.bars}
    for pattern in templates:
        options = {"legacy": True} if engine_version == "1.0.0" else {}
        if profile is not None and pattern.rule_type != "custom":
            options["preset"] = profile
        if config.double_rules and pattern.rule_type.startswith("double"):
            options["double_rules"] = config.double_rules
        signals, counter = scan(
            series.bars, pattern, config.similarity_threshold, config.algorithm, deadline, **options
        )
        if not counter.checked or counter.eligible_days == 0:
            raise ApiError(
                422,
                "INSUFFICIENT_DATA",
                "Not enough consecutive days.",
                series.coverage.model_dump(mode="json"),
            )
        counts[pattern.direction] = counter
        source = (pattern.source_start, pattern.source_end) if pattern.source_start else None
        rows.extend(
            evaluate(s, prices, config.end_date, config.horizon_days, config.min_move_pct, source)
            for s in signals
        )
    summary, warnings = aggregate(rows, config.directions)
    if engine_version == "3.1.5" and templates[0].type == "builtin":
        # Both directions of a built-in family require the same history before D.
        calendar = eligible(series.bars, lookback(templates[0].rule_type, profile))
        market_context(
            summary,
            rows,
            prices,
            calendar,
            config.directions,
            config.start_date,
            config.end_date,
            config.horizon_days,
            config.min_move_pct,
        )
        check_time(deadline)
    if config.double_rules and any(p.rule_type.startswith("double") for p in templates):
        warnings.append("EXPERIMENTAL_ENGINE")
    return rows, summary, series.warnings + warnings, counts


def persist(db, row, series, templates, output, deadline):
    events, summary, warnings, counts = output
    check_time(deadline)
    with db.begin() as conn:
        conn.execute(
            run_patterns.insert(),
            [
                {
                    "backtest_id": row.id,
                    "direction": t.direction,
                    "pattern_id": t.pattern_id,
                    "pattern_snapshot": t.model_dump(mode="json"),
                }
                for t in templates
            ],
        )
        if events:
            conn.execute(
                matches.insert(),
                [
                    dict(
                        backtest_id=row.id,
                        **m.model_dump(exclude={"evidence"}),
                        evidence=m.evidence.model_dump(mode="json"),
                    )
                    for m in events
                ],
            )
        check_time(deadline)
        updated = conn.execute(
            pending(row)
            .where(runs.c.deadline_at > func.clock_timestamp())
            .values(
                dataset_snapshot=series.model_dump(mode="json"),
                dataset_hash=series.dataset_hash,
                coverage=series.coverage.model_dump(mode="json"),
                pattern_versions={t.direction: t.version for t in templates},
                summary=summary.model_dump(mode="json"),
                warnings=warnings,
                counts={d: c.model_dump() for d, c in counts.items()},
                finished_at=func.clock_timestamp(),
                status="completed",
            )
            .returning(*RUN_FIELDS)
        ).first()
        if not updated:
            raise expired()
        check_time(deadline)
        return result(updated)


def replay(db, rid):
    """Offline audit for an operator. The public GET endpoints never run the engine."""
    with db.connect() as conn:
        row = conn.execute(select(runs).filter_by(id=rid, status="completed")).one()
        series = MarketSeries.model_validate(row.dataset_snapshot)
        legacy = row.engine_version in ("1.0.0", "2.0.0")
        original = row.dataset_snapshot["bars"] if legacy else None
        if (
            series.dataset_hash != row.dataset_hash
            or series.checksum(stored_bars=original) != row.dataset_hash
        ):
            raise ValueError("Snapshot mismatch")
        snapshots = conn.scalars(
            select(run_patterns.c.pattern_snapshot)
            .filter_by(backtest_id=rid)
            .order_by(run_patterns.c.direction)
        )
        templates = [PatternSnapshot.model_validate(s) for s in snapshots]
    return compute(series, templates, RunConfig(**row.config), float("inf"), row.engine_version)


@router.post("")
def backtest(request: Request, owner: Owner, key: RequestKey, body: RunRequest) -> RunResult:
    state = request.app.state
    started = monotonic()
    deadline = started + state.settings.backtest_timeout_seconds
    row, templates = claim(state.db, owner, key, body, state.settings, deadline - monotonic())
    if templates is None:
        return result(row)
    try:
        if not state.slots.acquire(blocking=False):
            raise ApiError(503, "SERVICE_BUSY", "Backtest capacity reached.", retry_after=1)
        try:
            claimed = monotonic()
            series = load_series(state, body.start_date, body.end_date, deadline)
            if body.expected_dataset_hash and body.expected_dataset_hash != series.dataset_hash:
                raise ApiError(409, "DATASET_CHANGED", "Prices changed. Reload the chart.")
            loaded = monotonic()
            output = compute(
                series, templates, RunConfig(**row.config), deadline, row.engine_version
            )
            computed = monotonic()
            response = persist(state.db, row, series, templates, output, deadline)
            logger.info(
                "request=%s run=%s claim_ms=%.2f market_ms=%.2f engine_ms=%.2f save_ms=%.2f",
                request.state.request_id,
                row.id,
                1000 * (claimed - started),
                1000 * (loaded - claimed),
                1000 * (computed - loaded),
                1000 * (monotonic() - computed),
            )
            return response
        finally:
            state.slots.release()
    except Exception as exc:  # noqa: BLE001 - persist a safe terminal state even on unexpected failures
        if monotonic() >= deadline:
            error = expired()
        elif isinstance(exc, ApiError):
            error = exc
        else:
            logger.error(
                "request=%s run=%s failure=%s", request.state.request_id, row.id, type(exc).__name__
            )
            error = ApiError(500, "INTERNAL_ERROR", "Backtest failed.")
        with state.db.begin() as conn:
            mark_failed(conn, row, error)
        raise error from None
