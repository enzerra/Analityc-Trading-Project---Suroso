# Pattern Matching Engine 2.0.0

13 Desember 2026 · [Ringkasan API](api.md) · [Hasil per tanggal](engine-v2-results.csv) · [Laporan v1](validation.md)

**Keputusan** — Pakai mesin 2.0.0 dengan DTW sebagai default untuk pencarian bentuk. Pada 42 contoh baru, v2 mengenali 7 dari 15 pola positif dan membuat satu deteksi keliru. V1 mengenali 5 dan membuat dua deteksi keliru. Delapan pola positif masih terlewat. Ketepatan prediksi arah harga belum menunjukkan peningkatan yang konsisten.

**Pembaruan T41** — Pada [615 grafik periode 2020–2021](blind-review.md), v2 menemukan 3 dari 28 pola visual dan v1 menemukan 2. Precision v2 lebih rendah pada pilot ini. Pertahankan konfigurasi untuk reproduksi sambil menunggu penilai manusia. Protokol dan sampel T40 berbeda sehingga persentase antarpanel perlu dibaca terpisah.

## Perubahan yang memengaruhi sinyal

| Bagian | Mesin 1.0.0 | Mesin 2.0.0 |
|---|---|---|
| Double Bottom dan Top | 7–11 candle | Seluruh ukuran 5–17 candle |
| Head & Shoulders dan inverse | 6–9 candle, minimal 7 untuk lima pivot | Seluruh ukuran 7–13 candle |
| Toleransi dua ekstrem atau bahu | 5% rentang seluruh jendela | 12,5% rentang harga di antara tiga atau lima pivot terakhir |
| Harga penutup terakhir untuk skor | Harga asli | Batasi pengaruh lonjakan ekstrem pada salinan untuk skoring |
| Pola custom | Lima faktor durasi, 32 sampel | Identik dengan v1 |

Panjang minimum bawaan adalah jumlah pivot ditambah dua tetangga luar. Batas atas adalah dua kali durasi template ditambah satu candle. Seluruh ukuran diuji per tanggal sehingga pola singkat maupun panjang bisa terwakili. Contoh pada data kalibrasi, Double Bottom 6 Agustus 2023 memiliki skor v1 sebesar 93,8 jika diukur pada lima candle. Ukuran itu tidak dipindai v1.

Untuk menilai bentuk, ambil L dan H dari seluruh close **sebelum** candle terakhir di jendela. Batasi close terakhir pada interval [L − 0,20 × (H − L), H + 0,20 × (H − L)] hanya pada salinan sebelum interpolasi. Pivot, neckline, harga penembusan, bukti kejadian, evaluasi return, seri dan hash selalu memakai harga asli. Angka 12,5% serta 20% adalah pilihan desain eksploratif dari tahap kalibrasi. Ambang skor tetap 85. Pivot ketat, penembusan pertama, deduplikasi kausal dan penolakan jendela melintasi gap tetap berlaku.

## Metode pembandingan

- Commit `6220e20` membekukan logika mesin sebelum penilaian data 2026. Commit `fdf9056` menyimpan [label](../apps/api/tests/labels_2026.json) dan uji T40 sebelum menjalankan pembandingan 2026. Kedua mesin menerima data, strategi, DTW, ambang 85, horizon 14 hari dan batas gerak 0% yang sama.
- Data 2022–2024 untuk kalibrasi. Tahun 2025 sudah dilihat dalam pekerjaan v1 dan berfungsi sebagai uji regresi. Kedua bagian berasal dari dataset T09 dengan hash yang sama seperti pada [laporan v1](validation.md). Setiap periode dipindai sendiri.
- Data baru 1 Januari–30 November 2026 diperoleh dari [CoinGecko OHLC](https://docs.coingecko.com/reference/coins-id-ohlc-range) untuk SOL/USD. Dua potongan berisi 180 dan 154 candle, 334 tanggal lengkap. SHA-256 seri adalah `bdc02e7483a96a383e8b8026e1b8e120cec2d1f285135eb78260685b1e230c93`.
- Untuk menyusun contoh 2026, lakukan penyaringan terpisah dari skor mesin. Tinjau pembalikan lokal tiga atau lima titik hingga 18 hari ke belakang, penembusan pada hari pengamatan dan selisih dua ekstrem maksimal separuh rentang pivot. Untuk bahu, kepala harus melewati kedua bahu dan garis leher diproyeksikan. Klasifikasikan contoh dari bentuk dan besar pergerakan. Pedoman positif menggunakan selisih ekstrem sekitar 20% atau kurang, rentang bermakna sekitar 0,5% atau lebih dari harga dan kepala yang jelas pada pola bahu. Referensi final adalah file berisi tanggal dan jenis pola.
- Label disusun oleh satu asisten dari harga penutupan tanpa peninjauan analis independen. Penyaringan awal memiliki kesamaan dengan aturan mesin. Ini kumpulan contoh terbatas yang sengaja dipilih, sehingga hasilnya belum mewakili semua kondisi pasar. Setelah pengukuran ini, periode 2026 juga sudah terlihat. Gunakan sampel dan penilai baru untuk validasi berikutnya.
- Pasangkan satu deteksi dengan satu label pada jenis pola, arah dan tanggal yang sama. TP adalah positif yang ditemukan, FP adalah negatif yang ikut terdeteksi, FN adalah positif terlewat dan TN adalah negatif yang dilewati. Tanggal tanpa label dikecualikan dari metrik deteksi. F1 mikro = 2 × TP ÷ (2 × TP + FP + FN). Ketepatan arah dihitung terpisah pada semua sinyal dengan target tersedia.

## Hasil deteksi DTW

| Sampel | Positif / negatif | TP / FP / FN / TN v1 | TP / FP / FN / TN v2 | F1 v1 → v2 |
|---|---:|---:|---:|---:|
| 2022–2024, kalibrasi | 8 / 15 | 4 / 0 / 4 / 15 | 7 / 0 / 1 / 15 | 66,67% → 93,33% |
| 2025, regresi | 4 / 13 | 1 / 0 / 3 / 13 | 1 / 0 / 3 / 13 | 40,00% → 40,00% |
| 2026, sampel baru | 15 / 27 | 5 / 2 / 10 / 25 | 7 / 1 / 8 / 26 | 45,45% → 60,87% |

Pada 2026, precision naik dari 5/7 (71,43%) ke 7/8 (87,50%). Recall naik dari 5/15 (33,33%) ke 7/15 (46,67%). Seluruh deteksi kedua versi pada periode ini berada di tanggal berlabel untuk jenis pola bersangkutan. Kasus yang berbeda bisa diperiksa di [CSV 42 contoh](engine-v2-results.csv).

| Perubahan v2 pada 2026 | Tanggal |
|---|---|
| Positif tambahan yang ditemukan | Head & Shoulders 26 Mei dan Double Top 24 Juli |
| Kesalahan v1 yang dihindari | Double Bottom 26 April dan Double Top 28 September |
| Deteksi keliru baru | Double Top 12 Agustus |

## Prediksi arah sesudah 14 hari

| Periode dan strategi | Benar / dievaluasi v1 | Benar / dievaluasi v2 |
|---|---:|---:|
| 2022–2025 Double Top / Bottom | 6/19 (31,58%) | 3/13 (23,08%) |
| 2022–2025 Head & Shoulders / Inverse | 1/1 | 4/4 |
| 2022–2025 contoh custom T39 | 208/414 (50,24%) | 208/414 (50,24%) |
| 2026 Double Top / Bottom | 2/6 | 1/6 |
| 2026 Head & Shoulders / Inverse | 1/1 | 2/2 |

Pemindaian empat tahun di atas berjalan kontinu, termasuk konteks lintas tahun. Contoh custom memiliki 421 temuan dan tujuh target di luar periode. Jumlah contoh bahu terlalu sedikit untuk menyimpulkan keandalan. Pada 2026 ketepatan arah gabungan kedua keluarga turun dari 3/7 ke 3/8. Metrik deteksi menilai kesesuaian bentuk. Profitabilitas dan hasil transaksi tidak diuji.

## Waktu dan reproduksi

T36 menggunakan dua template Double Top / Bottom, empat tahun data yang sama, PostgreSQL dengan cache hangat dan TestClient. Per metode ada tiga pemanasan dan 20 POST serial ber-key unik. p95 adalah urutan ke-19. Pengukuran diulang di lingkungan cloud yang sama pada 13 Desember.

| Versi dan metode | Jendela valid | p50 | p95 | Timeout |
|---|---:|---:|---:|---:|
| v1 MAE | 14.440 | 107 ms | 186 ms | 0 |
| v1 DTW | 14.440 | 246 ms | 348 ms | 0 |
| v2 MAE | 37.440 | 114 ms | 202 ms | 0 |
| v2 DTW | 37.440 | 415 ms | 600 ms | 0 |

Versi fleksibel awal dengan batch 512 memberi median DTW 517 ms dan p95 572 ms. Profil dua arah menunjukkan DTW memakai 362 dari 519 ms. Mengelompokkan jendela bawaan per ukuran hingga 1.461 posisi dan menunda pembuatan objek bukti menurunkan panggilan DTW dari 78 ke 26. Median turun menjadi 390 ms dan p95 480 ms pada percobaan itu. Biaya tambahan pembatasan lonjakan dan variasi mesin tercakup pada hasil akhir di tabel. V2 memeriksa lebih banyak jendela dan lebih lambat dibanding v1. Kedua versi memenuhi target 10 detik lokal.

Gunakan [petunjuk instalasi](../README.md) dan jalankan dari `apps/api`. T35, T36, T39 dan T40 dapat memakai kredit API tanpa folder cache privat. `BACKSKETCH_OHLC_DIR` menunjuk sumber 2022–2025. `BACKSKETCH_HOLDOUT_DIR` menunjuk sumber 2026 dengan format file yang sama. T40 memeriksa hash dan membandingkan kedua mesin. Perubahan harga oleh provider memerlukan peninjauan label.

```bash
uv run --locked python -m pytest -q
MATCHING_ENGINE_VERSION=1.0.0 uv run --locked python -m pytest -q
uv run --locked python -m pytest -q -s -m live -k t40
MATCHING_ENGINE_VERSION=1.0.0 uv run --locked python -m pytest -q -s -m live -k 't35 or t39'
MATCHING_ENGINE_VERSION=2.0.0 uv run --locked python -m pytest -q -s -m live -k 't35 or t39'
MATCHING_ENGINE_VERSION=1.0.0 uv run --locked python -m pytest -q -s -m performance -k t36
MATCHING_ENGINE_VERSION=2.0.0 uv run --locked python -m pytest -q -s -m performance -k t36
```

Uji standar lulus 95 kasus per konfigurasi. Ruff, Alembic dan kesetaraan skema OpenAPI lulus. Tidak ada perubahan tabel atau format HTTP. Untuk kembali ke v1, atur `MATCHING_ENGINE_VERSION=1.0.0` dan mulai ulang proses. Run lama mempertahankan `engine_version`. Pakai key baru untuk membandingkan run lain, karena pengulangan key yang sama mengembalikan run asal. Replay internal menolak versi yang tidak dikenal.
