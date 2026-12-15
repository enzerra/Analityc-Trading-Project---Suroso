"""Replay pasar, regresi, uji kausalitas dan evaluasi arah terpisah."""

import json
import platform
from subprocess import check_output
from time import perf_counter

import numpy as np

from .. import replay
from ..second import CB, coinbase
from ..study import digest
from .calibrate import HERE, LOCK, hashes, save
from .compare import MODELS, PUBLIC, aggregate, artificial, market, methods, predict, t35, verify
from .detector import RULES, WIDTH
from .panels import OUT, base, hold


def check(series, fn, reference):
    if len({(r, idx[2]) for (r, _), idx in reference.items()}) != len(reference):
        raise ValueError("Kepala terulang")
    days = {b.date: i for i, b in enumerate(series)}
    for r, d in reference:
        cut = days[d] + 1
        x = series[:cut]
        expect = {k: a for k, a in reference.items() if k[1] <= d}
        alt = x + [b.model_copy(update={"close": b.close * 3}) for b in series[cut : cut + WIDTH]]
        for sample in (x, alt):
            if {(t, u): v for t, u, v in fn(sample) if u <= d} != expect:
                raise ValueError(f"Prefix berubah {r} {d}")
    return len(reference)


def timing(x, models, runs):
    for i in range(-1, 20):
        for m in MODELS[i % 3 :] + MODELS[: i % 3]:
            start = perf_counter()
            events = models[m](x)
            elapsed = 1000 * (perf_counter() - start)
            if {(r, d): a for r, d, a in events} != runs[m]:
                raise ValueError("Hasil waktu tidak deterministik")
            if i >= 0:
                yield {"model": m, "run": i + 1, "ms": elapsed}


def main():
    models = methods()
    x, labels = replay.sol()
    cb = coinbase()
    rows = list(market(models))
    rows.extend(t35(x, labels, models))
    print("Pasar", len(rows), flush=True)
    rows.extend(artificial(models))
    metrics = list(aggregate(rows))
    count = verify(rows, metrics)
    print("Regresi cocok", count, flush=True)
    save("decisions", rows)
    save("metrics", metrics)
    ledger = []
    runs = predict(x, models)
    secondary = predict(cb, models)
    save("direction", list(replay.direction(x, runs, ledger)))
    save("events", ledger)
    cross = []
    for m in MODELS:
        for rule in RULES:
            a, b = ({d for r, d in source[m] if r == rule} for source in (runs, secondary))
            cross.append(
                {
                    "model": m,
                    "rule": rule,
                    "coingecko": len(a),
                    "coinbase": len(b),
                    "both": len(a & b),
                    "union": len(a | b),
                }
            )
    save("crosscheck", cross)
    checks = [
        check(series, models["HS-03"], pred["HS-03"])
        for series, pred in [(x, runs), (cb, secondary)]
    ]
    print("Prefix dan suffix", checks, flush=True)
    times = list(timing(x, models, runs))
    save("timing", times)
    runtime = {
        m: [float(a) for a in np.percentile([r["ms"] for r in times if r["model"] == m], [50, 95])]
        for m in MODELS
    }
    outputs = [
        OUT / (name + ".csv")
        for name in ("metrics", "decisions", "crosscheck", "direction", "events", "timing")
    ]
    proof = {
        "git_head": check_output(["git", "rev-parse", "HEAD"], cwd=base.ROOT, text=True).strip(),
        "dirty": bool(check_output(["git", "status", "--porcelain"], cwd=base.ROOT)),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "profile": digest(LOCK),
        "sources": hashes(
            [
                HERE / "compare.py",
                HERE / "benchmark.py",
                HERE.parent / "replay.py",
                HERE.parents[1] / "recognition316/inputs.py",
                HERE.parents[1] / "dataset/holdout314.py",
                hold.REF / "inputs.json",
                hold.REF / "pilot.json",
                PUBLIC,
                replay.T35,
                replay.MANIFEST,
                CB / "metadata.json",
                OUT.parent / "decisions02.csv",
            ]
        ),
        "seeds": [180314, 180315, 314018, 151209, 151231],
        "t35_dataset": labels["dataset_hash"],
        "archive315": digest(replay.ARCHIVE),
        "t35_cutoff": x[-1].close_at.isoformat(),
        "matched_old_rows": count,
        "median_p95_ms": runtime,
        "prefix_and_suffix_checks": checks,
        "independent": False,
        "outputs": hashes(outputs),
    }
    (OUT / "proof.json").write_text(
        json.dumps(proof, sort_keys=True, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print(runtime)


if __name__ == "__main__":
    main()
