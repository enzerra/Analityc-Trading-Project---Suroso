"""Daily price fixtures, with mirrored prices to check both directions."""

from datetime import date
from types import SimpleNamespace
from uuid import UUID

import pytest

from app.schemas import DAY

START = date(2025, 1, 1)
CASES = [
    ("support_bounce", "resistance_rejection"),
    ("resistance_breakout", "support_breakdown"),
    ("bullish_retest", "bearish_retest"),
    ("ascending_triangle", "descending_triangle"),
    ("triple_bottom", "triple_top"),
    ("bullish_engulfing", "bearish_engulfing"),
    ("bullish_pin_bar", "bearish_pin_bar"),
]


def sample(k):
    bars = [(100, 102, 98, 100)] * 30
    if k == 0:
        bars[19] = (100, 102, 90, 100)
        bars.append((98, 103, 91, 101))
    if k in (1, 2, 3):
        bars[10] = (100, 110, 98, 100)
        bars[20] = (100, 112, 98, 100)
        if k == 3:
            bars[14] = (100, 102, 88, 100)
            bars[24] = (100, 102, 94, 100)
        bars.append((100, 115, 99, 113))
        if k == 2:
            bars.extend([(114, 118, 113, 115)] * 6 + [(114, 117, 111, 116)])
    if k == 4:
        for i in (5, 15, 25):
            bars[i] = (100, 102, 90, 100)
        for i in (10, 20):
            bars[i] = (100, 110, 98, 100)
        bars.append((105, 114, 100, 111))
    if k == 5:
        bars.extend([(104, 106, 98, 100), (100, 107, 97, 105)])
    if k == 6:
        bars.append((100, 103, 85, 102))
    return bars


def scan(k, rows, mirror=False, *, preset=None):
    from app.engine.matching import scan as match
    from app.engine.presets import PRESET

    bars = []
    for j, row in enumerate(rows):
        if row is None:
            continue
        o, h, l, c = row
        if mirror:
            o, h, l, c = 200 - o, 200 - l, 200 - h, 200 - c
        bars.append(SimpleNamespace(date=START + DAY * j, open=o, high=h, low=l, close=c, price=c))
    template = SimpleNamespace(
        pattern_id=UUID(int=19),
        rule_type=CASES[k][mirror],
        direction="bearish" if mirror else "bullish",
    )
    return match(bars, template, 100, "dtw", preset=preset or PRESET)


@pytest.mark.parametrize("k", range(7))
@pytest.mark.parametrize("mirror", [False, True])
def test_confirm_and_reject(k, mirror):
    rows = sample(k)
    day = START + DAY * (len(rows) - 1)
    hits, counts = scan(k, rows, mirror)
    assert len(hits) == counts.accepted == 1
    hit = hits[0]
    assert hit.confirmation_date == day
    assert hit.score is None and counts.passed_score is None
    assert hit.direction == ("bearish" if mirror else "bullish")
    assert hit.evidence.rule == CASES[k][mirror]
    assert hit.evidence.reason
    if k < 5:
        assert hit.evidence.zone.half_width == 1
        assert all(p.confirmed_on < day for p in hit.evidence.pivots)
    else:
        assert len(hit.evidence.candles) == (2 if k == 5 else 1)
    future = rows + [(100, 150, 30, 110)] * 9
    assert [x for x in scan(k, future, mirror)[0] if x.confirmation_date <= day] == hits
    rows[-1] = (100, 102, 98, 100)
    assert not scan(k, rows, mirror)[0]


@pytest.mark.parametrize("k", range(6))
def test_missing_day_clears_history(k):
    rows = sample(k)
    rows[-2] = None
    assert not scan(k, rows)[0]


@pytest.mark.parametrize("mirror", [False, True])
def test_boundaries(mirror):
    for k, bar in enumerate(
        [
            (98, 103, 91.01, 101),
            (100, 115, 99, 112),
            (114, 117, 111, 112),
            (102, 113, 101, 112),
            (105, 112, 100, 110),
            (100, 106, 97, 104),
            (100, 104, 93, 103),
        ]
    ):
        rows = sample(k)
        rows[-1] = bar
        assert not scan(k, rows, mirror)[0]


def test_first_touch_is_terminal_and_expiry_is_inclusive():
    rows = sample(2)
    rows[-3] = (114, 115, 111, 112)
    assert not scan(2, rows)[0]
    rows = sample(2)
    rows.insert(-1, rows[-2])
    assert not scan(2, rows)[0]
    rows = sample(2) + [sample(2)[-1]]
    retest = scan(2, rows)[0]
    assert len(retest) == 1 and retest[0].evidence.breakout_date == START + 30 * DAY


def test_invalid_zone_and_flat_candles():
    for k in range(7):
        assert not scan(k, [(100, 100, 100, 100)] * 40)[0]
    rows = sample(1)
    rows[20] = (100, 112.01, 98, 100)
    assert not scan(1, rows)[0]
    rows = sample(1)
    rows[27] = (105, 118, 98, 116)
    assert not [x for x in scan(1, rows)[0] if x.confirmation_date == START + 30 * DAY]
    rows = sample(3)
    rows[24] = (100, 102, 85, 100)
    assert not scan(3, rows)[0]
    rows = sample(4)
    rows[15] = (100, 102, 85, 100)
    assert not scan(4, rows)[0]


def test_adjacent_pin_bars_are_distinct():
    rows = sample(6)
    assert len(scan(6, rows + [rows[-1]])[0]) == 2


def test_decimal_pin_bar_boundaries():
    assert len(scan(6, [(100.04, 100.06, 100.00, 100.05)])[0]) == 1
    assert len(scan(6, [(100.02, 100.06, 100.00, 100.01)], True)[0]) == 0
    assert len(scan(6, [(100.04, 100.06, 100.00, 100.05)], True)[0]) == 1


@pytest.mark.parametrize("mirror", [False, True])
def test_consumed_breakout_is_not_reset_by_a_wider_zone(mirror):
    rows = [(100, 102, 98, 100)] * 23 + [(100, 104, 96, 100)] * 7
    for i in (8, 14):
        rows[i] = (100, 110, 98, 100)
    rows.extend([(100, 113, 99, 111.75), (111.75, 114, 111, 113)])
    assert [s.confirmation_date for s in scan(1, rows, mirror)[0]] == [START + 30 * DAY]


@pytest.mark.parametrize("mirror", [False, True])
def test_independent_retests_survive_later_breakouts(mirror):
    rows = [(100, 102, 98, 100)] * 37
    for i in (12, 16, 20, 24):
        rows[i] = (100, 110 if i < 20 else 120, 98, 100)
    rows.extend([(100, 114, 99, 113), (113, 124, 112, 123), (122, 123, 111, 115)])
    hits = scan(2, rows, mirror)[0]
    assert len(hits) == 1 and hits[0].evidence.breakout_date == START + 37 * DAY
