from datetime import date, timedelta
from uuid import uuid4

import numpy as np
import pytest
from conftest import ohlc
from test_strategy import PATTERN

from app.engine.evaluate import aggregate, evaluate
from app.engine.matching import Signal, dedupe, dtw, lengths, normalize, scan
from app.engine.rules import confirm
from app.market import parse
from app.strategy import PatternSnapshot

START = date(2025, 1, 1)
DAY = timedelta(days=1)


def shape(**kwargs):
    data = PATTERN.copy()
    del data["expected_version"]
    return PatternSnapshot(
        **(
            data
            | {
                "pattern_id": uuid4(),
                "strategy_id": uuid4(),
                "version": 1,
                "direction": "bullish",
                "type": "custom",
                "rule_type": "custom",
                "name": "V",
            }
            | kwargs
        )
    )


def signal(a, b, d="bullish", score=90):
    return Signal(
        pattern_id=uuid4(),
        direction=d,
        score=score,
        start_date=START + a * DAY,
        confirmation_date=START + b * DAY,
        confirmation_price=100,
    )


def test_t13_t14_resample():
    assert lengths(4) == [5, 6]
    x = normalize([0, 1, 4], [100, 50, 150])
    assert len(x) == 32 and x[-1] == 1 and np.argmin(x) == 8
    np.testing.assert_allclose(x, normalize([0, 1, 4], [210, 110, 310]))
    with pytest.raises(ValueError):
        normalize([0, 1, 2], [1, 1, 1])


def test_t15_causal():
    first = signal(0, 5)
    better = signal(2, 7, score=99)
    other = signal(0, 5, "bearish")
    far = signal(4, 9)
    for rows in ([better, other, far, first], [far, other, first, better]):
        assert dedupe(rows) == [other, first, far]
    assert dedupe([signal(1, 5), first]) == [first]
    assert len(dedupe([signal(0, 9), signal(3, 12)])) == 1


@pytest.mark.parametrize(
    "direction,price,limit,want",
    [
        ("bullish", 100, 0, "incorrect"),
        ("bullish", 102, 2, "incorrect"),
        ("bullish", 103, 2, "correct"),
        ("bearish", 98, 2, "incorrect"),
        ("bearish", 97, 2, "correct"),
    ],
)
def test_t16_exact(direction, price, limit, want):
    s = signal(0, 4, direction)
    target = date(2024, 2, 29)
    s.confirmation_date = target - 7 * DAY
    assert evaluate(s, {target: price}, target, 7, limit).outcome == want
    assert evaluate(s, {target + DAY: price}, target + DAY, 7, limit).reason == "MISSING_TARGET"
    assert evaluate(s, {target: price}, target - DAY, 7, limit).reason == "OUTSIDE_PERIOD"


def test_t17_stats():
    target = START + 11 * DAY
    up = evaluate(signal(0, 4), {target: 103}, target, 7, 0)
    down = evaluate(signal(0, 4, "bearish"), {target: 97}, target, 7, 0)
    miss = evaluate(signal(0, 4), {}, target, 7, 0)
    rows = [up] * 280 + [up.model_copy(update={"outcome": "incorrect", "return_pct": -3})] * 20
    rows += (
        [down] * 300
        + [down.model_copy(update={"outcome": "incorrect", "return_pct": 3})] * 100
        + [miss] * 3
    )
    stats, w = aggregate(rows, ["bullish", "bearish"])
    assert stats.overall.accuracy_pct == 82.86 and stats.overall.found == 703
    assert stats.bullish.median_return_pct == 3 and stats.bearish.mean_return_pct == -1.5
    assert stats.conflict_dates == 1 and "DIRECTION_CONFLICT" in w


def test_t18_pipeline(bars):
    parsed = parse(bars, START, START + 11 * DAY)
    pattern = shape()
    hits, counts = scan(parsed, pattern, 100, "mae")
    assert len(hits) == 1 and hits[0].score == 100
    assert hits[0].confirmation_date == START + 4 * DAY and counts.checked == 15
    assert scan(parsed[:-1], pattern, 100, "mae")[0] == hits
    assert scan(parsed[:2] + parsed[3:], pattern, 100, "mae")[0] == []
    pattern.prediction.direction = "down"
    assert scan(parsed, pattern, 100, "mae")[0] == hits
    for price, accuracy in ((110, 100), (90, 0), (None, None)):
        target = START + 11 * DAY
        row = evaluate(hits[0], {target: price}, target, 7, 0, (START, START + DAY))
        stats, w = aggregate([row], ["bullish"])
        assert stats.bullish.accuracy_pct == accuracy and stats.overall is None
        assert stats.in_sample_count == 1 and "IN_SAMPLE" in w


def test_t25_dtw():
    costs, steps = dtw(np.array([0.0, 1.0, 0.0]), np.array([[0.0, 1.0, 0.0], [0.0, 0.75, 0.0]]))
    assert list(costs) == [0, 0.25] and list(steps) == [3, 3]
    costs, steps = dtw(np.array([0.0, 1.0, 1.0, 0.0]), np.array([[0.0, 0.0, 1.0, 0.0]]))
    assert costs[0] == 0 and steps[0] == 5


@pytest.mark.parametrize("method", ["mae", "dtw"])
def test_t27_future_cannot_change_past(method):
    vals = [100, 98, 95, 99, 104, 105, 98, 101, 100, 91] * 6 + [999999]
    series = parse([ohlc(START + i * DAY, p) for i, p in enumerate(vals)], START, START + 60 * DAY)
    pattern = shape()
    full = scan(series, pattern, 65, method)[0]
    assert full and full == scan(series, pattern, 65, method)[0]
    for n in (13, 23, 39, 60):
        assert scan(series[:n], pattern, 65, method)[0] == [
            s for s in full if s.confirmation_date < START + n * DAY
        ]


BUILTINS = {
    "double_bottom": [105, 96, 90, 95, 100, 95, 90, 97, 102],
    "double_top": [95, 104, 110, 105, 100, 105, 110, 103, 98],
    "head_shoulders": [95, 105, 100, 115, 100, 105, 98],
    "inverse_head_shoulders": [105, 95, 100, 85, 100, 95, 102],
}


@pytest.mark.parametrize("rule,values", BUILTINS.items())
def test_t28_t29_rules(rule, values):
    proof = confirm(rule, values, START)
    assert proof and proof.neckline[-1].price == 100
    assert len(proof.pivots) == (3 if rule.startswith("double") else 5)
    assert confirm(rule, values[:-1] + [100], START) is None
    assert confirm(rule, values + [values[-1]], START) is None


def test_t28_t29_edges():
    assert confirm("double_bottom", [110, 90, 100, 91, 103], START)
    assert not confirm("double_bottom", [110, 90, 100, 91.1, 103], START)
    assert not confirm("double_bottom", [110, 90, 90, 100, 91, 103], START)
    assert (
        confirm("head_shoulders", [95, 105, 100, 115, 101, 105, 101], START).neckline[-1].price
        == 102
    )
    assert (
        confirm("inverse_head_shoulders", [105, 95, 100, 85, 99, 95, 99], START).neckline[-1].price
        == 98
    )
    assert not confirm("head_shoulders", [95, 105, 100, 105, 100, 105, 98], START)
    assert not confirm("head_shoulders", [95, 105, 100, 115, 100, 108, 98], START)


def test_t14_raw_threshold_is_inclusive():
    pattern = shape()
    values = [100, 91, 80, 92, 100]
    series = parse([ohlc(START + i * DAY, p) for i, p in enumerate(values)], START, START + 4 * DAY)
    best = scan(series, pattern, 0, "mae")[0][0].score
    assert scan(series, pattern, best, "mae")[0]
    assert not scan(series, pattern, np.nextafter(best, 101), "mae")[0]


def test_t17_middle_returns():
    target = START + 11 * DAY
    events = [evaluate(signal(0, 4), {target: price}, target, 7, 0) for price in (110, 80, 90)]
    assert aggregate(events[:2], ["bullish"])[0].bullish.median_return_pct == -5
    assert aggregate(events, ["bullish"])[0].bullish.median_return_pct == -10


@pytest.mark.parametrize("method", ["dtw", "mae"])
@pytest.mark.parametrize("rule,values", BUILTINS.items())
def test_t27_t30_builtin_prefix(method, rule, values):
    end = START + (len(values) - 1) * DAY
    series = parse(
        [ohlc(START + i * DAY, p) for i, p in enumerate([*values, 10000, 3, 30])],
        START,
        end + 3 * DAY,
    )
    pattern = shape(
        type="builtin",
        rule_type=rule,
        duration_days=len(values) - 1,
        points=[{"t": i, "p": p} for i, p in enumerate(values)],
        direction="bullish" if rule in ("double_bottom", "inverse_head_shoulders") else "bearish",
        source_start=None,
        source_end=None,
    )
    prefix = scan(series[:-3], pattern, 85, method)[0]
    full = scan(series, pattern, 85, method)[0]
    assert prefix and prefix == [e for e in full if e.confirmation_date <= end]
