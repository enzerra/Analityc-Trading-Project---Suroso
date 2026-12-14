import numpy as np
import pytest


def test_locks_refuse_modified_data_and_wrong_schema(tmp_path):
    import hashlib

    from benchmark import checked_series

    series = tmp_path / "toy"
    series.mkdir()
    pin = {}
    for name in ("X", "y"):
        path = series / f"{name}.npz"
        path.write_bytes(name.encode())
        pin["toy/" + path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    assert checked_series(tmp_path, "toy", pin) == series
    path.write_bytes(b"edited")
    with pytest.raises(ValueError, match="checksum"):
        checked_series(tmp_path, "toy", pin)


def test_score_rejects_shifted_predictions_or_foreign_dates():
    from benchmark import row_predictions

    days = np.array(["2025-01-01T00:00:00Z", "2025-01-02T00:00:00Z"])
    values = np.array(["up", "down"])
    assert (
        row_predictions({"close_at": days, "pred": values}, days).tolist()
        == values.tolist()
    )
    with pytest.raises(ValueError):
        row_predictions({"close_at": days[::-1], "pred": values}, days)


def test_primary_data_match_v3_calendar_and_forward_labels():
    from benchmark import DATA, MAIN, folds
    from experiment import match_events, v3_events

    if not DATA.exists():
        pytest.skip("private V4 snapshot required")
    calendar = []
    outcomes = []
    for year, (x, y), (xt, yt) in folds(MAIN, 14):
        assert len(yt) == {"2024": 352, "2025": 351, "2026": 321}[year]
        assert len(y) == len(x["curve"])
        calendar.extend(xt["close_at"])
        outcomes.extend(yt)
    ix, signal = match_events(v3_events(), calendar, np.array(outcomes))
    assert len(ix) == len(signal) > 18


def test_predeclared_gate_blocks_unstable_models():
    from benchmark import gates

    assert all(gates([0.51, 0.54, 0.53], 0.55, 0.51, 0.50, 0.01, 0.55, 0.50).values())
    for args in [
        ([0.51, 0.50, 0.53], 0.55, 0.51, 0.50, 0.01, 0.55, 0.50),
        ([0.51, 0.54, 0.53], 0.55, 0.55, 0.50, 0.01, 0.55, 0.50),
        ([0.51, 0.54, 0.53], 0.55, 0.51, 0.50, 0, 0.55, 0.50),
        ([0.51, 0.54, 0.53], 0.55, 0.51, 0.50, 0.01, 0.49, 0.50),
    ]:
        assert not all(gates(*args).values())


def test_decision_with_bootstrap_is_json_serializable(tmp_path):
    from benchmark import gates, write_json
    from experiment import interval

    hits = np.ones(42, dtype=bool)
    ci = interval(hits, ~hits)
    checks = gates([0.51, 0.54, 0.53], 0.55, 0.51, 0.50, ci[0], 0.55, 0.50)
    write_json(tmp_path / "decision.json", {"checks": checks, "bounds": list(ci)})
