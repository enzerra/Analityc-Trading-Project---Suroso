from datetime import date, timedelta
from time import monotonic

import httpx
import pytest
from conftest import ohlc
from fastapi.testclient import TestClient

from app.errors import ApiError
from app.main import create_app

START = date(2025, 1, 1)
END = date(2025, 1, 12)
URL = "/api/v1/market/solana?start=2025-01-01&end=2025-01-12"


def test_demo_hint_only_for_empty_market_without_key(client):
    from app.market import CoinGecko

    route = "/api/v1/coins"
    header = "X-BackSketch-Market"
    fake = client.app.state.fetch
    assert header not in client.get(route).headers
    client.app.state.fetch = CoinGecko("fixture")
    assert header not in client.get(route).headers
    client.app.state.fetch = CoinGecko(None)
    assert client.get(route).headers[header] == "unconfigured"
    client.app.state.fetch = fake
    assert client.get(URL).status_code == 200
    client.app.state.fetch = CoinGecko(None)
    assert header not in client.get(route).headers


def test_t04_calendar(bars):
    from app.market import parse

    leap = date(2024, 2, 29)
    assert parse([ohlc(leap, 20)], leap, leap)[0].date == leap
    parsed = parse([bars[2], bars[0], bars[0]], START, END)
    assert [b.date.day for b in parsed] == [1, 3]
    for rows in (
        [[bars[0][0], 2, 1, 3, 1]],
        [bars[0], ohlc(START, 120)],
        [[1, 0, 0, 0, 0]],
        {},
        [None],
    ):
        with pytest.raises(ApiError) as err:
            parse(rows, START, END)
        assert err.value.status == 502


def test_t05_provider_retry(monkeypatch):
    from app.market import CoinGecko

    requests = []

    def respond(req):
        requests.append(req)
        if len(requests) == 1:
            return httpx.Response(429, headers={"Retry-After": "1"})
        return httpx.Response(200, json=[ohlc(START, 10)])

    pauses = []
    monkeypatch.setattr("app.market.sleep", pauses.append)
    source = CoinGecko("fixture", transport=httpx.MockTransport(respond))
    assert source(START, END, monotonic() + 10) == [ohlc(START, 10)]
    assert pauses == [1]
    assert requests[-1].url.params["from"] == "2025-01-02"
    assert requests[-1].url.params["to"] == "2025-01-13"
    assert requests[-1].url.host == "pro-api.coingecko.com"
    assert requests[-1].headers["x-cg-pro-api-key"] == "fixture"
    assert "fixture" not in str(requests[-1].url)


@pytest.mark.parametrize("status,expected,calls", [(401, 502, 1), (429, 429, 3), (500, 502, 3)])
def test_t05_errors(status, expected, calls, monkeypatch):
    from app.market import CoinGecko

    sent = []

    def fail(req):
        sent.append(req)
        return httpx.Response(status, text="private")

    monkeypatch.setattr("app.market.sleep", lambda delay: None)
    with pytest.raises(ApiError) as err:
        CoinGecko("fixture", transport=httpx.MockTransport(fail))(START, END, monotonic() + 20)
    assert len(sent) == calls and err.value.status == expected
    assert b"private" not in err.value.response().body


def test_t06_t08_gap_cache_and_scope(client, bars):
    bars.pop(2)
    res = client.get(URL)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["coverage"]["gaps"] == ["2025-01-03"]
    assert data["bars"][0]["close_at"] == "2025-01-02T00:00:00Z"
    assert data["warnings"] == ["DATA_GAPS"]
    assert client.get("/api/v1/coins").json()["items"][0]["coverage"] == data["coverage"]

    def offline(*args):
        pytest.fail("unexpected provider request")

    client.app.state.fetch = offline
    assert client.get(URL).json() == data
    assert client.get(URL.replace("solana", "btc")).status_code == 422
    assert client.get(URL + "&currency=eur").status_code == 422
    assert client.get(URL.replace("2025-01-12", "2024-01-12")).status_code == 422


def test_t08_insufficient(client, bars):
    bars.pop(0)
    res = client.get(URL)
    assert res.status_code == 422
    assert res.json()["error"]["details"]["actual_start"] == "2025-01-02"


def test_t32_resume_partial_sync(client):
    calls = []

    def fetch(a, b, deadline):
        calls.append((a, b))
        if len(calls) == 3:
            raise ApiError(502, "UPSTREAM_ERROR", "failed")
        return [ohlc(a + timedelta(days=i), 100) for i in range((b - a).days + 1)]

    client.app.state.fetch = fetch
    url = "/api/v1/market/solana?start=2024-01-01&end=2024-12-31"
    assert client.get(url).status_code == 502
    assert client.get(url).json()["coverage"]["available_days"] == 366
    assert [(b - a).days + 1 for a, b in calls] == [180, 180, 6, 6]
    assert calls[2] == calls[3]


@pytest.mark.live
def test_t09_live(db):
    with TestClient(create_app(db=db)) as c:
        res = c.get("/api/v1/market/solana?start=2022-01-01&end=2025-12-31")
        assert res.status_code == 200, res.text[:120]
        data = res.json()
        cov = data["coverage"]
        print(cov, data["dataset_hash"])
        assert cov["expected_days"] == 1461
        assert cov["available_days"] + len(cov["gaps"]) == 1461
        assert len({b["date"] for b in data["bars"]}) == cov["available_days"]
        assert all(b["low"] <= b["close"] <= b["high"] for b in data["bars"])


def test_t06_t08_revised_chunk(db, bars):
    from datetime import UTC, datetime

    from app.market import load_series, parse, save_chunk

    state = create_app(db=db).state
    stamp = datetime.now(UTC)
    original = parse(bars, START, END)
    save_chunk(db, START, END, original, stamp)
    first = load_series(state, START, END, monotonic() + 2)
    updated = parse([ohlc(START, 123), *bars[1:]], START, END)
    save_chunk(db, START, END, updated, stamp + timedelta(seconds=1))
    save_chunk(db, START, END, original, stamp)
    latest = load_series(state, START, END, monotonic() + 2)
    assert latest.bars[0].price == 123 and len(latest.bars) == 12
    assert latest.dataset_hash != first.dataset_hash


def test_t04_t32_may_gap(client):
    a = date(2022, 5, 22)
    client.app.state.fetch = lambda *args: [ohlc(a, 101), ohlc(a + timedelta(days=2), 102)]
    res = client.get("/api/v1/market/solana?start=2022-05-22&end=2022-05-24")
    assert res.json()["coverage"]["gaps"] == ["2022-05-23"]


def test_t05_t32_partial_and_timeout(client, monkeypatch):
    from app.market import CoinGecko

    client.app.state.fetch = lambda *args: [None]
    assert client.get(URL).status_code == 502

    def fail(req):
        raise httpx.ReadTimeout("test")

    monkeypatch.setattr("app.market.sleep", lambda _: None)
    client.app.state.fetch = CoinGecko("fake", transport=httpx.MockTransport(fail))
    assert client.get(URL).status_code == 503
    client.app.state.fetch = CoinGecko(
        "fake",
        transport=httpx.MockTransport(
            lambda req: httpx.Response(429, headers={"Retry-After": "120"})
        ),
    )
    res = client.get(URL)
    assert res.status_code == 429 and res.headers["retry-after"] == "120"


def test_t05_t06_two_chunks(client):
    start = date(2022, 1, 1)
    end = start + timedelta(days=180)
    calls = []

    def fetch(a, b, deadline):
        calls.append((a, b))
        return [ohlc(a + timedelta(days=i), 123) for i in range((b - a).days + 1) if i != 142]

    client.app.state.fetch = fetch
    path = f"/api/v1/market/solana?start={start}&end={end}"
    data = client.get(path).json()
    assert data["coverage"]["gaps"] == ["2022-05-23"]
    assert client.get(path).json() == data and calls == [
        (start, end - timedelta(days=1)),
        (end, end),
    ]


def test_t06_newer_gap_wins_over_delayed_response(db, bars):
    from datetime import UTC, datetime

    from app.market import load_series, parse, save_chunk

    stamp = datetime.now(UTC)
    state = create_app(db=db).state
    save_chunk(db, START, END, parse(bars, START, END), stamp)
    mid = START + timedelta(days=3)
    save_chunk(db, mid, mid, [], stamp + timedelta(seconds=1))
    save_chunk(db, START, END, parse(bars, START, END), stamp)
    assert load_series(state, START, END, monotonic() + 1).coverage.gaps == [mid]
