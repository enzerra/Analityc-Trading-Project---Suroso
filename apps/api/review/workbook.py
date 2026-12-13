"""Private Excel review packets. Only anonymous case codes and normalized charts leave the operator."""

from io import BytesIO
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.drawing.image import Image as ExcelImage
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from PIL import Image, ImageDraw

from review.panel import CHOICES, WIDTH

NAVY = "102B43"
TEAL = "007E78"


def chart(points):
    """Render an unlabeled line chart without embedding market values or dates."""
    w, h = 320, 124
    scale = 3
    image = Image.new("RGB", (w * scale, h * scale), "white")
    draw = ImageDraw.Draw(image)
    for y in (12, 37, 62, 87, 112):
        draw.line(
            [(16 * scale, y * scale), ((w - 16) * scale, y * scale)], fill="#E4EBF0", width=scale
        )
    xy = [
        ((16 + i * (w - 32) / (WIDTH - 1)) * scale, (112 - 100 * p) * scale)
        for i, p in enumerate(points)
    ]
    draw.line(xy, fill="#" + NAVY, width=2 * scale, joint="curve")
    for i, (x, y) in enumerate(xy):
        last = i == len(points) - 1
        r = (4 if last else 2) * scale
        draw.ellipse((x - r, y - r, x + r, y + r), fill="#" + (TEAL if last else NAVY))
    return image.resize((w, h), Image.Resampling.LANCZOS)


def style(cell, *, bg=NAVY, fg="FFFFFF", bold=False, size=11):
    cell.fill = PatternFill("solid", fgColor=bg)
    cell.font = Font(name="Calibri", color=fg, size=size, bold=bold)
    cell.alignment = Alignment(vertical="center", horizontal="left", wrap_text=True, indent=1)


def guide(wb):
    sheet = wb.active
    sheet.title = "Panduan"
    sheet.sheet_view.showGridLines = False
    sheet.column_dimensions["A"].width = 20
    sheet.column_dimensions["B"].width = 92
    instructions = [
        ("BACKSKETCH", "Penilaian pola SOL/USD  ·  T41"),
        (
            "Cara membaca",
            "Baca 17 penutupan harian dari kiri ke kanan. Skala setiap grafik disesuaikan sendiri. Titik hijau paling kanan adalah hari yang dinilai.",
        ),
        (
            "Tugas",
            "Di tab Penilaian pilih satu kode di kolom C pada setiap baris. Nilai bentuk yang baru terkonfirmasi pada titik hijau. Jangan menebak harga selanjutnya.",
        ),
        (
            "Konfirmasi",
            "Pakai penutupan pertama yang melewati garis leher setelah titik balik terakhir. Sentuhan, pola belum selesai dan tembus lebih awal tidak lolos.",
        ),
        (
            "DB",
            "Double Bottom. Dua lembah sebanding dipisah satu puncak yang jelas. Harga terakhir naik melewati puncak tengah.",
        ),
        (
            "DT",
            "Double Top. Dua puncak sebanding dipisah satu lembah yang jelas. Harga terakhir turun melewati lembah tengah.",
        ),
        (
            "HS",
            "Head & Shoulders. Puncak tengah jelas paling tinggi. Dua bahu sebanding. Harga turun menembus proyeksi garis yang menghubungkan kedua lembah.",
        ),
        (
            "IH",
            "Inverse Head & Shoulders. Lembah tengah jelas paling rendah. Dua bahu sebanding. Harga naik menembus proyeksi garis kedua puncak.",
        ),
        (
            "DB+IH / DT+HS",
            "Pilih gabungan bila kedua struktur benar-benar terkonfirmasi pada titik terakhir yang sama.",
        ),
        (
            "NONE",
            "Tidak ada bentuk di atas yang baru terkonfirmasi. Utamakan struktur yang jelas. Jangan anggap setiap gerakan kecil sebagai pola.",
        ),
        (
            "?",
            "Ragu atau garis terlalu dekat untuk dibedakan. Kasus ini akan dikeluarkan dari penilaian kuantitatif.",
        ),
        (
            "Kerahasiaan",
            "Kerjakan sendiri. Jangan lihat hasil mesin, tanggal atau jawaban penilai lain. Jangan ubah kode, grafik atau urutan baris. Simpan file sebagai XLSX.",
        ),
        (
            "Sumber",
            "Data harian CoinGecko, dinormalisasi per grafik. Paket untuk tinjauan internal. Jangan unggah ke ruang publik.",
        ),
    ]
    for i, (key, value) in enumerate(instructions, 1):
        sheet.row_dimensions[i].height = 49 if i != 1 else 43
        style(sheet.cell(i, 1, key), bg=NAVY if i == 1 else TEAL, bold=True)
        style(
            sheet.cell(i, 2, value),
            bg=NAVY if i == 1 else ("F1F6F8" if i % 2 == 0 else "FFFFFF"),
            fg="FFFFFF" if i == 1 else NAVY,
            bold=i == 1,
            size=15 if i == 1 else 11,
        )


def export(path: Path, panel: dict, key: dict, reviewer: str):
    if path.exists():
        raise FileExistsError(path)
    wb = Workbook()
    guide(wb)
    sheet = wb.create_sheet("Penilaian")
    sheet.sheet_view.showGridLines = False
    sheet.freeze_panes = "C5"
    sheet.column_dimensions["A"].width = 22
    sheet.column_dimensions["B"].width = 48
    sheet.column_dimensions["C"].width = 20
    sheet.column_dimensions["D"].width = 34
    for i, row in enumerate(
        [
            ["BACKSKETCH", "SOL/USD   /   17 hari", "Penilai", reviewer],
            [
                "Petunjuk",
                "Titik hijau = hari konfirmasi",
                "Terisi",
                f'=COUNTA(C5:C{len(key) + 4})&" / {len(key)}"',
            ],
            [
                "Kode",
                "DB   DT   HS   IH   DB+IH   DT+HS   NONE   ?",
                "Ragu",
                "Pilih ? jika belum yakin",
            ],
            ["ID grafik", "Harga penutupan relatif", "Pilihan", "Catatan opsional"],
        ],
        1,
    ):
        sheet.row_dimensions[i].height = 26
        for j, val in enumerate(row, 1):
            style(sheet.cell(i, j, val), bg=TEAL if i == 4 else NAVY, bold=i in (1, 4))
    choices = DataValidation(type="list", formula1='"' + ",".join(CHOICES) + '"', allow_blank=True)
    choices.showErrorMessage = True
    choices.error = "Pilih kode dari daftar."
    sheet.add_data_validation(choices)
    choices.add(f"C5:C{len(key) + 4}")
    for i, (code, day) in enumerate(key.items(), 5):
        sheet.row_dimensions[i].height = 96
        for col in (1, 3, 4):
            style(
                sheet.cell(i, col, code if col == 1 else None),
                bg="D5F4ED" if col == 3 else ("F1F6F8" if i % 2 else "FFFFFF"),
                fg=NAVY,
                bold=col != 4,
            )
        buf = BytesIO()
        chart(panel[day]).save(buf, format="PNG")
        buf.seek(0)
        sheet.add_image(ExcelImage(buf), f"B{i}")
    with path.open("xb") as output:
        wb.save(output)


def read(path: Path, key: dict, reviewer: str):
    wb = load_workbook(path, read_only=True, data_only=False, keep_links=False)
    try:
        sheet = wb["Penilaian"]
        if sheet["D1"].value != reviewer:
            raise ValueError("Unexpected reviewer")
        answers = {}
        expected = iter(key)
        for code, _, answer in sheet.iter_rows(min_row=5, max_col=3, values_only=True):
            if code not in key or code != next(expected, None):
                raise ValueError("Unknown, duplicate or reordered case")
            if answer not in CHOICES:
                raise ValueError(f"Missing or invalid answer for {code}")
            answers[key[code]] = answer
        if len(answers) != len(key):
            raise ValueError("Missing case")
        return answers
    finally:
        wb.close()
