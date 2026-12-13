import csv
from datetime import date
from math import isclose
from pathlib import Path
from types import SimpleNamespace

import pytest

from sol import DAY, METHODS, scan, template


def rows(name):
    with Path(__file__).with_name(name).open() as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize("selector,tol", METHODS)
def test_prefix_and_gap(selector, tol):
    template_vals = [v.p for v in template("DB").points]

    def bars(values):
        return [
            SimpleNamespace(date=date(2021, 1, 1) + i * DAY, price=float(v))
            for i, v in enumerate(values)
        ]

    prefix = bars(template_vals)
    signals = scan(prefix, "DB", selector, tol)
    assert signals == {prefix[-1].date}
    full = bars(template_vals + [8, 7, 999, 5] + template_vals)
    assert {
        day for day in scan(full, "DB", selector, tol) if day <= prefix[-1].date
    } == signals
    assert not scan(prefix[:3] + prefix[4:], "DB", selector, tol)


def test_all_metrics_from_saved_events():
    events = rows("events.csv")
    results = rows("sol.csv")
    assert len(results) == 24
    for result in results + rows("by_rule.csv"):
        sample = [
            e
            for e in events
            if all(
                e[k] == result[k]
                for k in result.keys() & {"panel", "selector", "tolerance", "code"}
            )
        ]
        assert len({(e["date"], e["code"]) for e in sample}) == len(sample)
        tp, fp, fn, tn = [
            sum((e["label"], e["hit"]) == (a, b) for e in sample)
            for a, b in ("11", "01", "10", "00")
        ]
        assert [tp, fp, fn, tn] == [int(result[k]) for k in ("TP", "FP", "FN", "TN")]
        assert int(result["unscored"]) == sum(
            e["label"] == "" and e["hit"] == "1" for e in sample
        )
        if tp + fp:
            assert isclose(float(result["precision"]), tp / (tp + fp))
        else:
            assert result["precision"] == ""
        assert isclose(float(result["recall"]), tp / (tp + fn))
        assert isclose(float(result["f1"]), 2 * tp / (2 * tp + fp + fn))
        if "hits" in result:
            assert int(result["hits"]) == sum(e["hit"] == "1" for e in sample)
            n = tp + fp + fn + tn
            assert (
                n
                == {"T41": 2300, "2022-2024": 23, "2025": 17, "2026": 42}[
                    result["panel"]
                ]
            )
            assert int(result["available14"]) == sum(bool(e["move14"]) for e in sample)
            assert int(result["correct14"]) == sum(
                e["move14"] == ("up" if e["code"] in ("DB", "IH") else "down")
                for e in sample
            )
            for d in ("up", "down"):
                assert int(result["always_" + d + "14"]) == sum(
                    e["move14"] == d for e in sample
                )


def test_dtw_and_method_gate():
    results = rows("sol.csv")

    def score(panel, name, tol, metric):
        item = next(
            r
            for r in results
            if r["panel"] == panel
            and name == r["selector"]
            and tol == float(r["tolerance"])
        )
        return float(item[metric])

    base = ("LOCAL", 0.125)
    for config in METHODS:
        if config == base:
            continue
        eligible = all(
            score("T41", *config, m) > score("T41", *base, m) for m in ("recall", "f1")
        )
        eligible &= score("T41", *config, "precision") >= score(
            "T41", *base, "precision"
        )
        eligible &= all(
            score(p, *config, "f1") >= score(p, *base, "f1")
            for p in ("2022-2024", "2025", "2026")
        )
        assert not eligible
    sketches = rows("sketch.csv")
    assert len(sketches) == 4
    for row in sketches:
        assert int(row["queries"]) == 178800
        sub = [r for r in rows("sketch_by_task.csv") if r["method"] == row["method"]]
        assert len(sub) == 8
        for k in ("top1", "MRR"):
            assert isclose(float(row[k]), sum(float(r[k]) for r in sub) / 8)
        if row["method"] != "DTW":
            assert float(row["delta_p975"]) < 0
