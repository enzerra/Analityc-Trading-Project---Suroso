"""Compare every original 3.1.1 signal with 3.1.2 using only prices through confirmation."""

import argparse
import csv
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from scripts.methods_demo import TEMPLATE, require
from scripts.validate_samples import series_index, verify_shape


def number(value):
    return Decimal(str(value))


def pct(ratio):
    return f"{100 * ratio:.2f}%".replace(".", ",")


def assess(rule, bars, match):
    """Check the archived evidence independently of the scanner and its future targets."""
    flags, stats = verify_shape(rule, bars, match)
    require(not flags, f"Geometri awal tidak sesuai untuk {rule} {match['confirmation_date']}")
    ev = match["evidence"]
    points = ev["pivots"]
    up = match["direction"] == "bullish"
    last = bars[-1]
    close = number(last["close"])
    span = number(last["high"]) - number(last["low"])
    thin = False
    prices = [number(p["price"]) for p in points]
    if rule.startswith("double"):
        previous = [number(v) for v in stats["prior"]]
        if prices[0] > min(previous) if up else prices[0] < max(previous):
            flags.append(
                "Lembah pertama bukan titik terendah pada tren awal."
                if up
                else "Puncak pertama bukan titik tertinggi pada tren awal."
            )
        diff = abs(prices[0] - prices[2]) / (max(prices) - min(prices))
        note = f"Selisih kedua {'lembah' if up else 'puncak'} sebesar {pct(diff)} dari tinggi pola. Penutupan melewati garis leher untuk pertama kalinya setelah pivot terakhir."
    elif rule.endswith("shoulders"):
        days = [date.fromisoformat(p["date"]).toordinal() for p in points]
        for j, name in [(0, "Bahu kiri"), (2, "Kepala"), (4, "Bahu kanan")]:
            # Use an exact line interpolation, including equality with the shoulder.
            projected = prices[1] + (prices[3] - prices[1]) * (days[j] - days[1]) / (
                days[3] - days[1]
            )
            if projected == prices[j]:
                flags.append(name + " berimpit dengan garis leher.")
            elif (prices[j] > projected) == up:
                flags.append(name + " berada di sisi yang salah dari garis leher.")
        note = "Lima pivot terdeteksi. Jarak kepala dan kedua bahu diperiksa terhadap garis leher miring."
    elif rule.endswith("engulfing"):
        first = bars[-2]
        body = abs(number(first["open"]) - number(first["close"]))
        fraction = body / (number(first["high"]) - number(first["low"]))
        if fraction <= Decimal("0.1"):
            flags.append(
                "Badan pertama tidak melebihi 10% rentang candle sehingga terlalu mudah tertutup."
            )
        note = f"Badan kedua mencakup badan pertama. Proporsi badan terhadap rentang masing-masing candle adalah {pct(fraction)} dan {pct(stats['body_pct'] / 100)}."
    elif rule.endswith("pin_bar"):
        note = f"Sumbu {'bawah' if up else 'atas'} mencapai {pct(stats['wick_pct'] / 100)} dari rentang. Badan {pct(stats['body_pct'] / 100)} dan sumbu lain {pct(1 - (stats['wick_pct'] + stats['body_pct']) / 100)}."
    elif rule.endswith("triangle"):
        width = number(ev["zone"]["half_width"])
        move = abs(prices[3] - prices[1])
        before = abs(prices[1] - prices[0])
        after = abs(prices[3] - prices[2])
        if move <= width:
            flags.append(
                "Sisi miring bergeser sejauh setengah lebar zona atau kurang, sehingga terlalu datar."
            )
        if after >= before:
            flags.append("Rentang kedua ayunan tidak menyempit.")
        b, d, day = [
            date.fromisoformat(v) for v in (points[1]["date"], points[3]["date"], last["date"])
        ]
        edge = prices[1] + (prices[3] - prices[1]) * (day - b).days / (d - b).days
        center = number(ev["zone"]["center"])
        if edge >= center if up else edge <= center:
            flags.append("Pada hari konfirmasi kedua garis sudah bertemu atau berpotongan.")
        ratio = f"{move / width:.2f}".replace(".", ",")
        note = f"Perubahan sisi miring sebesar {ratio} kali setengah lebar zona. Rentang ayunan {'menyempit' if before > after else 'melebar'} sebesar {pct(abs(before - after) / before)}."
    elif rule in ("support_bounce", "resistance_rejection"):
        distance = abs(close - number(last["low" if up else "high"]))
        fraction = distance / span
        thin = 6 * distance < span
        note = f"{'Harga terendah menyentuh support' if up else 'Harga tertinggi menyentuh resistance'}. Penutupan kembali di {'atas' if up else 'bawah'} zona dengan jarak dari ekstrem sebesar {pct(fraction)} dari rentang harian."
        if thin:
            note += " Respons kurang dari seperenam rentang, sehingga tergolong tipis."
    elif rule.endswith("retest"):
        days = (date.fromisoformat(last["date"]) - date.fromisoformat(ev["breakout_date"])).days
        note = f"Kontak pertama pada hari ke-{days} setelah penembusan. Penutupan bertahan di {'atas' if up else 'bawah'} zona asli."
    elif rule in ("resistance_breakout", "support_breakdown"):
        boundary = number(ev["zone"]["upper" if up else "lower"])
        note = f"Penutupan pertama di {'atas resistance' if up else 'bawah support'} melewati batas zona sebesar {pct(abs(close - boundary) / boundary)}. Zona berasal dari dua pivot terkonfirmasi."
    else:
        raise ValueError("Aturan di luar cakupan audit")
    return {"flags": flags, "note": note, "stats": stats, "thin": thin}


def fixed_index(data, version):
    reports = data["reports"]
    require(reports and all(r["engine_version"] == version for r in reports), "Versi berbeda")
    baseline = series_index(reports[0])
    for report in reports[1:]:
        other = series_index(report)
        require(baseline.keys() == other.keys(), "Status deteksi berbeda antarhorizon")
        for key, row in baseline.items():
            require(
                all(
                    row[k] == other[key][k]
                    for k in ("evidence", "start_date", "confirmation_price", "direction", "score")
                ),
                "Bukti berubah antarhorizon",
            )
    return baseline


def compare_all(before, after):
    require(
        before["hash"] == after["hash"] and before["bars"] == after["bars"], "Data harga berbeda"
    )
    for left, right in zip(before["reports"], after["reports"], strict=True):
        require(
            left["horizon"] == right["horizon"]
            and [i["rules"] for i in left["items"]] == [i["rules"] for i in right["items"]],
            "Parameter pengujian berbeda",
        )
    original = fixed_index(before, "3.1.1")
    updated = fixed_index(after, "3.1.2")
    require(updated.keys() <= original.keys(), "Ada sinyal baru yang memerlukan audit tersendiri")
    positions = {b["date"]: i for i, b in enumerate(before["bars"])}
    rows = []
    for item in before["reports"][0]["items"]:
        for direction in before["directions"]:
            rule = item["rules"][direction]
            for key in sorted(k for k in original if k[0] == rule):
                match = original[key]
                pos = positions[key[1]]
                bars = before["bars"][max(0, pos - 39) : pos + 1]
                review = assess(rule, bars, match)
                current = updated.get(key)
                corrected = None
                if current and current["evidence"] != match["evidence"]:
                    replacement = assess(rule, bars, current)
                    require(
                        review["flags"] and not replacement["flags"],
                        "Perubahan pivot tidak terjelaskan",
                    )
                    corrected = {"evidence": current["evidence"], **replacement}
                else:
                    require(
                        bool(current) == (not review["flags"]),
                        f"Keputusan mesin berbeda untuk {key}",
                    )
                rows.append(
                    {
                        "rule": rule,
                        "date": key[1],
                        "bars": bars,
                        "evidence": match["evidence"],
                        "keep": bool(current),
                        "corrected": corrected,
                        **review,
                    }
                )
    require(len(rows) == len(original), "Daftar tidak lengkap")
    return rows


def write_reports(original, updated, folder):
    rows = compare_all(original, updated)
    report = {
        "samples": rows,
        "hash": original["hash"],
        "horizons": sorted(r["horizon"] for r in original["reports"]),
        "versions": ["3.1.1", "3.1.2"],
    }
    payload = json.dumps(report, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
    template = TEMPLATE.read_text(encoding="utf8")
    script = TEMPLATE.with_name("Validasi.js").read_text(encoding="utf8")
    folder.mkdir(parents=True, exist_ok=True)
    output = folder / f"Validasi-{len(rows)}"
    output.with_suffix(".html").write_text(
        template.replace("// PAGE_LOGIC", script).replace("<!--PAYLOAD-->", payload),
        encoding="utf8",
    )
    with output.with_suffix(".csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "Nomor",
                "Aturan",
                "Tanggal UTC",
                "Status",
                "Respons tipis",
                "Pemeriksaan awal",
                "Alasan perubahan",
                "Pivot baru",
            ]
        )
        for i, s in enumerate(rows, 1):
            changed = s["corrected"]
            label = "Dikoreksi" if changed else ("Lolos" if s["keep"] else "Tersaring")
            pivots = " / ".join(p["date"] for p in changed["evidence"]["pivots"]) if changed else ""
            writer.writerow(
                [
                    i,
                    s["rule"],
                    s["date"],
                    label,
                    "Ya" if s["thin"] else "",
                    s["note"],
                    " ".join(s["flags"]),
                    pivots,
                ]
            )
    print(output.with_suffix(".html").resolve())
    print("Diperiksa", len(rows), "lolos", sum(s["keep"] for s in rows))
    for field in ["flags", "thin", "corrected"]:
        print(field, [i for i, s in enumerate(rows, 1) if s[field]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("updated", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write_reports(
        json.loads((args.original / "audit.json").read_bytes()),
        json.loads((args.updated / "audit.json").read_bytes()),
        args.output,
    )
