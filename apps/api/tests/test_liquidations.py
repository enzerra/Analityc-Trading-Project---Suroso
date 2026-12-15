import pytest

from app.errors import ApiError
from app.liquidations import FuturesFeed, align, estimate

STEP = 300_000
NOW = 1_800_000_000_000


def sample():
    quotes, interest = [], []
    for i in range(290):
        stamp = NOW - (289 - i) * STEP
        quotes.append([stamp, "100", "101", "99", "100", "0", stamp + STEP - 1])
        interest.append({"symbol": "SOLUSDT", "timestamp": stamp, "sumOpenInterest": str(i + 1)})
    return quotes, interest


def test_only_closed_contiguous_intervals_and_aligned_interest():
    quotes, interest = sample()
    quotes[-1][4] = "777"  # candle still in progress
    interest[-1]["sumOpenInterest"] = "330"
    bars = align(quotes, interest, NOW)
    assert len(bars) == 288
    assert bars[-1] == [NOW - STEP, 100, 101, 99, 100, 41]
    with pytest.raises(ValueError):
        align(quotes, interest[:-4], NOW)
    del interest[-8]
    with pytest.raises(ValueError):
        align(quotes, interest, NOW)


def test_bad_price_or_contract_rejected():
    quotes, interest = sample()
    quotes[-3][1] = "nan"
    with pytest.raises(ValueError):
        align(quotes, interest, NOW)
    quotes, interest = sample()
    interest[-3]["symbol"] = "BTCUSDT"
    with pytest.raises(ValueError):
        align(quotes, interest, NOW)


def test_only_largest_positive_jump_and_first_touch():
    candles = [[i * STEP, 100, 100, 100, 100, v] for i, v in enumerate([1, 2, 30, 4, 5, -80])]
    candles[4][2] = 101
    bands = estimate(candles)
    assert len(bands) == 6
    assert all(b["start"] == 2 for b in bands)
    longs = [b for b in bands if b["side"] == "long"]
    shorts = [b for b in bands if b["side"] == "short"]
    assert [b["price"] for b in shorts] == pytest.approx([103.5, 101.5, 100.5])
    assert [b["price"] for b in longs] == pytest.approx([96.5, 98.5, 99.5])
    assert [b["end"] for b in shorts] == [None, None, 4]
    assert all(b["end"] is None for b in longs)
    assert longs[2]["weight"] > longs[1]["weight"] > longs[0]["weight"]
    assert estimate([[0, 100, 100, 100, 100, 0]]) == []


def test_feed_caches_then_flags_and_expires_stale_data(monkeypatch):
    feed = FuturesFeed()
    clock = [NOW]
    monkeypatch.setattr("app.liquidations.now_ms", lambda: clock[0])
    monkeypatch.setattr(feed, "fetch", sample)
    assert not feed.read()["stale"]

    def fail():
        raise ValueError("outage")

    monkeypatch.setattr(feed, "fetch", fail)
    assert not feed.read()["stale"]
    clock[0] += 310_000
    assert feed.read()["stale"]
    clock[0] += 1_200_000
    with pytest.raises(ApiError):
        feed.read()
