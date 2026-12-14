"""Calendar checks and evaluation for the frozen SOL direction experiment."""

import csv
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EVENTS_SHA = "0ddc6dca9492a710ab1e2d0bf63567593c5778968de1e413a83f153772a09d8c"
SEED = 141
MAIN = "coingecko_SOL_USD_1d"


def check_split(train, test, horizon, year):
    def dates(values):
        ts = np.array([s.removesuffix("Z") for s in values], dtype="datetime64[s]")
        if not len(ts) or np.isnat(ts).any() or not np.all(ts[1:] > ts[:-1]):
            raise ValueError("Empty, duplicate or unsorted fold")
        return ts

    past, future = dates(train), dates(test)
    boundary = np.datetime64(f"{year}-01-01")
    end = np.datetime64(f"{int(year) + 1}-01-01")
    delta = np.timedelta64(horizon, "D")
    if (
        past[-1] + delta >= boundary
        or future[0] < boundary
        or future[-1] + delta >= end
    ):
        raise ValueError("Target reaches outside its time block")


def baselines(train, momentum):
    majority = "up" if np.sum(train == "up") >= np.sum(train == "down") else "down"
    return {
        "always_up": np.full(len(momentum), "up"),
        "always_down": np.full(len(momentum), "down"),
        "majority": np.full(len(momentum), majority),
        "momentum20": np.where(momentum >= 0, "up", "down"),
    }


def metrics(actual, pred):
    if (
        actual.ndim != 1
        or actual.shape != pred.shape
        or not len(actual)
        or not np.isin(actual, ["up", "down", "flat"]).all()
        or not np.isin(pred, ["up", "down"]).all()
    ):
        raise ValueError("Invalid label or prediction array")
    hit = actual == pred
    up, down = actual == "up", actual == "down"
    recall_up = float(hit[up].mean()) if up.any() else None
    recall_down = float(hit[down].mean()) if down.any() else None
    return {
        "n": len(actual),
        "correct": int(hit.sum()),
        "flat": int((actual == "flat").sum()),
        "accuracy": float(hit.mean()),
        "recall_up": recall_up,
        "recall_down": recall_down,
        "balanced": (recall_up + recall_down) / 2 if up.any() and down.any() else None,
        "predicted_up": int((pred == "up").sum()),
    }


def select_model(results):
    models = sorted({model for model, _ in results})
    return max(models, key=lambda m: (results[m, "2024"] + results[m, "2025"]) / 2)


def interval(candidate, reference):
    """Percentile interval for the paired accuracy difference on the 2026 daily grid."""
    n = len(candidate)
    if n < 28 or len(reference) != n:
        raise ValueError("Insufficient paired observations")
    rng = np.random.default_rng(SEED)
    starts = rng.integers(n, size=(5000, (n + 27) // 28, 1))
    ix = ((starts + np.arange(28)) % n).reshape(5000, -1)[:, :n]
    differences = candidate.astype(float) - reference.astype(float)
    low, high = np.quantile(differences[ix].mean(axis=1), [0.025, 0.975])
    return float(low), float(high)


def v3_events():
    raw = (HERE.parent / "pre-v3/events.csv").read_bytes()
    if sha256(raw).hexdigest() != EVENTS_SHA:
        raise ValueError("Changed V3 event archive")
    events = []
    for row in csv.DictReader(raw.decode().splitlines()):
        code = row["code"]
        selected = ("DC", "0.25") if code in ("DB", "DT") else ("LOCAL", "0.125")
        if row["hit"] == "1" and (row["selector"], row["tolerance"]) == selected:
            events.append((date.fromisoformat(row["date"]), code, row["move14"]))
    return sorted(events)


def match_events(events, days, actual):
    lookup = {stamp: i for i, stamp in enumerate(days)}
    indices, signals = [], []
    for day, code, outcome in events:
        at = f"{day + timedelta(days=1)}T00:00:00Z"
        if not outcome or at not in lookup:
            continue
        i = lookup[at]
        if actual[i] != outcome:
            raise ValueError("V3 outcome and V4 label disagree")
        indices.append(i)
        signals.append("up" if code in ("DB", "IH") else "down")
    return np.asarray(indices, dtype=int), np.asarray(signals, dtype=str)
