from dataclasses import replace

import pytest

from recognition316.inputs import DAY
from stage1.ballots import candles


@pytest.fixture
def historical():
    from focus3.retest_panel import cache, sample

    if not cache.exists():
        pytest.skip("local archive")
    return {r["id"]: candles(r) for r in sample()}


@pytest.mark.parametrize("i,k", [(40, 4), (57, 4), (95, 4), (106, 4), (84, 5)])
def test_known_false_touches_are_filtered(historical, i, k):
    from focus3.recovery import latest as prior
    from focus3.shadow_refine import latest

    b = historical[i]
    assert prior(b, asof=b[-1].time + DAY)[k].state == "CONFIRMED"
    assert latest(b, asof=b[-1].time + DAY)[k].state != "CONFIRMED"


@pytest.mark.parametrize("i", [33, 93])
def test_restored_floor_preserves_strong_bounce(historical, i):
    from focus3.recovery import latest as before
    from focus3.shadow_refine import latest

    b = historical[i]
    assert latest(b, asof=b[-1].time + DAY)[4].state == "CONFIRMED"
    assert latest(b, asof=b[-1].time + DAY)[8] == before(b, asof=b[-1].time + DAY)[8]
    assert latest(b[:-8] + b[-7:], asof=b[-1].time + DAY)[4].state != "CONFIRMED"
    d = b[-1]
    broken = replace(d, open=d.low, close=d.low)
    assert latest(b[:-1] + [broken], asof=d.time + DAY)[4].state != "CONFIRMED"


def test_new_venue_panel_excludes_previously_scored_dates():
    from collections import Counter

    from focus3.shadow_panel import SOURCES, reviewed_days, sample

    if not all(p.exists() for p in SOURCES.values()):
        pytest.skip("local price snapshots")
    rows = sample()
    days = {r["day"] for r in rows}
    assert len(days) == len(rows) == 80
    assert not (days & reviewed_days())
    assert Counter(r["fold"] for r in rows) == {"crypto_com": 45, "binance_us": 35}


@pytest.mark.parametrize("i,k", [(19, 4), (37, 5), (48, 5), (73, 5), (74, 5)])
def test_recovered_wick_at_unbroken_level(i, k):
    from focus3.shadow_panel import SOURCES, sample
    from focus3.shadow_wick import latest

    if not all(p.exists() for p in SOURCES.values()):
        pytest.skip("local price snapshots")
    rows = candles(sample()[i - 1])
    d = rows[-1]
    assert latest(rows, asof=d.time + DAY)[k].state == "CONFIRMED"
    price = d.low if k == 4 else d.high
    assert (
        latest(rows[:-1] + [replace(d, open=price, close=price)], asof=d.time + DAY)[k].state
        != "CONFIRMED"
    )
