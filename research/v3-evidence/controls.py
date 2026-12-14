"""Post-hoc diagnostics only. Random retrieval and T41 paired comparisons."""

from datetime import date

import numpy as np
from study import save

from retrieval import HERE, TARGETS, gallery, overlap, ranking
from votes import DOUBLE, f1, load


def random_hits(n, width, target, trials=10000):
    rng = np.random.default_rng(142)
    counts = np.zeros(2)
    for _ in range(trials):
        ix = ranking(rng.random(n), width)
        matches = [overlap(i, target, width) >= 0.5 for i in ix]
        counts += (matches[0], any(matches))
    return tuple(counts / trials)


def paired():
    labels = load()["T41"]
    rng = np.random.default_rng(141)
    starts = rng.integers(0, 615, (5000, 22, 1))
    ix = ((starts + np.arange(28)) % 615).reshape(5000, -1)[:, :615]
    weights = np.array([np.bincount(row, minlength=615) for row in ix])
    estimates, scores = {}, {}
    for model in ("LOCAL", "DC", "PIP"):
        for tolerance in ("0.125", "0.25"):
            timeline = np.zeros((615, 3), dtype=int)
            for (day, code), row in labels.items():
                if row["label"] == "":
                    continue
                test = (model, tolerance) if code in DOUBLE else ("LOCAL", "0.125")
                hit = test in row["votes"]
                pos = row["label"] == "1"
                if hit or pos:
                    index = 0 if hit and pos else (1 if hit else 2)
                    timeline[(day - date(2020, 4, 26)).days, index] += 1
            key = model + tolerance
            scores[key] = f1(timeline.sum(axis=0, keepdims=True))[0]
            estimates[key] = f1(weights @ timeline)
    for other, samples in estimates.items():
        diff = estimates["DC0.25"] - samples
        lo, hi = np.nanquantile(diff, [0.025, 0.975])
        yield {
            "control": other,
            "f1": scores[other],
            "dc25_minus_control": scores["DC0.25"] - scores[other],
            "lo": lo,
            "hi": hi,
            "n_boot": np.isfinite(diff).sum(),
        }


if __name__ == "__main__":
    save(HERE / "paired.csv", list(paired()))
    results = []
    for duration in ("months", "center"):
        for code in TARGETS:
            windows, index, width = gallery(code, duration)
            first, five = random_hits(len(windows), width, index)
            results.append(
                {
                    "duration": duration,
                    "target": code,
                    "random1": first,
                    "random5": five,
                }
            )
    save(HERE / "chance.csv", results)
