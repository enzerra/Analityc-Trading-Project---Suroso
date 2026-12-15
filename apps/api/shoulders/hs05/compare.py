"""Bandingkan dengan baseline dan kontrol gabungan pada panel terdahulu."""

import csv
import json
from collections import defaultdict
from dataclasses import replace

import numpy as np

from .. import replay
from ..calibrate import EXTRA, additional
from ..hs03.compare import observations, predict
from ..hs04 import compare as previous
from ..study import ratio, scores
from ..synthetic import STRESS, bars, cases
from .calibrate import LOCK, fourth, locked
from .detector import HS, IH, OPEN, RULES, Settings, scan, select, stream

PARENT = {HS: "HS-02", IH: "HS-04"}
MODELS = ("HS-02", "HS-03", "HS-04", "HS-05")
ABLATIONS = ("split", "no_lead", "no_clarity", "no_skew", "base_noise")
PRIMARY = ("v2-test", "314")
ALL = Settings(OPEN, OPEN)


def methods():
    engines, cfg = locked()
    _, models = previous.methods()
    models["HS-05"] = lambda x: scan(x, engines, cfg, asof=x[-1].close_at)
    return engines, cfg, models


def inspect(x, engines, cfg, models):
    runs = predict(x, models)
    events = list(stream(x, engines, asof=x[-1].close_at))
    sources = {}
    for name, setting in (
        ("HS-05", cfg),
        ("split", ALL),
        ("no_lead", Settings(*(replace(g, lead=OPEN.lead) for g in (cfg.ordinary, cfg.inverse)))),
        ("no_clarity", Settings(*(replace(g, clarity=0.0) for g in (cfg.ordinary, cfg.inverse)))),
        ("no_skew", Settings(*(replace(g, skew=OPEN.skew) for g in (cfg.ordinary, cfg.inverse)))),
        ("base_noise", replace(cfg, ordinary=replace(cfg.ordinary, retracement=0.35))),
    ):
        hits = {(r, d): v for r, d, v in select(events, setting)}
        anchors = {key: v.anchors for key, v in hits.items()}
        if name == "HS-05" and anchors != runs[name]:
            raise ValueError("Hasil seleksi tidak cocok")
        runs[name] = anchors
        sources[name] = hits
    expected = {
        key: a for m, entries in runs.items() for key, a in entries.items() if m == PARENT[key[0]]
    }
    if runs["split"] != expected:
        raise ValueError("Kontrol gabungan berbeda dari keluarga asal")
    return runs, sources


def record(meta, r, d, y, runs, sources, cfg):
    panel, k, group, a = meta
    row = replay.row(panel, k, group, r, d, y, runs)
    row["asset"] = a
    for m in MODELS:
        row[m + "_pivots"] = " ".join(map(str, runs[m].get((r, d), ())))
    gate = cfg.ordinary if r == HS else cfg.inverse
    parent = sources["split"].get((r, d))
    chosen = sources["HS-05"].get((r, d))
    flags = []
    if parent:
        if parent.lead < gate.lead:
            flags.append("lead")
        if parent.clarity < gate.clarity:
            flags.append("clarity")
        if parent.skew > gate.skew:
            flags.append("skew")
    return row | {
        "parent_flags": " ".join(flags),
        "parent_lead": parent.lead if parent else None,
        "parent_clarity": parent.clarity if parent else None,
        "parent_skew": parent.skew if parent else None,
        "branch": chosen.branch if chosen else None,
        "lag": chosen.lag if chosen else None,
        "lead": chosen.lead if chosen else None,
        "clarity": chosen.clarity if chosen else None,
        "skew": chosen.skew if chosen else None,
    }


def decisions(x, labels, engines, cfg, models):
    used = set()
    for panel, key, group, a, part, known in observations():
        dates = {(a, b.date) for b in part}
        if len(dates) != 38 or dates & used or (part[-1].date - part[0].date).days != 37:
            raise ValueError("Gap atau overlap")
        used.update(dates)
        runs, src = inspect(part, engines, cfg, models)
        for r, y in known.items():
            yield record((panel, key, group, a), r, part[-1].date, y, runs, src, cfg)
    for part in ([b for b in x if b.date.year < 2025], [b for b in x if b.date.year == 2025]):
        runs, src = inspect(part, engines, cfg, models)
        for r in RULES:
            for b in part:
                d = str(b.date)
                y = 1 if d in labels[r]["positive"] else 0 if d in labels[r]["negative"] else -1
                if y >= 0 or any((r, b.date) in hits for hits in runs.values()):
                    yield record(("T35", "SOL", "selected", "SOL"), r, b.date, y, runs, src, cfg)
    for panel, gen in (("stress", cases(STRESS)), ("extra", additional(EXTRA))):
        for r, group, i, y, values in gen:
            sample = bars(values)
            runs, src = inspect(sample, engines, cfg, models)
            yield record(
                (panel, f"{r}-{group}-{i}", group, ""), r, sample[-1].date, y, runs, src, cfg
            )


def verify(rows):
    def extract(source):
        values = {}
        for v in source:
            if (
                v["panel"] == "T35"
                and int(v["label"]) < 0
                and not any(int(v[m]) for m in MODELS[:3])
            ):
                continue
            key = (v["panel"], v["case"], v["rule"], v["D"])
            if key in values:
                raise ValueError("Kunci ganda")
            values[key] = (
                int(v["label"]),
                v["asset"],
                v["group"],
                *[(int(v[m]), v[m + "_pivots"]) for m in MODELS[:3]],
            )
        return values

    with (fourth.OUT / "decisions.csv").open(encoding="utf8") as f:
        old = extract(csv.DictReader(f))
    if extract(rows) != old:
        raise ValueError("Perubahan label atau deteksi baseline")
    return len(old)


def aggregate(rows):
    dev = set(json.loads(LOCK.read_bytes())["assets"])
    blocks = defaultdict(list)
    for v in rows:
        panels = [v["panel"]]
        if v["panel"] in PRIMARY:
            panels.extend(["comparison", "seen" if v["asset"] in dev else "outside"])
        for panel in panels:
            for group in ("all", v["group"]):
                blocks[panel, group, v["rule"]].append(v)
    for (panel, group, r), items in blocks.items():
        for m in MODELS + ABLATIONS:
            known = [(v["label"], v[m]) for v in items if v["label"] >= 0]
            s = scores(known)
            yield {
                "panel": panel,
                "group": group,
                "rule": r,
                "model": m,
                "assets": len({v["asset"] for v in items if v["asset"]}),
                "n": len(known),
                "unknown_rows": len(items) - len(known),
                "unknown_hits": sum(v[m] for v in items if v["label"] < 0),
                "fp_per100_neg": ratio(100 * s["fp"], s["tn"] + s["fp"]),
                **s,
            }


def paired(rows):
    assets = set(json.loads(LOCK.read_bytes())["assets"])
    seed = 51503
    repeats = 5000
    for r in RULES:
        for panel in ("comparison", "outside", "seen"):
            by_asset = defaultdict(lambda: np.zeros(4, dtype=int))
            for v in rows:
                if v["panel"] not in PRIMARY or v["rule"] != r or v["label"] < 0:
                    continue
                if panel != "comparison" and (v["asset"] in assets) != (panel == "seen"):
                    continue
                y = v["label"]
                for i, m in enumerate((PARENT[r], "HS-05")):
                    z = v[m]
                    by_asset[v["asset"]][2 * i : 2 * i + 2] += (2 * y * z, y + z)
            x = np.stack([by_asset[a] for a in sorted(by_asset)])
            n = len(x)
            weights = np.random.default_rng(seed).multinomial(n, np.full(n, 1 / n), repeats)
            a, b, c, d = (weights @ x).T
            ok = (b > 0) & (d > 0)
            lo, hi = (
                np.quantile(c[ok] / d[ok] - a[ok] / b[ok], [0.025, 0.975])
                if ok.any()
                else (None, None)
            )
            a, b, c, d = x.sum(axis=0)
            yield {
                "panel": panel,
                "rule": r,
                "parent": PARENT[r],
                "assets": n,
                "seed": seed,
                "repeats": repeats,
                "valid": int(ok.sum()),
                "f1_delta": c / d - a / b if b and d else None,
                "low": lo,
                "high": hi,
            }
