"""Independent retest-enriched replication packet. Rank raw prices without invoking any rule."""

from statistics import median

from .packet import DAY, checked, day, excluded, history, item, prepare, shuffle


def proximity(bars):
    d = bars[-1]
    unit = max(median(b.high - b.low for b in bars[:-1]), 1e-9)
    # Look for repeated earlier highs near the final low and a recent close above it.
    candidates = []
    for j in range(30, 37):
        highs = [b.high for b in bars[:j]]
        first = min(range(j), key=lambda i: abs(highs[i] - d.low))
        second = min(abs(v - d.low) for i, v in enumerate(highs) if abs(i - first) >= 3)
        price_gap = abs(highs[first] - d.low) + second
        room = min(bars[j].close - d.low, 0.5 * unit) + min(d.close - d.low, 0.45 * unit)
        crossed = max(b.close for b in bars[max(0, j - 8) : j]) - d.low
        prior = min((b.low for b in bars[j + 1 : -1]), default=d.low + unit)
        candidates.append((room - price_gap - max(0, crossed) - max(0, d.low - prior)) / unit)
    return max(candidates)


def extra():
    blocked = excluded() | {r["day"] for r in checked()}
    rows = history()
    result = []
    for fold, lo, hi, n in (
        ("retune", "2021", "2025", 100),
        ("challenge", "2025", "2026-10-25", 80),
    ):
        pool = [
            i
            for i, b in enumerate(rows)
            if i >= 37
            and b.time - rows[i - 37].time == 37 * DAY
            and day(rows[i - 37].time) >= lo
            and day(b.time) < hi
            and day(b.time) not in blocked
        ]
        for i in sorted(pool, key=lambda j: proximity(rows[j - 37 : j + 1]), reverse=True)[:n]:
            result.append(item(rows[i - 37 : i + 1], fold, "proximity"))
    return shuffle(result, 630)


if __name__ == "__main__":
    prepare(extra(), "extra", "extra")
