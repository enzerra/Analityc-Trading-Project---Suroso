from dataclasses import replace

import pytest

from recognition316.inputs import DAY
from stage1.ballots import candles


@pytest.mark.parametrize("i", [19, 33, 35, 37, 48, 73, 74])
def test_rejection_examples_and_unchanged_other_rules(i):
    from focus3.resistance_context import latest
    from focus3.shadow_panel import SOURCES, sample
    from focus3.shadow_wick import latest as before

    if not all(p.exists() for p in SOURCES.values()):
        pytest.skip("local price snapshots")
    rows = candles(sample()[i - 1])
    d = rows[-1]
    asof = d.time + DAY
    old = before(rows, asof=asof)
    out = latest(rows, asof=asof)
    assert out[5].state == "CONFIRMED"
    assert out[4] == old[4] and out[8] == old[8]
    assert (
        latest(rows[:-1] + [replace(d, open=d.high, close=d.high)], asof=asof)[5].state
        != "CONFIRMED"
    )
    assert latest(rows[:34] + rows[35:], asof=asof)[5].state != "CONFIRMED"


def test_known_wick_false_alarms_are_rejected():
    import json

    from focus3.packet import LOCAL3
    from focus3.resistance_context import latest
    from focus3.shadow_wick import latest as before

    snapshots = [LOCAL3 / f"{name}.json" for name in ("visual", "replication-visual")]
    if not all(p.exists() for p in snapshots):
        pytest.skip("local labeled research charts")
    errors = 0
    for path in snapshots:
        for chart in json.loads(path.read_bytes()):
            for r in chart["details"]:
                if r["rule"] != "resistance_rejection" or r["label"] != 0:
                    continue
                rows = candles(chart | r)
                asof = rows[-1].time + DAY
                if before(rows, asof=asof)[5].reason != "wick sweep reclaimed":
                    continue
                errors += 1
                assert latest(rows, asof=asof)[5].state != "CONFIRMED"
    assert errors == 16
