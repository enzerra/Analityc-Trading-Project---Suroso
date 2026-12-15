import json
from dataclasses import replace

import pytest

from recognition316.inputs import DAY
from stage1.ballots import candles


@pytest.mark.parametrize("chart_id,expected", [(244, True), (660, True), (715, True), (568, False)])
def test_historical_reclaimed_support_against_false_sweep(chart_id, expected):
    from focus3.packet import LOCAL3
    from focus3.shadow_wick import latest as before
    from focus3.support_reclaim import latest

    path = LOCAL3 / "last-visual.json"
    if not path.exists():
        pytest.skip("local historical chart archive")
    chart = next(c for c in json.loads(path.read_bytes()) if c["details"][0]["id"] == chart_id)
    rows = candles(chart | chart["details"][0])
    d = rows[-1]
    result = latest(rows, asof=d.time + DAY)
    prev = before(rows, asof=d.time + DAY)
    assert (result[4].state == "CONFIRMED") == expected
    assert prev[5] == result[5] and prev[8] == result[8]
    assert latest(rows[:-6] + rows[-5:], asof=d.time + DAY)[4].state != "CONFIRMED"
    assert (
        latest(rows[:-1] + [replace(d, open=d.low, close=d.low)], asof=d.time + DAY)[4].state
        != "CONFIRMED"
    )


@pytest.mark.parametrize("i", [5, 10, 52, 66])
def test_recently_restored_kraken_support_and_closed_inputs(i):
    from focus3.retest_enrichment import cache as gemini_cache
    from focus3.retest_panel import cache as kraken_cache
    from focus3.support_panel import sample
    from focus3.support_response import latest as previous
    from focus3.support_restored import latest

    if not gemini_cache.exists() or not kraken_cache.exists():
        pytest.skip("local price archives")
    rows = candles(sample("kraken")[i - 1])
    t = rows[-1].time
    old, new = previous(rows, asof=t + DAY), latest(rows, asof=t + DAY)
    assert old[4].state != "CONFIRMED"
    assert new[4].state == "CONFIRMED"
    assert (old[5], old[8]) == (new[5], new[8])
    with pytest.raises(ValueError):
        latest(rows, asof=t)
