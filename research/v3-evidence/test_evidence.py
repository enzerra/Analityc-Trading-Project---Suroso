import csv
from pathlib import Path

import numpy as np
import pytest
from app.engine.matching import dtw


def test_equal_paths_and_production_parity():
    import retrieval as r

    series = np.random.default_rng(3).random((9, 32))
    for template in series[:2]:
        total, steps = dtw(template, series)
        assert np.array_equal(r.elastic(template, series), total / steps)
        for method in r.METHODS:
            assert r.distances(template, template[None, :], method)[0] == 0


def test_penalty_on_warp_and_descriptor_edges():
    import retrieval as r

    ref = np.array([0.0, 0, 1, 1])
    series = np.array([[0.0, 1, 1, 1]])
    assert r.elastic(ref, series)[0] == 0
    assert r.elastic(ref, series, penalty=0.03)[0] == pytest.approx(0.06 / 5)
    shifted = np.array([0.0, 0, 0, 1])
    assert r.elastic(shifted, series, local=True)[0] > 0


def test_window_ranking_and_overlap():
    import retrieval as r

    # Six positions, two apart give IoU 4/8, three apart give 3/9.
    assert r.ranking(np.arange(16), 6) == [0, 3, 6, 9, 12]
    assert r.ranking(np.zeros(16), 6) == [0, 3, 6, 9, 12]
    assert r.overlap(2, 0, 6) == 0.5
    assert r.overlap(0, 7, 6) == 0


def test_frozen_v2_counts():
    import votes

    rows = votes.compute()
    reference = Path(__file__).resolve().parents[1] / "pre-v3" / "sol.csv"
    with reference.open() as source:
        old = {
            r["panel"]: r
            for r in csv.DictReader(source)
            if r["selector"] == "LOCAL" and r["tolerance"] == "0.125"
        }
    assert len(rows) == 28
    for row in rows:
        assert row["hits"] == row["TP"] + row["FP"] + row["unscored"]
        if row["model"] == "V2":
            for col in ("TP", "FP", "FN", "TN", "correct14", "available14", "unscored"):
                assert row[col] == int(old[row["panel"]][col])
            if row["panel"] == "T41":
                assert row["lo"] == row["hi"] == 0


def test_hs_unchanged_and_voting():
    import votes

    assert not votes.accept("ALL2", "IH", False, True, True, True)
    assert votes.accept("ANY", "HS", True, False, False, False)
    assert votes.accept("ALL2", "DB", False, True, False, True)
    assert not votes.accept("BOTH", "DT", True, True, False, True)
    assert votes.accept("ANY", "DB", False, False, True, False)


def test_double_diagnosis_rejects_late_breaks():
    from audit import diagnose

    assert diagnose([9, 4, 7, 4, 8], "DB") == "pass"
    assert diagnose([9, 4, 7, 4, 7], "DB") == "no_break"
    assert diagnose([9, 4, 7, 4, 8, 9], "DB") == "late"
    assert diagnose([9, 4, 7, 5, 8], "DB") == "asymmetric"
    assert diagnose([4, 9, 6, 9, 5], "DT") == "pass"


def test_retrieval_tables():
    import retrieval as r

    base = Path(__file__).parent
    with (base / "retrieval_by_target.csv").open() as f:
        detail = list(csv.DictReader(f))
    with (base / "retrieval.csv").open() as f:
        summary = list(csv.DictReader(f))
    assert len(summary) == 12 and len(detail) == 36
    for row in summary:
        cases = [
            v
            for v in detail
            if (v["duration"], v["model"]) == (row["duration"], row["model"])
        ]
        assert {v["target"] for v in cases} == set(r.TARGETS)
        for case in cases:
            assert (
                0
                <= int(case["strict1"])
                <= int(case["strict5"])
                <= int(case["hit5"])
                <= 150
            )
            assert int(case["strict1"]) <= int(case["hit1"]) <= int(case["hit5"])
        for key in ("hit1", "hit5", "strict1", "strict5"):
            assert float(row[key]) == pytest.approx(
                sum(int(v[key]) for v in cases) / 450
            )


def test_random_order_control():
    from controls import random_hits

    assert random_hits(1, 3, 0, 50) == (1, 1)
    first, five = random_hits(6, 1, 2, 1200)
    assert 0.12 < first < 0.22
    assert 0.78 < five < 0.88
