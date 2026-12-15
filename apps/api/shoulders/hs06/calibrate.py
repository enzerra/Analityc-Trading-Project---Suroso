"""Kalibrasi hanya untuk cakupan kandidat, sebelum validasi retrospektif."""

import json
from dataclasses import asdict
from itertools import product
from pathlib import Path

from ..hs03.calibrate import hashes
from ..hs03.panels import base, chart, questions, v2
from ..hs05 import calibrate as previous
from ..study import digest, fingerprint, scores
from .audit import OUT, save
from .detector import RULES, Profile, day_options

HERE = Path(__file__).parent
GRID = tuple(Profile(*p) for p in product((2, 3), (0.3, 0.4), (0.1, 0.2)))
LOCK = OUT / "profile.json"
SEAL = OUT / "profile.sha256"


def signature():
    return hashes(
        [
            HERE / "detector.py",
            HERE / "calibrate.py",
            HERE / "audit.py",
            HERE.parents[1] / "uv.lock",
            previous.LOCK,
            previous.OUT / "proof.json",
            previous.OUT / "coverage.csv",
            OUT / "PROTOCOL.md",
            OUT / "audit.csv",
            OUT / "grid.csv",
            OUT / "folds.csv",
            OUT / "oof.csv",
        ]
    )


def locked():
    engines, gates = previous.locked()
    meta = json.loads(LOCK.read_bytes())
    if (
        digest(LOCK) != SEAL.read_text().strip()
        or meta["sources"] != signature()
        or json.loads(json.dumps(asdict(GRID[meta["index"]]))) != meta["configuration"]
    ):
        raise ValueError("Segel HS-06 berubah")
    return engines, gates, GRID[meta["index"]]


def choose(dev, eng):
    data = []
    for key, c, labels, x in dev:
        counts = [
            {r: len(f.anchors()) for r, f in day_options(x, eng, cfg, both=True)} for cfg in GRID
        ]
        data.extend((key, c.asset, r, labels[r], [count[r] for count in counts]) for r in RULES)

    def stats(i, r, omit=None):
        pairs = [(y, ns[i]) for _, a, t, y, ns in data if t == r and a != omit and y >= 0]
        return {
            "candidates": sum(n for _, n in pairs),
            **scores([(y, int(n > 0)) for y, n in pairs]),
        }

    def winner(omit=None):
        def rank(i):
            results = [stats(i, r, omit) for r in RULES]
            return (
                min(v["recall"] or 0 for v in results),
                sum(v["tp"] for v in results),
                -sum(v["fp"] for v in results),
                -sum(v["candidates"] for v in results),
            )

        return max(range(len(GRID)), key=rank)

    selected = winner()
    save(
        "grid",
        [
            {
                "index": i,
                "selected": i == selected,
                "span": cfg.span,
                "balance": cfg.balance,
                "tolerance": cfg.tolerance,
                "rule": r,
                **stats(i, r),
            }
            for i, cfg in enumerate(GRID)
            for r in RULES
        ],
    )
    held = {a: winner(a) for a in sorted({a for _, a, _, _, _ in data})}
    save("folds", [{"held_out": a, "index": idx} for a, idx in held.items()])
    save(
        "oof",
        [
            {"asset": a, "case": k, "rule": r, "label": y, "index": held[a], "count": ns[held[a]]}
            for k, a, r, y, ns in data
        ],
    )
    return selected


def main():
    if LOCK.exists() or SEAL.exists():
        print(locked()[2])
        return
    engines, _ = previous.locked()
    dev = [(k, c, y, chart(c.day, c.x)) for k, c, y in questions(v2(), "dev")]
    ids = fingerprint([(k, y) for k, _, y, _ in dev])
    if ids != json.loads(previous.LOCK.read_bytes())["development"]:
        raise ValueError("Dev berubah")
    idx = choose(dev, engines)
    data = {
        "id": "HS-06",
        "index": idx,
        "configuration": asdict(GRID[idx]),
        "sources": signature(),
        "development": ids,
        "n": len(dev),
        "split_before": str(base.CUT),
        "independent": False,
    }
    with LOCK.open("x", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(data, sort_keys=True, indent=2) + "\n")
    with SEAL.open("x", encoding="ascii", newline="\n") as f:
        f.write(digest(LOCK) + "\n")
    print(locked()[2])


if __name__ == "__main__":
    main()
