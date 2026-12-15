"""Compare Pin Bar versions on the complete daily Bitstamp calendar and CoinGecko."""

import json
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256

from app.config import ROOT
from focus3.pin_panel import (
    ARCHIVE,
    END,
    LOCAL,
    OUT,
    START,
    TEST,
    fingerprint,
    history,
    pilot,
    sample,
)
from focus3.pin_review import check, prepare, read_review
from focus3.pinbar import RULES
from focus3.pinbar_v2 import NAME, VERSIONS, classify
from focus3.retest_report import period
from focus3.shape_metrics import paired
from recognition316.inputs import DAY, transport
from recognition316.metrics import save
from scripts.blind316 import freeze
from stage1.ballots import sha

from .pinbar import daily
from .retest_benchmark import exchange_rows
from .retest_live import LOCAL as CACHE
from .retest_live import candles

DEST = LOCAL / "v2"
FIRST = date(2023, 1, 1)
LAST = date(2025, 12, 31)
LOCK = OUT / "lock-v2.json"


def held_out():
    rows = exchange_rows(CACHE / "archive" / "Bitstamp_SOLUSD_d.csv")
    bars = [b for b in transport(rows, DAY) if FIRST <= b.date <= LAST]
    expected = [FIRST + timedelta(days=i) for i in range((LAST - FIRST).days + 1)]
    if [b.date for b in bars] != expected:
        raise ValueError("Expected every Bitstamp day exactly once")
    return sorted(bars, key=lambda b: sha256(f"pin-sol-02/{b.date}".encode()).digest())


def verify(part, dev, test):
    check(test)
    for path, expected in json.loads((OUT / "test-pilot-lock.json").read_bytes()).items():
        if sha(OUT / path) != expected:
            raise ValueError("Changed pilot v1")
    manifest = json.loads(LOCK.read_bytes())
    for path, expected in manifest["files"].items():
        if sha(ROOT / path) != expected:
            raise ValueError(f"Changed v2 input: {path}")
    if manifest["sample"] != fingerprint(part) or {b.date for b in part}.intersection(
        b.date for b in dev + test
    ):
        raise ValueError("Holdout changed or overlaps calibration")
    return sha(LOCK)


def predict(part):
    pred = {b.date: classify(b, asof=b.close_at) for b in part}
    if len(pred) != len(part):
        raise ValueError("Repeated date")
    return pred


def register(part, dev, test):
    lock = verify(part, dev, test)
    pred = predict(part)
    DEST.mkdir(exist_ok=True, parents=True)
    freeze(DEST / "predictions.json", {"lock": lock, "test": {str(k): v for k, v in pred.items()}})
    prepare(DEST / "review", part)
    return pred


def evaluate(panel, predictions, labels, *, source):
    if source not in ("ai", "human") or (labels is not None and set(predictions) != set(labels)):
        raise ValueError("Unexpected source or partial labels")
    for i, rule in enumerate(RULES):
        truth = {d: answers[i] for d, answers in (labels or {}).items()}
        for version in VERSIONS:
            hits = {d: predictions[d][version] == rule for d in truth}
            result = paired(panel, version, rule, truth, hits)
            verdict = "diagnostic"
            if panel == "bitstamp_test" and source == "human":
                verdict = result["thresholds"] if labels else "pending"
            yield result | {
                "source": source,
                "reviewed": len(truth),
                "eligible": len(predictions),
                "independent_result": verdict,
            }


def directions(panel, part, pred, lo, hi):
    for i, rule in enumerate(RULES):
        # The existing strict > scorer compares reversed prices for the bearish hypothesis.
        prices = {b.date: -b.close if i else b.close for b in part}
        signals = {v: {d for d in pred if pred[d][v] == rule} for v in VERSIONS}
        for row in period(panel, lo, hi, prices, set(prices), signals):
            yield {"pattern": rule, **row}


def main():
    bars = history()
    dev, test, holdout = sample(bars, "dev"), sample(bars, "test"), held_out()
    pred = register(holdout, dev, test)
    if sha(OUT / "test-v2-pilot.json") != (OUT / "test-v2-pilot.sha256").read_text().strip():
        raise ValueError("Pilot v2 changed")
    report = []
    for name, part, file in (
        ("coingecko_dev", dev, "dev-pilot.json"),
        ("coingecko_replay", test, "test-pilot.json"),
        ("bitstamp_test", holdout, "test-v2-pilot.json"),
    ):
        answers = pilot(part, OUT / file)
        results = pred if name == "bitstamp_test" else predict(part)
        report.extend(evaluate(name, results, answers, source="ai"))
    human = read_review(DEST / "review", holdout)
    report.extend(evaluate("bitstamp_test", pred, human, source="human"))
    save(DEST / "shape.csv", report)
    chronological = sorted(holdout, key=lambda b: b.date)
    cg = predict(bars)
    save(DEST / "coingecko-daily.csv", daily(bars, cg))
    save(DEST / "bitstamp-daily.csv", daily(chronological, pred))
    windows = (
        ("coingecko_history", bars, cg, START, END),
        ("coingecko_reference", bars, cg, ARCHIVE, LAST),
        ("coingecko_2026", bars, cg, TEST, END),
        ("bitstamp_test", chronological, pred, FIRST, LAST),
    )
    save(DEST / "direction.csv", (r for args in windows for r in directions(*args)))
    for r in report:
        if r["panel"] == "bitstamp_test" and r["version"] == NAME:
            scores = [
                f"{r[k]:.2%}" if r[k] is not None else "-" for k in ("precision", "recall", "f1")
            ]
            print(
                r["source"],
                r["pattern"],
                "presisi / recall / F1",
                *scores,
                "TP/FP/FN",
                r["tp"],
                r["fp"],
                r["fn"],
                "independen",
                r["independent_result"],
            )
    now = datetime.now(UTC)
    last = candles(CACHE, now.date())[-1]
    print("Candle terakhir di cache CoinGecko", last.date, "UTC", classify(last, asof=now))
    print("Hasil Pin Bar V2:", DEST)


if __name__ == "__main__":
    main()
