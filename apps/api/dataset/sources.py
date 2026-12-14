"""Download once into the private cache. No requests during build or training."""

import json
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from math import isfinite
from time import sleep

import httpx

from app.config import ROOT, Settings

CACHE = ROOT / ".local" / "v4-input"
START = date(2020, 4, 10)
STOP = date(2026, 12, 1)  # exclusive UTC
SOL_HOURLY = date(2021, 6, 1)
DAY = 86400
SUPPORT = ("BTC", "ETH", "LTC", "BCH", "LINK", "ADA", "DOGE", "AVAX", "DOT", "XLM")
CHART = f"sol-usd-chart-{START}_{STOP}.json"
COINBASE = "https://api.exchange.coinbase.com/products"
GECKO = "https://pro-api.coingecko.com/api/v3/coins/solana/market_chart/range"


@dataclass(frozen=True, slots=True)
class Candle:
    time: int  # UTC start, seconds
    open: float
    high: float
    low: float
    close: float
    volume: float | None


def midnight(d):
    return int(datetime.combine(d, time.min, UTC).timestamp())


def numeric(x):
    return type(x) in (int, float) and isfinite(x)


def volume_index(rows):
    by_close = {}
    for stamp, value in rows:
        if type(stamp) is not int or stamp % (DAY * 1000) or stamp in by_close:
            raise ValueError("Invalid or duplicate volume timestamp")
        if not numeric(value) or value < 0:
            raise ValueError("Invalid reported volume")
        by_close[stamp] = value
    return by_close


def daily(bars, volumes):
    return [
        Candle(
            midnight(b.date),
            b.open,
            b.high,
            b.low,
            b.close,
            volumes.get(int(b.close_at.timestamp()) * 1000),
        )
        for b in bars
    ]


def coinbase(rows, seconds):
    candles = []
    previous = None
    for stamp, low, high, op, close, volume in rows:
        if (
            type(stamp) is not int
            or stamp % seconds
            or (previous is not None and stamp <= previous)
        ):
            raise ValueError("Off-grid, duplicate or unordered Coinbase time")
        previous = stamp
        if not all(numeric(x) for x in (op, high, low, close, volume)) or volume < 0:
            raise ValueError("Invalid candle values")
        # Zero-volume buckets can contain a carried price or placeholder zeros.
        if volume == 0:
            continue
        if not 0 < low <= min(op, close) <= max(op, close) <= high:
            raise ValueError(f"Invalid Coinbase OHLC at {stamp}")
        candles.append(Candle(stamp, op, high, low, close, volume))
    return candles


def aggregate_hours(candles, n):
    out = []
    for i, first in enumerate(candles):
        if first.time % (3600 * n):
            continue
        group = candles[i : i + n]
        if len(group) != n or any(c.time != first.time + j * 3600 for j, c in enumerate(group)):
            continue
        out.append(
            Candle(
                first.time,
                first.open,
                max(c.high for c in group),
                min(c.low for c in group),
                group[-1].close,
                sum(c.volume for c in group),
            )
        )
    return out


def get_page(client, symbol, params):
    for attempt in range(4):
        sleep(0.25 * 2**attempt)
        try:
            response = client.get(f"{COINBASE}/{symbol}-USD/candles", params=params)
        except httpx.TransportError:
            if attempt == 3:
                raise
            continue
        if (response.status_code == 429 or response.status_code >= 500) and attempt < 3:
            sleep(2**attempt)
            continue
        return response.raise_for_status().json()


def download(client, cache, symbol, seconds, start, stop):
    folder = cache / f"{symbol}-USD-{seconds}"
    if client is not None:
        folder.mkdir(exist_ok=True, parents=True)
    records = []
    for low in range(midnight(start), midnight(stop), 300 * seconds):
        high = min(low + 300 * seconds, midnight(stop))
        file = folder / f"{low}-{high}.json"
        new = not file.exists()
        if new:
            if client is None:
                raise FileNotFoundError(file)
            rows = get_page(
                client, symbol, {"start": low, "end": high - seconds, "granularity": seconds}
            )
        else:
            rows = json.loads(file.read_bytes())
        if not isinstance(rows, list):
            raise TypeError(f"Invalid candles in {file.name}")
        section = sorted(r for r in rows if low <= r[0] < high)
        coinbase(section, seconds)
        records.extend(section)
        if new:
            with file.open("x", encoding="utf-8", newline="") as f:
                json.dump(section, f, separators=(",", ":"), allow_nan=False)
    return records


def fetch():
    CACHE.mkdir(exist_ok=True, parents=True)
    path = CACHE / CHART
    if not path.exists():
        secret = Settings().coingecko_api_key
        if not secret:
            raise ValueError("COINGECKO_API_KEY required to fetch daily volumes")
        response = httpx.get(
            GECKO,
            params={"vs_currency": "usd", "from": str(START), "to": str(STOP), "interval": "daily"},
            headers={"x-cg-pro-api-key": secret.get_secret_value()},
            timeout=30,
        )
        volume_index(response.raise_for_status().json()["total_volumes"])
        with path.open("xb") as f:
            f.write(response.content)
    with httpx.Client(timeout=20) as client:
        for symbol, seconds, start in [
            ("SOL", 3600, SOL_HOURLY),
            *((s, DAY, START) for s in SUPPORT),
        ]:
            rows = download(client, CACHE, symbol, seconds, start, STOP)
            print(
                symbol,
                seconds,
                len(rows),
                "buckets",
                len(coinbase(rows, seconds)),
                "with trades",
                flush=True,
            )


if __name__ == "__main__":
    fetch()
