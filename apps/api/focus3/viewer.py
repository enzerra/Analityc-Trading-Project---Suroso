"""Reuse the offline stage-one chart template with this study's three rules and panels."""

import json
from pathlib import Path

from .packet import LOCAL3, OUT

PANELS = {
    "final": "Putaran 3 · Coinbase · 723",
    "coinbase": "Putaran 2 · Coinbase · 175",
    "coingecko": "Putaran 2 · CoinGecko · 344",
    "test": "Putaran 1 · Uji utama · 150",
    "extension": "Putaran 1 · 1–14 Des 2026 · 14",
    "challenge": "Putaran 1 · Tambahan · 80",
    "dev": "Putaran 1 · Pengembangan · 90",
    "validation": "Putaran 1 · Validasi awal · 106",
    "retune": "Putaran 1 · Kalibrasi retest · 100",
}
REASONS = {
    "first exact retest": "Harga menyentuh puncak untuk pertama kali lalu ditutup di atas zona",
    "held closing floor": "Harga menguji dasar lama dan semua penutupan di antaranya tetap di atas dasar",
    "sweep reclaimed": "Sumbu menembus dasar utama lalu harga ditutup kembali di atasnya",
    "small or displaced response": "Rentang terlalu kecil atau jauh dari ekstrem empat hari terakhir",
    "precise retouch": "Harga kembali ke titik balik yang masih utuh dengan sumbu dan pemulihan kuat",
    "intact pivot recovery": "Harga menguji level yang masih utuh dan ditutup kembali di sisi asal",
    "first held pair retest": "Sentuhan pertama bertahan di atas zona dua puncak yang ditembus",
    "pair broken": "Sudah menembus zona, belum ada sentuhan pertama",
    "earlier contact": "Sentuhan pertama terjadi sebelum D",
    "failed first contact": "Harga menembus terlalu dalam atau penutupan gagal kembali di atas zona",
    "weak retest wick": "Sumbu uji balik terlalu pendek",
    "weak recovery": "Pemulihan terlalu kecil terhadap rentang candle",
    "no rejection wick": "Sumbu pantulan terlalu pendek",
    "no recent breakout": "Tidak ada penembusan yang memenuhi syarat selama tujuh hari terakhir",
    "no pivot": "Belum ada titik balik terkonfirmasi",
    "far": "Di luar toleransi sentuhan",
    "breached": "Level sebelumnya sudah rusak",
    "weak close": "Penutupan kurang kuat",
    "no nearby pivot": "Tidak ada titik balik yang cukup dekat",
    "secondary highs": "Puncak lokal masih di bawah batas rentang sebelumnya",
}


def render(charts):
    template = (Path(__file__).parent.parent / "stage1/review.html").read_text(encoding="utf8")
    start = template.index('<select id="fold">') + len('<select id="fold">')
    end = template.index("</select>", start)
    folds = {c["details"][0]["fold"] for c in charts}
    transfer = folds in ({"bitfinex"}, {"bitstamp"})
    stamp = folds == {"bitstamp"}
    extended = folds.intersection(("coinbase", "coingecko"))
    choices = "".join(
        f'<option value="{k}">{v} grafik</option>'
        for k, v in PANELS.items()
        if (k != "final" or k in folds) and (extended or k not in ("coinbase", "coingecko"))
    )
    if transfer:
        choices = f'<option value="{next(iter(folds))}">Uji lintas bursa · {144 if stamp else 240} grafik</option>'
    template = template[:start] + choices + template[end:]
    changes = [
        ("Lima pola", "Tiga pola"),
        ("3.1.5", "Tahap 1"),
        ("F1 versi Tahap 1", "F1 Tahap 1"),
        ("repeat(5,minmax", "repeat(3,minmax"),
        ("<span>Coinbase &nbsp;", '<span><span id="vendor">Coinbase</span> &nbsp;'),
        (
            "function init(){",
            'function init(){put("vendor",get("fold").value==="coingecko"?"CoinGecko":"Coinbase")',
        ),
        ('"Resistance Breakout","Support Breakdown",', ""),
        (
            'get("fold").value==="audit"?["all","pilot","additional","check"]',
            '["extension","retune","challenge","coinbase","coingecko","final"].includes(get("fold").value)?["all"]',
        ),
        (
            "const samples={",
            'const samples={remaining:"Replikasi",daily:"Harian",proximity:"Pilihan dekat puncak",support:"Dekat dasar",resistance:"Dekat puncak",',
        ),
        (
            "const reasons={",
            "const reasons={" + json.dumps(REASONS, ensure_ascii=False)[1:-1] + ",",
        ),
        (
            'get("note").hidden=!(d.fold==="test"&&error)',
            'get("note").hidden=!error||!packet.notes[d.fold+"-"+d.id+"-"+rule]',
        ),
        ("packet.notes[d.id]", 'packet.notes[d.fold+"-"+d.id+"-"+rule]'),
    ]
    if transfer:
        changes.extend(
            [
                ("Tiga pola", "Dua pola"),
                ("Tahap 1", "Revisi support" if stamp else "Putaran 3"),
                ("repeat(3,minmax", "repeat(2,minmax"),
                ('"Resistance Rejection",', ""),
                ("Coinbase", "Bitstamp" if stamp else "Bitfinex"),
                ('["all","random","enriched"]', '["all","random","support","return"]'),
            ]
        )
    for source, dest in changes:
        if source not in template:
            raise ValueError(f"Template changed at {source}")
        template = template.replace(source, dest)
    path = OUT / "review.json"
    data = {"notes": json.loads(path.read_bytes()) if path.exists() else {}, "charts": charts}
    return template.replace(
        "/*DATA*/",
        json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c"),
    )


if __name__ == "__main__":
    charts = json.loads((LOCAL3 / "visual.json").read_bytes())
    for name in ("replication", "last"):
        file = LOCAL3 / f"{name}-visual.json"
        if file.exists():
            charts.extend(json.loads(file.read_bytes()))
    out = LOCAL3 / "BackSketch-Tiga.html"
    out.write_text(render(charts), encoding="utf8")
    print(out)
    for name, vendor in (("transfer", "Bitfinex"), ("stamp", "Bitstamp")):
        file = LOCAL3 / f"{name}-visual.json"
        if file.exists():
            out = LOCAL3 / f"BackSketch-{vendor}.html"
            out.write_text(render(json.loads(file.read_bytes())), encoding="utf8")
            print(out)
