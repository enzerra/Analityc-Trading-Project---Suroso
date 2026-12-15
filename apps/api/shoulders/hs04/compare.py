"""Replay per D, termasuk ablation. Tidak ada hasil arah dalam input detector."""

import csv
import json
from collections import defaultdict
from dataclasses import replace

import numpy as np

from .. import replay
from ..calibrate import EXTRA, additional
from ..hs03 import compare as old
from ..study import digest, scores
from ..synthetic import STRESS, bars, cases
from .calibrate import locked, prior
from .detector import RULES, proposals, scan, select, threshold

MODELS = ("HS-02", "HS-03", "HS-04")
ABLATIONS = ("fixed", "strict", "base_noise", "base_shoulders")
PRIMARY = ("v2-test", "314")


def methods():
    cfg = locked()
    ref = old.methods()
    return cfg, {
        "HS-02": ref["HS-02"],
        "HS-03": ref["HS-03"],
        "HS-04": lambda x: scan(x, cfg, asof=x[-1].close_at),
    }


def inspect(x, cfg, models):
    runs = old.predict(x, models)
    candidates = list(proposals(x, asof=x[-1].close_at))
    evidence = {(r, d, a): v for r, d, a, v in candidates}
    for m, opt in zip(
        ABLATIONS,
        (
            replace(cfg, adaptive=False),
            replace(cfg, strict=True),
            replace(cfg, allowance=0.0),
            replace(cfg, adjusted=False),
        ),
        strict=True,
    ):
        runs[m] = {(r, d): a for r, d, a in select(candidates, opt)}
    return runs, evidence


def decision(meta, r, d, y, runs, evidence, cfg):
    panel, key, group, asset = meta
    row = replay.row(panel, key, group, r, d, y, runs)
    row["asset"] = asset
    for m in MODELS:
        row[m + "_pivots"] = " ".join(map(str, runs[m].get((r, d), ())))
    anchors = runs["HS-04"].get((r, d))
    v = evidence[r, d, anchors] if anchors else None
    return row | {
        "lag": v.lag if v else None,
        "zone": threshold(v.volatility, cfg) if v else None,
        "gap": v.gaps[-1] if v else None,
        "balance": v.balance if v else None,
        "noise": v.noise if v else None,
    }


def windows(cfg, models):
    used = set()
    for panel, key, group, a, x, labels in old.observations():
        dates = {(a, b.date) for b in x}
        if len(dates) != 38 or dates & used or (x[-1].date - x[0].date).days != 37:
            raise ValueError("Jendela terputus atau overlap")
        used.update(dates)
        runs, ev = inspect(x, cfg, models)
        for r, y in labels.items():
            yield decision((panel, key, group, a), r, x[-1].date, y, runs, ev, cfg)


def sol_panel(x, labels, cfg, models):
    for part in ([b for b in x if b.date.year < 2025], [b for b in x if b.date.year == 2025]):
        runs, ev = inspect(part, cfg, models)
        for r in RULES:
            for b in part:
                d = str(b.date)
                y = 1 if d in labels[r]["positive"] else 0 if d in labels[r]["negative"] else -1
                if y >= 0 or any((r, b.date) in hits for hits in runs.values()):
                    yield decision(("T35", "SOL", "selected", "SOL"), r, b.date, y, runs, ev, cfg)


def artificial(cfg, models):
    for panel, gen in (("stress", cases(STRESS)), ("extra", additional(EXTRA))):
        for r, group, i, y, values in gen:
            x = bars(values)
            runs, ev = inspect(x, cfg, models)
            yield decision((panel, f"{r}-{group}-{i}", group, ""), r, x[-1].date, y, runs, ev, cfg)


def aggregate(rows):
    blocks = defaultdict(list)
    for row in rows:
        panels = [row["panel"]]
        if row["panel"] in PRIMARY:
            panels.append("comparison")
        for p in panels:
            for g in ("all", row["group"]):
                blocks[p, g, row["rule"]].append(row)
    for (p, g, r), block in blocks.items():
        for m in MODELS + ABLATIONS:
            known = [(v["label"], v[m]) for v in block if v["label"] >= 0]
            yield {
                "panel": p,
                "group": g,
                "rule": r,
                "model": m,
                "n": len(known),
                "unknown_rows": len(block) - len(known),
                "unknown_hits": sum(v[m] for v in block if v["label"] < 0),
                **scores(known),
            }


def verify(rows):
    file = prior.OUT / "decisions.csv"
    proof = json.loads((prior.OUT / "proof.json").read_bytes())
    if digest(file) != proof["outputs"][file.relative_to(prior.base.ROOT).as_posix()]:
        raise ValueError("Arsip keputusan lama berubah")

    def trace(entries):
        values = {}
        for v in entries:
            if (
                v["panel"] == "T35"
                and int(v["label"]) < 0
                and not any(int(v[m]) for m in MODELS[:2])
            ):
                continue
            key = (v["panel"], v["case"], v["rule"], v["D"])
            if key in values:
                raise ValueError("Duplikasi kasus")
            values[key] = (
                int(v["label"]),
                v["group"],
                v["asset"],
                *[(int(v[m]), v[m + "_pivots"]) for m in MODELS[:2]],
            )
        return values

    with file.open(encoding="utf8") as f:
        reference = trace(csv.DictReader(f))
    if trace(rows) != reference:
        raise ValueError("Label, keputusan atau pivot baseline berubah")
    return len(reference)


def paired(rows):
    repeats = 5000
    seed = 41503
    for r in RULES:
        block = [v for v in rows if v["rule"] == r and v["panel"] in PRIMARY and v["label"] >= 0]
        for m in MODELS[:2]:
            per_asset = defaultdict(lambda: np.zeros(4, dtype=int))
            for v in block:
                y = v["label"]
                for i, model in enumerate((m, "HS-04")):
                    z = v[model]
                    per_asset[v["asset"]][2 * i : 2 * i + 2] += (2 * y * z, y + z)
            matrix = np.stack([per_asset[a] for a in sorted(per_asset)])
            n = len(matrix)
            weights = np.random.default_rng(seed).multinomial(n, np.full(n, 1 / n), repeats)
            a, b, c, d = (weights @ matrix).T
            ok = (b > 0) & (d > 0)
            lo, hi = (
                np.quantile(c[ok] / d[ok] - a[ok] / b[ok], [0.025, 0.975])
                if ok.any()
                else (None, None)
            )
            a, b, c, d = matrix.sum(axis=0)
            yield {
                "rule": r,
                "old": m,
                "assets": n,
                "seed": seed,
                "repeats": repeats,
                "valid": int(ok.sum()),
                "f1_delta": c / d - a / b if b and d else None,
                "low": lo,
                "high": hi,
            }
