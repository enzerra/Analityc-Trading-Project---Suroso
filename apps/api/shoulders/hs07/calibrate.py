"""Pilih profil bersama dari development lalu kunci sebelum replay panel kecil."""

import json
from collections import Counter
from dataclasses import asdict
from itertools import product

from ..hs03.calibrate import hashes, rank
from ..hs03.panels import base, chart, v2
from ..study import digest, scores
from .detector import Profile, evidence, select
from .panel import HERE, OUT, PANEL, PRIOR, RULES, SEED, SOURCE, development, manifest, parent, save

GRID = tuple(Profile(*parts) for parts in product((0.50, 0.75, 1.0), (1, 3), (True, False)))
LOCK = OUT / "profile.json"
SEAL = OUT / "profile.sha256"


def signature():
    return hashes(
        [
            HERE / "detector.py",
            HERE / "calibrate.py",
            HERE / "panel.py",
            HERE.parents[1] / "uv.lock",
            HERE.parent / "study.py",
            HERE.parent / "hs03/calibrate.py",
            HERE.parent / "hs03/panels.py",
            HERE.parent / "hs05/detector.py",
            parent.HERE / "detector.py",
            parent.LOCK,
            PRIOR,
            SOURCE,
            PANEL,
            OUT / "PROTOCOL.md",
            OUT / "grid.csv",
            OUT / "folds.csv",
            OUT / "oof.csv",
        ]
    )


def locked():
    engine = parent.locked()
    meta = json.loads(LOCK.read_bytes())
    if (
        digest(LOCK) != SEAL.read_text().strip()
        or signature() != meta["sources"]
        or meta["configuration"] != asdict(GRID[meta["index"]])
    ):
        raise ValueError("Segel HS-07 tidak sesuai")
    return engine, GRID[meta["index"]]


def fit(examples, engine):
    _, gates, _ = engine
    rows = []
    for key, c, labels in examples:
        x = chart(c.day, c.x)
        if c.day >= base.CUT:
            raise ValueError("Tumpang tindih dengan periode replay")
        seq = list(evidence(x, engine, asof=x[-1].close_at))
        results = [{r for r, d, *_ in select(seq, gates, cfg) if d == c.day} for cfg in GRID]
        for r in RULES:
            rows.append((key, c.asset, r, labels[r], [int(r in result) for result in results]))

    def stats(i, r, omit=None):
        return scores(
            [(y, values[i]) for _, a, t, y, values in rows if r == t and y >= 0 and a != omit]
        )

    def winner(omit=None):
        def key(i):
            cfg = GRID[i]
            metrics = [stats(i, r, omit) for r in RULES]
            return (
                *rank(metrics),
                sum(v["tp"] for v in metrics),
                -sum(v["fp"] for v in metrics),
                cfg.compensate,
                -cfg.wait,
                -abs(cfg.band - 0.75),
            )

        return max(range(len(GRID)), key=key)

    idx = winner()
    save(
        "grid",
        [
            {"index": i, "selected": i == idx, **asdict(cfg), "rule": r, **stats(i, r)}
            for i, cfg in enumerate(GRID)
            for r in RULES
        ],
    )
    held = {asset: winner(asset) for asset in sorted({r[1] for r in rows})}
    save("folds", [{"held_out": a, "index": v} for a, v in held.items()])
    save(
        "oof",
        [
            {"case": key, "asset": a, "rule": r, "label": y, "index": held[a], "HS-07": z[held[a]]}
            for key, a, r, y, z in rows
        ],
    )
    print("Hasil dev", idx, GRID[idx], [(r, stats(idx, r)) for r in RULES], Counter(held.values()))
    return idx


def main():
    if LOCK.exists() or SEAL.exists():
        print(locked()[1])
        return
    engine = parent.locked()
    manifest()
    dev = development(v2())
    result = fit(dev, engine)
    data = {
        "id": "HS-07",
        "index": result,
        "configuration": asdict(GRID[result]),
        "n_dev": len(dev),
        "split_before": str(base.CUT),
        "seed": SEED,
        "development": json.loads(parent.LOCK.read_bytes())["development"],
        "sources": signature(),
        "independent": False,
    }
    with LOCK.open("x", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(data, sort_keys=True, indent=2) + "\n")
    with SEAL.open("x", encoding="ascii", newline="\n") as f:
        f.write(digest(LOCK) + "\n")
    print(locked()[1])


if __name__ == "__main__":
    main()
