"""Per-pattern checks on explicit labels. Do not pool sources, cohorts or directions."""

from collections import Counter

from dataset.sample18 import RULES
from recognition316.metrics import ratio, wilson

from .packet import OUT, load_csv
from .study import TARGET, passed

RETEST = "bullish_retest"


def metrics(panel, version, pattern, tp, fp, fn, tn, unknown=0, excluded=None):
    counts = (tp, fp, fn, tn, unknown)
    if pattern not in RULES or any(type(n) is not int or n < 0 for n in counts):
        raise ValueError("Invalid pattern or count")
    if excluded is not None and not 0 <= excluded <= unknown:
        raise ValueError("Invalid excluded detections")
    precision = ratio(tp, tp + fp)
    recall = ratio(tp, tp + fn)
    f1 = ratio(2 * tp, 2 * tp + fp + fn)
    fields = {"precision": precision, "recall": recall, "f1": f1}
    pl, ph = wilson(tp, tp + fp)
    rl, rh = wilson(tp, tp + fn)
    # Compare before rounding. Missing scores can never count as passing.
    result = "meets" if passed(fields) else "below" if tp + fn else "no_positives"
    return {
        "panel": panel,
        "version": version,
        "pattern": pattern,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "unknown": unknown,
        "excluded_hits": excluded,
        **fields,
        "precision_low": pl,
        "precision_high": ph,
        "recall_low": rl,
        "recall_high": rh,
        "thresholds": result,
        "missing_or_below": "|".join(
            k for k, v in TARGET.items() if fields[k] is None or fields[k] < v
        ),
    }


def paired(panel, version, pattern, labels, hits):
    """Each endpoint can have one binary prediction and one consensus label."""
    if set(labels) != set(hits) or set(labels.values()) - {-1, 0, 1} or set(hits.values()) - {0, 1}:
        raise ValueError("Decision coverage or codes differ")
    cells = Counter((y, hits[d]) for d, y in labels.items())
    return metrics(
        panel,
        version,
        pattern,
        cells[1, 1],
        cells[0, 1],
        cells[1, 0],
        cells[0, 0],
        cells[-1, 0] + cells[-1, 1],
        cells[-1, 1],
    )


def archive_scores():
    """These counts only describe the original locked 3.1.5 model."""
    rows = load_csv(OUT.parent / "labels18/holdout315/comparison.csv")
    for group in ("challenge", "random"):
        group_rows = [
            r
            for r in rows
            if r["panel"] == "holdout315"
            and r["version"] == "3.1.5"
            and r["split"] == "test"
            and r["group"] == group
            and r["pattern"] != "micro"
        ]
        if Counter(r["pattern"] for r in group_rows) != Counter(RULES):
            raise ValueError("Expected all 18 patterns exactly once")
        for r in group_rows:
            yield metrics(
                "multicoin_" + group,
                "3.1.5",
                r["pattern"],
                *(int(r[k]) for k in ("tp", "fp", "fn", "tn", "unsure")),
            )
    for r in load_csv(OUT.parent / "stage1/metrics.csv"):
        if r["rule"] != "micro" and (r["fold"], r["subset"], r["review"], r["engine"]) == (
            "test",
            "all",
            "label",
            "3.1.5",
        ):
            yield metrics(
                "sol_coinbase_stage1",
                "3.1.5",
                r["rule"],
                *(int(r[k]) for k in ("tp", "fp", "fn", "tn", "unknown", "excluded_detections")),
            )
