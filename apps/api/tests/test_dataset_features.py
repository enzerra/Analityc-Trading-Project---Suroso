from datetime import date, datetime, timedelta

import pytest

from dataset.sources import DAY, Candle, midnight


def market(count, start=date(2023, 1, 1), step=DAY, flat=False):
    return [
        Candle(midnight(start) + i * step, p, p + 1, p - 1, p, 10)
        for i in range(count)
        for p in [100 if flat else 100 + i]
    ]


def test_ema_wilder_and_volume_ignore_future_prices():
    from dataset.features import examples

    series = market(90)
    x, y = next(examples(series, DAY, 0))
    assert x["close_at"] == "2023-02-04T00:00:00Z"
    assert x["rsi14"] == 100
    assert x["atr14_pct"] == pytest.approx(200 / 133)
    assert x["macd_pct"] == pytest.approx(700 / 133)
    assert x["histogram_pct"] == pytest.approx(0)
    assert x["volume_ratio"] == 1
    assert x["regime"] == "up"
    assert y["return_7d"] == pytest.approx(700 / 133)
    assert y["direction_30d"] == "up"
    assert all("direction" not in key and not key.startswith("return_") for key in x)
    assert [f for f, _ in examples(series[:65], DAY, 0)] == [
        f for f, _ in examples(series, DAY, 0)
    ][:32]


def test_volume_lag_and_zero_denominators():
    from dataclasses import replace

    from dataset.features import examples

    series = market(65, flat=True)
    series[31] = replace(series[31], volume=30)
    series[32] = replace(series[32], volume=1000)
    series[33] = replace(series[33], volume=None)
    items = list(examples(series, DAY, 2))
    x, y = items[0]
    assert x["rsi14"] == 50 and x["regime"] == "sideways"
    assert x["volume_ratio"] == 3 and items[2][0]["volume_ratio"] is None
    assert y["direction_14d"] == "flat"
    assert len(list(examples(series[:33], DAY, 0))) == 0


@pytest.mark.parametrize("step", [3600, 14400, DAY])
def test_horizons_are_calendar_days_and_cannot_jump_over_a_gap(step):
    from dataset.features import examples

    n = DAY // step
    series = market(50 + 30 * n, step=step)
    _, full = next(examples(series, step, 0))
    assert full["return_14d"] == pytest.approx(1400 * n / 133)
    del series[33 + 8 * n]
    data = list(examples(series, step, 0))
    _, broken = data[0]
    assert broken["direction_7d"] == "up"
    assert broken["direction_14d"] is None and broken["status_14d"] == "gap"
    first_after_gap = datetime(2023, 1, 9) + timedelta(seconds=68 * step)
    assert data[8 * n][0]["close_at"] == first_after_gap.strftime("%Y-%m-%dT%H:%M:%SZ")
    assert len(data) == len(series) - 66


def test_split_blocks_purge_future_target_at_boundary():
    from dataset.features import examples

    items = list(examples(market(95, date(2023, 11, 20)), DAY, 0))
    x, y = items[0]
    assert x["block"] == "train" and y["direction_7d"] == "up"
    assert y["direction_14d"] is None and y["status_14d"] == "boundary"
    assert items[1][1]["status_7d"] == "boundary"
    assert items[-1][1]["status_7d"] == "pending"
    assert items[-1][0]["block"] == "2024"
