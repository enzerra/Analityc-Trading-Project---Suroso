"""A third price-only Support Bounce transfer sample, using Bitstamp."""

from random import Random

from recognition316.inputs import DAY, day

from .packet import item, prepare, shuffle
from .retest_panel import sample as original_shadow
from .shadow_panel import sample as first_shadow
from .shadow_reserve import sample as reserve_shadow
from .stamp import history
from .support_panel import proximity
from .support_panel import sample as earlier


def sample():
    used = {
        r["day"]
        for r in [
            *original_shadow(),
            *first_shadow(),
            *reserve_shadow(),
            *earlier("gemini"),
            *earlier("kraken"),
        ]
    }
    bars = history()
    pool = {
        c.time: bars[i - 37 : i + 1]
        for i, c in enumerate(bars[37:], 37)
        if day(c.time) not in used
        and c.time - bars[i - 37].time == 37 * DAY
        and all(x.volume and x.volume > 0 for x in bars[i - 37 : i + 1])
    }
    dates = Random(641).sample(list(pool), 24)
    result = [item(pool.pop(t), "bitstamp", "random") for t in dates]
    dates = sorted(pool, key=lambda t: proximity(pool[t]), reverse=True)[:48]
    if len(dates) != 48:
        raise ValueError("Insufficient new chart windows")
    result.extend(item(pool[t], "bitstamp", "near_floor") for t in dates)
    return shuffle(result, 642)


if __name__ == "__main__":
    prepare(sample(), "support-bitstamp", "support-bitstamp")
