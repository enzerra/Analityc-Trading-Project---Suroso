from datetime import date
from typing import Annotated, Literal, Self
from uuid import UUID, uuid4

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, Field, StringConstraints, model_validator
from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert

from app.common import digest
from app.engine.presets import METHOD_PROFILES, RULES, RuleName, is_rule
from app.errors import ApiError, forbidden, invalid, missing
from app.schemas import Day, Direction, Input, Page, Pagination, RequestKey, today
from app.session import Owner
from app.tables import patterns, strategies

router = APIRouter(prefix="/strategies")


class CreateStrategy(Input):
    name: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, min_length=1, max_length=80, pattern=r"^[^\x00]+$"
        ),
    ]
    description: str | None = Field(None, pattern=r"^[^\x00]*$")


class Point(Input):
    t: int = Field(ge=0, strict=True)
    p: float = Field(gt=0, strict=True)


class Prediction(Input):
    direction: Literal["up", "down"]


class Shape(Input):
    duration_days: int = Field(ge=2, strict=True)
    points: list[Point] = Field(min_length=3, max_length=128)
    prediction: Prediction


class PutPattern(Shape):
    expected_version: int = Field(ge=0, strict=True)
    source_start: Day
    source_end: Day

    @model_validator(mode="after")
    def validate_shape(self) -> Self:
        times = [p.t for p in self.points]
        if times[0] != 0 or times[-1] != self.duration_days or sorted(set(times)) != times:
            raise ValueError("Invalid offsets")
        if len({p.p for p in self.points}) < 2:
            raise ValueError("Constant template")
        if (
            self.source_end >= today()
            or (self.source_end - self.source_start).days != self.duration_days
        ):
            raise ValueError("Invalid source")
        return self


class PatternSnapshot(Input):
    duration_days: int = Field(ge=0)
    points: list[Point]
    prediction: Prediction
    match_mode: Literal["similarity", "rule"] = "similarity"
    pattern_id: UUID
    strategy_id: UUID
    name: str
    type: Literal["custom", "builtin"]
    direction: Direction
    version: int
    rule_type: (
        Literal["custom", "double_bottom", "double_top", "head_shoulders", "inverse_head_shoulders"]
        | RuleName
    )
    source_start: date | None
    source_end: date | None


class Slots(BaseModel):
    bullish: PatternSnapshot | None = None
    bearish: PatternSnapshot | None = None


class Strategy(CreateStrategy):
    id: UUID
    type: Literal["custom", "builtin"]
    read_only: bool
    patterns: Slots


# Keep existing seeded rows readable in English without rewriting stored user text.
BUILTIN_DESCRIPTIONS = {
    "Support / Resistance": "A bounce from support or a rejection at resistance.",
    "Breakout / Breakdown": "The first close beyond a zone defined by two highs or lows.",
    "Breakout Retest": "The first test of a broken level within the next seven days.",
    "Ascending / Descending Triangle": "A break following two rising lows or falling highs.",
    "Triple Bottom / Top": "Three comparable extremes followed by a break of both intervening turns.",
    "Engulfing": "A candle body engulfs the previous body in the opposite direction.",
    "Pin Bar": "The dominant wick spans at least two thirds of the candle range.",
}


def as_strategy(row, slots=None):
    return Strategy(
        id=row.id,
        name=row.name,
        description=(
            BUILTIN_DESCRIPTIONS.get(row.name, row.description)
            if row.type == "builtin"
            else row.description
        ),
        type=row.type,
        read_only=row.type == "builtin",
        patterns=slots or Slots(),
    )


def key_conflict():
    return ApiError(409, "IDEMPOTENCY_CONFLICT", "Key already used with different input.")


@router.post("", status_code=201)
def create(request: Request, owner: Owner, key: RequestKey, body: CreateStrategy) -> Strategy:
    checksum = digest(body.model_dump())
    with request.app.state.db.begin() as conn:
        stmt = (
            insert(strategies)
            .values(
                id=uuid4(),
                owner_id=owner,
                type="custom",
                request_key=key,
                input_hash=checksum,
                **body.model_dump(),
            )
            .on_conflict_do_nothing(index_elements=["owner_id", "request_key"])
            .returning(strategies)
        )
        row = conn.execute(stmt).first()
        if row is None:
            row = conn.execute(select(strategies).filter_by(owner_id=owner, request_key=key)).one()
            if row.input_hash != checksum:
                raise key_conflict()
        # Name and description are immutable. POST always returns the initial empty slots.
        return as_strategy(row)


def get_strategy(conn, owner, sid, *, lock=False):
    stmt = select(strategies).where(strategies.c.id == sid)
    row = conn.execute(stmt.with_for_update() if lock else stmt).first()
    if not row:
        raise missing()
    if row.owner_id and row.owner_id != owner:
        raise forbidden()
    return row


def snapshot(strategy, row):
    return PatternSnapshot(
        pattern_id=row.id,
        strategy_id=strategy.id,
        type=strategy.type,
        name=strategy.name,
        direction=row.direction,
        version=row.version,
        source_start=row.source_start,
        source_end=row.source_end,
        rule_type=row.rule_type,
        match_mode="rule" if is_rule(row.rule_type) else "similarity",
        points=row.points,
        prediction=row.prediction,
        duration_days=row.duration_days,
    )


def active(conn, rows):
    by_id = {s.id: s for s in rows}
    result = {sid: Slots() for sid in by_id}
    # One PostgreSQL statement selects both versions in the same MVCC snapshot.
    stmt = (
        select(patterns)
        .where(patterns.c.strategy_id.in_(by_id))
        .distinct(patterns.c.strategy_id, patterns.c.direction)
        .order_by(patterns.c.strategy_id, patterns.c.direction, patterns.c.version.desc())
    )
    for row in conn.execute(stmt):
        setattr(result[row.strategy_id], row.direction, snapshot(by_id[row.strategy_id], row))
    return result


@router.get("")
def list_strategies(
    request: Request, owner: Owner, params: Annotated[Pagination, Query()]
) -> Page[Strategy]:
    visible = or_(strategies.c.owner_id == owner, strategies.c.type == "builtin")
    if request.app.state.settings.matching_engine_version not in METHOD_PROFILES:
        visible = visible & ~strategies.c.id.in_(
            select(patterns.c.strategy_id).where(patterns.c.rule_type.in_(RULES))
        )
    with request.app.state.db.connect() as conn:
        total = conn.scalar(select(func.count()).select_from(strategies).where(visible))
        rows = conn.execute(
            select(strategies)
            .where(visible)
            .order_by(strategies.c.type, strategies.c.created_at, strategies.c.id)
            .offset(params.offset)
            .limit(params.page_size)
        ).all()
        slots = active(conn, rows)
    items = [as_strategy(r, slots[r.id]) for r in rows]
    if request.app.state.settings.matching_engine_version in ("3.1.4", "3.1.5"):
        for item in items:
            if item.patterns.bullish and item.patterns.bullish.rule_type == "bullish_pin_bar":
                item.description = "The dominant wick must cover at least 65% and the body at least 4% of the range."
    return Page(items=items, total_items=total, **params.model_dump())


@router.put("/{id}/patterns/{direction}")
def put_pattern(
    request: Request, owner: Owner, id: UUID, direction: Direction, body: PutPattern
) -> PatternSnapshot:
    if (direction == "bullish") != (body.prediction.direction == "up"):
        raise invalid("prediction")
    with request.app.state.db.begin() as conn:
        strategy = get_strategy(conn, owner, id, lock=True)
        if strategy.type == "builtin":
            raise ApiError(403, "READ_ONLY", "Built-in strategies are read-only.")
        current = getattr(active(conn, [strategy])[id], direction)
        version = current.version if current else 0
        data = body.model_dump(exclude={"expected_version"})
        if (
            current
            and body.expected_version in (version - 1, version)
            and current.model_dump(include=set(data)) == data
        ):
            return current
        if body.expected_version != version:
            raise ApiError(
                409, "VERSION_CONFLICT", "Reload the active version.", {"version": version}
            )
        row = conn.execute(
            patterns.insert()
            .values(
                id=uuid4(),
                strategy_id=id,
                version=version + 1,
                direction=direction,
                source_coin="solana",
                rule_type="custom",
                **data,
            )
            .returning(patterns)
        ).one()
        return snapshot(strategy, row)


def resolve(conn, owner, sid, directions):
    strategy = get_strategy(conn, owner, sid)
    slots = active(conn, [strategy])[sid]
    result = []
    for direction in directions:
        pattern = getattr(slots, direction)
        if not pattern:
            raise ApiError(
                422,
                "MISSING_PATTERN",
                "Save a pattern for this direction.",
                {"direction": direction},
            )
        result.append(pattern)
    return result
