"""Only actual adjudicated cells on D belong in the denominator."""

from datetime import date
from types import SimpleNamespace
from uuid import UUID

import numpy as np
import pytest

from dataset.sample18 import Case
from scripts.benchmark18 import count, detect, metrics


def test_detection_counts_only_d_and_uses_ohlc_for_pin_bar():
    pin = SimpleNamespace(rule_type="bullish_pin_bar", pattern_id=UUID(int=6), direction="bullish")
    x = np.tile([100.0, 103.0, 98.0, 101.0], (38, 1))
    x[-2] = [100, 103, 85, 102]
    c = Case("A", date(2024, 7, 10), "challenge", 8, x)
    assert not detect(c, pin)
    x[-1] = x[-2]
    assert detect(c, pin)


def test_exclude_not_asked_and_ambiguous_even_when_engine_reports_a_signal():
    assert count([1, 1, 0, 0, -1, -2], [True, False, True, False, True, True]) == (1, 1, 1, 1)
    with pytest.raises(ValueError):
        count([0, 1], [True])
    assert metrics(0, 0, 0, 4) == (None, None, None)
    assert metrics(2, 1, 3, 0) == pytest.approx((2 / 3, 2 / 5, 4 / 8))
    assert metrics(0, 0, 2, 4) == (None, 0, 0)


def test_same_panel_compares_both_versions_at_d_without_scoring_unasked(tmp_path):
    import csv

    from dataset.sample18 import RULES
    from scripts import benchmark18 as bench

    patterns = {
        name: SimpleNamespace(
            rule_type=name, pattern_id=UUID(int=i + 1), direction="bullish" if i == 0 else "bearish"
        )
        for i, name in enumerate(RULES[-2:])
    }
    x = np.tile([100.0, 103.0, 98.0, 100.0], (38, 1))
    x[-1] = [100, 107, 87, 104]
    case = Case("A", date(2026, 1, 1), "challenge", 8, x)
    y = np.full((1, 18), -2)
    y[0, -2:] = [1, 0]
    for version, outcome in (("3.1.3", "FN"), ("3.1.4", "TP")):
        folder = tmp_path / version
        bench.evaluate([case], y, patterns, folder, version)
        with (folder / "details.csv").open() as file:
            rows = list(csv.DictReader(file))
        assert [r["status"] for r in rows] == [outcome, "TN"]
        with (folder / "benchmark.csv").open() as file:
            summary = [r for r in csv.DictReader(file) if r["pattern"] == "micro"]
        assert len(summary) == 1 and summary[0]["tn"] == "1"
