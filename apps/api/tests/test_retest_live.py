"""Offline regressions for the experimental 1D SOL/USD monitor."""

import json
from datetime import UTC, datetime, time

import httpx
import pytest

from app.market import Bar
from app.schemas import DAY
from focus3.retest_direction import CONTROL, STRICT, breakout, detect, new_high
from focus3.retest_report import FREEZE, START, period
from scripts.retest_live import MODELS, candles, quote, track


def stamp(d):
    return datetime.combine(d, time.min, UTC)


def bar(d, o=100, h=102, low=98, c=100):
    return Bar(date=d, close_at=stamp(d + DAY), open=o, high=h, low=low, close=c, price=c)


def sequence():
    bars = [bar(START + i * DAY) for i in range(48)]
    for i in (10, 20):
        bars[i] = bar(bars[i].date, 100, 110, 98, 100)
    bars[30] = bar(bars[30].date, 100, 115, 99, 114)
    for i in range(31, 37):
        bars[i] = bar(bars[i].date, 114, 118, 113, 115)
    bars[37] = bar(bars[37].date, 114, 117, 110, 116)
    return bars


def test_twenty_prior_closes_no_future_data():
    bars = sequence()
    past = bars[10:30]
    assert new_high(past, bars[30])
    assert not new_high(past[1:], bars[30])
    assert not new_high(bars[9:29], bars[30])
    past[0] = bar(past[0].date, 100, 116, 98, 115)
    assert not new_high(past, bars[30])
    assert new_high(past, bar(bars[30].date, 110, 117, 107, 115))


def test_flat_shelf_does_not_hide_the_real_retest_level():
    bars = sequence()
    setup = breakout(bars[:30], bars[30])
    assert (setup.first, setup.second) == (bars[10].date, bars[20].date)
    assert breakout([bar(b.date) for b in bars[:30]], bars[30]) is None


def test_trace_is_causal_and_stable_on_replay():
    bars = sequence()
    d = bars[37].date
    _, short = detect(bars[:38])
    changed = bars[:38] + [bar(b.date, 180, 201, 155, 200) for b in bars[38:]]
    days, versions = detect(changed)
    assert d in days
    for k in MODELS:
        assert versions[k][d] == short[k][d]
        assert versions[k][d].breakout == bars[30].date
    assert versions[STRICT].items() <= versions[CONTROL].items()


@pytest.mark.parametrize("reason", ["earlier", "sweep", "gap", "expired"])
def test_no_second_chance_or_gap(reason):
    bars = sequence()
    d = bars[37].date
    if reason == "earlier":
        bars[32] = bar(bars[32].date, 114, 117, 110, 109)
    if reason == "sweep":
        bars[37] = bar(d, 114, 117, 90, 116)
    if reason == "gap":
        del bars[34]
    if reason == "expired":
        bars[37] = bar(d, 114, 118, 113, 115)
        d += DAY
        bars[38] = bar(d, 114, 117, 110, 116)
    _, versions = detect(bars)
    assert all(d not in found for found in versions.values())


def test_repeated_dates_rejected():
    bars = sequence()
    with pytest.raises(ValueError):
        detect(bars + bars[-1:])


def test_cutoff_excludes_future_and_missing_target_ties_are_wrong():
    d = START
    prices = {d: 1, d + DAY: 2, d + 7 * DAY: 1, d + 8 * DAY: 4}
    dates = {d, d + DAY, d + 7 * DAY}
    result = list(period("evaluation", d, d + 7 * DAY, prices, dates, {CONTROL: dates, STRICT: {}}))
    first, empty = result[:2]
    assert (first["correct"], first["evaluated"], first["unresolved"]) == (0, 1, 2)
    assert first["baseline_days"] == 1 and first["accuracy_pct"] == 0
    assert empty["accuracy_pct"] is None and empty["difference_pp"] is None
    assert result[2]["evaluated"] == 0
    assert result[2]["baseline_pct"] is None


def test_no_current_candle_or_duplicate_probe(tmp_path):
    def raw(d):
        return [int(stamp(d + DAY).timestamp()) * 1000, 10, 11, 9, 10]

    def feed(*args):
        return [raw(START), raw(START + DAY), raw(START + 2 * DAY)]

    result = candles(tmp_path, START + 2 * DAY, feed)
    assert [b.date for b in result] == [START, START + DAY]
    assert candles(tmp_path, START + 2 * DAY, lambda *_: pytest.fail("cache miss")) == result
    with pytest.raises(ValueError, match="belum tersedia"):
        candles(tmp_path, START + 3 * DAY, lambda *_: [])
    assert len(list(tmp_path.glob("*.json"))) == 1
    assert len(candles(tmp_path, START + 3 * DAY, feed)) == 3


def test_forward_only_first_observation_no_backfill(tmp_path):
    d = FREEZE + DAY
    hits = {k: {d} for k in MODELS}
    signals = {k: set() for k in MODELS}
    first = bar(d)
    assert not track(tmp_path, [first], {d}, hits, stamp(d + 2 * DAY), "v1", record=True)
    rows = track(tmp_path, [first], {d}, hits, stamp(d + DAY), "v1", record=True)
    assert rows[0]["unresolved"] == 1
    track(tmp_path, [first], {d}, signals, stamp(d + DAY), "v1", record=True)
    last = bar(d + 7 * DAY, 100, 110, 99, 108)
    scored = track(
        tmp_path, [first, last], {d, last.date}, signals, stamp(last.date + DAY), "v1", record=False
    )
    assert scored[0]["correct"] == scored[0]["baseline_days"] == 1
    assert len(list((tmp_path / "forward").glob("*.json"))) == 1
    with pytest.raises(ValueError, match="tidak cocok"):
        track(tmp_path, [first, last], {d}, hits, stamp(last.date + DAY), "v2", record=False)


def test_spot_never_sends_a_key_and_rejects_stale_price():
    def get(url, **kwargs):
        assert "headers" not in kwargs and "key" not in str(kwargs["params"])
        data = {"solana": {"usd": 155.5, "last_updated_at": when}}
        return httpx.Response(200, content=json.dumps(data), request=httpx.Request("GET", url))

    when = int(datetime.now(UTC).timestamp())
    assert "155.5000" in quote(get)
    when -= 600
    with pytest.raises(ValueError, match="kedaluwarsa"):
        quote(get)
