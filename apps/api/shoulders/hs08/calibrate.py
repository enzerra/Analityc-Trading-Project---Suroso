"""Kalibrasi skor pada development saja. HS-06 dan HS-07 bersifat read-only."""

import csv
import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from ..hs03.calibrate import hashes, rank
from ..hs03.panels import base, chart, v2
from ..hs07 import calibrate as previous
from ..hs07.panel import PANEL, RULES, development
from ..study import digest, scores
from .detector import WEIGHTS, Profile, prepare, select

HERE = Path(__file__).parent
OUT = base.ROOT / "research/shoulders/hs08"
GRID = tuple(Profile(n, s) for n in WEIGHTS for s in (0, *range(40, 81, 5)))
LOCK = OUT / "profile.json"
SEAL = OUT / "profile.sha256"
ARCHIVE = previous.OUT / "proof.json"


def save(name, rows):
    with (OUT / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def check_archive():
    proof = json.loads(ARCHIVE.read_bytes())
    for k, h in (proof["sources"] | proof["outputs"]).items():
        if digest(base.ROOT / k) != h:
            raise ValueError(f"Arsip HS-07 berubah {k}")
    return proof


def signature():
    return hashes(
        [
            HERE / "calibrate.py",
            HERE / "detector.py",
            previous.HERE / "detector.py",
            previous.HERE / "calibrate.py",
            previous.LOCK,
            ARCHIVE,
            PANEL,
            HERE.parent / "hs06/detector.py",
            HERE.parent / "hs05/detector.py",
            HERE.parent / "hs03/panels.py",
            HERE.parent / "hs03/calibrate.py",
            HERE.parent / "detector.py",
            HERE.parent / "study.py",
            HERE.parents[1] / "uv.lock",
            OUT / "PROTOCOL.md",
            OUT / "grid.csv",
            OUT / "folds.csv",
            OUT / "oof.csv",
        ]
    )


def locked():
    engine, clock = previous.locked()
    check_archive()
    meta = json.loads(LOCK.read_bytes())
    if (
        digest(LOCK) != SEAL.read_text().strip()
        or meta["sources"] != signature()
        or asdict(GRID[meta["index"]]) != meta["configuration"]
        or list(WEIGHTS[meta["configuration"]["recipe"]]) != meta["weights"]
    ):
        raise ValueError("Segel profil HS-08 berbeda")
    return engine, clock, GRID[meta["index"]]


def fit(dev, engine, clock):
    rows = []
    for key, c, labels in dev:
        if c.day >= base.CUT:
            raise ValueError("Dev tidak terpisah")
        x = chart(c.day, c.x)
        seq = list(prepare(x, engine, clock, asof=x[-1].close_at))
        outcomes = [
            {r for r, d, out in select(seq, profile) if d == c.day and out.chosen}
            for profile in GRID
        ]
        for r in RULES:
            rows.append((key, c.asset, r, labels[r], [int(r in result) for result in outcomes]))

    def stats(i, r, omit=None):
        return scores([(y, v[i]) for _, a, t, y, v in rows if r == t and y >= 0 and a != omit])

    def winner(omit=None):
        def order(i):
            metrics = [stats(i, r, omit) for r in RULES]
            return (
                *rank(metrics),
                sum(v["tp"] for v in metrics),
                -sum(v["fp"] for v in metrics),
                -GRID[i].threshold,
            )

        return max(range(len(GRID)), key=order)

    idx = winner()
    held = {a: winner(a) for a in sorted({v[1] for v in rows})}
    save(
        "grid",
        [
            {"index": i, "selected": i == idx, **asdict(p), "rule": r, **stats(i, r)}
            for i, p in enumerate(GRID)
            for r in RULES
        ],
    )
    save("folds", [{"held_out": a, "index": i} for a, i in held.items()])
    save(
        "oof",
        [
            {"case": k, "asset": a, "rule": r, "label": y, "index": held[a], "HS-08": v[held[a]]}
            for k, a, r, y, v in rows
        ],
    )
    print("Grid", idx, GRID[idx], Counter(held.values()))
    for r in RULES:
        print(r, stats(idx, r))
    return idx


def main():
    if LOCK.exists() or SEAL.exists():
        print(locked()[2])
        return
    engine, clock = previous.locked()
    check_archive()
    dev = development(v2())
    idx = fit(dev, engine, clock)
    data = {
        "id": "HS-08",
        "index": idx,
        "configuration": asdict(GRID[idx]),
        "weights": WEIGHTS[GRID[idx].recipe],
        "n_dev": len(dev),
        "split_before": str(base.CUT),
        "development": json.loads(previous.LOCK.read_bytes())["development"],
        "sources": signature(),
        "independent": False,
    }
    with LOCK.open("x", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(data, sort_keys=True, indent=2) + "\n")
    with SEAL.open("x", encoding="ascii", newline="\n") as f:
        f.write(digest(LOCK) + "\n")
    print(locked()[2])


if __name__ == "__main__":
    main()
