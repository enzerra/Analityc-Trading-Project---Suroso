"""Reproduce missed configurations with mirrored prices and no future returns."""

from uuid import UUID

import pytest
from test_engine_v2 import bars, pattern
from test_methods_api import catalog, seed, submit
from test_presets import sample
from test_presets import scan as scan_rule

from app.engine.matching import scan
from app.engine.presets import METHOD_PROFILES
from app.engine.rules import V3_DOUBLE
from app.runs import replay

OLD = METHOD_PROFILES["3.1.2"]


@pytest.fixture(params=[False, True])
def mirror(request):
    return request.param


def hits(k, rows, mirror, profile=None):
    return scan_rule(k, rows, mirror, preset=profile or METHOD_PROFILES["3.1.3"])[0]


def test_each_pair_on_one_breakout_day_can_retest(mirror):
    rows = [(100, 102, 98, 100)] * 37
    for i, price in [(15, 110), (20, 110), (25, 112)]:
        rows[i] = (100, price, 98, 100)
    rows += [(100, 115, 99, 114), (114, 115, 109.5, 114)]
    assert not hits(2, rows, mirror, OLD)
    (event,) = hits(2, rows, mirror)
    assert event.evidence.zone.center == (90 if mirror else 110)
    assert event.evidence.breakout_date < event.confirmation_date
    rows.insert(-1, (114, 115, 108, 114))
    assert not hits(2, rows, mirror)


def test_triangle_can_start_on_sloped_side_without_an_early_exit(mirror):
    rows = [(100, 102, 98, 100)] * 30
    rows[8] = (100, 102, 88, 100)
    rows[12] = (100, 110, 98, 100)
    rows[18] = (100, 102, 93, 100)
    rows[24] = (100, 110, 98, 100)
    rows.append((100, 115, 99, 113))
    assert not hits(3, rows, mirror, OLD)
    (event,) = hits(3, rows, mirror)
    assert event.evidence.pivots[0].kind == ("peak" if mirror else "trough")
    rows[28] = (100, 102, 95, 96)
    assert not hits(3, rows, mirror)


def test_triple_survives_a_smaller_swing_but_not_a_fourth_test(mirror):
    rows = [(100, 102, 98, 100)] * 30
    for j in (3, 11, 19):
        rows[j] = (100, 102, 90, 100)
    for j in (7, 15):
        rows[j] = (100, 110, 98, 100)
    rows[23] = (100, 106, 98, 100)
    rows[26] = (100, 102, 95, 100)
    rows.append((100, 115, 99, 113))
    assert not hits(4, rows, mirror, OLD)
    (event,) = hits(4, rows, mirror)
    assert len(event.evidence.pivots) == 5
    rows[28] = (100, 102, 90, 100)  # Unconfirmed fourth touch invalidates the old triple.
    assert not hits(4, rows, mirror)
    rows[28] = (100, 102, 98, 100)
    rows[26] = (100, 102, 90, 100)  # Confirmed new swing can complete a different triple.
    (fresh,) = hits(4, rows, mirror)
    assert fresh.start_date > event.start_date


@pytest.mark.parametrize(
    "family,prices",
    [
        ("double", [116, 114, 112, 110, 106, 90, 94, 98, 94, 100, 98, 94, 90, 94, 96, 105]),
        ("shoulders", [130, 125, 120, 115, 110, 95, 100, 94, 95, 85, 91, 100, 95, 103]),
    ],
)
def test_secondary_reversal_ignores_small_oscillations_but_respects_user_threshold(
    family, prices, mirror
):
    rule = (
        ("double_top" if mirror else "double_bottom")
        if family == "double"
        else ("head_shoulders" if mirror else "inverse_head_shoulders")
    )
    series = bars([210 - v if mirror else v for v in prices])
    template = pattern(rule)

    def run(profile, threshold=85, src=series):
        return [
            m
            for m in scan(src, template, threshold, "dtw", double_rules=V3_DOUBLE, preset=profile)[
                0
            ]
            if m.confirmation_date == series[-1].date
        ]

    assert not run(OLD)
    current = METHOD_PROFILES["3.1.3"]
    (one,) = run(current)
    assert 85 <= one.score < 100
    assert not run(current, 100)
    assert run(current, src=series + bars([100] * len(series) + [130, 90])[len(series) :]) == [one]
    assert not run(current, src=series[:6] + series[7:])


def test_tilted_neckline_preserves_the_real_break_and_both_shoulders(mirror):
    prices = [157, 156, 155, 154, 135, 131, 142, 138, 144, 138, 137, 126, 135, 130, 137]
    source = bars([260 - v if mirror else v for v in prices])
    template = pattern("head_shoulders" if mirror else "inverse_head_shoulders")
    found, _ = scan(source, template, 85, "dtw", preset=METHOD_PROFILES["3.1.3"])
    (last,) = [m for m in found if m.confirmation_date == source[-1].date]
    assert [p.price for p in last.evidence.pivots] == [source[j].close for j in (5, 8, 11, 12, 13)]
    assert last.evidence.neckline[-1].price == pytest.approx(129.5 if mirror else 130.5)
    assert last.score >= 85


def test_new_version_replays_with_older_settings(client, db):
    seed(client)
    data = submit(client, catalog(client, "3.1.3"), 2)
    assert data["config"]["rule_profile"]["revision"] == "ohlc-4"
    catalog(client, "3.1.2")
    assert replay(db, UUID(data["id"]))[1].model_dump() == data["summary"]


@pytest.mark.parametrize(
    "swings",
    [
        [110, 107.1, 110.2, 103.5, 109.9, 101.2, 100.8, 93.4],
        [110, 98, 156, 152, 199, 234, 185, 173, 106, 109, 15],
    ],
)
def test_fallback_requires_a_distinct_head_and_two_visible_shoulders(swings, mirror):
    prices = [75, 80, 85, 90, 95] + swings
    source = bars([300 - v if mirror else v for v in prices])
    template = pattern("inverse_head_shoulders" if mirror else "head_shoulders")
    events, _ = scan(source, template, 85, "dtw", preset=METHOD_PROFILES["3.1.3"])
    assert not [m for m in events if m.confirmation_date == source[-1].date]


@pytest.mark.parametrize("family", range(9))
def test_reference_and_scanner_cover_each_family_without_future_prices(family, mirror):
    from datetime import date, timedelta

    from test_engine import BUILTINS

    from scripts.omission_reference import FAMILIES, search

    rule = FAMILIES[family][int(mirror)]
    if family < 2:
        prices = ([75, 80, 85, 90] if mirror else [125, 120, 115, 110]) + BUILTINS[rule]
        values = [(v, v + 1, v - 1, v) for v in prices]
        signals, _ = scan(
            bars(prices),
            pattern(rule),
            85,
            "dtw",
            double_rules=V3_DOUBLE,
            preset=METHOD_PROFILES["3.1.3"],
        )
    else:
        rows = sample(family - 2)
        if family == 7:
            rows[-7:-2] = [(x, x + 1, x - 1, x) for x in range(110, 105, -1)]
        signals = hits(family - 2, rows, mirror)
        values = [
            (200 - o, 200 - l, 200 - h, 200 - c) if mirror else (o, h, l, c) for o, h, l, c in rows
        ]
    data = [
        {
            "date": str(date(2025, 1, 1) + timedelta(days=i)),
            "open": o,
            "high": h,
            "low": l,
            "close": c,
        }
        for i, (o, h, l, c) in enumerate(values)
    ]
    key = rule, len(data) - 1
    reference, _ = search(data)
    assert key in reference
    assert any(str(s.confirmation_date) == data[-1]["date"] for s in signals)
    future = dict(
        data[-1], date=str(date(2025, 1, 1) + timedelta(days=len(data))), high=300, close=290
    )
    assert search(data + [future])[0][key] == reference[key]
    invalid = data[:-1] + [dict(data[-1], open=100, low=100, high=100, close=100)]
    assert key not in search(invalid)[0]


def test_compare_all_omissions_rejects_changed_snapshot_or_horizon():
    from scripts.audit_omissions import audit_cases

    with pytest.raises(ValueError):
        audit_cases({"hash": "old", "bars": []}, {"hash": "new", "bars": []}, [])
    incomplete = {"hash": "same", "bars": [], "reports": [{"horizon": 14}]}
    with pytest.raises(ValueError, match="Horizon"):
        audit_cases(incomplete, incomplete, [])


@pytest.mark.parametrize(
    "path,expected",
    [
        ([110, 108, 106, 104, 102, 90, 100, 91, 105], "candidate"),
        ([110, 108, 106, 104, 102, 90, 100, 91, 99], "neckline"),
        ([110, 108, 106, 104, 102, 90, 100, 96, 105], "symmetry"),
        ([102, 104, 106, 108, 110, 90, 100, 91, 105], "trend"),
    ],
)
def test_explain_legacy_dates_even_for_a_mirrored_pattern(path, expected, mirror):
    from scripts.omission_reference import explain_reversal

    rows = bars([220 - x for x in path] if mirror else path)
    rule = "double_top" if mirror else "double_bottom"
    assert explain_reversal(rows, rule)[0] == expected
    assert explain_reversal(rows[:4] + rows[5:], rule)[0] == "turns"
