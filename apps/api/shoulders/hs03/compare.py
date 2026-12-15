"""Replay berkunci. Unit evaluasi adalah tipe dan tanggal D persis."""

import csv
import json
from collections import defaultdict
from datetime import date

import numpy as np

from dataset.sources import DAY, Candle, midnight
from recognition316.inputs import RULES as CATALOG
from recognition316.inputs import original

from .. import replay
from ..calibrate import EXTRA, additional
from ..calibrate import locked as previous
from ..local import scan as second
from ..study import digest, fingerprint, scores
from ..synthetic import STRESS, bars, cases
from .calibrate import LOCK, locked
from .detector import RULES, scan
from .panels import OUT, base, chart, other, questions, v2

MODELS = ("3.1.5", "HS-02", "HS-03")
PUBLIC = base.ROOT / "research/recognition316/metrics.csv"


def methods():
    p, local = previous()
    cfg = locked()

    def original315(x):
        candles = [Candle(midnight(b.date), b.open, b.high, b.low, b.close, None) for b in x]
        return [
            (CATALOG[k], s.confirmation_date, tuple(v.date for v in s.evidence.pivots))
            for (k, _), s in original(candles, DAY, replay.IDS).items()
        ]

    return {
        "3.1.5": original315,
        "HS-02": lambda x: second(x, p, local, asof=x[-1].close_at),
        "HS-03": lambda x: scan(x, cfg, asof=x[-1].close_at),
    }


def predict(x, models):
    runs = {}
    for m, fn in models.items():
        hits = fn(x)
        runs[m] = {(r, d): a for r, d, a in hits}
        if len(runs[m]) != len(hits):
            raise ValueError("Deteksi ganda")
    return runs


def observations():
    cohorts = v2()
    dev = list(questions(cohorts, "dev"))
    if fingerprint([(k, l) for k, _, l in dev]) != json.loads(LOCK.read_bytes())["development"]:
        raise ValueError("Data dev berubah")
    for name, entries in [
        ("dev", dev),
        ("v2-test", questions(cohorts, "test")),
        ("314", questions(other(), "test")),
    ]:
        for key, c, labels in entries:
            yield name, key, c.group, c.asset, chart(c.day, c.x), labels
    if digest(replay.ARCHIVE) != json.loads(replay.MANIFEST.read_bytes())["sha256"]["labels.npz"]:
        raise ValueError("315")
    with np.load(replay.ARCHIVE, allow_pickle=False) as archive:
        if list(archive["rules"]) != list(CATALOG) or list(archive["fields"]) != [
            "open",
            "high",
            "low",
            "close",
        ]:
            raise ValueError("Skema 315")
        for j, y in enumerate(archive["y"]):
            labels = {CATALOG[k]: int(y[k]) for k in replay.IDS if y[k] != -2}
            if labels:
                d = date.fromisoformat(str(archive["day"][j]))
                yield (
                    "315",
                    str(j),
                    str(archive["group"][j]),
                    str(archive["asset"][j]),
                    chart(d, archive["ohlc"][j]),
                    labels,
                )


def record(name, key, group, asset, r, d, label, runs):
    out = replay.row(name, key, group, r, d, label, runs)
    out["asset"] = asset
    for m in MODELS:
        out[m + "_pivots"] = " ".join(map(str, runs[m].get((r, d), ())))
    return out


def market(models):
    used = set()
    for panel, key, group, a, x, labels in observations():
        dates = {(a, b.date) for b in x}
        if len(dates) != 38 or dates & used or (x[-1].date - x[0].date).days != 37:
            raise ValueError("Jendela overlap atau terputus")
        used.update(dates)
        runs = predict(x, models)
        for r, y in labels.items():
            yield record(panel, key, group, a, r, x[-1].date, y, runs)


def t35(x, labels, models):
    for part in ([b for b in x if b.date.year < 2025], [b for b in x if b.date.year == 2025]):
        runs = predict(part, models)
        for r in RULES:
            for b in part:
                d = str(b.date)
                y = 1 if d in labels[r]["positive"] else 0 if d in labels[r]["negative"] else -1
                if y >= 0 or any((r, b.date) in s for s in runs.values()):
                    yield record("T35", "SOL", "selected", "SOL", r, b.date, y, runs)


def artificial(models):
    for panel, generator in [("stress", cases(STRESS)), ("extra", additional(EXTRA))]:
        for r, group, j, y, values in generator:
            x = bars(values)
            yield record(panel, f"{r}-{group}-{j}", group, "", r, x[-1].date, y, predict(x, models))


def aggregate(rows):
    groups = defaultdict(list)
    for row in rows:
        panels = [row["panel"]]
        if row["panel"] in ("dev", "v2-test"):
            panels.append("v2")
        if row["panel"] in ("v2-test", "314"):
            panels.append("comparison")
        for panel in panels:
            for group in ("all", row["group"]):
                groups[panel, group, row["rule"]].append(row)
    for (panel, group, rule), block in groups.items():
        for m in MODELS:
            known = [(r["label"], r[m]) for r in block if r["label"] >= 0]
            yield {
                "panel": panel,
                "group": group,
                "rule": rule,
                "model": m,
                "n": len(known),
                "unknown_rows": len(block) - len(known),
                "unknown_hits": sum(r[m] for r in block if r["label"] < 0),
                **scores(known),
            }


def verify(rows, metrics):
    old = OUT.parent / "decisions02.csv"
    if digest(old) != json.loads((OUT.parent / "proof02.json").read_bytes())["evidence"][old.name]:
        raise ValueError("Arsip HS-02 berubah")

    def key(r):
        return r["panel"], r["case"], r["rule"], r["D"]

    def values(r):
        return tuple(int(r[k]) for k in ("label", "3.1.5", "HS-02"))

    def relevant(r):
        return r["panel"] in ("315", "T35", "stress", "extra") and (
            r["label"] not in (-1, "-1") or any(values(r)[1:])
        )

    with old.open(encoding="utf8") as f:
        expected = {key(r): values(r) for r in csv.DictReader(f) if relevant(r)}
    if {key(r): values(r) for r in rows if relevant(r)} != expected:
        raise ValueError("Replay baseline tidak sama dengan keputusan lama")

    def counts(r):
        return tuple(int(r[k]) for k in ("tp", "fp", "fn", "tn"))

    with PUBLIC.open(encoding="utf8") as f:
        public = {
            (r["panel"], r["rule"]): counts(r)
            for r in csv.DictReader(f)
            if r["engine"] == "baseline"
        }
    for r in metrics:
        if (
            r["model"] == "3.1.5"
            and r["group"] == "all"
            and r["panel"] in ("314", "315", "v2", "T35")
        ):
            name = "holdout" + r["panel"] if r["panel"].isdigit() else r["panel"]
            if counts(r) != public[name, r["rule"]]:
                raise ValueError(f"3.1.5 tidak sama {name} {r['rule']}")
    return len(expected)
