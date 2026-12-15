"""Additional development examples from Gemini and Kraken."""

import json
from itertools import combinations
from statistics import median

import httpx

from dataset.sources import Candle
from recognition316.inputs import DAY, NOW, day, validate

from .packet import LOCAL3, item, prepare, shuffle
from .retest_data import labels
from .retest_panel import kraken
from .retest_panel import sample as reserved

cache = LOCAL3 / "raw" / "gemini-sol-daily.json"


def gemini():
    payload = json.loads(cache.read_bytes())
    if any(t % 1000 for t, *_ in payload):
        raise ValueError("Off-grid milliseconds")
    return validate(
        [Candle(t // 1000, o, h, l, c, v) for t, o, h, l, c, v in reversed(payload)], DAY, NOW
    )


def rank(b):
    cur = b[-1]
    unit = median(c.high - c.low for c in b[:-1])
    if unit <= 0:
        return float("-inf")
    best = float("-inf")
    for j in range(30, 37):
        peaks = [
            i for i in range(1, j - 1) if b[i].high >= b[i - 1].high and b[i].high > b[i + 1].high
        ]
        for a, z in combinations(peaks, 2):
            if z - a < 4:
                continue
            low, high = sorted((b[a].high, b[z].high))
            if b[j].close <= high or cur.close < low:
                continue
            intervening = b[z + 1 : j]
            if any(c.close > high for c in intervening):
                continue
            separation = (high - low) / unit
            trough = (low - min(c.low for c in b[a + 1 : z])) / unit
            slip = max((low - c.low for c in b[j + 1 : -1]), default=0) / unit
            contact = max(low - cur.low, cur.low - high, 0) / unit
            prior_high = max(c.high for c in b[a + 1 : j])
            obscured = max(prior_high - high, 0) / unit
            wick = (min(cur.close, cur.open) - cur.low) / unit
            recovery = (cur.close - cur.low) / unit
            score = (
                min(trough, 1.5) * 0.3
                + min(wick, 0.5) * 0.3
                + min(recovery, 1) * 0.15
                - separation * 0.65
                - contact
                - 2 * max(slip, 0)
                - obscured * 0.5
            )
            best = max(best, score)
    return best


def sample():
    old = {r["day"] for r in labels() if r["label"] == "1"}
    known = old | {r["day"] for r in reserved()}
    candidates = []
    for name, rows in (("gemini", gemini()), ("kraken", kraken())):
        for i, c in enumerate(rows[37:], 37):
            b = rows[i - 37 : i + 1]
            if (
                day(c.time) not in known
                and c.time - b[0].time == 37 * DAY
                and all(x.volume > 0 for x in b)
            ):
                candidates.append((rank(b), name, c.time, b))
    chosen = []
    endpoints = set()
    for _, name, t, b in sorted(candidates, key=lambda c: c[:3], reverse=True):
        if any(t + delta * DAY in endpoints for delta in range(-2, 3)):
            continue
        chosen.append(item(b, name, "development"))
        endpoints.add(t)
        if len(chosen) == 96:
            break
    return shuffle(chosen, 1085)


if __name__ == "__main__":
    if not cache.exists():
        r = httpx.get("https://api.gemini.com/v2/candles/solusd/1day", timeout=30)
        cache.write_bytes(r.raise_for_status().content)
    prepare(sample(), "retest-enrichment", "retest-enrichment")
