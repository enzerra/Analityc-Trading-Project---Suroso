"""Uji integritas baseline dan penghitungan tahapan yang terpisah."""

import json
from collections import Counter, defaultdict
from dataclasses import replace
from datetime import date, timedelta

import pytest

from ..hs03.panels import base
from ..study import digest, scores
from ..synthetic import bars
from .calibrate import LOCK, OUT, locked, previous
from .compare import MODELS, PRIMARY, STAGES, key_of, read, verify
from .detector import HS, IH, Frame, day_options, select


def rows(name):
    return read(OUT / (name + ".csv"))


def test_sources_and_prefix():
    locked()
    proof = json.loads((OUT / "proof.json").read_bytes())
    assert not proof["independent"]
    assert digest(LOCK) == proof["profile"] and min(proof["prefix_and_suffix_checks"]) > 0
    for path, h in (proof["sources"] | proof["outputs"]).items():
        assert digest(base.ROOT / path) == h
    decisions = rows("decisions")
    assert verify(decisions) == proof["matched_old_rows"]
    assert Counter(v["model"] for v in rows("timing")) == {m: 20 for m in MODELS}
    for v in decisions:
        assert int(v["n06"]) == int(v["n05"]) + int(v["new"]) <= int(v["n_forms"])
        assert int(v["HS-05"]) <= int(v["candidate05"]) <= int(v["candidate06"]) <= int(v["form"])
        assert int(v["HS-06"]) <= int(v["candidate06"])
        if int(v["HS-06"]):
            piv = [date.fromisoformat(p) for p in v["HS-06_pivots"].split()]
            assert len(piv) == len(set(piv)) == 5 and piv == sorted(piv)
            assert 0 <= int(v["lag"]) <= (2 if v["rule"] == IH else 0)
            assert piv[-1] < date.fromisoformat(v["D"]) - timedelta(days=int(v["lag"]))


def test_trace_and_recovery():
    by_key = defaultdict(dict)
    for v in rows("proposals"):
        dest = by_key[key_of(v)]
        assert v["pivots"] not in dest
        assert int(v["candidate06"]) == max(int(v["swing_confirmed"]), int(v["legacy"]))
        assert int(v["chosen"]) <= int(v["candidate06"])
        dest[v["pivots"]] = v
    missing = set()
    for v in rows("decisions"):
        if v["panel"] in PRIMARY:
            opt = by_key.pop(key_of(v), {})
            assert len(opt) == int(v["n_forms"])
            assert sum(int(a["candidate06"]) for a in opt.values()) == int(v["n06"])
            assert sum(int(a["legacy"]) for a in opt.values()) == int(v["n05"])
            assert [k for k, a in opt.items() if int(a["chosen"])] == (
                [v["HS-06_pivots"]] if int(v["HS-06"]) else []
            )
            if v["label"] == "1" and v["candidate05"] == "0":
                missing.add((v["case"], v["rule"], v["D"], v["n06"], v["HS-06"]))
    assert not by_key and len(missing) == 11
    assert missing == {
        (v["case"], v["rule"], v["D"], v["n06"], v["HS-06"]) for v in rows("recovery")
    }


def test_splits_and_folds():
    decisions = rows("decisions")
    used = set()
    for v in decisions:
        if v["panel"] in ("dev", *PRIMARY, "315") and v["rule"] == HS:
            d = date.fromisoformat(v["D"])
            days = {(v["asset"], d - timedelta(days=i)) for i in range(38)}
            assert d < base.CUT if v["panel"] == "dev" else d - timedelta(days=37) >= base.CUT
            assert not days & used
            used.update(days)
    dev = {key_of(v)[1:3]: v for v in decisions if v["panel"] == "dev"}
    folds = {v["held_out"]: v["index"] for v in rows("folds")}
    assert set(folds) == set(json.loads(previous.LOCK.read_bytes())["assets"])
    assert len(folds) == 44 and len(rows("oof")) == len(dev) == 176
    for v in rows("oof"):
        d = dev.pop((v["case"], v["rule"]))
        assert (v["asset"], v["label"], v["index"]) == (d["asset"], d["label"], folds[d["asset"]])
        if int(v["index"]) == json.loads(LOCK.read_bytes())["index"]:
            assert d["n06"] == v["count"]
    assert not dev


def test_score_by_day_excluding_unknown():
    decisions = rows("decisions")
    dev = set(json.loads(previous.LOCK.read_bytes())["assets"])
    control = {v["rule"]: v for v in rows("ablation") if v["variant"] == "full"}
    for v in rows("metrics"):
        p, r, m = v["panel"], v["rule"], v["model"]
        if v["group"] != "all":
            continue
        assert m in STAGES + MODELS
        subset = [
            a
            for a in decisions
            if a["rule"] == r
            and (
                a["panel"] in PRIMARY if p in ("comparison", "seen", "outside") else a["panel"] == p
            )
        ]
        if p in ("seen", "outside"):
            subset = [a for a in subset if (a["asset"] in dev) == (p == "seen")]
        known = [(int(a["label"]), int(a[m])) for a in subset if int(a["label"]) >= 0]
        assert int(v["n"]) == len(known) == len(subset) - int(v["unknown_rows"])
        assert int(v["unknown_hits"]) == sum(int(a[m]) for a in subset if int(a["label"]) < 0)
        for k, z in scores(known).items():
            if k == "meets":
                assert v[k] == (str(z) if m in MODELS else "")
            else:
                assert v[k] == "" if z is None else float(v[k]) == pytest.approx(z)
        if p == "comparison" and m == "candidate06":
            assert all(v[k] == control[r][k] for k in ("tp", "fp", "fn", "tn"))
            assert v["instances"] == control[r]["unique"]


def test_deterministic_swing_tie_and_head_lock():
    eng, gates, cfg = locked()
    x = bars([10, 11, 12, 13, 14, 16, 13, 20, 13, 16, 12])
    d = x[-1].date
    f = dict(day_options(x, eng, cfg))[HS]
    a = next(iter(f.additions.values()))
    b = replace(a, anchors=(a.anchors[0] - timedelta(days=1), *a.anchors[1:]))
    for opts in ((a, b), (b, a)):
        frame = Frame((), set(), {v.anchors: v for v in opts}, {})
        assert list(select([(HS, d, frame), (HS, d + timedelta(days=1), f)], gates)) == [(HS, d, a)]


def test_timing_audit_does_not_shift_labels():
    missed = {(v["case"], v["rule"]): v for v in rows("recovery")}
    matched = set()
    for v in rows("proposals"):
        key = v["case"], v["rule"]
        if v["prior_signal05"]:
            assert v["pivots"].split()[-1] < v["prior_signal05"] < v["D"]
        if key not in missed:
            continue
        check = missed[key]
        assert check["D"] == v["D"] and v["chosen"] == "0"
        if v["prior_signal05"]:
            assert date.fromisoformat(v["D"]) - date.fromisoformat(
                v["prior_signal05"]
            ) == timedelta(days=1)
            assert check["stage"] == "confirmation" and not int(check["n06"])
            matched.add(key)
        if int(v["candidate06"]):
            assert v["rejected_by"] and v["branch_inspected"] == "swing"
    assert len(matched) == 7


def test_direction_ledger_separate_from_recognition():
    events = rows("events")
    for s in rows("direction"):
        sample = [e for e in events if all(e[k] == s[k] for k in ("rule", "model", "horizon"))]
        assert len(sample) == int(s["signals"])
        assert int(s["correct"]) == sum(v["outcome"] == "correct" for v in sample)
        for v in sample:
            d = date.fromisoformat(v["D"])
            assert date.fromisoformat(v["target"]) == d + timedelta(days=int(v["horizon"]))
            assert date.fromisoformat(v["available_at"][:10]) == d + timedelta(days=1)
