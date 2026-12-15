"""Robustness to earlier context, block resampling and independent human review."""

import argparse
import json
from datetime import date

import numpy as np

from recognition316.inputs import RULES, archive, day
from recognition316.metrics import save, score

from .ballots import human_vote
from .engine import KEYS, compare_all
from .fit import load_profile
from .panels import DIR, NAMES, PRIVATE, agree, checked


def block(r):
    return date.fromisoformat(r["day"]).toordinal() // 38


def paired(rows):
    counts = {}
    for r in rows:
        y = r["label"]
        if y == -1:
            continue
        slots = counts.setdefault(block(r), [0] * 4)
        for index, key in ((0, "old"), (2, "new")):
            slots[index] += 2 * y * r[key]
            slots[index + 1] += y + r[key]
    n = len(counts)
    if n < 2:
        return None, None
    weights = np.random.default_rng(511).multinomial(n, np.full(n, 1 / n), 1000)
    a, b, c, d = (weights @ np.array(list(counts.values()))).T
    valid = (b > 0) & (d > 0)
    if valid.sum() < 500:
        return None, None
    return tuple(np.quantile(c[valid] / d[valid] - a[valid] / b[valid], [0.025, 0.975]))


def human_labels(cells, a, b):
    if (
        a["source"] != "human"
        or b["source"] != "human"
        or {a["reviewer"], b["reviewer"]} != {"A", "B"}
        or a["packet_sha256"] != b["packet_sha256"]
    ):
        raise ValueError("Two human raters required")
    maps = [
        {
            (v["id"], v["day"], v["pattern"]): {"valid": 1, "invalid": 0, "uncertain": -1}[
                v["status"]
            ]
            for v in form["labels"]
        }
        for form in (a, b)
    ]
    out = []
    for r in cells:
        if r["fold"] == "audit":
            continue
        key = (r["id"], r["day"], r["rule"])
        out.append(
            {k: r[k] for k in ("id", "fold", "day", "rule", "old", "new") if k in r}
            | {"label": agree(*(m.get(key, -1) for m in maps))}
        )
    return out


def comparisons(cells):
    for name in ("test", "dev", "validation", "new", "audit"):
        rows = [r for r in cells if r["fold"] == name or (name == "new" and r["fold"] != "audit")]
        if not rows:
            continue
        for rule in (*NAMES, "micro"):
            sub = rows if rule == "micro" else [r for r in rows if r["rule"] == rule]
            labels = {i: r["label"] for i, r in enumerate(sub)}
            clusters = {i: block(r) for i, r in enumerate(sub)}
            low, high = paired(sub)
            for key in ("old", "new"):
                hits = [i for i, r in enumerate(sub) if r[key]]
                yield {
                    "fold": name,
                    "rule": rule,
                    "engine": key,
                    "cells": len(sub),
                    **score(labels, hits, clusters=clusters),
                    "paired_delta_low": low if key == "new" else None,
                    "paired_delta_high": high if key == "new" else None,
                }


def run(human=False):
    data = json.loads((PRIVATE / "visual.json").read_bytes())
    cells = [r for chart in data for r in chart["details"]]
    if human:
        folder = PRIVATE / "human"
        packet = [r | {"cohort": r["fold"]} for r in checked("new")]
        forms = [
            human_vote(packet, json.loads((folder / f"{user}.json").read_bytes())) for user in "AB"
        ]
        save(folder / "scores.csv", comparisons(human_labels(cells, *forms)))
        return
    save(DIR / "paired.csv", comparisons(cells))
    rows = archive("coinbase_SOL_USD_1d")
    old, new = compare_all(rows, load_profile())
    hits = [{(day(t), RULES[k]) for k, t in collection if k in KEYS} for collection in (old, new)]
    continuous = []
    for r in cells:
        cell = {k: r[k] for k in ("fold", "stratum", "id", "day", "rule", "label")}
        for key, signals in zip(("old", "new"), hits, strict=True):
            cell[key + "_38"] = r[key]
            cell[key] = int((r["day"], r["rule"]) in signals)
        continuous.append(cell)
    save(DIR / "context.csv", continuous)
    save(DIR / "continuous.csv", comparisons(continuous))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--human", action="store_true")
    run(cli.parse_args().human)
