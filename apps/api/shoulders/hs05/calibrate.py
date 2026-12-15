"""Validasi per aset di v2 dev. Segel profil per jenis sebelum replay."""

import csv
import json
from dataclasses import asdict
from itertools import product
from pathlib import Path

from ..calibrate import locked as second
from ..hs03.calibrate import hashes, rank
from ..hs03.panels import base, chart, questions, v2
from ..hs04 import calibrate as fourth
from ..study import digest, fingerprint, scores
from .detector import HS, IH, OPEN, Gate, Settings, select, stream

HERE = Path(__file__).parent
OUT = base.ROOT / "research/shoulders/hs05"
LOCK = OUT / "profile.json"
SEAL = OUT / "profile.sha256"


def engines():
    return (*second(), fourth.locked())


def grid(rule):
    values = product(
        (0.10, 0.20, 0.30),
        (0.25, 0.35, 0.45),
        (0.25, 0.35),
        (0.35, 0.50) if rule == HS else (0.35,),
    )
    return (OPEN, *(Gate(*q) for q in values))


def save(name, rows):
    with (OUT / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def signature():
    return hashes(
        [
            HERE / "detector.py",
            HERE / "calibrate.py",
            HERE.parents[1] / "uv.lock",
            OUT / "PROTOCOL.md",
            OUT / "grid.csv",
            OUT / "folds.csv",
            OUT / "oof.csv",
            fourth.LOCK,
            fourth.OUT / "proof.json",
            fourth.OUT / "decisions.csv",
            fourth.prior.HERE / "calibrate.py",
            fourth.prior.HERE / "panels.py",
        ]
    )


def locked():
    eng = engines()
    meta = json.loads(LOCK.read_bytes())
    if digest(LOCK) != SEAL.read_text().strip() or meta["sources"] != signature():
        raise ValueError("Segel HS-05 berubah")
    cfg = Settings(*(grid(r)[meta["index"][r]] for r in (HS, IH)))
    if asdict(cfg) != meta["profile"]:
        raise ValueError("Profil HS-05 tidak cocok")
    return eng, cfg


def train(dev, rule, assets, table, folds, oof):
    settings = grid(rule)
    data = []
    for key, c, labels, events in dev:
        subset = [item for item in events if item[0] == rule]
        outcomes = [
            int(any(d == c.day for _, d, _ in select(subset, Settings(g, g)))) for g in settings
        ]
        data.append((key, c.asset, labels[rule], outcomes))

    def stats(i, omit=None):
        return scores([(y, z[i]) for _, a, y, z in data if y >= 0 and a != omit])

    def choose(omit=None):
        def order(i):
            g = settings[i]
            s = stats(i, omit)
            return (*rank([s]), s["recall"] or 0, g.lead, g.clarity, -g.skew, -g.retracement)

        return max(range(len(settings)), key=order)

    chosen = choose()
    table.extend(
        {"rule": rule, "index": i, "selected": i == chosen, **asdict(g), **stats(i)}
        for i, g in enumerate(settings)
    )
    for asset in assets:
        winner = choose(asset)
        folds.append({"rule": rule, "held_out": asset, "index": winner, **stats(winner, asset)})
        for key, a, y, z in data:
            if a == asset:
                oof.append(
                    {
                        "case": key,
                        "asset": a,
                        "rule": rule,
                        "index": winner,
                        "label": y,
                        "parent": z[0],
                        "prediction": z[winner],
                    }
                )
    return chosen


def main():
    if LOCK.exists() or SEAL.exists():
        print(locked()[1])
        return
    eng = engines()
    dev = []
    for key, c, labels in questions(v2(), "dev"):
        x = chart(c.day, c.x)
        dev.append((key, c, labels, list(stream(x, eng, asof=x[-1].close_at))))
    ids = fingerprint([(k, y) for k, _, y, _ in dev])
    if ids != json.loads(fourth.LOCK.read_bytes())["development"]:
        raise ValueError("Panel dev berubah")
    assets = sorted({c.asset for _, c, _, _ in dev})
    table, folds, oof = [], [], []
    idx = {r: train(dev, r, assets, table, folds, oof) for r in (HS, IH)}
    for name, rows in [("grid", table), ("folds", folds), ("oof", oof)]:
        save(name, rows)
    cfg = Settings(*(grid(r)[idx[r]] for r in (HS, IH)))
    data = {
        "id": "HS-05",
        "parents": {HS: "HS-02", IH: "HS-04"},
        "index": idx,
        "profile": asdict(cfg),
        "sources": signature(),
        "assets": assets,
        "development": ids,
        "n": len(dev),
        "split_before": str(base.CUT),
        "independent": False,
    }
    with LOCK.open("x", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(data, sort_keys=True, indent=2) + "\n")
    with SEAL.open("x", encoding="ascii", newline="\n") as f:
        f.write(digest(LOCK) + "\n")
    print(locked()[1])


if __name__ == "__main__":
    main()
