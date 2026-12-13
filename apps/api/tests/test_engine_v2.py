"""v2 must recover time-scaled shapes without weakening causal confirmation."""

from datetime import timedelta

import pytest
from conftest import ohlc
from test_engine import BUILTINS, START, shape

from app.engine.matching import scan
from app.market import parse

DAY = timedelta(days=1)


def pattern(rule):
    anchor = BUILTINS[rule]
    up = rule in {"double_bottom", "inverse_head_shoulders"}
    return shape(
        type="builtin",
        rule_type=rule,
        duration_days=len(anchor) - 1,
        points=[{"t": i, "p": v} for i, v in enumerate(anchor)],
        direction="bullish" if up else "bearish",
        prediction={"direction": "up" if up else "down"},
        source_start=None,
        source_end=None,
    )


def bars(values):
    return parse(
        [ohlc(START + i * DAY, p) for i, p in enumerate(values) if p is not None],
        START,
        START + len(values) * DAY,
    )


@pytest.mark.parametrize(
    "rule,prices,first_pivot",
    [
        ("double_bottom", [105, 90, 100, 90, 102], 1),
        ("double_top", [95, 110, 100, 110, 98], 1),
        (
            "double_bottom",
            [105, 101, 96, 93, 90, 92, 95, 98, 100, 98, 95, 92, 90, 94, 97, 99, 102],
            4,
        ),
        ("head_shoulders", [95, 100, 105, 102, 100, 110, 115, 110, 100, 103, 105, 101, 98], 2),
    ],
)
def test_v2_detects_short_and_stretched_patterns(rule, prices, first_pivot):
    hits, _ = scan(bars(prices), pattern(rule), 85, "dtw")
    assert len(hits) == 1
    hit = hits[0]
    assert hit.confirmation_date == START + (len(prices) - 1) * DAY
    assert hit.evidence.neckline[-1].price == 100
    assert hit.evidence.pivots[0].date == START + first_pivot * DAY


def test_v2_symmetry_uses_pivot_range_not_a_large_move_outside_the_structure():
    # An unrelated high before the first trough must not turn a 40% mismatch into a double.
    bad = [250, 105, 90, 100, 94, 98, 102]
    assert not scan(bars(bad), pattern("double_bottom"), 0, "dtw")[0]
    # An offset of one unit over a ten unit swing passes on a compact pattern.
    good = [105, 100, 90, 95, 100, 98, 91, 97, 102]
    assert scan(bars(good), pattern("double_bottom"), 85, "dtw")[0]


def test_v2_gap_and_touch_do_not_confirm():
    for values in ([105, 90, 100, 90, 100], [105, 90, 100, None, 90, 102]):
        assert not scan(bars(values), pattern("double_bottom"), 0, "dtw")[0]


@pytest.mark.parametrize(
    "rule,end",
    [
        ("head_shoulders", 65),
        ("inverse_head_shoulders", 135),
        ("double_top", 65),
        ("double_bottom", 135),
    ],
)
def test_v2_strong_breakout_preserves_matching_geometry_and_actual_price(rule, end):
    prices = [*BUILTINS[rule][:-1], end]
    hits, _ = scan(bars(prices), pattern(rule), 85, "dtw")
    assert len(hits) == 1
    assert hits[0].confirmation_price == end
    assert hits[0].evidence.neckline[-1].price == 100


def test_v2_custom_score_still_depends_on_the_actual_last_close():
    values = bars([100, 90, 80, 90, 180])
    assert not scan(values, shape(), 85, "dtw")[0]


def test_v2_run_replay_uses_its_own_version_when_settings_change(client, db):
    from uuid import UUID

    from test_runs import run
    from test_strategy import ROOT, key

    from app.runs import replay

    client.get("/api/v1/coins")
    catalog = client.get(ROOT).json()["items"]
    sid = next(s["id"] for s in catalog if s["patterns"]["bullish"]["rule_type"] == "double_bottom")
    prices = [105, 100, 90, 95, 100, 98, 91, 97, 102]
    client.app.state.fetch = lambda *args: [ohlc(START + i * DAY, p) for i, p in enumerate(prices)]
    args = {"end_date": "2025-01-09", "similarity_threshold": 85}
    client.app.state.settings.matching_engine_version = "2.0.0"
    current = run(client, sid, **args).json()
    assert current["engine_version"] == "2.0.0"
    assert current["summary"]["bullish"]["found"] == 1
    client.app.state.settings.matching_engine_version = "1.0.0"
    headers = key()
    previous = run(client, sid, headers, **args).json()
    assert previous["engine_version"] == "1.0.0"
    assert previous["summary"]["bullish"]["found"] == 0
    client.app.state.settings.matching_engine_version = "2.0.0"
    assert run(client, sid, headers, **args).json() == previous
    for expected in (current, previous):
        events, summary, _, counts = replay(db, UUID(expected["id"]))
        assert summary.model_dump(mode="json") == expected["summary"]
        assert counts["bullish"].model_dump() == expected["counts"]["bullish"]
        assert len(events) == expected["summary"]["bullish"]["found"]


def test_v2_boundary_uses_only_core_swing():
    at_limit = [110, 90, 106, 92, 111]
    above_limit = [110, 90, 106, 92.01, 111]
    assert scan(bars(at_limit), pattern("double_bottom"), 0, "dtw")[0]
    assert not scan(bars(above_limit), pattern("double_bottom"), 0, "dtw")[0]


@pytest.mark.parametrize("method", ["mae", "dtw"])
def test_v2_prevents_lookahead_and_uses_exact_threshold(method):
    prices = [105, 90, 100, 91, 102]
    p = pattern("double_bottom")
    hit = scan(bars(prices), p, 0, method)[0][0]
    assert 0 < hit.score < 100
    assert scan(bars(prices), p, hit.score + 1e-6, method)[0] == []
    longer = bars([*prices, 180, 125, 107, 85, 90, 85, 130])
    assert scan(longer, p, hit.score, method)[0][0] == hit


@pytest.mark.parametrize("method", ["mae", "dtw"])
def test_v2_custom_is_bitwise_identical_to_v1(method):
    series = bars([105, 90, 100, 90, 102, 110, 107, 102, 101, 97, 104, 130])
    custom = shape()
    assert scan(series, custom, 50, method) == scan(series, custom, 50, method, legacy=True)


def test_v2_deadline_still_applies_to_each_width():
    from app.errors import ApiError

    with pytest.raises(ApiError) as err:
        scan(bars([105, 90, 100, 90, 102]), pattern("double_bottom"), 80, "dtw", deadline=0)
    assert err.value.problem.code == "BACKTEST_TIMEOUT"


def test_replay_never_silently_uses_a_newer_engine_for_unknown_versions():
    from app.runs import compute

    with pytest.raises(ValueError, match="Unsupported engine"):
        compute(None, [], None, 0, "99.0.0")
