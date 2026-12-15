"""Replay dengan profil yang disegel. Hanya menulis artefak penelitian HS-08."""

import json
import platform
from collections import Counter
from datetime import timedelta
from subprocess import check_output

import numpy as np

from ..hs03.calibrate import hashes
from ..hs03.panels import base
from ..hs07.benchmark import check, timing
from ..hs07.compare import text_pivots
from ..study import digest, fingerprint
from ..synthetic import STRESS, bars, cases
from .calibrate import HERE, LOCK, OUT, check_archive, locked, previous, save
from .compare import aggregate, blocks, diagnostic, discrimination, inspect, methods, record, verify


def main():
    engine, clock, cfg = locked()
    old_proof = check_archive()
    models = methods(engine, clock, cfg)
    trace = []
    rows = []
    events = []
    samples = []
    check_counts = Counter()
    inputs = []
    small_inputs = []
    for r, kind, i, y, values in cases(STRESS, count=3):
        x = bars(values)
        data = inspect(x, engine, clock, cfg, models)
        rows.append(record(("stress", f"{r}-{kind}-{i}", "", kind), r, y, x, data, cfg, trace))
    print("Stress", len(rows), flush=True)
    for panel, key, asset, group, x, labels in blocks():
        data = inspect(x, engine, clock, cfg, models)
        meta = (panel, key, asset, group)
        ref = (key, labels, fingerprint([(str(b.date), b.open, b.high, b.low, b.close) for b in x]))
        inputs.append(ref)
        if panel != "extra":
            small_inputs.append(ref)
        for r, y in labels.items():
            rows.append(record(meta, r, y, x, data, cfg, trace))
        if panel != "small":
            continue
        runs, results, features = data
        samples.append((x, runs))
        for m, fn in models.items():
            check_counts[m] += check(x, fn, runs[m])
            for (r, d), p in runs[m].items():
                shape = features[r, d][p]
                opt = results[m][r, d].chosen if m == "HS-08" else None
                events.append(
                    {
                        "case": key,
                        "asset": asset,
                        "rule": r,
                        "model": m,
                        "D": str(x[-1].date),
                        "pivots": text_pivots(p),
                        "first_break": str(d - timedelta(days=shape.swing.lag)),
                        "signal": str(d),
                        "available_at": x[(d - x[0].date).days].close_at.isoformat(),
                        "score": opt.components.score(cfg) if opt else None,
                        "scored": int(d == x[-1].date),
                    }
                )
    if fingerprint(small_inputs) != old_proof["datasets"] or len(inputs) != 88 + 184:
        raise ValueError("Kumpulan masukan berubah")
    matched = verify(rows)
    metrics = list(aggregate(rows))
    for v in metrics:
        if v["panel"] in ("small", "full"):
            print(
                v["panel"],
                v["rule"][0],
                v["model"],
                v["tp"],
                v["fp"],
                v["fn"],
                round(v["f1"], 4),
                flush=True,
            )
    times = list(timing(samples, models))
    runtime = {
        m: np.percentile([v["ms"] for v in times if v["model"] == m], [50, 95]).tolist()
        for m in models
    }
    outputs = {
        "decisions": rows,
        "events": events,
        "proposals": trace,
        "timing": times,
        "metrics": metrics,
        "coverage": list(diagnostic(rows)),
        "quality": list(discrimination(rows)),
    }
    for name, data in outputs.items():
        save(name, data)
    proof = {
        "git_head": check_output(["git", "rev-parse", "HEAD"], cwd=base.ROOT, text=True).strip(),
        "dirty": bool(check_output(["git", "status", "--porcelain"], cwd=base.ROOT)),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "seeds": old_proof["seeds"],
        "profile": digest(LOCK),
        "sources": hashes(
            [
                HERE / "compare.py",
                HERE / "benchmark.py",
                previous.HERE / "compare.py",
                previous.HERE / "benchmark.py",
                previous.HERE / "panel.py",
                HERE.parents[1] / "uv.lock",
                HERE.parent / "synthetic.py",
            ]
        ),
        "outputs": hashes([OUT / (name + ".csv") for name in outputs]),
        "dev_and_small": fingerprint(small_inputs),
        "dev_and_full": fingerprint(inputs),
        "baseline_verified": matched,
        "prefix_and_suffix": dict(check_counts),
        "sample_n": len(samples),
        "sample_cutoff": max(x[-1].close_at for x, _ in samples).isoformat(),
        "full_last_D": max(v["D"] for v in rows if v["panel"] in ("small", "extra")),
        "batch_median_p95_ms": runtime,
        "independent": False,
    }
    (OUT / "proof.json").write_text(
        json.dumps(proof, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n"
    )
    print(check_counts, runtime)


if __name__ == "__main__":
    main()
