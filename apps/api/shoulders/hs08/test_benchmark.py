"""Hitung ulang skor, hasil pasar dan batas recall dari artefak tanpa cache privat."""

import json
from collections import Counter, defaultdict
from datetime import date, timedelta

import pytest

from ..hs03.panels import base
from ..hs07.panel import HS, IH, PANEL, read
from ..study import digest, scores
from .calibrate import ARCHIVE, GRID, LOCK, OUT, locked, previous
from .compare import MODELS, subsets, verify
from .detector import WEIGHTS


def rows(name):
    return read(OUT / (name + ".csv"))


def proof():
    return json.loads((OUT / "proof.json").read_bytes())


def test_integrity_and_previous_results():
    locked()
    audit = proof()
    assert audit["profile"] == digest(LOCK) and not audit["independent"]
    assert audit["dev_and_small"] == json.loads(ARCHIVE.read_bytes())["datasets"]
    for path, h in (audit["sources"] | audit["outputs"]).items():
        assert digest(base.ROOT / path) == h
    assert verify(rows("decisions")) == audit["baseline_verified"] == 354
    assert Counter(v["model"] for v in rows("timing")) == {"HS-07": 10, "HS-08": 10}
    assert all(
        int(v["charts"]) == audit["sample_n"] == 59 and float(v["ms"]) > 0 for v in rows("timing")
    )


def test_panel_identity_and_no_overlap():
    data = rows("decisions")
    assert Counter(v["panel"] for v in data) == {
        "dev": 176,
        "small": 118,
        "extra": 250,
        "stress": 60,
    }
    assert {(v["case"], r, v[r]) for v in read(PANEL) for r in (HS, IH)} == {
        (v["case"], v["rule"], v["label"]) for v in data if v["panel"] == "small"
    }
    used = set()
    for v in data:
        if v["panel"] == "stress" or v["rule"] != HS:
            continue
        d = date.fromisoformat(v["D"])
        chunk = {(v["asset"], d - timedelta(days=i)) for i in range(38)}
        assert not used & chunk
        used.update(chunk)
        assert d < base.CUT if v["panel"] == "dev" else d - timedelta(days=37) >= base.CUT


def test_calibration_and_excluded_assets():
    folds = {v["held_out"]: int(v["index"]) for v in rows("folds")}
    idx = json.loads(LOCK.read_bytes())["index"]
    assert len(folds) == 44
    dev = {(v["case"], v["rule"]): v for v in rows("decisions") if v["panel"] == "dev"}
    assert len(rows("grid")) == 2 * len(GRID)
    for v in rows("oof"):
        old = dev.pop((v["case"], v["rule"]))
        assert folds[old["asset"]] == int(v["index"]) and old["label"] == v["label"]
        if idx == int(v["index"]):
            assert v["HS-08"] == old["HS-08"]
    assert not dev


def test_scores_and_quota_for_every_candidate():
    _, _, cfg = locked()
    group = defaultdict(list)
    for v in rows("proposals"):
        key = v["panel"], v["case"], v["rule"], v["model"]
        group[key].append(v)
        parts = [float(v[k]) for k in ("form", "duration", "clean", "trend", "breakout", "support")]
        assert all(0 <= x <= 1 for x in parts)
        assert float(v["score"]) == pytest.approx(
            sum(a * b for a, b in zip(parts, WEIGHTS[cfg.recipe], strict=True))
        )
        assert int(v["qualified"]) == int(
            bool(v["accepted"]) and float(v["score"]) >= cfg.threshold
        )
        assert int(v["chosen"]) <= int(v["available"]) <= int(v["qualified"])
        assert set(v["accepted"].split()) <= set(v["branches"].split())
    for v in rows("decisions"):
        for tag, name in (("main", "HS-08"), ("wide", "Wide")):
            opts = group.pop((v["panel"], v["case"], v["rule"], name), [])
            assert len(opts) == len({p["pivots"] for p in opts}) == int(v[tag + "_proposals"])
            assert sum(bool(p["accepted"]) for p in opts) == int(v[tag + "_passed"])
            for stage in ("qualified", "available"):
                assert sum(int(p[stage]) for p in opts) == int(v[tag + "_" + stage])
            picks = [p for p in opts if int(p["chosen"])]
            assert len(picks) == int(v[name]) == int(int(v[tag + "_available"]) > 0)
            if picks:
                assert picks[0]["pivots"] == v[name + "_pivots"]
                assert float(v[tag + "_score"]) == max(
                    float(p["score"]) for p in opts if int(p["available"])
                )
    assert not group


def test_confusion_matrices_and_upper_bounds():
    metrics = {(v["panel"], v["rule"], v["model"]): v for v in rows("metrics")}
    funnel = {(v["panel"], v["rule"], v["model"], v["stage"]): v for v in rows("coverage")}
    for panel, r, block, known in subsets(rows("decisions")):
        for m in MODELS:
            v = metrics.pop((panel, r, m))
            assert int(v["n"]) == len(known) == len(block) - int(v["unknown"])
            z = scores([(int(a["label"]), int(a[m])) for a in known])
            for k, x in z.items():
                if k == "meets":
                    assert v[k] == str(x)
                else:
                    assert v[k] == "" if x is None else float(v[k]) == pytest.approx(x)
            assert int(v["tp"]) == int(v["tp_first"]) + int(v["tp_late"])
        for tag, m in (("main", "HS-08"), ("wide", "Wide")):
            last = len(known)
            for stage in ("proposals", "passed", "qualified", "available"):
                f = funnel.pop((panel, r, m, stage))
                valid = [v for v in known if int(v[tag + "_" + stage])]
                assert int(f["tp"]) == sum(int(v["label"]) for v in valid) <= last
                assert len(valid) == int(f["tp"]) + int(f["fp"])
                last = int(f["tp"])
            assert last == sum(v[m] == v["label"] == "1" for v in known)
    assert not metrics and not funnel


def test_no_relabeling_or_duplicate_heads():
    old = [v for v in read(previous.OUT / "events.csv") if v["model"] == "HS-07"]
    events = rows("events")
    assert [{k: v[k] for k in old[0]} for v in events if v["model"] == "HS-07"] == old
    assert Counter(v["model"] for v in events) == proof()["prefix_and_suffix"]
    seen = set()
    signals = {}
    for v in events:
        p = v["pivots"].split()
        assert len(p) == 5 and sorted(set(p)) == p
        assert p[-1] < v["first_break"] <= v["signal"] <= v["D"]
        d = date.fromisoformat(v["signal"])
        assert (d - date.fromisoformat(v["first_break"])).days <= 1
        assert d + timedelta(days=1) == date.fromisoformat(v["available_at"][:10])
        assert int(v["scored"]) == int(v["signal"] == v["D"])
        key = v["case"], v["rule"], v["model"]
        assert (*key, p[2]) not in seen
        seen.add((*key, p[2]))
        if int(v["scored"]):
            assert key not in signals
            signals[key] = v["pivots"]
    for v in rows("decisions"):
        if v["panel"] == "small":
            for m in ("HS-07", "HS-08"):
                assert signals.pop((v["case"], v["rule"], m), "") == v[m + "_pivots"]
    assert not signals
