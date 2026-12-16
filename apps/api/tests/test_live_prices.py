import asyncio
import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import httpx
import pytest

from app.aggregator import Aggregator
from app.aggregator_engine import HISTORY_DAYS, Candle
from app.live_prices import LivePrices, Unavailable
from app.schemas import DAY

NOW = datetime(2026, 4, 16, 10, tzinfo=UTC)


def provider(db, now, handler):
    return LivePrices(db, "private", clock=lambda: now[0], transport=httpx.MockTransport(handler))


def test_socket_auth_is_private_and_only_sol_usd_is_accepted(monkeypatch):
    now = [NOW]
    frames = iter(
        [
            {"type": "welcome"},
            {"type": "confirm_subscription"},
            {"c": "C1", "i": "bitcoin", "vs": "usd", "p": 10000, "t": 1},
            {"c": "C1", "i": "solana", "vs": "eur", "p": 15, "t": 2},
            {"c": "C1", "i": "solana", "vs": "usd", "p": 91, "t": NOW.timestamp()},
        ]
    )
    sent = []

    def connect(url, additional_headers, **kwargs):
        assert "private" not in url
        assert additional_headers == {"x-cg-pro-api-key": "private"}
        return nullcontext(
            SimpleNamespace(
                recv=lambda timeout: json.dumps(next(frames)),
                send=lambda value: sent.append(json.loads(value)),
            )
        )

    monkeypatch.setattr("app.live_prices.connect", connect)
    value = provider(None, now, None).stream()
    assert value == {"price": 91, "time": NOW.timestamp()}
    assert json.loads(sent[1]["data"])["coin_id"] == ["solana"]


def test_historical_window_respects_four_year_api_limit(monkeypatch):
    calls = []

    def fetch(state, first, last, deadline):
        from app.schemas import valid_range

        assert valid_range(first, last)
        calls.append((first, last))
        return SimpleNamespace(
            coverage=SimpleNamespace(gaps=[]),
            bars=[
                Candle(date=first + i * DAY, open=50, low=40, high=60, close=55)
                for i in range((last - first).days + 1)
            ],
        )

    monkeypatch.setattr("app.live_prices.market.load_series", fetch)
    source = provider(None, [NOW], None)
    source.state = SimpleNamespace(settings=SimpleNamespace(max_history_days=1461))
    last = NOW.date() - DAY
    bars = source.closed(last - HISTORY_DAYS * DAY, last)
    assert len(bars) == HISTORY_DAYS + 1 and len(calls) == 2
    assert bars[-1].date == last and len({b.date for b in bars}) == len(bars)


def test_ticker_batch_is_shared_by_workers_and_rejects_stale_quotes(db):
    calls = []
    now = [NOW]

    def respond(request):
        calls.append(request)
        assert request.headers["x-cg-pro-api-key"] == "private"
        assert "private" not in str(request.url)
        assert len(request.url.params["ids"].split(",")) == 15
        if len(calls) > 1:
            return httpx.Response(429)
        values = {
            name: {"usd": 12, "usd_24h_change": -5, "last_updated_at": NOW.timestamp()}
            for name in request.url.params["ids"].split(",")
        }
        values["bitcoin"]["usd_24h_change"] = None
        values["ripple"]["last_updated_at"] -= 400
        return httpx.Response(200, json=values)

    workers = [provider(db, now, respond) for _ in range(3)]
    with ThreadPoolExecutor(3) as pool:
        batch = list(pool.map(lambda worker: worker.ticker(), workers))
    assert len(calls) == 1 and batch[0] == batch[1] == batch[2]
    assert len(batch[0]["quotes"]) == 12
    assert batch[0]["quotes"]["ETH"]["change"] == -5
    assert {"SOL", "BTC", "XRP"}.isdisjoint(batch[0]["quotes"])
    now[0] += timedelta(seconds=35)
    for worker in workers:
        with pytest.raises(Unavailable):
            worker.ticker()
    assert len(calls) == 2


def test_one_stream_read_shared_across_workers_preserves_day_extremes_and_rolls(db):
    now = [NOW]
    reads = []

    def spot():
        reads.append(now[0])
        return {"price": 113 if len(reads) == 1 else 102, "time": now[0].timestamp()}

    def seed(request):
        assert request.url.path.endswith("/market_chart/range")
        midnight = now[0].replace(hour=0, minute=0, second=0)
        return httpx.Response(
            200,
            json={
                "prices": [
                    [(midnight.timestamp() - 5) * 1000, 199],
                    [midnight.timestamp() * 1000, 100],
                    [(midnight.timestamp() + 1) * 1000, 97],
                    [now[0].timestamp() * 1000, 101],
                    [(now[0].timestamp() + 400) * 1000, 200],
                ]
            },
        )

    workers = [provider(db, now, seed) for _ in range(3)]
    for worker in workers:
        worker.stream = spot
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(lambda worker: worker.current(99), workers))
    assert len(reads) == 1 and results[0] == results[1] == results[2]
    assert results[0][0] == Candle(date=NOW.date(), open=100, high=113, low=97, close=113)
    now[0] += timedelta(seconds=20)
    bar, stamp, channel = workers[1].current(99)
    assert (bar.high, bar.close, stamp, channel) == (113, 102, now[0], "websocket")
    now[0] += DAY
    assert workers[0].current(99)[0].high == 102


def test_stream_failure_uses_recent_coingecko_rest_then_expires(db):
    now = [NOW]

    def respond(request):
        if request.url.path.endswith("/simple/price"):
            return httpx.Response(
                200,
                json={
                    "solana": {"usd": 91, "last_updated_at": NOW.timestamp(), "usd_24h_change": 2}
                },
            )
        return httpx.Response(
            200,
            json={
                "prices": [
                    [NOW.replace(hour=0).timestamp() * 1000, 89],
                    [NOW.timestamp() * 1000, 90],
                ]
            },
        )

    worker = provider(db, now, respond)
    worker.stream = lambda: (_ for _ in ()).throw(TimeoutError())
    bar, stamp, channel = worker.current(89)
    assert (bar.close, stamp, channel) == (91, NOW, "rest")
    now[0] += timedelta(minutes=3)
    with pytest.raises(Unavailable):
        worker.current(89)


def test_failover_and_recovery_keep_a_single_source_for_each_chart():
    today = NOW.date()

    def bars(price):
        return [
            Candle(date=today - i * DAY, open=price, high=price, low=price, close=price)
            for i in range(38)
        ][::-1]

    async def closed(*args):
        return bars(84)[:-1]

    class Primary:
        online = True

        def closed(self, first, last):
            return bars(61)[:-1]

        def current(self, previous):
            if not self.online:
                raise Unavailable()
            return bars(61)[-1], NOW, "websocket"

    async def run():
        gecko = Primary()

        async def poll():
            assert not gecko.online

        live = SimpleNamespace(for_day=lambda day: bars(84)[-1], updated_at=NOW, connected=True)
        live.poll = poll
        service = Aggregator(
            SimpleNamespace(closed=closed), live, None, clock=lambda: NOW, primary=gecko
        )
        for online in (True, False, True):
            gecko.online = online
            chart, data = await service.data(None)
            assert chart.status == "live"
            assert chart.source == ("CoinGecko" if online else "Coinbase Exchange")
            assert {bar.close for bar in data} == {61 if online else 84}
        replay, _ = await service.data(today - DAY, provider="coinbase")
        assert replay.source == "Coinbase Exchange"

    asyncio.run(run())
