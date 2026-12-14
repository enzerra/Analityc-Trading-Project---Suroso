"""Expanding retrospective folds. Retain dates for audit, never as a model feature."""

import numpy as np

from dataset import HORIZONS


def walk_forward(series, horizon=14):
    if horizon not in HORIZONS:
        raise ValueError("Choose a 7, 14 or 30 day horizon")
    with (
        np.load(series / "X.npz", allow_pickle=False) as x,
        np.load(series / "y.npz", allow_pickle=False) as y,
    ):
        if not np.array_equal(x["close_at"], y["close_at"]):
            raise ValueError("Unaligned features and targets")
        block = x["block"]
        features = {k: x[k] for k in x.files if k != "block"}
        target = y[f"direction_{horizon}d"]
        valid = y[f"status_{horizon}d"] == "ok"

    def select(mask):
        return {name: col[mask] for name, col in features.items()}, target[mask]

    train = valid & (block == "train")
    for year in ("2024", "2025", "2026"):
        test = valid & (block == year)
        if not train.any() or not test.any():
            raise ValueError(f"Empty training or evaluation block before/in {year}")
        yield year, select(train), select(test)
        train |= test
