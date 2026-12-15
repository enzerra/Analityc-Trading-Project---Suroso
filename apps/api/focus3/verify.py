"""Evaluate each locked revision on disjoint endpoints against all earlier versions."""

import argparse
import csv
import json
from dataclasses import replace
from pathlib import Path

from recognition316.inputs import DAY, archive, day, validate
from recognition316.metrics import save
from stage1.ballots import candles, sha
from stage1.engine import historical
from stage1.fit import load_profile

from . import finalist, last
from .engine import KEYS, baseline
from .evaluate import cell, summarize
from .packet import LOCAL3, OUT, history, manifest
from .replication import sample
from .revised import latest
from .study import consensus, locked, panel


def raters(i, *, final=False):
    size = 241 if final else 173
    if not 1 <= i <= 3 * size:
        raise ValueError("Unexpected chart")
    pairs = ("AB", "AC", "BC") if final else ("JK", "JL", "KL")
    return pairs[(i - 1) // size]


def reviews(*, final=False):
    prefix = "last" if final else "replication"
    expected = json.loads((OUT / f"{prefix}-votes.json").read_bytes())
    result = {}
    for name in "ABC" if final else "JKL":
        path = OUT / f"{name}.tsv"
        if sha(path) != expected[name]:
            raise ValueError(f"Changed vote {name}")
        with path.open(encoding="utf-8-sig", newline="") as fp:
            rows = csv.DictReader(fp, delimiter="\t")
            if rows.fieldnames != ["id", "s", "r", "t", "note"]:
                raise ValueError("Unexpected header")
            for r in rows:
                i = int(r["id"])
                if (
                    None in r
                    or not (r["note"] or "").strip()
                    or name not in raters(i, final=final)
                    or (name, i) in result
                ):
                    raise ValueError(f"Invalid row {i} {name}")
                result[name, i] = r
    if len(result) != 2 * (723 if final else 519):
        raise ValueError("Incomplete ballots")
    return result


def stream(rows, detector=latest):
    hits = {}
    past = []
    for c in validate(rows, DAY, rows[-1].time + DAY):
        if past and past[-1].time + DAY != c.time:
            past.clear()
        past = (past + [c])[-38:]
        for k, z in detector(past, asof=c.time + DAY).items():
            if z.state != "CONFIRMED":
                continue
            if max(z.anchors) > c.time or (
                k == 8 and not 1 <= (c.time - z.anchors[-1]) // DAY <= 7
            ):
                raise ValueError("Future reference or expired retest")
            hits[k, c.time] = z
    return hits


def audit(source, control, detector=latest):
    rows = (
        history()
        if source != "coingecko"
        else [c for c in archive("coingecko_SOL_USD_1d") if day(c.time) < "2021-06-18"]
    )
    old = {
        (e.k, e.at - DAY)
        for e in historical(rows, control)
        if e.k in KEYS and e.state == "CONFIRMED"
    }
    found = stream(rows, detector)
    cutoff = rows[-32].time
    changed = stream(
        rows[:-32]
        + [
            replace(c, open=c.open * 2, high=c.high * 2, low=c.low * 2, close=c.close * 2)
            for c in rows[-32:]
        ],
        detector,
    )
    if {k: v for k, v in found.items() if k[1] < cutoff} != {
        k: v for k, v in changed.items() if k[1] < cutoff
    }:
        raise ValueError("Future mutation changed earlier decision")
    return old, found


def replay_development():
    """Re-evaluation on already opened labels is never an independent test."""
    rows = panel({"dev", "validation", "test", "extension"}) + panel({"retune", "challenge"}, True)
    result = []
    for engine, detector in [("round2", latest), ("round3", finalist.latest)]:
        records = []
        for r in rows:
            out = detector(r["rows"], asof=r["rows"][-1].time + DAY)
            records.extend(cell(r, k, None, revised=out[k])[0] for k in KEYS)
        result.extend(s | {"engine": engine} for s in summarize(records) if s["engine"] == "focus3")
    save(OUT / "development-replay.csv", result)


def run(*, final=False):
    prefix = "last" if final else "replication"
    detector = finalist.latest if final else latest
    hashes = json.loads((OUT / "replication-lock.json").read_bytes())
    if final:
        hashes.update(json.loads((OUT / "last-lock.json").read_bytes()))
    for name, digest in hashes.items():
        path = Path(__file__).with_name(name) if name.endswith(".py") else OUT / name
        if sha(path) != digest:
            raise ValueError(f"Changed input {name}")
    data = last.sample() if final else sample()
    if manifest(data) != json.loads((OUT / f"{prefix}.json").read_bytes()):
        raise ValueError("Replication dates changed")
    profile = locked()
    control = load_profile()
    votes = reviews(final=final)
    replay = {src: audit(src, control, detector) for src in {r["fold"] for r in data}}
    records = []
    earlier = {"round1": []}
    if final:
        earlier["round2"] = []
    visuals = []
    for r in data:
        i = r["id"]
        rows = candles(r)
        t = rows[-1].time
        names = raters(i, final=final)
        x, y = [votes[n, i] for n in names]
        r.update(
            rows=rows,
            reviewers=names,
            notes=(x["note"], y["note"]),
            votes={k: consensus(x[c], y[c], k) for k, c in zip(KEYS, "srt", strict=True)},
            old=baseline(rows, control),
        )
        revised = detector(rows, asof=t + DAY)
        second = latest(rows, asof=t + DAY) if final else None
        old, found = replay[r["fold"]]
        details = []
        for k in KEYS:
            earlier["round1"].append(cell(r, k, profile[k])[0])
            if second is not None:
                earlier["round2"].append(cell(r, k, None, revised=second[k])[0])
            b, bands = cell(r, k, None, revised=revised[k])
            if (
                int((k, t) in old) != b["old"]
                or int((k, t) in found) != b["new"]
                or (b["new"] and found[k, t] != revised[k])
            ):
                raise ValueError("History differs from chart")
            for engine, cells in earlier.items():
                for suffix in ("", "_outcome", "_marks"):
                    b[engine + suffix] = cells[-1]["new" + suffix]
            records.append(b)
            details.append(b | bands)
        visuals.append({"bars": r["bars"], "details": details})
    candidate = "round3" if final else "round2"
    results = [
        s | {"engine": candidate if s["engine"] == "focus3" else "stage1"}
        for s in summarize(records)
    ]
    for engine, cells in earlier.items():
        results.extend(s | {"engine": engine} for s in summarize(cells) if s["engine"] == "focus3")
    save(OUT / f"{prefix}-decisions.csv", records)
    save(OUT / f"{prefix}-metrics.csv", results)
    (LOCAL3 / f"{prefix}-visual.json").write_bytes(json.dumps(visuals, ensure_ascii=False).encode())
    print(prefix, "verified", len(records), "day/rule pairs, no prefix or chart mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--final", action="store_true")
    mode.add_argument("--development", action="store_true")
    args = parser.parse_args()
    if args.development:
        replay_development()
    else:
        run(final=args.final)
