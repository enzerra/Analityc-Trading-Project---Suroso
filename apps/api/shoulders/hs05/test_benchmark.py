"""Periksa segel, pembanding, pemisahan aset dan metrik dari arsip."""

import csv
import json
from collections import Counter
from datetime import date, timedelta

import pytest

from ..hs03.panels import base
from ..study import digest, scores
from .calibrate import LOCK, OUT, locked
from .compare import MODELS, PARENT, PRIMARY, RULES, verify


def read(name):
    with (OUT / (name + ".csv")).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def test_frozen_parents_and_signatures():
    locked()
    proof = json.loads((OUT / "proof.json").read_bytes())
    assert not proof["independent"]
    assert proof["profile"] == digest(LOCK) and min(proof["prefix_and_suffix_checks"]) > 0
    for path, h in (proof["sources"] | proof["outputs"]).items():
        assert digest(base.ROOT / path) == h
    rows = read("decisions")
    assert verify(rows) == proof["matched_old_rows"]
    for r in rows:
        assert r["split"] == r[PARENT[r["rule"]]]
        if r["HS-05"] == "1":
            pivots = [date.fromisoformat(v) for v in r["HS-05_pivots"].split()]
            assert len(pivots) == len(set(pivots)) == 5 and pivots == sorted(pivots)
            assert pivots[-1] < date.fromisoformat(r["D"]) - timedelta(days=int(r["lag"]))
            assert 0 <= int(r["lag"]) <= (0 if r["rule"] == RULES[0] else 2)
    assert Counter(r["model"] for r in read("timing")) == {m: 20 for m in MODELS}


def test_asset_folds():
    oof = read("oof")
    dev = [v for v in read("decisions") if v["panel"] == "dev"]
    assert {(r["case"], r["rule"], r["asset"], r["label"]) for r in oof} == {
        (r["case"], r["rule"], r["asset"], r["label"]) for r in dev
    }
    assert len(oof) == len(dev)
    folds = read("folds")
    assert len({(r["held_out"], r["rule"]) for r in folds}) == len(folds) == 88
    for f in folds:
        test = [r for r in oof if r["asset"] == f["held_out"] and r["rule"] == f["rule"]]
        assert test and all(v["index"] == f["index"] for v in test)
        n = sum(
            v["asset"] != f["held_out"] and v["rule"] == f["rule"] and v["label"] != "-1"
            for v in dev
        )
        assert n == sum(int(f[k]) for k in ("tp", "fp", "fn", "tn"))


def test_exact_day_and_held_out_assets():
    rows = read("decisions")
    used = set()
    dev = {v["asset"] for v in rows if v["panel"] == "dev"}
    assert dev == set(json.loads(LOCK.read_bytes())["assets"])
    for r in rows:
        if r["rule"] == RULES[0] and r["panel"] in ("dev", *PRIMARY, "315"):
            d = date.fromisoformat(r["D"])
            assert d < base.CUT if r["panel"] == "dev" else d - timedelta(days=37) >= base.CUT
            block = {(r["asset"], d - timedelta(days=i)) for i in range(38)}
            assert not used & block
            used.update(block)
    for v in read("metrics"):
        if v["group"] != "all":
            continue
        p = v["panel"]
        if p in ("comparison", "outside", "seen"):
            block = [
                r
                for r in rows
                if r["panel"] in PRIMARY
                and (p == "comparison" or (r["asset"] in dev) == (p == "seen"))
            ]
        else:
            block = [r for r in rows if r["panel"] == p]
        q = [r for r in block if r["rule"] == v["rule"]]
        assert len(q) == int(v["n"]) + int(v["unknown_rows"])
        known = [(int(r["label"]), int(r[v["model"]])) for r in q if r["label"] != "-1"]
        assert len(known) == int(v["n"])
        for k, value in scores(known).items():
            assert v[k] == ("" if value is None else str(value))
        neg = int(v["tn"]) + int(v["fp"])
        if neg:
            assert float(v["fp_per100_neg"]) == pytest.approx(100 * int(v["fp"]) / neg)
        if p == "dev" and v["model"] == "HS-05":
            chosen = next(
                r for r in read("grid") if r["rule"] == v["rule"] and r["selected"] == "True"
            )
            assert all(v[k] == chosen[k] for k in ("tp", "fp", "fn", "tn"))


def test_separate_direction():
    events = read("events")
    for v in read("direction"):
        q = [e for e in events if all(v[k] == e[k] for k in ("model", "rule", "horizon"))]
        assert len(q) == len({e["D"] for e in q}) == int(v["signals"])
        n = int(v["evaluated"])
        assert len(q) == n + int(v["unresolved"])
        for e in q:
            assert date.fromisoformat(e["target"]) - date.fromisoformat(e["D"]) == timedelta(
                days=int(v["horizon"])
            )
        if n:
            assert float(v["accuracy"]) == pytest.approx(
                sum(r["outcome"] == "correct" for r in q) / n
            )


def test_post_replay_coverage_and_deltas():
    rows = read("decisions")
    index = {
        (v["panel"], v["case"], v["rule"], v["D"]): v
        for v in rows
        if v["panel"] in (*PRIMARY, "315", "T35") and v["label"] == "1"
    }
    for v in read("coverage"):
        d = index.pop((v["panel"], v["case"], v["rule"], v["D"]))
        assert int(v["pre_gate"]) >= int(v["accepted"]) >= int(d["HS-05"])
        assert int(v["pre_gate"]) >= int(d["split"])
        assert (v["stage"] == "detected") == (d["HS-05"] == "1")
        assert (v["stage"] == "absent") == (v["pre_gate"] == "0")
        assert (v["stage"] == "gate") == (v["pre_gate"] != "0" and v["accepted"] == "0")
    assert not index
    stats = {(v["panel"], v["rule"], v["model"]): v for v in read("metrics") if v["group"] == "all"}
    for pair in read("paired"):
        p, r = pair["panel"], pair["rule"]
        assert float(pair["f1_delta"]) == pytest.approx(
            float(stats[p, r, "HS-05"]["f1"]) - float(stats[p, r, PARENT[r]]["f1"])
        )
        assert float(pair["low"]) <= float(pair["high"])
        assert 0 < int(pair["valid"]) <= int(pair["repeats"])
