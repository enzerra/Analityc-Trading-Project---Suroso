"""Replay terpisah dari kalibrasi. Gunakan snapshot lama dan panel terkunci."""

import json
import platform
from collections import Counter
from datetime import timedelta
from subprocess import check_output
from time import perf_counter

import numpy as np

from ..hs03.calibrate import hashes
from ..hs03.panels import base, expand, hold, lab
from ..study import digest, fingerprint
from ..synthetic import STRESS, bars, cases
from .calibrate import LOCK, locked
from .compare import aggregate, methods, record, replay, text_pivots, verify
from .panel import HERE, OUT, SEED, blocks, save


def check(x, fn, hits):
    """Cek seluruh sinyal, termasuk bila d adalah candle terakhir."""
    for _, d in hits:
        cut = (d - x[0].date).days + 1
        prefix = x[:cut]
        expected = {k: a for k, a in hits.items() if k[1] <= d}
        suffix = x[cut:]
        if not suffix:
            b = prefix[-1]
            day = timedelta(days=1)
            suffix = [b.model_copy(update={"date": b.date + day, "close_at": b.close_at + day})]
        altered = [
            b.model_copy(
                update={k: getattr(b, k) * 3 for k in ("open", "high", "low", "close", "price")}
            )
            for b in suffix
        ]
        for seq in (prefix, prefix + altered):
            if {(r, t): a for r, t, a in fn(seq) if t <= d} != expected:
                raise ValueError("Sinyal terdahulu berubah")
    return len(hits)


def timing(samples, models):
    for i in range(-1, 10):
        for m in tuple(models) if i % 2 == 0 else tuple(reversed(models)):
            fn = models[m]
            t = perf_counter()
            outputs = [fn(x) for x, _ in samples]
            elapsed = 1000 * (perf_counter() - t)
            for hits, (_, expected) in zip(outputs, samples, strict=True):
                if len(hits) != len(expected[m]) or {(r, d): p for r, d, p in hits} != expected[m]:
                    raise ValueError("Hasil tidak stabil")
            if i >= 0:
                yield {"model": m, "run": i + 1, "charts": len(samples), "ms": elapsed}


def main():
    engine, cfg = locked()
    models = methods(engine, cfg)
    trace = []
    rows = []
    events = []
    samples = []
    inputs = []
    checks = Counter()
    for r, kind, i, y, values in cases(STRESS, count=3):
        x = bars(values)
        meta = ("stress", f"{r}-{kind}-{i}", "", kind)
        result = replay(x, engine, cfg, models)
        rows.append(record(meta, r, y, x, result, engine, cfg, trace))
    print("Stress sintetis", len(rows), flush=True)
    for panel, key, asset, group, x, labels in blocks():
        result = replay(x, engine, cfg, models)
        meta = (panel, key, asset, group)
        inputs.append(
            (key, labels, fingerprint([(str(b.date), b.open, b.high, b.low, b.close) for b in x]))
        )
        for r, y in labels.items():
            rows.append(record(meta, r, y, x, result, engine, cfg, trace))
        if panel != "small":
            continue
        runs, _, frames = result
        samples.append((x, runs))
        for m, fn in models.items():
            checks[m] += check(x, fn, runs[m])
            for (r, d), p in runs[m].items():
                s = frames[r, d][3][p]
                events.append(
                    {
                        "case": key,
                        "asset": asset,
                        "rule": r,
                        "model": m,
                        "D": str(x[-1].date),
                        "pivots": text_pivots(p),
                        "first_break": str(d - timedelta(days=s.swing.lag)),
                        "signal": str(d),
                        "available_at": x[(d - x[0].date).days].close_at.isoformat(),
                        "scored": int(d == x[-1].date),
                    }
                )
    matched = verify(rows)
    metrics = list(aggregate(rows))
    for v in metrics:
        if v["panel"] == "small":
            print(
                v["rule"],
                v["model"],
                v["tp"],
                v["fp"],
                v["fn"],
                v["precision"],
                v["recall"],
                v["f1"],
                flush=True,
            )
    times = list(timing(samples, models))
    runtime = {
        m: np.percentile([v["ms"] for v in times if v["model"] == m], [50, 95]).tolist()
        for m in models
    }
    output = {
        "decisions": rows,
        "proposals": trace,
        "events": events,
        "metrics": metrics,
        "timing": times,
    }
    for name, data in output.items():
        save(name, data)
    proof = {
        "git_head": check_output(["git", "rev-parse", "HEAD"], cwd=base.ROOT, text=True).strip(),
        "dirty": bool(check_output(["git", "status", "--porcelain"], cwd=base.ROOT)),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "independent": False,
        "profile": digest(LOCK),
        "seeds": [180314, 180315, 314018, STRESS, SEED],
        "sources": hashes(
            [
                HERE / "compare.py",
                HERE / "benchmark.py",
                HERE.parent / "synthetic.py",
                base.MANIFEST,
                lab.RESEARCH / "pilot.json",
                expand.REF / "inputs.json",
                expand.REF / "pilot.json",
                hold.REF / "inputs.json",
                hold.REF / "pilot.json",
                HERE.parents[1] / "uv.lock",
            ]
        ),
        "outputs": hashes([OUT / (name + ".csv") for name in output]),
        "datasets": fingerprint(inputs),
        "baseline_verified": matched,
        "prefix_and_suffix": dict(checks),
        "sample_n": len(samples),
        "assets": len({v["asset"] for v in rows if v["panel"] == "small"}),
        "first_D": str(min(x[-1].date for x, _ in samples)),
        "cutoff": max(x[-1].close_at for x, _ in samples).isoformat(),
        "batch_median_p95_ms": runtime,
    }
    (OUT / "proof.json").write_text(
        json.dumps(proof, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n"
    )
    print(checks, runtime)


if __name__ == "__main__":
    main()
