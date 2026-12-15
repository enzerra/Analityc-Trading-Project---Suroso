"""Audit pemisahan fase, tanggal, ambang, hash dan penghitungan panel kecil."""

import json
from collections import Counter, defaultdict
from datetime import date, timedelta

import pytest

from ..hs03.panels import base
from ..study import digest, scores
from .calibrate import LOCK, locked
from .compare import MODELS, verify
from .panel import HS, IH, OUT, PANEL, SOURCE, read, sample


def rows(name):
    return read(OUT / (name + ".csv"))


def test_identity_and_provenance():
    locked()
    proof = json.loads((OUT / "proof.json").read_bytes())
    assert not proof["independent"] and proof["profile"] == digest(LOCK)
    assert verify(rows("decisions")) == proof["baseline_verified"] == 294
    for path, h in (proof["sources"] | proof["outputs"]).items():
        assert digest(base.ROOT / path) == h
    assert Counter(v["model"] for v in rows("timing")) == {"HS-06": 10, "HS-07": 10}
    assert all(int(v["charts"]) == proof["sample_n"] == 59 for v in rows("timing"))


def test_selection_blind_to_results_and_complete():
    source = read(SOURCE)
    minimal = [
        {k: v[k] for k in ("panel", "case", "rule", "label", "D", "asset", "group")} for v in source
    ]
    expected = sample(reversed(minimal))
    assert [{k: str(z) for k, z in v.items()} for v in expected] == read(PANEL)
    assert len({v["case"] for v in expected}) == 59
    positive = {
        (v["case"], v["rule"])
        for v in source
        if v["panel"] in ("314", "v2-test") and v["label"] == "1"
    }
    assert positive == {(v["case"], r) for v in expected for r in (HS, IH) if v[r]}
    assert Counter(v["group"] for v in expected if v[HS] == v[IH] == 0) == {
        "random": 10,
        "challenge": 20,
    }
    assert {(v["case"], r, v[r]) for v in expected for r in (HS, IH)} == {
        (v["case"], v["rule"], int(v["label"])) for v in rows("decisions") if v["panel"] == "small"
    }


def test_no_overlap_and_oof():
    selected = json.loads(LOCK.read_bytes())["index"]
    held = {v["held_out"]: v["index"] for v in rows("folds")}
    assert len(held) == 44
    used = set()
    dev = {}
    for v in rows("decisions"):
        if v["panel"] == "stress":
            continue
        t = date.fromisoformat(v["D"])
        if v["panel"] == "dev":
            assert t < base.CUT
            dev[v["case"], v["rule"]] = v
        else:
            assert t - timedelta(days=37) >= base.CUT
        if v["rule"] == HS:
            span = {(v["asset"], t - timedelta(days=i)) for i in range(38)}
            assert not used & span
            used.update(span)
    for v in rows("oof"):
        ref = dev.pop((v["case"], v["rule"]))
        assert v["index"] == held[v["asset"]] and v["label"] == ref["label"]
        if int(v["index"]) == selected:
            assert v["HS-07"] == ref["HS-07"]
    assert not dev


def test_metrics_recomputed_without_unknowns():
    decisions = rows("decisions")
    for v in rows("metrics"):
        p, r, m = v["panel"], v["rule"], v["model"]
        assert m in MODELS
        group = [a for a in decisions if a["panel"] == p and a["rule"] == r]
        known = [a for a in group if a["label"] != "-1"]
        assert len(known) == int(v["n"]) == len(group) - int(v["unknown"])
        s = scores([(int(a["label"]), int(a[m])) for a in known])
        for k, n in s.items():
            if k == "meets":
                assert v[k] == str(n)
            else:
                assert v[k] == "" if n is None else float(v[k]) == pytest.approx(n)
        if m in ("HS-06", "HS-07"):
            on_time = sum(a["label"] == a[m] == "1" and a["lag" + m[-2:]] == "0" for a in known)
            assert int(v["tp_first_break"]) == on_time == s["tp"] - int(v["tp_follow_up"])


def test_events_exact_date_and_head_once():
    proof = json.loads((OUT / "proof.json").read_bytes())
    events = rows("events")
    assert Counter(v["model"] for v in events) == proof["prefix_and_suffix"]
    seen = set()
    signals = {}
    for v in events:
        p = v["pivots"].split()
        assert p == sorted(set(p)) and len(p) == 5
        assert p[-1] < v["first_break"] <= v["signal"] <= v["D"]
        assert date.fromisoformat(v["available_at"][:10]) == date.fromisoformat(
            v["signal"]
        ) + timedelta(days=1)
        assert int(v["scored"]) == int(v["signal"] == v["D"])
        key = v["case"], v["rule"], v["model"]
        assert (*key, p[2]) not in seen
        seen.add((*key, p[2]))
        if v["scored"] == "1":
            assert key not in signals
            signals[key] = v["pivots"]
    for v in rows("decisions"):
        if v["panel"] == "small":
            for m in ("HS-06", "HS-07"):
                p = signals.pop((v["case"], v["rule"], m), "")
                assert v[m + "_pivots"] == p and bool(p) == bool(int(v[m]))
    assert not signals


def test_funnel_matches_final_signal():
    _, cfg = locked()
    groups = defaultdict(list)
    for v in rows("proposals"):
        groups[v["panel"], v["case"], v["rule"]].append(v)
        if v["chosen"] == "1":
            assert v["timing"] and not v["earlier_head"] and int(v["scales"]) > 0
            assert v["filter"] in ("core", "compensated")
            assert int(v["lag"]) <= cfg.wait
    for v in rows("decisions"):
        opts = groups.pop((v["panel"], v["case"], v["rule"]), [])
        assert len({a["pivots"] for a in opts}) == len(opts)
        assert sum(int(a["original"]) for a in opts) == int(v["n06"])
        assert sum(bool(a["timing"]) for a in opts) == int(v["n07"])
        assert sum(int(a["chosen"]) for a in opts) == int(v["HS-07"])
    assert not groups
