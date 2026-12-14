"""Post-hoc inspection of DC 25% on all labelled positive double patterns."""

from collections import Counter

import numpy as np
from app.engine.matching import limit_breakout, normalize, score_batch
from sol import DAY, panels, scan, template
from study import confirm, dc, save

from votes import DOUBLE, HERE, load


def diagnose(values, code):
    pivots = dc(values)[-3:]
    sign = 1 if code == "DB" else -1
    first_kind = "trough" if sign == 1 else "peak"
    if len(pivots) < 3 or [p[1] for p in pivots] != [
        first_kind,
        "peak" if sign == 1 else "trough",
        first_kind,
    ]:
        return "sequence"
    a, mid, c = (values[i] for i, _ in pivots)
    if abs(a - c) > (max(a, mid, c) - min(a, mid, c)) / 4:
        return "asymmetric"
    if sign * (values[-1] - mid) <= 0:
        return "no_break"
    if any(sign * (v - mid) > 0 for v in values[pivots[-1][0] : -1]):
        return "late"
    return "pass"


def inspect():
    reference = load()
    result = []
    for panel, bars, gold in panels():
        for code in sorted(DOUBLE):
            hits = scan(bars, code, "DC", 0.25)
            assert hits == {
                d
                for (d, k), row in reference[panel].items()
                if k == code and ("DC", "0.25") in row["votes"]
            }
            pattern = template(code)
            q = normalize([p.t for p in pattern.points], [p.p for p in pattern.points])
            for i, bar in enumerate(bars):
                if not gold.get((bar.date, code)):
                    continue
                stages = Counter()
                accepted = []
                for n in range(5, 18):
                    if i + 1 < n or bar.date - bars[i + 1 - n].date != (n - 1) * DAY:
                        continue
                    vals = [b.close for b in bars[i + 1 - n : i + 1]]
                    tag = diagnose(vals, code)
                    assert (tag == "pass") == confirm(vals, code, "DC", 0.25)
                    stages[tag] += 1
                    if tag == "pass":
                        batch = np.array([vals])
                        limit_breakout(batch)
                        _, scores = score_batch(q, batch, "dtw")
                        accepted.extend(scores)
                best = max(accepted, default=None)
                found = bar.date in hits
                reason = (
                    "hit"
                    if found
                    else "structure"
                    if best is None
                    else "score"
                    if best < 85
                    else "dedupe"
                )
                result.append(
                    {
                        "panel": panel,
                        "date": bar.date,
                        "code": code,
                        "status": reason,
                        "best_score": best,
                        **{
                            k: stages[k]
                            for k in (
                                "sequence",
                                "asymmetric",
                                "no_break",
                                "late",
                                "pass",
                            )
                        },
                    }
                )
    return result


if __name__ == "__main__":
    save(HERE / "audit.csv", inspect())
