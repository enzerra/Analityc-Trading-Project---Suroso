"""Offline regression checks for the historical SOL audit."""

from datetime import date

import pytest
from conftest import ohlc

from app.config import ROOT
from app.market import parse
from app.schemas import DAY
from review.panel import RULES
from scripts.t41_forensics import analyze, decisions, replay, templates

private = pytest.mark.skipif(
    not all((ROOT / ".local/history" / key).exists() for key in ("T35", "T40", "T41")),
    reason="Requires private frozen SOL history",
)


def test_score_and_structure_have_separate_failure_reasons():
    # Scaled shape, right peak 20% below the first relative to the intervening dip.
    values = [95, 104, 110, 105, 100, 105, 108, 103, 98]
    start = date(2023, 1, 1)
    rows = [ohlc(start + i * DAY, p) for i, p in enumerate(values)]
    day = start + 8 * DAY
    result, _ = analyze(parse(rows, start, day), templates()["DT"], "2.0.0", {day: 1})
    assert result[0]["status"] == "FN"
    assert result[0]["stage"] == "simetri"
    assert result[0]["score"] > 85
    assert "20.00%" in result[0]["detail"]
    assert "12.50%" in result[0]["detail"]


def test_unscored_days_and_misclassification_are_never_merged():
    days = [date(2021, 1, i) for i in range(1, 6)]
    labels = dict(zip(days[:4], [1, 0, 1, -1], strict=True))
    result = decisions(labels, {days[1], days[2], days[3], days[4]})
    assert list(result.values()) == ["FN", "FP", "TP", "excluded", "excluded"]


@private
def test_replay_separates_both_one_of_twelve_results_and_audits_all_errors():
    cases, totals = replay()
    touch = next(r for r in cases if r["date"] == date(2023, 4, 19))
    assert touch["stage"] == "garis bahu"
    assert "0.00%" in touch["detail"]
    by_key = {(r["panel"], r["version"], r["code"]): r for r in totals}
    # T35 starts 2025 cold. Carrying over 2024 adds two unscored detections.
    assert by_key["T35", "3.1.5", "all"]["excluded"] == 29
    for panel, version, code, expected in [
        ("T35", "3.1.5", "all", (1, 0, 11, 28)),
        ("T40", "3.1.5", "all", (2, 1, 13, 26)),
        ("T41", "2.0.0", "DT", (1, 0, 11, 563)),
        ("T41", "3.1.5", "DT", (4, 0, 8, 563)),
        ("T41", "3.1.5", "all", (11, 2, 17, 2270)),
    ]:
        row = by_key[panel, version, code]
        assert tuple(row[k] for k in ("TP", "FP", "FN", "TN")) == expected
        errors = [
            r
            for r in cases
            if r["panel"] == panel
            and r["version"] == version
            and r["code"] in (RULES if code == "all" else [code])
            and r["status"] in ("FP", "FN")
        ]
        assert len(errors) == expected[1] + expected[2]
        assert all(r["stage"] and r["detail"] for r in errors)
        if version == "3.1.5":
            assert all(r["swing_stage"] for r in errors if r["status"] == "FN")


@private
def test_visual_limit_is_the_labeled_candle_and_no_uncertain_days_are_plotted():
    from scripts.t41_visual import cases

    items = cases()
    assert len(items) == 58
    assert sum(c["panel"] == "T35" and c["status"] == "FN" for c in items) == 11
    assert {c["date"] for c in items if c["status"] == "FP"} == {
        "2020-11-15",
        "2021-04-16",
        "2026-04-12",
    }
    for c in items:
        days = [b[0] for b in c["bars"]]
        if c["panel"] == "T35" and c["date"].startswith("2025"):
            assert days[0] >= "2025-01-01"
        assert days[-1] == c["date"]
        assert days == sorted(set(days))
        assert set(c["pivots"].split() + c["swing_pivots"].split()) <= set(days)
        assert all(
            len(b) == 5 and b[3] <= min(b[1], b[4]) <= max(b[1], b[4]) <= b[2] for b in c["bars"]
        )
