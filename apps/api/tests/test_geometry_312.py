"""Geometry that passed 3.1.1 despite weak or degenerate pivots."""

from uuid import UUID

import pytest
from test_engine_v2 import bars, pattern
from test_methods_api import catalog, seed, submit
from test_presets import sample
from test_presets import scan as scan_candles

from app.engine.matching import scan
from app.engine.presets import METHOD_PROFILES
from app.engine.rules import V3_DOUBLE
from app.runs import replay


@pytest.fixture(params=[False, True], ids=["original", "mirror"])
def mirror(request):
    return request.param


def check_prices(values, rule, version):
    source = bars(values)
    signals, _ = scan(
        source, pattern(rule), 0, "dtw", double_rules=V3_DOUBLE, preset=METHOD_PROFILES[version]
    )
    return [h for h in signals if h.confirmation_date == source[-1].date]


def test_double_must_start_at_an_extreme_of_its_prior_trend(mirror):
    rule = "double_top" if mirror else "double_bottom"

    def check(low, version):
        values = [140, 130, low, 110, 105, 90, 100, 92, 102]
        if mirror:
            values = [220 - v for v in values]
        return check_prices(values, rule, version)

    assert check(85, "3.1.1")
    assert not check(85, "3.1.2")
    assert check(95, "3.1.2")


def test_right_shoulder_must_clear_projected_neckline(mirror):
    rule = "inverse_head_shoulders" if mirror else "head_shoulders"

    def check(right, version):
        values = [75, 80, 85, 90, 95, 105, 99, 115, 103, right, 98]
        if mirror:
            values = [200 - v for v in values]
        return check_prices(values, rule, version)

    assert check(105, "3.1.1")
    assert not check(105, "3.1.2")
    assert check(106, "3.1.2")


def test_doji_cannot_supply_engulfed_body(mirror):
    before = [(p, p + 1, p - 1, p) for p in (110, 109, 108, 107, 106)]

    def check(size, version):
        rows = before + [(100 + size, 105, 95, 100), (100, 107, 97, 105)]
        return scan_candles(5, rows, mirror, preset=METHOD_PROFILES[version])[0]

    assert check(1, "3.1.1")
    assert not check(1, "3.1.2")
    assert check(1.01, "3.1.2")


@pytest.mark.parametrize("first,second", [(93.5, 94), (93.5, 95), (70, 97)])
def test_triangle_rejects_flat_widening_and_expired_patterns(mirror, first, second):
    rows = sample(3)
    rows[14] = (100, 102, first, 100)
    rows[24] = (100, 102, second, 100)
    assert scan_candles(3, rows, mirror, preset=METHOD_PROFILES["3.1.1"])[0]
    assert not scan_candles(3, rows, mirror, preset=METHOD_PROFILES["3.1.2"])[0]
    assert scan_candles(3, sample(3), mirror, preset=METHOD_PROFILES["3.1.2"])[0]


def test_312_api_replay_is_versioned(client, db):
    seed(client)
    strategies = catalog(client, "3.1.2")
    assert len(strategies) == 9
    modern = submit(client, strategies, 3)
    assert modern["config"]["rule_profile"]["revision"] == "ohlc-3"
    catalog(client, "3.1.1")
    assert replay(db, UUID(modern["id"]))[1].model_dump() == modern["summary"]
