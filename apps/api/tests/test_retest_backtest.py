from dataclasses import replace
from datetime import date, timedelta

from dataset.sources import DAY, Candle, midnight
from focus3.retest_direction import Setup
from focus3.retest_tight import NAME
from scripts.retest_backtest import events_by_date, replay, summarize


def fixture():
    start = midnight(date(2024, 12, 1))
    bars = [Candle(start + i * DAY, 100, 101, 99, 100, None) for i in range(38)]
    for i in (16, 26):
        bars[i] = replace(bars[i], high=105)
    bars[36] = replace(bars[36], high=107, close=106)
    bars[37] = replace(bars[37], open=106, high=107, low=104.8, close=106)
    return bars


def test_replay_only_complete_windows_and_no_future_in_detector():
    rows = fixture()
    t = rows[-1].time
    d = date(2025, 1, 7)
    assert replay(rows, t + DAY - 1) == (set(), {})
    assert replay(rows[1:], t + DAY) == (set(), {})
    assert replay(rows[:1] + rows[2:] + [replace(rows[-1], time=t + DAY)], t + 2 * DAY) == (
        set(),
        {},
    )
    eligible, signals = replay(rows, t + DAY)
    assert eligible == set(signals) == {d}
    assert signals[d].breakout == date(2025, 1, 6)
    for close in (5, 900):
        extra = Candle(t + DAY, close, close, close, close, None)
        assert replay(rows + [extra], t + 2 * DAY)[1][d] == signals[d]


def test_future_close_is_taken_at_exact_calendar_horizon():
    d = date(2025, 1, 7)
    x = timedelta(days=1)
    setup = Setup(d - 20 * x, d - 6 * x, d - x, 98, 99)
    prices = {d: 100, d + 7 * x: 100, d + 15 * x: 150, d + 30 * x: 90}
    (r,) = events_by_date(prices, {NAME: {d: setup}})
    assert r["correct_7"] == 0 and r["change_7_pct"] == 0
    assert r["correct_14"] is r["change_14_pct"] is None
    assert r["correct_30"] == 0 and round(r["change_30_pct"]) == -10


def test_targets_outside_period_excluded_and_eligible_days_are_matched():
    rows = fixture()
    t = rows[-1].time
    rows.extend(Candle(t + i * DAY, 107, 108, 107, 108, None) for i in range(1, 8))
    stats, logs = summarize("test", rows)
    short, medium, long = [r for r in stats if r["period"] == "history"]
    assert short["baseline_days"] == short["evaluated"] == short["correct"] == 1
    assert medium["evaluated"] == long["evaluated"] == 0
    assert medium["accuracy_pct"] is None and long["unresolved"] == 1
    assert logs[0]["date"] == date(2025, 1, 7)
