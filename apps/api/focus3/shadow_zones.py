"""Private comparison of two daily SOL/USD patterns with the installed 3.1.5 rules."""

import argparse
import csv
import json
from datetime import UTC, date, datetime, timedelta

import httpx

from dataset.sources import coinbase, get_page, midnight
from recognition316.core import Decision, reject
from recognition316.inputs import DAY, original, validate
from recognition316.metrics import save
from scripts.blind316 import chart, freeze
from stage1.ballots import candles, sha
from stage1.panels import manifest, parse

from . import recovery, retest_panel
from .evaluate import cell, summarize
from .packet import LOCAL3, OUT, item
from .study import consensus

KEYS = (4, 5)
PRIVATE = LOCAL3 / "shadow-labels"
CUT = OUT / "shadow-zones-lock.json"


def check_lock():
    root = OUT.parent.parent
    for relative, expected in json.loads(CUT.read_bytes()).items():
        if sha(root / relative) != expected:
            raise ValueError(f"Changed frozen input {relative}")


def ballots(path, size):
    result = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        if reader.fieldnames != ["id", "s", "r", "note"]:
            raise ValueError("Unexpected ballot header")
        for r in reader:
            i = int(r["id"])
            if None in r or i in result or not (r["note"] or "").strip():
                raise ValueError(f"Invalid vote {i}")
            for k, c in enumerate(("s", "r")):
                if not r[c]:
                    raise ValueError(f"Missing vote {i}")
                parse(r[c], k)
            result[i] = r
    if set(result) != set(range(1, size + 1)):
        raise ValueError("Incomplete daily chart reviews")
    return result


def live_panel(rows, *, asof):
    closed = validate(rows, DAY, asof)
    if len(closed) < 38:
        raise ValueError("Expected 38 closed candles")
    return item(closed[-38:], "coinbase", "live") | {"id": 1}


def old_decisions(bars):
    ts = bars[-1].time
    detections = original(bars, DAY, KEYS, threshold=85)
    result = {}
    for k in KEYS:
        detected = detections.get((k, ts))
        if detected is None:
            result[k] = reject("no 3.1.5 confirmation")
            continue
        e = detected.evidence
        zone = e.zone if e is not None else None
        stamps = () if e is None else tuple(sorted(midnight(p.date) for p in e.pivots))
        line = (zone.upper + zone.lower) / 2 if zone else None
        width = (zone.upper - zone.lower) / 2 if zone else None
        result[k] = Decision("CONFIRMED", "3.1.5 confirmation", stamps, line, width, None, None)
    return result


def compare(r):
    b = candles(r)
    return b, old_decisions(b), recovery.latest(b, asof=b[-1].time + DAY)


def newest(day, now):
    t = midnight(day)
    asof = t + DAY
    if asof > int(now.timestamp()):
        raise ValueError("The requested UTC candle is not closed")
    target = PRIVATE / day.isoformat()
    target.mkdir(parents=True, exist_ok=True)
    raw_file = target / "source.json"
    if raw_file.exists():
        raw = json.loads(raw_file.read_bytes())
    else:
        with httpx.Client(timeout=20) as c:
            raw = get_page(c, "SOL", {"start": t - 37 * DAY, "end": t, "granularity": DAY})
        raw = sorted(r for r in raw if t - 37 * DAY <= r[0] <= t)
    rows = coinbase(raw, DAY)
    r = live_panel(rows, asof=asof)
    if r["day"] != day.isoformat():
        raise ValueError("The requested close is missing")
    freeze(raw_file, raw)
    freeze(target / "manifest.json", manifest([r]))
    path = target / "001.png"
    if not path.exists():
        path.write_bytes(chart(r["bars"]))
    _, old, new = compare(r)
    freeze(
        target / "internal-results.json",
        {
            "day": r["day"],
            "results": [
                {"rule": k, "3.1.5": old[k].state, "candidate": new[k].state} for k in KEYS
            ],
        },
    )
    print(f"2 private comparisons saved for {day} UTC")
    return r


def score(rows, folder):
    paths = [folder / f"{n}.tsv" for n in ("A", "B")]
    x, y = [ballots(path, len(rows)) for path in paths]
    freeze(folder / "ballots.json", {p.name: sha(p) for p in paths})
    records = []
    for r in rows:
        a, b = x[r["id"]], y[r["id"]]
        bars, old, new = compare(r)
        record = r | {
            "rows": bars,
            "old": old,
            "reviewers": "AB",
            "notes": (a["note"], b["note"]),
            "votes": {k: consensus(a[c], b[c], k) for k, c in zip(KEYS, "sr", strict=True)},
        }
        records.extend(cell(record, k, None, revised=new[k])[0] for k in KEYS)
    metrics = []
    for scope in ("all", *sorted({r["fold"] for r in rows})):
        part = [r | {"fold": "shadow"} for r in records if scope == "all" or r["fold"] == scope]
        metrics.extend(
            s | {"subset": scope, "engine": "3.1.5" if s["engine"] == "stage1" else "candidate"}
            for s in summarize(part)
            if s["rule"] != "micro"
        )
    save(folder / "decisions.csv", records)
    save(folder / "metrics.csv", metrics)
    print(f"{len(records)} pattern decisions validated in a private panel")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("live", "score-live", "score-history"))
    parser.add_argument("--day", type=date.fromisoformat)
    args = parser.parse_args()
    check_lock()
    if args.mode == "score-history":
        data = retest_panel.sample()
        if manifest(data) != json.loads((OUT / "retest-unseen.json").read_bytes()):
            raise ValueError("Historical review packet changed")
        score(data, PRIVATE)
    else:
        now = datetime.now(UTC)
        day = args.day or now.date() - timedelta(days=1)
        row = newest(day, now)
        if args.mode == "score-live":
            score([row], PRIVATE / day.isoformat())
