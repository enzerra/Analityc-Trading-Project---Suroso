from uuid import UUID

import pytest
from conftest import ohlc
from fastapi.testclient import TestClient
from test_presets import CASES, START, sample
from test_runs import RUN, run
from test_strategy import ROOT, key

from app.runs import replay
from app.schemas import DAY


def catalog(client, version="3.1.0"):
    client.app.state.settings.matching_engine_version = version
    client.get("/api/v1/coins")
    response = client.get(ROOT)
    assert response.status_code == 200, response.text
    return {s["patterns"]["bullish"]["rule_type"]: s for s in response.json()["items"]}


def seed(client):
    rows = sample(2) + [(115, 119, 114, 117)] * 12
    rows[0] = (100, 102, 85, 101)
    rows[41] = (105, 108, 90, 106)
    rows[46] = (100, 102, 85, 101)
    client.app.state.fetch = lambda *_: [
        [ohlc(START + i * DAY, 100)[0], *r] for i, r in enumerate(rows)
    ]
    return catalog(client)


def submit(c, strategies, k, **kwargs):
    opts = {"end_date": "2025-02-19", "directions": ["bullish", "bearish"]} | kwargs
    r = run(c, strategies[CASES[k][0]]["id"], **opts)
    assert r.status_code == 200, r.text
    return r.json()


def compare(c, *runs):
    return c.get("/api/v1/comparisons", params={"run_id": [r["id"] for r in runs]})


def test_catalog_snapshot_and_replay(client, db):
    strategies = seed(client)
    assert len(strategies) == 9
    for a, b in CASES:
        strategy = strategies[a]
        assert strategy["patterns"]["bearish"]["rule_type"] == b
        assert strategy["read_only"] and strategy["description"]
        assert strategy["patterns"]["bullish"]["match_mode"] == "rule"
    for k in range(7):
        row = submit(client, strategies, k)
        assert row["config"]["rule_profile"]["revision"] == "ohlc-1"
        assert row["config"]["match_mode"] == "rule"
        assert row["counts"]["bullish"]["passed_score"] is None
        assert row["summary"] == replay(db, UUID(row["id"]))[1].model_dump()
    akey = key()
    r = submit(client, strategies, 1, headers=akey)
    assert submit(client, strategies, 1, headers=akey) == r
    url = RUN + "/" + r["id"] + "/matches"
    hit = client.get(url).json()["items"][0]
    assert hit["score"] is None and hit["evidence"]["zone"]["upper"] == 112
    assert client.get(url + "?view=top5&direction=bullish").status_code == 422
    detail = client.get(url + "/" + hit["id"]).json()
    assert detail["pattern_snapshot"]["match_mode"] == "rule"
    assert detail["bars"][-1]["close"] == 113
    assert len(catalog(client, "3.0.0")) == 2
    assert run(client, strategies["support_bounce"]["id"]).status_code == 422
    assert replay(db, UUID(r["id"]))[1].model_dump() == r["summary"]


def test_compare_uses_eligible_calendar_not_intersection_of_hits(client):
    strategies = seed(client)
    a, b = submit(client, strategies, 2), submit(client, strategies, 6)
    response = compare(client, a, b)
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["common_dates"] == [str(START + i * DAY) for i in range(37, 43)]
    retest, pin = result["items"]
    assert retest["common"]["bullish"]["found"] == 1
    assert pin["common"]["bullish"]["found"] == 1
    assert pin["full"]["bullish"]["found"] == 3
    assert pin["full"]["bullish"]["unresolved"] == 1
    assert pin["eligible_days"] == 50 and retest["eligible_days"] == 13
    assert "LOW_SAMPLE_SIZE" in pin["common_warnings"]
    assert compare(client, a, a).status_code == 422
    assert compare(client, a).status_code == 422
    assert compare(client, a, submit(client, strategies, 6, horizon_days=14)).status_code == 409
    assert (
        compare(client, a, submit(client, strategies, 6, directions=["bullish"])).status_code == 409
    )
    with TestClient(client.app, base_url="https://api.test") as stranger:
        stranger.get("/api/v1/coins")
        assert compare(stranger, a, b).status_code == 403


def test_comparison_missing_target_and_empty_common(client):
    strategies = seed(client)
    get = client.app.state.fetch
    client.app.state.fetch = lambda *a: get(*a)[:45] + get(*a)[46:]
    a, b = [submit(client, strategies, k, horizon_days=14) for k in (2, 6)]
    report = compare(client, a, b).json()
    assert not report["common_dates"]
    assert report["items"][1]["common"]["overall"]["accuracy_pct"] is None
    a, b = [submit(client, strategies, k) for k in (2, 6)]
    assert str(START + 38 * DAY) not in compare(client, a, b).json()["common_dates"]


@pytest.mark.parametrize("version", ["1.0.0", "2.0.0", "3.0.0"])
def test_legacy_catalog(client, version):
    assert len(catalog(client, version)) == 2


def test_parallel_demo_sessions_keep_original_access(client):
    client.get("/api/v1/coins")
    original = client.cookies["bs_session"]
    client.app.state.session_cookie = "bs_methods_session"
    assert client.get(ROOT).status_code == 401
    client.get("/api/v1/coins")
    assert client.cookies["bs_session"] == original
    assert client.cookies["bs_methods_session"] != original
    assert client.get(ROOT).status_code == 200


def test_comparison_rejects_unrelated_inputs(client):
    from test_strategy import create, put

    presets = seed(client)
    a = submit(client, presets, 2, directions=["bullish"])
    b = submit(client, presets, 6, directions=["bullish"], min_move_pct=1)
    assert compare(client, a, b).status_code == 409
    c = submit(client, presets, 6, directions=["bullish"], end_date="2025-02-18")
    assert compare(client, a, c).status_code == 409
    sid = create(client)["id"]
    assert put(client, sid).status_code == 200
    custom = run(client, sid, end_date="2025-02-19").json()
    assert compare(client, a, custom).status_code == 422
    assert (
        client.get("/api/v1/comparisons", params={"run_id": [a["id"], b["id"]], "x": 1}).status_code
        == 422
    )
