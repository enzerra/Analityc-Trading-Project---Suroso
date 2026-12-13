# BackSketch • eksperimen model sebelum V3

13 Desember 2026. Eksperimen berdiri sendiri pada source tree `45df83b`. Kode dan hasil eksperimen disimpan terpisah dari aplikasi. Frontend, parameter, API dan database tidak diubah. Penilaian bentuk SOL/USD masih menggunakan label awal AI atau contoh terpilih. Tidak ada klaim keunggulan transaksi.

## Lanjut di Codex

Baca [laporan riset](BackSketch-Riset-Model.pdf), [evaluasi T41](../../docs/blind-review.md) dan [checklist backend](../../tasks/todo.md). V2 tetap aktif. V3 belum diimplementasikan. Langkah berikutnya adalah validasi label oleh dua penilai, lalu uji DC dan PIP untuk Double Top / Bottom dengan data baru. Pertahankan aturan Head & Shoulders v2 sebagai pembanding.

## Isi

- PROTOCOL.md ditulis sebelum menjalankan pengukuran. Checksum dicatat di protocol.sha256. Ini dokumentasi lokal, tanpa registrasi pihak ketiga.
- SOURCES.md mencatat sumber yang benar-benar diakses dan batas aksesnya.
- sol.csv berisi 24 ringkasan metode per periode. by_rule.csv memuat hasil per pola. events.csv menyimpan satu baris per pasangan tanggal dan jenis yang berlabel atau terdeteksi untuk tiap konfigurasi. Kolom label kosong berarti tidak dinilai. Kolom move14 kosong berarti tidak terdeteksi atau belum tersedia harga target. Kode DB, DT, HS dan IH berarti Double Bottom, Double Top, Head & Shoulders dan Inverse Head & Shoulders.
- sketch.csv dan sketch_by_task.csv memuat hasil agregat sketsa. MRR adalah rata-rata kebalikan peringkat jawaban benar. Nilai 1 berarti selalu di peringkat pertama. Seluruh rasio di CSV memakai skala 0-1. Delta dihitung dari metode dikurangi DTW.
- study.py memuat logika pemilihan pivot serta uji Qetch. sol.py menggunakan scan bawaan dan mengganti sementara fungsi pengecekan struktur dalam proses eksperimen. Bukti pivot tidak disimpan ulang dalam objek sinyal. Proses ini dijalankan terpisah dari server.
- test_study.py dan test_audit.py menguji logika, verifikasi gap, kausalitas, data ringkasan dan keputusan. metrics.sha256 memuat checksum hasil. Selisih kecil float lintas platform dapat mengubah checksum.

## Cara memeriksa

Jalankan perintah berikut dari root repositori di Linux. Lima belas tes memerlukan berkas hasil yang disertakan, tanpa panggilan API, database, atau gambar asli.

```bash
export API="$PWD/apps/api"
cd research/pre-v3
(cd "$API" && uv sync --locked --python 3.12)
export PYTHONPATH="$API"
sha256sum -c protocol.sha256
sha256sum -c metrics.sha256
"$API/.venv/bin/python" -m pytest -q test_study.py test_audit.py
"$API/.venv/bin/ruff" check *.py
```

## Cara menjalankan ulang

Untuk penghitungan ulang gunakan salinan kerja. Dua skrip menulis kembali lima CSV di direktori aktif. Sediakan folder privat terpisah berisi file respons OHLC CoinGecko `ohlc_*.json` untuk tiap rentang. Kunci API dan data mentah sengaja tidak dimuat. Pemakaian ulang sumber data mengikuti izin masing-masing penyedia. File studi Qetch cukup disimpan lokal, hanya kolom koordinat yang digunakan. Angka dan ringkasan hanya dapat direproduksi dari seri identik. Konfigurasi eksekusi yang diperiksa memakai CPython 3.12.14 dan NumPy 2.5.5.

```bash
export BS_T41=/privat/2020-04-10_2021-12-31
export BS_T35=/privat/2022-01-01_2025-12-31
export BS_T40=/privat/2026-01-01_2026-11-30
export QETCH_CSV=/privat/Batch_2634095_batch_results.csv
OPENBLAS_NUM_THREADS=1 "$API/.venv/bin/python" study.py
"$API/.venv/bin/python" sol.py
sha256sum -c metrics.sha256
"$API/.venv/bin/python" -m pytest -q test_study.py test_audit.py
```

Setiap skrip memeriksa checksum sumber sebelum menghitung metrik. Jika data harga direvisi, periksa ulang label sebelum membuat laporan baru. Jangan memasukkan jawaban manusia, dump studi, atau kredensial ke repo.

## Batas kesimpulan

DTW menang untuk pencarian antarsketsa pada tugas ini. DC 25% memimpin F1 T41 dan T40, tetapi turun di 2022-2024 dan 2025. Tidak ada kandidat yang memenuhi semua syarat. Perbandingan per keluarga dan contoh visual di laporan merupakan analisis setelah pengukuran. Semua hasil tetap berstatus eksperimen. Kinerja waktu POST dan performa live tidak diukur.
