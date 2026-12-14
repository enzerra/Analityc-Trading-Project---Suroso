"""Run the frozen engines against the same T41 calendar and verify every event."""

from collections import Counter
from datetime import date

import pytest
from fastapi.testclient import TestClient
from test_strategy import ROOT
from test_validation import BOTH, fetch_matches, request_run

from app.engine.rules import confirm, pivots
from app.main import create_app
from app.market import MarketSeries
from review.panel import RULES, evaluate
from review.report import predictions
from review.study import CHECKSUM, END, START, cached_rows, pilot


def replay(db):
    app = create_app(db=db)
    app.state.settings.algorithm = "dtw"
    if (rows := cached_rows()) is not None:
        app.state.fetch = lambda *args: rows
    with TestClient(app, base_url="https://api.test") as c:
        c.get("/api/v1/coins").raise_for_status()
        response = c.get(
            "/api/v1/market/solana", params={"start": START.isoformat(), "end": END.isoformat()}
        )
        assert response.status_code == 200, response.text[:120]
        assert response.json()["dataset_hash"] == CHECKSUM, "Review changed data before scoring"
        app.state.fetch = lambda *args: pytest.fail("unexpected cold cache")
        catalog = [
            s
            for s in c.get(ROOT).json()["items"]
            if s["patterns"]["bullish"]["match_mode"] == "similarity"
        ]
        engines = {}
        for version in ("1.0.0", "2.0.0", "3.0.0"):
            app.state.settings.matching_engine_version = version
            hits = {}
            for strategy in catalog:
                result = request_run(
                    c,
                    strategy["id"],
                    start_date=START.isoformat(),
                    end_date=END.isoformat(),
                    expected_dataset_hash=CHECKSUM,
                    similarity_threshold=85,
                    horizon_days=14,
                )
                assert result["engine_version"] == version
                events = fetch_matches(c, result)
                for direction in BOTH:
                    rule = strategy["patterns"][direction]["rule_type"]
                    assert rule not in hits
                    found = [
                        date.fromisoformat(r["confirmation_date"])
                        for r in events
                        if r["direction"] == direction
                    ]
                    assert all(START <= day <= END for day in found)
                    assert len(found) == len(set(found))
                    hits[rule] = set(found)
            assert hits.keys() == set(RULES.values())
            engines[version] = hits
        return engines, MarketSeries.model_validate(response.json()).bars


@pytest.mark.live
def test_t41_replay_frozen_pilot(db):
    labels = pilot()
    engines, bars = replay(db)
    for version, hits in engines.items():
        for rule in (*RULES, None):
            score = evaluate(labels, hits, only=rule)
            print(version, rule or "all", score, "F1", score.f1)
            assert score.tp + score.fp + score.excluded == sum(
                len(dates) for name, dates in hits.items() if not rule or name == RULES[rule]
            )
    assert engines == predictions()
    counts = diagnose_v2(bars, labels, engines["2.0.0"])
    print("v2 visual positives", counts)
    assert counts == {"hit": 3, "symmetry": 24, "other structure": 1}


def diagnose_v2(bars, labels, hits):
    """Post-hoc check of the existing rule, without altering scan settings."""
    counts = Counter()
    for day, label in labels.items():
        stop = (day - START).days + 1
        for code in label.split("+"):
            if code not in RULES:
                continue
            rule = RULES[code]
            if day in hits[rule]:
                counts["hit"] += 1
                continue
            double = code in {"DB", "DT"}
            sizes = range(5, 18) if double else range(7, 14)
            # Check every v2 window with the original closes, irrespective of DTW.
            for size in sizes:
                window = bars[stop - size : stop]
                values = [b.close for b in window]
                if confirm(rule, values, window[0].date, adaptive=True):
                    counts["passes structure but missed"] += 1
                    break
            else:
                # The longest window includes the most context. All shorter
                # windows with enough turning points share these final pivots.
                n = 3 if double else 5
                turns = pivots(values)[-n:]
                first = "trough" if code in {"DB", "IH"} else "peak"
                if len(turns) == n and turns[0][1] == first:
                    levels = [values[i] for i, _ in turns]
                    if abs(levels[0] - levels[-1]) > (max(levels) - min(levels)) / 8:
                        counts["symmetry"] += 1
                        continue
                counts["other structure"] += 1
    return counts
