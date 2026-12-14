"""Replay private artifacts and export only aggregate research results locally."""

import csv
import json
from argparse import ArgumentParser
from itertools import product
from pathlib import Path
from shutil import copyfile

from benchmark import ALL, DEFAULT, HERE, MAIN, MODELS, PERIODS, YEARS, report

BASELINES = ("majority", "momentum20", "always_up", "always_down")
LABEL = {
    "RandomForest": "Random Forest",
    "MultiRocketHydra": "MultiROCKET-Hydra ringkas",
    "LightGBM": "LightGBM",
    "XGBoost": "XGBoost",
    "majority": "Mayoritas data latih",
    "momentum20": "Momentum 20 candle",
    "always_up": "Selalu naik",
    "always_down": "Selalu turun",
    "V3": "V3",
}
CRITERIA = {
    "balanced_above_half_each_year": "Balanced accuracy di atas 50% setiap tahun",
    "beats_both_2026": "Akurasi 2026 mengungguli mayoritas dan momentum",
    "positive_lower_bound": "Batas bawah selisih terhadap mayoritas di atas nol",
    "not_worse_on_v3_dates": "Akurasi pada kejadian yang sama setidaknya menyamai V3",
}


def index_results(rows):
    by_key = {(r["series"], int(r["days"]), r["year"], r["model"]): r for r in rows}
    expected = set(product(ALL, PERIODS, YEARS, MODELS + BASELINES))
    if len(rows) != len(by_key) or set(by_key) != expected:
        raise ValueError("Missing or duplicate benchmark scores")
    return by_key


def pct(value):
    return f"{float(value):.2%}".replace(".", ",")


def points(value):
    return f"{100 * value:+.2f}".replace(".", ",").replace("-", "−")


def render(rows, decision, matched):
    scores = index_results(rows)
    pick = decision["selected_2024_2025"]
    title = LABEL[pick]
    status = "lolos" if decision["eligible_for_future_shadow_trial"] else "belum lolos"
    events = decision["matched_v3_events"]
    eligible = decision["v3_events_in_period"]
    low, high = decision["paired_bootstrap_95"]
    delta = decision["delta_accuracy_vs_majority_2026"]
    primary = scores[MAIN, 14, "2026", pick]
    down = scores[MAIN, 14, "2026", "always_down"]
    uncertainty = (
        "Interval ini mencakup nol. Belum ada bukti kuat bahwa kandidat mengungguli mayoritas."
        if low <= 0 <= high
        else "Batas interval ini hanya berlaku pada periode uji yang tersedia."
    )
    lines = [
        "# BackSketch V4 · Prediksi arah SOL/USD 14 hari",
        "",
        (
            f"**{title}** terpilih dari hasil 2024–2025 dan {status} syarat uji bayangan. "
            "**V3 tetap aktif.**"
        ),
        "",
        (
            f"Pada 2026 kandidat benar **{primary['correct']}/{primary['n']}** kali "
            f"({pct(primary['accuracy'])}) pada seri harian CoinGecko. Selisih akurasi "
            f"terhadap mayoritas data latih sebesar **{points(delta)} poin persentase**. "
            f"Interval bootstrap 95% berkisar dari {points(low)} sampai {points(high)} poin persentase. "
            f"{uncertainty}"
        ),
        "",
        (
            f"Sebagai pembanding, tebakan selalu turun benar {down['correct']}/{down['n']} kali "
            f"({pct(down['accuracy'])}). Angka ini menggambarkan proporsi harga yang turun. "
            "Menebak satu arah menghasilkan balanced accuracy 50% ketika kedua arah muncul."
        ),
        "",
        "## Hasil utama",
        "",
        (
            "Kolom 2024, 2025 dan 2026 menampilkan balanced accuracy, rata-rata tingkat keberhasilan "
            "untuk arah naik dan turun. Kolom terakhir menghitung seluruh prediksi, termasuk "
            "harga datar sebagai salah. Pemilihan hanya memakai rata-rata 2024 dan 2025."
        ),
        "",
        "| Metode | 2024 | 2025 | Rerata 2024–25 | 2026 | Benar 2026 | Akurasi 2026 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for model in MODELS + BASELINES:
        a, b, c = [scores[MAIN, 14, y, model] for y in YEARS]
        mean = (float(a["balanced"]) + float(b["balanced"])) / 2
        lines.append(
            f"| {LABEL[model]} | {pct(a['balanced'])} | {pct(b['balanced'])} | "
            f"{pct(mean)} | {pct(c['balanced'])} | {c['correct']}/{c['n']} | {pct(c['accuracy'])} |"
        )
    lines += [
        "",
        "Jumlah tanggal uji dan hasil datar per tahun penutupan (UTC)",
        "",
    ]
    for year in YEARS:
        row = scores[MAIN, 14, year, pick]
        lines.append(
            f"- {year} mencakup {row['n']} tanggal dengan {row['flat']} harga datar."
        )
    lines += [
        "",
        "## Perbandingan dengan sinyal pola V3",
        "",
        (
            f"Ada **{events} dari {eligible}** kejadian V3 yang punya label dan tanggal "
            "uji 14 hari yang cocok. Satu tanggal dapat memuat beberapa pola. Perbandingan "
            "ini hanya berlaku untuk kejadian bersama pada 2024–2026. Model arah tidak "
            "mengukur kualitas pencarian sketsa atau ketepatan pengenalan bentuk."
        ),
        "",
        "| Tahun | Metode | Benar | Akurasi |",
        "|---|---|---:|---:|",
    ]
    for row in matched:
        total = row["year"] == "all"
        if row["model"] in ("V3", pick) or (total and row["model"] in BASELINES[:2]):
            year = "Gabungan" if total else row["year"]
            lines.append(
                f"| {year} | {LABEL[row['model']]} | {row['correct']}/{row['n']} | {pct(row['accuracy'])} |"
            )
    lines += ["", "## Syarat uji bayangan", ""]
    for key, ok in decision["checks"].items():
        lines.append(f"- [{'x' if ok else ' '}] {CRITERIA[key]}")
    lines += [
        "",
        f"## Uji tambahan {title} pada 2026",
        "",
        (
            "Setiap baris memakai model yang dilatih ulang untuk seri dan horizon itu. "
            "Beberapa seri berasal dari transaksi yang sama. Baca terpisah."
        ),
        "",
        "| Sumber dan interval SOL/USD | Horizon | Prediksi | Akurasi | Balanced accuracy | Mayoritas | Momentum |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for source, label in (
        (MAIN, "CoinGecko 1 hari"),
        ("coinbase_SOL_USD_1d", "Coinbase 1 hari"),
        ("coinbase_SOL_USD_4h", "Coinbase 4 jam"),
        ("coinbase_SOL_USD_1h", "Coinbase 1 jam"),
    ):
        for days in sorted(PERIODS):
            p, majority, momentum = [
                scores[source, days, "2026", m] for m in (pick, *BASELINES[:2])
            ]
            lines.append(
                f"| {label} | {days} hari | {p['n']} | {pct(p['accuracy'])} | "
                f"{pct(p['balanced'])} | {pct(majority['accuracy'])} | {pct(momentum['accuracy'])} |"
            )
    lines += [
        "",
        "## Batas interpretasi",
        "",
        (
            "- Seluruh tahun ini pernah ditinjau dalam riset terdahulu. Pengujian 2026 "
            "terpisah dari pemilihan kandidat namun tetap retrospektif. Periode pasar baru dibutuhkan."
        ),
        (
            "- Jendela 14 hari saling tumpang tindih. Interval memakai 5.000 sampel blok "
            "melingkar 28 hari berpasangan dan hanya berlaku untuk selisih utama tahun 2026."
        ),
        (
            "- Tiga model pohon memakai sembilan indikator dan kurva 32 titik. "
            "MultiROCKET-Hydra ringkas hanya memakai kurva. Paket fitur dan model dinilai bersama."
        ),
        "- Akurasi arah tidak mengukur laba, biaya transaksi, slippage atau risiko kerugian.",
        "",
        (
            "[Protokol](../PROTOCOL-ML.md) · [Cara mengulang](../README.md) · "
            "[Seluruh 14 seri dan 4 pembanding](scores.csv) · "
            "[Per kejadian V3, agregat tahunan](v3_comparison.csv) · [Keputusan](decision.json)"
        ),
    ]
    return "\n".join(lines) + "\n"


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT)
    args = parser.parse_args()
    report(args.out, ALL, replay=True)

    def read_csv(filename):
        with (args.out / filename).open(newline="", encoding="utf8") as f:
            return list(csv.DictReader(f))

    summary = render(
        read_csv("scores.csv"),
        json.loads((args.out / "decision.json").read_bytes()),
        read_csv("v3_comparison.csv"),
    )
    results = HERE / "results"
    results.mkdir(exist_ok=True)
    for name in ("scores.csv", "decision.json", "v3_comparison.csv"):
        copyfile(args.out / name, results / name)
    (results / "README.md").write_text(summary, encoding="utf8", newline="")


if __name__ == "__main__":
    main()
