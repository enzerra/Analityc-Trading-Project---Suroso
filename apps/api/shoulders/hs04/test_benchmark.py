"""Periksa ulang hasil tanpa mengakses data pasar privat atau melakukan tuning."""

import csv
import json
from collections import Counter
from datetime import date, timedelta

import pytest

from ..hs03.panels import base
from ..study import digest, scores
from .calibrate import LOCK, OUT, locked
from .compare import ABLATIONS, MODELS, PRIMARY, paired
from .detector import RULES


def read(name):
    with (OUT / (name + ".csv")).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def test_seal_and_replay():
    locked()
    proof = json.loads((OUT / "proof.json").read_bytes())
    assert proof["profile"] == digest(LOCK)
    assert not proof["independent"] and min(proof["prefix_and_suffix_checks"]) > 0
    assert proof["matched_old_rows"] >= 672 + 1440
    for file, h in (proof["sources"] | proof["outputs"]).items():
        assert digest(base.ROOT / file) == h
    assert Counter(v["model"] for v in read("timing")) == {m: 20 for m in MODELS}


def test_no_overlap_and_lag():
    used = set()
    keys = set()
    for r in read("decisions"):
        key = (r["panel"], r["case"], r["D"], r["rule"])
        assert key not in keys
        keys.add(key)
        end = date.fromisoformat(r["D"])
        if r["panel"] in ("dev", *PRIMARY, "315") and r["rule"] == RULES[0]:
            start = end - timedelta(days=37)
            assert end < base.CUT if r["panel"] == "dev" else start >= base.CUT
            batch = {(r["asset"], start + timedelta(days=i)) for i in range(38)}
            assert batch.isdisjoint(used)
            used.update(batch)
        if r["HS-04"] == "1":
            pivots = [date.fromisoformat(d) for d in r["HS-04_pivots"].split()]
            assert len(pivots) == len(set(pivots)) == 5
            assert sorted(pivots) == pivots
            assert 0 <= int(r["lag"]) <= 2
            assert pivots[-1] < end - timedelta(days=int(r["lag"]))
            assert 0.02 <= float(r["zone"]) <= 0.15
            assert float(r["gap"]) > 0
        else:
            assert r["lag"] == r["zone"] == r["HS-04_pivots"] == ""


def test_metrics_unknowns_and_ablations():
    rows = read("decisions")
    variants = MODELS + ABLATIONS
    for r in rows:
        r["label"] = int(r["label"])
        for m in variants:
            r[m] = int(r[m])
    chosen = {r["rule"]: r for r in read("grid") if r["selected"] == "True"}
    for r in read("metrics"):
        panels = PRIMARY if r["panel"] == "comparison" else [r["panel"]]
        m = r["model"]
        block = [
            v
            for v in rows
            if v["panel"] in panels and v["rule"] == r["rule"] and r["group"] in ("all", v["group"])
        ]
        known = [(v["label"], v[m]) for v in block if v["label"] >= 0]
        assert len(known) == int(r["n"])
        assert int(r["unknown_hits"]) == sum(v[m] for v in block if v["label"] < 0)
        for k, value in scores(known).items():
            assert r[k] == ("" if value is None else str(value))
            if r["panel"] == "dev" and r["group"] == "all" and m == "HS-04":
                assert r[k] == chosen[r["rule"]][k]
    stored = read("paired")
    assert len(stored) == 4
    for r, actual in zip(stored, paired(rows), strict=True):
        for k in ("f1_delta", "low", "high"):
            assert float(r[k]) == pytest.approx(actual[k])


def test_consistent_outcomes():
    rows = read("events")
    for v in read("direction"):
        events = [r for r in rows if all(r[k] == v[k] for k in ("model", "rule", "horizon"))]
        assert len(events) == len({r["D"] for r in events}) == int(v["signals"])
        n = int(v["evaluated"])
        assert n + int(v["unresolved"]) == len(events)
        for r in events:
            assert date.fromisoformat(r["target"]) - date.fromisoformat(r["D"]) == timedelta(
                days=int(r["horizon"])
            )
        if n:
            assert float(v["accuracy"]) == pytest.approx(
                sum(r["outcome"] == "correct" for r in events) / n
            )
