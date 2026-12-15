from dataclasses import replace

import pytest

from recognition316.inputs import DAY
from stage1.ballots import candles


@pytest.mark.parametrize("i,found", [(4, False), (87, False), (38, True), (42, True)])
def test_gemini_continuations_and_rebounds(i, found):
    from focus3.resistance_panel import sample
    from focus3.resistance_rebound import latest
    from focus3.retest_enrichment import cache

    if not cache.exists():
        pytest.skip("local Gemini snapshot")
    rows = candles(sample()[i - 1])
    d = rows[-1]
    assert (latest(rows, asof=d.time + DAY)[5].state == "CONFIRMED") == found
    assert (
        latest(rows[:-1] + [replace(d, open=d.high, close=d.high)], asof=d.time + DAY)[5].state
        != "CONFIRMED"
    )
