"""Score private Support Bounce transfer panels without publishing chart signals."""

import argparse
import csv
import json

from recognition316.metrics import save
from scripts.blind316 import freeze
from stage1.ballots import candles, sha
from stage1.panels import manifest, parse

from . import shadow_wick, support_panel, support_reclaim
from .evaluate import cell, summarize
from .packet import DAY, LOCAL3, OUT
from .retest_check import audit
from .retest_enrichment import gemini
from .retest_panel import kraken
from .shadow_zones import old_decisions
from .study import consensus


def ballots(path, size):
    votes = {}
    with path.open(encoding="utf-8-sig", newline="") as fp:
        reader = csv.DictReader(fp, delimiter="\t")
        if reader.fieldnames != ["id", "s", "note"]:
            raise ValueError("Invalid support ballot fields")
        for row in reader:
            i = int(row["id"])
            if None in row or i in votes or not row["s"] or not (row["note"] or "").strip():
                raise ValueError(f"Invalid support ballot {i}")
            parse(row["s"], 0)
            votes[i] = row
    if set(votes) != set(range(1, size + 1)):
        raise ValueError("Incomplete support review")
    return votes


def check_lock():
    root = OUT.parent.parent
    for path, digest in json.loads((OUT / "support-reclaim-lock.json").read_bytes()).items():
        if sha(root / path) != digest:
            raise ValueError(f"Support detector or test input changed: {path}")


def run(venue):
    check_lock()
    name = f"support-{venue}"
    folder = LOCAL3 / name
    sample = support_panel.sample(venue)
    if manifest(sample) != json.loads((OUT / f"{name}.json").read_bytes()):
        raise ValueError("Test chart packet changed")
    files = [folder / f"{by}.tsv" for by in ("A", "B")]
    a, b = [ballots(p, len(sample)) for p in files]
    freeze(folder / "votes.json", {f.name: sha(f) for f in files})
    replay = audit(gemini() if venue == "gemini" else kraken(), support_reclaim.latest)
    decisions = []
    previous = []
    for r in sample:
        i = r["id"]
        bars = candles(r)
        t = bars[-1].time
        row = r | {
            "rows": bars,
            "old": old_decisions(bars),
            "reviewers": "AB",
            "notes": (a[i]["note"], b[i]["note"]),
            "votes": {4: consensus(a[i]["s"], b[i]["s"], 4)},
        }
        before = shadow_wick.latest(bars, asof=t + DAY)[4]
        after = support_reclaim.latest(bars, asof=t + DAY)[4]
        if replay.get((4, t)) != (after if after.state == "CONFIRMED" else None):
            raise ValueError(f"Chart and chronological result differ: {i}")
        prev = cell(row, 4, None, revised=before)[0]
        out = cell(row, 4, None, revised=after)[0]
        out.update(
            previous=prev["new"],
            previous_outcome=prev["new_outcome"],
            previous_reason=prev["new_reason"],
        )
        decisions.append(out)
        previous.append(prev)
    metrics = []
    for group in ("all", "random", "near_floor"):
        for rows, name in ((decisions, "reclaim"), (previous, "wick")):
            part = [r for r in rows if group == "all" or r["stratum"] == group]
            for s in summarize(part):
                if s["rule"] != "support_bounce" or (s["engine"] == "stage1" and name == "wick"):
                    continue
                metrics.append(
                    s | {"subset": group, "engine": name if s["engine"] == "focus3" else "3.1.5"}
                )
    save(folder / "decisions.csv", decisions)
    save(folder / "metrics.csv", metrics)
    print(f"{venue}: {len(sample)} private chart decisions match chronological replay")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("venue", choices=("gemini", "kraken"))
    run(parser.parse_args().venue)
