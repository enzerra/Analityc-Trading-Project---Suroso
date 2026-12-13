# Bukti pengujian BackSketch

> [Hasil terbaru mesin 2.0.0](engine-v2.md) mencakup uji 2026, perbandingan kedua mesin dan panduan replay. Laporan di bawah tetap merekam baseline 1.0.0.

**13 Desember 2026 UTC · API dan mesin 1.0.0 · skema 004**

Backend siap untuk integrasi lokal. Sembilan operasi tersedia. Rilis publik masih menunggu uji visual, izin penggunaan data dan pengujian domain demo. [Panduan menjalankan dan mengulang tes](../README.md) · [Kontrak](api.md) · [Checklist](../tasks/todo.md)

## Instalasi dan verifikasi

Dari salinan bersih tanpa virtualenv, cache Python proyek atau secret CoinGecko, instalasi `uv sync --locked --no-build --offline` berhasil memakai cache paket uv dan password PostgreSQL melalui environment. Hasil `python -m pytest -q` adalah **75 lulus dan 4 tes opt-in terpisah**. Ruff check dan format lulus untuk 29 file. `alembic check` tidak menemukan perbedaan. T38 melakukan downgrade ke base dan upgrade dua kali di skema uji sementara. Hasil akhir dua strategi dan empat template bawaan. Database kerja tetap pada revisi 004.

Lingkungan memakai Python 3.12.14, FastAPI 0.168.0, NumPy 2.5.5, SQLAlchemy 2.0.59, psycopg 3.3.10, PostgreSQL 17.12 dan Uvicorn 0.56.0. CPU Intel Xeon Platinum 8573C dengan batas 4 vCPU dan RAM 32 GiB. Tes integrasi menjalankan PostgreSQL nyata menggunakan skema terisolasi.

| Gate | Bukti utama dari apps/api/tests | Hasil |
|---|---|---|
| G01 | test_t01_startup.py dan test_foundation.py | Startup, validasi, cookie, origin, identitas sesi terpisah |
| G02–G03 | test_market.py | 180+1 hari tanpa tumpang tindih, retry, respons terlambat, gap, T09 live |
| G04 | test_strategy.py dan test_runs.py | POST idempoten, v1→v2, edit serentak 200/409, slot kosong dan sesi lain |
| G05–G06 | test_engine.py | Normalisasi 32 titik, skor, IoU, kalender, batas eksak, fixture 12 hari dan statistik |
| G07–G08 | test_runs.py | Klaim serentak, rollback, dua periode, halaman 50+1, pembacaan snapshot |
| G09–G10 | test_engine.py dan test_runs.py | DTW band 3, dua arah, prefix, empat pola, penolakan tanpa breakout |
| G11 | test_foundation.py, test_market.py dan test_runs.py | 401/403, 413/422, 429/502/503, slot penuh, deadline, pemulihan dan penolakan hasil terlambat |
| G12 | test_runs.py dan test_validation.py | Replay offline, pengukuran dan label awal di bawah |
| G13 | test_runs.py, test_foundation.py dan test_validation.py | OpenAPI, migrasi lokal dan demo HTTP lulus. Bukti browser dan deployment masih terbuka |

## T09 · Cakupan sebenarnya

`python -m pytest -q -s -m live -k t09` berhasil dengan akses Pro Analyst. Hasil 1 Januari 2022 sampai 31 Desember 2025 adalah **1.460 candle dari 1.461 hari**. Respons sukses provider tidak menyertakan candle 23 Mei 2022 dengan timestamp tutup 24 Mei 00.00 UTC. Penyebab di sisi provider tidak diketahui. Aplikasi memberi `DATA_GAPS`, tanpa imputasi. Hasil sama dengan pengamatan awal.

Hash SHA-256 yang digunakan untuk T09, T35, T36 dan T39 adalah `0ea8d7b3462b09f2cc634be7c1c2b026168a4b38e0fde2ba54e4ed6c4f082567`. Waktu pengambilan dan UUID tidak masuk hash. Pemeriksaan terpisah melalui Uvicorn lokal mendapat 200 untuk chart, backtest dan detail. GET pertama 2,596 detik dan GET cache 0,047 detik dengan hash identik. Tes cache mematikan provider setelah pengambilan pertama.

## T35 · Kualitas pencocokan

[40 label tanggal](../apps/api/tests/labels.json) ditetapkan dari close historis sebelum membaca keluaran kedua mesin. Satu penilai, tanpa penilai independen. Pemilihan awal mengutamakan jendela dengan ekstrem berulang atau bahu, kemudian memeriksa urutan, kesetaraan relatif dan hari penembusan. Sampel sengaja mencakup pola mirip yang gagal konfirmasi. Label dipilih dari kandidat, sehingga estimasi ini bias dan tidak mewakili seluruh tanggal pasar.

Satu deteksi mendapat paling banyak satu pasangan pada aturan, arah dan tanggal konfirmasi persis sama. Hitung FP hanya pada tanggal berlabel negatif. Tanggal tanpa label tidak memiliki penilaian. Angka setiap sel adalah **TP / FP / FN / TN**, diikuti precision dan recall dalam persen. Tanda — berarti penyebut nol. Parameter tetap memakai ambang 85, toleransi ekstrem 5%, horizon 14 dan batas gerak 0%. Rentang kalibrasi dan 2025 dipindai terpisah, tanpa mengambil konteks dari periode sebelumnya.

| Periode dan aturan | MAE · hitungan · P / R | DTW · hitungan · P / R |
|---|---|---|
| 2022–24 Double Bottom | 0/0/3/3 · — / 0 | 1/0/2/3 · 100 / 33,3 |
| 2022–24 Double Top | 1/0/2/4 · 100 / 33,3 | 3/0/0/4 · 100 / 100 |
| 2022–24 Inverse H&S | 0/0/1/4 · — / 0 | 0/0/1/4 · — / 0 |
| 2022–24 H&S | 0/0/1/4 · — / 0 | 0/0/1/4 · — / 0 |
| 2025 Double Bottom | 0/0/1/4 · — / 0 | 0/0/1/4 · — / 0 |
| 2025 Double Top | 0/0/1/4 · — / 0 | 0/0/1/4 · — / 0 |
| 2025 Inverse H&S | 0/0/1/3 · — / 0 | 0/0/1/3 · — / 0 |
| 2025 H&S | 0/0/1/2 · — / 0 | 1/0/0/2 · 100 / 100 |

Pada 23 label kalibrasi, micro-F1 MAE **22,22%** dan DTW **66,67%**. Pada 17 label 2025, F1 MAE **0%** dan DTW **40%**. DTW hanya menemukan satu dari empat positif 2025. Ada tujuh deteksi DTW di seluruh 2025, enam di antaranya di luar tanggal berlabel. Nol FP pada sampel kecil ini tidak membuktikan precision yang tinggi di pasar. Konflik antarpenilai tidak dapat diukur.

Pemilihan sementara untuk demo memakai F1 kalibrasi dan batas kinerja sesuai [aturan](../tasks/todo.md#aturan-pemilihan-mesin-untuk-t35t36). Parameter dan label sudah tetap saat kedua periode dijalankan dalam satu tes. Hasil 2025 sudah terlihat ketika pilihan default dicatat. Karena itu, perlakukan 2025 sebagai pemeriksaan eksploratif. Gunakan label independen dan periode baru sebelum mengklaim validasi buta. Tidak ada penyesuaian ambang berdasarkan 2025.

**Ketepatan arah** dihitung terpisah dari deteksi. Baseline selalu naik setelah 14 hari benar pada 529/1.080 hari evaluabel kalibrasi dan 154/351 hari pada 2025. Pada sinyal dari dua keluarga, MAE benar 1/3 pada kalibrasi dan tidak mempunyai evaluasi pada 2025. DTW benar 2/12 dan 4/7. Ukuran sampel kecil, tanggal sinyal berbeda dari baseline dan interval bisa beririsan. Tidak ada kesimpulan profitabilitas.

## T36 · Waktu API

Dua template Double Bottom dan Double Top v1, satu run dua arah, empat tahun yang sama. Pengukuran `python -m pytest -q -s -m performance -k t36` memakai TestClient lokal dari POST hingga serialisasi respons termasuk klaim, pembacaan cache PostgreSQL, mesin dan penyimpanan. Data awal T35–T39 berasal dari respons privat OHLC yang hash-nya cocok dengan T09. Tidak ada waktu jaringan eksternal pada sampel. Untuk tiap metode, 3 pemanasan lalu 20 run serial dengan key berbeda. Persentil nearest rank memakai urutan ke-10 dan ke-19.

| Mesin | Run sukses | Timeout | p50 | p95 | Maksimum | Window valid / dilewati karena gap | Lolos skor / struktur / deduplikasi |
|---|---|---|---|---|---|---|---|
| MAE | 20/20 | 0 | 83 ms | 156 ms | 196 ms | 14.440 / 90 | 57 / 4 / 4 |
| DTW | 20/20 | 0 | 224 ms | 277 ms | 281 ms | 14.440 / 90 | 1.848 / 39 / 19 |

Angka di atas berasal dari pengukuran terakhir setelah perbaikan cache. Pengukuran awal memberi p95 132 ms dan 329 ms. Keduanya memenuhi target p95 ≤10 detik di mesin ini. **DTW** menjadi default sementara berkat F1 kalibrasi lebih tinggi. MAE tersedia melalui environment. Uji serial tidak mengukur beban publik serentak.

## T37–T39 · Penerimaan

[Sembilan operasi OpenAPI](openapi.json) dan [contoh respons](examples.json) memuat alur sukses, nol hasil, target di luar periode dan hash berubah. Uji T39 memakai HTTP in-process dengan DTW di seluruh 2022–2025, termasuk konteks lintas tahun. Double Top / Bottom menghasilkan 6 benar dari 19 evaluasi (31,58%). Head & Shoulders / Inverse memberi 1 dari 1. Peringatan sampel kecil berlaku pada keduanya.

Contoh custom menggunakan lima close pertama sebagai template bullish dan urutan terbalik untuk bearish. Uji satu arah dilanjutkan dengan dua arah serta periode 2025 memakai strategi yang sama. Pada empat tahun, 421 temuan dikurangi 7 unresolved memberi 414 evaluasi. Hitung ulang 208 ÷ 414 × 100 = **50,24%**. Salah satu bullish terkonfirmasi 5 Januari 2022 di 155,72 dan target 19 Januari di 135,59. Return = (135,59 ÷ 155,72 − 1) × 100 = **−12,93%**, sehingga prediksi salah. Contoh itu menyentuh sumber pola dan tergolong in-sample.

| AC | Status dan bukti |
|---|---|
| AC01 | Data API lulus T07–T09. Perbandingan visual dengan chart menunggu integrasi |
| AC02 | Lulus T08/T32 untuk batas aktual serta gap |
| AC03 | Menunggu bukti zoom dan pan dari frontend |
| AC04 | Lulus T11/T12/T21/T39, versi dan pemakaian ulang |
| AC05 | Lulus T18/T28–T30, empat aturan serta pola custom |
| AC06 | Lulus T15, prioritas kandidat dan IoU |
| AC07 | Lulus T11/T18 di backend, panjang panah tidak menjadi input scan |
| AC08 | Lulus T16 untuk kedua arah, flat dan batas |
| AC09 | Lulus T16/T17/T21, alasan target hilang dan di luar periode |
| AC10 | Lulus T17 dan T26 melalui HTTP dengan sinyal sintetis terkontrol, 580/700 = 82,86% |
| AC11 | Lulus T21/T22, nol hasil mengembalikan 200 dan null |
| AC12 | API detail lulus T24. Klik pada chart menunggu frontend |
| AC13 | Lulus T19/T26, key dan run terpisah |
| AC14 | Lulus T12/T24/T31, dua sesi dan ID silang |
| AC15 | Lulus T27/T34, determinisme dan replay setelah cache serta strategi diubah |
| AC16 | Lulus T02/T08/T31, penolakan sebelum pemanggilan provider dan mesin |

**Keputusan rilis** — T37–T39 tetap terbuka untuk bagian lintas tim dan publikasi. Perlu uji cookie dan origin HTTPS di domain demo, pemeriksaan visual AC01/03/12, aturan penyelenggara, atribusi dan izin penyimpanan serta penyajian data. Akses Analyst berjalan saat pengujian. Informasi promosi menyebut 31 Desember sebagai akhir akses. Konfirmasi lagi sebelum demo. [Dokumentasi API Usage](https://docs.coingecko.com/reference/api-usage) menjelaskan pemantauan kuota. Hak redistribusi dan retensi perlu diperiksa pada ketentuan paket yang berlaku.
