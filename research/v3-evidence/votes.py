"""Compare frozen, per-family signals, keeping the V2 neckline rule for shoulders."""

import csv
from datetime import date
from hashlib import sha256
from pathlib import Path

import numpy as np
from study import save

HERE = Path(__file__).resolve().parent
MODELS = ("V2", "LOCAL", "PIP", "DC", "BOTH", "ANY", "ALL2")
PANELS = ("T41", "2022-2024", "2025", "2026")
DOUBLE = {"DB", "DT"}


def accept(model, code, base, local, pip, dc):
    if code not in DOUBLE:
        return base
    return {
        "V2": base,
        "LOCAL": local,
        "PIP": pip,
        "DC": dc,
        "BOTH": pip and dc,
        "ANY": pip or dc,
        "ALL2": sum((local, pip, dc)) >= 2,
    }[model]


def load():
    path = HERE.parent / "pre-v3" / "events.csv"
    if (
        sha256(path.read_bytes()).hexdigest()
        != "0ddc6dca9492a710ab1e2d0bf63567593c5778968de1e413a83f153772a09d8c"
    ):
        raise ValueError("events.csv fingerprint differs")
    tabs = {name: {} for name in PANELS}
    with path.open() as f:
        for r in csv.DictReader(f):
            key = (date.fromisoformat(r["date"]), r["code"])
            row = tabs[r["panel"]].setdefault(
                key, {"label": r["label"], "votes": set()}
            )
            assert row["label"] == r["label"]
            if r["hit"] == "1":
                if "move" in row:
                    assert row["move"] == r["move14"]
                row["move"] = r["move14"]
                row["votes"].add((r["selector"], r["tolerance"]))
    return tabs


def f1(values):
    tp, fp, fn = values.T
    denominator = 2 * tp + fp + fn
    return np.divide(
        2 * tp,
        denominator,
        out=np.full_like(tp, np.nan, dtype=float),
        where=denominator > 0,
    )


def compute():
    result = []
    rng = np.random.default_rng(141)
    days = 615
    starts = rng.integers(0, days, (5000, 22, 1))
    ix = ((starts + np.arange(28)) % days).reshape(5000, -1)[:, :days]
    weights = np.array([np.bincount(row, minlength=days) for row in ix])
    for name, table in load().items():
        for model in MODELS:
            total = {
                "TP": 0,
                "FP": 0,
                "FN": 0,
                "TN": 0,
                "unscored": 0,
                "hits": 0,
                "correct14": 0,
                "available14": 0,
                "always_up14": 0,
                "always_down14": 0,
            }
            timeline = np.zeros((days, 3), dtype=int)
            counts = np.zeros((2, 3), dtype=int)
            for (day, code), row in table.items():
                v = row["votes"]
                hit = accept(
                    model,
                    code,
                    ("LOCAL", "0.125") in v,
                    ("LOCAL", "0.25") in v,
                    ("PIP", "0.25") in v,
                    ("DC", "0.25") in v,
                )
                if hit:
                    total["hits"] += 1
                    if move := row["move"]:
                        total["available14"] += 1
                        total["correct14"] += move == (
                            "up" if code in {"DB", "IH"} else "down"
                        )
                        total["always_up14"] += move == "up"
                        total["always_down14"] += move == "down"
                if row["label"] == "":
                    total["unscored"] += hit
                    continue
                pos = row["label"] == "1"
                category = {
                    (True, True): "TP",
                    (False, True): "FP",
                    (True, False): "FN",
                    (False, False): "TN",
                }[pos, hit]
                total[category] += 1
                if category != "TN":
                    index = ("TP", "FP", "FN").index(category)
                    counts[int(code not in DOUBLE), index] += 1
                    if name == "T41":
                        k = (day - date(2020, 4, 26)).days
                        assert 0 <= k < days
                        timeline[k, index] += 1
            tp, fp, fn = counts.sum(axis=0)
            record = dict(
                panel=name,
                model=model,
                **total,
                precision=tp / (tp + fp) if tp + fp else "",
                recall=tp / (tp + fn),
                f1=2 * tp / (2 * tp + fp + fn),
                double_f1=f1(counts)[0],
                shoulders_f1=f1(counts)[1],
                lo="",
                hi="",
                n_boot="",
            )
            if name == "T41":
                samples = f1(weights @ timeline)
                if model == "V2":
                    baseline = samples
                changes = samples - baseline
                record["lo"], record["hi"] = np.nanquantile(changes, [0.025, 0.975])
                record["n_boot"] = np.isfinite(changes).sum()
            result.append(record)
    return result


if __name__ == "__main__":
    save(HERE / "votes.csv", compute())
