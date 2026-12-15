"""Blind comparison on Gemini daily SOL/USD candles."""

from datetime import date, timedelta
from random import Random
from statistics import median

from recognition316.inputs import DAY, day

from .packet import LOCAL3, item, load_csv, prepare, shuffle
from .retest_enrichment import gemini
from .retest_panel import sample as old_shadow
from .shadow_panel import sample as first
from .shadow_reserve import sample as reserve
from .shadow_zones import PRIVATE


def excluded():
    # Keep the latest shadow panels and their confirmed formations away from the transfer sample.
    rows = old_shadow() + first() + reserve()
    used = {r["day"] for r in rows}
    files = [
        PRIVATE / "decisions.csv",
        LOCAL3 / "shadow-zones-new" / "wick-decisions.csv",
        LOCAL3 / "shadow-zones-reserve" / "wick-decisions.csv",
    ]
    for p in files:
        for r in load_csv(p):
            if r["rule"] == "resistance_rejection" and (
                r["label"] == "1" or r["new_outcome"] == "FP"
            ):
                d = date.fromisoformat(r["day"])
                used.update((d + timedelta(days=i)).isoformat() for i in range(-3, 4))
    return used


def proximity(b):
    d = b[-1]
    unit = max(median(c.high - c.low for c in b[:-1]), 1e-10)
    highs = [c.high for c in b[:-1]]
    peaks = [
        x
        for i, x in enumerate(highs[1:-1], 1)
        if x >= highs[i - 1] and x > highs[i + 1] and d.close < x
    ]
    distance = min((abs(d.high - x) for x in peaks), default=4 * unit)
    wick = d.high - max(d.open, d.close)
    return (min(wick, unit) - distance) / unit


def sample():
    used = excluded()
    rows = gemini()
    pool = {
        c.time: rows[i - 37 : i + 1]
        for i, c in enumerate(rows[37:], 37)
        if day(c.time) not in used
        and c.time - rows[i - 37].time == 37 * DAY
        and all(x.volume > 0 for x in rows[i - 37 : i + 1])
    }
    random = Random(2203).sample(list(pool), 32)
    data = [item(pool.pop(t), "gemini", "random") for t in random]
    chosen = sorted(pool, key=lambda t: proximity(pool[t]), reverse=True)[:64]
    data.extend(item(pool[t], "gemini", "near_peak") for t in chosen)
    return shuffle(data, 2209)


if __name__ == "__main__":
    prepare(sample(), "resistance-gemini", "resistance-gemini")
