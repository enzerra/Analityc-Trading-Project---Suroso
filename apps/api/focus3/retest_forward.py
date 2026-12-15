"""Prepare and score prospective SOL/USD daily panels with the frozen retest detector."""

import argparse
import json
from datetime import UTC, date, datetime, timedelta

import httpx

from dataset.sources import coinbase, get_page, midnight
from recognition316.metrics import save
from scripts.blind316 import freeze
from stage1.ballots import candles, sha
from stage1.panels import manifest

from . import retest_eve
from .evaluate import cell, summarize
from .packet import DAY, LOCAL3, OUT, item, load_csv, prepare
from .retest_check import audit, ballot
from .study import consensus

FIRST_DAY = date(2026, 12, 15)


def check_lock():
    project = OUT.parent.parent
    hashes = json.loads((OUT / "retest-forward-lock.json").read_bytes())
    for relative, expected in hashes.items():
        if sha(project / relative) != expected:
            raise ValueError(f"Changed frozen prospective input {relative}")


def panel(rows, start, *, end=None, asof):
    end = end or start + timedelta(days=6)
    count = (end - start).days + 1
    if start < FIRST_DAY or not 1 <= count <= 30:
        raise ValueError("Expected a prospective batch of 1 to 30 dates")
    if midnight(end) + DAY > asof:
        raise ValueError("The final UTC candle is not closed")
    first = midnight(start)
    window_start = first - 37 * DAY
    stamps = [c.time for c in rows]
    if stamps != list(range(window_start, midnight(end) + DAY, DAY)):
        raise ValueError("A required Coinbase candle is missing, duplicated or off-grid")
    return [item(rows[i : i + 38], "coinbase", "forward") | {"id": i + 1} for i in range(count)]


def combined(parts):
    rows = [r for part in parts for r in part]
    if len(rows) != len({r["day"] for r in rows}):
        raise ValueError("Prospective results overlap by date")
    return sorted(rows, key=lambda r: r["day"])


def names(start, end):
    return "retest-forward-" + start.isoformat() + "_" + end.isoformat()


def raw_rows(start, end):
    path = LOCAL3 / "raw" / f"{names(start, end)}.json"
    return coinbase(json.loads(path.read_bytes()), DAY)


def collect(start, end, asof):
    if (end - start).days not in range(30) or start < FIRST_DAY:
        raise ValueError("Expected a prospective batch of 1 to 30 dates")
    if midnight(end) + DAY > asof:
        raise ValueError("The final UTC candle is not closed")
    key = names(start, end)
    path = LOCAL3 / "raw" / f"{key}.json"
    if path.exists():
        data = panel(raw_rows(start, end), start, end=end, asof=asof)
    else:
        with httpx.Client(timeout=20) as client:
            raw = get_page(
                client,
                "SOL",
                {"start": midnight(start) - 37 * DAY, "end": midnight(end), "granularity": DAY},
            )
        lower = midnight(start) - 37 * DAY
        upper = midnight(end)
        raw = sorted(r for r in raw if lower <= r[0] <= upper)
        data = panel(coinbase(raw, DAY), start, end=end, asof=asof)
        path.parent.mkdir(parents=True, exist_ok=True)
        freeze(path, raw)
    prepare(data, key, key)
    print(f"{len(data)} charts ready in {LOCAL3 / key}")


def score(start, end, asof):
    key = names(start, end)
    history = raw_rows(start, end)
    data = panel(history, start, end=end, asof=asof)
    if manifest(data) != json.loads((OUT / f"{key}.json").read_bytes()):
        raise ValueError("Changed dates, ordering or prices in the chart packet")
    files = [LOCAL3 / key / f"{reviewer}.tsv" for reviewer in ("A", "B")]
    a, b = [ballot(f, len(data)) for f in files]
    hits = audit(history, retest_eve.latest)
    decisions = []
    for r in data:
        vx, nx = a[r["id"]]
        vy, ny = b[r["id"]]
        rows = candles(r)
        t = rows[-1].time
        latest = retest_eve.latest(rows, asof=t + DAY)
        z = latest[8]
        if hits.get((8, t)) != (z if z.state == "CONFIRMED" else None):
            raise ValueError("Decision differs from chronological replay")
        r.update(
            rows=rows, old=latest, reviewers="AB", notes=(nx, ny), votes={8: consensus(vx, vy, 8)}
        )
        record, _ = cell(r, 8, None, revised=z)
        decisions.append(record)
    target = OUT / f"{key}-decisions.csv"
    other = [load_csv(p) for p in OUT.glob("retest-forward-*-decisions.csv") if p != target]
    cumulative = combined([*other, decisions])
    freeze(OUT / f"{key}-votes.json", {p.name: sha(p) for p in files})
    save(target, decisions)
    metrics = [
        r | {"engine": "retest-eve"}
        for r in summarize(cumulative)
        if r["rule"] == "bullish_retest" and r["engine"] == "focus3"
    ]
    save(OUT / "retest-forward-metrics.csv", metrics)
    print(json.dumps(metrics[0], ensure_ascii=False))


def now_utc():
    return datetime.now(UTC)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("status", "prepare", "score"))
    parser.add_argument("--start", type=date.fromisoformat, default=FIRST_DAY)
    parser.add_argument("--end", type=date.fromisoformat)
    args = parser.parse_args()
    check_lock()
    now = now_utc()
    last = now.date() - timedelta(days=1)
    if args.mode == "status":
        print(
            "Last closed UTC date:",
            last,
            "| First prospective date:",
            FIRST_DAY,
            "| Available prospective calendar days:",
            max(0, (last - FIRST_DAY).days + 1),
        )
    else:
        end = args.end or min(last, args.start + timedelta(days=29))
        if end < args.start:
            parser.exit(2, "No closed UTC candle on or after the requested start.\n")
        action = collect if args.mode == "prepare" else score
        action(args.start, end, int(now.timestamp()))
