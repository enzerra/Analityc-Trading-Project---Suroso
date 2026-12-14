from itertools import product

import pytest


def sample_rows():
    from benchmark import ALL, MODELS, PERIODS, YEARS
    from publish import BASELINES

    for series, horizon, year, model in product(
        ALL, PERIODS, YEARS, MODELS + BASELINES
    ):
        yield {
            "series": series,
            "days": str(horizon),
            "year": year,
            "model": model,
            "n": "100",
            "correct": "55",
            "flat": "0",
            "accuracy": "0.55",
            "balanced": "0.55",
        }


def test_complete_results_only():
    from publish import index_results

    rows = list(sample_rows())
    assert len(index_results(rows)) == 1008
    for broken in (rows[1:], rows + [rows[0]], rows[1:] + [rows[-1]]):
        with pytest.raises(ValueError):
            index_results(broken)


def test_report_keeps_development_choice_and_explains_scope():
    from publish import render

    rows = list(sample_rows())
    for row in rows:
        if row["model"] == "XGBoost" and row["year"] == "2026":
            row.update(accuracy="1.0", balanced="1.0", correct="100")
        elif row["model"] == "RandomForest" and row["year"] != "2026":
            row.update(balanced="0.56")
    decision = {
        "selected_2024_2025": "RandomForest",
        "v3_events_in_period": 20,
        "matched_v3_events": 18,
        "delta_accuracy_vs_majority_2026": 0,
        "paired_bootstrap_95": [-0.04, 0.03],
        "eligible_for_future_shadow_trial": False,
        "checks": {"positive_lower_bound": False},
    }
    matched = [
        {"year": "all", "model": m, "n": "18", "correct": "9", "accuracy": "0.5"}
        for m in ("V3", "RandomForest")
    ]
    matched.append(
        {"year": "2026", "model": "V3", "n": "4", "correct": "1", "accuracy": "0.25"}
    )
    summary = render(rows, decision, matched)
    assert "**Random Forest**" in summary
    assert "55/100" in summary
    assert "18 dari 20" in summary
    assert "| 2026 | V3 | 1/4 |" in summary
    assert "−4,00" in summary and "+3,00" in summary
    assert "mencakup nol" in summary
    assert "selalu turun" in summary
    assert "belum lolos" in summary
    assert "V3 tetap aktif" in summary
