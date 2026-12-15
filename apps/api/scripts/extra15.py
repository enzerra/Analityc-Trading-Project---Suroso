"""Supplemental SOL-USD aggregate only. From apps/api run python -m scripts.extra15.

Yahoo's intraday history rolls off. Retain the immutable local JSON for replay.
The CCC feed is separate from Coinbase and its volume is unsuitable for trade sizing.
"""

import hashlib
import json
from urllib.request import Request, urlopen

from dataset.sources import Candle
from recognition316.inputs import LOCAL, NOW, iso, validate

PATH = LOCAL / "extra15" / "yahoo-SOL-USD-15m.json"
START = NOW - 59 * 86400
URL = (
    "https://query1.finance.yahoo.com/v8/finance/chart/SOL-USD"
    f"?period1={START}&period2={NOW}&interval=15m"
)


def parse(data):
    chart = json.loads(data)["chart"]
    if chart.get("error") or not chart.get("result"):
        raise ValueError("Yahoo did not return SOL-USD candles")
    result = chart["result"][0]
    meta = result["meta"]
    keys = "symbol", "currency", "dataGranularity", "exchangeName", "gmtoffset"
    if tuple(meta[k] for k in keys) != ("SOL-USD", "USD", "15m", "CCC", 0):
        raise ValueError("Unexpected source, instrument or resolution")
    quotes = result["indicators"]["quote"][0]
    cols = [quotes[k] for k in ("open", "high", "low", "close", "volume")]
    rows = []
    last = None
    for t, *values in zip(result["timestamp"], *cols, strict=True):
        if t < START or t + 900 > NOW:
            continue
        if t % 900 or (last is not None and t <= last):
            raise ValueError("Duplicate, unordered or off-grid timestamp")
        last = t
        if None not in values[:4]:
            rows.append(Candle(t, *values))
    if not rows:
        raise ValueError("Empty SOL-USD snapshot")
    return validate(rows, 900, NOW)


def load():
    raw = PATH.read_bytes()
    expected = json.loads(PATH.with_suffix(".meta.json").read_bytes())
    if hashlib.sha256(raw).hexdigest() != expected["sha256"] or expected["url"] != URL:
        raise ValueError("Changed SOL-USD snapshot")
    return parse(raw)


def main():
    if not PATH.exists():
        if PATH.with_suffix(".meta.json").exists():
            raise ValueError("Missing original 15m snapshot")
        with urlopen(
            Request(URL, headers={"User-Agent": "BackSketch/3.1.6 research"}), timeout=20
        ) as response:
            raw = response.read()
        rows = parse(raw)
        times = {c.time for c in rows}
        info = {
            "url": URL,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "start": iso(START),
            "end_exclusive": iso(NOW),
            "rows": len(rows),
            "missing": [iso(t) for t in range(START, NOW, 900) if t not in times],
            "zero_volume": sum(c.volume == 0 for c in rows),
        }
        PATH.parent.mkdir(exist_ok=True, parents=True)
        with PATH.open("xb") as output:
            output.write(raw)
        with PATH.with_suffix(".meta.json").open("x", encoding="utf-8") as output:
            json.dump(info, output, indent=2)
    print(len(load()), PATH.with_suffix(".meta.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
