import numpy as np
import pytest


def make_inputs(n):
    rng = np.random.default_rng(19)
    x = {
        k: rng.normal(size=n)
        for k in (
            "change_1_pct",
            "change_20_pct",
            "rsi14",
            "atr14_pct",
            "macd_pct",
            "signal_pct",
            "histogram_pct",
            "volatility20_pct",
            "volume_ratio",
        )
    }
    x["curve"] = rng.random((n, 32)).astype("f4")
    x["close_at"] = np.arange(n)
    x["return_14d"] = rng.random(n)
    return x


def test_whitelist_hides_targets_and_dates():
    from models import matrix

    x = make_inputs(40)
    original = matrix(x)
    assert original.shape == (40, 41)
    x["close_at"][:] = 0
    x["return_14d"][:] = 0
    np.testing.assert_array_equal(matrix(x), original)
    x["rsi14"][4] = np.nan
    with pytest.raises(ValueError):
        matrix(x)


@pytest.mark.parametrize(
    "name", ["RandomForest", "XGBoost", "LightGBM", "MultiRocketHydra"]
)
def test_real_estimators_learn_two_distinct_shapes_and_reload(name, tmp_path):
    from models import load, predict, save, train

    x = make_inputs(160)
    x["curve"][::2] = np.linspace(0, 1, 32)
    x["curve"][1::2] = np.linspace(1, 0, 32)
    labels = np.array(["up", "down"] * 80)
    labels[0] = "flat"
    model = train(name, x, labels)
    expected = np.array(["up", "down"] * 5)
    sample = make_inputs(10)
    sample["curve"] = x["curve"][:10].copy()
    np.testing.assert_array_equal(predict(model, sample), expected)
    file = tmp_path / "model.pkl"
    checksum = save(model, file)
    np.testing.assert_array_equal(predict(load(file, checksum), sample), expected)
    with pytest.raises(ValueError, match="checksum"):
        load(file, "0" * 64)


def test_no_model_can_fit_a_series_with_only_one_direction():
    from models import train

    with pytest.raises(ValueError):
        train("RandomForest", make_inputs(6), np.array(["up", "flat"] * 3))
