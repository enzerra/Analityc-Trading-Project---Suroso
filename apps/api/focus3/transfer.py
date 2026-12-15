"""Closed Bitfinex SOL/USD days. Sampling never calls any detector."""

import json
from random import Random
from statistics import median

import httpx

from dataset.sources import Candle
from recognition316.inputs import DAY, NOW, validate

from .packet import LOCAL3, item, prepare, shuffle

cache = LOCAL3 / "raw" / "bitfinex.json"
URL = (
    f"https://api-pub.bitfinex.com/v2/candles/trade:1D:tSOLUSD/hist?limit=5000&end={NOW * 1000 - 1}"
)


def read(raw):
    rows = []
    for t, o, c, h, l, v in reversed(raw):
        if t % 1000:
            raise ValueError("fractional second")
        rows.append(Candle(t // 1000, o, h, l, c, v))
    return validate(rows, DAY, NOW)


def proximity(b, kind):
    d = b[-1]
    u = max(median(x.high - x.low for x in b[:-1]), 1e-10)
    wick = (min(d.open, d.close) - d.low) / u
    if kind == "support":
        floor = min(x.low for x in b[4:36])
        return min(wick, 1) - abs(d.low - floor) / u
    best = -100
    for j in range(30, 37):
        for width in (10, 20, 28):
            zone = b[j - width : j]
            peak = max(x.high for x in zone)
            i = next(i for i, x in enumerate(zone) if x.high == peak)
            second = max(x.high for k, x in enumerate(zone) if abs(k - i) >= 3)
            if b[j].close <= peak or d.close <= peak:
                continue
            gap = min((x.low - peak for x in b[j + 1 : -1]), default=u)
            best = max(
                best,
                (
                    min(b[j].close - peak, u) * 0.3
                    - abs(d.low - peak)
                    - (peak - second) * 0.5
                    + min(gap, 0)
                )
                / u
                + min(wick, 0.4),
            )
    return best


def sample():
    rows = read(json.loads(cache.read_bytes()))
    pool = {
        c.time: rows[i - 37 : i + 1]
        for i, c in enumerate(rows)
        if i >= 37
        and c.time - rows[i - 37].time == 37 * DAY
        and all(x.volume > 0 for x in rows[i - 37 : i + 1])
    }
    data = []
    for kind in ("random", "return", "support"):
        chosen = (
            Random(741).sample(list(pool), 80)
            if kind == "random"
            else sorted(pool, key=lambda t: proximity(pool[t], kind), reverse=True)[:80]
        )
        data.extend(item(pool.pop(t), "bitfinex", kind) for t in chosen)
    return shuffle(data, 742)


if __name__ == "__main__":
    if not cache.exists():
        raw = httpx.get(URL, timeout=30).raise_for_status()
        read(raw.json())
        cache.parent.mkdir(exist_ok=True, parents=True)
        cache.write_bytes(raw.content)
    prepare(sample(), "transfer", "transfer")
