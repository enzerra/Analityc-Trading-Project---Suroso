"""Exhaust the remaining eligible Coinbase endpoints without ranking or enrichment."""

from .packet import DAY, OUT, ROOT, day, excluded, history, item, load_csv, prepare, shuffle


def sample():
    seen = excluded() | {
        r["day"] for f in ("decisions.csv", "replication-decisions.csv") for r in load_csv(OUT / f)
    }
    seen.update(
        r["date"]
        for r in load_csv(ROOT / "research/recognition316/reversals.csv")
        if r["panel"] == "T41"
    )
    rows = history()
    return shuffle(
        [
            item(rows[i - 37 : i + 1], "final", "remaining")
            for i, c in enumerate(rows)
            if i >= 37 and c.time - rows[i - 37].time == 37 * DAY and day(c.time) not in seen
        ],
        632,
    )


if __name__ == "__main__":
    prepare(sample(), "last", "last")
