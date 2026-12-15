"""Score locked retest samples and export label-only data."""

import argparse
import csv
import json
from collections import defaultdict
from dataclasses import replace
from pathlib import Path

from recognition316.metrics import save
from scripts.blind316 import freeze
from stage1.ballots import candles, sha
from stage1.panels import manifest, parse

from . import pair, retest_enrichment, retest_eve, retest_panel, retest_width
from .evaluate import cell, summarize
from .packet import DAY, LOCAL3, OUT, load_csv
from .retest_data import FIELDS, labels
from .study import consensus
from .verify import stream


def ballot(path, count):
    out = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        if reader.fieldnames != ["id", "t", "note"]:
            raise ValueError("Unexpected ballot header")
        for r in reader:
            i = int(r["id"])
            if i in out or None in r or not r["t"] or not (r["note"] or "").strip():
                raise ValueError(f"Bad ballot row {i}")
            label, anchors = parse(r["t"], 4)
            if label == 1 and len(anchors) != 3:
                raise ValueError(f"Expected two peaks and break in {i}")
            out[i] = r["t"], r["note"]
    if set(out) != set(range(1, count + 1)):
        raise ValueError("Incomplete ballot")
    return out


def checked_sources(use_eve):
    hashes = json.loads((OUT / "retest-width-lock.json").read_bytes())
    if use_eve:
        hashes.update(json.loads((OUT / "retest-eve-lock.json").read_bytes()))
    for name, digest in hashes.items():
        base = Path(__file__).parent if name.endswith(".py") else OUT
        if name in (retest_panel.cache.name, retest_enrichment.cache.name):
            base = LOCAL3 / "raw"
        if sha(base / name) != digest:
            raise ValueError(f"Changed locked input {name}")


def audit(rows, detector):
    hits = stream(rows, detector)
    cutoff = rows[-32].time
    modified = rows[:-32] + [
        replace(b, open=b.open * 2, high=b.high * 2, low=b.low * 2, close=b.close * 2)
        for b in rows[-32:]
    ]
    changed = stream(modified, detector)
    if {k: z for k, z in hits.items() if k[1] < cutoff} != {
        k: z for k, z in changed.items() if k[1] < cutoff
    }:
        raise ValueError("A change to future candles altered a previous decision")
    return hits


def run(development=False, replay=False):
    use_eve = development or replay
    checked_sources(use_eve)
    previous, candidate = (retest_width, retest_eve) if use_eve else (pair, retest_width)
    prefix = "retest-enrichment" if development else "retest-unseen"
    a, b = ("E1", "E2") if development else ("W1", "W2")
    r0 = retest_enrichment.sample() if development else retest_panel.sample()
    if manifest(r0) != json.loads((OUT / f"{prefix}.json").read_bytes()):
        raise ValueError("Changed panel")
    files = [OUT / f"{n}.tsv" for n in (a, b)]
    x, y = [ballot(p, len(r0)) for p in files]
    freeze(OUT / f"{prefix}-votes.json", {p.stem: sha(p) for p in files})
    data = retest_panel.histories()
    if development:
        data["gemini"] = retest_enrichment.gemini()
    hits = {venue: audit(data[venue], candidate.latest) for venue in {r["fold"] for r in r0}}
    decisions = []
    prices = []
    for r in r0:
        venue = r["fold"]
        row = candles(r)
        t = row[-1].time
        vx, nx = x[r["id"]]
        vy, ny = y[r["id"]]
        z = candidate.latest(row, asof=t + DAY)[8]
        if hits[venue].get((8, t)) != (z if z.state == "CONFIRMED" else None):
            raise ValueError("Chart differs from chronological replay")
        r.update(
            rows=row,
            old=previous.latest(row, asof=t + DAY),
            reviewers=f"{a}/{b}",
            notes=(nx, ny),
            votes={8: consensus(vx, vy, 8)},
        )
        record, _ = cell(r, 8, None, revised=z)
        decisions.append(record)
        key = venue + "_" + r["day"]
        prices.extend(
            {"venue_day": key, "bar": i, "open": o, "high": h, "low": l, "close": c}
            for i, (o, h, l, c) in enumerate(r["bars"], 1)
        )
    metrics = []
    if replay:
        prefix = "retest-unseen-replay"
    before, after = ("wider", "eve") if use_eve else ("previous", "wider")
    for group in ("all", *sorted(hits)):
        part = [r | {"fold": prefix} for r in decisions if group == "all" or r["fold"] == group]
        metrics.extend(
            s | {"subset": group, "engine": before if s["engine"] == "stage1" else after}
            for s in summarize(part)
            if s["rule"] == "bullish_retest"
        )
    save(OUT / f"{prefix}-decisions.csv", decisions)
    save(OUT / f"{prefix}-metrics.csv", metrics)
    save(LOCAL3 / f"{prefix}-ohlc.csv", prices)
    print(prefix, len(decisions), "dates matched chronological replay")


def export():
    rows = list(labels())
    ohlc = load_csv(LOCAL3 / "retest-ohlc.csv")
    for prefix in ("retest-unseen", "retest-enrichment"):
        ohlc.extend(load_csv(LOCAL3 / f"{prefix}-ohlc.csv"))
        for r in load_csv(OUT / f"{prefix}-decisions.csv"):
            rows.append(
                {
                    "venue_day": r["fold"] + "_" + r["day"],
                    "venue": r["fold"],
                    **{k: r[k] for k in FIELDS},
                }
            )
    keys = {r["venue_day"] for r in rows}
    if len(rows) != len(keys):
        raise ValueError("Duplicate date and venue")
    by_chart = defaultdict(list)
    for bar in ohlc:
        by_chart[bar["venue_day"]].append(int(bar["bar"]))
    if set(by_chart) != keys or any(nums != list(range(1, 39)) for nums in by_chart.values()):
        raise ValueError("Labels and 38-bar windows disagree")
    save(OUT / "retest-expanded-labels.csv", rows)
    save(OUT / "retest-expanded-positive.csv", [r for r in rows if r["label"] == "1"])
    save(LOCAL3 / "retest-expanded-ohlc.csv", ohlc)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("test", "development", "replay", "export"))
    args = parser.parse_args()
    if args.mode == "export":
        export()
    else:
        run(development=args.mode == "development", replay=args.mode == "replay")
