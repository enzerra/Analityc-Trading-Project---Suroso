"""Predeclared per-direction selection. No audit or test predictions here."""

import json
from dataclasses import asdict, replace
from pathlib import Path

from recognition316.metrics import save, score
from scripts.blind316 import freeze

from .ballots import panel, sha
from .engine import DEFAULT, KEYS, PROFILE, Parameters, historical
from .panels import DAY, DIR, NAMES

LOCK = DIR / "profile.json"
PROFILE_SHA256 = "de88f38ed1d7be381662d7f4b205d902dc4a4fac26b62142befae13782e6b4b7"


def choose(train, validation):
    if not validation[0]["positive"]:
        if not train[0]["positive"]:
            return 0
        validation = train
    return max(
        range(len(train)),
        key=lambda j: (validation[j]["f1"] or 0, -validation[j]["fp"], train[j]["f1"] or 0, -j),
    )


def options(k):
    yield "reference", DEFAULT
    if k == 8:
        changes = [("reach", 0.8), ("reach", 1.25)]
    else:
        changes = [
            ("radii", (2,)),
            ("radii", (2, 3, 5)),
            ("mix", 0.0),
            ("mix", 1.0),
            ("width", 0.18),
            ("width", 0.33),
        ]
        changes += (
            [("recovery", 0.20), ("recovery", 0.50), ("sweep", 0.0)]
            if k in (4, 5)
            else [("clearance", 0.0), ("clearance", 0.5), ("momentum", 0.25)]
        )
    for name, value in changes:
        yield f"{name}={value}", replace(DEFAULT, **{name: value})


def bind():
    return {
        n: sha(path)
        for n, path in {
            "engine": Path(__file__).with_name("engine.py"),
            "packet": DIR / "new.json",
            **{x: DIR / f"{x}.tsv" for x in "RS"},
            "protocol": DIR / "PROTOCOL.md",
        }.items()
    }


def load_profile():
    if sha(LOCK) != PROFILE_SHA256:
        raise ValueError("Changed stage 1 profile")
    lock = json.loads(LOCK.read_bytes())
    if lock["inputs"] != bind():
        raise ValueError("Frozen input changed")
    out = {}
    for k, name in zip(KEYS, NAMES, strict=True):
        opt = lock["parameters"][name]
        out[k] = Parameters(**(opt | {"radii": tuple(opt["radii"])}))
    return out


def select_profile(charts):
    if {r["fold"] for r in charts} != {"dev", "validation"}:
        raise ValueError("Development and validation only")
    cfg = PROFILE.copy()
    report = []
    for k, name in zip(KEYS, NAMES, strict=True):
        grid = list(options(k))
        records = {"dev": [], "validation": []}
        for desc, opt in grid:
            hits = []
            labels = {fold: {} for fold in records}
            for r in charts:
                labels[r["fold"]][r["id"]] = r["truth"][k]
                t = r["rows"][-1].time + DAY
                if any(
                    e.state == "CONFIRMED" and e.k == k and e.at == t
                    for e in historical(r["rows"], cfg | {k: opt})
                ):
                    hits.append(r["id"])
            for fold, truth in labels.items():
                records[fold].append(
                    {"rule": name, "fold": fold, "profile": desc, **score(truth, hits)}
                )
        best = choose(records["dev"], records["validation"])
        cfg[k] = grid[best][1]
        for values in records.values():
            for j, row in enumerate(values):
                report.append(row | {"chosen": int(j == best)})
    return cfg, report


def fit():
    cfg, report = select_profile(panel("new", ("dev", "validation")))
    model = {
        "inputs": bind(),
        "parameters": {name: asdict(cfg[k]) for k, name in zip(KEYS, NAMES, strict=True)},
    }
    print("Locked", freeze(LOCK, model))
    save(DIR / "ablation.csv", report)
    if load_profile() != cfg:
        raise ValueError("Lock mismatch")


if __name__ == "__main__":
    fit()
