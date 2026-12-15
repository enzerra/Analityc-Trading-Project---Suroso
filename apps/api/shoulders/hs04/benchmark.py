"""Jalankan replay HS-02 sampai HS-04 tanpa mengubah baseline."""

import json
import platform
from subprocess import check_output
from time import perf_counter

import numpy as np

from .. import replay
from ..hs03.benchmark import check
from ..hs03.compare import predict
from ..hs03.panels import base, hold
from ..second import CB, coinbase
from ..study import digest
from .calibrate import HERE, LOCK, OUT, prior, save
from .compare import MODELS, aggregate, artificial, methods, paired, sol_panel, verify, windows
from .detector import RULES


def timing(x, models, runs):
    for i in range(-1, 20):
        for m in MODELS[i % 3 :] + MODELS[: i % 3]:
            t = perf_counter()
            hits = models[m](x)
            ms = 1000 * (perf_counter() - t)
            if {(r, d): a for r, d, a in hits} != runs[m]:
                raise ValueError("Prediksi tidak konsisten")
            if i >= 0:
                yield {"model": m, "run": i + 1, "ms": ms}


def main():
    cfg, models = methods()
    x, labels = replay.sol()
    cb = coinbase()
    rows = list(windows(cfg, models))
    rows.extend(sol_panel(x, labels, cfg, models))
    print("Pasar", len(rows), flush=True)
    rows.extend(artificial(cfg, models))
    count = verify(rows)
    print("Cocok dengan arsip", count, flush=True)
    metrics = list(aggregate(rows))
    for m in metrics:
        if m["panel"] == "comparison" and m["group"] == "all" and m["model"] in MODELS:
            print(m["rule"], m["model"], m["tp"], m["fp"], m["fn"], m["f1"], flush=True)
    outputs = {"decisions": rows, "metrics": metrics, "paired": list(paired(rows))}
    runs = predict(x, models)
    secondary = predict(cb, models)
    ledger = []
    outputs["direction"] = list(replay.direction(x, runs, ledger))
    outputs["events"] = ledger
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
    outputs["crosscheck"] = cross
    checks = [
        check(series, models["HS-04"], pred["HS-04"])
        for series, pred in [(x, runs), (cb, secondary)]
    ]
    print("Prefix dan suffix", checks, flush=True)
    times = list(timing(x, models, runs))
    outputs["timing"] = times
    runtime = {
        m: np.percentile([v["ms"] for v in times if v["model"] == m], [50, 95]).tolist()
        for m in MODELS
    }
    for name, records in outputs.items():
        save(name, records)
    proof = {
        "git_head": check_output(["git", "rev-parse", "HEAD"], cwd=base.ROOT, text=True).strip(),
        "dirty": bool(check_output(["git", "status", "--porcelain"], cwd=base.ROOT)),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "profile": digest(LOCK),
        "sources": prior.hashes(
            [
                HERE / "compare.py",
                HERE / "benchmark.py",
                HERE.parent / "replay.py",
                HERE.parent / "synthetic.py",
                HERE.parent / "second.py",
                prior.HERE / "compare.py",
                prior.HERE / "benchmark.py",
                prior.OUT / "decisions.csv",
                HERE.parents[1] / "recognition316/inputs.py",
                HERE.parents[1] / "app/engine/evaluate.py",
                HERE.parents[1] / "dataset/holdout314.py",
                hold.REF / "inputs.json",
                hold.REF / "pilot.json",
                replay.T35,
                replay.MANIFEST,
                CB / "metadata.json",
                HERE.parents[1] / "uv.lock",
            ]
        ),
        "seeds": [180314, 180315, 314018, 151209, 151231, 41503],
        "t35_dataset": labels["dataset_hash"],
        "archive315": digest(replay.ARCHIVE),
        "t35_cutoff": x[-1].close_at.isoformat(),
        "matched_old_rows": count,
        "median_p95_ms": runtime,
        "prefix_and_suffix_checks": checks,
        "independent": False,
        "outputs": prior.hashes([OUT / (name + ".csv") for name in outputs]),
    }
    (OUT / "proof.json").write_text(
        json.dumps(proof, sort_keys=True, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print(runtime)


if __name__ == "__main__":
    main()
