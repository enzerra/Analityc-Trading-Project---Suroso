"""Prospective evaluation of the locked v2 on the same blind ballots as v1."""

import json

from app.config import ROOT
from dataset.sources import DAY, midnight
from recognition316.inputs import day, validate
from scripts.blind316 import digest, freeze
from stage1.ballots import sha

from . import retest_tight, shape_review
from .packet import OUT
from .shape_metrics import RETEST, paired

LOCK = OUT / "retest-tight-lock.json"


def verify_lock():
    shape_review.verify_lock()
    for relative, expected in json.loads(LOCK.read_bytes()).items():
        if sha(ROOT / relative) != expected:
            raise ValueError(f"Changed v2 experiment: {relative}")
    return sha(LOCK)


def predict(folder, window, cohort, lock):
    t = window[-1].time
    if t < midnight(shape_review.FIRST):
        raise ValueError("No historical backfill for v2")
    packet = [{"day": day(t), "cohort": cohort, "bars": shape_review.prices(window)}]
    chart = digest(packet)
    if json.loads((folder / "predictions.json").read_bytes())["chart"] != chart:
        raise ValueError("Different chart in blind packet")
    path = folder / f"{retest_tight.NAME}.json"
    if not path.exists() and any(
        (folder / f"{kind}-{person}.json").exists()
        for person in "AB"
        for kind in ("jawaban", "sealed")
    ):
        raise ValueError("Cannot register a new prediction after review")
    _, z = retest_tight.classify(window, asof=t + DAY)
    hit = z.state == "CONFIRMED"
    freeze(path, {"lock": lock, "chart": chart, "hit": hit, "anchors": z.anchors})
    return packet, hit


def forward(rows, folder, asof):
    """Use every eligible date, including rejected charts. Never mix the two cohorts."""
    lock = verify_lock()
    closed = validate(rows, DAY, asof)
    by_time = {c.time: i for i, c in enumerate(closed)}
    fresh = midnight(shape_review.FRESH)
    panels = (
        ("context_overlap", midnight(shape_review.FIRST), min(fresh, asof - DAY + 1)),
        ("fresh", fresh, asof - DAY + 1),
    )
    results = []
    for panel, start, stop in panels:
        labels, hits = {}, {}
        awaiting = gaps = 0
        for t in range(start, stop, DAY):
            i = by_time.get(t)
            if i is None or i < 37 or closed[i - 37].time != t - 37 * DAY:
                gaps += 1
                continue
            dest = folder / day(t)
            packet, hit = predict(dest, closed[i - 37 : i + 1], panel, lock)
            votes = shape_review.ballots(dest, packet)
            if votes is None:
                awaiting += 1
                continue
            labels[t] = votes.get(RETEST, -1)
            hits[t] = hit
        row = paired(panel, retest_tight.NAME, RETEST, labels, hits)
        result = "diagnostic"
        if panel == "fresh":
            result = row["thresholds"] if labels and not awaiting and not gaps else "pending"
        results.append(
            row
            | {
                "reviewed": len(labels),
                "awaiting": awaiting,
                "gaps": gaps,
                "independent_result": result,
            }
        )
    return results
