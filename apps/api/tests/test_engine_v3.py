"""V3 doubles are opt-in. Saved evidence must survive a version change."""

from uuid import UUID

import pytest
from conftest import ohlc
from fastapi.testclient import TestClient
from test_engine import BUILTINS, DAY, START, shape
from test_engine_v2 import bars, pattern
from test_runs import RUN, run
from test_strategy import ROOT, key

from app.config import Settings
from app.engine.matching import scan
from app.engine.rules import V3_DOUBLE, confirm_double
from app.errors import ApiError
from app.runs import replay


@pytest.mark.parametrize(
    "direction,prices,kinds",
    [
        ("bullish", [105, 90, 100, 92, 102], ["trough", "peak", "trough"]),
        ("bearish", [95, 110, 100, 108, 98], ["peak", "trough", "peak"]),
    ],
)
def test_v3_double_api_audit_and_replay(client, db, direction, prices, kinds):
    client.get("/api/v1/coins").raise_for_status()
    catalog = client.get(ROOT).json()["items"]
    sid = next(s["id"] for s in catalog if s["patterns"]["bullish"]["rule_type"] == "double_bottom")
    client.app.state.fetch = lambda *_: [ohlc(START + i * DAY, p) for i, p in enumerate(prices)]
    opts = {"end_date": "2025-01-05", "directions": [direction], "similarity_threshold": 85}
    client.app.state.settings.matching_engine_version = "2.0.0"
    old = run(client, sid, **opts).raise_for_status().json()
    assert old["summary"][direction]["found"] == 0
    assert "double_rules" not in old["config"]
    client.app.state.settings.matching_engine_version = "3.0.0"
    headers = key()
    response = run(client, sid, headers, **opts)
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["engine_version"] == "3.0.0"
    assert result["config"]["double_rules"] == {
        "method": "directional_change",
        "reversal_fraction": 0.125,
        "symmetry_fraction": 0.25,
    }
    assert result["summary"][direction]["found"] == 1
    assert "EXPERIMENTAL_ENGINE" in result["warnings"]
    path = f"{RUN}/{result['id']}/matches"
    (item,) = client.get(path).raise_for_status().json()["items"]
    proof = item["evidence"]
    assert proof["dc_step"] == 1.875
    assert [p["kind"] for p in proof["pivots"]] == kinds
    assert [p["confirmed_on"] for p in proof["pivots"]] == [
        "2025-01-03",
        "2025-01-04",
        "2025-01-05",
    ]
    assert client.get(path + "/" + item["id"]).json()["evidence"] == proof
    client.app.state.settings.matching_engine_version = "2.0.0"
    assert run(client, sid, headers, **opts).json() == result
    events, summary, warnings, counts = replay(db, UUID(result["id"]))
    assert events[0].evidence.model_dump(mode="json") == proof
    assert summary.model_dump(mode="json") == result["summary"]
    assert warnings == result["warnings"]
    assert counts[direction].model_dump() == result["counts"][direction]
    assert not replay(db, UUID(old["id"]))[0]
    with TestClient(client.app, base_url="https://api.test") as stranger:
        stranger.get("/api/v1/coins")
        assert stranger.get(path).status_code == 403


def test_v3_setting_can_be_selected_without_changing_fallback(monkeypatch):
    monkeypatch.delenv("MATCHING_ENGINE_VERSION", raising=False)
    assert Settings(_env_file=None).matching_engine_version == "2.0.0"
    monkeypatch.setenv("MATCHING_ENGINE_VERSION", "3.0.0")
    assert Settings(_env_file=None).matching_engine_version == "3.0.0"


def test_dc_uses_window_threshold_and_dates_the_reversal_not_the_extreme():
    # Step=2. Ties keep the first extreme, noise of 1 is ignored. Only D crosses.
    values = [106, 90, 90, 91, 92, 100, 99, 98, 92, 93, 94, 100, 190]
    evidence = confirm_double("double_bottom", values, START, V3_DOUBLE)
    assert evidence.dc_step == 2
    assert [(p.price, p.date, p.confirmed_on) for p in evidence.pivots] == [
        (90, START + DAY, START + 4 * DAY),
        (100, START + 5 * DAY, START + 7 * DAY),
        (92, START + 8 * DAY, START + 10 * DAY),
    ]
    assert [p.price for p in evidence.neckline] == [100, 100]


@pytest.mark.parametrize(
    "values,ok",
    [
        ([106, 90, 106, 94, 107], True),
        ([106, 90, 106, 94.001, 107], False),
        ([106, 90, 106, 92, 106], False),
        ([106, 90, 106, 92, 107, 108], False),
        ([100, 100, 100, 100, 102], False),
        ([150, 90, 100, 93, 180], False),
    ],
)
def test_dc_first_strict_crossing_and_pivot_range(values, ok):
    for rule, prices in [("double_bottom", values), ("double_top", [200 - p for p in values])]:
        assert (confirm_double(rule, prices, START, V3_DOUBLE) is not None) == ok


@pytest.mark.parametrize("method", ["dtw", "mae"])
def test_v3_prefixes_gaps_deadline_and_unclipped_price(method):
    series = bars([105, 90, 100, 92, 180, 90, 100, 92, 103, None, 105, 90, 100, 92, 102])
    template = pattern("double_bottom")

    def detect(seq, **options):
        return scan(seq, template, 0, method, double_rules=V3_DOUBLE, **options)

    events, counts = detect(series)
    assert events[0].confirmation_price == 180
    assert events[-1].confirmation_date == START + 14 * DAY
    assert counts.skipped_gap > 0
    assert all(not (e.start_date < START + 9 * DAY < e.confirmation_date) for e in events)
    for i, bar in enumerate(series, 1):
        assert detect(series[:i])[0] == [e for e in events if e.confirmation_date <= bar.date]
    with pytest.raises(ApiError, match="BACKTEST_TIMEOUT"):
        detect(series, deadline=0)


@pytest.mark.parametrize("rule", ["head_shoulders", "inverse_head_shoulders", "custom"])
def test_v3_leaves_other_families_unchanged(rule):
    template = shape() if rule == "custom" else pattern(rule)
    series = bars(BUILTINS.get(rule, [100, 90, 80, 90, 100]))
    old = scan(series, template, 85, "dtw")
    assert old[0] and scan(series, template, 85, "dtw", double_rules=V3_DOUBLE) == old
    assert "dc_step" not in old[0][0].model_dump()["evidence"]
    assert all("confirmed_on" not in p.model_dump() for p in old[0][0].evidence.pivots)
