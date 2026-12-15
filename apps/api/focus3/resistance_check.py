"""Private paired scoring for Resistance Rejection."""

import argparse
import csv
import json

from recognition316.metrics import save
from scripts.blind316 import freeze
from stage1.ballots import candles, sha
from stage1.panels import manifest, parse

from . import (
    resistance_context,
    resistance_kraken,
    resistance_panel,
    resistance_rebound,
    shadow_wick,
)
from .evaluate import cell, summarize
from .packet import DAY, LOCAL3, OUT
from .retest_check import audit
from .retest_enrichment import gemini
from .retest_panel import kraken
from .shadow_recheck import check_candidate
from .shadow_zones import old_decisions
from .study import consensus

DIR = LOCAL3 / "resistance-gemini"


def ballots(file, size):
    votes = {}
    with file.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        if reader.fieldnames != ["id", "r", "note"]:
            raise ValueError("Invalid resistance ballot header")
        for row in reader:
            i = int(row["id"])
            if None in row or i in votes or not row["r"] or not (row["note"] or "").strip():
                raise ValueError(f"Invalid resistance ballot row {i}")
            parse(row["r"], 1)
            votes[i] = row
    if set(votes) != set(range(1, size + 1)):
        raise ValueError("Missing blind reviews")
    return votes


def run(second=False, replay=False):
    check_candidate(True)
    root = OUT.parent.parent
    hashes = json.loads((OUT / "resistance-context-lock.json").read_bytes())
    if second or replay:
        hashes.update(json.loads((OUT / "resistance-rebound-lock.json").read_bytes()))
    for name, digest in hashes.items():
        if sha(root / name) != digest:
            raise ValueError(f"Changed resistance study input {name}")
    prefix = "resistance-kraken" if second else "resistance-gemini"
    folder = LOCAL3 / prefix
    panel = resistance_kraken.sample() if second else resistance_panel.sample()
    if manifest(panel) != json.loads((OUT / f"{prefix}.json").read_bytes()):
        raise ValueError("Change to sealed test windows")
    files = [folder / f"{p}.tsv" for p in ("A", "B")]
    a, b = [ballots(f, len(panel)) for f in files]
    freeze(folder / "sealed.json", {f.name: sha(f) for f in files})
    if second or replay:
        old_detector, new_detector = resistance_context.latest, resistance_rebound.latest
        old_name, new_name = "context", "rebound"
    else:
        old_detector, new_detector = shadow_wick.latest, resistance_context.latest
        old_name, new_name = "wick", "context"
    chronological = audit(kraken() if second else gemini(), new_detector)
    decisions = []
    before = []
    for r in panel:
        i = r["id"]
        bars = candles(r)
        t = bars[-1].time
        asof = t + DAY
        row = r | {
            "rows": bars,
            "old": old_decisions(bars),
            "reviewers": "AB",
            "notes": (a[i]["note"], b[i]["note"]),
            "votes": {5: consensus(a[i]["r"], b[i]["r"], 5)},
        }
        old = old_detector(bars, asof=asof)[5]
        new = new_detector(bars, asof=asof)[5]
        if chronological.get((5, t)) != (new if new.state == "CONFIRMED" else None):
            raise ValueError(f"Chronological mismatch on chart {i}")
        prev = cell(row, 5, None, revised=old)[0]
        record = cell(row, 5, None, revised=new)[0]
        record.update(
            previous=prev["new"],
            previous_outcome=prev["new_outcome"],
            previous_reason=prev["new_reason"],
            previous_marks=prev["new_marks"],
        )
        decisions.append(record)
        before.append(prev)
    results = []
    for group in ("all", "random", "near_peak"):
        for rows, name in ((decisions, new_name), (before, old_name)):
            part = [r for r in rows if group == "all" or r["stratum"] == group]
            for s in summarize(part):
                if s["rule"] != "resistance_rejection" or (
                    s["engine"] == "stage1" and name == old_name
                ):
                    continue
                results.append(
                    s | {"subset": group, "engine": name if s["engine"] == "focus3" else "3.1.5"}
                )
    label = "rebound-" if replay else ""
    save(folder / f"{label}decisions.csv", decisions)
    save(folder / f"{label}metrics.csv", results)
    print(f"{prefix}: {len(panel)} private chart decisions matched chronological replay")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--kraken", action="store_true")
    mode.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    run(args.kraken, args.replay)
