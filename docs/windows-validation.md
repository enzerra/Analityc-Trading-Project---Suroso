# BackSketch di Windows · 14 Desember 2026

Pengujian awal ini memakai mesin 2.0.0 dan DTW pada branch `codex/backsketch-v2-research` di `0297d16` beserta perubahan lokal untuk Windows dan normalisasi waktu. Lihat [pengujian lanjutan V3](engine-v3.md) dan [panduan menjalankan layanan](../README.md#windows-dengan-powershell).

## Hasil verifikasi

| Pemeriksaan | Hasil |
|---|---|
| Lingkungan | CPython 3.12.10, paket terkunci dengan uv, PostgreSQL 17.12 portabel, Alembic 004 |
| Layanan | API di 127.0.0.1 port 8100 dan PostgreSQL di 127.0.0.1 port 55432. Keduanya berhasil dimulai ulang dengan cache tetap tersedia |
| Backend offline | 107 lulus, termasuk migrasi naik-turun, isolasi sesi, gap dan konsistensi hash antar zona waktu |
| Data asli | 5 lulus. T09 mengakses CoinGecko Pro langsung. T35, T39, T40, T41 menggunakan respons asli yang disimpan lokal |
| Performa | 1 lulus. T36 menguji MAE dan DTW |
| Pra-V3 | 15 lulus. Kelima CSV yang dihitung ulang dari SOL/USD dan Qetch identik dengan checksum arsip |
| HTTP lokal | Sembilan operasi sama dengan OpenAPI, cookie HttpOnly, CORS, idempotensi, ringkasan, detail, perhitungan return dan penolakan akses sesi lain terverifikasi |

PostgreSQL di mesin ini mengembalikan waktu dalam UTC+7. Sebelumnya, candle identik menghasilkan hash berbeda setelah dibaca dari cache. API kini mengonversi timestamp ke UTC sebelum serialisasi dan perhitungan hash. Seluruh hash acuan, label dan aturan deteksi tetap sama. Git juga mempertahankan LF untuk berkas riset yang memiliki checksum.

## Demo SOL/USD 2022–2025

CoinGecko mengembalikan 1.460 dari 1.461 candle harian. Tanggal 23 Mei 2022 UTC kosong dan tetap ditandai sebagai gap. Parameter demo menggunakan dua arah, ambang 85, horizon 14 hari, dan batas gerak 0%.

| Strategi | Ditemukan | Benar | Salah | Tanpa target | Akurasi arah |
|---|---:|---:|---:|---:|---:|
| Double Top / Bottom | 13 | 3 | 10 | 0 | 23,08% |
| Head & Shoulders / Inverse | 4 | 4 | 0 | 0 | 100% |
| Custom lima candle | 421 | 208 | 206 | 7 | 50,24% |

Empat kejadian Head & Shoulders terlalu sedikit untuk menarik kesimpulan umum. Akurasi custom dihitung dari 208 ÷ 414. Salah satu sinyal bullish pada 5 Januari 2022 memiliki harga konfirmasi 155,72 USD dan harga evaluasi 135,59 USD pada 19 Januari. Return sebesar −12,93% membuat prediksi itu salah. Pola demo diambil dari lima candle awal dalam periode yang juga diuji.

T36 memakai FastAPI TestClient dengan PostgreSQL pada Intel Core i3-1215U, 8 prosesor logis, RAM terdeteksi 7,7 GiB. Setelah tiga pemanasan per algoritma, tes mengukur 20 run Double Top / Bottom dua arah dengan cache hangat. MAE mencatat p50 111 ms dan p95 176 ms. DTW mencatat p50 351 ms dan p95 443 ms. Pengambilan awal dari CoinGecko dan latensi klien eksternal berada di luar pengukuran.

## Mengulang pengujian

Jalankan dari root setelah [setup Windows](../README.md#windows-dengan-powershell). Perintah pertama berjalan offline. Demo dapat memakai kredit saat cache belum lengkap.

```powershell
.\backsketch.ps1 check
.\backsketch.ps1 demo
```

Pada instalasi ini, tiga folder privat di `.local\history` memuat respons OHLC untuk T35 (2022–2025), T40 (Januari–November 2026) dan T41 (10 April 2020–31 Desember 2021). Perintah berikut menggunakan folder tersebut. T09 tetap mengambil data dari CoinGecko dan memerlukan key. Jalankan di sesi PowerShell baru.

```powershell
$env:BACKSKETCH_OHLC_DIR = (Resolve-Path .local\history\T35).Path
$env:BACKSKETCH_HOLDOUT_DIR = (Resolve-Path .local\history\T40).Path
$env:BACKSKETCH_REVIEW_DIR = (Resolve-Path .local\history\T41).Path
Set-Location apps\api
.\.venv\Scripts\python.exe -m pytest -q -s -m live
.\.venv\Scripts\python.exe -m pytest -q -s -m performance
.\.venv\Scripts\python.exe -m review pilot
```

## Batas hasil dan langkah berikutnya

[Eksperimen pra-V3](../research/pre-v3/README.md) membandingkan enam konfigurasi pada empat periode. Directional Change 25% meningkatkan F1 pilot T41 dari 17,14% menjadi 48,98%, tetapi melewatkan keempat contoh positif 2025. DTW mendapat Top-1 57,12% untuk pencarian antarsketsa Qetch. Metrik ini mengukur dua tugas berbeda. Keduanya belum membuktikan kemampuan memprediksi harga di masa depan.

V2 tetap menjadi pembanding. Masing-masing paket A dan B di `.local\review` berisi 615 grafik yang belum dinilai manusia. Ikuti [prosedur penilaian independen](blind-review.md). [T37–T39](../tasks/todo.md#g13--serah-terima-dan-rilis) masih memerlukan bukti visual dengan frontend, pemeriksaan domain demo dan penerimaan tim. Layanan lokal ini belum dipublikasikan.
