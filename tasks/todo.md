# Checklist backend BackSketch

[PRD v1.2](../docs/PRD.md) · [Urutan dan risiko](plan.md) · [Kontrak HTTP](../docs/api.md)

**13 Desember 2026 · Mesin 1.0.0** — T01–T36 telah dikerjakan dan diuji secara lokal. T35 adalah evaluasi eksploratif satu penilai. T37–T39 masih memerlukan verifikasi bersama dan domain demo. [Bukti, metrik dan keterbatasan](../docs/validation.md) · [Menjalankan API](../README.md)

- **A** menangani backend dan data. **B** menangani algoritma. **S** berarti sekitar 1–2 file, **M** sekitar 3–5 file. Path relatif ke `apps/api/` kecuali `docs/` dan file konfigurasi tingkat repo. Nama file adalah saran lokasi.
- **Cara kerja** — Pilih satu ID yang dependensinya selesai. Tulis uji yang menangkap kegagalan, kerjakan lingkup ID tersebut dan jalankan verifikasi. Jika tertahan, tulis alasannya dan lanjutkan jalur independen. Satu gate berlaku bagi tiga tugas sebelumnya.
- **Konvensi verifikasi** — Dari `apps/api/`, jalankan `python -m pytest -q -k t14` untuk T14, ganti ID sesuai tugas. ID ada pada nama fungsi uji. Tes yang berhubungan dikelompokkan dalam berkas yang sama. Untuk G01–G12, jalankan kembali `python -m pytest -q -m "not live and not performance"` dengan database uji. Daftarkan marker di T01. Uji live, pengukuran dan penerimaan manual dijalankan terpisah. Nol tes terpilih tidak memenuhi bukti.
- **Catatan per tugas** — Tambahkan di bawah kotak yang selesai, misalnya `Bukti · tanggal · versi · perintah atau langkah · lulus/gagal/dilewati · lokasi hasil`. Bukti lengkap per gate ditautkan di bawah. Lokasi berkas pada rancangan bersifat usulan.

## G01 · Fondasi API

[Spesifikasi acuan](../docs/api.md)

### T01

- [x] **Jalankan FastAPI minimum** · A · M · Prasyarat —

Buat lingkungan Python 3.12, deklarasi terkunci dan aplikasi yang menghasilkan OpenAPI. Siapkan pytest untuk mengimpor aplikasi tanpa key dan tanpa jaringan.

**Lokasi** · `pyproject.toml`, `lockfile`, `app/main.py`, `tests/test_t01_startup.py`

**Verifikasi** · Pasang ulang dari lockfile. Jalankan `python -m pytest -q tests/test_t01_startup.py`. GET `/openapi.json` harus 200 dengan judul BackSketch dan versi API yang benar.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t01` · lulus · [tes](../apps/api/tests/test_t01_startup.py) · [laporan](../docs/validation.md)

### T02

- [x] **Kunci batas request dan error** · A · M · Prasyarat [T01](#t01)

Tetapkan literal SOL/USD/1D, tipe RunRequest, default, rentang tanggal dan format error. Gunakan kontrak HTTP sebagai contoh untuk rekan frontend.

**Lokasi** · `app/schemas/common.py`, `app/schemas/backtests.py`, `app/main.py`, `tests/contract/test_t02_inputs.py`

**Verifikasi** · Payload contoh valid lolos. Coba BTC, EUR, 1h, horizon 8, dua arah sama, ambang 101 dan tanggal terbalik. Setiap kasus gagal di validasi dengan kode yang tepat.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t02` · lulus · [tes](../apps/api/tests/test_foundation.py) · [laporan](../docs/validation.md)

### T03

- [x] **Pisahkan sesi demo** · A · M · Prasyarat [T02](#t02)

Terbitkan ID acak, hitung hash pemilik, periksa waktu kedaluwarsa dan batasi origin. Gunakan kontrak penyimpanan sesi dengan penyimpanan sementara untuk tes. T06 menambahkan tabel sesi.

**Lokasi** · `app/config.py`, `app/session.py`, `app/main.py`, `tests/integration/test_t03_session.py`

**Verifikasi** · Dua klien memberi identitas berbeda. Cookie rusak atau kedaluwarsa ditolak pada rute privat. Origin tidak dikenal gagal menulis. Nilai cookie tidak muncul di log.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t03` · lulus · [tes](../apps/api/tests/test_foundation.py) · [laporan](../docs/validation.md)

- [x] **Lulus G01** · Jalankan API dari checkout bersih. Buka OpenAPI, coba input salah, lalu uji dua sesi anonim terpisah.

## G02 · Seri harian dan cache

[Spesifikasi acuan](../docs/services/01-market.md)

### T04

- [x] **Petakan waktu tutup ke hari perdagangan** · A · S · Prasyarat [T02](#t02)

Parse timestamp milidetik, validasi OHLC dan konversi ke UTC. Hitung gap kalender tanpa mengisi harga.

**Lokasi** · `app/services/market.py`, `tests/unit/test_t04_calendar.py`

**Verifikasi** · Candle tutup 2 Januari pukul 00.00 UTC masuk 1 Januari. Uji 29 Februari, data terbalik, duplikat berkonflik, harga nol, low di atas high dan gap 23 Mei 2022.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t04` · lulus · [tes](../apps/api/tests/test_market.py) · [laporan](../docs/validation.md)

### T05

- [x] **Ambil rentang harian secara terbatas** · A · M · Prasyarat [T04](#t04)

Buat adapter httpx dengan host Pro tetap, header secret, interval daily dan potongan maksimal 180 timestamp tutup. Batasi waktu dan retry.

**Lokasi** · `app/services/coingecko.py`, `app/config.py`, `tests/integration/test_t05_provider.py`

**Verifikasi** · Dengan mock, 181 tanggal tutup memberi 180+1 tanpa overlap. Respons 429 lalu 200 menghormati Retry-After. Respons 401 berhenti dalam satu percobaan dan log aman.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t05` · lulus · [tes](../apps/api/tests/test_market.py) · [laporan](../docs/validation.md)

### T06

- [x] **Simpan potongan yang lolos validasi** · A · M · Prasyarat [T03](#t03), [T05](#t05)

Siapkan PostgreSQL uji dan migrasi awal untuk `demo_sessions` (hash ID dan `expires_at`), `coins`, `market_prices` serta `market_sync_ranges`. Seed SOL. Simpan potongan valid dan cakupan dalam transaksi yang sama.

**Lokasi** · `app/db.py`, `app/models/`, `alembic/`, `app/session.py`, `tests/integration/test_t06_cache.py`

**Verifikasi** · Jalankan `alembic upgrade head` pada database uji kosong. Ulangi potongan yang sama dan kirim versi lama setelah versi baru. Jumlah baris tetap, revisi terbaru menang dan potongan gagal tidak ditandai lengkap.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t06` · lulus · [tes](../apps/api/tests/test_market.py) · [laporan](../docs/validation.md)

- [x] **Lulus G02** · Masukkan dua potongan data berurutan, termasuk gap internal. Baca ulang melalui cache dan cocokkan harga, tanggal dan hash.

## G03 · Harga lewat HTTP

[Spesifikasi acuan](../docs/services/01-market.md)

### T07

- [x] **Sajikan identitas SOL dan sesi** · A · M · Prasyarat [T06](#t06)

Hubungkan GET /coins ke metadata SOL dan sesi. Baca cakupan yang sudah tersedia tanpa memanggil provider.

**Lokasi** · `app/routers/coins.py`, `app/schemas/market.py`, `app/main.py`, `tests/contract/test_t07_coins.py`

**Verifikasi** · Cache baru menghasilkan satu item SOL dan coverage null. Setelah sinkronisasi, batas berubah dan cookie sesi aktif tetap sama.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t07` · lulus · [tes](../apps/api/tests/test_market.py) · [laporan](../docs/validation.md)

### T08

- [x] **Sajikan chart dari seri yang tervalidasi** · A · M · Prasyarat [T07](#t07)

Sambungkan GET /market/{coin_id} ke cache, pengambilan sisa rentang dan metadata. Hitung hash kanonis termasuk gap.

**Lokasi** · `app/routers/market.py`, `app/services/market.py`, `app/schemas/market.py`, `tests/contract/test_t08_market.py`

**Verifikasi** · Uji 200 dengan gap, 422 di luar cakupan, 422 aset lain tanpa fetch dan 502 payload rusak. Ulangi pembacaan, pastikan hash tetap dan nol fetch tambahan.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t08` · lulus · [tes](../apps/api/tests/test_market.py) · [laporan](../docs/validation.md)

### T09

- [x] **Reproduksi pengamatan SOL/USD lewat aplikasi** · A · S · Prasyarat [T08](#t08)

Buat pemeriksaan live terpisah dari CI. Jalankan periode 2022–2025 melalui layanan aplikasi dan catat waktu, jumlah hari, hash, gap, izin penggunaan dan status akses provider.

**Lokasi** · `tests/integration/test_t09_live.py`, `docs/services/01-market.md`

**Verifikasi** · Jalankan `python -m pytest -q -m live -k t09` dengan secret. Periksa 1.461 tanggal yang diharapkan, validitas semua candle dan selisih dari 1.460 candle pengamatan awal. Tandai akses gagal secara eksplisit.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -m live -k t09` · lulus · [tes](../apps/api/tests/test_market.py) · [laporan](../docs/validation.md)

- [x] **Lulus G03** · GET periode valid dua kali. Permintaan kedua harus memakai cache. Lampirkan cakupan aktual dan alasan setiap gap.

## G04 · Strategi custom

[Spesifikasi acuan](../docs/services/02-strategy.md)

### T10

- [x] **Buat strategi privat** · A · M · Prasyarat [T07](#t07)

Migrasikan strategi dan pola. Buat POST /strategies dengan pemilik dari sesi, batas nama serta penyimpanan key dan hash pembuatan.

**Lokasi** · `app/models/strategy.py`, `alembic/versions/`, `app/services/strategy.py`, `app/routers/strategies.py`, `tests/integration/test_t10_create.py`

**Verifikasi** · POST yang sama dua kali mengembalikan ID sama dengan dua slot kosong. Nama kosong gagal. Key sama dan nama berbeda menghasilkan 409.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t10` · lulus · [tes](../apps/api/tests/test_strategy.py) · [laporan](../docs/validation.md)

### T11

- [x] **Simpan versi untuk satu arah** · A · M · Prasyarat [T10](#t10)

Implementasikan PUT versi dengan kunci baris, validasi geometri, interval sumber dan arah prediksi. Pisahkan titik struktur dari panah.

**Lokasi** · `app/schemas/strategy.py`, `app/services/strategy.py`, `app/routers/strategies.py`, `tests/integration/test_t11_pattern.py`

**Verifikasi** · Uji bullish v1 lalu v2 dan bearish v1. Tabrakan edit berbeda dari versi yang sama hanya menghasilkan satu versi baru. Titik datar, waktu kembar dan sumber masa depan gagal.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t11` · lulus · [tes](../apps/api/tests/test_strategy.py) · [laporan](../docs/validation.md)

### T12

- [x] **Buka ulang dan pilih versi aktif** · A · M · Prasyarat [T11](#t11)

Kembalikan strategi terlihat beserta slot aktif lewat GET. Sediakan resolve untuk satu atau dua snapshot dalam satu pembacaan konsisten.

**Lokasi** · `app/services/strategy.py`, `app/routers/strategies.py`, `tests/integration/test_t12_visibility.py`

**Verifikasi** · Sesi A bisa membuka lagi titik yang sama. B tidak melihat atau menulisnya. Slot kosong yang diminta menghasilkan 422. Bawaan fixture tidak dapat diedit.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t12` · lulus · [tes](../apps/api/tests/test_strategy.py) · [laporan](../docs/validation.md)

- [x] **Lulus G04** · Buat strategi, simpan bullish, buka ulang, tambah bearish dan baca ulang sebagai dua sesi. Simpan bukti versi dan penolakan akses.

## G05 · Deteksi dasar

[Spesifikasi acuan](../docs/services/03-matching.md)

### T13

- [x] **Bentuk vektor pembanding** · B · M · Prasyarat [T02](#t02)

Interpolasi 32 posisi berjarak sama dan normalisasi setiap seri secara independen. Abaikan metadata prediksi.

**Lokasi** · `app/engine/normalize.py`, `app/engine/types.py`, `tests/unit/test_t13_normalize.py`

**Verifikasi** · Kedua ujung terwakili. Pergeseran dan skala positif mempertahankan vektor. Seri datar ditolak. Titik berjarak tidak seragam memakai offset waktu asli.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t13` · lulus · [tes](../apps/api/tests/test_engine.py) · [laporan](../docs/validation.md)

### T14

- [x] **Pindai dengan MAE** · B · M · Prasyarat [T13](#t13)

Bentuk hingga lima panjang unik, geser per hari, tolak gap dan terapkan ambang pada skor mentah. Catat jumlah kandidat per tahap.

**Lokasi** · `app/engine/matching.py`, `app/engine/types.py`, `tests/unit/test_t14_scan.py`

**Verifikasi** · Durasi 4 menghasilkan ukuran 5 dan 6. Window identik bernilai 100. Skor pada batas lolos. Tidak ada kandidat yang menyeberangi hari kosong.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t14` · lulus · [tes](../apps/api/tests/test_engine.py) · [laporan](../docs/validation.md)

### T15

- [x] **Pilih sinyal pertama secara kausal** · B · S · Prasyarat [T14](#t14)

Atur urutan tie-break dan irisan inklusif per arah. Pertahankan sinyal terdahulu saat duplikat baru lebih mirip.

**Lokasi** · `app/engine/dedupe.py`, `tests/unit/test_t15_dedupe.py`

**Verifikasi** · Uji IoU tepat 0,5, jarak tepat 3 dan 4 hari, skor sama, serta dua arah di tanggal sama. Permutasi input kandidat menghasilkan daftar akhir identik.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t15` · lulus · [tes](../apps/api/tests/test_engine.py) · [laporan](../docs/validation.md)

- [x] **Lulus G05** · Pada input tetap, periksa daftar kandidat mentah dan sinyal setelah deduplikasi. Ulangi sesudah menambah candle masa depan.

## G06 · Evaluasi dan pembuktian

[Spesifikasi acuan](../docs/services/04-evaluation.md)

### T16

- [x] **Nilai satu sinyal** · B · S · Prasyarat [T13](#t13)

Hitung harga target pada tanggal kalender persis, return dan outcome. Bedakan di luar periode dari harga hilang.

**Lokasi** · `app/engine/evaluate.py`, `tests/unit/test_t16_outcome.py`

**Verifikasi** · Uji batas 0 dan 2%, flat, arah naik dan turun, 29 Februari, target hilang dan target setelah akhir periode. Nilai tepat di batas salah.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t16` · lulus · [tes](../apps/api/tests/test_engine.py) · [laporan](../docs/validation.md)

### T17

- [x] **Hitung statistik berbobot** · B · S · Prasyarat [T16](#t16)

Hitung counter, mean, median, akurasi dan peringatan sampel kecil. Pisahkan arah belum diminta dari arah yang menghasilkan nol temuan.

**Lokasi** · `app/engine/aggregate.py`, `tests/unit/test_t17_stats.py`

**Verifikasi** · 580/700 memberi 82,86% meski tiga unresolved ditambahkan. Nol evaluasi memberi null. Semua salah memberi 0%. Periksa median ganjil dan genap.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t17` · lulus · [tes](../apps/api/tests/test_engine.py) · [laporan](../docs/validation.md)

### T18

- [x] **Buktikan jalur custom tanpa HTTP** · B · M · Prasyarat [T15](#t15), [T17](#t17)

Hubungkan kontrak sinyal dengan evaluasi memakai fixture M4. Tandai tumpang tindih interval sumber.

**Lokasi** · `tests/fixtures/custom.py`, `tests/unit/test_t18_pipeline.py`, `app/engine/matching.py`

**Verifikasi** · Uji seluruh variasi 12 hari. Hanya evaluasi berubah saat harga target diubah. Ubah metadata panah dan pastikan sinyal sama. Periksa tanda in-sample.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t18` · lulus · [tes](../apps/api/tests/test_engine.py) · [laporan](../docs/validation.md)

- [x] **Lulus G06** · Cocokkan seluruh jawaban fixture 12 hari dan hitungan 580/700. Mesin harus bisa diuji tanpa jaringan dan database.

## G07 · Run satu arah

[Spesifikasi acuan](../docs/services/05-backtests.md)

### T19

- [x] **Klaim satu eksekusi secara atomik** · A · M · Prasyarat [T12](#t12)

Migrasikan tabel hasil M5. Tambahkan constraint unik, hash parameter efektif, status, attempt_id dan deadline.

**Lokasi** · `app/models/backtests.py`, `alembic/versions/`, `app/services/backtests.py`, `tests/integration/test_t19_claim.py`

**Verifikasi** · Dua request bersamaan menghasilkan satu klaim. Yang lain menerima 409 saat aktif atau replay setelah selesai. Key sama dengan threshold berbeda menghasilkan 409.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t19` · lulus · [tes](../apps/api/tests/test_runs.py) · [laporan](../docs/validation.md)

### T20

- [x] **Bekukan input dan simpan semua hasil** · A · M · Prasyarat [T08](#t08), [T18](#t18), [T19](#t19)

Hubungkan M2 dan M1, validasi hash ekspektasi serta panjang minimum. Jalankan M3 dan M4 satu arah. Simpan snapshot, summary, match dan status akhir secara atomik.

**Lokasi** · `app/services/backtests.py`, `app/schemas/results.py`, `tests/integration/test_t20_snapshot.py`

**Verifikasi** · Hash chart lama memberi 409. Sisipkan kegagalan setelah match pertama. Tidak ada hasil setengah jadi. Run sukses mencatat versi pola, konfigurasi, hash dan seri yang dipakai.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t20` · lulus · [tes](../apps/api/tests/test_runs.py) · [laporan](../docs/validation.md)

### T21

- [x] **Buka POST backtest untuk satu arah** · A · M · Prasyarat [T20](#t20), [T07](#t07)

Hubungkan POST /backtests ke layanan sinkron di luar event loop. Sertakan hasil satu arah dan peringatan. Terima bearish sebagai arah pertama.

**Lokasi** · `app/routers/backtests.py`, `app/main.py`, `tests/contract/test_t21_run.py`

**Verifikasi** · Lewat HTTP, ulangi fixture M4, bearish saja, nol kecocokan dan strategi yang sama pada periode berbeda. Satu arah memberi overall null. Pindah periode menghasilkan ID baru.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t21` · lulus · [tes](../apps/api/tests/test_runs.py) · [laporan](../docs/validation.md)

- [x] **Lulus G07** · Kirim template fixture lewat POST, ulangi request dan cocokkan satu ID serta satu set hasil. Uji periode kedua dengan key baru.

## G08 · Penelusuran hasil

[Spesifikasi acuan](../docs/services/06-results.md)

### T22

- [x] **Baca ringkasan satu run** · A · M · Prasyarat [T21](#t21)

Tambahkan GET /backtests/{id}. Baca snapshot milik sesi dengan status, versi dan warning. Hindari pemanggilan engine ulang.

**Lokasi** · `app/services/results.py`, `app/routers/results.py`, `app/main.py`, `tests/contract/test_t22_summary.py`

**Verifikasi** · Bandingkan respons POST selesai dengan GET. Uji running, failed dan completed tanpa kecocokan. Tidak ada pemanggilan CoinGecko.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t22` · lulus · [tes](../apps/api/tests/test_runs.py) · [laporan](../docs/validation.md)

### T23

- [x] **Baca daftar match per arah** · A · S · Prasyarat [T22](#t22)

Tambahkan filter arah, urutan stabil, batas halaman dan hitungan setelah filter.

**Lokasi** · `app/services/results.py`, `app/routers/results.py`, `tests/contract/test_t23_page.py`

**Verifikasi** · Dengan 51 baris dan ukuran 50, dua halaman mengembalikan 51 ID unik. Filter arah mengubah total daftar saja. Halaman ketiga kosong.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t23` · lulus · [tes](../apps/api/tests/test_runs.py) · [laporan](../docs/validation.md)

### T24

- [x] **Sajikan bukti setiap kejadian** · A · M · Prasyarat [T23](#t23)

Gabungkan snapshot window, template, pivot dan tanggal target untuk GET detail. Periksa pasangan ID run dan match.

**Lokasi** · `app/services/results.py`, `app/routers/results.py`, `app/schemas/results.py`, `tests/contract/test_t24_detail.py`

**Verifikasi** · Buka fixture M4 dan pastikan ada lima bar struktur. Uji salah run, sesi lain dan harga target null. Edit strategi dan cache lalu cocokkan respons lama.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t24` · lulus · [tes](../apps/api/tests/test_runs.py) · [laporan](../docs/validation.md)

- [x] **Lulus G08** · GET ringkasan, daftar dan detail harus menjelaskan angka yang sama setelah cache berubah dan provider dimatikan.

## G09 · Perbandingan algoritma dan dua arah

[Spesifikasi acuan](../docs/services/03-matching.md)

### T25

- [x] **Tambahkan pembanding DTW terbatas** · B · M · Prasyarat [T18](#t18)

Gunakan band 3, biaya absolut, panjang jalur dan tie-break dari M3. Biarkan MAE dapat dipilih internal untuk eksperimen.

**Lokasi** · `app/engine/dtw.py`, `app/engine/matching.py`, `tests/unit/test_t25_dtw.py`

**Verifikasi** · Pasangan identik memberi 100. Bandingkan total biaya dan panjang jalur kasus kecil dengan perhitungan tangan. Uji distorsi waktu dan pengulangan deterministik.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t25` · lulus · [tes](../apps/api/tests/test_engine.py) · [laporan](../docs/validation.md)

### T26

- [x] **Jalankan ulang dua arah** · A+B · M · Prasyarat [T24](#t24), [T25](#t25)

Bekukan dua arah dari strategi yang sama dalam satu run. Tambahkan gabungan, konflik, jumlah overlap dan in-sample. Hentikan seluruh run jika satu arah gagal.

**Lokasi** · `app/services/backtests.py`, `app/engine/aggregate.py`, `app/schemas/results.py`, `tests/integration/test_t26_dual.py`

**Verifikasi** · Bandingkan 580/700 lewat HTTP, dua arah bertanggal sama dan satu arah tanpa match. Uji kegagalan arah kedua. Run tunggal lama tidak berubah.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t26` · lulus · [tes](../apps/api/tests/test_runs.py) · [laporan](../docs/validation.md)

### T27

- [x] **Uji kausalitas dan determinisme** · B · S · Prasyarat [T26](#t26)

Jalankan prefix seri pada beberapa tanggal potong dengan MAE dan DTW. Tambahkan harga ekstrem hanya setelah batas itu.

**Lokasi** · `tests/fixtures/causality.py`, `tests/unit/test_t27_causality.py`

**Verifikasi** · Semua sinyal lama cocok menurut tanggal, arah, skor dan urutan. Hanya outcome yang baru memiliki target boleh berubah. Ulangi input utuh dan cocokkan statistik.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t27` · lulus · [tes](../apps/api/tests/test_engine.py) · [laporan](../docs/validation.md)

- [x] **Lulus G09** · Jalankan dua arah dari satu snapshot. Pastikan laporan konflik, nol evaluasi dan perubahan parameter dapat dijelaskan.

## G10 · Metode bawaan

[Spesifikasi acuan](../docs/services/03-matching.md)

### T28

- [x] **Validasi Double Top dan Bottom** · B · M · Prasyarat [T15](#t15)

Tentukan pivot dengan satu candle kanan, toleransi dua ekstrem dan penembusan garis datar pertama.

**Lokasi** · `app/engine/pivots.py`, `app/engine/rules.py`, `tests/unit/test_t28_double.py`

**Verifikasi** · Dua contoh M3 lolos pada indeks 8. Uji harga menyentuh garis, plateau, toleransi tepat 5% dan lewat batas. Pivot terakhir belum boleh dikenal sebelum tetangga kanannya.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t28` · lulus · [tes](../apps/api/tests/test_engine.py) · [laporan](../docs/validation.md)

### T29

- [x] **Validasi Head & Shoulders serta inverse** · B · S · Prasyarat [T28](#t28)

Uji urutan lima pivot, tinggi kepala, kesejajaran bahu dan perpotongan dengan proyeksi garis dua lembah atau dua puncak.

**Lokasi** · `app/engine/rules.py`, `tests/unit/test_t29_shoulders.py`

**Verifikasi** · Dua contoh M3 lolos pada indeks 6. Uji neckline miring, bahu di luar toleransi, kepala setara dan penembusan terlambat.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t29` · lulus · [tes](../apps/api/tests/test_engine.py) · [laporan](../docs/validation.md)

### T30

- [x] **Daftarkan dua strategi bawaan** · A+B · M · Prasyarat [T27](#t27), [T29](#t29)

Seed dua strategi read-only dengan total empat template berversi. Hubungkan rule_type dengan validator. Ulangi tes kausalitas pada bawaan.

**Lokasi** · `alembic/versions/`, `app/services/strategy.py`, `app/engine/matching.py`, `tests/integration/test_t30_builtins.py`

**Verifikasi** · Migrasi ulang tidak menggandakan isi. Empat fixture positif lolos melalui POST. Contoh tanpa breakout gagal. Nama custom yang identik tidak mengaktifkan aturan bawaan.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t30` · lulus · [tes](../apps/api/tests/test_runs.py) · [laporan](../docs/validation.md)

- [x] **Lulus G10** · Pakai katalog HTTP untuk menjalankan dua keluarga bawaan dalam dua arah. Verifikasi harga penembusan, pivot dan tanggal konfirmasi.

## G11 · Kondisi gagal dan isolasi

[Spesifikasi acuan](../docs/api.md)

### T31

- [x] **Uji batas akses setiap endpoint** · A · M · Prasyarat [T30](#t30)

Uji dua pemilik, sesi kedaluwarsa, origin asing, input melebihi batas dan ID silang. Coba injeksi coin_id di semua jalur input.

**Lokasi** · `tests/contract/test_t31_access.py`, `app/session.py`, `app/schemas/common.py`

**Verifikasi** · 403 untuk edit lintas sesi, 401 untuk sesi kedaluwarsa dan 422 untuk aset selain SOL. Spy provider dan engine tetap nol untuk input ilegal. Tidak ada cookie atau key di respons dan log.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t31` · lulus · [tes](../apps/api/tests/test_runs.py) · [laporan](../docs/validation.md)

### T32

- [x] **Buktikan pemulihan saat sumber terganggu** · A · M · Prasyarat [T21](#t21)

Simulasikan dua potongan sukses dan satu gagal. Ulangi sinkronisasi dari bagian yang belum diperiksa. Bedakan gap, cakupan kurang dan provider gagal.

**Lokasi** · `app/services/market.py`, `app/services/coingecko.py`, `tests/integration/test_t32_recovery.py`

**Verifikasi** · Periksa jumlah request pada retry, integritas data lama serta kode 422, 429, 502 dan 503. Pastikan cache lengkap dapat digunakan selama masih segar.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t32` · lulus · [tes](../apps/api/tests/test_market.py) · [laporan](../docs/validation.md)

### T33

- [x] **Batasi beban dan tangani timeout** · A+B · M · Prasyarat [T26](#t26), [T32](#t32)

Batasi run CPU bersamaan, periksa deadline per batch dan tutup percobaan stale. Catat request ID serta durasi setiap tahap.

**Lokasi** · `app/services/backtests.py`, `app/engine/matching.py`, `app/config.py`, `tests/integration/test_t33_deadline.py`

**Verifikasi** · Paksa timeout, coba penulisan terlambat dan uji slot penuh. Status akhir konsisten, kapasitas kembali dan GET ringan tetap merespons selama scan.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t33` · lulus · [tes](../apps/api/tests/test_runs.py) · [laporan](../docs/validation.md)

- [x] **Lulus G11** · Jalankan skenario negatif melalui API. Tidak ada akses silang, data palsu, pekerjaan ganda atau hasil sukses parsial.

## G12 · Bukti kualitas dan performa

[Spesifikasi acuan](../docs/services/05-backtests.md)

### T34

- [x] **Putar ulang snapshot secara internal** · A · S · Prasyarat [T30](#t30), [T33](#t33)

Ulangi run dari input tersimpan dengan akses provider dimatikan. Ubah data aktif dan template setelah run pertama.

**Lokasi** · `tests/integration/test_t34_replay.py`, `app/services/backtests.py`

**Verifikasi** · Pastikan hash snapshot sesuai. Bandingkan seluruh sinyal, status, skor dan summary tanpa ID dan waktu pencatatan. Perubahan cache aktif tidak mengubah replay.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t34` · lulus · [tes](../apps/api/tests/test_runs.py) · [laporan](../docs/validation.md)

### T35

- [x] **Nilai deteksi pada data terpisah** · B · M · Prasyarat [T09](#t09), [T30](#t30)

Labeli contoh positif dan negatif sebelum tuning. Usulan 2022–2024 untuk kalibrasi dan 2025 untuk holdout. Bekukan parameter dan aturan pencocokan label satu per satu per keluarga, arah dan tanggal konfirmasi.

**Lokasi** · `tests/fixtures/labels/`, `tests/test_t35_detection.py`, `docs/validation.md`

**Verifikasi** · Laporkan jumlah label, TP, FP, FN, precision, recall, konflik penilai serta false positives per metode. Pisahkan akurasi arah, baseline pasar dan kasus sampel kosong. Hasil holdout tidak digunakan untuk menyetel parameter.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -m live -k t35` · selesai, sampel eksploratif · [tes](../apps/api/tests/test_validation.py) · [laporan](../docs/validation.md)

### T36

- [x] **Ukur biaya dan pilih mesin demo** · B · M · Prasyarat [T34](#t34), [T35](#t35)

Gunakan empat tahun dan dua template tetap. Bandingkan MAE vs DTW dengan cache hangat. Catat versi, CPU, RAM, hash, jumlah window dan durasi API penuh.

**Lokasi** · `tests/performance/test_t36_runtime.py`, `docs/validation.md`, `app/config.py`

**Verifikasi** · Jalankan `python -m pytest -q -m performance -k t36`. Untuk tiap metode lakukan 3 pemanasan dan 20 run terukur dengan key unik. Catat p50 dan p95, jumlah timeout serta selisih kualitas. Pilih sesuai aturan pada bagian bawah checklist.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -m performance -k t36` · lulus, DTW untuk demo · [tes](../apps/api/tests/test_validation.py) · [laporan](../docs/validation.md)

- [x] **Lulus G12** · Simpan tabel kualitas, hasil replay serta p50/p95 tiap algoritma pada input identik. Pilih versi demo atau catat syarat yang belum terpenuhi.

## G13 · Serah terima dan rilis

[Spesifikasi acuan](../docs/PRD.md)

### T37

- [ ] **Cocokkan OpenAPI dengan klien** · A + rekan frontend · M · Prasyarat [T24](#t24), [T30](#t30), [T31](#t31)

Bandingkan sembilan operasi dengan OpenAPI. Serahkan contoh sukses, kosong, unresolved dan gagal. Minta bukti klien untuk zoom, pan dan klik hasil.

**Lokasi** · `docs/api.md`, `tests/contract/test_t37_openapi.py`, `docs/validation.md`

**Verifikasi** · Cocokkan skema dan uji alur chart → strategi → backtest → detail bersama rekan frontend. Catat AC03 dan AC12 sebagai menunggu sampai ada bukti visual.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t37` · OpenAPI lulus, uji visual menunggu · [tes](../apps/api/tests/test_runs.py) · [laporan](../docs/validation.md)

### T38

- [ ] **Uji pemasangan dan deployment demo** · A · M · Prasyarat [T31](#t31), [T32](#t32), [T33](#t33), [T36](#t36)

Dokumentasikan instalasi terkunci, konfigurasi tanpa nilai rahasia, PostgreSQL, migrasi, start, tes dan rollback. Periksa aturan lomba, atribusi, masa akses dan hak penyimpanan.

**Lokasi** · `README.md`, `.env.example`, `docker-compose.yml`, `docs/validation.md`

**Verifikasi** · Jalankan dari checkout bersih di lingkungan uji. Uji origin dan cookie pada domain demo, akses SOL/USD dan rollback pada database sementara. Catat hambatan izin sebelum rilis.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -k t38` · lokal lulus, domain dan izin menunggu · [tes](../apps/api/tests/test_foundation.py) · [laporan](../docs/validation.md)

### T39

- [ ] **Buktikan alur demo aktual** · Tim · S · Prasyarat [T09](#t09), [T37](#t37), [T38](#t38)

Jalankan skenario pada bagian pertama PRD menggunakan harga aktual. Tunjukkan dua metode, satu strategi custom yang dipakai ulang, dua arah, contoh salah dan peringatan gap.

**Lokasi** · `docs/validation.md`, `README.md`

**Verifikasi** · Catat untuk setiap AC nomor tes atau bukti manual, versi, tanggal dan status. Cocokkan minimal satu return serta akurasi secara manual. Jangan tutup rilis bila ada AC gagal atau belum diuji.

**Bukti** · 13 Des 2026 · v1.0.0 · `pytest -q -m live -k t39` · demo HTTP lulus, penerimaan tim menunggu · [tes](../apps/api/tests/test_validation.py) · [laporan](../docs/validation.md)

- [ ] **Lulus G13** · Tutup AC01–AC16 dengan bukti. Nyatakan keputusan rilis beserta keterbatasan data, akses, kualitas dan runtime.

## Aturan pemilihan mesin untuk T35–T36

1. Gunakan input, aturan struktur dan aturan label yang sama. Tentukan cara membandingkan sebelum melihat holdout. Usulan awal memakai F1 deteksi sebagai pembanding utama dengan laporan precision dan recall per keluarga. Satu label paling banyak berpasangan dengan satu deteksi pada arah dan tanggal konfirmasi yang sama.
2. Syarat minimum adalah seluruh uji kausalitas dan kebenaran lulus, tanpa timeout selama pengukuran, serta p95 ≤ 10 detik. Gunakan persentil nearest rank, sehingga p95 adalah waktu ke-19 dari 20 waktu yang diurutkan. Laporkan jumlah pengujian yang benar-benar berhasil.
3. Dari metode yang lulus, pilih F1 terbaik pada data kalibrasi yang dilabeli. Bila seri, gunakan metode lebih cepat. Bila data label belum cukup untuk membedakan, gunakan MAE yang lolos sebagai baseline dan nyatakan keterbatasan. Jika keduanya gagal syarat minimum, profilkan bagian lambat sebelum mempertimbangkan worker.
4. Bekukan pilihan, jalankan sekali pada holdout dan laporkan hasil kedua algoritma terpisah dari alasan pemilihan. Jika diperlukan iterasi baru, naikkan versi dan sediakan holdout baru sebelum klaim validasi independen.

## T40 · Perbandingan mesin v2

- [x] **Uji versi 2.0.0 terhadap 1.0.0** · Durasi bawaan, simetri pivot, pengaruh penembusan pada skor dan kompatibilitas replay. Perbandingan khusus Januari–November 2026 dilakukan setelah aturan dan label ditetapkan.

**Bukti** · 13 Des 2026 · `pytest -q -s -m live -k t40` · [laporan dan keterbatasan](../docs/engine-v2.md) · [CSV](../docs/engine-v2-results.csv). T37–T39 tetap terbuka untuk verifikasi visual dan deployment.


## T41 · Penilaian visual 2020–2021

- [x] Bekukan protokol dan label awal sebelum membandingkan mesin. Audit seluruh tanggal yang memiliki 17 penutupan berurutan, termasuk kasus negatif dan ragu.
- [x] Uji dua paket anonim, impor jawaban, penanganan selisih dan pemutaran ulang pada harga yang sama. Jalankan `pytest -q -s -m live -k t41` dengan cache privat.
- [ ] Kumpulkan dua penilaian manusia secara terpisah. Laporkan kesepakatan, kasus ragu, perbedaan dan metrik terhadap konsensus sebelum memutuskan perubahan aturan. Gunakan periode baru jika membuat versi berikutnya.

**Bukti** · 13 Des 2026 · [Protokol dan hasil pilot](../docs/blind-review.md) · [CSV per tanggal](../docs/t41-results.csv) · [Tes replay](../apps/api/tests/test_review_live.py). Hasil pilot belum menutup T37–T39 atau G13.
