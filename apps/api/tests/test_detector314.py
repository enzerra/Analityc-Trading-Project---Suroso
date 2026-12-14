"""Causal regression cases. The same geometry must work for both directions."""

from uuid import UUID

import pytest
from test_engine_v2 import bars, pattern
from test_methods_api import catalog, seed, submit
from test_presets import sample
from test_presets import scan as rule_scan

from app.engine.matching import scan
from app.engine.presets import METHOD_PROFILES
from app.engine.rules import V3_DOUBLE
from app.runs import replay


@pytest.fixture(params=[False, True], ids=["up", "down"])
def flip(request):
    return request.param


def events(k, rows, flip):
    profile = METHOD_PROFILES["3.1.4"]
    return rule_scan(k, rows, flip, preset=profile)[0]


def test_triple_includes_secondary_swings_but_requires_first_full_break(flip):
    rows = sample(4)
    rows[5] = (100, 102, 88.5, 100)
    rows[12] = (100, 102, 96, 100)
    rows[13] = (100, 106, 98, 100)
    rows[20] = (100, 111, 98, 100)
    rows[-1] = (105, 114, 100, 112)
    (hit,) = events(4, rows, flip)
    assert [p.date.day for p in hit.evidence.pivots] == [6, 11, 16, 21, 26]
    assert all(p.confirmed_on < hit.confirmation_date for p in hit.evidence.pivots)
    assert hit.evidence.neckline[-1].price == (89 if flip else 111)
    assert not events(4, rows[:-1] + [(105, 115, 100, 111)], flip)
    rows[29] = (100, 114, 98, 112)
    assert not events(4, rows, flip)


def test_triple_ignores_fresh_fourth_touch_and_broken_floor(flip):
    rows = sample(4)
    rows[28] = (100, 102, 90, 100)
    assert not events(4, rows, flip)
    rows[28] = (100, 102, 86, 87)
    assert not events(4, rows, flip)


def test_isolated_wick_adjacent_to_floor_is_not_a_second_swing(flip):
    rows = sample(4)
    rows[10] = (100, 102, 98, 100)
    rows[14] = (100, 110, 98, 100)
    assert not events(4, rows, flip)


def test_three_tests_need_clear_confirmation_when_visits_are_spread_out(flip):
    rows = sample(4)
    rows[15] = (100, 102, 88, 100)
    rows[-1] = (105, 114, 100, 110.1)
    assert not events(4, rows, flip)


def test_triple_may_start_on_first_day_of_window_with_prior_context(flip):
    rows = sample(4)
    rows[0], rows[5] = rows[5], rows[0]
    before = [(100, 102, 98, 100)] * 2
    (signal,) = events(4, before + rows, flip)
    assert signal.start_date.day == 3
    assert not events(4, [before[0], None] + rows, flip)


def test_retest_needs_a_clear_original_break(flip):
    rows = sample(2)
    rows[30] = (100, 115, 99, 112.1)
    assert not events(2, rows, flip)


def test_weak_double_cannot_be_confirmed_by_a_tick(flip):
    values = [115, 110, 109, 104, 102, 90, 100, 91, 100.01]
    candles = bars([210 - x if flip else x for x in values])
    result, _ = scan(
        candles,
        pattern("double_top" if flip else "double_bottom"),
        85,
        "dtw",
        double_rules=V3_DOUBLE,
        preset=METHOD_PROFILES["3.1.4"],
    )
    assert not result


@pytest.mark.parametrize("k", [1, 2])
def test_flat_two_day_extreme_is_only_one_touch(k, flip):
    rows = sample(k)
    rows[19] = rows[20]
    (hit,) = events(k, rows, flip)
    assert len(hit.evidence.pivots) == 2
    rows[10] = (100, 102, 98, 100)
    assert not events(k, rows, flip)


def test_triangle_rejects_lower_low_after_first_ceiling_before_slope(flip):
    rows = sample(3)
    # The actual first low projects past the apex by D. A later low cannot hide it.
    rows[11] = (100, 102, 50, 100)
    assert not events(3, rows, flip)


def test_triangle_looks_past_small_inside_pair_without_ignoring_exits(flip):
    rows = sample(3)
    rows[17] = (100, 106, 98, 100)
    rows[20] = (100, 110, 98, 100)
    rows[19] = (100, 102, 91, 100)
    # A second pair sits strictly inside the triangle.
    rows[26] = (100, 106, 98, 100)
    rows[27] = (100, 102, 97, 100)
    (hit,) = events(3, rows, flip)
    assert len(hit.evidence.pivots) == 4
    assert hit.evidence.zone.center == (90 if flip else 110)
    rows[28] = (100, 102, 89, 90)
    assert not events(3, rows, flip)


@pytest.mark.parametrize("k", [1, 2])
def test_outside_day_can_mark_one_edge_without_inventing_intraday_order(k, flip):
    rows = sample(k)
    rows[20] = (100, 112, 88, 100)
    (hit,) = events(k, rows, flip)
    assert [p.date.day for p in hit.evidence.pivots] == [11, 21]
    assert bool(hit.evidence.breakout_date) == (k == 2)
    if k == 2:
        rows[-3] = (114, 118, 109, 114)
        assert not events(k, rows, flip)


def test_no_support_bounce_with_tiny_response_from_low(flip):
    rows = sample(0)
    rows[-1] = (100, 103, 90, 91.1)
    assert not events(0, rows, flip)
    assert events(0, sample(0), flip)


def test_minor_double_inside_a_noisy_candle_range_is_not_a_reversal(flip):
    values = [94, 93, 92, 91, 90.5, 90, 90.3, 90, 90.5]
    candles = bars([210 - x if flip else x for x in values])
    result, _ = scan(
        candles,
        pattern("double_top" if flip else "double_bottom"),
        85,
        "dtw",
        double_rules=V3_DOUBLE,
        preset=METHOD_PROFILES["3.1.4"],
    )
    assert not result


def test_two_day_counter_move_needs_a_fresh_extreme(flip):
    from app.engine.presets import prior_trend

    values = [80, 89, 96, 105, 101, 97]
    candles = bars([210 - x if flip else x for x in values])
    assert not prior_trend(candles, 5, not flip, local=True)


def test_retest_recognizes_wick_at_nearer_edge_of_two_original_peaks(flip):
    rows = sample(2)
    rows[-1] = (114, 117, 112.25, 116)
    (hit,) = events(2, rows, flip)
    assert hit.evidence.breakout_date.day == 31
    rows[-3] = rows[-1]
    signals = events(2, rows, flip)
    assert not signals


def test_two_close_peaks_do_not_expand_the_retest_zone(flip):
    rows = sample(2)
    rows[20] = (100, 111, 98, 100)
    rows[-1] = (114, 117, 111.75, 116)
    assert not events(2, rows, flip)


def test_engulfing_can_follow_short_steep_reversal_but_not_partial_body(flip):
    rows = [(p, p + 1, p - 1, p) for p in (99, 105, 109, 106, 101)] + [
        (101, 102, 96, 97),
        (97, 104, 96, 103),
    ]
    assert events(5, rows, flip)
    assert not events(5, rows[:-1] + [(97, 104, 96, 100)], flip)
    assert not events(5, rows[:-1] + [(97.5, 104, 96, 103)], flip)
    assert not events(5, [(p, p + 1, p - 1, p) for p in (90, 92, 94, 96, 98)] + rows[-2:], flip)


def test_pin_visible_body_and_dominant_wick(flip):
    rows = [(100, 102, 98, 100)] * 6
    assert events(6, rows + [(100, 107, 87, 104)], flip)
    assert not events(6, rows + [(100, 101, 87, 100.01)], flip)
    assert not events(6, rows + [(100, 108, 87, 104)], flip)


@pytest.mark.parametrize(
    "double,prices",
    [
        (True, [104, 105, 107, 115, 109, 100, 105, 110, 105, 101, 106, 113]),
        (False, [120, 115, 110, 105, 101, 95, 101, 94, 85, 92, 101, 92, 104]),
    ],
)
def test_reversal_uses_local_trend_and_distinct_asymmetric_shoulders(double, prices, flip):
    names = (
        ("double_bottom", "double_top") if double else ("inverse_head_shoulders", "head_shoulders")
    )
    p = pattern(names[flip])
    source = bars([220 - v if flip else v for v in prices + [105, 106]])

    def run(b, score=85):
        profile = METHOD_PROFILES["3.1.4"]
        results, _ = scan(b, p, score, "dtw", double_rules=V3_DOUBLE, preset=profile)
        return [s for s in results if s.confirmation_date == source[-3].date]

    (signal,) = run(source[:-2])
    assert 85 <= signal.score < 100
    assert run(source) == [signal]
    assert not run(source, 100)
    assert not run(source[:4] + source[5:])


@pytest.mark.parametrize("k", range(7))
def test_ohlc_prefix_invariance_and_gap(k, flip):
    rows = sample(k)
    if k == 5:
        rows = [(p, p + 1, p - 1, p) for p in (115, 113, 111, 109, 107)] + rows[-2:]
    (event,) = events(k, rows, flip)
    assert events(k, rows + [(100, 160, 30, 130)] * 6, flip)[0] == event
    if k != 6:
        rows[-2] = None
        assert not events(k, rows, flip)


def test_profile_can_be_replayed_after_switching_back(client, db):
    seed(client)
    data = submit(client, catalog(client, "3.1.4"), 1)
    assert data["config"]["rule_profile"]["revision"] == "ohlc-5"
    catalog(client, "3.1.3")
    assert replay(db, UUID(data["id"]))[1].model_dump() == data["summary"]
