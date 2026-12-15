"""Price-only transfer samples for Support Bounce on Gemini and Kraken."""

from random import Random
from statistics import median

from recognition316.inputs import DAY, day

from .packet import item, prepare, shuffle
from .retest_enrichment import gemini
from .retest_panel import kraken
from .retest_panel import sample as original_shadow
from .shadow_panel import sample as first_shadow
from .shadow_reserve import sample as reserve_shadow


def proximity(bars):
    d = bars[-1]
    u = max(median(c.high - c.low for c in bars[:-1]), 1e-10)
    lows = [c.low for c in bars[:-1]]
    floor = [
        l
        for i, l in enumerate(lows[1:-1], 1)
        if l <= lows[i - 1] and l < lows[i + 1] and d.close > l
    ]
    delta = min((abs(d.low - l) for l in floor), default=4 * u)
    return (min(d.close - d.low, u) + 0.5 * min(min(d.open, d.close) - d.low, u) - 2 * delta) / u


def sample(venue):
    used = {r["day"] for r in [*original_shadow(), *first_shadow(), *reserve_shadow()]}
    if venue == "gemini":
        bars = gemini()
        seed, random_n, near_n = 602, 36, 60
    elif venue == "kraken":
        used.update(r["day"] for r in sample("gemini"))
        bars = kraken()
        seed, random_n, near_n = 620, 24, 48
    else:
        raise ValueError("Unknown support panel")
    pool = {
        c.time: bars[i - 37 : i + 1]
        for i, c in enumerate(bars[37:], 37)
        if day(c.time) not in used
        and c.time - bars[i - 37].time == 37 * DAY
        and all(x.volume and x.volume > 0 for x in bars[i - 37 : i + 1])
    }
    random = Random(seed).sample(list(pool), random_n)
    data = [item(pool.pop(t), venue, "random") for t in random]
    near = sorted(pool, key=lambda t: proximity(pool[t]), reverse=True)[:near_n]
    if len(near) != near_n:
        raise ValueError("Missing transfer candidates")
    data.extend(item(pool[t], venue, "near_floor") for t in near)
    return shuffle(data, seed + 1)


if __name__ == "__main__":
    for venue in ("gemini", "kraken"):
        name = f"support-{venue}"
        prepare(sample(venue), name, name)
