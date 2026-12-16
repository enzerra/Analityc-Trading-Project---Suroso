"""Shared CoinGecko prices for the SOL preview, AI Live and the market strip."""

import json
from datetime import UTC, datetime, timedelta
from math import isfinite
from threading import Lock
from time import monotonic, sleep

import httpx
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from websockets.exceptions import WebSocketException
from websockets.sync.client import connect

from app import market
from app.aggregator_engine import Candle
from app.aggregator_market import midnight, utcnow
from app.errors import ApiError
from app.schemas import DAY

BASE = "https://pro-api.coingecko.com/api/v3/"
STREAM = "wss://stream.coingecko.com/v1"
COINS = {
    "SOL": "solana",
    "BTC": "bitcoin",
    "ETH": "ethereum",
    "XRP": "ripple",
    "DOGE": "dogecoin",
    "ADA": "cardano",
    "AVAX": "avalanche-2",
    "LINK": "chainlink",
    "LTC": "litecoin",
    "BCH": "bitcoin-cash",
    "DOT": "polkadot",
    "UNI": "uniswap",
    "XLM": "stellar",
    "AAVE": "aave",
    "ETC": "ethereum-classic",
}


class Unavailable(Exception):
    """No fresh, complete result from this provider."""


ERRORS = (
    Unavailable,
    ApiError,
    httpx.HTTPError,
    WebSocketException,
    OSError,
    ValueError,
    TypeError,
    KeyError,
    OverflowError,
    IndexError,
    SQLAlchemyError,
)


def number(value):
    return type(value) in (float, int) and isfinite(value)


def recent(stamp, now, age=60):
    return number(stamp) and -10 <= now.timestamp() - stamp <= age


class LivePrices:
    def __init__(self, engine, key, *, state=None, clock=utcnow, transport=None):
        self.engine = engine
        self.state = state
        self.headers = {"x-cg-pro-api-key": key}
        self.clock = clock
        self.transport = transport
        self.history = []
        self.locks = {name: Lock() for name in ("history", "seed", "sol", "batch")}
        self.local = {}

    def closed(self, first, last):
        """Use the same completed daily OHLC series as the Backtest engine."""
        with self.locks["history"]:
            if self.history and self.history[0].date <= first and self.history[-1].date >= last:
                return [v for v in self.history if first <= v.date <= last]
            # Historical rankings include the selected day in addition to the
            # preceding four years. Respect the API's inclusive range limit.
            bars = []
            deadline = monotonic() + 20
            while first <= last:
                end = min(first + (self.state.settings.max_history_days - 1) * DAY, last)
                while not market.valid_range(first, end) and end > first:
                    end -= DAY
                result = market.load_series(self.state, first, end, deadline)
                if result.coverage.gaps:
                    raise Unavailable()
                bars.extend(Candle.model_validate(row, from_attributes=True) for row in result.bars)
                first = end + DAY
            if last == self.clock().date() - DAY:
                self.history = bars
            return bars

    def _cached(self, name, seconds, fetch):
        """Claim one short refresh lease across workers, without holding a DB connection during I/O."""
        with self.locks[name]:
            now = self.clock()
            until, value = self.local.get(name, (now, None))
            if now < until:
                if value is None:
                    raise Unavailable()
                return value
            params = {"name": "live/v1/" + name, "now": now, "lease": now + timedelta(seconds=18)}
            deadline = monotonic() + 7
            while True:
                with self.engine.begin() as db:
                    claimed = db.scalar(
                        text("""
                        INSERT INTO solana_pool_cache(name,refresh_after) VALUES(:name,:lease)
                        ON CONFLICT(name) DO UPDATE SET refresh_after=:lease
                        WHERE solana_pool_cache.refresh_after <= :now RETURNING true
                    """),
                        params,
                    )
                    row = db.execute(
                        text("""
                        SELECT payload, refresh_after FROM solana_pool_cache WHERE name=:name
                    """),
                        params,
                    ).one()
                old = row.payload or {}
                if claimed:
                    break
                if old.get("until", 0) > now.timestamp():
                    value = old.get("data")
                    self.local[name] = (row.refresh_after, value)
                    if value is None:
                        raise Unavailable()
                    return value
                if monotonic() >= deadline:
                    raise Unavailable()
                sleep(0.15)
                now = self.clock()
                params.update(now=now, lease=now + timedelta(seconds=18))
            prior = old.get("data") or old.get("retained")
            try:
                value = fetch(prior)
            except ERRORS:
                value = None
            end = self.clock()
            until = min(
                end + timedelta(seconds=seconds if value else 30), midnight(now.date() + DAY)
            )
            payload = {"until": until.timestamp(), "data": value}
            if value is None and name == "sol":
                # Keep past extrema for recovery without serving a stale price.
                payload["retained"] = prior
            with self.engine.begin() as db:
                saved = db.scalar(
                    text("""
                    UPDATE solana_pool_cache SET payload=cast(:payload AS jsonb),refresh_after=:until
                    WHERE name=:name AND refresh_after=:lease RETURNING true
                """),
                    {**params, "payload": json.dumps(payload, allow_nan=False), "until": until},
                )
            if not saved or end.date() != now.date():
                raise Unavailable()
            self.local[name] = (until, value)
            if value is None:
                raise Unavailable()
            return value

    def get(self, path, params):
        with httpx.Client(transport=self.transport, timeout=4, follow_redirects=False) as client:
            return (
                client.get(BASE + path, params=params, headers=self.headers)
                .raise_for_status()
                .json()
            )

    def batch(self):
        def fetch(_):
            raw = self.get(
                "simple/price",
                {
                    "ids": ",".join(COINS.values()),
                    "vs_currencies": "usd",
                    "precision": "full",
                    "include_last_updated_at": "true",
                    "include_24hr_change": "true",
                },
            )
            quotes = {}
            now = self.clock()
            for symbol, coin in COINS.items():
                row = raw.get(coin) if isinstance(raw, dict) else None
                if not isinstance(row, dict):
                    continue
                price, change, stamp = (
                    row.get("usd"),
                    row.get("usd_24h_change"),
                    row.get("last_updated_at"),
                )
                if (
                    number(price)
                    and price > 0
                    and number(change)
                    and change >= -100
                    and recent(stamp, now, 180)
                ):
                    quotes[symbol] = {"price": price, "change": change, "time": stamp}
            if not quotes:
                raise Unavailable()
            return quotes

        return self._cached("batch", 30, fetch)

    def ticker(self):
        quotes = {
            s: q
            for s, q in self.batch().items()
            if s != "SOL" and recent(q["time"], self.clock(), 180)
        }
        if len(quotes) < 3:
            raise Unavailable()
        return {"source": "CoinGecko", "currency": "USD", "quotes": quotes}

    def stream(self):
        """One authenticated SOL subscription per shared refresh, bounded for Vercel."""
        channel = json.dumps({"channel": "CGSimplePrice"}, separators=(",", ":"))
        deadline = monotonic() + 5
        with connect(
            STREAM, additional_headers=self.headers, open_timeout=3, close_timeout=0.5
        ) as ws:
            while monotonic() < deadline:
                msg = json.loads(ws.recv(timeout=max(0.01, deadline - monotonic())))
                if not isinstance(msg, dict):
                    continue
                if msg.get("type") == "welcome":
                    ws.send(json.dumps({"command": "subscribe", "identifier": channel}))
                elif msg.get("type") == "confirm_subscription":
                    data = {"action": "set_tokens", "coin_id": ["solana"], "vs_currencies": ["usd"]}
                    ws.send(
                        json.dumps(
                            {"command": "message", "identifier": channel, "data": json.dumps(data)}
                        )
                    )
                elif msg.get("c") == "C1" and msg.get("i") == "solana" and msg.get("vs") == "usd":
                    return {"price": msg["p"], "time": msg["t"]}
        raise Unavailable()

    def seed(self, _):
        now = self.clock()
        start = int(midnight(now.date()).timestamp())
        raw = self.get(
            "coins/solana/market_chart/range",
            {"vs_currency": "usd", "from": start, "to": int(now.timestamp())},
        )
        samples = sorted(
            (ms / 1000, p)
            for ms, p in raw["prices"]
            if number(ms) and number(p) and p > 0 and start <= ms / 1000 <= now.timestamp()
        )
        if not samples or samples[0][0] > start + 600 or now.timestamp() - samples[-1][0] > 1200:
            raise Unavailable()
        values = [v for _, v in samples]
        return {
            "open": values[0] if samples[0][0] == start else None,
            "high": max(values),
            "low": min(values),
        }

    def current(self, previous):
        def refresh(old):
            now = self.clock()
            day = now.date()
            seed = self._cached("seed", 300, self.seed)
            try:
                tick = self.stream()
                if not self.valid(tick, day):
                    raise Unavailable()
                channel = "websocket"
            except ERRORS:
                tick = self.batch()["SOL"]
                if not self.valid(tick, day):
                    raise Unavailable()
                channel = "rest"
            if old and old["date"] == day.isoformat() and old["time"] > tick["time"]:
                if recent(old["time"], self.clock(), 40):
                    return old
                raise Unavailable()
            opening = seed["open"] or previous
            prices = [opening, seed["high"], seed["low"], tick["price"]]
            if old and old["date"] == day.isoformat():
                prices.extend([old["high"], old["low"]])
            return {
                "date": day.isoformat(),
                "open": opening,
                "high": max(prices),
                "low": min(prices),
                "close": tick["price"],
                "time": tick["time"],
                "channel": channel,
            }

        row = self._cached("sol", 10, refresh)
        if not recent(row["time"], self.clock()) or row["date"] != self.clock().date().isoformat():
            raise Unavailable()
        return Candle.model_validate(row), datetime.fromtimestamp(row["time"], UTC), row["channel"]

    def valid(self, tick, day):
        return (
            number(tick["price"])
            and tick["price"] > 0
            and recent(tick["time"], self.clock(), 42)
            and datetime.fromtimestamp(tick["time"], UTC).date() == day
        )
