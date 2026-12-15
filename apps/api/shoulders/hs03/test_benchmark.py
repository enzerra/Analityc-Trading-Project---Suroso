"""Regresi arsip tanpa memerlukan akses ke OHLC privat."""

import csv
import json
from collections import Counter
from datetime import date, timedelta

import pytest

from ..study import digest, scores
from .calibrate import LOCK, locked
from .compare import MODELS
from .detector import RULES
from .diagnose import geometry, paired
from .panels import OUT, base


def read(name):
    with (OUT / (name + ".csv")).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def test_lock_and_outputs():
    locked()
    proof = json.loads((OUT / "proof.json").read_bytes())
    assert proof["profile"] == digest(LOCK)
    assert not proof["independent"]
    for path, checksum in proof["outputs"].items():
        assert digest(base.ROOT / path) == checksum
    assert min(proof["prefix_and_suffix_checks"]) > 0
    assert Counter(r["model"] for r in read("timing")) == {m: 20 for m in MODELS}


def test_dates_splits_and_metrics():
    rows = read("decisions")
    assert len({(r["panel"], r["case"], r["rule"], r["D"]) for r in rows}) == len(rows)
    occupied = set()
    for r in rows:
        if r["panel"] in ("dev", "v2-test", "314", "315") and r["rule"] == RULES[0]:
            end = date.fromisoformat(r["D"])
            start = end - timedelta(days=37)
            if r["panel"] == "dev":
                assert end < base.CUT
            else:
                assert start >= base.CUT
            block = {(r["asset"], start + timedelta(days=i)) for i in range(38)}
            assert not block & occupied
            occupied.update(block)
    for v in read("metrics"):
        if v["group"] != "all":
            continue
        panels = {"comparison": ["v2-test", "314"], "v2": ["dev", "v2-test"]}.get(
            v["panel"], [v["panel"]]
        )
        block = [r for r in rows if r["panel"] in panels and r["rule"] == v["rule"]]
        pairs = [(int(r["label"]), int(r[v["model"]])) for r in block if r["label"] != "-1"]
        assert len(pairs) == int(v["n"])
        assert sum(int(r[v["model"]]) for r in block if r["label"] == "-1") == int(
            v["unknown_hits"]
        )
        for k, value in scores(pairs).items():
            assert v[k] == ("" if value is None else str(value))


def test_direction_separate():
    events = read("events")
    for s in read("direction"):
        block = [e for e in events if all(e[k] == s[k] for k in ("model", "rule", "horizon"))]
        assert len(block) == int(s["signals"]) == int(s["evaluated"]) + int(s["unresolved"])
        assert len({e["D"] for e in block}) == len(block)
        for e in block:
            assert date.fromisoformat(e["target"]) - date.fromisoformat(e["D"]) == timedelta(
                days=int(s["horizon"])
            )
        n = int(s["evaluated"])
        if n:
            assert float(s["accuracy"]) == pytest.approx(int(s["correct"]) / n)


def test_diagnosis_and_paired():
    rows = read("decisions")
    details = read("diagnosis")
    for r in RULES:
        selected = [
            d
            for d in rows
            if d["panel"] in ("v2-test", "314") and d["rule"] == r and d["label"] != "-1"
        ]
        expected = {
            (d["panel"], d["case"]) for d in selected if d["label"] == "1" and d["HS-03"] == "0"
        }
        misses = [
            d
            for d in details
            if d["panel"] in ("v2-test", "314")
            and d["rule"] == r
            and d["label"] == "1"
            and d["HS-03"] == "0"
        ]
        assert {(d["panel"], d["case"]) for d in misses} == expected
        for d in misses:
            assert (int(d["proposals"]) == 0) == bool(d["no_proposal_detail"])
        for comparison in read("paired"):
            if comparison["rule"] == r:
                calc = paired(selected, comparison["old"])
                assert float(comparison["f1_delta"]) == pytest.approx(calc["f1_delta"])
                assert float(comparison["low"]) == pytest.approx(calc["low"])
                assert float(comparison["high"]) == pytest.approx(calc["high"])


def test_diagnostic_crossing():
    y = [10, 11, 12, 13, 14, 16, 13, 20, 13, 16]
    assert geometry(y + [12]) == "other_filters"
    assert geometry(y + [13]) == "first_cross"
    assert geometry(y + [12, 11]) == "first_cross"
    assert geometry(y + [17]) == "last_step"
