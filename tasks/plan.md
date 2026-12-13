# BackSketch · Rencana pengerjaan MVP

[PRD v1.2](../docs/PRD.md) · [Checklist per tugas](todo.md) · [Kontrak untuk frontend](../docs/api.md)

**Posisi 13 Desember 2026** — Tahap 0–6 telah diimplementasikan secara lokal. Lanjutkan tahap 7 dengan [hasil pengujian](../docs/validation.md) dan [kontrak OpenAPI](../docs/openapi.json). Kualitas deteksi masih perlu validasi independen.

## 1. Peta tahap

Peran A menangani data, API dan basis data. Peran B menangani mesin dan pengukuran. Jika satu orang menangani keduanya, ikuti urutan numerik. Rekan frontend menerima kontrak dan mengerjakan interaksi visual secara terpisah.

| Tahap | Tugas | Hasil yang bisa diperiksa | Syarat pindah tahap |
|---|---|---|---|
| 0 · Fondasi | [T01–T03](todo.md#t01) | API lokal, skema permintaan, sesi | G01. Aset salah ditolak dan dua sesi terisolasi |
| 1 · Harga | [T04–T09](todo.md#t04) | Satu permintaan SOL/USD dari provider ke cache hingga JSON | G02–G03. Gap dan cache bisa dijelaskan |
| 2 · Strategi | [T10–T12](todo.md#t10) | Buat, simpan per arah dan buka ulang | G04. Edit bersamaan aman dan sesi lain ditolak |
| 3 · Mesin minimum | [T13–T18](todo.md#t13) | Satu pola custom menghasilkan satu jawaban yang bisa dihitung manual | G05–G06. Fixture 12 hari dan 82,86% lulus |
| 4 · Run pertama | [T19–T24](todo.md#t19) | POST satu arah → GET ringkasan → daftar → detail dari snapshot | G07–G08. Respons hilang dapat dipulihkan tanpa duplikat |
| 5 · Dua arah dan metode | [T25–T30](todo.md#t25) | MAE dan DTW dapat dibandingkan. Kedua keluarga bawaan siap diuji | G09–G10. Tidak ada sinyal masa lalu yang berubah saat harga baru ditambahkan |
| 6 · Ketahanan dan pengukuran | [T31–T36](todo.md#t31) | Bukti isolasi, timeout, replay, kualitas dan waktu proses | G11–G12. Versi mesin untuk demo dipilih berdasarkan pengukuran |
| 7 · Integrasi dan demo | [T37–T39](todo.md#t37) | Bukti penerimaan bersama, deployment dan demo nyata | G13. Seluruh AC lulus dan risiko rilis ditinjau |

### Ketergantungan antartahap

```mermaid
flowchart TD
    A[T01–T03 Fondasi] --> B[T04–T09 Harga]
    B -->|Setelah T07| C[T10–T12 Strategi]
    A --> D[T13–T18 Mesin dengan fixture]
    B --> E[T19–T21 Run satu arah]
    C --> E
    D --> E
    E --> F[T22–T24 Baca hasil]
    F --> G[T25–T27 Dua arah]
    G --> H[T28–T30 Bawaan]
    H --> I[T31–T33 Ketahanan]
    I --> J[T34–T36 Pengukuran]
    J --> K[T37–T39 Integrasi dan demo]
```

Diagram menunjukkan alur penggabungan. Kolom prasyarat di checklist menentukan kapan tugas individual boleh dimulai. Contoh, mesin dapat memakai data sintetis sesudah T02. Untuk migrasi yang berbagi satu riwayat Alembic, selesaikan versi sebelumnya lebih dulu. Bila satu jalur tertahan, ambil tugas siap di jalur lain.

**Skenario 10 hari dari PRD awal** — Jika tersedia dua pelaksana backend, hari 1–2 untuk kontrak, sesi, harga dan fixture. Hari 3–5 untuk strategi, MAE dan run satu arah. Hari 6–7 untuk detail, dua arah dan aturan bawaan. Hari 8–9 untuk validasi, performa dan integrasi. Hari 10 untuk demo. Ini asumsi kapasitas. Sesuaikan setelah G03 dengan kecepatan aktual. Jika waktu sempit, tunda seluruh P1 dan pakai MAE bila lulus kriteria. Pertahankan cakupan P0 dan laporkan gate yang belum lulus.

## 2. Bentuk aplikasi

Gunakan Python 3.12, FastAPI, Pydantic, httpx, NumPy, PostgreSQL, SQLAlchemy 2, Alembic dan pytest. Tambahkan SciPy atau Pandas hanya saat ada operasi yang membutuhkannya. PostgreSQL lokal lewat Docker Compose atau instance pengujian terisolasi. Supabase PostgreSQL dapat dipakai saat deployment. Kunci versi dependensi ketika T01.

```text
apps/api/
  pyproject.toml
  app/
    main.py
    config.py
    db.py
    session.py
    routers/           # coins, market, strategies, backtests, results
    schemas/           # kontrak HTTP dan model lintas modul
    services/          # coingecko, market, strategy, backtests, results
    engine/            # normalize, matching, dedupe, dtw, rules, evaluate, aggregate
    models/            # tabel dan batas unik per pemilik
  alembic/versions/
  tests/               # unit, integration, contract, fixtures, performance
docs/
tasks/
```

Struktur ini adalah tujuan implementasi. Tambahkan berkas bersama fitur pemakainya. Untuk lokal siapkan `DATABASE_URL`, `COINGECKO_BASE_URL`, `COINGECKO_PLAN`, `ALLOWED_ORIGINS`, `MAX_HISTORY_DAYS` dan `BACKTEST_TIMEOUT_SECONDS`. `COINGECKO_API_KEY` dibaca dari penyimpanan rahasia. Nilai batas hari harus mendukung empat tahun kalender termasuk tahun kabisat.

## 3. Kapan dipisah menjadi microservice

P0 memakai enam batas modul yang bisa diuji terpisah. Tim dapat mengubah lokasi eksekusi tanpa mengganti sembilan endpoint publik. Pertimbangkan satu pemisahan pada satu waktu dengan bukti berikut.

| Pemicu terukur | Bagian pertama yang dipisah | Kontrak yang harus dipertahankan |
|---|---|---|
| Permintaan data mendominasi waktu respons dan sinkronisasi bersama sudah tidak cukup | M1 menjadi layanan data dengan jadwal sinkronisasi sendiri | `MarketSeries` versi eksplisit, hash, waktu sumber, gap dan error cakupan. Satu penulis cache |
| Dua kali benchmark p95 melebihi target setelah profiling dan optimasi terukur | M3 dan M4 dijalankan bersama dalam worker CPU | Job memuat ID run, versi input, snapshot dan deadline. M5 tetap pemilik status dan penulis hasil |
| Beban baca terbukti menghambat komputasi | Pisahkan pembacaan M6 setelah indeks dan pagination dievaluasi | Proyeksi hanya baca, ACL per sesi serta pemeriksaan konsistensi terhadap summary |

Untuk worker persisten, rancang perubahan kontrak `202` dan polling sebagai keputusan versi lanjutan. Uji satu dataset melalui jalur lama dan baru, bandingkan seluruh sinyal dan hitungan, kemudian alihkan trafik. Pertahankan jalur sebelumnya sebagai rollback sampai kesetaraan terbukti. Infrastruktur orkestrasi, antrean terdistribusi dan deployment terpisah berada di luar checklist MVP.

## 4. Risiko dan keputusan sebelum demo

| Risiko atau keputusan | Pemilik dan batas waktu | Tindakan ketika gagal |
|---|---|---|
| Akun promosi, batas historis, lisensi dan atribusi | A di T09, tinjau lagi di T38 | Gunakan rentang yang sah, laporkan cakupan dan blokir publikasi yang belum berizin |
| Persyaratan teknis lomba Solana | Tim sebelum T01 dan sebelum T38 | Cek rulebook. Catat perubahan wajib dan dampaknya sebagai revisi scope terpisah |
| Gap dan revisi data | A di T04–T09, T34 | Pertahankan snapshot, tolak window lintas gap, jelaskan perubahan hash |
| Skor terlihat bagus karena pengujian memakai sumber gambar | B di T18 dan T35 | Tandai in-sample, kunci konfigurasi sebelum holdout, dokumentasikan kegagalan |
| Dua pengguna mengakses strategi yang sama | A di T03, T12, T31 | Tahan rilis sampai tes lintas sesi lulus |
| Chart berbeda dari harga backtest | A dan rekan frontend di T24, T37 | Bandingkan hash periode sama dan gunakan snapshot detail |
| Keterlambatan integrasi | Tim sesudah G01, G07 dan G10 | Serahkan contoh JSON sejak awal, uji alur minimum lebih dulu |

## 5. Cara menutup pekerjaan

Satu tugas selesai bila perubahan berada di lingkupnya, tes positif dan negatif relevan berjalan, tidak ada regresi pada jalur sebelumnya, serta ada catatan bukti. Perubahan kontrak memperbarui contoh dan OpenAPI sekaligus. Saat sebuah gate gagal, catat input minimal dan selesaikan penyebabnya sebelum menggabungkan tugas yang bergantung padanya.

Untuk meminta bantuan tahap berikutnya, cukup sebut ID dan batasnya. Contoh instruksi yang dapat dipakai tim berikut menunjuk ke satu keluaran yang jelas.

> Cocokkan T37 dengan docs/openapi.json dan docs/examples.json. Catat bukti AC01, AC03 dan AC12 saat frontend sudah terhubung.
