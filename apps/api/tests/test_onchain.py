from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from test_runs import run
from test_strategy import create, put

from app.schemas import DAY

NOW = datetime(2025, 1, 6, 5, tzinfo=UTC)
END = NOW.date()
ROOT = "/api/v1/onchain/solana"


def event(day, outcome="correct", training=False):
    return SimpleNamespace(id=uuid4(), confirmation_date=day, outcome=outcome, in_sample=training)


def test_unconfigured_has_no_invented_data(client):
    assert client.get(ROOT).status_code == 503
    assert client.get("/api/v1/coins").status_code == 200


def test_prior_day_only_fixed_calendar_and_matched_sample():
    from app.onchain import History, breakdown

    series = {END - i * DAY: 100 for i in range(36)}
    series[END - DAY] = 220
    series[END] = 9999
    history = History(volumes=series, fetched_at=NOW)
    rows = [
        event(END),
        event(END - DAY, "incorrect"),
        event(END - 6 * DAY),
        event(END, "unresolved"),
        event(END, training=True),
    ]
    result = breakdown(history, rows, END)
    assert result.current.ratio == 2.2
    assert result.current.day == END - DAY
    assert result.covered.evaluated == 2
    assert result.covered.correct == 1
    assert result.above.correct == result.normal.incorrect == 1
    assert result.above.accuracy_pct is None
    assert result.unresolved == result.in_sample == result.missing == 1
    assert [m.id for m in result.events] == [rows[0].id, rows[1].id]
    del history.volumes[END - 3 * DAY]
    assert breakdown(history, rows, END).covered.evaluated == 0


def test_percentages_have_an_explicit_denominator():
    from app.onchain import History, breakdown

    history = History(volumes={END - i * DAY: 10 for i in range(1, 55)}, fetched_at=NOW)
    report = breakdown(
        history, [event(END - i * DAY, "correct" if i < 7 else "incorrect") for i in range(10)], END
    )
    assert report.normal.accuracy_pct == 70
    assert report.above.evaluated == 0 and report.above.accuracy_pct is None


def test_onchain_uses_the_saved_run_and_owner(client):
    from app.onchain import History

    sid = create(client)["id"]
    assert put(client, sid).status_code == 200
    saved = run(client, sid).json()
    path = "/api/v1/backtests/" + saved["id"]
    history = History(volumes={END - i * DAY: 100 for i in range(45)}, fetched_at=NOW)
    client.app.state.chain.history = lambda: history
    answer = client.get(path + "/onchain").raise_for_status().json()
    assert answer["run_id"] == saved["id"]
    assert answer["report"]["normal"]["correct"] == 1
    assert (
        answer["report"]["events"][0]["id"]
        == client.get(path + "/matches").json()["items"][0]["id"]
    )
    with TestClient(client.app) as other:
        other.get("/api/v1/coins")
        assert other.get(path + "/onchain").status_code == 403


def test_pool_identity_pagination_partial_day_and_shared_cache(db):
    from app.onchain import POOL, SOL, USDC, Feed

    calls = []

    def response(req):
        assert req.headers["x-cg-pro-api-key"] == "server-key"
        assert req.url.path.startswith("/api/v3/onchain/networks/solana/pools/" + POOL)
        calls.append(req.url)
        meta = {"base": {"address": SOL}, "quote": {"address": USDC}}
        assert req.url.params["currency"] == "usd"
        stamp = int(datetime(2025, 1, 6, tzinfo=UTC).timestamp())
        if "before_timestamp" not in req.url.params:
            bars = [[stamp - i * 86400, 2, 3, 1, 2, 10 + i] for i in range(180)]
        else:
            assert int(req.url.params["before_timestamp"]) == stamp - 179 * 86400 - 1
            bars = [[stamp - 180 * 86400, 2, 3, 1, 2, 77]]
        return httpx.Response(
            200, json={"meta": meta, "data": {"attributes": {"ohlcv_list": bars}}}
        )

    def worker():
        return Feed("server-key", db, transport=httpx.MockTransport(response), clock=lambda: NOW)

    history = worker().history()
    assert END not in history.volumes
    assert history.volumes[END - 180 * DAY] == 77
    assert history.volumes[END - DAY] == 11
    assert worker().history() == history
    assert len(calls) == 2


@pytest.mark.parametrize("bad", ["token", "nonfinite", "duplicate", "quota"])
def test_bad_exchange_data_cannot_be_used(bad):
    from app.errors import ApiError
    from app.onchain import SOL, USDC, Feed

    def response(req):
        bars = [[1736035200, 2, 3, 1, 2, "nan" if bad == "nonfinite" else 10]]
        if bad == "duplicate":
            bars *= 2
        return httpx.Response(
            429 if bad == "quota" else 200,
            json={
                "meta": {
                    "base": {"address": SOL},
                    "quote": {"address": "unknown" if bad == "token" else USDC},
                },
                "data": {"attributes": {"ohlcv_list": bars}},
            },
        )

    with pytest.raises(ApiError):
        Feed("test", None, transport=httpx.MockTransport(response), clock=lambda: NOW).history()


def test_overview_checks_pool_and_marks_last_known_values_stale():
    from app.errors import ApiError
    from app.onchain import POOL, SOL, USDC, Feed

    clock = [NOW]
    data = {
        "attributes": {
            "address": POOL,
            "reserve_in_usd": "4500",
            "volume_usd": {"h24": "271.5"},
            "transactions": {"h1": {"buys": 3, "sells": 1}},
        },
        "relationships": {
            field: {"data": {"id": value}}
            for field, value in [
                ("base_token", "solana_" + SOL),
                ("quote_token", "solana_" + USDC),
                ("dex", "orca"),
            ]
        },
    }
    feed = Feed(
        "test",
        None,
        transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"data": data})),
        clock=lambda: clock[0],
    )
    assert feed.pool().volume_24h_usd == 271.5
    data["attributes"]["address"] = "different"
    clock[0] = NOW.replace(minute=3)
    assert feed.pool().stale
    clock[0] = NOW.replace(minute=16)
    with pytest.raises(ApiError):
        feed.pool()
