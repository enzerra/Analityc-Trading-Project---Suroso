"""Standalone CPU estimators. Only load artifacts created by this offline experiment."""

from hashlib import sha256

import numpy as np

from experiment import SEED

MODELS = ("RandomForest", "XGBoost", "LightGBM", "MultiRocketHydra")
INDICATORS = (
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


def matrix(x):
    values = np.column_stack([*(x[name] for name in INDICATORS), x["curve"]]).astype(
        np.float32
    )
    if values.shape[1] != len(INDICATORS) + 32 or not np.isfinite(values).all():
        raise ValueError("Invalid numerical features")
    return values


def trees(name):
    settings = {"random_state": SEED, "n_jobs": 2}
    if name == "RandomForest":
        from sklearn.ensemble import RandomForestClassifier

        return RandomForestClassifier(
            n_estimators=120,
            max_depth=6,
            min_samples_leaf=15,
            max_features="sqrt",
            **settings,
        )
    if name == "XGBoost":
        from xgboost import XGBClassifier

        return XGBClassifier(
            n_estimators=80,
            max_depth=3,
            learning_rate=0.04,
            min_child_weight=8,
            subsample=0.85,
            colsample_bytree=0.8,
            tree_method="hist",
            eval_metric="logloss",
            **settings,
        )
    if name == "LightGBM":
        from lightgbm import LGBMClassifier

        return LGBMClassifier(
            n_estimators=80,
            max_depth=3,
            num_leaves=8,
            learning_rate=0.04,
            min_child_samples=30,
            colsample_bytree=0.8,
            deterministic=True,
            force_col_wise=True,
            verbosity=-1,
            **settings,
        )
    raise ValueError("Unknown model")


def transform(curves, rocket, hydra):
    # Keep random convolution matrices local to each batch on low-memory machines.
    result = None
    for start in range(0, len(curves), 256):
        batch = curves[start : start + 256]
        a = rocket.transform(batch)
        b = hydra.transform(batch)
        if result is None:
            result = np.empty((len(curves), a.shape[1] + b.shape[1]), dtype=np.float32)
        result[start : start + len(batch), : a.shape[1]] = a
        result[start : start + len(batch), a.shape[1] :] = np.sqrt(np.maximum(b, 0))
    return result


def fit_convolutions(curves, labels):
    import torch
    from aeon.transformations.collection.convolution_based import (
        HydraTransformer,
        MultiRocket,
    )
    from sklearn.linear_model import RidgeClassifier
    from sklearn.preprocessing import StandardScaler

    torch.manual_seed(SEED)
    hydra = HydraTransformer(
        n_kernels=8, n_groups=8, n_jobs=2, random_state=SEED, output_type="numpy"
    )
    rocket = MultiRocket(n_kernels=168, n_jobs=2, random_state=SEED)
    hydra.fit(curves)
    rocket.fit(curves)
    features = transform(curves, rocket, hydra)
    scale = StandardScaler(copy=False)
    classifier = RidgeClassifier(alpha=1000.0, solver="lsqr", tol=1e-4, max_iter=100)
    classifier.fit(scale.fit_transform(features), labels)
    return {"estimator": classifier, "rocket": rocket, "hydra": hydra, "scale": scale}


def train(name, x, y):
    keep = y != "flat"
    if set(y[keep]) != {"up", "down"}:
        raise ValueError("Require both training directions")
    target = (y[keep] == "up").astype(np.int32)
    design = matrix(x)[keep]
    if name == "MultiRocketHydra":
        bundle = fit_convolutions(np.ascontiguousarray(design[:, None, -32:]), target)
    else:
        estimator = trees(name)
        estimator.fit(design, target)
        bundle = {"estimator": estimator}
    return {"name": name, "indicators": INDICATORS, **bundle}


def predict(model, x):
    if model["indicators"] != INDICATORS:
        raise ValueError("Feature schema mismatch")
    features = matrix(x)
    if model["name"] == "MultiRocketHydra":
        curves = np.ascontiguousarray(features[:, None, -32:])
        features = model["scale"].transform(
            transform(curves, model["rocket"], model["hydra"])
        )
    if model["name"] == "LightGBM":
        # Use the native binary predictor on the fixed column order used for fit.
        predicted = model["estimator"].booster_.predict(features, num_threads=2) > 0.5
    else:
        predicted = model["estimator"].predict(features)
    return np.where(predicted == 1, "up", "down")


def save(model, path):
    import cloudpickle

    payload = cloudpickle.dumps(model, protocol=5)
    with path.open("xb") as f:
        f.write(payload)
    return sha256(payload).hexdigest()


def load(path, checksum):
    import cloudpickle

    payload = path.read_bytes()
    if sha256(payload).hexdigest() != checksum:
        raise ValueError("Model checksum mismatch")
    return cloudpickle.loads(payload)
