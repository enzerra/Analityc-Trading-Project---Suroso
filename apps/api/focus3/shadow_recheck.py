"""Score the private shadow revision against both earlier engines."""

import argparse
import json

from recognition316.metrics import save
from scripts.blind316 import freeze
from stage1.ballots import candles, sha
from stage1.panels import manifest

from . import recovery, retest_panel, shadow_panel, shadow_refine, shadow_reserve, shadow_wick
from .evaluate import cell, summarize
from .packet import DAY, LOCAL3, OUT
from .retest_check import audit
from .shadow_zones import KEYS, PRIVATE, ballots, check_lock, old_decisions
from .study import consensus


def check_candidate(wick=False):
    check_lock()
    root = OUT.parent.parent
    hashes = json.loads((OUT / "shadow-zones-refine-lock.json").read_bytes())
    if wick:
        hashes.update(json.loads((OUT / "shadow-zones-reserve-lock.json").read_bytes()))
    for name, digest in hashes.items():
        if sha(root / name) != digest:
            raise ValueError(f"Changed shadow revision input {name}")


def run(replay=False, reserve=False, wick_replay=False):
    wick = reserve or wick_replay
    check_candidate(wick)
    panel = shadow_reserve if reserve else retest_panel if replay else shadow_panel
    previous, candidate = (shadow_refine, shadow_wick) if wick else (recovery, shadow_refine)
    rows = panel.sample()
    name = "shadow-zones-reserve" if reserve else "retest-unseen" if replay else "shadow-zones-new"
    if manifest(rows) != json.loads((OUT / f"{name}.json").read_bytes()):
        raise ValueError("Changed full chart packet")
    folder = PRIVATE if replay else LOCAL3 / name
    paths = [folder / f"{n}.tsv" for n in ("A", "B")]
    a, b = [ballots(p, len(rows)) for p in paths]
    freeze(folder / "revision-ballots.json", {p.name: sha(p) for p in paths})
    history = retest_panel.histories() if (replay or reserve) else shadow_panel.histories()
    venues = sorted({r["fold"] for r in rows})
    hits = {v: audit(history[v], candidate.latest) for v in venues}
    records = []
    preceding = []
    for r in rows:
        window = candles(r)
        t = window[-1].time
        x, y = a[r["id"]], b[r["id"]]
        row = r | {
            "rows": window,
            "old": old_decisions(window),
            "reviewers": "AB",
            "notes": (x["note"], y["note"]),
            "votes": {k: consensus(x[c], y[c], k) for k, c in zip(KEYS, "sr", strict=True)},
        }
        prev = previous.latest(window, asof=t + DAY)
        new = candidate.latest(window, asof=t + DAY)
        for k in KEYS:
            z = new[k]
            if hits[r["fold"]].get((k, t)) != (z if z.state == "CONFIRMED" else None):
                raise ValueError("Chronological and chart decisions differ")
            old = cell(row, k, None, revised=prev[k])[0]
            current = cell(row, k, None, revised=z)[0]
            current.update(
                previous=old["new"],
                previous_outcome=old["new_outcome"],
                previous_marks=old["new_marks"],
                previous_reason=old["new_reason"],
            )
            records.append(current)
            preceding.append(old)
    metrics = []
    fold = (
        "shadow_reserve"
        if reserve
        else "shadow_wick_replay"
        if wick_replay
        else "shadow_replay"
        if replay
        else "shadow_new"
    )
    for group in ("all", *venues):
        for batch, engine in ((records, "revision"), (preceding, "previous")):
            part = [r | {"fold": fold} for r in batch if group == "all" or r["fold"] == group]
            for s in summarize(part):
                if s["rule"] == "micro" or (engine == "previous" and s["engine"] == "stage1"):
                    continue
                metrics.append(
                    s | {"subset": group, "engine": "3.1.5" if s["engine"] == "stage1" else engine}
                )
    prefix = "wick" if wick else "revision"
    save(folder / f"{prefix}-decisions.csv", records)
    save(folder / f"{prefix}-metrics.csv", metrics)
    print(len(records), "private pattern decisions validated")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--replay", action="store_true")
    mode.add_argument("--reserve", action="store_true")
    mode.add_argument("--wick-replay", action="store_true")
    args = parser.parse_args()
    run(args.replay, args.reserve, args.wick_replay)
