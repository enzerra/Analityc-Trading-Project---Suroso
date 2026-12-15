from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query, Request
from sqlalchemy import func, select

from app.engine.evaluate import Match
from app.engine.matching import top_five
from app.errors import ApiError, invalid, missing
from app.market import Bar
from app.runs import RunResult, read_run, result
from app.schemas import Direction, Page, Pagination
from app.session import Owner
from app.strategy import PatternSnapshot
from app.tables import matches, run_patterns, runs

router = APIRouter(prefix="/backtests")


class MatchFilter(Pagination):
    direction: Direction | None = None
    view: Literal["chronological", "top5"] = "chronological"


class MatchDetail(Match):
    backtest_id: UUID
    dataset_hash: str
    bars: list[Bar]
    pattern_snapshot: PatternSnapshot


def lookup(request, owner, rid, *, complete=False):
    with request.app.state.db.begin() as conn:
        row = read_run(conn, owner, rid)
    if complete and row.status != "completed":
        raise ApiError(409, "RUN_NOT_COMPLETE", "Run is still pending.")
    return row


@router.get("/{id}")
def get_run(request: Request, owner: Owner, id: UUID) -> RunResult:
    return result(lookup(request, owner, id))


@router.get("/{id}/matches")
def list_matches(
    request: Request, owner: Owner, id: UUID, params: Annotated[MatchFilter, Query()]
) -> Page[Match]:
    run = lookup(request, owner, id, complete=True)
    cond = matches.c.backtest_id == id
    if params.direction:
        cond = cond & (matches.c.direction == params.direction)
    with request.app.state.db.connect() as conn:
        if params.view == "top5":
            if run.config.get("match_mode") == "rule":
                raise invalid("view")
            if not params.direction and len(run.config["directions"]) > 1:
                raise invalid("direction")
            # At most one accepted match per direction per day, up to 1,461 days.
            candidates = conn.execute(select(matches).where(cond, matches.c.in_sample.is_(False)))
            best = top_five(candidates)
            page = best[params.offset : params.offset + params.page_size]
            return Page[Match](
                items=[r._mapping for r in page],
                total_items=len(best),
                page=params.page,
                page_size=params.page_size,
            )
        total = conn.scalar(select(func.count()).select_from(matches).where(cond))
        rows = (
            conn.execute(
                select(matches)
                .where(cond)
                .order_by(
                    matches.c.confirmation_date,
                    matches.c.direction,
                    matches.c.start_date,
                    matches.c.id,
                )
                .limit(params.page_size)
                .offset(params.offset)
            )
            .mappings()
            .all()
        )
    return Page[Match](items=rows, total_items=total, page=params.page, page_size=params.page_size)


@router.get("/{id}/matches/{match_id}")
def detail(request: Request, owner: Owner, id: UUID, match_id: UUID) -> MatchDetail:
    run = lookup(request, owner, id, complete=True)
    with request.app.state.db.connect() as conn:
        row = (
            conn.execute(select(matches).filter_by(backtest_id=id, id=match_id)).mappings().first()
        )
        if not row:
            raise missing()
        template = conn.scalar(
            select(run_patterns.c.pattern_snapshot).filter_by(
                backtest_id=id, pattern_id=row["pattern_id"]
            )
        )
        bars = conn.scalar(select(runs.c.dataset_snapshot["bars"]).where(runs.c.id == id))
    segment = [
        b
        for b in bars
        if row["start_date"].isoformat() <= b["date"] <= row["confirmation_date"].isoformat()
    ]
    return MatchDetail(
        **row, pattern_snapshot=template, dataset_hash=run.dataset_hash, bars=segment
    )
