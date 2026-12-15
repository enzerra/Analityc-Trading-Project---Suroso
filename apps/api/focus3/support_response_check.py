"""Compare locked Support Bounce revisions on private chart panels."""

import argparse
import json

from recognition316.metrics import save
from scripts.blind316 import freeze
from stage1.ballots import candles, sha
from stage1.panels import manifest

from . import shadow_wick, stamp, support_panel, support_response, support_restored, support_stamp
from .evaluate import cell, summarize
from .packet import DAY, LOCAL3, OUT, load_csv
from .retest_check import audit
from .retest_enrichment import gemini
from .retest_panel import kraken
from .shadow_zones import old_decisions
from .study import consensus
from .support_check import ballots, check_lock, run


def compare(venue, restored=False):
    check_lock()
    root = OUT.parent.parent
    bitstamp = venue == "bitstamp"
    detector = support_restored.latest if restored else support_response.latest
    prefix = "restored" if restored else "response"
    locks = json.loads((OUT / "support-response-lock.json").read_bytes())
    if restored:
        locks.update(json.loads((OUT / "support-restored-lock.json").read_bytes()))
    for path, digest in locks.items():
        if sha(root / path) != digest:
            raise ValueError(f"Support response lock mismatch: {path}")
    if venue == "kraken" and not restored:
        run(venue)
    folder = LOCAL3 / f"support-{venue}"
    charts = support_stamp.sample() if bitstamp else support_panel.sample(venue)
    if manifest(charts) != json.loads((OUT / f"support-{venue}.json").read_bytes()):
        raise ValueError("Support panel no longer matches the manifest")
    files = [folder / f"{n}.tsv" for n in ("A", "B")]
    a, b = [ballots(p, len(charts)) for p in files]
    if bitstamp:
        freeze(folder / "votes.json", {p.name: sha(p) for p in files})
    hashes = json.loads((folder / "votes.json").read_bytes())
    if any(sha(folder / name) != digest for name, digest in hashes.items()):
        raise ValueError("Votes changed")
    read = {"gemini": gemini, "kraken": kraken, "bitstamp": stamp.history}[venue]
    stream = audit(read(), detector)
    previous = {} if bitstamp else {int(r["id"]): r for r in load_csv(folder / "decisions.csv")}
    records = []
    baseline = []
    for r in charts:
        i = r["id"]
        bars = candles(r)
        t = bars[-1].time
        args = r | {
            "rows": bars,
            "old": old_decisions(bars),
            "reviewers": "AB",
            "notes": (a[i]["note"], b[i]["note"]),
            "votes": {4: consensus(a[i]["s"], b[i]["s"], 4)},
        }
        z = detector(bars, asof=t + DAY)[4]
        if stream.get((4, t)) != (z if z.state == "CONFIRMED" else None):
            raise ValueError(f"Wrong chronological choice on chart {i}")
        out = cell(args, 4, None, revised=z)[0]
        if bitstamp:
            before = cell(args, 4, None, revised=shadow_wick.latest(bars, asof=t + DAY)[4])[0]
            baseline.append(before)
            out["wick_outcome"] = before["new_outcome"]
        else:
            old = previous[i]
            if int(old["label"]) != out["label"] or old["day"] != out["day"]:
                raise ValueError("Paired outcomes use different label or date")
            out.update(
                reclaim=old["new"],
                reclaim_outcome=old["new_outcome"],
                wick_outcome=old["previous_outcome"],
            )
        records.append(out)
    revisions = []
    for group in ("all", "random", "near_floor"):
        part = [r for r in records if group == "all" or r["stratum"] == group]
        revisions.extend(
            s | {"subset": group, "engine": prefix if s["engine"] == "focus3" else "3.1.5"}
            for s in summarize(part)
            if s["rule"] == "support_bounce" and (bitstamp or s["engine"] == "focus3")
        )
        if bitstamp:
            part = [r for r in baseline if group == "all" or r["stratum"] == group]
            revisions.extend(
                s | {"subset": group, "engine": "wick"}
                for s in summarize(part)
                if s["rule"] == "support_bounce" and s["engine"] == "focus3"
            )
    save(folder / f"{prefix}-decisions.csv", records)
    save(folder / f"{prefix}-metrics.csv", revisions)
    print(f"{venue}: {len(records)} private responses verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("venue", choices=("gemini", "kraken", "bitstamp"))
    parser.add_argument("--restored", action="store_true")
    args = parser.parse_args()
    compare(args.venue, args.restored or args.venue == "bitstamp")
