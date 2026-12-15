"""Export the five reviewed panels without detector outputs. Keep raw OHLC local."""

import json

from recognition316.metrics import save

from .packet import LOCAL3, OUT, load_csv

PREFIXES = ("", "replication-", "last-", "transfer-", "stamp-")
FIELDS = (
    "day",
    "fold",
    "stratum",
    "id",
    "reviewers",
    "label",
    "a",
    "b",
    "a_marks",
    "b_marks",
    "a_note",
    "b_note",
)


def labels():
    for prefix in PREFIXES:
        for r in load_csv(OUT / f"{prefix}decisions.csv"):
            if r["rule"] != "bullish_retest":
                continue
            venue = r["fold"] if r["fold"] in ("bitfinex", "bitstamp", "coingecko") else "coinbase"
            yield {"venue_day": venue + "_" + r["day"], "venue": venue, **{k: r[k] for k in FIELDS}}


def export():
    rows = list(labels())
    index = {r["venue_day"]: r for r in rows}
    if len(index) != len(rows):
        raise ValueError("Duplicate venue and date")
    bars = []
    for prefix in PREFIXES:
        for chart in json.loads((LOCAL3 / f"{prefix}visual.json").read_bytes()):
            d = chart["details"][-1]
            venue = d["fold"] if d["fold"] in ("bitfinex", "bitstamp", "coingecko") else "coinbase"
            key = venue + "_" + d["day"]
            r = index.pop(key)
            if int(r["label"]) != d["label"] or len(chart["bars"]) != 38:
                raise ValueError("Mismatched chart")
            bars.extend(
                {"venue_day": key, "bar": i, "open": o, "high": h, "low": l, "close": c}
                for i, (o, h, l, c) in enumerate(chart["bars"], 1)
            )
    if index:
        raise ValueError("Missing charts")
    save(OUT / "retest-labels.csv", rows)
    save(OUT / "retest-positive.csv", [r for r in rows if r["label"] == "1"])
    save(LOCAL3 / "retest-ohlc.csv", bars)
    print(len(rows), "labels", len(bars), "bars")


if __name__ == "__main__":
    export()
