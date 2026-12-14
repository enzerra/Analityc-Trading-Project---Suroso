"""Audit the original sample identities and their OHLC geometry without calling the detector."""

import argparse
import csv
import json
from datetime import date
from math import isclose
from pathlib import Path
from statistics import linear_regression, median

from scripts.methods_demo import TEMPLATE, require, review_samples


def series_index(report):
    indexed = {
        (item["rules"][m["direction"]], m["confirmation_date"]): m
        for item in report["items"]
        for m in item["matches"]
    }
    require(len(indexed) == sum(len(item["matches"]) for item in report["items"]), "Sinyal ganda")
    return indexed


def verify_shape(rule, bars, match):
    """Return reasons for suppressing an otherwise valid 3.1.0 observation in 3.1.1."""
    ev = match["evidence"]
    sign = 1 if match["direction"] == "bullish" else -1
    day = bars[-1]
    dates = [b["date"] for b in bars]
    note = f"{rule} {dates[-1]}"

    def check(value):
        require(value, "Bukti tidak cocok dengan harga untuk " + note)

    check(dates[-1] == match["confirmation_date"] and day["close"] == match["confirmation_price"])
    pivots = ev["pivots"]
    ix = [dates.index(p["date"]) for p in pivots]
    check(ix == sorted(set(ix)))
    prices = [p["price"] for p in pivots]
    closes = [b["close"] for b in bars]
    flags = []
    stats = {}
    if rule.startswith("double") or rule.endswith("shoulders"):
        double = rule.startswith("double")
        check(len(ix) == (3 if double else 5))
        start = dates.index(match["start_date"])
        check(start < ix[0] and ix[-1] < len(bars) - 1)
        for j, i in enumerate(ix):
            side = sign * (-1) ** j
            check(pivots[j]["kind"] == ("trough" if side > 0 else "peak"))
            check(prices[j] == closes[i])
            check(all(side * (closes[k] - closes[i]) >= 0 for k in (i - 1, i + 1)))
        height = max(prices) - min(prices)
        check(abs(prices[-1] - prices[0]) <= height / (4 if double else 8) + 1e-10)
        slope = 0
        if double:
            step = (max(closes[start:-1]) - min(closes[start:-1])) / 8
            check(step > 0 and isclose(step, ev["dc_step"]))
            for j, i in enumerate(ix):
                hit = dates.index(pivots[j]["confirmed_on"])
                moves = [sign * (-1) ** j * (v - closes[i]) for v in closes[i + 1 : hit + 1]]
                check(moves and moves[-1] >= step and all(0 <= v < step for v in moves[:-1]))
        else:
            check(all(sign * (prices[k] - prices[2]) > 0 for k in (0, 4)))
            slope = (prices[3] - prices[1]) / (ix[3] - ix[1])
        line = [prices[1] + (i - ix[1]) * slope for i in range(len(bars))]
        check(isclose(line[-1], ev["neckline"][-1]["price"]))
        check(sign * (closes[-1] - line[-1]) > 0)
        check(all(sign * (closes[i] - line[i]) <= 1e-10 for i in range(ix[-1], len(bars) - 1)))
        anchor = ix[0]
    elif rule.endswith(("engulfing", "pin_bar")):
        o, h, l, c = (day[k] for k in ("open", "high", "low", "close"))
        body, span = abs(o - c), h - l
        check(span > 0 and body > 0)
        stats["body_pct"] = 100 * body / span
        if rule.endswith("pin_bar"):
            short, long = h - max(o, c), min(o, c) - l
            if sign < 0:
                short, long = long, short
            check(
                3 * body <= span + 1e-9 and 3 * long >= 2 * span - 1e-9 and 6 * short <= span + 1e-9
            )
            stats["wick_pct"] = 100 * long / span
            return flags, stats
        first = bars[-2]
        check(
            sign * (first["open"] - first["close"]) > 0
            and sign * (c - o) > abs(first["open"] - first["close"]) - 1e-10
        )
        check(sign * (c - first["open"]) >= 0 and sign * (first["close"] - o) >= 0)
        check(o != first["close"] or c != first["open"])
        if 3 * body <= span + 1e-10:
            flags.append("Badan kedua maksimal sepertiga rentang.")
        anchor = len(bars) - 2
    else:
        check_zone(rule, bars, ev, ix, sign, check)
        return flags, stats

    history = closes[anchor - 5 : anchor]
    if (
        anchor < 5
        or (date.fromisoformat(dates[anchor]) - date.fromisoformat(dates[anchor - 5])).days != 5
    ):
        flags.append("Riwayat lima hari tidak lengkap.")
    else:
        slope = linear_regression(range(5), history).slope
        stats.update(slope=slope, prior=history)
        if sign * slope >= -1e-10 or sign * (history[-1] - history[0]) >= 0:
            flags.append("Tren sebelumnya tidak mendukung pembalikan.")
    return flags, stats


def check_zone(rule, bars, ev, ix, sign, check):
    zone = ev["zone"]
    lo, hi = zone["lower"], zone["upper"]
    retest = rule.endswith("retest")
    end = len(bars) - 1
    on = [b["date"] for b in bars].index(ev["breakout_date"]) if retest else end
    check(
        on >= 30
        and (date.fromisoformat(bars[on]["date"]) - date.fromisoformat(bars[on - 30]["date"])).days
        == 30
    )
    width = median(x["high"] - x["low"] for x in bars[on - 14 : on]) / 4
    prices = []
    for i, p in zip(ix, ev["pivots"], strict=True):
        check(on - 28 <= i <= on - 3 and p["confirmed_on"] == bars[i + 2]["date"])
        others = bars[i - 2 : i] + bars[i + 1 : i + 3]
        peak = bars[i]["high"] > max(b["high"] for b in others)
        trough = bars[i]["low"] < min(b["low"] for b in others)
        check(peak != trough and p["kind"] == ("peak" if peak else "trough"))
        check(p["price"] == bars[i]["high" if peak else "low"])
        prices.append(p["price"])
    edge = "low" if sign == 1 else "high"
    outer, inner = (hi, lo) if sign == 1 else (lo, hi)
    check(sign * (bars[-1]["close"] - outer) > 0)
    bounce = rule in ("support_bounce", "resistance_rejection")
    if bounce or retest:
        check(lo <= bars[-1][edge] <= hi)
    if bounce:
        check(len(ix) == 1 and ev["pivots"][0]["kind"] == ("trough" if sign == 1 else "peak"))
        check(sign * (bars[-2]["close"] - outer) > 0)
        check(all(sign * (b["close"] - inner) >= 0 for b in bars[ix[0] + 1 : -1]))
        center = prices[0]
    else:
        triangle = rule.endswith("triangle")
        check(len(ix) == (4 if triangle else 2))
        other = 2 if triangle else 1
        center = (prices[0] + prices[other]) / 2
        check(abs(prices[0] - prices[other]) <= 2 * width + 1e-10)
        check(
            all(ev["pivots"][j]["kind"] == ("peak" if sign == 1 else "trough") for j in (0, other))
        )
        if triangle:
            check(all(ev["pivots"][j]["kind"] != ev["pivots"][0]["kind"] for j in (1, 3)))
            check(sign * (prices[3] - prices[1]) > 0 and sign * (inner - prices[3]) > 0)
        else:
            check(ix[1] - ix[0] >= 3)
        check(sign * (bars[on]["close"] - outer) > 0)
        check(all(sign * (b["close"] - outer) <= 0 for b in bars[ix[0] + 1 : on]))
        if retest:
            check(
                1 <= end - on <= 7 and all(sign * (b[edge] - outer) > 0 for b in bars[on + 1 : -1])
            )
    check(isclose(lo, center - width) and isclose(hi, center + width))


def validate(before, after):
    require(
        before["hash"] == after["hash"] and before["bars"] == after["bars"], "Data harga berbeda"
    )
    old = before["reports"]
    new = after["reports"]
    require(old and [r["horizon"] for r in old] == [r["horizon"] for r in new], "Horizon berbeda")
    for left, right in zip(old, new, strict=True):
        require(
            left["engine_version"] == "3.1.0" and right["engine_version"] == "3.1.1",
            "Versi berbeda",
        )
        require(
            [i["rules"] for i in left["items"]] == [i["rules"] for i in right["items"]],
            "Metode berbeda",
        )
    original = [series_index(r) for r in old]
    revised = [series_index(r) for r in new]
    # Recheck all accepted events, including the ones between the two visual examples.
    positions = {b["date"]: i for i, b in enumerate(before["bars"])}
    assessed = {}
    for current in original + revised:
        require(current.keys() <= original[0].keys(), "Ada sinyal baru di luar arsip awal")
    for key, m in original[0].items():
        pos = positions[key[1]]
        history = before["bars"][max(0, pos - 39) : pos + 1]
        flags, stats = verify_shape(key[0], history, m)
        for current in original + revised:
            if key in current:
                require(current[key]["evidence"] == m["evidence"], "Geometri berubah " + str(key))
        require(all(key in current for current in original), "Sampel asal hilang")
        require(
            all((key in current) == (not flags) for current in revised), "Hasil berbeda " + str(key)
        )
        assessed[key] = {
            "keep": not flags,
            "flags": flags,
            "stats": stats,
            "evidence": m["evidence"],
        }
    return [s | assessed[s["rule"], s["date"]] for s in review_samples(before)]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("original", type=Path)
    cli.add_argument("updated", type=Path)
    args = cli.parse_args()
    original = json.loads((args.original / "audit.json").read_bytes())
    updated = json.loads((args.updated / "audit.json").read_bytes())
    blind = (args.original / "Penilaian.html").read_text(encoding="utf8")
    frozen = json.loads(blind.split('id="raw" type="application/json">')[1].split("</script>")[0])
    require(
        frozen["samples"] == review_samples(original) and frozen["hash"] == original["hash"],
        "Sampel berubah",
    )
    samples = validate(original, updated)
    with (Path(__file__).resolve().parents[3] / "docs/validasi-30.csv").open(
        encoding="utf8"
    ) as notes:
        for sample, row in zip(samples, csv.DictReader(notes), strict=True):
            require(
                (sample["rule"], sample["date"]) == (row["aturan"], row["tanggal"]),
                "Identitas sampel berubah",
            )
            require(
                row["hasil"] == ("Lolos" if sample["keep"] else "Tersaring"), "Penilaian berbeda"
            )
            sample["note"] = row["catatan"]
    report = {
        "samples": samples,
        "hash": original["hash"],
        "horizons": sorted(r["horizon"] for r in updated["reports"]),
    }
    payload = json.dumps(report, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
    template = TEMPLATE.read_text(encoding="utf8")
    script = TEMPLATE.with_name("Validasi.js").read_text(encoding="utf8")
    output = args.original / "Validasi-30.html"
    output.write_text(
        template.replace("// PAGE_LOGIC", script).replace("<!--PAYLOAD-->", payload),
        encoding="utf8",
    )
    print(len(samples), "sampel. Tersaring", [i for i, s in enumerate(samples, 1) if not s["keep"]])
    print(output.resolve())


if __name__ == "__main__":
    main()
