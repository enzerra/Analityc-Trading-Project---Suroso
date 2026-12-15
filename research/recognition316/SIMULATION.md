# G–H · Simulasi SOL/USD dan konsistensi waktu

Batas kalender adalah 15 Desember 2026 pukul 00.00 UTC eksklusif untuk waktu buka. D mewakili tanggal pembukaan candle. Penutupan D tersedia mulai tengah malam berikutnya. Data yang digunakan adalah OHLC asli. Tidak ada rekonstruksi dari harga penutupan, pengisian slot kosong, atau penggabungan antarpenyedia.

## 30 hari kalender terakhir

CoinGecko 1D, 15 November–14 Desember 2026, **30 dari 30 candle** dan 1.636 hari berturut-turut tersedia sebelumnya. Setiap pemindai berjalan sejak awal seri, lalu hasil dipotong ke periode laporan.

- 3.1.5 menghasilkan 13 sinyal. Kandidat menghasilkan 18 konfirmasi. Keduanya cocok pada 12 kombinasi tanggal dan pola. Hanya baseline yang melihat Support Bounce pada 24 November. Enam tambahan kandidat adalah Bearish Engulfing 24 November, Inverse Head & Shoulders 26 dan 29 November, Double Bottom 30 November, Double Top 3 Desember serta Descending Triangle 4 Desember.
- Ada 14 kejadian awal FORMING dan 10 INVALIDATED. Empat konfirmasi telah terlihat sebagai kandidat sebelum waktu konfirmasi. Waktu tunggu terlama lima candle. Sebanyak 14 langsung terkonfirmasi pada pengamatan pertama yang memenuhi syarat. Setiap tanggal dapat memiliki beberapa pola. Jumlah kandidat saat masuk dan keluar periode dapat berbeda.
- Tidak tersedia label lengkap untuk 30 hari CoinGecko ini. Frekuensi di atas tidak mengukur alarm palsu. Grafik berlabel November memakai Coinbase, dengan batas waktu berbeda. Data CoinGecko dan Coinbase dapat menghasilkan OHLC berbeda pada tanggal yang sama.

[Seluruh 30 tanggal](last30.csv) · [Riwayat status beserta titik acuan dan waktu UTC](transitions30.csv) · [Frekuensi per aturan dan periode](activity.csv)

## Cakupan semua periode

Tabel berikut menggunakan akhir data terakhir untuk setiap seri. Sel berisi **jumlah candle / sinyal lama / konfirmasi baru**. Bintang menandai gap di dalam rentang. Tanda — menunjukkan rentang tidak tersedia penuh. Kolom calendar di [periods.csv](periods.csv) juga memuat potongan yang benar-benar tersedia sampai batas kalender 15 Desember untuk Coinbase. Angka parsial tidak diekstrapolasi.

| Seri | Akhir eksklusif UTC | 30 hari | 90 hari | 180 hari | 365 hari | Semua |
|---|---|---|---|---|---|---|
| CoinGecko 1D | 15 Des | 30 / 13 / 18 | 90 / 28 / 37 | 180 / 70 / 97 | 365 / 135 / 192 | 2.439 / 862 / 1.220 * |
| Coinbase 1D | 1 Des | 30 / 6 / 9 | 90 / 31 / 42 | 180 / 69 / 91 | 364 / 135 / 189 * | 1.989 / 735 / 1.028 * |
| Coinbase 4h | 1 Des | 180 / 61 / 81 | 540 / 190 / 302 | 1.080 / 412 / 616 | 2.188 / 802 / 1.170 * | 11.948 / 4.425 / 6.427 * |
| Coinbase 1h | 1 Des | 720 / 307 / 417 | 2.160 / 911 / 1.244 | 4.320 / 1.795 / 2.512 | 8.755 / 3.552 / 4.991 * | 47.803 / 18.662 / 26.640 * |
| Yahoo Finance CCC 15m | 15 Des | 2.871 / 1.130 / 1.581 * | — | — | — | 5.655 / 2.239 / 3.191 * |

[Arsip V4](../v4/README.md) menyediakan CoinGecko harian hingga 30 November dan Coinbase. Seri Coinbase 4h dan 1D dibentuk dari kumpulan candle 1h yang lengkap. Lihat [format bucket Coinbase](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles). Data CoinGecko diperpanjang menggunakan [OHLC](https://docs.coingecko.com/reference/coins-id-ohlc-range) serta [volume yang dilaporkan](https://docs.coingecko.com/reference/coins-id-market-chart-range) untuk waktu tutup yang sama. Volume agregat 24 jam dapat berbeda dari volume per bucket di bursa tunggal. Detektor memakai OHLC saja.

CoinGecko kehilangan 23 Mei 2022. Coinbase 1D, 4h dan 1h memiliki 3, 6 dan 413 slot hilang termasuk slot yang dikeluarkan saat pembentukan arsip. Seri 15m hanya 59 hari, ada sembilan slot kosong pada 18 November dan 1.786 volume nol. [Sumber dan kendalanya](SOURCES.md) menjelaskan kegagalan verifikasi sertifikat penyedia lain. Harga tidak diinterpolasi. Pemindai memulai konteks baru setelah gap. Untuk menguji baseline intraday, adapter memberikan tanggal posisi per interval, mempertahankan celah dan memetakan hasil kembali ke waktu asli. Parameter harian ditafsirkan sebagai jumlah bar. Dukungan ini hanya ada di eksperimen.

## Kondisi pasar

[regimes.csv](regimes.csv) mencatat hitungan seluruh seri. Gunakan 20 log-return hingga D untuk arah. Batas naik dan turun adalah ±√20 kali simpangan baku populasi 20 return sebelumnya. Bagian tengah dianggap sideways. Volatilitas tinggi berarti simpangan baku melebihi median 60 pengamatan sebelumnya. Return absolut ≥3 simpangan baku sebelumnya yang positif ditandai ekstrem. Kategori volatilitas dan ekstrem bisa beririsan dengan kategori arah. Penghitungan direset sesudah gap. Tag ini hanya untuk analisis aktivitas.

| CoinGecko 1D | Candle | 3.1.5 | Kandidat |
|---|---:|---:|---:|
| Bullish | 533 | 139 | 193 |
| Bearish | 414 | 127 | 202 |
| Sideways | 1.450 | 588 | 809 |
| Volatilitas tinggi | 1.105 | 350 | 490 |
| Volatilitas rendah | 1.172 | 464 | 650 |
| Ekstrem | 56 | 38 | 70 |

## Uji konsistensi

[parity.csv](parity.csv) memuat hash seri tervalidasi, batas waktu dan jumlah kejadian. [simulate.py](../../apps/api/recognition316/simulate.py) membandingkan jurnal dari pemrosesan berurutan dengan replay prefiks yang menghitung ulang histori breakout. Perbandingan meliputi urutan, jenis, identitas, waktu, status, skor dan titik acuan.

| Pemeriksaan | Hasil teramati |
|---|---|
| Kesamaan kedua jalur | 100.700 dari 100.700 kejadian pada lima seri, 100% |
| Konfirmasi berubah setelah ditambahkan | 0 dari 38.506, 0% |
| Konfirmasi ganda dengan arah serta titik sama dalam satu seri | 0 dari 38.506 |
| Titik acuan pada atau sesudah saat keputusan, atau first_seen sesudah keputusan | 0 dari 100.700 kejadian |
| Mengganti 32 candle terakhir dengan blok lain untuk uji gangguan | Prefiks uji 256 bar per seri tidak berubah, lima dari lima |
| Candle dini, terbalik, ganda, harga tidak valid, gap dan perubahan masa depan | [Tes otomatis](../../apps/api/tests/test_recognition316.py) lulus |

Uji gangguan memakai salinan di memori dan tidak memasukkan bar pengganti dalam hitungan pasar atau metrik label. Log baru ditambahkan saat status berubah. Uji ini tidak mendeteksi seluruh kemungkinan look-ahead, khususnya revisi sumber atau penggunaan data yang pernah terlihat dalam riset terdahulu. Angka 100% berlaku untuk implementasi dan data yang diperiksa, tanpa koneksi streaming bursa. Beberapa resolusi berasal dari data yang sama. Jumlah candle gabungan adalah beban uji, bukan ukuran sampel independen.

[Ke laporan utama](README.md)
