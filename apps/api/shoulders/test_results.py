"""Uji evaluasi terhadap label, tanggal dan arsip yang sudah tersedia."""

import csv
import json
from datetime import date

import pytest

from .calibrate import PROFILE, locked
from .detector import RULES
from .review import grade
from .study import OUT, digest, scores


def read(name):
    with (OUT / name).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def test_two_reviewers():
    decisions = [{"case_id": "u", "rule": r, "detected": "1"} for r in RULES]
    points = {f"p{i}": i + 8 for i in range(1, 6)}
    a = [{**r, **points, "reviewer": "A", "label": "Y"} for r in decisions]
    b = [{**r, "reviewer": "B"} for r in a]
    b[1]["label"] = "?"
    hs, inv = grade(a, b, decisions)
    assert hs["tp"] == 1 and inv["unsure"] == 1 and inv["precision"] is None
    with pytest.raises(ValueError):
        grade(a, a, decisions)
    with pytest.raises(ValueError):
        grade(a, b, decisions[:1])
    with pytest.raises(ValueError):
        grade(a, b + b, decisions)


def test_baseline_and_316_parity():
    prior = read("../recognition316/metrics.csv")
    for r in read("metrics02.csv"):
        if (
            r["group"] != "all"
            or r["panel"] not in ("315", "T35")
            or r["model"] not in ("3.1.5", "recognition316")
        ):
            continue
        panel = "holdout315" if r["panel"] == "315" else "T35"
        engine = "baseline" if r["model"] == "3.1.5" else "candidate"
        (prev,) = [
            x
            for x in prior
            if x["panel"] == panel and x["engine"] == engine and x["rule"] == r["rule"]
        ]
        assert all(r[k] == prev[k] for k in ("n", "tp", "fp", "fn", "tn"))


def test_integrity_and_labels():
    locked()
    proof = json.loads((OUT / "proof02.json").read_bytes())
    assert digest(PROFILE) == proof["profile"] and proof["prefix"] == proof["suffix"] > 0
    assert not proof["independent_market"]
    for name, h in proof["evidence"].items():
        assert digest(OUT / name) == h
    rows = read("decisions02.csv")
    keys = {(r["panel"], r["case"], r["rule"], r["D"]) for r in rows}
    assert len(rows) == len(keys)
    for m in read("metrics02.csv"):
        group = [
            r
            for r in rows
            if r["panel"] == m["panel"]
            and r["rule"] == m["rule"]
            and m["group"] in ("all", r["group"])
            and int(r["label"]) >= 0
        ]
        stats = scores([(int(r["label"]), int(r[m["model"]])) for r in group])
        assert all(str(stats[k]) == m[k] for k in ("tp", "fp", "fn", "tn", "meets"))


def test_separate_directions():
    events = read("events02.csv")
    for r in events:
        assert (date.fromisoformat(r["target"]) - date.fromisoformat(r["D"])).days == int(
            r["horizon"]
        )
        assert (date.fromisoformat(r["available_at"][:10]) - date.fromisoformat(r["D"])).days == 1
        assert all(d < r["D"] for d in r["anchors"].split())
    for row in read("direction02.csv"):
        matches = [r for r in events if all(r[k] == row[k] for k in ("rule", "model", "horizon"))]
        assert len({r["D"] for r in matches}) == len(matches) == int(row["signals"])
        assert sum(r["outcome"] == "correct" for r in matches) == int(row["correct"])
