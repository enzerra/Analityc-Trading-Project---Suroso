"""Replay the locked Bullish Retest v2. Return labels never feed the shape detector."""

from datetime import UTC, date, datetime
from types import SimpleNamespace

from dataset.sources import DAY, midnight
from focus3.retest_direction import CONTROL, Setup, standard
from focus3.retest_report import FREEZE, HORIZONS, START, TEST, events, period
from focus3.retest_tight import NAME, classify
from focus3.shape_review import to_rows
from focus3.tight_review import verify_lock
from recognition316.inputs import day, validate
from recognition316.metrics import save

from .retest_benchmark import PANELS, exchange_rows
from .retest_live import LOCAL, candles

DEST = LOCAL / "backtest-v2"


def replay(rows, asof):
    closed = validate(rows, DAY, asof)
    eligible, found = set(), {}
    for i, bar in enumerate(closed):
        if i < 37 or bar.time - closed[i - 37].time != 37 * DAY:
            continue
        window = closed[i - 37 : i + 1]
        d = date.fromisoformat(day(bar.time))
        eligible.add(d)
        _, result = classify(window, asof=bar.time + DAY)
        if result.state != "CONFIRMED":
            continue
        a, b, j = (date.fromisoformat(day(t)) for t in result.anchors)
        zone = Setup(a, b, j, result.line - result.width, result.line + result.width)
        if not (a < b < j < d and (d - j).days <= 7 and bar.close > zone.high):
            raise ValueError(f"Invalid confirmation on {d}")
        found[d] = zone
    return eligible, found


def summarize(venue, rows, source_bars=None):
    dates = [date.fromisoformat(day(c.time)) for c in rows]
    end = min(dates[-1], FREEZE)
    asof = midnight(end) + DAY
    eligible, found = replay(rows, asof)
    prices = {d: c.close for d, c in zip(dates, rows, strict=True) if d <= end}
    signals = {NAME: found}
    if source_bars is not None:
        signals[CONTROL] = standard(source_bars, eligible)[0]
    stats = []
    for name, lo, hi in (
        ("history", START, end),
        ("evaluation", TEST, end),
        ("2026", date(2026, 1, 1), end),
        ("reference", date(2022, 1, 1), min(end, date(2025, 12, 31))),
    ):
        if lo > hi:
            continue
        days = eligible
        if name == "reference":
            # The reference report starts with no 2021 history. V2 needs exactly 38 days.
            days = {d for d in eligible if (d - lo).days >= 37}
        for result in period(name, max(lo, dates[0]), hi, prices, days, signals):
            stats.append({"venue": venue, **result})
    records = []
    for item in events_by_date(prices, signals):
        records.append({"venue": venue, **item})
    return stats, records


def events_by_date(prices, signals):
    # Use the same D+h fields and strict > definition as the project's direction report.
    series = [SimpleNamespace(date=d, close=c) for d, c in prices.items()]
    for event in events(series, signals):
        for h in HORIZONS:
            target = event[f"close_{h}"]
            event[f"change_{h}_pct"] = (
                100 * (target / event["close"] - 1) if target is not None else None
            )
        yield event


def main():
    print("Kunci algoritma", verify_lock())
    today = datetime.now(UTC).date()
    stats, records = [], []
    for venue in PANELS:
        bars = None
        if venue == "coingecko":
            bars = [b for b in candles(LOCAL, today) if b.date <= FREEZE]
            rows = to_rows(bars)
        else:
            rows = exchange_rows(LOCAL / "archive" / f"{venue.title()}_SOLUSD_d.csv")
        scores, logs = summarize(venue, rows, bars)
        stats.extend(scores)
        records.extend(logs)
        for r in scores:
            if r["period"] == "history" and r["model"] == NAME:
                print(venue, r["horizon"], r["correct"], "/", r["evaluated"], r["baseline_pct"])
    save(DEST / "summary.csv", stats)
    save(DEST / "events.csv", records)
    print(DEST)


if __name__ == "__main__":
    main()
