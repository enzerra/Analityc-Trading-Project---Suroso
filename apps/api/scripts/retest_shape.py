"""Evaluate shape quality offline without reading outcomes from the price backtest."""

import json
from collections import Counter
from datetime import UTC, datetime

from focus3.packet import OUT, load_csv
from focus3.retest_shape import NAME, classify
from focus3.shape_metrics import RETEST, archive_scores, paired
from focus3.shape_review import forward, prices, to_rows, verify_lock
from recognition316.inputs import DAY, day
from recognition316.metrics import save
from scripts.blind316 import digest

from .retest_live import LOCAL, candles

DEST = LOCAL / "shape"


def exact_labels(windows):
    """Never transfer a label across venues, shifted dates or revised candles."""
    charts = json.loads((OUT / "replication.json").read_bytes())["charts"]
    refs = {c["day"]: c for c in charts if c["fold"] == "coingecko"}
    labels = {}
    for row in load_csv(OUT / "retest-expanded-labels.csv"):
        if row["venue"] != "coingecko":
            continue
        d = row["day"]
        if d in labels or d not in refs or d not in windows:
            raise ValueError("Missing or repeated CoinGecko chart")
        if int(row["id"]) != refs[d]["id"] or digest(prices(windows[d])) != refs[d]["hash"]:
            raise ValueError(f"Changed chart: {d}")
        labels[d] = int(row["label"])
    if set(labels) != set(refs):
        raise ValueError("Partial label set")
    return labels


def replay(rows):
    windows = {
        day(c.time): rows[i - 37 : i + 1]
        for i, c in enumerate(rows)
        if i >= 37 and c.time - rows[i - 37].time == 37 * DAY
    }
    labels = exact_labels(windows)
    decisions = []
    for d, window in windows.items():
        old, new = classify(window, asof=window[-1].time + DAY)
        for version, z in (("retest-eve", old), (NAME, new)):
            hit = z.state == "CONFIRMED"
            decisions.append(
                {
                    "day": d,
                    "version": version,
                    "hit": int(hit),
                    "breakout": day(z.anchors[-1]) if hit else None,
                    "close_inside_or_below": int(hit and window[-1].close <= z.line + z.width),
                    "reason": z.reason,
                    "label": labels.get(d),
                }
            )
    checks = []
    for v in ("retest-eve", NAME):
        rows_for_model = [r for r in decisions if r["version"] == v]
        hits = {r["day"]: r["hit"] for r in rows_for_model if r["day"] in labels}
        dates = Counter(r["breakout"] for r in rows_for_model if r["hit"])
        checks.append(
            paired("coingecko_replay", v, RETEST, labels, hits)
            | {
                "charts_all": len(windows),
                "hits_all": sum(dates.values()),
                "duplicate_breakouts": sum(n > 1 for n in dates.values()),
                "close_inside_or_below": sum(r["close_inside_or_below"] for r in rows_for_model),
            }
        )
    return checks, decisions


def main():
    verify_lock()
    DEST.mkdir(parents=True, exist_ok=True)
    archive = list(archive_scores())
    save(DEST / "archive.csv", archive)
    for panel in ("multicoin_challenge", "multicoin_random", "sol_coinbase_stage1"):
        subset = [r for r in archive if r["panel"] == panel]
        print(
            panel,
            "3.1.5:",
            sum(r["thresholds"] == "meets" for r in subset),
            "/",
            len(subset),
            "pola mencapai ketiga ambang historis",
        )
    now = datetime.now(UTC)
    rows = to_rows(candles(LOCAL, now.date()))
    closed = [r for r in rows if r.time + DAY <= int(now.timestamp())]
    future = forward(closed, DEST / "review", int(now.timestamp()))
    save(DEST / "prospective.csv", future)
    for r in future:
        if r["version"] == NAME:
            print(
                r["panel"],
                r["independent_result"],
                "| dinilai:",
                r["reviewed"],
                "| menunggu:",
                r["awaiting"],
                "| kosong:",
                r["gaps"],
            )
    historical = [r for r in closed if day(r.time) < "2026-12-15"]
    checks, decisions = replay(historical)
    save(DEST / "diagnostic.csv", checks)
    save(DEST / "decisions.csv", decisions)
    for r in checks:
        print(
            r["version"],
            "| sinyal:",
            r["hits_all"],
            "| breakout ganda:",
            r["duplicate_breakouts"],
            "| close tidak di atas zona:",
            r["close_inside_or_below"],
            "| uji ulang:",
            r["thresholds"],
        )
    print("Hasil deteksi bentuk SOL/USD:", DEST)


if __name__ == "__main__":
    main()
