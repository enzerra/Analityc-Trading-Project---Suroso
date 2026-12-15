"""Offline retrospective diagnostic. A label belongs to one exact venue, day and OHLC hash."""

import csv
import json
from collections import Counter
from datetime import UTC, datetime

from dataset.sources import DAY, Candle, midnight
from focus3 import retest_shape, retest_tight
from focus3.packet import OUT, load_csv
from focus3.shape_metrics import RETEST, paired
from focus3.shape_review import FIRST, prices, to_rows
from focus3.tight_review import verify_lock
from recognition316.inputs import day, original, validate
from recognition316.metrics import save
from scripts.blind316 import digest

from .retest_live import LOCAL, candles

PANELS = {
    "coingecko": ("replication",),
    "bitfinex": ("transfer", "retest-unseen"),
    "bitstamp": ("stamp",),
    "gemini": ("retest-enrichment",),
}
CONTROL = "3.1.5"
MODELS = ("retest-eve", retest_shape.NAME, retest_tight.NAME)
DEST = LOCAL / "shape"


def exchange_rows(path):
    """Skip partial tail, zero-volume and mixed intraday days. Never impute OHLC."""
    rows = []
    intraday = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        next(stream)  # CryptoDataDownload attribution
        for record in csv.DictReader(stream):
            if record["symbol"] != "SOL/USD":
                raise ValueError("Expected SOL/USD")
            stamp = int(record["unix"])
            if stamp >= 10**12:
                stamp, remainder = divmod(stamp, 1000)
                if remainder:
                    raise ValueError("Fractional timestamp")
            if stamp % DAY:
                intraday.add(stamp // DAY)
                continue
            values = [float(record[k]) for k in ("open", "high", "low", "close", "Volume SOL")]
            if values[-1] == 0:
                continue
            rows.append(Candle(stamp, *values))
    # A cached series can end in a partial session even if it is now historical.
    latest = max(c.time for c in rows)
    eligible = sorted((c for c in rows if c.time // DAY not in intraday), key=lambda c: c.time)
    return validate(eligible, DAY, min(latest, midnight(FIRST)))


def verified_labels(venue, windows):
    refs = {}
    for name in PANELS[venue]:
        for r in json.loads((OUT / f"{name}.json").read_bytes())["charts"]:
            if r["fold"] != venue:
                continue
            if r["day"] in refs:
                raise ValueError("Duplicate reference day")
            refs[r["day"]] = r
    labels = {}
    for r in load_csv(OUT / "retest-expanded-labels.csv"):
        if r["venue"] != venue:
            continue
        d = r["day"]
        ref = refs.pop(d)
        if int(r["id"]) != ref["id"] or r["stratum"] != ref["stratum"]:
            raise ValueError("Mismatched panel")
        if d not in windows:
            continue
        bars = prices(windows[d])
        # Some JSON feeds encode exact integral prices as integers. No rounding.
        native = [[int(v) if int(v) == v else v for v in bar] for bar in bars]
        if ref["hash"] not in {digest(bars), digest(native)}:
            raise ValueError(f"OHLC differs from reviewed chart {venue} {d}")
        labels[d] = int(r["label"])
    if refs or not labels:
        raise ValueError("Incomplete labels or no matching windows")
    return labels


def evaluate(venue, rows):
    windows = {
        day(c.time): rows[i - 37 : i + 1]
        for i, c in enumerate(rows)
        if i >= 37 and c.time - rows[i - 37].time == 37 * DAY
    }
    labels = verified_labels(venue, windows)
    logged = []
    hits = {version: {} for version in (CONTROL, *MODELS)}
    counts = {version: Counter() for version in MODELS}
    for d, window in windows.items():
        t = window[-1].time
        eve, v1 = retest_shape.classify(window, asof=t + DAY)
        v2 = retest_tight.refine(window, v1)
        if d in labels:
            hits[CONTROL][d] = int((8, t) in original(window, DAY, indices=(8,)))
        log = {"venue": venue, "day": d, "label": labels.get(d), CONTROL: hits[CONTROL].get(d)}
        for version, z in zip(MODELS, (eve, v1, v2), strict=True):
            signal = z.state == "CONFIRMED"
            log[version] = int(signal)
            if d in labels:
                hits[version][d] = int(signal)
            if signal:
                counts[version][z.anchors[-1]] += 1
                if version == retest_tight.NAME and window[-1].close <= z.line + z.width:
                    raise ValueError("Confirmed inside the reported zone")
        logged.append(log | {"v2_reason": v2.reason})
    metrics = []
    for version, predictions in hits.items():
        activity = counts.get(version)
        metrics.append(
            paired(venue, version, RETEST, labels, predictions)
            | {
                "reviewed": len(labels),
                "windows": len(windows) if activity is not None else None,
                "signals": sum(activity.values()) if activity is not None else None,
                "duplicate_breakouts": (
                    sum(n > 1 for n in activity.values()) if activity is not None else None
                ),
                "independent_result": "diagnostic",
            }
        )
    return metrics, logged


def main():
    verify_lock()
    today = datetime.now(UTC).date()
    summary, details = [], []
    for venue in PANELS:
        if venue == "coingecko":
            rows = to_rows([c for c in candles(LOCAL, today) if c.date < FIRST])
        else:
            rows = exchange_rows(LOCAL / "archive" / f"{venue.title()}_SOLUSD_d.csv")
        scores, logs = evaluate(venue, rows)
        summary.extend(scores)
        details.extend(logs)
        for s in scores:
            print(venue, s["version"], "TP/FP/FN:", s["tp"], s["fp"], s["fn"], "diagnostik")
    save(DEST / "tight-benchmark.csv", summary)
    save(DEST / "tight-decisions.csv", details)
    save(DEST / "tight-changes.csv", [r for r in details if r[MODELS[1]] != r[MODELS[2]]])


if __name__ == "__main__":
    main()
