from datetime import UTC, date, datetime, timedelta
from email.utils import parsedate_to_datetime
from math import ceil, isfinite
from time import monotonic, sleep
from typing import Annotated, Literal

import httpx
from fastapi import APIRouter, Query, Request, Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.common import digest
from app.errors import ApiError, invalid
from app.schemas import DAY, Day, Input, UtcTimestamp, today, valid_range
from app.session import begin_session
from app.tables import coins, prices, ranges

router = APIRouter()
SERIES = {"coin_id": "solana", "currency": "usd", "source": "coingecko", "price_kind": "ohlc_close"}


class Bar(BaseModel):
    date: Day
    close_at: UtcTimestamp
    open: float
    high: float
    low: float
    close: float
    price: float


class Coverage(BaseModel):
    requested_start: date
    requested_end: date
    actual_start: date | None
    actual_end: date | None
    expected_days: int
    available_days: int
    gaps: list[date]


class Coin(BaseModel):
    coin_id: Literal["solana"] = "solana"
    symbol: str
    name: str
    currency: Literal["usd"] = "usd"
    resolution: Literal["1d"] = "1d"
    coverage: Coverage | None


class CoinList(BaseModel):
    items: list[Coin]


class MarketSeries(BaseModel):
    coin_id: Literal["solana"] = "solana"
    currency: Literal["usd"] = "usd"
    resolution: Literal["1d"] = "1d"
    source: Literal["coingecko"] = "coingecko"
    price_kind: Literal["ohlc_close"] = "ohlc_close"
    coverage: Coverage
    bars: list[Bar]
    fetched_at: UtcTimestamp
    dataset_hash: str
    warnings: list[str]

    def checksum(self, *, stored_bars=None):
        payload = self.model_dump(mode="json", exclude={"dataset_hash", "fetched_at", "warnings"})
        if stored_bars is not None:
            # Early snapshots hashed the PostgreSQL offset spelling before UTC normalization.
            for bar, stored in zip(payload["bars"], stored_bars, strict=True):
                bar["close_at"] = stored["close_at"]
        return digest(payload)


def upstream():
    return ApiError(502, "UPSTREAM_ERROR", "Invalid price provider response.")


def timeout():
    return ApiError(503, "UPSTREAM_TIMEOUT", "Price request timed out.")


class CoinGecko:
    url = "https://pro-api.coingecko.com/api/v3/coins/solana/ohlc/range"

    def __init__(self, key, transport=None):
        self.key = key
        self.transport = transport

    def __call__(self, start, end, deadline):
        if not self.key:
            raise upstream()
        params = {
            "from": (start + DAY).isoformat(),
            "to": (end + DAY).isoformat(),
            "interval": "daily",
            "vs_currency": "usd",
        }
        with httpx.Client(transport=self.transport, follow_redirects=False) as client:
            for attempt in range(3):
                remaining = deadline - monotonic()
                if remaining <= 0:
                    raise timeout()
                delay = 2**attempt
                try:
                    res = client.get(
                        self.url,
                        headers={"x-cg-pro-api-key": self.key},
                        params=params,
                        timeout=min(5, remaining),
                    )
                    if res.status_code == 200:
                        return res.json()
                    if res.status_code == 429:
                        after = res.headers.get("Retry-After", "")
                        if after.isdecimal() and len(after) <= 9:
                            delay = int(after)
                        elif after:
                            try:
                                wait = (
                                    parsedate_to_datetime(after) - datetime.now(UTC)
                                ).total_seconds()
                                delay = max(0, ceil(wait))
                            except (ValueError, TypeError, OverflowError):
                                delay = 2**attempt
                        error = ApiError(
                            429,
                            "RATE_LIMITED",
                            "Please wait before retrying.",
                            retry_after=delay,
                        )
                    elif res.status_code >= 500:
                        error = upstream()
                    else:
                        raise upstream()
                except httpx.TimeoutException:
                    error = timeout()
                except httpx.TransportError:
                    error = upstream()
                except ValueError:
                    raise upstream() from None
                if attempt == 2 or monotonic() + delay >= deadline:
                    raise error
                sleep(delay)


def parse(rows, start, end):
    if not isinstance(rows, list):
        raise upstream()
    parsed = {}
    for row in rows:
        if not isinstance(row, list) or len(row) != 5:
            raise upstream()
        ts, o, h, low, c = row
        if type(ts) is not int or ts % 86400000 or not 0 < ts < 253402300800000:
            raise upstream()
        close_at = datetime.fromtimestamp(ts / 1000, UTC)
        day = close_at.date() - DAY
        if not start <= day <= end or day >= today():
            continue
        if not all(
            type(p) in (int, float) and 0 < p < 1e308 and isfinite(p) for p in (o, h, low, c)
        ):
            raise upstream()
        if not low <= min(o, c) <= max(o, c) <= h:
            raise upstream()
        bar = Bar(date=day, close_at=close_at, open=o, high=h, low=low, close=c, price=c)
        if day in parsed and parsed[day] != bar:
            raise upstream()
        parsed[day] = bar
    return [parsed[k] for k in sorted(parsed)]


def days(start, end):
    return [start + i * DAY for i in range((end - start).days + 1)]


def coverage(start, end, dates):
    return Coverage(
        requested_start=start,
        requested_end=end,
        actual_start=min(dates, default=None),
        actual_end=max(dates, default=None),
        expected_days=(end - start).days + 1,
        available_days=len(dates),
        gaps=sorted(set(days(start, end)).difference(dates)),
    )


def inspections(conn, start, end):
    """Find the most recent successful check per day, even across overlapping chunks."""
    query = (
        select(ranges)
        .filter_by(**SERIES)
        .where(ranges.c.start <= end, ranges.c.end >= start)
        .order_by(ranges.c.checked_at.desc())
    )
    latest = {}
    for row in conn.execute(query):
        gaps = set(row.gaps)
        for day in days(max(row.start, start), min(row.end, end)):
            latest.setdefault(day, (row.checked_at, day in gaps))
    return latest


def save_chunk(db, start, end, bars, stamp):
    gaps = sorted(set(days(start, end)).difference(b.date for b in bars))
    with db.begin() as conn:
        # Serialize only cache writes. No network call runs under this lock.
        conn.execute(select(coins.c.id).filter_by(id=SERIES["coin_id"]).with_for_update())
        prior = inspections(conn, start, end)
        stale = {d for d, (checked, _) in prior.items() if checked >= stamp}
        bars = [b for b in bars if b.date not in stale]
        cleared = set(gaps) - stale
        if cleared:
            conn.execute(
                prices.delete()
                .filter_by(**SERIES)
                .where(prices.c.date.in_(cleared), prices.c.fetched_at < stamp)
            )
        if bars:
            stmt = insert(prices)
            fields = (*Bar.model_fields, "fetched_at")
            conn.execute(
                stmt.on_conflict_do_update(
                    index_elements=prices.primary_key.columns,
                    set_={k: stmt.excluded[k] for k in fields},
                    where=prices.c.fetched_at < stmt.excluded.fetched_at,
                ),
                [dict(**SERIES, **b.model_dump(), fetched_at=stamp) for b in bars],
            )
        stmt = insert(ranges).values(**SERIES, start=start, end=end, checked_at=stamp, gaps=gaps)
        conn.execute(
            stmt.on_conflict_do_update(
                index_elements=ranges.primary_key.columns,
                set_={"checked_at": stamp, "gaps": gaps},
                where=ranges.c.checked_at < stamp,
            )
        )


def pending(db, start, end, refresh):
    known = set()
    if not refresh:
        cutoff = datetime.now(UTC) - timedelta(hours=1)
        with db.connect() as conn:
            latest = inspections(conn, start, end)
        recent = today() - 2 * DAY
        known = {
            d for d, (stamp, gap) in latest.items() if stamp >= cutoff or (d < recent and not gap)
        }
    left = None
    for day in days(start, end):
        if day in known:
            if left:
                yield left, day - DAY
                left = None
        else:
            left = left or day
            if (day - left).days == 179 or day == end:
                yield left, day
                left = None


def load_series(state, start, end, deadline, *, refresh=False):
    if not valid_range(start, end) or (end - start).days >= state.settings.max_history_days:
        raise invalid("start")
    for left, right in pending(state.db, start, end, refresh):
        stamp = datetime.now(UTC)
        bars = parse(state.fetch(left, right, deadline), left, right)
        if monotonic() >= deadline:
            raise timeout()
        save_chunk(state.db, left, right, bars, stamp)
    with state.db.connect() as conn:
        rows = (
            conn.execute(
                select(prices)
                .filter_by(**SERIES)
                .where(prices.c.date.between(start, end))
                .order_by(prices.c.date)
            )
            .mappings()
            .all()
        )
    cov = coverage(start, end, [row["date"] for row in rows])
    if cov.actual_start != start or cov.actual_end != end:
        raise ApiError(
            422,
            "INSUFFICIENT_DATA",
            "The requested period is unavailable.",
            cov.model_dump(mode="json"),
        )
    series = MarketSeries(
        coverage=cov,
        bars=[Bar.model_validate(r) for r in rows],
        fetched_at=max(r["fetched_at"] for r in rows),
        dataset_hash="",
        warnings=["DATA_GAPS"] if cov.gaps else [],
    )
    series.dataset_hash = series.checksum()
    return series


@router.get("/coins")
def list_coins(request: Request, response: Response) -> CoinList:
    begin_session(request, response)
    with request.app.state.db.connect() as conn:
        coin = conn.execute(select(coins).where(coins.c.id == "solana")).one()
        dates = conn.scalars(
            select(prices.c.date).filter_by(**SERIES).order_by(prices.c.date)
        ).all()
    cov = coverage(dates[0], dates[-1], dates) if dates else None
    # Let the same-origin workspace offer an explicit local demo before fetching.
    provider = request.app.state.fetch
    if not dates and isinstance(provider, CoinGecko) and not provider.key:
        response.headers["X-BackSketch-Market"] = "unconfigured"
    if dates and dates[-1] < today() - DAY and isinstance(provider, CoinGecko) and provider.key:
        response.headers["X-Xemem-Market"] = "refresh"
    return CoinList(items=[Coin(symbol=coin.symbol, name=coin.name, coverage=cov)])


class Period(Input):
    start: Day | None = None
    end: Day | None = None


@router.get("/market/{coin_id}")
def market(
    request: Request, coin_id: Literal["solana"], period: Annotated[Period, Query()]
) -> MarketSeries:
    start, end = period.start, period.end
    if not start and not end:
        now = today()
        try:
            start = now.replace(year=now.year - 4)
        except ValueError:
            start = now.replace(year=now.year - 4, day=28)
        end = now - DAY
    if not start or not end:
        raise invalid("start")
    return load_series(request.app.state, start, end, monotonic() + 60)
