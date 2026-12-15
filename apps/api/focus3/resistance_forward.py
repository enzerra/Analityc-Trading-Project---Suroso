"""Run the frozen Resistance Rejection candidate on randomly selected closed days."""

import argparse
import json
from datetime import UTC, date, datetime, timedelta
from random import Random

import httpx

from dataset.sources import coinbase, get_page, midnight
from recognition316.inputs import DAY
from recognition316.metrics import score
from scripts.blind316 import chart, freeze
from stage1.ballots import candles, sha
from stage1.panels import manifest

from . import resistance_rebound
from .evaluate import cell
from .packet import LOCAL3, OUT
from .resistance_check import ballots
from .retest_forward import FIRST_DAY, panel
from .shadow_zones import old_decisions
from .study import consensus, passed
from .verify import stream

PRIVATE = LOCAL3 / "resistance-forward"


def selected_dates(end):
    dates = []
    weeks = (end - FIRST_DAY).days // 7 + 1
    for week in range(weeks):
        generator = Random(20261215 + week)
        dates.extend(
            FIRST_DAY + timedelta(days=week * 7 + i) for i in sorted(generator.sample(range(7), 4))
        )
    return [d for d in dates if d <= end]


def metrics(rows):
    labels = {r["day"]: r["label"] for r in rows}
    hits = [r["day"] for r in rows if r["new"]]
    values = score(
        labels, hits, clusters={d: date.fromisoformat(d).toordinal() // 38 for d in labels}
    )
    return values | {
        "total": len(rows),
        "unknown": len(rows) - values["n"],
        "excluded_detections": len(hits) - values["detected"],
        "passes_targets": passed(values),
    }


def assessment(rows):
    if len({r["day"] for r in rows}) != len(rows):
        raise ValueError("Duplicate prospective review date")
    cumulative = metrics(rows)
    blocks = []
    pending = []
    positives = 0
    for r in sorted(rows, key=lambda r: r["day"]):
        pending.append(r)
        positives += r["label"] == 1
        if len(pending) >= 28 and positives >= 5:
            blocks.append({"start": pending[0]["day"], "end": r["day"]} | metrics(pending))
            pending = []
            positives = 0
    return {
        "cumulative": cumulative,
        "completed_blocks": blocks,
        "current_block_size": len(pending),
        "consistent": cumulative["passes_targets"]
        and len(blocks) >= 2
        and all(b["passes_targets"] for b in blocks[-2:]),
    }


def check_lock():
    root = OUT.parent.parent
    hashes = json.loads((OUT / "resistance-forward-lock.json").read_bytes())
    for relative, digest in hashes.items():
        if sha(root / relative) != digest:
            raise ValueError(f"Changed locked input {relative}")


def folder_for(d, asof):
    if d not in selected_dates(d):
        raise ValueError("Date is outside the preselected sample")
    if midnight(d) + DAY > asof:
        raise ValueError("UTC candle is still open")
    return PRIVATE / d.isoformat()


def saved_chart(d, asof, folder):
    source = folder / "source.json"
    rows = coinbase(json.loads(source.read_bytes()), DAY)
    r = panel(rows, d, end=d, asof=asof)[0]
    freeze(folder / "packet.json", {"manifest": manifest([r]), "ohlcv": sha(source)})
    return rows, r


def prepare(d, asof):
    folder = folder_for(d, asof)
    folder.mkdir(parents=True, exist_ok=True)
    source = folder / "source.json"
    t = midnight(d)
    if not source.exists():
        low = t - 37 * DAY
        with httpx.Client(timeout=20) as c:
            values = get_page(c, "SOL", {"start": low, "end": t, "granularity": DAY})
        raw = sorted(r for r in values if low <= r[0] <= t)
        panel(coinbase(raw, DAY), d, end=d, asof=asof)
        freeze(source, raw)
    _, r = saved_chart(d, asof, folder)
    picture = chart(r["bars"])
    path = folder / "001.png"
    if not path.exists():
        path.write_bytes(picture)
    if path.read_bytes() != picture:
        raise ValueError("Chart does not match the frozen price window")
    return path


def records_and_pending(end):
    days = selected_dates(end)
    records = []
    pending = []
    for d in days:
        path = PRIVATE / d.isoformat() / "decision.json"
        if not path.exists():
            pending.append(d)
            continue
        r = json.loads(path.read_bytes())
        if r["day"] != d.isoformat() or r["rule"] != "resistance_rejection":
            raise ValueError("Inconsistent private decision")
        if pending:
            raise ValueError("Found a scored chart after an earlier unscored chart")
        records.append(r)
    return records, pending


def score_day(d, asof):
    folder = folder_for(d, asof)
    target = folder / "decision.json"
    records, pending = records_and_pending(d)
    if target.exists():
        return assessment(records)
    if not pending or pending[0] != d:
        raise ValueError("Score the earliest selected date first")
    rows, r = saved_chart(d, asof, folder)
    files = [folder / f"{reviewer}.tsv" for reviewer in ("A", "B")]
    a, b = [ballots(path, 1)[1] for path in files]
    freeze(folder / "votes.json", {f.name: sha(f) for f in files})
    bars = candles(r)
    t = bars[-1].time
    z = resistance_rebound.latest(bars, asof=t + DAY)[5]
    replay = stream(rows, resistance_rebound.latest)
    if replay.get((5, t)) != (z if z.state == "CONFIRMED" else None):
        raise ValueError("Chart differs from chronological replay")
    row = r | {
        "rows": bars,
        "old": old_decisions(bars),
        "reviewers": "AB",
        "notes": (a["note"], b["note"]),
        "votes": {5: consensus(a["r"], b["r"], 5)},
    }
    result = cell(row, 5, None, revised=z)[0]
    freeze(target, result)
    return assessment([*records, result])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("status", "prepare", "score"))
    parser.add_argument("--day", type=date.fromisoformat)
    args = parser.parse_args()
    check_lock()
    now = datetime.now(UTC)
    end = now.date() - timedelta(days=1)
    records, pending = records_and_pending(end)
    if args.mode == "status":
        print(
            json.dumps(
                {"last_closed": end.isoformat(), "pending": [str(d) for d in pending]}
                | assessment(records)
            )
        )
        return
    d = args.day or next(iter(pending), None)
    if d is None:
        parser.exit(2, "No selected closed candle awaiting review.\n")
    asof = int(now.timestamp())
    if args.mode == "prepare":
        print(prepare(d, asof))
    else:
        score_day(d, asof)
        rows, _ = records_and_pending(end)
        print(json.dumps(assessment(rows)))


if __name__ == "__main__":
    main()
