"""Local SOL/USD Pin Bar experiment. Keep visual scoring and price outcomes separate."""

from datetime import timedelta

from app.engine.presets import dimensions
from focus3.pin_panel import ARCHIVE, END, LOCAL, OUT, START, TEST, history, pilot, sample
from focus3.pin_review import check, old_dates, prepare, read_review, scores
from focus3.pinbar import CONTROL, NAME, RULES, classify
from focus3.retest_report import HORIZONS, pct
from recognition316.metrics import ratio, save
from scripts.blind316 import freeze

VERSIONS = (CONTROL, NAME)


def predict(bars):
    result = {}
    for bar in bars:
        if bar.date in result:
            raise ValueError("Duplicate day")
        result[bar.date] = dict(zip(VERSIONS, classify(bar, asof=bar.close_at), strict=True))
    return result


def direction(bars, predictions, start, end, panel):
    """D+h means a calendar target. Missing closes cannot be scored as losses."""
    prices = {b.date: b.close for b in bars if start <= b.date <= end}
    for h in HORIZONS:
        gap = timedelta(days=h)
        changes = {d: prices[d + gap] - c for d, c in prices.items() if d + gap in prices}
        for rule, sign in zip(RULES, (1, -1), strict=True):
            right = {d for d, delta in changes.items() if sign * delta > 0}
            for version in VERSIONS:
                dates = {d for d in prices if predictions[d][version] == rule}
                known = dates.intersection(changes)
                n = len(known & right)
                yield {
                    "panel": panel,
                    "start": start,
                    "end": end,
                    "pattern": rule,
                    "version": version,
                    "days": h,
                    "found": len(dates),
                    "evaluated": len(known),
                    "missing": len(dates - known),
                    "correct": n,
                    "direction_pct": pct(ratio(n, len(known))),
                    "baseline_correct": len(right),
                    "baseline_days": len(changes),
                    "baseline_pct": pct(ratio(len(right), len(changes))),
                }


def daily(bars, predictions):
    for b in bars:
        body, upper, lower, span = dimensions(b)
        yield {
            "date_utc": b.date,
            "available_at": b.close_at.isoformat(),
            "body_pct": pct(ratio(body, span)),
            "upper_pct": pct(ratio(upper, span)),
            "lower_pct": pct(ratio(lower, span)),
            **predictions[b.date],
        }


def main():
    bars = history()
    dev, test = (sample(bars, name) for name in ("dev", "test"))
    lock = check(test)
    predictions = predict(bars)
    folder = LOCAL / "review"
    prepare(folder, test)
    holdout = {b.date: predictions[b.date] for b in test}
    freeze(
        LOCAL / "predictions.json",
        {"lock": lock, "test": {str(d): p for d, p in holdout.items()}},
    )
    measures = []
    old = old_dates()
    for panel, part in (("dev", dev), ("test", test)):
        labels = pilot(part, OUT / f"{panel}-pilot.json")
        picked = {b.date: predictions[b.date] for b in part}
        measures.extend(scores(panel, labels, picked, source="ai"))
        if panel == "test":
            measures.extend(
                scores(
                    "test_minus_old_dates",
                    {d: v for d, v in labels.items() if d not in old},
                    {d: v for d, v in picked.items() if d not in old},
                    source="ai",
                )
            )
    votes = read_review(folder, test)
    measures.extend(scores("test", votes, holdout, source="human"))
    save(LOCAL / "shape.csv", measures)
    save(LOCAL / "daily.csv", daily(bars, predictions))
    windows = (
        ("reference", ARCHIVE, TEST - timedelta(days=1)),
        ("2026", TEST, END),
        ("history", START, END),
    )
    save(
        LOCAL / "direction.csv",
        (r for name, lo, hi in windows for r in direction(bars, predictions, lo, hi, name)),
    )
    for r in measures:
        if r["panel"] == "test":
            print(
                r["source"],
                r["pattern"],
                r["version"],
                "TP/FP/FN",
                r["tp"],
                r["fp"],
                r["fn"],
                r["thresholds"] if r["reviewed"] else "pending",
                "| independen",
                r["independent_result"],
            )
    print("Hasil Pin Bar:", LOCAL)


if __name__ == "__main__":
    main()
