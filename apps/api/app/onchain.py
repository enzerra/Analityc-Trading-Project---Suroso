"""Orca SOL/USDC pool data and point-in-time volume conditions for SOL/USD tests."""

from datetime import UTC, date, datetime, timedelta
from math import isfinite
from statistics import median
from threading import Lock
from typing import Literal
from uuid import UUID

import httpx
from fastapi import APIRouter, Request
from pydantic import BaseModel, Field, FiniteFloat, NonNegativeInt
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError

from app.errors import ApiError
from app.schemas import DAY
from app.session import Owner
from app.tables import matches

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
POOL = "Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE"
URL = "https://pro-api.coingecko.com/api/v3/onchain/networks/solana/pools/" + POOL
PAGE = 180
router = APIRouter()


class Source(BaseModel):
    network: Literal["solana"] = "solana"
    pool: Literal[POOL] = POOL
    dex: Literal["Orca"] = "Orca"
    pair: Literal["SOL/USDC"] = "SOL/USDC"
    provider: Literal["CoinGecko Onchain"] = "CoinGecko Onchain"
    fetched_at: datetime


class Pool(Source):
    liquidity_usd: FiniteFloat = Field(ge=0)
    volume_24h_usd: FiniteFloat = Field(ge=0)
    buys_1h: NonNegativeInt
    sells_1h: NonNegativeInt
    stale: bool = False


class Condition(BaseModel):
    day: date
    volume_usd: float
    median_usd: float
    ratio: float
    group: Literal["above", "normal"]


class History(Source):
    volumes: dict[date, FiniteFloat]

    def condition(self, signal: date):
        # D-1 is closed even at the first trade of D. Require every baseline day.
        day = signal - DAY
        try:
            volume = self.volumes[day]
            typical = median(self.volumes[day - n * DAY] for n in range(1, 31))
        except KeyError:
            return None
        if typical <= 0:
            return None
        return Condition(
            day=day,
            volume_usd=volume,
            median_usd=typical,
            ratio=volume / typical,
            group="above" if volume > typical else "normal",
        )


class Totals(BaseModel):
    evaluated: int
    correct: int
    incorrect: int
    accuracy_pct: float | None


class Event(BaseModel):
    id: UUID
    confirmation_date: date
    condition: Condition
    outcome: Literal["correct", "incorrect"]


class Report(Source):
    first_day: date
    last_day: date
    days: int
    current: Condition | None
    covered: Totals
    above: Totals
    normal: Totals
    missing: int
    in_sample: int
    unresolved: int
    events: list[Event]


class RunReport(BaseModel):
    run_id: UUID
    report: Report


def totals(events):
    n = len(events)
    wins = sum(row.outcome == "correct" for row in events)
    return Totals(
        evaluated=n,
        correct=wins,
        incorrect=n - wins,
        accuracy_pct=round(100 * wins / n, 2) if n >= 10 else None,
    )


def breakdown(history, rows, as_of):
    events = []
    missing = in_sample = unresolved = 0
    for row in rows:
        if row.in_sample:
            in_sample += 1
        elif row.outcome == "unresolved":
            unresolved += 1
        elif condition := history.condition(row.confirmation_date):
            events.append(
                Event(
                    id=row.id,
                    confirmation_date=row.confirmation_date,
                    outcome=row.outcome,
                    condition=condition,
                )
            )
        else:
            missing += 1
    return Report(
        fetched_at=history.fetched_at,
        first_day=min(history.volumes),
        last_day=max(history.volumes),
        days=len(history.volumes),
        current=history.condition(as_of),
        covered=totals(events),
        above=totals([e for e in events if e.condition.group == "above"]),
        normal=totals([e for e in events if e.condition.group == "normal"]),
        missing=missing,
        in_sample=in_sample,
        unresolved=unresolved,
        events=events,
    )


def unavailable():
    return ApiError(503, "ONCHAIN_UNAVAILABLE", "Orca pool data is unavailable.", retry_after=60)


class Feed:
    """Coalesce provider calls. A short database lease also covers cold starts."""

    def __init__(self, key, engine, *, transport=None, clock=lambda: datetime.now(UTC)):
        self.key = key
        self.engine = engine
        self.clock = clock
        self.transport = transport
        self.memory = {}
        self.locks = {"volume": Lock(), "pool": Lock()}

    def _get(self, path="", **params):
        with httpx.Client(transport=self.transport, timeout=5, follow_redirects=False) as client:
            response = client.get(URL + path, params=params, headers={"x-cg-pro-api-key": self.key})
            return response.raise_for_status().json()

    def _pool(self, now):
        data = self._get()["data"]
        a, rel = data["attributes"], data["relationships"]
        if (
            a["address"] != POOL
            or rel["base_token"]["data"]["id"] != "solana_" + SOL
            or rel["quote_token"]["data"]["id"] != "solana_" + USDC
            or rel["dex"]["data"]["id"] != "orca"
        ):
            raise ValueError("Unexpected Solana pool")
        hour = a["transactions"]["h1"]
        return Pool(
            fetched_at=now,
            liquidity_usd=a["reserve_in_usd"],
            volume_24h_usd=a["volume_usd"]["h24"],
            buys_1h=hour["buys"],
            sells_1h=hour["sells"],
        )

    def _history(self, now):
        volumes = {}
        params = {"currency": "usd", "token": "base", "limit": PAGE, "aggregate": 1}
        # Four years plus the 31 days of warm-up. No synthesized empty intervals.
        for _ in range(9):
            response = self._get("/ohlcv/day", **params)
            meta = response["meta"]
            if meta["base"]["address"] != SOL or meta["quote"]["address"] != USDC:
                raise ValueError("Unexpected token")
            bars = response["data"]["attributes"]["ohlcv_list"]
            if not isinstance(bars, list) or len(bars) > PAGE:
                raise ValueError("Invalid pool candles")
            for stamp, _, _, _, _, raw in bars:
                if (
                    type(stamp) is not int
                    or stamp % 86400
                    or stamp > params.get("before_timestamp", now.timestamp())
                ):
                    raise ValueError("Invalid UTC time")
                day = datetime.fromtimestamp(stamp, UTC).date()
                value = float(raw)
                if day in volumes or not isfinite(value) or value < 0 or isinstance(raw, bool):
                    raise ValueError("Invalid daily volume")
                if day < now.date():
                    volumes[day] = value
            if len(bars) < PAGE:
                break
            params["before_timestamp"] = min(row[0] for row in bars) - 1
        if not volumes:
            raise ValueError("Missing history")
        return History(fetched_at=now, volumes=volumes)

    def _cached(self, name, model, fetch, seconds, max_age):
        if not self.key:
            raise unavailable()
        with self.locks[name]:
            now = self.clock()
            until, old = self.memory.get(name, (now, None))
            if until > now:
                if old is None:
                    raise unavailable()
                return old
            identity = POOL + "/" + name
            retry = now + timedelta(seconds=60)
            try:
                if self.engine is not None:
                    with self.engine.begin() as db:
                        claimed = db.scalar(
                            text("""
                            INSERT INTO solana_pool_cache (name,refresh_after) VALUES (:name,:retry)
                            ON CONFLICT (name) DO UPDATE SET refresh_after=:retry
                            WHERE solana_pool_cache.refresh_after<=:now RETURNING true
                        """),
                            {"name": identity, "retry": retry, "now": now},
                        )
                        cached = db.execute(
                            text("""
                            SELECT payload,refresh_after FROM solana_pool_cache WHERE name=:name
                        """),
                            {"name": identity},
                        ).one()
                    if cached.payload:
                        old = model.model_validate(cached.payload)
                    if not claimed:
                        if old is None or now - old.fetched_at > max_age:
                            raise unavailable()
                        self.memory[name] = (
                            min(cached.refresh_after, old.fetched_at + max_age),
                            old,
                        )
                        return old
                fresh = fetch(now)
                until = now + timedelta(seconds=seconds)
                if name == "volume":
                    midnight = datetime.combine(now.date() + DAY, datetime.min.time(), UTC)
                    until = min(until, midnight)
                    if now.date() - DAY not in fresh.volumes:
                        until = min(until, now + timedelta(minutes=5))
                if self.engine is not None:
                    with self.engine.begin() as db:
                        db.execute(
                            text("""
                            UPDATE solana_pool_cache SET payload=cast(:payload AS jsonb),
                            refresh_after=:until WHERE name=:name AND refresh_after=:retry
                        """),
                            {
                                "payload": fresh.model_dump_json(),
                                "until": until,
                                "name": identity,
                                "retry": retry,
                            },
                        )
                self.memory[name] = (until, fresh)
                return fresh
            except (
                SQLAlchemyError,
                httpx.HTTPError,
                ValueError,
                TypeError,
                KeyError,
                OSError,
                OverflowError,
                IndexError,
            ) as exc:
                if old is not None and now - old.fetched_at <= max_age:
                    self.memory[name] = (min(retry, old.fetched_at + max_age), old)
                    return old
                self.memory[name] = (retry, None)
                raise unavailable() from exc

    def history(self):
        return self._cached("volume", History, self._history, 21600, timedelta(days=2))

    def pool(self):
        data = self._cached("pool", Pool, self._pool, 120, timedelta(minutes=15))
        return data.model_copy(
            update={"stale": self.clock() - data.fetched_at >= timedelta(seconds=120)}
        )


@router.get("/onchain/solana")
def analytics(request: Request) -> Pool:
    return request.app.state.chain.pool()


@router.get("/backtests/{id}/onchain")
def backtest(request: Request, owner: Owner, id: UUID) -> RunReport:
    from app.results import lookup

    lookup(request, owner, id, complete=True)
    with request.app.state.db.connect() as conn:
        rows = conn.execute(
            select(
                matches.c.id, matches.c.confirmation_date, matches.c.outcome, matches.c.in_sample
            )
            .where(matches.c.backtest_id == id)
            .order_by(matches.c.confirmation_date.desc(), matches.c.id)
        ).all()
    history = request.app.state.chain.history()
    return RunReport(run_id=id, report=breakdown(history, rows, datetime.now(UTC).date()))
