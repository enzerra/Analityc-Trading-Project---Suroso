"""Reproducible SOL/USD snapshot, exclusion list and raw-price stratification."""

import argparse
import json
from datetime import date
from hashlib import sha256
from itertools import pairwise
from random import Random
from statistics import median

import httpx

from dataset.sources import coinbase, download
from recognition316.fit import load_csv
from recognition316.inputs import DAY, LOCAL, NOW, ROOT, UNTIL, archive, day, validate
from scripts.blind316 import chart, freeze
from stage1.panels import item, manifest, shuffle

OUT = ROOT / "research/focus3"
LOCAL3 = ROOT / ".local/focus3"
SNAPSHOT = "a61f6c8784f8d663215e5e4d6a330d30709ed897d8a676eb41a1c3bf8250d09a"
GROUPS = (
    ("dev", "2021", "2023", 30, 20, 20, 20),
    ("validation", "2023", "2025", 34, 24, 24, 24),
    ("test", "2025", "2026-10-25", 50, 34, 33, 33),
)


def extend(old, new):
    if (
        len(new) <= 2
        or old[-2:] != new[:2]
        or any(b.time - a.time != DAY for a, b in pairwise(new))
    ):
        raise ValueError("Incompatible extension")
    return old + new[2:]


def history(client=None):
    cache = LOCAL3 / "raw"
    raw = download(client, cache, "SOL", DAY, date(2026, 11, 29), UNTIL)
    file = cache / "SOL-USD-86400/1795910400-1797292800.json"
    if sha256(file.read_bytes()).hexdigest() != SNAPSHOT:
        raise ValueError("Changed daily snapshot")
    tail = validate(coinbase(raw, DAY), DAY, NOW)
    if len(tail) != 16:
        raise ValueError("Missing December bar")
    return extend(archive("coinbase_SOL_USD_1d"), tail)


def excluded():
    seen = {r["day"] for r in load_csv(ROOT / "research/stage1/decisions.csv")}
    seen.update(r["date"] for r in load_csv(LOCAL / "baseline.csv") if r["asset"] == "SOL")
    seen.update(
        r["date"]
        for r in load_csv(ROOT / "research/recognition316/reversals.csv")
        if r["label"] in ("0", "1") and r["panel"] != "T41"
    )
    return seen


def rank(bars, side):
    d = bars[-1]
    vol = max(1e-9, median(b.high - b.low for b in bars[:-1]))
    if side == "return":
        # Broad proximity to a past range high following a close above it.
        scores = []
        for j in range(30, 37):
            for width in (8, 16, 26):
                highs = [c.high for c in bars[j - width : j]]
                top = max(highs)
                other = max(v for i, v in enumerate(highs) if abs(i - highs.index(top)) >= 2)
                prior_low = min((b.low for b in bars[j + 1 : 37]), default=top + vol)
                scores.append(
                    (
                        min(bars[j].close - top, vol / 2)
                        + min(d.close - top, vol / 2)
                        - abs(d.low - top)
                        - 0.6 * (top - other)
                        + min(0, prior_low - top)
                    )
                    / vol
                )
        return max(scores)
    sign = 1 if side == "support" else -1
    edge = sign * (d.low if sign == 1 else d.high)
    wick = min(sign * d.close, sign * d.open) - edge
    previous = [sign * (b.low if sign == 1 else b.high) for b in bars[:-1]]
    near = min(abs(edge - min(previous[-w:])) for w in (4, 10, 20, 32))
    return (min(wick, 0.6 * vol) + min(sign * d.close - edge, 0.65 * vol) - near) / vol


def sample():
    rows = history()
    seen = excluded()
    rng = Random(628)
    result = []
    for fold, lo, hi, *counts in GROUPS:
        pool = [
            i
            for i, c in enumerate(rows)
            if i >= 37
            and c.time - rows[i - 37].time == 37 * DAY
            and day(rows[i - 37].time) >= lo
            and day(c.time) < hi
            and day(c.time) not in seen
        ]
        for kind, count in zip(("random", "return", "support", "resistance"), counts, strict=True):
            chosen = (
                rng.sample(pool, count)
                if kind == "random"
                else sorted(
                    pool, key=lambda i, side=kind: rank(rows[i - 37 : i + 1], side), reverse=True
                )[:count]
            )
            if len(chosen) != count:
                raise ValueError("Insufficient data")
            for i in chosen:
                result.append(item(rows[i - 37 : i + 1], fold, kind))
                pool.remove(i)
    result.extend(
        item(rows[i - 37 : i + 1], "extension", "daily") for i in range(len(rows) - 14, len(rows))
    )
    return shuffle(result, 629)


def checked():
    rows = sample()
    if manifest(rows) != json.loads((OUT / "packet.json").read_bytes()):
        raise ValueError("Sample changed")
    return rows


def prepare(data, name="packet", subdir="charts"):
    OUT.mkdir(parents=True, exist_ok=True)
    print(freeze(OUT / f"{name}.json", manifest(data)), flush=True)
    folder = LOCAL3 / subdir
    folder.mkdir(parents=True, exist_ok=True)
    for r in data:
        name = f"{r['id']:03d}"
        bars = r["bars"]
        (folder / f"{name}.png").write_bytes(chart(bars))
        (folder / f"{name}.txt").write_text(
            "\n".join(
                str(i) + " " + " ".join(f"{p / bars[0][0] * 100:.4f}" for p in v)
                for i, v in enumerate(bars, 1)
            ),
            encoding="utf8",
        )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--download", action="store_true")
    if cli.parse_args().download:
        with httpx.Client(timeout=20) as client:
            history(client)
    prepare(sample())
