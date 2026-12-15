# BackSketch · Audit pengenalan pola SOL/USD 3.1.5

**Audit lanjutan** · [Validasi dua penilai AI untuk Support Bounce dan Resistance Rejection pada 180 grafik](zones/README.md). Skor awal 18 pola di bawah dipertahankan agar asal label bisa ditelusuri.

15 Desember 2026 · Eksperimen 3.1.6-rc · **Pertahankan 3.1.5 sebagai pembanding dan mesin default.**

Kandidat menemukan lima dari 11 pola yang dulu terlewat pada T35 dan mempertahankan satu temuan lama. Empat deteksi palsu muncul pada sel berlabel. Pada 60 grafik SOL baru yang dinilai terpisah, kandidat hanya menambah satu temuan benar dan menambah empat salah secara neto. F1 turun dari 58,82% ke 57,14%. Belum ada bukti yang mendukung pergantian menyeluruh. Keduanya belum memenuhi sasaran pengenalan untuk SOL.

**Angka dalam laporan ini mengukur kesesuaian bentuk dengan label pada tanggal konfirmasi.** Kami tidak mengukur arah harga berikutnya, profit, biaya transaksi atau win rate. Seluruh pengujian membatasi masukan hingga penutupan D.

[Hasil per pola](RESULTS.md) · [Audit kode dan definisi](ENGINE.md) · [11 kasus T35](t41.md) · [Studi ilmiah](SOURCES.md) · [Protokol sebelum evaluasi](PROTOCOL.md) · [Penilaian buta](blind/README.md) · [Kode](../../apps/api/recognition316)

## Hasil utama

Kolom sebelum dan sesudah selalu berurutan 3.1.5 → kandidat. Valid menunjukkan jumlah positif yang dinilai. FP hanya menghitung deteksi pada label negatif tegas. F1 gabungan menggunakan total TP, FP dan FN tanpa merata-ratakan persentase kelas.

| Sampel | Valid | TP | FP | FN | Presisi % | Recall % | F1 % |
|---|---:|---:|---:|---:|---:|---:|---:|
| SOL baru, acak | 21 | 11 → 12 | 2 → 3 | 10 → 9 | 84,62 → 80,00 | 52,38 → 57,14 | 64,71 → 66,67 |
| SOL baru, November berurutan | 13 | 4 → 4 | 0 → 3 | 9 → 9 | 100 → 57,14 | 30,77 → 30,77 | 47,06 → 40,00 |
| **SOL baru, gabungan** | **34** | **15 → 16** | **2 → 6** | **19 → 18** | **88,24 → 72,73** | **44,12 → 47,06** | **58,82 → 57,14** |
| T35 SOL, empat pembalikan pilihan | 12 | 1 → 6 | 0 → 4 | 11 → 6 | 100 → 60,00 | 8,33 → 50,00 | 15,38 → 54,55 |
| T40 SOL, empat pembalikan pilihan | 15 | 2 → 6 | 1 → 12 | 13 → 9 | 66,67 → 33,33 | 13,33 → 40,00 | 22,22 → 36,36 |
| T41 SOL, empat pembalikan | 28 | 11 → 18 | 2 → 34 | 17 → 10 | 84,62 → 34,62 | 39,29 → 64,29 | 53,66 → 45,00 |
| Panel 315 pilihan, lintas aset | 114 | 94 → 102 | 7 → 9 | 20 → 12 | 93,07 → 91,89 | 82,46 → 89,47 | 87,44 → 90,67 |
| Panel 315 acak, lintas aset | 16 | 7 → 9 | 1 → 7 | 9 → 7 | 87,50 → 56,25 | 43,75 → 56,25 | 58,33 → 56,25 |
| 2026 lintas aset, 38 bar seluruhnya di 2026 | 174 | 127 → 140 | 20 → 34 | 47 → 34 | 86,39 → 80,46 | 72,99 → 80,46 | 79,13 → 80,46 |

Sebagian tabel merupakan potongan dari arsip yang sama. Jangan menjumlahkan baris. Panel 315 mengandung data validasi kandidat. T35, T40, T41 dan arsip lintas aset sudah ditinjau sebelumnya. Pada T35 lama ada 29 sinyal tanpa label dan kandidat menghasilkan 144 sinyal tanpa label. Presisi 60% hanya menjelaskan 10 sinyal kandidat yang bisa dinilai di T35.

**Target dan ketidakpastian pada SOL baru.** Presisi kandidat 72,73% (95% 51,85–86,85), recall 47,06% (31,45–63,26), F1 57,14% (40,00–70,18). Ketiganya di bawah sasaran 85%, 80% dan 82%. Selisih F1 berpasangan −1,68 poin persentase (−9,63 hingga +4,03). Selisih pada arsip 2026 lintas aset +1,33 poin (−1,92 hingga +4,81). Kedua rentang memuat nol.

## A · Akar masalah

- Pada panel 315, pemilihan awal memperbanyak bentuk mirip pola lalu hanya menanyakan dua arah keluarga terkait. Ada 114 positif di 349 keputusan tegas (32,7%). Grafik acak menguji 18 arah sekaligus dan memuat 16 positif di 555 keputusan (2,9%). Perbedaan prevalensi memengaruhi presisi. Perbedaan jenis, kejelasan bentuk dan ukuran sampel turut memengaruhi recall. Tidak ada dasar untuk menerapkan angka 93,07% langsung pada setiap grafik SOL.
- Semua 5.248 pertanyaan lama dari 1.472 grafik diuji ulang terhadap hasil tersimpan. Ada 321 ragu, 4.927 tegas, 174 FN dan 61 FP pada 3.1.5. [Seluruh jejak keputusan yang keliru](errors315.csv) memuat nama fungsi dan kondisi cabang. FN terbesar adalah Descending Triangle 20, Inverse Head & Shoulders 18, Triple Top 17 dan Triple Bottom 15. Support Bounce dan Descending Triangle masing-masing memicu sembilan FP.
- Pada T35, 10 dari 11 kasus terlewat punya setidaknya satu jendela yang mencapai DTW 85. Tidak satu pun lolos seluruh syarat struktural jalur utama ketika skor dikesampingkan untuk pemeriksaan. Double Bottom 6 Agustus 2023 memperoleh skor ayunan 98,60 tetapi tingginya hanya 22,78% rentang tipikal, di bawah 40%. [Audit per tanggal](t41.md) memisahkan skor terbaik dari kandidat yang lolos paling jauh.
- Kandidat memulihkan 28 Februari 2022, 18 Mei dan 29 Agustus 2023, 15 Januari dan 2 Maret 2025. [Keputusan pembalikan](reversals.csv) menunjukkan pivot yang dipilih. Label arsip tidak memuat pivot lengkap sehingga kecocokan tanggal belum membuktikan kedua pihak memilih titik yang sama.
- Pada 2026 lintas aset, Triple Bottom membaik dari 1/7 ke 5/7 dengan FP naik dari 1 ke 10. Inverse Head & Shoulders membaik dari 1/7 ke 4/7 dengan FP naik dari 2 ke 5. Kedua Triangle menambah satu TP per arah dengan satu FP tambahan pada arah turun. Pada T41, Inverse Head & Shoulders sendiri menyumbang 20 dari 34 FP kandidat.

## B–C · Riset, implementasi, dan perbandingan metode

[Telaah 14 studi](SOURCES.md) merinci sumber, data, metode dan batas bukti. Pemisahan waktu ekstrem dan waktu tersedianya bukti mengikuti masalah keterlambatan dalam [Lo, Mamaysky & Wang](https://doi.org/10.1111/0022-1082.00265). Definisi eksplisit terinspirasi [Wan & Si](https://doi.org/10.1016/j.ins.2017.05.028). Validasi waktu dan pelaporan semua varian mengurangi peluang hanya melaporkan pemenang, sesuai risiko yang dibahas [Bailey dkk.](https://doi.org/10.21314/JCF.2016.322). Tidak ada klaim perhitungan PBO. Kernel, PIP, HSMM dan klasifikasi terawasi ditinjau sebagai alternatif. Implementasi yang diukur terbatas pada metode dalam tabel berikut dan aturan OHLC. Tidak ada model yang dilatih dengan label uji.

[Spesifikasi 18 arah](ENGINE.md) mencakup pivot, tren, neckline, pembatalan, volatilitas, identitas dan status. [Konfigurasi](profile.json) dikunci dengan [SHA-256](profile.sha256) sebelum menghitung skor kandidat pada kelompok uji. Tidak ada setelan ulang setelah membuka hasil. Mode DTW diuji untuk empat pola pembalikan saja. Setiap metode berikut memakai 649 keputusan dari 2023–2025 dengan 79 positif. Ini pengukuran untuk pemilihan parameter.

| Metode | TP | FP | FN | Presisi % | Recall % | F1 % |
|---|---:|---:|---:|---:|---:|---:|
| 3.1.5 DTW berpita, masing-masing 75 / 80 / 85 / 90 | 57 | 9 | 22 | 86,36 | 72,15 | 78,62 |
| Pivot, filter proporsi dikurangi | 69 | 62 | 10 | 52,67 | 87,34 | 65,71 |
| Geometri dan blend, batas 10 | 36 | 9 | 43 | 80,00 | 45,57 | 58,06 |
| Geometri dan blend, batas 15 | 60 | 21 | 19 | 74,07 | 75,95 | 75,00 |
| Geometri dan blend, batas 20 hingga 120 | 63 | 25 | 16 | 71,59 | 79,75 | 75,45 |
| Geometri dan ATR, batas 120 | 63 | 24 | 16 | 72,41 | 79,75 | 75,90 |
| Geometri dan DTW bebas 85 | 63 | 25 | 16 | 71,59 | 79,75 | 75,45 |
| Geometri dan DTW pita tiga 85 | 61 | 24 | 18 | 71,76 | 77,22 | 74,39 |
| Geometri dan delapan templat berpita 85 | 62 | 25 | 17 | 71,26 | 78,48 | 74,70 |

Pada DTW berpita kandidat, menaikkan ambang 75 ke 90 mengurangi FP dari 25 ke 22 tetapi mengurangi TP dari 63 ke 59. Penambahan templat tidak mengungguli 3.1.5 di empat kelas gabungan. [Ablasi per aturan](ablation.csv) mengubah satu komponen terhadap konfigurasi acuan, bukan pencarian seluruh kombinasi. Kolom selected menandai varian eksperimen terbaik pada validasi, dengan 3.1.5 tetap menjadi pembanding terpisah. Ambang 85 tidak digunakan jika mode bukan DTW.

Untuk menghindari tumpang tindih antartahun, kami melepas jendela 38 hari yang melintasi 1 Januari. Pengembangan awal memakai data sebelum 2023. Tiap putaran [walk-forward](walk.csv) memilih parameter per pola dari tahun sebelumnya yang tersedia, memprioritaskan F1 lalu FP lebih sedikit dan urutan tetap. F1 gabungan 3.1.5 → kandidat pada 2023 sebesar 89,19 → 88,16%, 2024 sebesar 83,09 → 81,61%, dan 2025 sebesar 80,81 → 79,55%. Gabungan tiga tahun 83,25 → 81,93%. [Ringkasan](summary.csv) menunjukkan recall naik, disertai kenaikan 36 ke 67 FP. Data lama yang pernah dilihat tetap berisiko bias pemilihan walaupun parameter dipisah secara waktu.

Seleksi akhir varian kandidat menggunakan validasi gabungan 2023–2025. Seleksi menghitung keputusan pada D. Pengukuran akhir menggunakan jurnal lengkap per grafik, termasuk deduplikasi. Pada [uji umur formasi](scales.csv) dengan semua aturan struktural diberi batas 120 pada histori CoinGecko, ada 582 konfirmasi berumur ≤15 interval, 245 berumur 16–45 dan 52 lebih panjang. Itu mengukur jangkauan pemindai. Belum ada sampel berlabel cukup untuk mengklaim akurasi formasi panjang.

## D–F · Validasi terpisah dan grafik

[Tabel 18 pola](RESULTS.md) · [Perbandingan CSV](comparison.csv) · [Interval dan metrik lengkap](metrics.csv) · [Selisih F1](paired.csv) · [Kasus keliru](errors.csv)

Satu penilai AI terpisah menilai 60 grafik harian Coinbase SOL/USD tanpa melihat keluaran mesin. [Label terkunci](blind/ai.json) berisi jenis, rentang, titik acuan, konfirmasi, status dan alasan. Ada 34 valid, 1.012 negatif tegas, 34 ragu. Hanya tujuh kelas memiliki positif. 30 tanggal acak Juni–September dan seluruh November 2026 dipisahkan. Jendela dalam setiap kelompok tumpang tindih. Tanggal pernah muncul sebagai konteks arsip, sehingga sampel baru ini tidak sepenuhnya independen dari histori yang tersedia. Hasil 38 bar dan riwayat kontinu sama secara agregat. **Belum ada dua penilai manusia.** [Panduan](blind/README.md) menyediakan formulir A/B, penguncian, konsensus dan perhitungan terpisah. Nomor 6 memiliki kemungkinan salah baca support yang dipertahankan.

**Perbedaan pada pilot baru.** Kandidat memperbaiki Bearish Engulfing 12 Agustus, menghilangkan FP Bearish Retest 1 Agustus, tetapi menambah lima FP pembalikan. Dari 18 FN, sepuluh Support Bounce dan tiga Resistance Rejection. Pada 12 dari 13 kegagalan zona, tidak ada pivot yang memenuhi sentuhan sekaligus penutupan di luar zona. Pada 22 November ada sentuhan tetapi batas sudah rusak. Penilai kadang memakai bekas resistance sebagai support atau titik dua bar sebelumnya. Mesin meminta pivot searah yang sudah terkonfirmasi sebelum D. Dua Bearish Engulfing pada 14 Agustus dan 24 November gagal karena selisih pembukaan USD 0,01. Tiga Pin Bar memiliki sumbu dominan 62,21%, 62,74% dan 57,93%, di bawah 65%. Lihat [diagnosis numerik](pilot-errors.csv). Bukti ini mengarahkan adjudikasi definisi, bukan alasan menyesuaikan label sesudah pengujian.

Grafik luring tersimpan privat di folder proyek. Buka `.local/recognition316/Visual-SOL.html` untuk 58 kasus historis 3.1.5 atau `.local/recognition316/Bandingkan-SOL.html` untuk 41 kasus pilot yang memiliki label positif atau sinyal dari sedikitnya satu mesin. Penampil kedua menyandingkan keputusan kedua mesin, titik AI, titik kandidat dan OHLC. Filter TP, FN dan FP tersedia. Data berakhir di D.

Setiap kombinasi instrumen, arah aturan dan hari konfirmasi dicocokkan satu lawan satu dengan toleransi nol. Label ragu, tidak ditanyakan dan di luar penilaian dikecualikan. Delay pasangan yang cocok otomatis nol, sisanya tidak terukur. Interval 95% presisi dan recall memakai [Wilson](https://itl.nist.gov/div898/handbook/prc/section2/prc241.htm). F1 memakai 1.000 bootstrap per aset atau blok tujuh hari SOL dengan seed 316, sampel tanpa penyebut dilewati. Minimal 500 replikasi terdefinisi diperlukan. Selisih memakai blok yang sama untuk kedua mesin. Interval deskriptif karena blok waktu pendek, ukuran kecil dan pengayaan grafik. Angka kosong berarti tidak dapat dihitung. FP per 30 hari hanya untuk pola dengan seluruh 30 tanggal berlabel tegas pada November. Kandidat mencatat satu Double Bottom dan dua Inverse Head & Shoulders keliru. Enam kelas memiliki label ragu sehingga angka laju gabungan tidak diestimasi.

## G–I · Simulasi, uji kausalitas dan reproduksi

Lihat [laporan 30 hari dan semua resolusi](SIMULATION.md), [prosedur reproduksi](RUNBOOK.md) serta [kode dan status](ENGINE.md). Pada 69.834 candle dari lima seri, 100.700 kejadian status cocok persis antara dua jalur dan 38.506 konfirmasi tetap utuh. Ini pengujian dengan candle historis tertutup. Tidak ada pengukuran live dari bursa atau pembuktian formal bahwa semua jenis kebocoran mustahil terjadi.

**Keputusan pengembangan.** Pertahankan 3.1.5, gunakan kandidat hanya sebagai pembanding. Prioritaskan konsensus manusia untuk definisi pergantian fungsi zona, ketelitian satu tick dan pivot yang terlalu dekat dengan D. Kumpulkan positif pembalikan baru dan periode kontinu yang benar-benar belum dinilai sebelum memilih ulang profil. Mengaktifkan otomatis kandidat hasil validasi akan meningkatkan beban alarm pada beberapa kelompok yang paling penting.
