"""Pilih satu profil untuk kedua arah pada v2 dev dan segel sebelum replay."""

import csv
import json
from dataclasses import asdict
from itertools import product
from pathlib import Path

from ..hs03 import calibrate as prior
from ..hs03.panels import base, chart, questions, v2
from ..study import digest, fingerprint, scores
from .detector import RULES, Profile, proposals, select

HERE = Path(__file__).parent
OUT = prior.OUT.parent / "hs04"
LOCK = OUT / "profile.json"
SEAL = OUT / "profile.sha256"
GRID = tuple(Profile(*row) for row in product((0.25, 0.50, 0.75), (0.05, 0.10, 0.15), (0.22, 0.28)))


def save(name, rows):
    with (OUT / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def signature():
    return prior.hashes(
        [
            HERE / "calibrate.py",
            HERE / "detector.py",
            OUT / "PROTOCOL.md",
            prior.LOCK,
            prior.OUT / "proof.json",
            OUT / "grid.csv",
            OUT / "stability.csv",
        ]
    )


def locked():
    prior.locked()
    data = json.loads(LOCK.read_bytes())
    if (
        digest(LOCK) != SEAL.read_text().strip()
        or data["sources"] != signature()
        or data["profile"] != asdict(GRID[data["index"]])
    ):
        raise ValueError("Segel HS-04 berubah")
    return Profile(**data["profile"])


def choose(dev):
    predictions = []
    for cfg in GRID:
        pairs = []
        for _, c, labels, options in dev:
            found = {(r, d) for r, d, _ in select(options, cfg)}
            pairs.extend(
                (c.asset, r, labels[r], int((r, c.day) in found)) for r in RULES if labels[r] >= 0
            )
        predictions.append(pairs)

    def stats(i, omit=None):
        return [
            scores([(y, z) for a, t, y, z in predictions[i] if t == r and a != omit]) for r in RULES
        ]

    def winner(omit=None):
        return max(range(len(GRID)), key=lambda i: prior.rank(stats(i, omit)))

    chosen = winner()
    save(
        "grid",
        [
            {"index": i, "selected": i == chosen, **asdict(cfg), "rule": r, **s}
            for i, cfg in enumerate(GRID)
            for r, s in zip(RULES, stats(i), strict=True)
        ],
    )
    assets = sorted({c.asset for _, c, _, _ in dev})
    save("stability", [{"omitted_asset": a, "index": winner(a)} for a in assets])
    return chosen


def main():
    if LOCK.exists() or SEAL.exists():
        print(locked())
        return
    prior.locked()
    dev = []
    for key, c, labels in questions(v2(), "dev"):
        x = chart(c.day, c.x)
        dev.append((key, c, labels, tuple(proposals(x, asof=x[-1].close_at))))
    ids = fingerprint([(key, labels) for key, _, labels, _ in dev])
    if ids != json.loads(prior.LOCK.read_bytes())["development"]:
        raise ValueError("Panel berbeda dari HS-03")
    idx = choose(dev)
    record = {
        "id": "HS-04",
        "index": idx,
        "profile": asdict(GRID[idx]),
        "sources": signature(),
        "development": ids,
        "n": len(dev),
        "split_before": str(base.CUT),
        "independent": False,
    }
    with LOCK.open("x", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(record, indent=2, sort_keys=True) + "\n")
    with SEAL.open("x", encoding="ascii", newline="\n") as f:
        f.write(digest(LOCK) + "\n")
    print(locked())


if __name__ == "__main__":
    main()
