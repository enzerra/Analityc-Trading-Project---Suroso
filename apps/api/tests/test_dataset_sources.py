from datetime import UTC, date, datetime, timedelta

import httpx
import pytest

from app.config import ROOT


def test_coinbase_chunks_have_no_overlap_and_ignore_preceding_candle(tmp_path):
    from dataset.sources import download

    calls = []
    start = date(2024, 1, 1)
    ts = int(datetime(2024, 1, 1, tzinfo=UTC).timestamp())

    def fixture(request):
        low = int(request.url.params["start"])
        high = int(request.url.params["end"])
        calls.append((low, high))
        assert "x-cg-pro-api-key" not in request.headers
        return httpx.Response(
            200, json=[[i, 9, 12, 10, 11, 100] for i in range(high, low - 3601, -3600)]
        )

    with httpx.Client(transport=httpx.MockTransport(fixture)) as c:
        for _ in range(2):
            rows = download(c, tmp_path, "SOL", 3600, start, start + timedelta(days=13))
            assert [r[0] for r in rows] == [ts + i * 3600 for i in range(312)]
    assert calls == [(ts, ts + 299 * 3600), (ts + 300 * 3600, ts + 311 * 3600)]


def test_coinbase_resampling_requires_four_real_consecutive_hours():
    from dataset.sources import aggregate_hours, coinbase

    raw = [[i * 3600, 90 - i, 110 + i, 100 + i, 101 + i, i + 1] for i in range(12)]
    raw[4][-1] = 0
    del raw[9]
    candles = coinbase(raw, 3600)
    assert len(candles) == 10
    four = aggregate_hours(candles, 4)
    assert len(four) == 1
    assert (
        four[0].time,
        four[0].open,
        four[0].high,
        four[0].low,
        four[0].close,
        four[0].volume,
    ) == (0, 100, 113, 87, 104, 10)


@pytest.mark.parametrize(
    "row",
    [
        [1, 9, 11, 10, 10, 1],
        [0, 9, 10, 11, 10, 1],
        [0, 9, 11, 10, 10, -2],
        [0, 9, 11, 10, float("inf"), 1],
        [0, 9, 11, 10, 10, True],
    ],
)
def test_bad_coinbase_candle_is_rejected(row):
    from dataset.sources import coinbase

    with pytest.raises(ValueError):
        coinbase([row], 3600)


def test_volume_aligns_to_close_time_no_forward_fill():
    from app.market import parse
    from dataset.sources import daily, volume_index

    ts = 1704153600000
    bars = parse(
        [[ts, 11, 15, 8, 10], [ts + 86400000, 10, 12, 7, 9]], date(2024, 1, 1), date(2024, 1, 2)
    )
    result = daily(bars, volume_index([[ts - 86400000, 1], [ts, 2], [ts + 172800000, 9]]))
    assert result[0].time == 1704067200
    assert [c.volume for c in result] == [2, None]
    with pytest.raises(ValueError):
        volume_index([[ts, 10], [ts, 12]])


def test_outputs_default_to_ignored_private_folder():
    from dataset.sources import CACHE

    assert CACHE.is_relative_to(ROOT / ".local")
