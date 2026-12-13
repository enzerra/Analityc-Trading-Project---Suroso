# BackSketch — PRD Solana v1.2

**Draw. Backtest. Validate.** · MVP lomba · 13 Desember 2026  
**Status** API v1 dengan [mesin 2.0.0](engine-v2.md) tersedia untuk integrasi lokal. [Bukti penerimaan](validation.md) · [Jalankan API](../README.md)

BackSketch memungkinkan trader menggambar pola harga pada chart, menentukan prediksi naik atau turun, dan mencari kemunculan pola serupa secara otomatis dalam data historis Solana (SOL/USD). Pengguna dapat memakai metode bawaan atau membuat metode sendiri tanpa coding. Sistem menampilkan lokasi kejadian, perubahan harga setelah sinyal, akurasi bullish, bearish, dan gabungan.

**Pertanyaan yang dijawab produk** — Dari seluruh pola yang terkonfirmasi dan punya harga evaluasi, berapa kali arah harga sesuai prediksi setelah H hari? Pengguna bisa menelusuri setiap angka sampai ke tanggal dan dua harga yang dipakai. Akurasi arah historis tidak mengukur profitabilitas perdagangan.

| Kebutuhan tim | Dokumen | Mulai dari |
|---|---|---|
| Menentukan urutan kerja | [Rencana tahap](../tasks/plan.md) | T37–T39 untuk integrasi dan demo |
| Mengambil satu tugas | [Checklist eksekusi](../tasks/todo.md) | Tugas terbuka dengan seluruh prasyarat terpenuhi |
| Menyepakati payload dengan rekan frontend | [Kontrak HTTP](api.md) | Contoh satu arah, dua arah dan respons kosong |
| Menulis atau meninjau logika | Enam spesifikasi layanan di bawah | Contoh uji dan kondisi gagal masing-masing |

## 1. Hasil yang harus bisa didemokan

Seorang trader teknikal, mahasiswa, atau anggota komunitas kripto bisa mengulang pengujian yang sama tanpa menerjemahkan gambar ke kode. Jalur demo minimum berikut berlaku juga sebagai urutan uji integrasi.

1. Buka SOL/USD harian. Pilih satu sampai empat tahun atau tanggal khusus. Tampilkan cakupan yang benar-benar tersedia dan hari yang hilang.
2. Jalankan Double Top/Bottom atau Head & Shoulders beserta versi inverse. Pilih satu hasil dan telusuri alasan konfirmasi dan evaluasinya.
3. Simpan pola custom bullish dengan panah naik. Jalankan satu arah. Hasil gabungan masih belum lengkap. Bearish boleh didahulukan.
4. Tambahkan pola bearish dengan panah turun. Jalankan ulang kedua arah pada konfigurasi dan dataset yang sama. Baca jumlah benar, salah, belum terselesaikan dan konflik.
5. Ubah periode dan pakai kembali pola tersimpan. Buka hasil lama dan periksa bahwa revisi baru tidak mengubahnya. Sertakan satu contoh prediksi salah dalam demo data asli.

## 2. Batas pengerjaan

| Prioritas | Cakupan | Syarat selesai |
|---|---|---|
| P0 · data | Native SOL, USD, 1D, UTC, CoinGecko, cache dan cakupan | Aset lain ditolak sebelum akses provider. Gap diketahui dan bisa diuji |
| P0 · strategi | Dua keluarga bawaan, custom per arah, versi, simpan dan gunakan ulang dalam sesi | Arah dapat dibuat terpisah. Strategi bawaan hanya bisa dibaca |
| P0 · mesin | Kemiripan, aturan struktur, deduplikasi kausal, horizon dan ambang yang bisa diatur | Hasil deterministik dan bebas penggunaan harga masa depan saat memilih sinyal |
| P0 · hasil | Statistik per arah dan gabungan, daftar kejadian, detail dan peringatan | Pengguna bisa menghitung ulang contoh dari harga yang tersimpan |
| P0 · integrasi | Kontrak OpenAPI, izin per sesi, pembuktian alur dengan rekan frontend | AC01–AC16 punya bukti. Rekan frontend menangani gambar, chart, navigasi dan tampilan |
| P1 · antrean | Elliott Wave formal 1–5 dan A–B–C, akun cloud, ekspor, freehand | Jadwalkan terpisah setelah P0 lulus dan prioritas tim disepakati |
| Di luar MVP | Multi-aset, token SPL, intraday, AI, wallet, eksekusi order, TP/SL, komisi, streaming | Perlu revisi scope bila aturan lomba menuntut perubahan |

Untuk Elliott Wave, simpan ide sebagai pola custom. Klaim validasi formal menunggu definisi impuls, koreksi zigzag, waktu konfirmasi C dan label uji tersendiri. Cek aturan lomba untuk kewajiban integrasi on-chain sebelum mengambil pekerjaan tambahan.

## 3. Enam layanan dalam satu backend

Setiap layanan memiliki kontrak input, output, pemilik data dan tes mandiri. FastAPI menjadi pintu masuk tunggal. Panggilan internal memakai fungsi Python bertipe dalam satu deployment. PostgreSQL dipakai bersama dengan satu penulis per kelompok data. Pilihan ini menjaga waktu tim untuk kebenaran data dan hasil demo.

| Modul | Tanggung jawab | Keluaran utama |
|---|---|---|
| [M1 · Data pasar](services/01-market.md) | Mengambil, memvalidasi dan menyimpan seri harian | `MarketSeries`, cakupan, gap dan hash |
| [M2 · Strategi](services/02-strategy.md) | Memvalidasi geometri, arah, kepemilikan dan versi | `PatternSnapshot` per arah |
| [M3 · Deteksi](services/03-matching.md) | Mencocokkan bentuk, memeriksa aturan dan menyaring duplikat | `Signal[]` tanpa hasil masa depan |
| [M4 · Evaluasi](services/04-evaluation.md) | Menilai arah dan menghitung statistik | `Outcome[]`, `Summary` dan peringatan |
| [M5 · Eksekusi](services/05-backtests.md) | Membekukan input, mengatur urutan, retry dan penyimpanan atomik | Satu `backtest_id` dan hasil tetap |
| [M6 · Pembacaan hasil](services/06-results.md) | Memeriksa pemilik, membaca ringkasan, halaman dan detail | Data siap ditelusuri di chart |

```mermaid
flowchart LR
    C[Klien] --> A[FastAPI v1]
    A --> M1[M1 Data pasar]
    A --> M2[M2 Strategi]
    A --> M5[M5 Eksekusi]
    A --> M6[M6 Hasil]
    M1 --> CG[CoinGecko]
    M5 --> M1
    M5 --> M2
    M5 --> M3[M3 Deteksi]
    M3 -->|Sinyal| M4[M4 Evaluasi]
    M4 -->|Hasil| M5
    M1 --> DB[(PostgreSQL)]
    M2 --> DB
    M5 --> DB
    M6 -->|Baca| DB
```

Panah M3 ke M4 menunjukkan aliran data. M5 meneruskan sinyal antarfungsi. M3 dan M4 bekerja di memori dengan input eksplisit. Detail kapan layanan layak dipisah secara fisik ada di [rencana tahap](../tasks/plan.md).

## 4. Temuan yang mengubah PRD v1.1

Pemeriksaan cloud pada 13 Desember 2026 memakai SOL/USD dari 1 Januari 2022 hingga 31 Desember 2025, sebanyak 1.461 hari kalender. Pemeriksaan ini menunjukkan kelayakan integrasi. Tes aplikasi tetap harus dijalankan setelah implementasi.

| Bukti | Konsekuensi untuk pengerjaan |
|---|---|
| Endpoint penggunaan mengembalikan HTTP 200, label `Other`, 500 permintaan/menit dan 500.000 kredit/bulan | Akses OHLC khusus Analyst+ berhasil. Perlakukan kuota dan masa berlaku sebagai kondisi akun saat uji |
| `market_chart/range` berisi 1.461 sampel harian unik, positif dan berurutan | Cocok untuk seri harga harian jika tim memilih mode garis |
| `ohlc/range` berisi 1.460 candle valid untuk periode yang sama | Default P0 memakai close OHLC untuk seluruh pemindaian. Cakupan disertakan di hasil |
| Timestamp penutupan 24 Mei 2022 pukul 00.00 UTC hilang, termasuk saat dicoba dengan rentang lebih pendek | Tandai hari perdagangan 23 Mei 2022 sebagai gap. Jangan menyambung dua sisi gap dalam satu pola |

Batas kuota bisa berubah. Informasi promosi menyebut akses hingga 31 Desember. Uji ulang akses, syarat penyimpanan, publikasi dan atribusi sebelum demo. [Penggunaan API](https://docs.coingecko.com/reference/api-usage) · [OHLC rentang tanggal](https://docs.coingecko.com/reference/coins-id-ohlc-range) · [Seri harga](https://docs.coingecko.com/reference/coins-id-market-chart-range)

## 5. Keputusan versi ini

| Keputusan | Usulan kerja dan alasannya |
|---|---|
| Tanggal | `date` menamai hari UTC yang diperdagangkan. `close_at` menandai kapan harga tersedia. Tanggal di permintaan inklusif |
| Pengguna demo | Sesi anonim dengan cookie acak. Kepemilikan diperiksa di server. Pengguna bisa menggunakan ulang strategi selama sesi aktif |
| Kesamaan | Bandingkan MAE sebagai baseline dengan DTW terbatas. Nilai 85 adalah ambang awal pada skala 0–100. Kualitas deteksi harus diukur terpisah |
| Evaluasi | Horizon 7, 14 atau 30 hari kalender, default 14. Gerak minimum default 0%. Nilai sama dengan batas dinilai salah |
| Dua arah | Jalankan ulang dua arah dalam satu run. Tampilkan `overall: null` untuk satu arah. Pertahankan hasil lama |
| Kausalitas | Tolak window yang melintasi gap. Tanggal target kosong menghasilkan `unresolved`. Tandai pola yang diuji dalam interval sumbernya |
| Kinerja | Target usulan p95 ≤ 10 detik untuk empat tahun, dua template, cache hangat pada mesin demo. Benchmark masih menunggu implementasi |

Ketentuan produk P0 berasal dari v1.1. Detail seperti toleransi pivot, panjang template bawaan, batas input, masa sesi dan metode pemilihan algoritma adalah usulan implementasi v1.2. Catat perubahan yang memengaruhi sinyal dalam `engine_version` dan jalankan lagi fixture pembanding.

## 6. Matriks penerimaan

Setiap baris mengacu ke [tugas pelaksana](../tasks/todo.md). Kolom bukti menjelaskan hasil yang harus didemonstrasikan sebelum ditandai lulus.

| ID | Bukti kelulusan | Tugas |
|---|---|---|
| AC01 | Hari UTC, harga dan cakupan dari API sesuai chart | T07, T08, T09, T37 |
| AC02 | Permintaan di luar cakupan menampilkan batas aktual, tanpa data buatan | T08, T32 |
| AC03 | Titik tetap mengikuti harga dan waktu saat zoom/pan | T37 bersama frontend |
| AC04 | Template bullish tersimpan, dapat dibuka dan diuji pada periode lain | T11, T12, T21 |
| AC05 | Fixture pola menghasilkan tanggal yang ditentukan sebelumnya | T18, T28, T29, T30 |
| AC06 | Window yang berdekatan mengikuti aturan duplikat | T15 |
| AC07 | Perubahan geometri panah mempertahankan kandidat | T11, T18 |
| AC08 | Bullish, bearish, flat dan nilai batas dinilai tepat | T16 |
| AC09 | Horizon di luar periode atau harga target hilang dikeluarkan dari penyebut | T16, T17 |
| AC10 | 280/300 dan 300/400 menghasilkan 580/700 atau 82,86% | T17, T26 |
| AC11 | Tanpa kandidat menghasilkan HTTP 200 dan akurasi `null` | T17, T21, T22 |
| AC12 | Klik kejadian membuka interval dan konfirmasi yang sama | T24, T37 bersama frontend |
| AC13 | Perubahan konfigurasi memicu run baru, statistik lama terpisah | T19, T26 |
| AC14 | Sesi lain gagal membaca atau mengubah sumber daya privat | T12, T24, T31 |
| AC15 | Versi, input dan dataset identik menghasilkan sinyal dan statistik identik | T27, T34 |
| AC16 | Aset selain `solana` mendapat 422 dengan nol akses provider dan nol pemindaian | T02, T08, T31 |

## 7. Kriteria rilis

- Kedua keluarga bawaan dan custom lolos fixture positif serta negatif. Lampirkan hasil AC01–AC16, termasuk bukti rekan frontend.
- Satu run SOL/USD asli bisa ditelusuri sampai data sumber, versi strategi, konfigurasi, tanggal dan perhitungan. Contoh sintetis selalu berlabel.
- Lampirkan p50/p95, kondisi mesin, cakupan, gap, jumlah sampel dan keterbatasan. Laporkan kegagalan target secara eksplisit.
- Dokumentasikan cara menjalankan API dan migrasi dari checkout bersih. Uji deployment demo, akses CoinGecko dan pembatasan per sesi. Verifikasi aturan lomba dan atribusi.

**Lanjutan** — [T37–T39](../tasks/todo.md#t37) mencakup verifikasi visual, persiapan rilis dan demo tim. Gunakan [bukti backend](validation.md) untuk memeriksa bagian yang sudah lulus.
