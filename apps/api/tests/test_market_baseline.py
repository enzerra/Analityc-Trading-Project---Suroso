import csv
import os
from datetime import date
from pathlib import Path
from uuid import UUID

import pytest
from test_engine import signal
from test_methods_api import catalog, seed, submit
from test_runs import RUN, run
from test_strategy import create, put

from app.config import ROOT
from app.engine.evaluate import Summary, aggregate, evaluate, market_context
from app.runs import replay
from app.schemas import DAY
from scripts.methods_server import frozen_source


def test_confirmation_year_gaps_and_strict_threshold():
    # Only two eligible pairs. The first move lands exactly on the limit.
    start = date(2024, 12, 31)
    prices = {start + i * DAY: p for i, p in [(0, 100), (1, 100), (2, 100), (7, 102), (8, 97)]}
    directions = ["bullish", "bearish"]
    rows = [
        evaluate(signal(offset, offset, side), prices, max(prices), 7, 2)
        for side in directions
        for offset in (-1, 0, 1, 7)
    ]
    summary, _ = aggregate(rows, directions)
    market_context(summary, rows, prices, set(prices), directions, start, max(prices), 7, 2)
    assert summary.baseline["bullish"].days == 2
    assert summary.baseline["bullish"].hits == 0
    assert summary.baseline["bearish"].rate_pct == 50
    assert summary.baseline["bearish"].difference_pp == 0
    first, second = summary.yearly_performance
    assert (first.year, second.year) == (2024, 2025)
    assert first.partial and second.partial
    assert first.directions["bullish"].incorrect == 1
    assert first.directions["bearish"].incorrect == 1
    assert second.directions["bearish"].correct == 1
    assert second.directions["bearish"].unresolved == 2
    assert second.directions["bearish"].baseline.hits == 1


def test_empty_year_and_legacy_summary():
    start, end = date(2024, 12, 31), date(2025, 1, 7)
    summary, _ = aggregate([], ["bullish"])
    legacy = summary.model_dump()
    assert "baseline" not in legacy and "yearly_performance" not in legacy
    assert Summary.model_validate(legacy).model_dump() == legacy
    market_context(summary, [], {start: 100, end: 110}, {start}, ["bullish"], start, end, 7, 0)
    assert summary.baseline["bullish"].rate_pct == 100
    assert summary.baseline["bullish"].difference_pp is None
    assert summary.yearly_performance[1].directions["bullish"].baseline.rate_pct is None


def test_snapshot_and_direction_scope(client, db):
    seed(client)
    saved = submit(client, catalog(client, "3.1.5"), 2, directions=["bullish"])
    summary = saved["summary"]
    assert list(summary["baseline"]) == ["bullish"]
    assert summary["baseline"]["bullish"]["days"] == saved["counts"]["bullish"]["eligible_days"] - 7
    assert len(summary["yearly_performance"]) == 1
    client.app.state.fetch = lambda *_: pytest.fail("Snapshot required")
    assert client.get(RUN + "/" + saved["id"]).json()["summary"] == summary
    assert replay(db, UUID(saved["id"]))[1].model_dump() == summary


def test_sketch_excluded(client):
    client.app.state.settings.matching_engine_version = "3.1.5"
    sid = create(client)["id"]
    put(client, sid).raise_for_status()
    saved = run(client, sid).raise_for_status().json()
    assert "baseline" not in saved["summary"]
    assert "yearly_performance" not in saved["summary"]


def test_archive_all_18_patterns_across_three_horizons(client):
    folder = os.getenv("BACKSKETCH_OHLC_DIR")
    if not folder:
        pytest.skip("Set BACKSKETCH_OHLC_DIR to the private T35 archive")
    client.app.state.fetch = frozen_source(Path(folder), lambda *_: pytest.fail("Expected T35"))
    with (ROOT / "docs/historis-3.1.5.csv").open() as f:
        reference = {
            (row["pattern"], int(row["horizon_days"])): row
            for row in csv.DictReader(f)
            if row["scope"] == "full"
        }
    assert len(reference) == 54
    for strategy in catalog(client, "3.1.5").values():
        for horizon in (7, 14, 30):
            saved = (
                run(
                    client,
                    strategy["id"],
                    directions=["bullish", "bearish"],
                    start_date="2022-01-01",
                    end_date="2025-12-31",
                    horizon_days=horizon,
                    similarity_threshold=85,
                )
                .raise_for_status()
                .json()
            )
            summary = saved["summary"]
            years = summary["yearly_performance"]
            assert [y["year"] for y in years] == [2022, 2023, 2024, 2025]
            # T35 omits 2022-05-23. Do not fill it or mark the year complete.
            assert [y["year"] for y in years if y["partial"]] == [2022]
            for side, pattern in strategy["patterns"].items():
                ref = reference.pop((pattern["rule_type"], horizon))
                base = summary["baseline"][side]
                annual = [y["directions"][side] for y in years]
                for key in ("found", "correct", "evaluated", "unresolved"):
                    assert sum(a[key] for a in annual) == summary[side][key] == int(ref[key])
                for key in ("days", "hits"):
                    assert sum(a["baseline"][key] for a in annual) == base[key]
                    assert base[key] == int(ref["baseline_" + key])
                assert base["rate_pct"] == float(ref["baseline_pct"])
                diff = ref["difference_pp"]
                assert base["difference_pp"] == (float(diff) if diff else None)
    assert not reference
