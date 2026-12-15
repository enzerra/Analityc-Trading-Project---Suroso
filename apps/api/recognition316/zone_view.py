"""Local viewer for every reviewed case. Only text results go into research/."""

import json
from pathlib import Path

from .fit import load_csv
from .inputs import RULES, day
from .zone_check import check_packet
from .zone_review import DIR, ENGINES, WORK, packet


def outcome(r, engine):
    if r["label"] == "-1":
        return "?"
    return (
        ("TP" if r[engine] == "1" else "FN")
        if r["label"] == "1"
        else ("FP" if r[engine] == "1" else "TN")
    )


def group_charts(rows, items):
    groups = {}
    for r in rows:
        one = groups.setdefault(int(r["id"]), {})
        if r["rule"] in one:
            raise ValueError("Repeated decision")
        one[r["rule"]] = r
    result = []
    for item in sorted(items, key=lambda x: (x["source"] != "pilot", x["origin"])):
        group = groups.pop(item["id"])
        if set(group) != set(RULES[4:6]):
            raise ValueError("Missing decision")
        for r in group.values():
            if (r["date"], int(r["chart"]), r["source"]) != (
                item["day"],
                item["origin"],
                item["source"],
            ):
                raise ValueError("Misaligned chart")
        result.append(
            {
                "number": item["origin"],
                "date": item["day"],
                "panel": item["source"],
                "bars": [[day(c.time), c.open, c.high, c.low, c.close] for c in item["rows"]],
                "reviews": [group[k] for k in RULES[4:6]],
            }
        )
    if groups:
        raise ValueError("Unexpected decisions")
    return result


def main():
    charts = group_charts(load_csv(DIR / "retro-charts.csv"), packet())
    charts.extend(group_charts(load_csv(DIR / "check-charts.csv"), check_packet()))
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf8")
    payload = json.dumps(charts, ensure_ascii=False, allow_nan=False).replace("<", r"\u003c")
    WORK.mkdir(exist_ok=True, parents=True)
    (WORK / "Audit-Zona-SOL.html").write_text(
        template.replace("__DATA__", payload), encoding="utf8"
    )
    lines = [
        "# Pemeriksaan 180 grafik SOL/USD",
        "",
        "Dua kolom pola per grafik. Urutan pada setiap sel adalah suara kedua penilai AI (M/N atau P/Q), hasil 3.1.5, 3.1.6-rc, kandidat perubahan fungsi zona dan koreksi sumbu. Y berarti valid, N tidak, ? ragu. TP berarti terdeteksi tepat, FN terlewat, FP alarm palsu, TN ditolak tepat. Tanda ? menggantikan hasil ketika tidak ada kesepakatan tegas.",
        "",
        "[Alasan M/N](retro-charts.csv) · [Alasan P/Q](check-charts.csv) · [Metode](PROTOCOL.md) · [Ringkasan](README.md)",
    ]
    for panel, label in (
        ("pilot", "60 grafik awal"),
        ("additional", "60 grafik tambahan"),
        ("check", "60 grafik uji terpisah"),
    ):
        lines.extend(
            [
                "",
                "## " + label,
                "",
                "| Nomor | Tanggal UTC | Support Bounce | Resistance Rejection |",
                "|---:|---|---|---|",
            ]
        )
        for case in charts:
            if case["panel"] != panel:
                continue

            def cell(r):
                names = ("P", "Q") if r["source"] == "check" else ("M", "N")
                return (
                    "/".join(r[n] for n in names)
                    + " · "
                    + " / ".join(outcome(r, e) for e in (*ENGINES, "recovery"))
                )

            lines.append(
                "| "
                + " | ".join([str(case["number"]), case["date"], *map(cell, case["reviews"])])
                + " |"
            )
    (DIR / "CASES.md").write_bytes(("\n".join(lines) + "\n").encode())


if __name__ == "__main__":
    main()
