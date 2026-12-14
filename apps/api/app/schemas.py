from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Literal, Self
from uuid import UUID

from fastapi import Header
from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    model_validator,
)

DAY = timedelta(days=1)
Direction = Literal["bullish", "bearish"]
# PostgreSQL returns timestamptz in the session zone. Keep JSON and hashes stable.
UtcTimestamp = Annotated[AwareDatetime, AfterValidator(lambda value: value.astimezone(UTC))]


def today():
    return datetime.now(UTC).date()


def parse_day(value):
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if not isinstance(value, str) or len(value) != 10 or value[4] != "-" or value[7] != "-":
        raise ValueError("Use YYYY-MM-DD")
    return date.fromisoformat(value)


Day = Annotated[date, BeforeValidator(parse_day)]


def valid_range(start: date, end: date):
    if start > end or end >= today() or (end - start).days >= 1461:
        return False
    try:
        return end < start.replace(year=start.year + 4)
    except ValueError:
        return end < start.replace(year=start.year + 4, day=28)


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class RunRequest(Input):
    strategy_id: UUID
    coin_id: Literal["solana"]
    timeframe: Literal["1d"] = "1d"
    start_date: Day
    end_date: Day
    directions: list[Direction] = Field(min_length=1, max_length=2)
    horizon_days: Literal[7, 14, 30] = 14
    similarity_threshold: float = Field(85.0, ge=0, le=100, strict=True)
    min_move_pct: float = Field(0.0, ge=0, strict=True)
    expected_dataset_hash: str | None = Field(None, pattern="^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def check(self) -> Self:
        if not valid_range(self.start_date, self.end_date):
            raise ValueError("Invalid calendar range")
        if len(set(self.directions)) != len(self.directions):
            raise ValueError("Duplicate direction")
        self.directions.sort()
        return self


RequestKey = Annotated[UUID, Header(alias="Idempotency-Key")]


class Pagination(Input):
    page: int = Field(1, ge=1, le=2147483647)
    page_size: int = Field(50, ge=1, le=100)

    @property
    def offset(self):
        return self.page_size * (self.page - 1)


class Page[T](BaseModel):
    items: list[T]
    total_items: int
    page: int
    page_size: int
