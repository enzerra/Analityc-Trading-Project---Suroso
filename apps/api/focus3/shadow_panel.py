"""Daily SOL/USD testing dates not yet scored for the two reversal rules."""

import json

from dataset.sources import Candle
from recognition316.inputs import DAY, NOW, day, validate

from .packet import LOCAL3, OUT, item, load_csv, prepare, shuffle
from .shadow_zones import PRIVATE

SOURCES = {
    "crypto_com": LOCAL3 / "raw" / "crypto-com-solusd-raw.json",
    "binance_us": LOCAL3 / "raw" / "binance-us-solusd-daily.json",
}


def crypto_rows(payload):
    for r in payload:
        t = r["t"]
        if t % 1000:
            raise ValueError("Fractional Crypto.com timestamp")
        yield Candle(t // 1000, *(float(r[k]) for k in ("o", "h", "l", "c", "v")))


def binance_rows(payload):
    for t, o, h, l, c, v, end, *_ in payload:
        if t % (DAY * 1000):
            raise ValueError("Invalid Binance.US daily boundaries")
        if end - t != DAY * 1000 - 1:
            continue
        yield Candle(t // 1000, *map(float, (o, h, l, c, v)))


def histories():
    return {
        venue: validate(list(parse(json.loads(SOURCES[venue].read_bytes()))), DAY, NOW)
        for venue, parse in (("crypto_com", crypto_rows), ("binance_us", binance_rows))
    }


def reviewed_days():
    panels = [OUT.parent / "stage1/decisions.csv", PRIVATE / "decisions.csv"]
    panels.extend(
        OUT / f"{p}decisions.csv" for p in ("", "replication-", "last-", "transfer-", "stamp-")
    )
    return {
        r["day"]
        for p in panels
        for r in load_csv(p)
        if r["rule"] in ("support_bounce", "resistance_rejection")
    }


def sample():
    used = reviewed_days()
    samples = []
    for venue, rows in histories().items():
        for i, c in enumerate(rows[37:], 37):
            end = day(c.time)
            window = rows[i - 37 : i + 1]
            if (
                end in used
                or c.time - window[0].time != 37 * DAY
                or not all(v.volume and v.volume > 0 for v in window)
            ):
                continue
            samples.append(item(window, venue, "unreviewed_zones"))
            used.add(end)
    return shuffle(samples, 1518)


if __name__ == "__main__":
    prepare(sample(), "shadow-zones-new", "shadow-zones-new")
