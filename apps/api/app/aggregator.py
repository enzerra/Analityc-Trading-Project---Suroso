"""Provider-bound snapshots and grounded explanations for AI Live."""

import asyncio
from dataclasses import dataclass
from datetime import date, datetime
from time import monotonic
from typing import Annotated, Literal
from uuid import UUID, uuid4

import httpx
from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, TypeAdapter

from app.aggregator_engine import (
    HISTORY_DAYS,
    WINDOW,
    Candle,
    Fact,
    Horizon,
    LiveCatalog,
    Recommendation,
    build_live_catalog,
    historical_bars,
    rank,
    rank_live,
)
from app.aggregator_gemini import Explanation, Gemini
from app.aggregator_market import FIRST_DAY, Coinbase, LiveCandle, chart_bars, utcnow
from app.aggregator_store import LiveStore
from app.config import Settings
from app.engine.evaluate import Match
from app.errors import ApiError
from app.live_prices import ERRORS, LivePrices
from app.onchain import breakdown
from app.schemas import DAY

SNAPSHOT_TTL = 600
SNAPSHOT_LIMIT = 256
MATCHES = TypeAdapter(dict[str, list[Match]])


class Chart(BaseModel):
    as_of: date
    utc_today: date
    first_date: date = FIRST_DAY
    source: Literal["CoinGecko", "Coinbase Exchange"] = "Coinbase Exchange"
    transport: Literal["websocket", "rest"] | None = None
    product: Literal["SOL-USD"] = "SOL-USD"
    status: Literal["confirmed", "live", "reconnecting", "gap"]
    candles: list[Candle]
    provisional_date: date | None = None
    updated_at: datetime | None = None


class TickerQuote(BaseModel):
    price: float
    change: float
    time: int


class Ticker(BaseModel):
    source: Literal["CoinGecko"]
    currency: Literal["USD"]
    quotes: dict[str, TickerQuote]


class Ranking(BaseModel):
    snapshot_id: UUID
    chart: Chart
    horizon: Horizon
    engine_version: Literal["3.1.5"] = "3.1.5"
    ranking_mode: Literal["historical", "live_similarity"]
    calculated_at: datetime
    recommendations: list[Recommendation]


class BacktestRequest(BaseModel, extra="forbid"):
    snapshot_id: UUID
    method_id: str


class Backtest(BaseModel):
    snapshot_id: UUID
    horizon: Horizon
    recommendation: Recommendation
    matches: list[Match]


@dataclass
class Snapshot:
    created: float
    ranking: Ranking
    matches: dict[str, list[Match]]


class Aggregator:
    def __init__(
        self,
        market,
        live,
        gemini,
        *,
        clock=utcnow,
        timer=monotonic,
        store=None,
        chain=None,
        primary=None,
    ):
        self.primary = primary
        self.chain = chain
        self.store = store
        self.market = market
        self.live = live
        self.gemini = gemini
        self.clock = clock
        self.timer = timer
        self.snapshots: dict[UUID, Snapshot] = {}
        self.ranking_lock = asyncio.Lock()
        self.live_catalog: LiveCatalog | None = None

    async def data(self, selected: date | None, *, history=False, provider=None):
        today = self.clock().date()
        as_of = selected or today
        if not FIRST_DAY <= as_of <= today:
            raise ApiError(
                422, "INVALID_CHART_DATE", "Choose a date within the SOL/USD chart range."
            )
        days = HISTORY_DAYS if history else WINDOW - 1
        if self.primary and provider != "coinbase":
            try:
                bars = await asyncio.to_thread(
                    self.primary.closed, max(FIRST_DAY, as_of - days * DAY), min(as_of, today - DAY)
                )
                live, stamp, channel = None, None, None
                if as_of == today:
                    live, stamp, channel = await asyncio.to_thread(
                        self.primary.current, bars[-1].close
                    )
                    bars = [*bars, live]
                window = chart_bars(bars, as_of)
                if len(window) != WINDOW:
                    raise ValueError("Incomplete daily history")
                return Chart(
                    as_of=as_of,
                    utc_today=today,
                    source="CoinGecko",
                    transport=channel,
                    status="live" if live else "confirmed",
                    candles=window,
                    provisional_date=live.date if live else None,
                    updated_at=stamp,
                ), bars
            except ERRORS:
                pass
        if provider == "coingecko":
            raise ApiError(503, "CHART_UNAVAILABLE", "CoinGecko history is unavailable.")
        bars = await self.market.closed(as_of - days * DAY, as_of)
        if (self.store or self.primary) and as_of == today:
            # A function may be suspended between requests. Refresh from Coinbase
            # instead of relying on a WebSocket task running after the response.
            try:
                await self.live.poll()
                self.live.connected = self.live.for_day(today) is not None
            except (httpx.HTTPError, ValueError, KeyError, TypeError, OverflowError, OSError):
                self.live.connected = False
        live = self.live.for_day(as_of) if as_of == today else None
        if live is not None:
            bars.append(live)
        chart = Chart(
            as_of=as_of,
            utc_today=today,
            status="confirmed",
            candles=chart_bars(bars, as_of),
            provisional_date=live.date if live else None,
            updated_at=self.live.updated_at if live else None,
        )
        if as_of == today and (live is None or not self.live.connected):
            chart.status = "reconnecting"
        elif len(chart.candles) != WINDOW:
            chart.status = "gap"
        elif live is not None:
            chart.status = "live"
        return chart, bars

    def prune(self):
        now = self.timer()
        for key, value in tuple(self.snapshots.items()):
            if now - value.created >= SNAPSHOT_TTL:
                self.discard(key)

    def discard(self, key):
        del self.snapshots[key]
        self.gemini.inflight.pop(key, None)

    def snapshot(self, key):
        self.prune()
        if key not in self.snapshots:
            raise ApiError(
                409, "SNAPSHOT_EXPIRED", "Refresh the recommendations for this backtest."
            )
        return self.snapshots[key]

    async def lookup(self, key):
        if not self.store:
            return self.snapshot(key), None
        row = await asyncio.to_thread(self.store.load, key)
        if not row:
            raise ApiError(
                409, "SNAPSHOT_EXPIRED", "Refresh the recommendations for this backtest."
            )
        return (
            Snapshot(
                self.timer(),
                Ranking.model_validate(row.ranking),
                MATCHES.validate_python(row.matches),
            ),
            Explanation.model_validate(row.explanation) if row.explanation else None,
        )

    async def attach_volume(self, chart, cards, matches):
        # Freeze the conditions with each snapshot. The score and order are already final.
        if not self.chain or not cards or chart.status != "live":
            return
        try:
            history = await asyncio.wait_for(asyncio.to_thread(self.chain.history), timeout=7)
        except (ApiError, TimeoutError):
            return
        for card in cards:
            card.onchain = breakdown(history, matches[card.method_id], chart.as_of)
            current = card.onchain.current
            if current:
                card.evidence.append(
                    Fact(
                        id="orca_volume",
                        date=current.day,
                        text=(
                            f"Orca SOL/USDC pool volume on {current.day} UTC "
                            f"was {current.ratio:.2f} times the previous 30-day median."
                        ),
                    )
                )

    async def recommendations(self, selected, horizon):
        async with self.ranking_lock:
            self.prune()
            chart, bars = await self.data(selected, history=True)
            for saved in reversed(self.snapshots.values()):
                old = saved.ranking
                if (
                    old.horizon != horizon
                    or old.chart.source != chart.source
                    or old.chart.as_of != chart.as_of
                    or old.chart.utc_today != chart.utc_today
                    or old.chart.status != chart.status
                ):
                    continue
                if chart.candles == old.chart.candles:
                    return old
            stamp = self.clock()
            cards, matches = [], {}
            if chart.status == "live":
                history = historical_bars(bars, chart.as_of)
                if self.live_catalog is None or self.live_catalog.bars != history:
                    self.live_catalog = await asyncio.to_thread(build_live_catalog, history)
                cards, matches = await asyncio.to_thread(
                    rank_live, chart.candles, self.live_catalog, horizon
                )
            elif chart.status == "confirmed":
                cards, matches = await asyncio.to_thread(rank, bars, chart.as_of, horizon)
            await self.attach_volume(chart, cards, matches)
            result = Ranking(
                snapshot_id=uuid4(),
                chart=chart,
                horizon=horizon,
                ranking_mode="live_similarity" if chart.as_of == chart.utc_today else "historical",
                calculated_at=stamp,
                recommendations=cards,
            )
            if self.store:
                await asyncio.to_thread(
                    self.store.save,
                    result.snapshot_id,
                    result.model_dump_json(),
                    MATCHES.dump_json(matches).decode(),
                    SNAPSHOT_TTL,
                )
            if len(self.snapshots) >= SNAPSHOT_LIMIT:
                self.discard(next(iter(self.snapshots)))
            self.snapshots[result.snapshot_id] = Snapshot(self.timer(), result, matches)
            return result


class AggregatorRuntime:
    """Own the shared market feed for the lifetime of the Workspace API."""

    def __init__(
        self, settings: Settings, service: Aggregator | None = None, engine=None, chain=None
    ):
        self.chain = chain
        self.store = LiveStore(engine) if settings.vercel else None
        self.settings = settings
        self.service = service
        self.primary: LivePrices | None = None
        self.lock = asyncio.Lock()
        self.client: httpx.AsyncClient | None = None
        self.feed: asyncio.Task | None = None

    async def get(self) -> Aggregator:
        async with self.lock:
            if self.service is None:
                self.client = httpx.AsyncClient(timeout=8, follow_redirects=False)
                market = Coinbase(self.client)
                live = LiveCandle(market)
                secret = self.settings.gemini_api_key
                gemini = Gemini(
                    self.client,
                    secret.get_secret_value() if secret else None,
                    self.settings.gemini_model,
                )
                self.service = Aggregator(
                    market, live, gemini, store=self.store, chain=self.chain, primary=self.primary
                )
                if not self.store and not self.primary:
                    self.feed = asyncio.create_task(live.run())
            return self.service

    async def close(self):
        if self.client is not None:
            tasks = list(self.service.gemini.inflight.values())
            if self.feed:
                tasks.append(self.feed)
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            await self.client.aclose()


router = APIRouter(prefix="/api/v1/aggregator", tags=["AI Live"])


@router.get("/chart")
async def chart(
    request: Request,
    selected: Annotated[date | None, Query(alias="date")] = None,
    provider: Literal["coingecko", "coinbase"] | None = None,
) -> Chart:
    if provider and (not selected or selected >= utcnow().date()):
        raise ApiError(422, "INVALID_CHART_DATE", "Choose a completed UTC date for replay.")
    service = await request.app.state.aggregator.get()
    response, _ = await service.data(selected, provider=provider)
    return response


@router.get("/ticker")
def ticker(request: Request) -> Ticker:
    primary = request.app.state.aggregator.primary
    if primary:
        try:
            return primary.ticker()
        except ERRORS:
            pass
    raise ApiError(503, "TICKER_UNAVAILABLE", "Live market prices are unavailable.")


@router.get("/recommendations")
async def recommendations(
    request: Request,
    selected: Annotated[date | None, Query(alias="date")] = None,
    horizon: Annotated[int, Query()] = 7,
) -> Ranking:
    if horizon not in (7, 14, 30):
        raise ApiError(422, "INVALID_HORIZON", "Choose a 7, 14 or 30 day horizon.")
    service = await request.app.state.aggregator.get()
    return await service.recommendations(selected, horizon)


@router.post("/backtests")
async def backtest(body: BacktestRequest, request: Request) -> Backtest:
    service = await request.app.state.aggregator.get()
    snapshot, _ = await service.lookup(body.snapshot_id)
    for card in snapshot.ranking.recommendations:
        if card.method_id == body.method_id:
            return Backtest(
                snapshot_id=body.snapshot_id,
                horizon=snapshot.ranking.horizon,
                recommendation=card,
                matches=snapshot.matches[body.method_id],
            )
    raise ApiError(404, "METHOD_NOT_IN_SNAPSHOT", "Method unavailable in this snapshot.")


@router.get("/explanations/{snapshot_id}")
async def explanation(snapshot_id: UUID, request: Request) -> Explanation:
    aggregator = await request.app.state.aggregator.get()
    snapshot, cached = await aggregator.lookup(snapshot_id)
    if cached:
        return cached
    ranking = snapshot.ranking
    cards = ranking.recommendations
    store = aggregator.store
    if store and cards and aggregator.gemini.key and not await asyncio.to_thread(store.reserve):
        return Explanation(
            snapshot_id=snapshot_id,
            status="rate_limited",
            retry_after_seconds=60,
            evidence={card.method_id: card.evidence for card in cards},
        )
    result = await aggregator.gemini.explain(snapshot_id, ranking.chart.candles, cards)
    if store:
        aggregator.gemini.inflight.pop(snapshot_id, None)
        if result.status == "gemini":
            await asyncio.to_thread(store.explain, snapshot_id, result.model_dump_json())
    return result
