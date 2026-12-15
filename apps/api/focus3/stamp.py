"""Second venue, separate endpoints, same sampling criteria."""

import json
from random import Random

import httpx

from dataset.sources import Candle
from recognition316.inputs import DAY, NOW, day, validate

from .packet import LOCAL3, item, prepare, shuffle
from .transfer import proximity
from .transfer import sample as first

files = [LOCAL3 / "raw" / f"bitstamp{i}.json" for i in range(2)]


def history():
    result = []
    for file in reversed(files):
        block = json.loads(file.read_bytes())["data"]
        if block["pair"] != "SOL/USD":
            raise ValueError("Wrong pair")
        for r in block["ohlc"]:
            result.append(
                Candle(
                    int(r["timestamp"]),
                    *(float(r[k]) for k in ("open", "high", "low", "close", "volume")),
                )
            )
    return validate(result, DAY, NOW)


def sample():
    rows = history()
    seen = {r["day"] for r in first()}
    pool = {
        c.time: rows[i - 37 : i + 1]
        for i, c in enumerate(rows)
        if i >= 37
        and day(c.time) not in seen
        and c.time - rows[i - 37].time == 37 * DAY
        and all(x.volume > 0 for x in rows[i - 37 : i + 1])
    }
    data = []
    for kind in ("random", "return", "support"):
        chosen = (
            Random(755).sample(list(pool), 48)
            if kind == "random"
            else sorted(pool, key=lambda t: proximity(pool[t], kind), reverse=True)[:48]
        )
        data.extend(item(pool.pop(t), "bitstamp", kind) for t in chosen)
    return shuffle(data, 756)


if __name__ == "__main__":
    for i, file in enumerate(files):
        if not file.exists():
            end = NOW - 1000 * DAY * i - 1
            url = f"https://www.bitstamp.net/api/v2/ohlc/solusd/?step=86400&limit=1000&end={end}"
            file.write_bytes(httpx.get(url, timeout=30).raise_for_status().content)
    prepare(sample(), "stamp", "stamp")
