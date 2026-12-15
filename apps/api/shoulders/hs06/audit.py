"""Audit kasus positif yang tidak mendapat usulan dari generator HS-05."""

import csv
from itertools import combinations
from statistics import median

from ..hs03.compare import observations
from ..hs03.panels import base
from ..hs04.detector import EPS, confirmed
from ..hs05 import calibrate as previous
from ..hs05.compare import PRIMARY
from ..hs05.detector import HS, IH, stream

OUT = base.ROOT / "research/shoulders/hs06"


def save(name, rows):
    with (OUT / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def stages(x, r, engines):
    y = [v.close if r == HS else -v.close for v in x]
    d = len(y) - 1
    peaks = [i for i in range(5, d) if y[i - 1] <= y[i] > y[i + 1]]
    triples = duration = trend = cross = raw = prior = 0
    for a, c, e in combinations(peaks, 3):
        if y[c] <= max(y[a], y[e]) or max(y[e + 1 :]) > y[e]:
            continue
        b = min(range(a + 1, c), key=y.__getitem__)
        f = min(range(c + 1, e), key=y.__getitem__)
        h = y[c] - min(y[b], y[f])
        if min(y[a] - y[b], y[e] - y[f]) <= 0:
            continue
        triples += 1
        slope = (y[f] - y[b]) / (f - b)
        gaps = tuple((y[b] - y[i] + slope * (i - b)) / h for i in range(e, d + 1))
        raw += int(max(gaps[:-1]) <= EPS and gaps[-1] > EPS)
        prior += int(max(gaps[:-1]) > EPS and gaps[-1] > EPS)
        if max(c - a, e - c) > 4 * min(c - a, e - c) or d - e > (1.5 if r == IH else 1) * (e - c):
            continue
        duration += 1
        p = y[a - 5 : a]
        if abs(y[f] - y[b]) > 0.45 * h or y[a] <= median(p) or y[a] - min(p) < 0.35 * h:
            continue
        trend += 1
        if r == HS:
            ok = (
                max(gaps[:-1]) <= EPS
                and gaps[-1] > EPS
                and (gaps[-1] >= engines[0].margin or (y[-2] - y[-1]) / h >= engines[1].step)
            )
        else:
            steps = tuple((y[i - 1] - y[i]) / h for i in range(e + 1, d + 1))
            vol = median(abs(y[i] - y[i - 1]) for i in range(a - 4, e + 1)) / h
            ok = confirmed(gaps, steps, vol, engines[2])
        cross += int(ok)
    stage = next(
        (
            k
            for k, n in (
                ("step", y[d] < y[d - 1]),
                ("pivots", triples),
                ("duration", duration),
                ("trend_or_tilt", trend),
                ("confirmation", cross),
            )
            if not n
        ),
        "remaining_shape",
    )
    prev = [
        (x[-1].date - day).days
        for rule, day, _ in stream(x, engines, asof=x[-1].close_at)
        if rule == r
    ]
    if 0 in prev:
        raise ValueError("Kandidat HS-05 sudah ada")
    return {
        "peaks": len(peaks),
        "triples": triples,
        "raw_cross": raw,
        "earlier_cross": prior,
        "duration": duration,
        "trend_tilt": trend,
        "confirmed": cross,
        "stage": stage,
        "prior_proposal_days": min(prev, default=None),
    }


def main():
    engines, _ = previous.locked()
    with (previous.OUT / "coverage.csv").open(encoding="utf8") as f:
        expected = {
            (row["panel"], row["case"], row["rule"])
            for row in csv.DictReader(f)
            if row["stage"] == "absent" and row["panel"] in PRIMARY
        }
    result = []
    for panel, key, _, a, x, y in observations():
        for r, label in y.items():
            if (panel, key, r) not in expected:
                continue
            if label != 1:
                raise ValueError("Label bukan positif")
            result.append(
                {
                    "panel": panel,
                    "case": key,
                    "asset": a,
                    "rule": r,
                    "D": str(x[-1].date),
                    **stages(x, r, engines),
                }
            )
    if len(expected) != 11 or len(result) != len(expected):
        raise ValueError("Kasus audit tidak lengkap")
    save("audit", result)
    for v in result:
        print(v["asset"], v["stage"], v["raw_cross"], v["earlier_cross"], v["prior_proposal_days"])


if __name__ == "__main__":
    main()
