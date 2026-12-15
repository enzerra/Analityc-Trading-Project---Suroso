# Bullish Retest SOL/USD harian · v2

15 Desember 2026 · [Detektor](../../apps/api/focus3/retest_tight.py) · [Perbandingan per sumber](retest-tight-benchmark.csv) · [Keputusan yang berubah](retest-tight-changes.csv) · [Kunci versi](retest-tight-lock.json)

**Status uji independen masih tertunda.** Versi `retest-tight-v2` dipakai untuk pemantauan eksperimental. API demo tetap memakai 3.1.5. Syarat lulus pada satu panel uji independen untuk satu versi Bullish Retest adalah presisi ≥85%, recall ≥80% dan F1 ≥82% sekaligus, sebelum pembulatan. [Backtest arah harga](RETEST-DIRECTION-RESULTS.md) dihitung terpisah.

## Apa yang berubah

Pada Bitfinex tanggal 20 April 2025, versi pertama melewatkan retest setelah penembusan tiga puncak yang berdekatan. Harga sempat turun ke 135,37 lalu menutup di 137,60 USD. Batas lama sekitar 137,73 USD. Jalur tambahan memilih dua puncak 136,00 dan 136,18, dengan batas atas sekitar 137,21 USD. Perbaikan ini memulihkan satu deteksi yang sebelumnya terlewat. Grafik tersebut digunakan untuk pengembangan.

- V2 memeriksa jalur tambahan hanya pada hari pertama sesudah breakout. Dua puncak yang cukup dekat harus memiliki lembah jelas. Mesin memilih satu pasangan dari 30 candle sebelum breakout dan mengunci zonanya sebelum melihat candle retest. Jika kedua puncak hanya diselingi satu candle, keduanya harus menunjukkan penolakan lewat sumbu atas dan harga harus pulih lebih kuat.
- Untuk jalur ini, harga terendah harus menyentuh puncak tertinggi tanpa jatuh melewati lantai. Candle harus memiliki sumbu bawah yang cukup dan ditutup di atas zona. Harga yang tepat di batas belum lolos.
- Pada deteksi v1 yang hanya mendekati puncak, v2 mensyaratkan penembusan, sumbu bawah, dan pemulihan yang cukup. Sinyal CoinGecko 31 Januari 2021 gugur karena pantulannya lemah. Sinyal 30 Juni 2023 masuk lewat jalur dua puncak berdekatan. Belum ada label tegas CoinGecko untuk keduanya.

## Uji ulang pengembangan

Sebanyak 681 grafik dari [arsip penilaian](retest-expanded-labels.csv) cocok dengan 38 candle per grafik, termasuk sumber, tanggal dan hash harga OHLC. Dua penilai AI menyepakati 626 grafik dari 625 tanggal berbeda. Ada 4 positif, 622 negatif dan 55 grafik lain tanpa konsensus. Data lama ini sudah digunakan dalam pengembangan. Perbandingan menghitung kecocokan jenis pola dan tanggal konfirmasi, tanpa mewajibkan nomor pivot yang identik.

| Versi, grafik yang sama | TP | FP | FN | Presisi | Recall | F1 | Sinyal tanpa konsensus |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3.1.5 | 3 | 2 | 1 | 60% | 75% | 66,67% | 6 |
| retest-eve | 4 | 0 | 0 | 100% | 100% | 100% | 10 |
| retest-first-v1 | 3 | 0 | 1 | 100% | 75% | 85,71% | 7 |
| retest-tight-v2 | 4 | 0 | 0 | 100% | 100% | 100% | 7 |

Angka gabungan di atas hanya meringkas hitungan kesalahan. V2 menyamai `retest-eve` pada label tegas dan menghindari pengulangan sinyal pada penembusan yang sama dalam pengujian ini. Bukti per sumber tetap terbatas.

| SOL/USD · v2 | Grafik berlabel | TP | FP | FN | TN | Tidak sepakat | Sinyal tanpa konsensus | Presisi / Recall / F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Bitfinex | 185 | 3 | 0 | 0 | 160 | 22 | 3 | 100% / 100% / 100% |
| Bitstamp | 143 | 1 | 0 | 0 | 126 | 16 | 1 | 100% / 100% / 100% |
| CoinGecko | 344 | 0 | 0 | 0 | 327 | 17 | 3 | Belum terukur |
| Gemini | 9 | 0 | 0 | 0 | 9 | 0 | 0 | Belum terukur |

Hanya 4 dari 11 sinyal v2 pada grafik berlabel bisa dinilai. Tujuh lainnya dikeluarkan dari skor. Bila satu saja dari tujuh itu kelak dinilai keliru dan sisanya tetap belum pasti, presisi menjadi 4/5 atau 80%. Interval Wilson 95% untuk 4/4 sekitar 51%–100%, dengan asumsi kejadian independen. Grafik antarhari dan antarbursa dapat beririsan. Seluruh skor ini terlalu rapuh untuk menyatakan kelulusan.

### Cakupan sumber

Data CoinGecko berasal dari cache SOL/USD proyek. Arsip harian USD tambahan berasal dari [Bitfinex](https://www.cryptodatadownload.com/data/bitfinex/), [Bitstamp](https://www.cryptodatadownload.com/data/bitstamp/), dan [Gemini](https://www.cryptodatadownload.com/data/gemini/) di CryptoDataDownload. CSV mentah disimpan privat di `.local/retest-sol/archive/` dengan nama `Bitfinex_SOLUSD_d.csv`, `Bitstamp_SOLUSD_d.csv`, dan `Gemini_SOLUSD_d.csv`. Skrip mengabaikan baris volume nol, hari campuran intraday dan hari terakhir CSV yang berpotensi parsial. Jendela yang terputus dikeluarkan. Label Coinbase dan Kraken tidak dipindahkan ke bursa lain. Hanya 4 dari 18 positif arsip memiliki harga yang dapat direproduksi di sini.

Di seluruh 6.637 jendela dengan 38 candle tertutup, v2 menghasilkan 65 sinyal, tanpa penembusan ganda atau konfirmasi di dalam zona. Sebanyak 25 sinyal berasal dari 2.365 grafik CoinGecko. Di antara 25 ini, tiga tanpa konsensus dan 22 belum berlabel. Belum ada presisi, recall, atau F1 yang dapat dinyatakan untuk sumber pemantauan CoinGecko.

## Menjalankan evaluasi

1. Dari root proyek, jalankan `.\backsketch.ps1 retest-check` untuk membandingkan v1 dan v2 secara lokal. Gunakan `retest-live` untuk memperbarui candle. Tidak ada order yang dikirim.
2. Jalankan `.\backsketch.ps1 retest-benchmark` untuk [uji ulang arsip](../../apps/api/scripts/retest_benchmark.py) memakai cache empat sumber. Hasil lokal berada di `.local/retest-sol/shape/tight-benchmark.csv` dan `tight-decisions.csv`. Hasil dapat berbeda bila cakupan CSV berubah. Ketidakcocokan hash pada jendela berlabel menghentikan penghitungan.
3. Untuk meninjau kembali arsip, jalankan `.\backsketch.ps1 retest-blind`. Folder `.local/retest-sol/shape/historical-review/` berisi satu HTML untuk A dan satu untuk B. Berikan hanya HTML masing-masing kepada dua orang yang bekerja terpisah. File `private.json` memuat kunci jawaban mesin dan tetap di sisi analis. Kembalikan `jawaban-A.json` dan `jawaban-B.json` ke folder yang sama lalu ulangi perintah untuk menghasilkan `diagnostic.csv`. Paket beku mencakup seluruh 68 grafik dengan sinyal v1 atau v2 dan 68 grafik tanpa sinyal, sebagian dekat puncak lama dan sebagian acak. Pemilihan berdasarkan sinyal membuat recall dan F1 hanya berlaku pada paket tersebut.
4. **Untuk keputusan kelulusan**, jalankan `.\backsketch.ps1 retest-shape` setiap kali ada candle baru, sebelum membagikan formulir harian. Ikuti [prosedur dua penilai](RETEST-SHAPE.md#penilaian-buta-prospektif). V2 membekukan prediksi terpisah dan menolak pendaftaran setelah jawaban masuk. Pada `.local/retest-sol/shape/tight-prospective.csv`, gunakan kolom `independent_result` pada baris `fresh`. Jendela pertama yang seluruh 38 candlenya baru selesai pada 22 Januari 2027 pukul 07.00 WIB. Ini tanggal awal pengumpulan data yang memenuhi syarat. Hasil masih bergantung pada jumlah contoh positif, kelengkapan data, dan penilaian manusia.
