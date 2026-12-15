"""Reserve all previously unreviewed closed SOL/USD dates available across four venues."""

import json

import httpx

from dataset.sources import Candle
from recognition316.inputs import DAY, NOW, archive, day, validate

from . import stamp, transfer
from .packet import LOCAL3, OUT, excluded, history, item, load_csv, prepare, shuffle
from .retest_data import labels

cache = LOCAL3 / "raw" / "kraken-sol-daily.json"


def kraken():
    raw = json.loads(cache.read_bytes())
    if raw["error"]:
        raise ValueError("Kraken data error")
    rows = [
        Candle(t, float(o), float(h), float(l), float(c), float(v))
        for t, o, h, l, c, _, v, _ in raw["result"]["SOLUSD"]
    ]
    return validate(rows, DAY, NOW)


def histories():
    return {
        "kraken": kraken(),
        "bitfinex": transfer.read(json.loads(transfer.cache.read_bytes())),
        "bitstamp": stamp.history(),
        "coinbase": history(),
        "coingecko": archive("coingecko_SOL_USD_1d"),
    }


def seen_days():
    return (
        {r["day"] for r in labels()}
        | excluded()
        | {
            r["date"]
            for r in load_csv(OUT.parent / "recognition316/reversals.csv")
            if r["panel"] == "T41"
        }
    )


def sample():
    used = seen_days()
    result = []
    for venue, rows in histories().items():
        for i, c in enumerate(rows[37:], 37):
            end = day(c.time)
            if end in used:
                continue
            window = rows[i - 37 : i + 1]
            if c.time - window[0].time != 37 * DAY or not all(
                x.volume and x.volume > 0 for x in window
            ):
                continue
            result.append(item(window, venue, "unreviewed"))
            used.add(end)
    return shuffle(result, 1084)


if __name__ == "__main__":
    if not cache.exists():
        r = httpx.get(
            "https://api.kraken.com/0/public/OHLC",
            params={"pair": "SOLUSD", "interval": 1440},
            timeout=30,
        )
        cache.write_bytes(r.raise_for_status().content)
    prepare(sample(), "retest-unseen", "retest-unseen")
