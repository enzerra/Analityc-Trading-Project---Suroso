"""Offline fit, replay, and comparison. Run with the research environment only."""

import csv
import json
import os
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

if __name__ == "__main__":
    os.environ.update(
        OPENBLAS_NUM_THREADS="1",
        MKL_NUM_THREADS="1",
        OMP_NUM_THREADS="2",
        NUMBA_NUM_THREADS="2",
    )

import numpy as np

from experiment import (
    HERE,
    MAIN,
    baselines,
    check_split,
    interval,
    match_events,
    metrics,
    select_model,
    v3_events,
)
from models import MODELS, load, predict, save, train

ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "apps/api"))
from dataset.folds import walk_forward

DATA = ROOT / ".local/datasets/v4"
DEFAULT = ROOT / ".local/models/v4-02"
MANIFEST = json.loads((HERE / "manifest.json").read_bytes())
YEARS = ("2024", "2025", "2026")
PERIODS = (14, 7, 30)
SERIES = (MAIN, "coinbase_SOL_USD_1d", "coinbase_SOL_USD_4h", "coinbase_SOL_USD_1h")
ALL = (*SERIES, *sorted(set(MANIFEST["series"]) - set(SERIES)))


def checked_series(data, name, pins):
    for file in ("X.npz", "y.npz"):
        key = f"{name}/{file}"
        if sha256((data / key).read_bytes()).hexdigest() != pins[key]:
            raise ValueError(f"Input checksum changed: {key}")
    return data / name


def folds(name, horizon):
    source = checked_series(DATA, name, MANIFEST["sha256"])
    for year, training, test in walk_forward(source, horizon):
        check_split(training[0]["close_at"], test[0]["close_at"], horizon, year)
        yield year, training, test


def row_predictions(archive, days):
    if not np.array_equal(archive["close_at"], days):
        raise ValueError("Different test dates")
    return archive["pred"]


def write_json(path, data):
    path.write_text(
        json.dumps(data, indent=2, allow_nan=False, sort_keys=True) + "\n",
        encoding="utf8",
        newline="",
    )


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run_id():
    recipe = (
        "PROTOCOL-ML.md",
        "models.py",
        "experiment.py",
        "benchmark.py",
        "requirements-win-py312.txt",
        "manifest.json",
        "../../apps/api/dataset/__init__.py",
        "../../apps/api/dataset/folds.py",
    )
    return sha256(
        b"".join((HERE / name).read_bytes().replace(b"\r\n", b"\n") for name in recipe)
    ).hexdigest()


def fit_series(out, name, model, horizon):
    destination = out / name / model / f"{horizon}d"
    if destination.exists():
        if json.loads((destination / "meta.json").read_bytes())["recipe"] != run_id():
            raise ValueError("Use a new output directory for a different recipe")
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as work:
        staging = Path(work) / "folds"
        staging.mkdir()
        meta = {
            "recipe": run_id(),
            "series": name,
            "model": model,
            "horizon": horizon,
            "folds": {},
        }
        for year, (x, y), (xt, _) in folds(name, horizon):
            estimator = train(model, x, y)
            labels = predict(estimator, xt)
            info = {
                "fit_rows": int((y != "flat").sum()),
                "last_input": str(x["close_at"][-1]),
                "first_test": str(xt["close_at"][0]),
                "test_rows": len(labels),
            }
            if name == MAIN:
                path = staging / f"{year}.pkl"
                info["model_sha256"] = save(estimator, path)
                restored = load(path, info["model_sha256"])
                np.testing.assert_array_equal(predict(restored, xt), labels)
                del restored
            del estimator
            archive = staging / f"{year}.npz"
            np.savez_compressed(archive, close_at=xt["close_at"], pred=labels)
            info["pred_sha256"] = sha256(archive.read_bytes()).hexdigest()
            meta["folds"][year] = info
        write_json(staging / "meta.json", meta)
        staging.rename(destination)
    print("Fitted", name, model, horizon, "days, 3 years", flush=True)


def read_predictions(out, name, model, horizon, year, x, replay):
    folder = out / name / model / f"{horizon}d"
    meta = json.loads((folder / "meta.json").read_bytes())
    if (meta["series"], meta["model"], meta["horizon"], meta["recipe"]) != (
        name,
        model,
        horizon,
        run_id(),
    ):
        raise ValueError("Mixed runs or inconsistent recipe")
    info = meta["folds"][year]
    path = folder / f"{year}.npz"
    if sha256(path.read_bytes()).hexdigest() != info["pred_sha256"]:
        raise ValueError("Changed prediction archive")
    with np.load(path, allow_pickle=False) as saved:
        pred = row_predictions(saved, x["close_at"])
    if replay and name == MAIN:
        estimator = load(folder / f"{year}.pkl", info["model_sha256"])
        np.testing.assert_array_equal(predict(estimator, x), pred)
    return pred


def gates(balanced, accuracy, momentum, majority, low, matched, v3):
    return {
        "balanced_above_half_each_year": min(balanced) > 0.5,
        "beats_both_2026": accuracy > max(momentum, majority),
        "positive_lower_bound": low > 0,
        "not_worse_on_v3_dates": matched >= v3,
    }


def summarize_primary(forecasts):
    perf = {
        (m, year): metrics(y, labels[m])
        for year, (_, y, labels) in forecasts.items()
        for m in MODELS
    }
    pick = select_model({k: v["balanced"] for k, v in perf.items()})
    days, actual, labels = forecasts["2026"]
    if not np.all(
        np.diff(days.astype("U10").astype("datetime64[D]")) == np.timedelta64(1, "D")
    ):
        raise ValueError("Resampling needs a consecutive daily grid")
    ci = interval(labels[pick] == actual, labels["majority"] == actual)
    records = v3_events()
    joined = []
    paired = []
    for year, (days, y, preds) in forecasts.items():
        ix, v3 = match_events(records, days, y)
        if not len(ix):
            continue
        same = {k: p[ix] for k, p in preds.items()}
        same["V3"] = v3
        paired.append((y[ix], same))
        joined.extend(
            {"year": year, "model": m, **metrics(y[ix], p)} for m, p in same.items()
        )
    y = np.concatenate([a for a, _ in paired])
    combined = {
        m: metrics(y, np.concatenate([p[m] for _, p in paired])) for m in paired[0][1]
    }
    joined.extend({"year": "all", "model": m, **s} for m, s in combined.items())
    scores = {k: metrics(actual, p)["accuracy"] for k, p in labels.items()}
    checks = gates(
        [perf[pick, year]["balanced"] for year in YEARS],
        scores[pick],
        scores["momentum20"],
        scores["majority"],
        ci[0],
        combined[pick]["accuracy"],
        combined["V3"]["accuracy"],
    )
    decision = {
        "primary": MAIN,
        "horizon_days": 14,
        "selected_2024_2025": pick,
        "development_balanced": {
            m: (perf[m, "2024"]["balanced"] + perf[m, "2025"]["balanced"]) / 2
            for m in MODELS
        },
        "delta_accuracy_vs_majority_2026": scores[pick] - scores["majority"],
        "paired_bootstrap_95": list(ci),
        "v3_events_in_period": sum(
            date_to_close_year(d) in YEARS for d, _, _ in records
        ),
        "matched_v3_events": len(y),
        "checks": checks,
        "eligible_for_future_shadow_trial": all(checks.values()),
        "production": False,
        "recipe": run_id(),
    }
    return decision, joined


def date_to_close_year(day):
    from datetime import timedelta

    return str((day + timedelta(days=1)).year)


def report(out, names, replay=False):
    results = []
    primary = {}
    for name in names:
        for horizon in PERIODS:
            for year, (x, y), (xt, yt) in folds(name, horizon):
                predictions = baselines(y, xt["change_20_pct"])
                for model in MODELS:
                    predictions[model] = read_predictions(
                        out, name, model, horizon, year, xt, replay
                    )
                for m, p in predictions.items():
                    results.append(
                        {
                            "series": name,
                            "days": horizon,
                            "year": year,
                            "model": m,
                            "train_nonflat": int((y != "flat").sum()),
                            **metrics(yt, p),
                        }
                    )
                if name == MAIN and horizon == 14:
                    primary[year] = (xt["close_at"], yt, predictions)
    if primary:
        decision, matched = summarize_primary(primary)
        write_csv(out / "v3_comparison.csv", matched)
        write_json(out / "decision.json", decision)
        print(json.dumps(decision, indent=2))
    write_csv(out / "scores.csv", results)
    print(len(results), "evaluation rows in", out)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["train", "report", "replay"])
    parser.add_argument("--out", type=Path, default=DEFAULT)
    parser.add_argument("--series", nargs="+", choices=[*ALL, "all"], default=[MAIN])
    parser.add_argument("--models", nargs="+", choices=MODELS, default=MODELS)
    args = parser.parse_args()
    names = ALL if "all" in args.series else args.series
    if args.action == "train":
        for name in names:
            for model in args.models:
                for horizon in PERIODS:
                    fit_series(args.out, name, model, horizon)
    else:
        report(args.out, names, replay=args.action == "replay")


if __name__ == "__main__":
    main()
