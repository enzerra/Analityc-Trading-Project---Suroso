from datetime import date

import numpy as np
import pytest


def test_strict_accuracy_counts_flat_as_wrong_for_either_direction():
    from experiment import metrics

    actual = np.array(["up", "up", "up", "down", "flat"])
    pred = np.array(["down", "up", "up", "down", "up"])
    m = metrics(actual, pred)
    assert (m["n"], m["correct"], m["flat"]) == (5, 3, 1)
    assert m["accuracy"] == 0.6
    assert m["balanced"] == pytest.approx((2 / 3 + 1) / 2)
    assert metrics(actual, np.where(pred == "up", "down", "up"))["correct"] == 1
    with pytest.raises(ValueError):
        metrics(actual, np.array(["up"]))
    with pytest.raises(ValueError):
        metrics(actual, actual)


def test_baselines_are_fixed_or_fit_on_preceding_labels_only():
    from experiment import baselines

    b = baselines(np.array(["down", "flat", "down", "up"]), np.array([-2, 0, 1]))
    assert b["majority"].tolist() == ["down"] * 3
    assert b["momentum20"].tolist() == ["down", "up", "up"]
    assert b["always_up"].tolist() == ["up"] * 3
    assert b["always_down"].tolist() == ["down"] * 3


def test_selection_does_not_look_at_last_year():
    from experiment import select_model

    results = {
        ("A", "2024"): 0.60,
        ("A", "2025"): 0.56,
        ("A", "2026"): 0.30,
        ("B", "2024"): 0.50,
        ("B", "2025"): 0.60,
        ("B", "2026"): 1,
    }
    assert select_model(results) == "A"


def test_shifted_v3_alignment_keeps_distinct_events_and_skips_unavailable():
    from experiment import match_events

    events = [
        (date(2025, 1, 1), "DB", "up"),
        (date(2025, 1, 1), "IH", "up"),
        (date(2025, 1, 3), "DT", "down"),
        (date(2025, 1, 6), "HS", ""),
    ]
    days = np.array(
        ["2025-01-01T00:00:00Z", "2025-01-02T00:00:00Z", "2025-01-04T00:00:00Z"]
    )
    ix, directions = match_events(events, days, np.array(["down", "up", "down"]))
    assert ix.tolist() == [1, 1, 2]
    assert directions.tolist() == ["up", "up", "down"]
    with pytest.raises(ValueError):
        match_events(events, days, np.array(["down", "down", "down"]))


def test_temporal_guard_checks_target_timestamp_instead_of_only_inputs():
    from experiment import check_split

    x = np.array(["2024-12-18T00:00:00Z"])
    z = np.array(["2025-01-01T00:00:00Z"])
    check_split(x, z, 7, "2025")
    with pytest.raises(ValueError):
        check_split(x, z, 14, "2025")
    with pytest.raises(ValueError):
        check_split(x, np.repeat(z, 2), 7, "2025")


def test_block_interval_preserves_paired_observations():
    from experiment import interval

    a = np.ones(90, dtype=bool)
    assert interval(a, a) == (0, 0)
    assert interval(a, ~a) == (1, 1)
