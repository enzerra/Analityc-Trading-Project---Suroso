"""Manual opt-in measurements. Raw CoinGecko data never enters version control."""

import json
import os
from datetime import date, timedelta
from pathlib import Path
from time import perf_counter

import pytest
from fastapi.testclient import TestClient
from test_runs import RUN, run
from test_strategy import ROOT, create, key, put

from app.main import create_app

LABELS = json.loads(Path(__file__).with_name("labels.json").read_text())
DATES = {"start_date": "2022-01-01", "end_date": "2025-12-31"}
BOTH = ["bullish", "bearish"]


@pytest.fixture(scope="function")
def history(db):
    app = create_app(db=db)
    if folder := os.getenv("BACKSKETCH_OHLC_DIR"):
        rows = [
            r
            for file in sorted(Path(folder).glob("ohlc_*.json"))
            for r in json.loads(file.read_text())
        ]
        app.state.fetch = lambda *args: rows
    with TestClient(app, base_url="https://api.test") as c:
        c.get("/api/v1/coins")
        url = "/api/v1/market/solana?start=2022-01-01&end=2025-12-31"
        res = c.get(url)
        assert res.status_code == 200, res.text[:120]
        data = res.json()
        print("dataset", data["dataset_hash"])
        app.state.fetch = lambda *args: pytest.fail("unexpected cold cache")
        assert c.get(url).json() == data
        # The historical annotations cover only the two original families.
        yield (
            c,
            data,
            [
                s
                for s in c.get(ROOT).json()["items"]
                if s["patterns"]["bullish"]["match_mode"] == "similarity"
            ],
        )


def request_run(c, sid, **extra):
    res = c.post(
        RUN,
        headers=key(),
        json=DATES | {"coin_id": "solana", "directions": BOTH, "strategy_id": sid} | extra,
    )
    assert res.status_code == 200, res.text[:200]
    return res.json()


def fetch_matches(c, data):
    url = RUN + "/" + data["id"] + "/matches"
    total = data["summary"]["overall"]["found"]
    rows = []
    for page in range(1, (total + 99) // 100 + 1):
        rows.extend(c.get(url, params={"page": page, "page_size": 100}).json()["items"])
    assert len(rows) == total
    return rows


def assess(labels, hits, start, end):
    pos = {d for d in labels["positive"] if start <= d <= end}
    neg = {d for d in labels["negative"] if start <= d <= end}
    assert pos and neg and pos.isdisjoint(neg)
    tp, fp, fn = len(hits & pos), len(hits & neg), len(pos - hits)
    return (tp, fp, fn, len(neg - hits))


def test_t35_metrics():
    labels = {"positive": ["a", "b"], "negative": ["c", "d"]}
    assert assess(labels, {"a", "c", "unlabelled"}, "a", "d") == (1, 1, 1, 1)


@pytest.mark.live
def test_t35_detection(history):
    c, series, catalog = history
    assert series["dataset_hash"] == LABELS["dataset_hash"], "Revalidate labels for revised candles"
    for start, end in (("2022-01-01", "2024-12-31"), ("2025-01-01", "2025-12-31")):
        prices = {
            date.fromisoformat(b["date"]): b["close"]
            for b in series["bars"]
            if start <= b["date"] <= end
        }
        baseline = [
            prices[t + timedelta(days=14)] > p
            for t, p in prices.items()
            if t + timedelta(days=14) in prices
        ]
        print("baseline", start, sum(baseline), len(baseline))
        for method in ("mae", "dtw"):
            c.app.state.settings.algorithm = method
            for strategy in catalog:
                data = request_run(c, strategy["id"], start_date=start, end_date=end)
                rows = fetch_matches(c, data)
                for direction in BOTH:
                    rule = strategy["patterns"][direction]["rule_type"]
                    hits = {r["confirmation_date"] for r in rows if r["direction"] == direction}
                    metrics = assess(LABELS[rule], hits, start, end)
                    s = data["summary"][direction]
                    print(
                        start,
                        method,
                        rule,
                        metrics,
                        "hits",
                        len(hits),
                        "direction",
                        s["correct"],
                        s["evaluated"],
                    )


@pytest.mark.performance
def test_t36_runtime(history):
    c, series, catalog = history
    sid = next(s["id"] for s in catalog if "Double" in s["name"])
    for method in ("mae", "dtw"):
        c.app.state.settings.algorithm = method
        samples = []
        for i in range(23):
            started = perf_counter()
            data = request_run(c, sid, expected_dataset_hash=series["dataset_hash"])
            elapsed = perf_counter() - started
            if i >= 3:
                samples.append(elapsed)
        samples.sort()
        print(
            method,
            data["counts"],
            "n",
            len(samples),
            "p50",
            samples[9],
            "p95",
            samples[18],
            "max",
            max(samples),
        )
        assert len(samples) == 20 and samples[18] <= 10


@pytest.mark.live
def test_t39_demo(history):
    c, data, catalog = history
    for strategy in catalog:
        result = request_run(c, strategy["id"])
        print(strategy["name"], result["summary"]["overall"])
        assert "DATA_GAPS" in result["warnings"]
    sid = create(c)["id"]
    a = data["bars"][:5]
    for direction in BOTH:
        points = [{"t": i, "p": b["price"]} for i, b in enumerate(a)]
        if direction == "bearish":
            points = [{"t": i, "p": p["p"]} for i, p in enumerate(reversed(points))]
        assert (
            put(
                c,
                sid,
                direction,
                points=points,
                source_start=a[0]["date"],
                source_end=a[-1]["date"],
            ).status_code
            == 200
        )
    assert run(c, sid, **DATES, similarity_threshold=85).status_code == 200
    combined = request_run(c, sid)
    rows = fetch_matches(c, combined)
    s = combined["summary"]["overall"]
    assert s["accuracy_pct"] == round(
        100 * sum(r["outcome"] == "correct" for r in rows) / s["evaluated"], 2
    )
    wrong = next(r for r in rows if r["outcome"] == "incorrect")
    proof = c.get(RUN + "/" + combined["id"] + "/matches/" + wrong["id"]).json()
    assert proof["return_pct"] == pytest.approx(
        100 * (proof["evaluation_price"] / proof["confirmation_price"] - 1)
    )
    print(
        "custom",
        s,
        wrong["direction"],
        wrong["confirmation_date"],
        wrong["confirmation_price"],
        wrong["evaluation_date"],
        wrong["evaluation_price"],
        wrong["return_pct"],
    )
    assert request_run(c, sid, start_date="2025-01-01")["id"] != combined["id"]


HOLDOUT = json.loads(Path(__file__).with_name("labels_2026.json").read_text())


def test_t40_labels_are_disjoint_and_outside_previous_periods():
    for rule, labels in HOLDOUT.items():
        if rule == "dataset_hash":
            continue
        assert rule in LABELS
        dates = labels["positive"] + labels["negative"]
        assert len(dates) == len(set(dates))
        assert all(date(2026, 1, 1) <= date.fromisoformat(d) <= date(2026, 11, 30) for d in dates)


@pytest.mark.live
def test_t40_compare_engines_on_frozen_2026_labels(db):
    """Use the same chart and catalogue for both engines. Never tune using this report."""
    start, end = "2026-01-01", "2026-11-30"
    app = create_app(db=db)
    app.state.settings.algorithm = "dtw"
    if folder := os.getenv("BACKSKETCH_HOLDOUT_DIR"):
        rows = [
            r for f in sorted(Path(folder).glob("ohlc_*.json")) for r in json.loads(f.read_text())
        ]
        app.state.fetch = lambda *args: rows
    with TestClient(app, base_url="https://api.test") as c:
        c.get("/api/v1/coins")
        response = c.get("/api/v1/market/solana", params={"start": start, "end": end})
        assert response.status_code == 200, response.text[:120]
        assert response.json()["dataset_hash"] == HOLDOUT["dataset_hash"], (
            "Recheck labels after data revision"
        )
        app.state.fetch = lambda *args: pytest.fail("unexpected external request")
        catalog = [
            s
            for s in c.get(ROOT).json()["items"]
            if s["patterns"]["bullish"]["match_mode"] == "similarity"
        ]
        for engine in ("1.0.0", "2.0.0"):
            app.state.settings.matching_engine_version = engine
            totals = [0, 0, 0, 0]
            total_hits = 0
            for strategy in catalog:
                result = request_run(
                    c,
                    strategy["id"],
                    start_date=start,
                    end_date=end,
                    expected_dataset_hash=HOLDOUT["dataset_hash"],
                    similarity_threshold=85,
                    horizon_days=14,
                )
                assert result["engine_version"] == engine
                events = fetch_matches(c, result)
                total_hits += len(events)
                for direction in BOTH:
                    rule = strategy["patterns"][direction]["rule_type"]
                    hits = [r["confirmation_date"] for r in events if r["direction"] == direction]
                    assert len(hits) == len(set(hits))
                    metric = assess(HOLDOUT[rule], set(hits), start, end)
                    totals = [a + b for a, b in zip(totals, metric, strict=True)]
                    print(engine, rule, metric, "detections", len(hits))
            tp, fp, fn, _tn = totals
            print(
                engine,
                "TP FP FN TN",
                totals,
                "unlabelled",
                total_hits - tp - fp,
                "micro-F1",
                2 * tp / (2 * tp + fp + fn),
            )
