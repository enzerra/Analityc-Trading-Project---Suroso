import asyncio
import json
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from app import aggregator_engine
from app.aggregator import Aggregator
from app.aggregator_engine import HISTORY_DAYS, WINDOW, Candle, build_live_catalog, rank, rank_live
from app.aggregator_gemini import Gemini
from app.aggregator_market import Coinbase, LiveCandle
from app.engine.rules import Evidence
from app.errors import ApiError
from app.main import create_app
from app.schemas import DAY

BASE = "/api/v1/aggregator"


def series(n=240):
    start = date(2025, 1, 1)
    result = []
    for i in range(n):
        close = 110 + [0, 3, 1, 4, 2][i % 5] + i / 1000
        result.append(
            Candle(
                date=start + i * DAY,
                close=close,
                high=close + 0.2,
                open=close - 0.3,
                low=close - (4 if i % 5 == 4 else 0.4),
            )
        )
    return result


@pytest.mark.parametrize("horizon", [7, 14, 30])
def test_rank_uses_only_complete_same_rule_windows_and_earlier_exact_closes(horizon):
    bars = series(1520 if horizon == 7 else 480)
    day = bars[-6].date
    cards, matches = rank(bars, day, horizon)
    assert 1 <= len(cards) <= 2
    card = next(c for c in cards if c.method_id == "bullish_pin_bar")
    rows = matches[card.method_id]
    closes = {bar.date: bar.close for bar in bars}
    assert len(rows) == card.totals.evaluated
    assert card.totals.correct == sum(row.outcome == "correct" for row in rows)
    assert card.similarity == max(row.score for row in rows)
    assert all(row.evidence.rule == card.method_id and row.score >= 85 for row in rows)
    assert all(row.start_date >= day - HISTORY_DAYS * DAY for row in rows)
    assert all(row.evaluation_date < day - (WINDOW - 1) * DAY for row in rows)
    assert all(row.evaluation_date == row.confirmation_date + horizon * DAY for row in rows)
    assert all(row.evaluation_price == closes[row.evaluation_date] for row in rows)

    gap = rows[0].evaluation_date
    _, without_gap = rank([bar for bar in bars if bar.date != gap], day, horizon)
    assert gap not in {row.evaluation_date for row in without_gap[card.method_id]}
    assert rank([bar for bar in bars if bar.date != day - 8 * DAY], day, horizon) == ([], {})
    short = [bar for bar in bars if day - 43 * DAY <= bar.date <= day]
    assert rank(short, day, horizon) == ([], {})


class Market:
    def __init__(self, bars, clock):
        self.bars = bars
        self.clock = clock

    async def closed(self, first, last):
        return [b for b in self.bars if first <= b.date <= last and b.date < self.clock().date()]


def test_api_backtest_keeps_snapshot_counts_and_rejects_stale_or_foreign_methods():
    bars = series()
    as_of = bars[-1].date

    def clock():
        return datetime.combine(as_of + DAY, datetime.min.time(), UTC)

    timer = [1]
    market = Market(bars, clock)
    service = Aggregator(
        market,
        LiveCandle(market),
        Gemini(None, None, "unused"),
        clock=clock,
        timer=lambda: timer[0],
    )
    with TestClient(create_app(aggregator_service=service), base_url="http://localhost") as client:
        params = {"date": as_of.isoformat(), "horizon": 7}
        response = client.get(f"{BASE}/recommendations", params=params)
        assert response.status_code == 200
        ranking = response.json()
        snapshot = ranking["snapshot_id"]
        assert ranking["chart"]["status"] == "confirmed"
        assert len(ranking["chart"]["candles"]) == WINDOW
        assert ranking["recommendations"]
        assert (
            client.get(f"{BASE}/recommendations", params=params).json()["snapshot_id"] == snapshot
        )
        for card in ranking["recommendations"]:
            payload = {"snapshot_id": snapshot, "method_id": card["method_id"]}
            result = client.post(f"{BASE}/backtests", json=payload).json()
            assert result["recommendation"] == card
            assert len(result["matches"]) == card["totals"]["evaluated"]
            assert card["small_sample"] == (10 <= len(result["matches"]) < 30)
        fallback = client.get(f"{BASE}/explanations/{snapshot}").json()
        assert fallback["status"] == "not_configured"
        assert set(fallback["evidence"]) == {c["method_id"] for c in ranking["recommendations"]}
        assert client.get(f"{BASE}/recommendations?horizon=10").status_code == 422
        assert (
            client.post(f"{BASE}/backtests", json={**payload, "method_id": "unknown"}).status_code
            == 404
        )
        timer[0] += 600
        expired = client.post(f"{BASE}/backtests", json=payload)
        assert expired.status_code == 409
        assert expired.json()["error"]["code"] == "SNAPSHOT_EXPIRED"


def test_live_rollover_uses_official_close_and_waits_for_gaps():
    bars = series()
    last = bars.pop()
    now = [datetime.combine(last.date, datetime.min.time(), UTC) + timedelta(hours=23)]
    market = Market(bars, lambda: now[0])
    live = LiveCandle(market)
    live.bar = last
    live.connected = True
    live.trade_id = 4
    service = Aggregator(market, live, Gemini(None, None, "unused"), clock=market.clock)
    with TestClient(create_app(aggregator_service=service), base_url="http://localhost") as client:

        def get_chart():
            return client.get(f"{BASE}/chart").json()

        assert get_chart()["status"] == "live"
        assert get_chart()["provisional_date"] == last.date.isoformat()

        now[0] = now[0].replace(hour=0) + DAY
        assert get_chart()["status"] == "reconnecting"
        assert get_chart()["provisional_date"] is None
        live.apply_match({"time": now[0].isoformat(), "trade_id": 5, "price": "131"})
        assert get_chart()["status"] == "gap"  # Previous day not yet published by REST.
        bars.append(Candle(date=last.date, open=115, high=124, low=114, close=122))
        live.apply_match({"time": now[0].isoformat(), "trade_id": 6, "price": "134"})
        live.apply_match({"time": now[0].isoformat(), "trade_id": 5, "price": "129"})
        chart = get_chart()
        assert chart["status"] == "live"
        assert chart["candles"][-2]["close"] == 122
        assert chart["candles"][-1]["open"] == 131
        assert chart["candles"][-1]["close"] == 134
        with pytest.raises(ValueError, match="missed"):
            live.apply_match({"time": now[0].isoformat(), "trade_id": 8, "price": "129"})
        live.connected = False
        assert get_chart()["status"] == "reconnecting"
        assert client.get(f"{BASE}/recommendations").json()["recommendations"] == []


def test_live_trade_changes_top_three_and_keeps_earlier_backtest(monkeypatch):
    candles = series(240)
    today = candles[-1].date
    start = candles[0].date
    methods = ("bullish_pin_bar", "bearish_pin_bar", "support_bounce", "resistance_rejection")
    shapes = [(-0.1, 0.1, 10), (0.1, 10, 0.1), (-0.2, 1, 1), (0.2, 3, 7)]
    for i in range(4, len(candles) - 1, 5):
        bar = candles[i]
        opening, high, low = shapes[(i // 5) % 4]
        candles[i] = Candle(
            date=bar.date,
            open=bar.close + opening,
            high=bar.close + high,
            low=bar.close - low,
            close=bar.close,
        )

    def fixture_rule(window, method):
        day = window[-1].date
        i = (day - start).days
        if day != today and i % 5 == 4 and method == methods[(i // 5) % 4]:
            return Evidence(rule=method, reason="Fixture riwayat pola.")
        return None

    monkeypatch.setattr(aggregator_engine, "rule_evidence", fixture_rule)
    now = datetime.combine(today, datetime.min.time(), UTC)
    market = Market(candles, lambda: now)
    live = LiveCandle(market)
    close = candles[-1].close
    live.bar = Candle(date=today, open=close - 0.1, high=close + 0.1, low=close - 10, close=close)
    live.connected = True
    service = Aggregator(market, live, Gemini(None, None, "unused"), clock=market.clock)
    from types import SimpleNamespace

    from app.onchain import History

    history = History(volumes={today - i * DAY: 100 for i in range(1, 241)}, fetched_at=now)
    history.volumes[today - DAY] = 250
    service.chain = SimpleNamespace(history=lambda: history)
    with TestClient(create_app(aggregator_service=service), base_url="http://localhost") as client:
        first = client.get(f"{BASE}/recommendations").json()
        cards = first["recommendations"]
        assert first["ranking_mode"] == "live_similarity"
        assert cards[0]["onchain"]["current"]["ratio"] == 2.5
        assert cards[0]["onchain"]["normal"]["evaluated"] == cards[0]["totals"]["evaluated"]
        assert any(fact["id"] == "orca_volume" for fact in cards[0]["evidence"])
        history.volumes[today - DAY] = 80
        assert len(cards) == 3 and cards[0]["method_id"] == "bullish_pin_bar"
        assert all(not card["detected"] for card in cards)
        assert cards[0]["totals"]["accuracy_pct"] is None
        payload = {"snapshot_id": first["snapshot_id"], "method_id": cards[0]["method_id"]}
        original = client.post(f"{BASE}/backtests", json=payload).json()
        assert original["matches"] and len(original["matches"]) == cards[0]["totals"]["evaluated"]
        assert all(
            row["evaluation_date"] < first["chart"]["candles"][0]["date"]
            for row in original["matches"]
        )

        for trade_id, price in [(1, close + 100), (2, close)]:
            live.apply_match({"time": now.isoformat(), "trade_id": trade_id, "price": str(price)})
        second = client.get(f"{BASE}/recommendations").json()
        assert second["snapshot_id"] != first["snapshot_id"]
        assert second["recommendations"][0]["method_id"] == "bearish_pin_bar"
        assert [c["method_id"] for c in second["recommendations"]] != [
            c["method_id"] for c in cards
        ]
        assert client.post(f"{BASE}/backtests", json=payload).json() == original


def test_live_comparison_uses_older_templates_for_current_and_control_charts(monkeypatch):
    history = series(760)
    first = history[0].date
    method = "support_bounce"
    held_out_end = history[-2].date
    expose_late_pattern = False

    def fixture_rule(window, name):
        day = window[-1].date
        if name == method and (
            (day - first).days % 11 == 0 or (expose_late_pattern and day == held_out_end)
        ):
            return Evidence(rule=method, reason="Fixture riwayat pola.")
        return None

    monkeypatch.setattr(aggregator_engine, "rule_evidence", fixture_rule)
    original = build_live_catalog(history)
    original_control_basis = original.reference[method]
    assert original_control_basis[1] >= 8
    earliest_control = list(range(len(history) - WINDOW, len(history) - 520 - 1, -WINDOW))[-1]
    assert all(
        position + WINDOW - 1 < earliest_control
        for position in original.positions[: original.reference_limit]
    )

    # A nearly identical pattern inside the control period cannot enter the live reference search.
    query = [
        bar.model_copy(update={"date": bar.date + (WINDOW + 8) * DAY})
        for bar in history[-WINDOW - 1 : -1]
    ]
    before, _ = rank_live(query, original, 7)
    expose_late_pattern = True
    modified = build_live_catalog(history)
    after, _ = rank_live(query, modified, 7)
    assert len(modified.events[method]) == len(original.events[method]) + 1
    assert modified.reference[method] == original_control_basis
    assert before[0].similarity == after[0].similarity
    assert after[0].shape_comparison.baseline == original_control_basis[0]
    assert after[0].shape_comparison.points_above_baseline == pytest.approx(
        after[0].similarity - original_control_basis[0]
    )


def test_coinbase_rest_retains_only_closed_nonempty_buckets_and_retries_new_close():
    calls = []
    now = datetime(2026, 1, 3, tzinfo=UTC)
    today = int(now.timestamp())
    failures = [True, False]

    def exchange(request):
        calls.append(request.url)
        if failures.pop(0):
            return httpx.Response(503)
        return httpx.Response(
            200,
            json=[
                [today, 99, 102, 100, 101, 10],
                [today - 86400, 99, 102, 100, 101, 10],
                [today - 2 * 86400, 0, 0, 0, 0, 0],
            ],
        )

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(exchange)) as client:
            market = Coinbase(client, clock=lambda: now)
            with pytest.raises(ApiError, match="COINBASE_UNAVAILABLE"):
                await market.closed(now.date() - 2 * DAY, now.date())
            bars = await market.closed(now.date() - 2 * DAY, now.date())
            assert [bar.date for bar in bars] == [now.date() - DAY]
            assert await market.closed(now.date() - 2 * DAY, now.date()) == bars
            assert len(calls) == 2

    asyncio.run(run())


@pytest.mark.parametrize(
    "mode", ["success", "foreign_method", "foreign_evidence", "timeout", "quota"]
)
def test_gemini_validates_snapshot_evidence_and_limits_shared_calls(mode):
    calls = []
    bars = series()
    cards, _ = rank(bars, bars[-1].date, 7)
    assert cards
    snapshot = uuid4()

    def google(request):
        calls.append(request)
        assert not request.url.query
        assert request.headers["x-goog-api-key"] == "test-secret"
        body = json.loads(request.content)
        chart = json.loads(body["contents"][0]["parts"][0]["text"])
        assert set(chart) == {"symbol", "timeframe", "candles", "evidence"}
        assert len(chart["candles"]) == WINDOW
        if mode == "timeout":
            raise httpx.ReadTimeout("simulated", request=request)
        if mode == "quota":
            return httpx.Response(429, headers={"retry-after": "120"})
        methods = [
            {"method_id": card.method_id, "evidence_ids": [card.evidence[-1].id]} for card in cards
        ]
        if mode == "foreign_method":
            methods[0]["method_id"] = "invented"
        if mode == "foreign_evidence":
            methods[0]["evidence_ids"] = ["invented"]
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "finishReason": "STOP",
                        "content": {"parts": [{"text": json.dumps({"methods": methods})}]},
                    }
                ]
            },
        )

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(google)) as client:
            clock = [1]
            gemini = Gemini(client, "test-secret", "gemini-3.5-flash-lite", clock=lambda: clock[0])
            result, duplicate = await asyncio.gather(
                *(gemini.explain(snapshot, bars[-WINDOW:], cards) for _ in range(2))
            )
            assert duplicate == result
            assert result.status == ("gemini" if mode == "success" else "unavailable")
            assert result.snapshot_id == snapshot
            for card in cards:
                assert result.evidence[card.method_id] == (
                    [card.evidence[-1]] if mode == "success" else card.evidence
                )
            denied = await gemini.explain(uuid4(), bars[-WINDOW:], cards)
            assert denied.status == "rate_limited"
            assert denied.retry_after_seconds >= (120 if mode == "quota" else 60)
            assert len(calls) == 1
            clock[0] += 121
            assert await gemini.explain(snapshot, bars[-WINDOW:], cards) == result
            assert len(calls) == (1 if mode == "success" else 2)

    asyncio.run(run())


def test_functions_share_snapshots_explanations_and_limit(db):
    from sqlalchemy import text

    from app.aggregator_store import LiveStore

    bars = series()
    day = bars[-1].date
    market = Market(bars, lambda: datetime.combine(day + DAY, datetime.min.time(), UTC))

    def worker():
        service = Aggregator(
            market,
            LiveCandle(market),
            Gemini(None, None, "unused"),
            clock=market.clock,
            store=LiveStore(db),
        )
        return TestClient(create_app(db=db, aggregator_service=service))

    with worker() as first, worker() as second:
        report = first.get(f"{BASE}/recommendations?date={day}").json()
        key = report["snapshot_id"]
        card = report["recommendations"][0]
        body = {"method_id": card["method_id"], "snapshot_id": key}
        answer = second.post(f"{BASE}/backtests", json=body).json()
        assert answer["recommendation"] == card
        assert len(answer["matches"]) == card["totals"]["evaluated"]
        assert LiveStore(db).reserve()
        assert not LiveStore(db).reserve()
        path = f"{BASE}/explanations/{key}"
        evidence = second.get(path).json()
        assert evidence["status"] == "not_configured"
        evidence["status"] = "gemini"
        LiveStore(db).explain(key, json.dumps(evidence))
        assert first.get(path).json() == evidence
        with db.begin() as conn:
            conn.execute(text("UPDATE live_snapshots SET expires_at=now()"))
        assert second.post(f"{BASE}/backtests", json=body).status_code == 409
        assert first.get(path).status_code == 409


def test_function_live_refresh_uses_newest_trade_and_rejects_previous_utc_day():
    now = datetime(2026, 12, 16, 0, 0, 4, tzinfo=UTC)

    def exchange(request):
        if request.url.path.endswith("/candles"):
            return httpx.Response(200, json=[[int(now.timestamp()) - 4, 51, 52, 51, 51, 8]])
        assert request.url.path.endswith("/trades")
        return httpx.Response(
            200,
            json=[
                {"time": "2026-12-16T00:00:01Z", "trade_id": 111, "price": "50"},
                {"time": "2026-12-16T00:00:03.123456Z", "trade_id": 112, "price": "53"},
                {"time": "2026-12-15T23:59:59Z", "trade_id": 110, "price": "40"},
            ],
        )

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(exchange)) as client:
            live = LiveCandle(Coinbase(client, clock=lambda: now))
            await live.poll()
            assert live.bar == Candle(date=now.date(), open=51, high=53, low=50, close=53)
            assert live.updated_at == now.replace(second=3, microsecond=123456)

    asyncio.run(run())
