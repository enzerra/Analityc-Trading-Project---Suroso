"""Original DTW threshold sensitivity without changing the reference version."""

from .diagnose import panels
from .inputs import DAY, LOCAL, original
from .metrics import save


def sweep():
    rows = []
    for ref, asset, end, _, bars, y in panels():
        if end >= "2026" or end[5:] < "02-07":
            continue
        ask = [k for k in range(4) if y[k] >= 0]
        if not ask:
            continue
        for t in (75, 80, 90):
            matches = original(bars, DAY, ask, t)
            rows.extend(
                {
                    "panel": ref,
                    "asset": asset,
                    "date": end,
                    "k": k,
                    "threshold": t,
                    "hit": int((k, bars[-1].time) in matches),
                }
                for k in ask
            )
    save(LOCAL / "thresholds.csv", rows)
    print(len(rows))


if __name__ == "__main__":
    sweep()
