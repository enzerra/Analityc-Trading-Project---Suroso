"""Replay one version on the same 38 daily candles the reviewer saw."""

import argparse
from datetime import UTC, datetime, time, timedelta
from pathlib import Path

import numpy as np

from app.engine.matching import scan
from app.engine.presets import METHOD_PROFILES
from app.engine.rules import V3_DOUBLE
from app.market import Bar
from dataset import expand18 as ex
from dataset import holdout314 as fresh
from dataset import labels18 as lab
from dataset.sample18 import ROOT, RULES, WIDTH
from scripts.audit_legacy import templates


def detect(case, pattern, version="3.1.3"):
    bars = []
    for j, (o, h, l, c) in enumerate(case.x):
        d = case.day - timedelta(days=WIDTH - 1 - j)
        bars.append(
            Bar(
                date=d,
                close_at=datetime.combine(d + timedelta(days=1), time(), UTC),
                open=o,
                high=h,
                low=l,
                close=c,
                price=c,
            )
        )
    hits, _ = scan(
        bars, pattern, 85, "dtw", double_rules=V3_DOUBLE, preset=METHOD_PROFILES[version]
    )
    return any(hit.confirmation_date == case.day for hit in hits)


def count(labels, found):
    keys = [(a, b) for a, b in zip(labels, found, strict=True) if a in (0, 1)]
    return tuple(keys.count(pair) for pair in ((1, True), (0, True), (1, False), (0, False)))


def metrics(tp, fp, fn, tn):
    return (
        tp / (tp + fp) if tp + fp else None,
        tp / (tp + fn) if tp + fn else None,
        2 * tp / (2 * tp + fp + fn) if tp + fp + fn else None,
    )


def run(output, *, holdout=False, version="3.1.3"):
    if holdout:
        ref, out = fresh.paths(holdout)
        cases = fresh.sample(holdout)
        y, states = lab.pilot(cases, ref / "pilot.json")
        tag = "holdout-" + holdout
    else:
        old, new = ex.expanded()
        y, states = ex.labels(old, new)
        cases = old + new
        ref, out, tag = ex.REF, ex.OUT, "labels18-02"
    meta = lab.verify(out / "pilot", cases, y, states, "pilot", version=tag)
    if meta != lab.read(ref / "manifest.json"):
        raise ValueError("Label archive does not match frozen pilot")
    folder = ROOT / ".local/methods"
    if lab.read(folder / "audit.json")["engine_version"] != "3.1.3":
        raise ValueError("Expected 3.1.3 demo snapshots")
    patterns = templates(folder, RULES)
    evaluate(cases, y, patterns, output, version)


def evaluate(cases, y, patterns, output, version):
    found = np.zeros(y.shape, dtype=bool)
    detail = [["asset", "date", "split", "group", "rule", "pilot", "detected", "status"]]
    for i, case in enumerate(cases):
        for k in case.ask:
            rule = RULES[k]
            hit = detect(case, patterns[rule], version)
            found[i, k] = hit
            label = y[i, k]
            status = (
                "unsure"
                if label < 0
                else ("TP" if hit else "FN")
                if label == 1
                else ("FP" if hit else "TN")
            )
            detail.append(
                [case.asset, case.day, case.split, case.group, rule, label, int(hit), status]
            )
    summary = [
        ["split", "group", "pattern", "tp", "fp", "fn", "tn", "unsure", "precision", "recall", "f1"]
    ]
    for split in ("dev", "test"):
        for group in ("random", "challenge"):
            mask = np.array([c.split == split and c.group == group for c in cases])
            if not mask.any():
                continue
            for k, name in enumerate([*RULES, "micro"]):
                keep = slice(None) if name == "micro" else k
                labels = y[mask, keep].ravel()
                counts = count(labels, found[mask, keep].ravel())
                row = [
                    split,
                    group,
                    name,
                    *counts,
                    int((labels == -1).sum()),
                    *[None if v is None else round(v, 6) for v in metrics(*counts)],
                ]
                summary.append(row)
                if name == "micro":
                    print(*row)
    output.mkdir(parents=True, exist_ok=True)
    lab.write_csv(output / "details.csv", detail)
    lab.write_csv(output / "benchmark.csv", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--holdout", choices=fresh.PANELS, nargs="?", const="314")
    parser.add_argument("--version", choices=("3.1.3", "3.1.4", "3.1.5"), default="3.1.3")
    args = parser.parse_args()
    folder = fresh.paths(args.holdout)[1] if args.holdout else ex.OUT
    name = "benchmark-" + args.version.replace(".", "")
    run(args.out or folder / name, holdout=args.holdout, version=args.version)
