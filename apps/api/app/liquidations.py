"""Isolated SOLUSDT perp estimates. Never used as spot market or backtest inputs."""

from math import ceil, isfinite
from threading import Lock
from time import time

import httpx
from fastapi import Request

from app.errors import ApiError
from app.session import Owner

STEP = 300_000
SYMBOL = "SOLUSDT"
COUNT = 288


def now_ms():
    return int(time() * 1000)


def align(quotes, interest, now):
    """Join closed [t,t+5m) candles with OI(t+5m) minus OI(t), in SOL."""
    oi = {}
    for row in interest:
        stamp, amount = int(row["timestamp"]), float(row["sumOpenInterest"])
        if row["symbol"] != SYMBOL or stamp % STEP or stamp in oi or not 0 < amount < 1e16:
            raise ValueError("Invalid open interest")
        oi[stamp] = amount

    prices = {}
    for row in quotes:
        t = int(row[0])
        if t + STEP > now:
            continue
        o, h, low, c = map(float, row[1:5])
        if (
            t % STEP
            or t in prices
            or int(row[6]) != t + STEP - 1
            or not all(isfinite(v) and 0 < v < 1e12 for v in (o, h, low, c))
            or not low <= min(o, c) <= max(o, c) <= h
        ):
            raise ValueError("Invalid futures candle")
        prices[t] = [o, h, low, c]

    end = min(max(oi), max(prices) + STEP)
    if not 0 <= now - end < 2 * STEP:
        raise ValueError("Outdated futures data")
    bars = []
    for t in range(end - COUNT * STEP, end, STEP):
        if t not in prices or t not in oi or t + STEP not in oi:
            raise ValueError("Missing futures interval")
        bars.append([t, *prices[t], oi[t + STEP] - oi[t]])
    return bars


def estimate(bars):
    """Window-relative Model A approximation with explicit local weights."""
    positive = sorted((i for i, bar in enumerate(bars) if bar[5] > 0), key=lambda i: -bars[i][5])
    bands = []
    for i in positive[: ceil(len(positive) / 5)]:
        _, _, high, low, close, increase = bars[i]
        entry = (high + low + close) / 3
        for leverage in (25, 50, 100):
            distance = 1 / leverage - 0.005
            for side, multiplier in (("short", 1), ("long", -1)):
                price = round(entry * (1 + multiplier * distance), 8)
                # Only subsequent candles can clear a level estimated at this close.
                end = next(
                    (
                        j
                        for j in range(i + 1, len(bars))
                        if (bars[j][2] >= price if side == "short" else bars[j][3] <= price)
                    ),
                    None,
                )
                bands.append(
                    {
                        "start": i,
                        "end": end,
                        "price": price,
                        "side": side,
                        "leverage": leverage,
                        "weight": increase * leverage,
                    }
                )
    return bands


class FuturesFeed:
    def __init__(self):
        self.lock = Lock()
        self.latest = None
        self.next_check = 0
        self.failed = False

    def fetch(self):
        with httpx.Client(base_url="https://fapi.binance.com", timeout=6) as client:
            params = {"symbol": SYMBOL, "limit": COUNT + 4}
            quotes = client.get("/fapi/v1/klines", params={**params, "interval": "5m"})
            quotes.raise_for_status()
            history = client.get(
                "/futures/data/openInterestHist", params={**params, "period": "5m"}
            )
            history.raise_for_status()
            return quotes.json(), history.json()

    def read(self):
        with self.lock:
            if now_ms() >= self.next_check:
                try:
                    bars = align(*self.fetch(), now_ms())
                    end = bars[-1][0] + STEP
                    self.latest = {
                        "exchange": "Binance",
                        "symbol": SYMBOL,
                        "interval": "5m",
                        "as_of": end,
                        "bars": bars,
                        "bands": estimate(bars),
                    }
                    self.failed = False
                    self.next_check = max(now_ms() + 30_000, end + STEP + 10_000)
                except (
                    httpx.HTTPError,
                    ValueError,
                    KeyError,
                    IndexError,
                    TypeError,
                    OverflowError,
                ):
                    self.failed = True
                    self.next_check = now_ms() + 60_000
            if not self.latest or now_ms() - self.latest["as_of"] > 3 * STEP:
                raise ApiError(503, "FUTURES_UNAVAILABLE", "SOLUSDT futures data unavailable.")
            return {
                **self.latest,
                "stale": self.failed or now_ms() - self.latest["as_of"] >= 2 * STEP,
            }


def liquidation_heatmap(request: Request, owner: Owner):
    return request.app.state.futures.read()
