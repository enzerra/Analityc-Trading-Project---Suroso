"""Coinbase Exchange SOL/USD candles and the in-progress UTC trading day."""

import asyncio
import json
import logging
from datetime import UTC, date, datetime, time
from time import monotonic

import httpx
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

from app.aggregator_engine import WINDOW, Candle
from app.errors import ApiError
from app.schemas import DAY

PRODUCT = "SOL-USD"
REST = f"https://api.exchange.coinbase.com/products/{PRODUCT}"
STREAM = "wss://ws-feed.exchange.coinbase.com"
FIRST_DAY = date(2021, 6, 17)
PAGE_DAYS = 299
LOG = logging.getLogger(__name__)


def utcnow():
    return datetime.now(UTC)


def midnight(day):
    return datetime.combine(day, time.min, UTC)


class Coinbase:
    def __init__(self, client: httpx.AsyncClient, *, clock=utcnow):
        self.client = client
        self.clock = clock
        self.pages: dict[tuple[date, date], tuple[float, list[Candle]]] = {}
        self.page_lock = asyncio.Lock()

    async def candles(self, first: date, last: date) -> list[Candle]:
        response = await self.client.get(
            f"{REST}/candles",
            params={
                "start": midnight(first).isoformat(),
                "end": midnight(last + DAY).isoformat(),
                "granularity": 86400,
            },
        )
        rows = response.raise_for_status().json()
        if not isinstance(rows, list):
            raise TypeError("Invalid Coinbase candles payload")
        bars = {}
        for stamp, low, high, opening, closing, volume in rows:
            if type(stamp) is not int or stamp % 86400:
                raise ValueError("Invalid Coinbase candle timestamp")
            day = datetime.fromtimestamp(stamp, UTC).date()
            if first <= day <= last and volume > 0:
                if day in bars:
                    raise ValueError("Duplicate Coinbase candle")
                bars[day] = Candle(date=day, open=opening, high=high, low=low, close=closing)
        return sorted(bars.values(), key=lambda bar: bar.date)

    async def closed(self, first: date, last: date) -> list[Candle]:
        today = self.clock().date()
        first = max(first, FIRST_DAY)
        last = min(last, today - DAY)
        if first > last:
            return []
        origin = FIRST_DAY.toordinal()
        first_page = first.toordinal() - (first.toordinal() - origin) % PAGE_DAYS

        async def page(start):
            stop = min(start + (PAGE_DAYS - 1) * DAY, today - DAY)
            cached = self.pages.get((start, stop))
            if cached and monotonic() < cached[0]:
                return cached[1]
            bars = await self.candles(start, stop)
            # Refresh the newly closed bucket until the exchange publishes it.
            ttl = 8 if stop == today - DAY and (not bars or bars[-1].date != stop) else 3600
            self.pages[(start, stop)] = monotonic() + ttl, bars
            return bars

        async with self.page_lock:
            try:
                batches = await asyncio.gather(
                    *(
                        page(date.fromordinal(i))
                        for i in range(first_page, last.toordinal() + 1, PAGE_DAYS)
                    ),
                    return_exceptions=True,
                )
                for result in batches:
                    if isinstance(result, BaseException):
                        raise result
            except (httpx.HTTPError, ValueError, TypeError, OverflowError, OSError) as exc:
                raise ApiError(
                    503, "COINBASE_UNAVAILABLE", "Coinbase data is unavailable."
                ) from exc
            if len(self.pages) > 64:
                self.pages = {key: val for key, val in self.pages.items() if val[0] > monotonic()}
        return [bar for batch in batches for bar in batch if first <= bar.date <= last]


class LiveCandle:
    def __init__(self, market: Coinbase):
        self.market = market
        self.bar: Candle | None = None
        self.trade_id: int | None = None
        self.updated_at: datetime | None = None
        self.connected = False
        self.poll_lock = asyncio.Lock()
        self.next_poll = 0.0

    async def poll(self):
        """Refresh a suspended function with actual trades after the daily OHLC seed."""
        async with self.poll_lock:
            today = self.market.clock().date()
            previous = self.for_day(today)
            if previous and monotonic() < self.next_poll:
                return
            rows = await self.market.candles(today, today)
            if not rows:
                raise ValueError("Waiting for Coinbase daily candle")
            response = await self.market.client.get(f"{REST}/trades", params={"limit": 100})
            trades = []
            for item in response.raise_for_status().json():
                stamp = datetime.fromisoformat(item["time"]).astimezone(UTC)
                if stamp.date() == today:
                    trades.append((int(item["trade_id"]), stamp, float(item["price"])))
            if not trades:
                raise ValueError("Waiting for today's first Coinbase trade")
            latest, stamp, close = max(trades)
            if previous and self.trade_id is not None and latest < self.trade_id:
                raise ValueError("Coinbase trades are behind the last update")
            base = rows[-1]
            prices = [price for _, _, price in trades]
            if previous:
                prices.extend((previous.high, previous.low))
            self.bar = Candle(
                date=today,
                open=base.open,
                high=max(base.high, *prices),
                low=min(base.low, *prices),
                close=close,
            )
            self.trade_id = latest
            self.updated_at = stamp
            self.next_poll = monotonic() + 2

    def apply_match(self, message):
        stamp = datetime.fromisoformat(message["time"]).astimezone(UTC)
        day = self.market.clock().date()
        trade_id = int(message["trade_id"])
        if self.trade_id is not None and trade_id <= self.trade_id:
            return
        if self.trade_id is not None and trade_id != self.trade_id + 1:
            raise ValueError("A Coinbase match was missed")
        self.trade_id = trade_id
        if stamp.date() != day:
            return
        price = float(message["price"])
        base = self.bar if self.bar and self.bar.date == day else None
        self.bar = Candle(
            date=day,
            open=base.open if base else price,
            high=max(base.high, price) if base else price,
            low=min(base.low, price) if base else price,
            close=price,
        )
        self.updated_at = stamp

    async def seed(self):
        now = self.market.clock()
        rows = await self.market.candles(now.date(), now.date())
        self.bar = rows[-1] if rows else None
        self.updated_at = now if rows else None

    async def session(self):
        async with connect(STREAM, open_timeout=8, close_timeout=2) as socket:
            await socket.send(
                json.dumps(
                    {
                        "type": "subscribe",
                        "product_ids": [PRODUCT],
                        "channels": ["matches", "heartbeat"],
                    }
                )
            )
            message = json.loads(await asyncio.wait_for(socket.recv(), 8))
            if message.get("type") != "subscriptions":
                raise ValueError("Coinbase subscription rejected")
            await self.seed()
            self.trade_id = None
            caught_up = False
            missed = 0
            while True:
                message = json.loads(await asyncio.wait_for(socket.recv(), 8))
                if message.get("product_id") != PRODUCT:
                    continue
                if message.get("type") == "match":
                    self.apply_match(message)
                elif message.get("type") == "heartbeat":
                    stamp = datetime.fromisoformat(message["time"]).astimezone(UTC)
                    if not caught_up:
                        if (self.market.clock() - stamp).total_seconds() > 3:
                            continue
                        caught_up = True
                        self.connected = True
                        if self.trade_id is None:
                            self.trade_id = int(message["last_trade_id"])
                    missed = missed + 1 if int(message["last_trade_id"]) > self.trade_id else 0
                    if missed >= 2:
                        raise ValueError("Coinbase heartbeat reported missing trades")

    async def run(self):
        delay = 2
        while True:
            try:
                await self.session()
            except (httpx.HTTPError, WebSocketException, OSError, ValueError, KeyError, TypeError):
                LOG.info("Coinbase trade feed reconnecting")
            finally:
                if self.connected:
                    delay = 2
                self.connected = False
            try:
                await self.seed()
            except (httpx.HTTPError, OSError, ValueError, TypeError):
                LOG.info("Coinbase provisional REST candle unavailable")
            await asyncio.sleep(delay)
            delay = min(30, delay * 2)

    def for_day(self, day: date):
        return self.bar if self.bar and self.bar.date == day else None


def chart_bars(bars: list[Candle], as_of: date) -> list[Candle]:
    return [bar for bar in bars if as_of - (WINDOW - 1) * DAY <= bar.date <= as_of]
