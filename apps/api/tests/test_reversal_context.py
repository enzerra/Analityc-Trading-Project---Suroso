"""An identical price shape should qualify as a reversal only after the opposite trend."""

from uuid import UUID

import pytest
from test_engine import BUILTINS
from test_engine_v2 import bars, pattern
from test_methods_api import catalog, compare, seed, submit
from test_presets import sample
from test_presets import scan as scan_candles

from app.engine.matching import scan
from app.engine.presets import RuleProfile
from app.engine.rules import V3_DOUBLE
from app.runs import replay
from scripts.methods_demo import audit, collect


def context():
    return RuleProfile(revision="ohlc-2")


@pytest.mark.parametrize("rule", BUILTINS)
def test_prior_closes_exclude_first_pivot_and_are_gap_safe(rule):
    shape = pattern(rule)
    prices = BUILTINS[rule]
    down = shape.direction == "bullish"
    good = [125, 120, 115, 110] if down else [75, 80, 85, 90]
    wrong = [75, 80, 85, 90] if down else [125, 120, 115, 110]

    def hits(prefix, **opts):
        series = bars(prefix + prices)
        found, _ = scan(series, shape, 100, "dtw", double_rules=V3_DOUBLE, **opts)
        return [m for m in found if m.confirmation_date == series[-1].date]

    assert hits(wrong)  # Original geometry remains replayable.
    assert hits(good, preset=context())
    assert not hits(wrong, preset=context())
    assert not hits(good[:2] + [None] + good[2:], preset=context())
    assert not hits([], preset=context())


@pytest.mark.parametrize("mirror", [False, True])
def test_engulfing_needs_prior_trend_and_a_substantial_second_body(mirror):
    pair = sample(5)[-2:]
    rising = [(p, p + 1, p - 1, p) for p in range(95, 100)]
    falling = list(reversed(rising))

    def hits(before, after=pair):
        return scan_candles(5, before + after, mirror, preset=context())[0]

    assert hits(falling)
    assert not hits(rising)
    assert not hits(falling[1:])
    assert not hits(falling[:2] + [None] + falling[2:])
    # Both candles have bodies smaller than a third of their ranges.
    weak = [(101, 104, 98, 100), (100, 104, 98, 102)]
    assert scan_candles(5, falling + weak, mirror)[0]
    assert not hits(falling, weak)
    assert not hits(falling, [(104, 106, 98, 100), (100, 110, 95, 105)])  # exactly 1/3
    assert hits(falling, pair + [(101, 130, 90, 102)])[0] == hits(falling)[0]


def test_new_engine_calendar_snapshot_and_legacy_replay(client, db):
    strategies = seed(client)
    original = submit(client, strategies, 5)
    strategies = catalog(client, "3.1.1")
    modern = submit(client, strategies, 5)
    assert modern["engine_version"] == "3.1.1"
    assert modern["config"]["rule_profile"]["revision"] == "ohlc-2"
    assert modern["counts"]["bullish"]["eligible_days"] == 44
    assert compare(client, original, submit(client, strategies, 6)).status_code == 409
    report = collect(
        client,
        "2025-01-01",
        "2025-02-19",
        [7],
        ["bullish"],
        ["engulfing", "double", "shoulders"],
        0,
    )
    audit(report)
    assert [m["eligible_days"] for m in report["reports"][0]["items"]] == [44, 42, 40]
    catalog(client, "3.1.0")
    for row in (original, modern):
        assert replay(db, UUID(row["id"]))[1].model_dump() == row["summary"]


def test_new_engine_requires_enough_history_for_a_reversal(client):
    from test_runs import run

    strategies = catalog(client, "3.1.1")
    for rule in ("double_bottom", "inverse_head_shoulders"):
        response = run(client, strategies[rule]["id"], end_date="2025-01-08")
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "INSUFFICIENT_DATA"
