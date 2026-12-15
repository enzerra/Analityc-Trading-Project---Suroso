"""Locked cross-venue test against the previous candidate."""

import argparse
import csv
import json
from dataclasses import replace
from pathlib import Path

from recognition316.metrics import save
from stage1.ballots import candles, sha
from stage1.panels import manifest

from . import finalist, pair, recovery, stamp
from .evaluate import cell, summarize
from .packet import DAY, LOCAL3, OUT
from .study import consensus
from .transfer import cache, read, sample
from .verify import stream


def ballots(file, size=240):
    with file.open(encoding="utf-8-sig", newline="") as fp:
        reader = csv.DictReader(fp, delimiter="\t")
        if reader.fieldnames != ["id", "s", "t", "note"]:
            raise ValueError("Unexpected header")
        data = {}
        for r in reader:
            i = int(r["id"])
            if i in data or None in r or not (r["note"] or "").strip():
                raise ValueError(f"Invalid ballot {i}")
            data[i] = r
    if set(data) != set(range(1, size + 1)):
        raise ValueError("Missing IDs")
    return data


def scores(records, engines):
    for group in ("all", "random", "support", "return"):
        part = [r for r in records if group == "all" or r["stratum"] == group]
        for s in summarize(part):
            yield s | {
                "subset": group,
                "engine": engines[0] if s["engine"] == "stage1" else engines[1],
            }


def run(second=False):
    prefix = "stamp" if second else "transfer"
    names = ("U", "Z2") if second else ("P", "Q")
    old, new = (recovery, pair) if second else (finalist, recovery)
    engines = ("recovery", "pair") if second else ("round3", "recovery")
    hashes = json.loads((OUT / "transfer-lock.json").read_bytes())
    if second:
        hashes.update(json.loads((OUT / "stamp-lock.json").read_bytes()))
    for name, digest in hashes.items():
        file = Path(__file__).with_name(name) if name.endswith(".py") else OUT / name
        if name in {cache.name, *(p.name for p in stamp.files)}:
            file = cache.parent / name
        if sha(file) != digest:
            raise ValueError(f"Changed {name}")
    data = stamp.sample() if second else sample()
    if manifest(data) != json.loads((OUT / f"{prefix}.json").read_bytes()):
        raise ValueError("Sample changed")
    hashes = json.loads((OUT / f"{prefix}-votes.json").read_bytes())
    votes = []
    for n in names:
        path = OUT / f"{n}.tsv"
        if sha(path) != hashes[n]:
            raise ValueError(f"Changed vote {n}")
        votes.append(ballots(path, len(data)))
    rows = stamp.history() if second else read(json.loads(cache.read_bytes()))
    hits = stream(rows, new.latest)
    modified = rows[:-32] + [
        replace(b, open=b.open * 2, close=b.close * 2, high=b.high * 2, low=b.low * 2)
        for b in rows[-32:]
    ]
    changed = stream(modified, new.latest)
    cut = rows[-32].time
    if {k: z for k, z in hits.items() if k[1] < cut} != {
        k: z for k, z in changed.items() if k[1] < cut
    }:
        raise ValueError("Future leakage")
    records = []
    visuals = []
    for r in data:
        x, y = [v[r["id"]] for v in votes]
        b = candles(r)
        t = b[-1].time
        r.update(
            rows=b,
            old=old.latest(b, asof=t + DAY),
            reviewers="".join(names),
            notes=(x["note"], y["note"]),
            votes={k: consensus(x[c], y[c], k) for k, c in [(4, "s"), (8, "t")]},
        )
        result = new.latest(b, asof=t + DAY)
        details = []
        for k in (4, 8):
            z = result[k]
            if hits.get((k, t)) != (z if z.state == "CONFIRMED" else None):
                raise ValueError("Chart mismatch")
            a, bands = cell(r, k, None, revised=z)
            records.append(a)
            details.append(a | bands)
        visuals.append({"bars": r["bars"], "details": details})
    save(OUT / f"{prefix}-decisions.csv", records)
    save(OUT / f"{prefix}-metrics.csv", scores(records, engines))
    (LOCAL3 / f"{prefix}-visual.json").write_bytes(json.dumps(visuals, ensure_ascii=False).encode())
    print(len(records), "checks, no stream or prefix mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stamp", action="store_true")
    run(parser.parse_args().stamp)
