"""Second locked evaluation. Use every remaining eligible day, by source."""

from .packet import (
    DAY,
    OUT,
    ROOT,
    archive,
    day,
    excluded,
    history,
    item,
    load_csv,
    prepare,
    shuffle,
)


def sample():
    seen = excluded() | {r["day"] for r in load_csv(OUT / "decisions.csv")}
    seen.update(
        r["date"]
        for r in load_csv(ROOT / "research/recognition316/reversals.csv")
        if r["panel"] == "T41"
    )
    result = []
    for vendor, rows, lower, upper in [
        ("coinbase", history(), "2025", "2027"),
        ("coingecko", archive("coingecko_SOL_USD_1d"), "2020", "2021-06-18"),
    ]:
        for i, c in enumerate(rows):
            if i < 37 or not lower <= day(c.time) < upper or day(c.time) in seen:
                continue
            window = rows[i - 37 : i + 1]
            if c.time - window[0].time != 37 * DAY or not all(
                v.volume and v.volume > 0 for v in window
            ):
                continue
            result.append(item(window, vendor, "remaining"))
    return shuffle(result, 631)


if __name__ == "__main__":
    prepare(sample(), "replication", "replication")
