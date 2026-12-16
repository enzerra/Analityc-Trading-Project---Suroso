from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Event

import pytest
from conftest import ohlc
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from test_engine import BUILTINS, START
from test_strategy import ROOT, create, key, put

RUN = "/api/v1/backtests"
BASE = {
    "coin_id": "solana",
    "directions": ["bullish"],
    "start_date": "2025-01-01",
    "end_date": "2025-01-12",
    "horizon_days": 7,
    "similarity_threshold": 100,
}


def run(c, sid, headers=None, **opts):
    return c.post(RUN, json=BASE | {"strategy_id": sid} | opts, headers=headers or key())


@pytest.fixture
def sid(client):
    sid = create(client)["id"]
    assert put(client, sid).status_code == 200
    return sid


def test_t08_t21_same_snapshot_across_database_timezones(client, sid, db):
    url = "/api/v1/market/solana?start=2025-01-01&end=2025-01-12"
    with db.begin() as conn:
        conn.exec_driver_sql("SET TIME ZONE 'UTC'")
    original = client.get(url).raise_for_status().json()
    with db.begin() as conn:
        conn.exec_driver_sql("SET TIME ZONE 'Asia/Jakarta'")
    cached = client.get(url).raise_for_status().json()
    assert cached == original
    assert cached["bars"][0]["close_at"] == "2025-01-02T00:00:00Z"
    assert cached["fetched_at"].endswith("Z")
    result = run(client, sid, expected_dataset_hash=original["dataset_hash"])
    assert result.status_code == 200
    assert result.json()["created_at"].endswith("Z")
    assert result.json()["finished_at"].endswith("Z")


def test_replay_recovers_legacy_offset_hash_and_still_rejects_changed_bars(client, sid, db):
    from uuid import UUID

    from app.common import digest
    from app.runs import replay
    from app.tables import runs

    client.app.state.settings.matching_engine_version = "2.0.0"
    saved = run(client, sid).raise_for_status().json()
    rid = UUID(saved["id"])
    with db.begin() as conn:
        old = conn.scalar(select(runs.c.dataset_snapshot).filter_by(id=rid))
        for bar in old["bars"]:
            bar["close_at"] = bar["close_at"].replace("T00:00:00Z", "T07:00:00+07:00")
        old["dataset_hash"] = digest(
            {k: v for k, v in old.items() if k not in {"dataset_hash", "fetched_at", "warnings"}}
        )
        assert old["dataset_hash"] != saved["dataset_hash"]
        conn.execute(
            update(runs)
            .filter_by(id=rid)
            .values(dataset_snapshot=old, dataset_hash=old["dataset_hash"])
        )
    assert replay(db, rid)[1].model_dump(mode="json") == saved["summary"]
    with db.begin() as conn:
        old["bars"][0]["price"] += 1
        conn.execute(update(runs).filter_by(id=rid).values(dataset_snapshot=old))
    with pytest.raises(ValueError, match="Snapshot mismatch"):
        replay(db, rid)


def test_t19_t33_claim(client, sid):
    headers = key()
    started, stop = Event(), Event()
    original = client.app.state.fetch

    def wait(*args):
        started.set()
        assert stop.wait(5)
        return original(*args)

    client.app.state.fetch = wait
    with ThreadPoolExecutor() as pool:
        first = pool.submit(run, client, sid, headers)
        try:
            assert started.wait(2)
            assert client.get("/api/v1/coins").status_code == 200
            active = run(client, sid, headers)
            assert active.status_code == 409
            assert active.json()["error"]["code"] == "RUN_IN_PROGRESS"
            path = RUN + "/" + active.json()["error"]["details"]["id"]
            assert client.get(path).json()["status"] == "running"
            assert client.get(path + "/matches").status_code == 409
        finally:
            stop.set()
        original_result = first.result()
    assert original_result.status_code == 200, original_result.text
    assert run(client, sid, headers).json() == original_result.json()
    assert run(client, sid, headers, similarity_threshold=99).status_code == 409


def test_t12_t20_t21_validation(client, sid):
    client.app.state.fetch = lambda *args: pytest.fail("invalid request reached provider")
    assert run(client, sid, directions=["bearish"]).json()["error"]["code"] == "MISSING_PATTERN"
    assert run(client, sid, coin_id="bitcoin").status_code == 422


def test_t20_t21_t22_t23_t24_t34_snapshot(client, sid, db):
    headers = key()
    stale = run(client, sid, expected_dataset_hash="a" * 64)
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "DATASET_CHANGED"
    done = run(client, sid, headers)
    assert done.status_code == 200, done.text
    data = done.json()
    assert data["summary"]["overall"] is None and data["summary"]["bullish"]["accuracy_pct"] == 100
    assert data["pattern_versions"] == {"bullish": 1}
    path = RUN + "/" + data["id"]
    assert client.get(path).json() == data
    page = client.get(path + "/matches").json()
    assert (
        page["total_items"] == 1
        and client.get(path + "/matches?direction=bearish").json()["total_items"] == 0
    )
    assert client.get(path + "/matches?page=2").json()["items"] == []
    url = path + "/matches/" + page["items"][0]["id"]
    detail = client.get(url).json()
    assert (
        len(detail["bars"]) == 5
        and detail["return_pct"] == 10
        and detail["evaluation_price"] == 110
    )
    assert detail["confirmation_date"] == "2025-01-05" and detail["evaluation_date"] == "2025-01-12"
    assert detail["pattern_snapshot"]["version"] == 1 and detail["score"] == 100
    second = run(client, sid, end_date="2025-01-11").json()
    assert second["id"] != data["id"] and second["summary"]["bullish"]["accuracy_pct"] is None
    short = RUN + "/" + second["id"] + "/matches"
    assert client.get(short + "/" + detail["id"]).status_code == 404
    item = client.get(short).json()["items"][0]
    assert item["reason"] == "OUTSIDE_PERIOD" and item["return_pct"] is None
    assert run(client, sid, end_date="2025-01-04").status_code == 422
    assert (
        put(
            client,
            sid,
            expected_version=1,
            points=[{"t": 0, "p": 1}, {"t": 2, "p": 10}, {"t": 4, "p": 1}],
        ).status_code
        == 200
    )
    from uuid import UUID

    from app.runs import replay
    from app.tables import prices

    with db.begin() as conn:
        conn.execute(update(prices).values(price=5, close=5))
    client.app.state.fetch = lambda *args: pytest.fail("provider called during replay")
    assert run(client, sid, headers).json() == data
    assert client.get(path).json() == data and client.get(url).json() == detail
    rows, summary, warnings, counts = replay(db, UUID(data["id"]))
    assert summary.model_dump(mode="json") == data["summary"]
    assert warnings == data["warnings"]
    assert counts["bullish"].accepted == 1
    for k, v in rows[0].model_dump(mode="json", exclude={"id"}).items():
        assert detail[k] == v
    empty = run(client, sid).json()
    assert "NO_MATCHES" in empty["warnings"] and empty["summary"]["bullish"]["found"] == 0


def test_t26_dual(client, sid):
    put(client, sid, "bearish")
    single = run(client, sid, directions=["bearish"]).json()
    assert single["summary"]["bearish"]["accuracy_pct"] == 0
    headers = key()
    data = run(client, sid, headers, directions=["bearish", "bullish"]).json()
    assert run(client, sid, headers, directions=["bullish", "bearish"]).json() == data
    assert data["summary"]["overall"]["accuracy_pct"] == 50
    assert data["summary"]["conflict_dates"] == data["summary"]["overlap_pairs"] == 1
    assert "DIRECTION_CONFLICT" in data["warnings"]
    matches = client.get(RUN + "/" + data["id"] + "/matches").json()["items"]
    assert [m["direction"] for m in matches] == ["bearish", "bullish"] and all(
        m["conflict"] for m in matches
    )
    assert client.get(RUN + "/" + single["id"]).json() == single


def with_prior_trend(client, template, prices):
    if client.app.state.settings.matching_engine_version not in (
        "3.1.1",
        "3.1.2",
        "3.1.3",
        "3.1.4",
        "3.1.5",
    ):
        return prices
    falling = template["direction"] == "bullish"
    return ([125, 120, 115, 110] if falling else [75, 80, 85, 90]) + prices


@pytest.mark.parametrize("rule,values", BUILTINS.items())
def test_t30_catalog(client, rule, values):
    client.get("/api/v1/coins")
    catalog = client.get(ROOT).json()["items"]
    version = client.app.state.settings.matching_engine_version
    assert len(catalog) == (
        9 if version in ("3.1.0", "3.1.1", "3.1.2", "3.1.3", "3.1.4", "3.1.5") else 2
    )
    template = next(t for s in catalog for t in s["patterns"].values() if t["rule_type"] == rule)
    values = with_prior_trend(client, template, values)
    sid = template["strategy_id"]
    assert put(client, sid).json()["error"]["code"] == "READ_ONLY"
    client.app.state.fetch = lambda *args: [
        ohlc(START + timedelta(days=i), p) for i, p in enumerate(values)
    ]
    run_data = run(
        client, sid, directions=["bullish", "bearish"], end_date=f"2025-01-{len(values):02}"
    ).json()
    assert run_data["summary"]["overall"]["found"] == 1
    url = RUN + "/" + run_data["id"] + "/matches"
    item = client.get(url).json()["items"][0]
    detail = client.get(url + "/" + item["id"]).json()
    assert detail["direction"] == template["direction"]
    assert detail["evidence"]["neckline"][-1]["price"] == 100


def test_t31_ownership(client, sid, db):
    data = run(client, sid).json()
    path = RUN + "/" + data["id"]
    detail = path + "/matches/" + client.get(path + "/matches").json()["items"][0]["id"]
    with TestClient(client.app, base_url="https://api.test") as other:
        other.get("/api/v1/coins")
        assert run(other, sid).status_code == 403
        for url in (path, path + "/matches", detail):
            assert other.get(url).status_code == 403
        other.cookies.clear()
        other.cookies.set("bs_session", "broken")
        assert other.get(path).status_code == 401
    from app.tables import sessions

    with db.begin() as conn:
        conn.execute(update(sessions).values(expires_at=func.now()))
    assert client.get(path).status_code == 401


def test_t20_t33_rollback(client, sid, db):
    from sqlalchemy import event

    from app.tables import matches, runs

    def fail(conn, cursor, statement, *args):
        if statement.startswith("INSERT INTO matches"):
            raise RuntimeError("private db error")

    event.listen(db, "after_cursor_execute", fail)
    headers = key()
    try:
        res = run(client, sid, headers)
        assert res.status_code == 500 and "private" not in res.text
    finally:
        event.remove(db, "after_cursor_execute", fail)
    with db.connect() as conn:
        assert not conn.execute(select(matches)).first()
        row = conn.execute(select(runs)).one()
        assert row.status == "failed" and row.summary is None
    assert run(client, sid, headers).status_code == 500
    assert client.get(RUN + "/" + str(row.id)).json()["status"] == "failed"
    assert run(client, sid).status_code == 200


def test_t33_timeout_slots_and_stale(client, sid, db, monkeypatch):
    from app import runs
    from app.tables import matches

    state = client.app.state
    headers = key()
    for _ in range(state.settings.max_concurrent_runs):
        assert state.slots.acquire(blocking=False)
    assert run(client, sid, headers).json()["error"]["code"] == "SERVICE_BUSY"
    for _ in range(state.settings.max_concurrent_runs):
        state.slots.release()
    with monkeypatch.context() as m:
        m.setattr(state.settings, "backtest_timeout_seconds", 0.00001)
        assert run(client, sid).json()["error"]["code"] == "BACKTEST_TIMEOUT"
    original = runs.compute

    def late(*args):
        output = original(*args)
        with db.begin() as conn:
            rid = conn.scalar(
                update(runs.runs)
                .where(runs.runs.c.status == "running")
                .values(deadline_at=func.now())
                .returning(runs.runs.c.id)
            )
        assert client.get(RUN + "/" + str(rid)).json()["status"] == "failed"
        return output

    with monkeypatch.context() as m:
        m.setattr(runs, "compute", late)
        assert run(client, sid).json()["error"]["code"] == "BACKTEST_TIMEOUT"
    with db.connect() as conn:
        assert not conn.execute(select(matches)).first()
    assert run(client, sid).status_code == 200


def test_t26_second_direction_fails(client, sid, monkeypatch, db):
    from app import runs

    original = runs.scan
    put(client, sid, "bearish")

    def fail(bars, template, *args, **kwargs):
        if template.direction == "bullish":
            raise RuntimeError
        return original(bars, template, *args, **kwargs)

    monkeypatch.setattr(runs, "scan", fail)
    assert run(client, sid, directions=["bullish", "bearish"]).status_code == 500
    with db.connect() as conn:
        assert not conn.execute(select(runs.matches)).first()
        assert conn.scalar(select(runs.runs.c.status)) == "failed"


def test_t23_pagination(client, sid):
    rows = [ohlc(START + timedelta(days=i), [100, 90, 80, 90][i % 4]) for i in range(205)]
    client.app.state.fetch = lambda *args: rows
    data = run(client, sid, end_date=str(START + timedelta(days=204))).json()
    url = RUN + "/" + data["id"] + "/matches"
    pages = [client.get(url, params={"page": i}).json() for i in (1, 2, 3)]
    assert [len(p["items"]) for p in pages] == [50, 1, 0]
    assert len({m["id"] for p in pages for m in p["items"]}) == 51
    assert client.get(url + "?page_size=101").status_code == 422


def test_t26_weighted_over_http(client, sid, monkeypatch):
    from app import runs
    from app.engine.matching import Counts, Signal

    put(client, sid, "bearish")

    # Isolate API aggregation from candidate generation using known signal counts.
    def fixture(bars, t, threshold, method, deadline, *, legacy=False):
        up = t.direction == "bullish"
        correct, total = (280, 300) if up else (300, 400)
        signals = []
        for i in range(total):
            price = 90 if (i < correct) == up else 110
            signals.append(
                Signal(
                    pattern_id=t.pattern_id,
                    direction=t.direction,
                    score=90,
                    start_date=START + timedelta(days=i),
                    confirmation_date=START + timedelta(days=i + 4),
                    confirmation_price=price,
                )
            )
        return signals, Counts(checked=total, accepted=total)

    monkeypatch.setattr(runs, "scan", fixture)
    client.app.state.fetch = lambda *args: [
        ohlc(START + timedelta(days=i), 100) for i in range(420)
    ]
    data = run(
        client, sid, directions=["bullish", "bearish"], end_date=str(START + timedelta(days=419))
    ).json()
    s = data["summary"]["overall"]
    assert (s["correct"], s["evaluated"], s["accuracy_pct"]) == (580, 700, 82.86)


def test_t31_no_unknown_query(client, sid):
    from uuid import uuid4

    for path in ("/api/v1/coins", ROOT, RUN + "/" + str(uuid4())):
        assert client.get(path + "?unknown=1").status_code == 422
    assert run(client, sid, currency="eur").status_code == 422
    assert client.post(ROOT, headers=key(), json={"name": "x", "coin_id": "btc"}).status_code == 422
    assert put(client, sid, coin_id="btc").status_code == 422


def test_t37_documented_operations(client):
    paths = client.get("/openapi.json").json()["paths"]
    expected = {
        ("get", "/auth/session"),
        *(
            ("post", f"/auth/{name}")
            for name in ("privy", "challenge", "wallet", "judge", "logout")
        ),
        ("get", "/aggregator/chart"),
        ("get", "/aggregator/ticker"),
        ("get", "/aggregator/recommendations"),
        ("get", "/aggregator/explanations/{snapshot_id}"),
        ("post", "/aggregator/backtests"),
        ("get", "/coins"),
        ("get", "/onchain/solana"),
        ("get", "/backtests/{id}/onchain"),
        ("get", "/comparisons"),
        ("get", "/market/{coin_id}"),
        ("get", "/strategies"),
        ("post", "/strategies"),
        ("put", "/strategies/{id}/patterns/{direction}"),
        ("post", "/backtests"),
        ("get", "/backtests/{id}"),
        ("get", "/backtests/{id}/matches"),
        ("get", "/backtests/{id}/matches/{match_id}"),
    }
    assert {
        (m, p.removeprefix("/api/v1")) for p, methods in paths.items() for m in methods
    } == expected
    for path, methods in paths.items():
        for method, spec in methods.items():
            code = "201" if method == "post" and path.endswith("/strategies") else "200"
            assert "$ref" in spec["responses"][code]["content"]["application/json"]["schema"]
            if method == "post" and "/auth/" not in path and path != "/api/v1/aggregator/backtests":
                assert any(
                    p["name"] == "Idempotency-Key" and p["required"] for p in spec["parameters"]
                )


@pytest.mark.parametrize("price,expected", [(90, 0), (110, 100), (None, None)])
def test_t18_t21_variants(client, sid, bars, price, expected):
    if price is None:
        bars.pop(2)
    else:
        bars[-1] = ohlc(START + timedelta(days=11), price)
    result = run(client, sid).json()
    stats = result["summary"]["bullish"]
    assert stats["accuracy_pct"] == expected
    assert stats["found"] == int(price is not None)


def test_t26_one_empty_direction(client, sid):
    put(client, sid, "bearish", points=[{"t": 0, "p": 80}, {"t": 2, "p": 100}, {"t": 4, "p": 80}])
    s = run(client, sid, directions=["bullish", "bearish"]).json()["summary"]
    assert s["overall"]["found"] == 1 and s["overall"]["accuracy_pct"] == 100
    assert s["bearish"]["found"] == 0 and s["bearish"]["accuracy_pct"] is None


@pytest.mark.parametrize("rule,values", BUILTINS.items())
def test_t30_no_breakout(client, rule, values):
    client.get("/api/v1/coins")
    catalog = client.get(ROOT).json()["items"]
    t = next(t for s in catalog for t in s["patterns"].values() if t["rule_type"] == rule)
    series = with_prior_trend(client, t, values[:-1] + [100])
    client.app.state.fetch = lambda *args: [
        ohlc(START + timedelta(days=i), p) for i, p in enumerate(series)
    ]
    data = run(
        client,
        t["strategy_id"],
        directions=[t["direction"]],
        similarity_threshold=0,
        end_date=f"2025-01-{len(series):02}",
    ).json()
    assert data["summary"][t["direction"]]["found"] == 0


def test_t30_custom_name(client):
    client.get("/api/v1/coins")
    name = client.get(ROOT).json()["items"][0]["name"]
    sid = client.post(ROOT, json={"name": name}, headers=key()).json()["id"]
    assert put(client, sid).json()["rule_type"] == "custom"
    assert run(client, sid).json()["summary"]["bullish"]["found"] == 1
