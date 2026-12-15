# Pin Bar SOL/USD harian

16 Desember 2026 · **Kandidat V2 melewati ketiga ambang pada pilot AI untuk kedua arah. Uji independen dengan penilai terpisah masih menunggu jawaban.** API dan demo tetap memakai 3.1.5. Perintah lokal `.\backsketch.ps1 pinbar` menjalankan eksperimen ini dari folder utama proyek.

[Hasil deteksi bentuk](shape-v2.csv) · [Backtest arah](direction-v2.csv) · [Protokol V2](PROTOCOL-V2.md) · [Aturan V2](../../apps/api/focus3/pinbar_v2.py) · [Pengujian kode](../../apps/api/tests/test_pinbar.py)

## Perubahan pada data uji yang sama

Seluruh 1.096 hari Bitstamp SOL/USD dari 1 Januari 2023 sampai 31 Desember 2025 UTC dinilai secara acak. Tanggal pengembangan Pin Bar dan tanggal pengujian V2 terpisah. Gambar hanya memperlihatkan bentuk candle D. Penilai tidak melihat tanggal, harga, prediksi mesin atau candle berikutnya. **AI yang mengembangkan aturan juga memberikan label pilot.** Pemisahan tanggal membantu menguji aturan terhadap data lain, tetapi bias penilai masih mungkin. Data harga pernah digunakan untuk riset Retest. Ini pengujian historis.

| Pin Bar | Versi | Benar (TP) | Alarm palsu (FP) | Terlewat (FN) | Presisi ≥85% | Recall ≥80% | F1 ≥82% |
|---|---|---:|---:|---:|---:|---:|---:|
| Bullish | 3.1.5 | 31 | 0 | 14 | 100,00% | 68,89% | 81,58% |
| Bullish | V1 | 33 | 0 | 12 | 100,00% | 73,33% | 84,62% |
| **Bullish** | **V2** | **38** | **1** | **7** | **97,44%** | **84,44%** | **90,48%** |
| Bearish | 3.1.5 | 36 | 3 | 14 | 92,31% | 72,00% | 80,90% |
| Bearish | V1 | 39 | 3 | 11 | 92,86% | 78,00% | 84,78% |
| **Bearish** | **V2** | **44** | **5** | **6** | **89,80%** | **88,00%** | **88,89%** |

V2 menemukan 7 bullish dan 8 bearish tambahan yang dinilai valid dibandingkan 3.1.5. Ada 1 alarm palsu tambahan untuk bullish dan 2 untuk bearish. Tiap pola harus memenuhi ketiga ambang bersamaan sebelum pembulatan. Skor AI memiliki status `diagnostic`. Kolom `independent_result` untuk manusia masih `pending` dan angka nol pada baris itu berarti belum ada penilaian.

### Seberapa kuat hasilnya?

- **Bullish** memiliki 45 contoh positif. Dari 40 deteksi, 39 dapat dinilai dan 1 meragukan. Total 17 label bullish meragukan dikeluarkan. Interval Wilson 95% untuk presisi 86,82–99,55% dan recall 71,22–92,25%.
- **Bearish** memiliki 50 contoh positif. Dari 52 deteksi, 49 dapat dinilai dan 3 meragukan. Total 22 label bearish meragukan dikeluarkan. Interval Wilson 95% untuk presisi 78,24–95,56% dan recall 76,20–94,38%.
- Jika ketiga deteksi bearish yang meragukan semuanya dianggap salah, presisi menjadi **44/52 atau 84,62%**. Ini skenario sensitivitas saja. Label asli dan hasil utama tidak diubah. Contoh valid yang saat ini meragukan dan gagal dideteksi juga dapat menurunkan recall. Interval bersifat deskriptif karena hari berdekatan bisa berkorelasi.

## Aturan serta riwayat eksperimen

Angka **112** pada [tabel perubahan versi lama](../../docs/engine-v3.1.md) berasal dari 50 Bullish dan 62 Bearish Pin Bar yang dipertahankan pada [daftar validasi](../../docs/validasi-494.csv). Daftar ini tidak mencakup semua kesempatan mesin melewatkan suatu pola.

Semua versi hanya melihat OHLC candle harian yang sudah tutup. Sumbu bawah dominan berarti bullish, sumbu atas dominan berarti bearish. Warna badan tidak menentukan jenis pola. Ukuran dibagi rentang high–low. Doji dan rentang nol tidak lolos.

1. **3.1.5** memakai sumbu utama minimal 65%, sumbu lawan maksimal 1/6 dan badan antara 4% dan 1/3.
2. **V1** mempertahankan hasil lama dan mengizinkan sumbu lawan sampai 20% bila sumbu utama minimal 70%. Pengembangan memakai 631 hari CoinGecko dari 10 April 2020 sampai 31 Desember 2021. Pada pilot 348 hari CoinGecko, 1 Januari–14 Desember 2026, V1 menemukan 16/20 bullish dan 9/16 bearish. Recall bearish hanya 56,25%. [Skor V1](shape-v1.csv) juga menunjukkan hasil setelah mengeluarkan 60 tanggal audit Coinbase lama.
3. **V2** mempertahankan temuan sebelumnya. Batas sumbu utama menjadi 62,5% dan sumbu lawan tetap maksimal 20%. Badan 3% hingga kurang dari 4% hanya diterima bila sumbu utama mencapai 80%. Badan di atas 1/3 ditolak. Hasil V1 tahun 2026 ikut mengarahkan revisi ini sehingga skor V2 pada data CoinGecko 2026 hanya untuk pengembangan. Uji V2 memakai Bitstamp 2023–2025.

[Protokol awal](PROTOCOL.md), [kunci V1](lock.json), [kunci V2](lock-v2.json) dan [jawaban pilot V2](test-v2-pilot.json) memungkinkan pemeriksaan ulang. Kode, panel dan prediksi V2 dibekukan sebelum penilaian sampel Bitstamp. Jika aturan diubah lagi, gunakan panel uji lain.

## Backtest arah harga terpisah

Sinyal bullish benar bila penutupan D+h lebih tinggi daripada D. Bearish benar bila lebih rendah. Harga yang sama tidak dihitung benar. Hari tanpa harga target atau dengan target di luar periode tidak dihitung dalam penyebut. Semua sinyal termasuk yang meragukan secara visual tetap diuji untuk arah harga. Pembanding memakai semua hari dengan pasangan harga lengkap pada bursa dan periode yang sama.

| Pola V2 di Bitstamp 2023–2025 | Horizon | Sesuai arah | Persentase | Pembanding |
|---|---:|---:|---:|---:|
| Bullish | 7 hari | 16/39 | 41,03% | 51,52% |
| Bullish | 14 hari | 16/38 | 42,11% | 51,57% |
| Bullish | 30 hari | 16/38 | 42,11% | 54,41% |
| Bearish | 7 hari | 25/52 | 48,08% | 48,48% |
| Bearish | 14 hari | 26/52 | 50,00% | 48,43% |
| Bearish | 30 hari | 23/50 | 46,00% | 45,59% |

Pada 7 hari kedua arah berada di bawah pembanding Bitstamp. Skor bentuk tinggi tidak menjamin harga mengikuti arah pola. Hasil arah tidak memengaruhi pilihan aturan atau status deteksi.

Di CoinGecko 2022–2025 pada periode penuh, V2 mencatat 28/60 naik dalam 7 hari (46,67%, pembanding 47,59%) dan 46/78 turun (58,97%, pembanding 52,41%). Keenam hasil kontrol 3.1.5 direproduksi sesuai [arsip proyek](../../docs/historis-3.1.5.csv) pada kelompok `full`. Angka 39/61 bearish lama memakai kelompok `common` dengan kalender berbeda. Seluruh seri CoinGecko memuat 2.439 candle sampai 14 Desember 2026, tanpa isian untuk 23 Mei 2022 yang hilang.

## Menjalankan dan menyelesaikan penilaian

Kebutuhan lokal berupa lingkungan Python proyek, cache harian CoinGecko di `.local/retest-sol/` dan arsip [Bitstamp dari CryptoDataDownload](https://www.cryptodatadownload.com/data/bitstamp/) di `.local/retest-sol/archive/Bitstamp_SOLUSD_d.csv`. Cache harga mentah dan jawaban penilai disimpan lokal. Perintah ini membaca cache tanpa mengunduh harga.

```powershell
.\backsketch.ps1 pinbar
```

1. Folder `.local/pinbar/v2/review/` memuat `A.html` dan `B.html`. Berikan satu formulir kepada masing-masing dari dua penilai berbeda. Mereka menilai bentuk secara mandiri tanpa melihat hasil mesin atau label pilot. Kedua formulir memuat seluruh 1.096 candle dalam urutan berbeda.
2. Setiap penilai mengunduh jawaban lengkap. Tempatkan `pin-A.json` dan `pin-B.json` di folder yang sama dengan formulir. Jalankan lagi perintah tadi. Jawaban yang diterima dikunci. Program memeriksa paket, kode dan kelengkapan, sedangkan kemandirian penilai perlu dijaga saat pengumpulan.
3. Periksa `.local/pinbar/v2/shape.csv` pada baris `bitstamp_test`, `pin-wick-v2`, `human`. Nilai `meets` harus muncul untuk masing-masing pola. Perbedaan dan keraguan penilai dilaporkan pada `unknown` dan deteksi yang terdampak pada `excluded_hits`. Periksa jumlah tersebut bersama skor agar kasus yang dikeluarkan terlihat jelas.
4. Periksa `direction.csv`, `bitstamp-daily.csv` dan `coingecko-daily.csv` di `.local/pinbar/v2/` untuk hasil arah dan keluaran per hari. Hasil publik di folder riset ini adalah salinan agregat saat pilot. Algoritma tidak mengirim order.
