"""Second blind transfer, using Kraken and excluding Gemini test dates."""

from random import Random

from recognition316.inputs import DAY, day

from .packet import item, prepare, shuffle
from .resistance_panel import excluded, proximity
from .resistance_panel import sample as first
from .retest_panel import kraken


def sample():
    used = excluded() | {r["day"] for r in first()}
    rows = kraken()
    pool = {
        c.time: rows[i - 37 : i + 1]
        for i, c in enumerate(rows[37:], 37)
        if day(c.time) not in used
        and c.time - rows[i - 37].time == 37 * DAY
        and all(x.volume > 0 for x in rows[i - 37 : i + 1])
    }
    random = Random(2240).sample(list(pool), 24)
    data = [item(pool.pop(t), "kraken", "random") for t in random]
    chosen = sorted(pool, key=lambda t: proximity(pool[t]), reverse=True)[:48]
    data.extend(item(pool[t], "kraken", "near_peak") for t in chosen)
    return shuffle(data, 2250)


if __name__ == "__main__":
    prepare(sample(), "resistance-kraken", "resistance-kraken")
