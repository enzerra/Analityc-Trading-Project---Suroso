"""Diagnostik tambahan setelah hasil panel utama. Jangan memakai hasilnya untuk tuning."""

from fractions import Fraction
from functools import lru_cache

import numpy as np

from comparison import exhaustive
from detector import ARMS, FORMS, Profile, dedupe, scan, setup
from synthetic import POS, SEEDS, panel, write


def match_intervals(predicted, labels):
    """Matching tepat untuk blok kecil. Setiap entri berbentuk (mulai, akhir, D, id)."""
    if len(labels) > 12 or len(predicted) > 100:
        raise ValueError("fixture terlalu besar")
    labels = sorted(labels, key=lambda x: x[3])
    predicted = sorted(predicted, key=lambda x: x[3])

    @lru_cache(None)
    def best(i, used):
        if i == len(predicted):
            return (0, Fraction(0), 0, ())
        choices = [best(i + 1, used)]
        a, b, d, pid = predicted[i]
        for j, (l, r, t, uid) in enumerate(labels):
            if used & (1 << j) or abs(t - d) > 2:
                continue
            ratio = Fraction(
                max(0, min(b, r) - max(a, l) + 1), max(b, r) - min(a, l) + 1
            )
            if ratio < Fraction(1, 2):
                continue
            n, overlap, delta, pairs = best(i + 1, used | (1 << j))
            choices.append(
                (n - 1, overlap - ratio, delta + abs(t - d), ((pid, uid), *pairs))
            )
        return min(choices)

    return best(0, 0)[3]


def evaluate_panels(form):
    trials = [
        (kind, rep, raw)
        for seed, kind, rep, raw in panel(form)
        if seed == SEEDS[0] and rep < 10
    ]
    profile = Profile(setup(form))
    values = np.concatenate([p[2] for p in trials])
    lengths = [n + 1 for _, _, y in trials for n in range(len(y))]
    starts, ends, scores = exhaustive(values, lengths, [profile.tpl[0]])
    offset = 0
    records = []
    for kind, rep, y in trials:
        last = len(y) - 1
        labels = [(0, last, last, "target")] if kind in POS else []
        lo, hi = np.searchsorted(ends, [offset, offset + len(y)])
        rows = scan(y, list(range(1, len(y) + 1)), profile)
        for arm in ARMS:
            if arm in ARMS[:3]:
                s = scores[0, :, ARMS.index(arm)]
                candidates = [
                    {
                        "start": int(starts[i]) - offset,
                        "d": int(ends[i]) - offset,
                        "id": str(i),
                        "score": float(s[i]),
                    }
                    for i in np.flatnonzero(s[lo:hi] >= 0.85) + lo
                ]
            else:
                candidates = [
                    {
                        "start": r["start"],
                        "d": r["d"],
                        "id": r["id"],
                        "cost": r["cost"],
                        "alpha": r["alpha"],
                        "score": r["scores"][arm],
                    }
                    for r in rows
                ]
            events = dedupe(candidates)
            predicted = [(r["start"], r["d"], r["d"], r["id"]) for r in events]
            tp = len(match_intervals(predicted, labels))
            negative = int(not labels)
            records.append(
                {
                    "method": arm,
                    "form": form,
                    "kind": kind,
                    "rep": rep,
                    "tp": tp,
                    "fp": len(events) - tp,
                    "fn": len(labels) - tp,
                    "negative": negative,
                    "negative_hit": negative * int(bool(events)),
                    "events": len(events),
                }
            )
        offset += len(y)
    return records


def run():
    data = [row for f in FORMS for row in evaluate_panels(f)]
    totals = []
    for group in (*FORMS, "all"):
        for arm in ARMS:
            rows = [
                r
                for r in data
                if r["method"] == arm and (r["form"] == group or group == "all")
            ]
            t = {
                x: sum(r[x] for r in rows)
                for x in ("tp", "fp", "fn", "negative", "negative_hit", "events")
            }
            tp, fp, fn = t["tp"], t["fp"], t["fn"]
            totals.append(
                dict(
                    form=group,
                    method=arm,
                    cases=len(rows),
                    **t,
                    precision=tp / (tp + fp) if tp + fp else None,
                    recall=tp / (tp + fn),
                    f1=2 * tp / (2 * tp + fp + fn),
                    neg_hit_rate=t["negative_hit"] / t["negative"],
                )
            )
    write("streaming.csv", totals)
    write("streaming_detail.csv", data)
    return totals[-7:]


if __name__ == "__main__":
    print(run())
