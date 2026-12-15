"""Direction at D+h, with identical eligibility and calendar end dates for every model."""

from datetime import date

from app.schemas import DAY
from focus3.retest_direction import detect
from recognition316.metrics import wilson

START = date(2020, 4, 10)
TEST = date(2025, 1, 1)
FREEZE = date(2026, 12, 14)
HORIZONS = (7, 14, 30)


def score(prices, dates, h, end):
    valid = [d for d in dates if d + h * DAY <= end and d + h * DAY in prices]
    hits = sum(prices[d + h * DAY] > prices[d] for d in valid)
    return hits, len(valid)


def pct(v):
    return round(100 * v, 2) if v is not None else None


def period(name, start, end, prices, eligible, signals):
    calendar = {d for d in eligible if start <= d <= end}
    for h in HORIZONS:
        base, days = score(prices, calendar, h, end)
        benchmark = base / days if days else None
        for model, detections in signals.items():
            selected = calendar.intersection(detections)
            correct, n = score(prices, selected, h, end)
            rate = correct / n if n else None
            low, high = wilson(correct, n)
            yield {
                "period": name,
                "start": start,
                "end": end,
                "model": model,
                "horizon": h,
                "found": len(selected),
                "correct": correct,
                "evaluated": n,
                "unresolved": len(selected) - n,
                "accuracy_pct": pct(rate),
                "wilson_low_pct": pct(low),
                "wilson_high_pct": pct(high),
                "baseline_correct": base,
                "baseline_days": days,
                "baseline_pct": pct(benchmark),
                "difference_pp": pct(rate - benchmark) if n and days else None,
            }


def report(bars):
    last = bars[-1].date
    prices = {b.date: b.close for b in bars}
    days, signals = detect(bars)
    results = []
    for label, lo, hi in [
        ("development", START, TEST - DAY),
        ("evaluation", TEST, FREEZE),
        ("2025", TEST, date(2025, 12, 31)),
        ("2026", date(2026, 1, 1), FREEZE),
        ("history", START, last),
    ]:
        if last >= hi:
            results.extend(period(label, lo, hi, prices, days, signals))
    # The published report starts cold in 2022. Never use a price after 2025 for it.
    left, right = date(2022, 1, 1), date(2025, 12, 31)
    if last >= right:
        reference = [b for b in bars if left <= b.date <= right]
        results.extend(period("reference", left, right, prices, *detect(reference)))
    return results, days, signals


def events(bars, signals):
    prices = {b.date: b.close for b in bars}
    for model, items in signals.items():
        for d, z in sorted(items.items()):
            info = {
                "model": model,
                "date": d,
                "available_after_utc": d + DAY,
                "first": z.first,
                "second": z.second,
                "breakout": z.breakout,
                "zone_low": z.low,
                "zone_high": z.high,
                "close": prices[d],
            }
            for h in HORIZONS:
                close = prices.get(d + h * DAY)
                info[f"close_{h}"] = close
                info[f"correct_{h}"] = int(close > prices[d]) if close is not None else None
            yield info
