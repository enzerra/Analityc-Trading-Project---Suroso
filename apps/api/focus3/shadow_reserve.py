"""Additional unreviewed early SOL/USD dates for the wick confirmation check."""

from recognition316.inputs import DAY, day

from .packet import item, prepare, shuffle
from .retest_panel import histories
from .shadow_panel import reviewed_days
from .shadow_panel import sample as first


def sample():
    used = reviewed_days() | {r["day"] for r in first()}
    rows = histories()["coingecko"]
    return shuffle(
        [
            item(rows[i - 37 : i + 1], "coingecko", "unreviewed_zones")
            for i, c in enumerate(rows[37:], 37)
            if day(c.time) not in used
            and c.time - rows[i - 37].time == 37 * DAY
            and all(x.volume and x.volume > 0 for x in rows[i - 37 : i + 1])
        ],
        1612,
    )


if __name__ == "__main__":
    prepare(sample(), "shadow-zones-reserve", "shadow-zones-reserve")
