"""Package local OHLC with locked labels. No candles after the review date."""

import json
from pathlib import Path

from .fit import load_csv
from .inputs import DAY, LOCAL, OUT, archive, day


def cards():
    rows = archive("coinbase_SOL_USD_1d")
    ix = {day(c.time): i for i, c in enumerate(rows)}
    labels = json.loads((OUT / "blind/ai.json").read_bytes())["labels"]
    gold = {(r["day"], r["pattern"]): r for r in labels}
    result = []
    for item in load_csv(LOCAL / "decisions.csv"):
        if item["panel"] != "SOL-38" or item["label"] == "-1":
            continue
        match = gold[item["date"], item["rule"]]
        if item["label"] == item["baseline"] == item["candidate"] == "0":
            continue
        i = ix[item["date"]]
        bars = rows[i - 37 : i + 1]
        if len(bars) != 38 or bars[-1].time - bars[0].time != 37 * DAY:
            raise ValueError("Non-contiguous chart")
        result.append(
            item
            | {
                "label_note": match["reason"],
                "label_anchors": match["pivots"],
                "number": match["id"],
                "bars": [[day(c.time), c.open, c.high, c.low, c.close] for c in bars],
            }
        )
    return sorted(result, key=lambda r: (r["number"], r["rule"]))


if __name__ == "__main__":
    html = Path(__file__).with_suffix(".html").read_text(encoding="utf8")
    data = json.dumps(cards(), ensure_ascii=False, allow_nan=False).replace("<", r"\u003c")
    (LOCAL / "Bandingkan-SOL.html").write_text(html.replace("__PAYLOAD__", data), encoding="utf8")
