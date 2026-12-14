"""Independent calendar and target checks for the frozen private development set."""

import json
from pathlib import Path

import numpy as np
from dataset.build import DEST, verify_output
from dataset.folds import walk_forward


def check_series(folder, name):
    interval = {"1h": 1, "4h": 4, "1d": 24}[name.split("_")[-1]]
    with (
        np.load(folder / "candles.npz") as bars,
        np.load(folder / "X.npz") as x,
        np.load(folder / "y.npz") as y,
    ):
        # ISO strings always end in Z. Use integer UTC hours for independent interval checks.
        time = np.array(
            [s[:-1] for s in bars["close_at"]], dtype="datetime64[h]"
        ).astype("i8")
        close = bars["close"]
        assert np.all(np.diff(time) >= interval)
        idx = np.searchsorted(bars["close_at"], x["close_at"])
        np.testing.assert_array_equal(bars["close_at"][idx], y["close_at"])
        assert (idx >= 33).all() and (time[idx] - time[idx - 33] == 33 * interval).all()
        assert len(idx) == np.count_nonzero(time[33:] - time[:-33] == 33 * interval)
        assert not any(k.startswith(("return_", "status_", "direction_")) for k in x)
        assert ((x["curve"] >= 0) & (x["curve"] <= 1)).all()
        for h in (7, 14, 30):
            status = y[f"status_{h}d"]
            change = y[f"return_{h}d"]
            direction = y[f"direction_{h}d"]
            target_time = time[idx] + 24 * h
            pos = np.searchsorted(time, target_time)
            future = target_time > time[-1]
            actual = np.minimum(pos, len(time) - 1)
            boundary = target_time.astype("datetime64[h]").astype(
                "datetime64[Y]"
            ) != time[idx].astype("datetime64[h]").astype("datetime64[Y]")
            boundary &= target_time >= np.datetime64("2024-01-01", "h").astype("i8")
            gap = (time[actual] != target_time) | (actual - idx != 24 * h // interval)
            expected = np.select(
                [future, boundary, gap], ["pending", "boundary", "gap"], default="ok"
            )
            np.testing.assert_array_equal(status, expected)
            valid = status == "ok"
            assert (direction[~valid] == "").all() and np.isnan(change[~valid]).all()
            r = close[actual[valid]] / close[idx[valid]] - 1
            np.testing.assert_allclose(change[valid], 100 * r, atol=1e-10)
            np.testing.assert_array_equal(
                direction[valid], np.where(r > 0, "up", np.where(r < 0, "down", "flat"))
            )
            for year, (train, _), (test, _) in walk_forward(folder, h):
                assert max(train["close_at"]) < year <= min(test["close_at"])
                assert max(test["close_at"]) < str(int(year) + 1)
    return len(idx)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable all checks")
    manifest = verify_output(DEST)
    assert manifest == json.loads(Path(__file__).with_name("manifest.json").read_text())
    count = sum(check_series(DEST / name, name) for name in manifest["series"])
    print(
        "Verified",
        count,
        "rows,",
        count * 3,
        "target slots and",
        len(manifest["series"]) * 9,
        "folds",
    )
