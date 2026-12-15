"""Describe failure on the exact common reference candle without changing labels or scoring."""

from .core import View, range_unit
from .fit import load_csv
from .inputs import DAY, RULES, archive, original
from .metrics import save
from .reclaim import recovery_profile
from .stream import Scanner, replay
from .zone_check import check_packet
from .zone_review import DIR, SIDES, packet


def evidence(rows, k, common):
    v = View(rows, 1 if k == 4 else -1)
    d = v.d
    unit = range_unit(rows, "median")
    low, close = v.l, v.c
    span = v.h[d] - low[d]
    valid = [j for j in v.turns[0] if j + 1 in common and d - j <= 35]
    wick = (min(v.o[d], close[d]) - low[d]) / span if span else 0
    recovery = (close[d] - low[d]) / span if span else 0
    info = {
        "common_pivots": ",".join(map(str, sorted(common))),
        "matching_extrema": ",".join(str(i + 1) for i in valid),
        "wick_fraction": wick,
        "close_fraction": recovery,
        "pivot": None,
        "edge_u": None,
        "previous_u": None,
        "close_u": None,
    }
    if not common:
        return info | {"reason": "different_anchors"}
    if not valid:
        return info | {"reason": "no_matching_pivot"}
    pivot = min(valid, key=lambda j: abs(low[j] - low[d]))
    center = low[pivot]
    info.update(
        pivot=pivot + 1,
        edge_u=(low[d] - center) / unit,
        previous_u=(close[d - 1] - center) / unit,
        close_u=(close[d] - center) / unit,
    )
    if wick < 1 / 3 or recovery < 0.6:
        why = "wick_or_close"
    elif not -0.75 <= info["edge_u"] <= 0.25:
        why = "outside_zone"
    elif min(info["previous_u"], info["close_u"]) <= 0.25:
        why = "insufficient_clearance"
    else:
        why = "broken_history"
    return info | {"reason": why}


def main():
    missed = []
    for items, file, names in (
        (packet(), "retro-charts.csv", ("M", "N")),
        (check_packet(), "check-charts.csv", ("P", "Q")),
    ):
        bars = {item["id"]: item["rows"] for item in items}
        for r in load_csv(DIR / file):
            if r["label"] != "1" or r["recovery"] == "1":
                continue
            first, second = [set(map(int, r[n + "_pivots"].split(","))) for n in names]
            row = {key: r[key] for key in ("source", "chart", "date", "rule")}
            missed.append(
                row | evidence(bars[int(r["id"])], RULES.index(r["rule"]), first & second)
            )
    save(DIR / "misses.csv", missed)
    data = archive("coinbase_SOL_USD_1d")
    cfg = recovery_profile()
    s = Scanner("SOL-USD", DAY, cfg, SIDES)
    for c in data:
        s.push(c, asof=c.time + DAY)
    if s.events != replay(data, DAY, config=cfg, indices=SIDES):
        raise ValueError("Replay mismatch")
    old = set(original(data, DAY, SIDES))
    events = [e for e in s.events if e.state == "CONFIRMED"]
    if old != {(e.k, e.at - DAY) for e in events if e.reason == "3.1.5"}:
        raise ValueError("Lost old signal")
    save(
        DIR / "history.csv",
        [
            {
                "candles": len(data),
                "rule": RULES[k],
                "old": sum(j == k for j, t in old),
                "corrected": sum(e.k == k for e in events),
                "replay_equal": True,
            }
            for k in SIDES
        ],
    )


if __name__ == "__main__":
    main()
