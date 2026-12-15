"""Pilih satu konfigurasi bersama, hanya dengan v2 dev. Verifikasi bila sudah ada."""

import csv
import json
from dataclasses import asdict
from itertools import product
from pathlib import Path

from ..calibrate import locked as baseline
from ..study import digest, fingerprint, scores
from .detector import RULES, Profile, proposals, select
from .panels import OUT, base, chart, expand, lab, questions, v2

HERE = Path(__file__).parent
LOCK = OUT / "profile.json"
SEAL = OUT / "profile.sha256"
GRID = tuple(Profile(*t) for t in product((0.20, 0.25), (0.20, 0.30), (0.20, 0.35), (1.0, 1.5)))


def save(name, rows):
    with (OUT / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def hashes(paths):
    return {p.resolve().relative_to(base.ROOT).as_posix(): digest(p) for p in paths}


def signature():
    return hashes(
        [
            HERE / "calibrate.py",
            HERE / "panels.py",
            HERE / "detector.py",
            HERE.parent / "detector.py",
            HERE.parent / "study.py",
            HERE.parents[1] / "uv.lock",
            OUT / "PROTOCOL.md",
            OUT / "grid.csv",
            OUT / "stability.csv",
            OUT.parent / "second.json",
            base.MANIFEST,
            lab.RESEARCH / "pilot.json",
            expand.REF / "pilot.json",
            expand.REF / "inputs.json",
            *[
                HERE.parents[1] / "dataset" / (file + ".py")
                for file in ("sample18", "expand18", "labels18", "sources")
            ],
        ]
    )


def locked():
    baseline()
    meta = json.loads(LOCK.read_bytes())
    if digest(LOCK) != SEAL.read_text().strip() or meta["sources"] != signature():
        raise ValueError("Segel HS-03 berubah")
    return Profile(**meta["profile"])


def rank(stats):
    weakest = min(
        (s[k] or 0) / g
        for s in stats
        for k, g in (("precision", 0.85), ("recall", 0.80), ("f1", 0.82))
    )
    return weakest, min(s["f1"] or 0 for s in stats), min(s["precision"] or 0 for s in stats)


def choose(dev):
    grid = []
    for idx, cfg in enumerate(GRID):
        pairs = []
        for key, c, labels, candidates in dev:
            signals = {(r, d) for r, d, _ in select(candidates, cfg)}
            pairs.extend(
                (c.asset, r, labels[r], int((r, c.day) in signals)) for r in RULES if labels[r] >= 0
            )
        grid.append(pairs)

    def summary(pairs, omit=None):
        return [scores([(y, z) for a, t, y, z in pairs if t == r and a != omit]) for r in RULES]

    def winner(omit=None):
        return max(range(len(GRID)), key=lambda i: rank(summary(grid[i], omit)))

    chosen = winner()
    save(
        "grid",
        [
            dict(index=i, selected=i == chosen, **asdict(GRID[i]), rule=r, **s)
            for i, pairs in enumerate(grid)
            for r, s in zip(RULES, summary(pairs), strict=True)
        ],
    )
    assets = sorted({c.asset for _, c, _, _ in dev})
    save("stability", [{"omitted_asset": a, "index": winner(a)} for a in assets])
    return chosen


def main():
    if LOCK.exists() or SEAL.exists():
        print(locked())
        return
    baseline()
    dev = []
    for key, c, labels in questions(v2(), "dev"):
        bars = chart(c.day, c.x)
        dev.append((key, c, labels, tuple(proposals(bars, asof=bars[-1].close_at))))
    idx = choose(dev)
    meta = {
        "id": "HS-03",
        "index": idx,
        "profile": asdict(GRID[idx]),
        "sources": signature(),
        "development": fingerprint([(key, labels) for key, _, labels, _ in dev]),
        "n": len(dev),
        "split_before": str(base.CUT),
        "independent": False,
    }
    LOCK.write_text(
        json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n"
    )
    SEAL.write_text(digest(LOCK) + "\n", encoding="ascii", newline="\n")
    print(locked())


if __name__ == "__main__":
    main()
