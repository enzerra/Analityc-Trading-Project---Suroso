# BackSketch V3 · Panduan pengujian lokal

14 Desember 2026 · [Kontrak API](api.md) · [Dasar pemilihan](../research/v3-evidence/README.md) · [Bukti per periode](../research/v3-evidence/votes.csv) · [Uji HTTP dan replay](../apps/api/tests/test_v3_history.py)

**Status eksperimental.** Mesin `3.0.0` sudah diuji lokal pada SOL/USD 1 hari. Tujuannya menemukan bentuk harga yang mirip dan menunjukkan bukti penembusan. Pada demo 2022–2025, sinyal Double hanya tepat arah dalam 11 dari 49 kejadian. Gunakan angka ini saat menafsirkan deteksi tambahan.

## Menjalankan dan mengembalikan versi

Masukkan `MATCHING_ENGINE_VERSION=3.0.0` pada satu baris di `.env`. Gunakan DTW untuk mereproduksi pengujian. Setelah run yang aktif selesai, jalankan dari root di Windows.

```powershell
.\backsketch.ps1 stop
.\backsketch.ps1 start
.\backsketch.ps1 demo
```

Demo membuat sesi baru, menjalankan tiga strategi dan mencetak versi aktual, peringatan, contoh bukti serta peringkat sketsa. Jika cache kosong, demo akan memanggil CoinGecko. Di [Swagger lokal](http://127.0.0.1:8100/docs), buka GET `/api/v1/coins` untuk memulai sesi sendiri, lalu ikuti [contoh permintaan](api.md#backtest).

Untuk kembali ke default repo, ganti nilai menjadi `2.0.0` dan ulangi stop serta start. Gunakan key baru untuk run baru. Mengulang key dan permintaan lama akan mengembalikan hasil asal. Versi API tetap v1. Tidak ada migrasi baru. Gunakan aplikasi ini juga untuk replay versi terdahulu.

## Cara membaca bukti

- Double Bottom dan Double Top memakai setiap jendela lengkap 5–17 candle sampai penutupan D. Diskontinuitas kalender menggugurkan jendela. Pembatasan lonjakan terakhir hanya berlaku pada salinan untuk skor, sesuai [V2](engine-v2.md).
- Langkah pembalikan `evidence.dc_step` adalah 1/8 rentang penutupan sebelum D dalam jendela itu. Abaikan rentang datar. Perbarui ekstrem hanya jika ada harga yang lebih ekstrem, sehingga saat seri tanggal pertama tetap dipakai. Konfirmasi terjadi setelah pembalikan minimal sebesar satu langkah.
- `evidence.pivots[].date` adalah tanggal ekstrem. `confirmed_on` menunjukkan kapan pembalikan memenuhi langkah jendela ini. Karena langkah dihitung ulang per jendela, gunakan `confirmation_date` sebagai waktu sinyal. Dapat terjadi beberapa hari setelah ekstrem terakhir.
- Double Bottom membutuhkan tiga pivot terbaru berupa lembah, puncak dan lembah. Untuk Double Top urutannya terbalik. Selisih kedua ekstrem luar boleh mencapai 25% rentang ketiga pivot. D harus menjadi penutupan pertama yang menembus garis pivot tengah setelah ekstrem terakhir. Sentuhan saja tidak cukup.
- Profil V3 tersimpan dalam `config.double_rules`. Hanya keluarga Double yang menggunakannya dan mendapatkan peringatan `EXPERIMENTAL_ENGINE`. Head & Shoulders, inverse dan sketsa memakai logika V2. DTW tetap menggunakan 32 titik, batas pergeseran 3 dan ambang default 85.
- Replay mengambil versi, profil, template dan harga beku dari PostgreSQL. Untuk V1/V2, pemeriksaan checksum memakai representasi waktu penutupan asli agar snapshot lama dengan offset zona waktu tetap dapat diverifikasi. Perubahan harga tetap menggagalkan replay.

## Top 5 untuk sketsa

Setelah POST backtest, pakai sesi yang sama untuk memanggil salah satu jalur ini.

```http
GET /api/v1/backtests/{id}/matches?view=top5&direction=bullish
GET /api/v1/backtests/{id}/matches?view=top5&direction=bearish
```

Peringkat berlaku per arah pada semua versi mesin. Pilih arah secara eksplisit untuk run dua arah. Server hanya mempertimbangkan kejadian tersimpan yang sudah lolos ambang dan deduplikasi harian. Server mengabaikan `in_sample=true`, termasuk target evaluasi yang menyentuh periode contoh. Skor tertinggi didahulukan, lalu tanggal awal dan tanggal konfirmasi lebih dini bila seri.

Setelah memilih satu hasil, abaikan kandidat yang rasio irisan terhadap gabungan tanggal inklusifnya mencapai 50% terhadap salah satu hasil terpilih. Berhenti setelah lima pilihan. Pagination dilakukan sesudahnya. Daftar bisa kurang dari lima. ID tetap bisa dibuka di endpoint detail. Hasil ini retrospektif dan tidak mengubah ringkasan, hitungan, sinyal ataupun hasil arah. Eksperimen sketsa Qetch memakai seluruh jendela berdurasi tetap, sehingga angka Hit@5 Qetch tidak mengukur fitur ini pada SOL.

## Hasil verifikasi

Keempat periode dipindai terpisah. Skrip membandingkan setiap pasangan jenis dan tanggal serta pergerakan D+14 dengan [arsip riset](../research/pre-v3/events.csv). Ia juga memeriksa seluruh isi kejadian hasil replay kecuali UUID yang dibuat ulang.

| Periode | Sinyal V3 | Sinyal berlabel | F1 bentuk V2 | F1 bentuk V3 | Arah benar V3 |
|---|---:|---:|---:|---:|---:|
| 2020–2021, pilot T41 | 22 | 19 | 17,14% | 51,06% | 13/22 |
| 2022–2024 | 39 | 7 | 93,33% | 93,33% | 10/38 |
| 2025 | 14 | 1 | 40,00% | 40,00% | 4/14 |
| Jan–Nov 2026 | 18 | 16 | 60,87% | 70,97% | 8/18 |

Semua 93 kejadian cocok. Sampel berlabel terbatas, khususnya pada 2022–2025. Kedua pola Double berlabel positif pada 2025 masih terlewat. Pada 2026, precision bentuk turun dari 87,50% menjadi 68,75% dan recall naik dari 46,67% menjadi 73,33%. Keempat periode pernah digunakan untuk riset.

Demo empat tahun di server Windows memindai 1.460 candle dengan satu tanggal kosong, 23 Mei 2022. Ringkasan keseluruhan di bawah memakai DTW, dua arah, horizon 14 hari dan ambang gerak 0%. Baris custom mencakup data contoh.

| Strategi | Ditemukan | Dievaluasi | Tepat arah |
|---|---:|---:|---:|
| Double Top / Bottom | 49 | 49 | 11 (22,45%) |
| Head & Shoulders / Inverse | 4 | 4 | 4 (sampel sangat kecil) |
| Contoh sketsa lima candle | 421 | 414 | 208 (50,24%) |

T36 mengukur Double pada cache hangat dengan PostgreSQL dan TestClient. Setelah 3 pemanasan per metode, 20 dari 20 run selesai per metode. P95 DTW 0,94 detik dan MAE 0,15 detik pada pengukuran ini. Waktu jaringan CoinGecko di luar pengukuran.

## Mengulang pemeriksaan

Dari root, `.\backsketch.ps1 check` memeriksa migrasi, tes backend, checksum dan tes riset. Untuk memverifikasi keempat periode tanpa akses provider, gunakan tiga direktori privat berisi `ohlc_*.json`. Perintah berikut dimulai dari root dengan PostgreSQL aktif.

```powershell
$env:BACKSKETCH_REVIEW_DIR = (Resolve-Path .local/history/T41).Path
$env:BACKSKETCH_OHLC_DIR = (Resolve-Path .local/history/T35).Path
$env:BACKSKETCH_HOLDOUT_DIR = (Resolve-Path .local/history/T40).Path
$env:MATCHING_ENGINE_VERSION = "3.0.0"
Set-Location apps/api
& .\.venv\Scripts\python.exe -m pytest -q -s -m live -k v3_history
& .\.venv\Scripts\python.exe -m pytest -q -s -m performance -k t36
& .\.venv\Scripts\python.exe -m review pilot
```

Lewati klaim validasi independen hingga tersedia rentang waktu baru dan [dua penilaian manusia](blind-review.md). Perintah `review merge` membandingkan ketiga mesin terhadap jawaban yang disepakati. `coverage` adalah proporsi sinyal dengan label pasti dan `FP/100d` adalah jumlah deteksi keliru per 100 hari yang dinilai. Pada pilot AI T41, V3 menghasilkan 1,22 deteksi keliru per 100 hari dan V2 menghasilkan 0,70. Sebelum membuka label baru, sepakati batas alarm yang dapat diterima. Pelatihan model terawasi memerlukan data tambahan yang dipisahkan menurut pengguna dan periode.
