# Bullish Retest V2 pada SOL/USD harian

**Setelah 7 hari, harga naik dalam 15 dari 25 sinyal (60,00%).** Pada 2.357 hari pembanding, harga naik 1.174 kali (49,81%). Hasil 2026 lebih lemah, dengan 3 dari 9 sinyal naik (33,33%) dibanding 41,06% pada seluruh hari pembanding. Belum ada bukti bahwa ketiga ambang deteksi pola tercapai pada data uji independen.

[Ringkasan per sumber](retest-v2-backtest.csv) · [Algoritma](../../apps/api/focus3/retest_tight.py) · [Skrip backtest](../../apps/api/scripts/retest_backtest.py) · [Validasi bentuk](RETEST-TIGHT.md)

## Cara membaca zona ungu

Kotak yang ditarik manual dapat memakai batas badan candle. Algoritma menghitung batasnya dari harga puncak dan volatilitas. Jika penembusan didefinisikan sebagai penutupan pertama di atas kotak, sumbu bawah candle hijau berikutnya pada contoh sudah memasuki kotak lalu harga ditutup di atasnya. Pantulan setelah candle merah yang menutup di dalam kotak adalah kunjungan berikutnya. Kenaikan yang tampak sesudahnya tidak boleh dipakai untuk menentukan titik konfirmasi sebelumnya.

Gambar terpotong sehingga tanggal, bursa, pasangan, harga dan interval tidak terbaca. Untuk memeriksa identitasnya, 43 perkiraan posisi penutupan dari 50 slot candle dicocokkan dengan segmen berurutan pada empat arsip SOL/USD harian. Tujuh slot terpotong dibiarkan kosong. Baik pemetaan harga linear maupun logaritmik tidak menghasilkan kecocokan persis. Selisih akar rata-rata kuadrat terbaik sekitar 22 piksel. Pencocokan visual ini hanya untuk memeriksa identitas gambar. Gambar tidak dihitung sebagai label atau sinyal tambahan.

## Backtest arah pada CoinGecko

Data 10 April 2020–14 Desember 2026 mencakup 2.439 candle harian dan 2.365 jendela lengkap. Setiap keputusan hanya memakai 38 candle tertutup berturut-turut sampai D. Jendela yang melintasi kekosongan 23 Mei 2022 dikeluarkan. Detektor memeriksa dua puncak, penembusan yang sudah ditutup, lalu sentuhan pertama dalam 1–7 hari dan penutupan kembali di atas zona. Kode dan ambang V2 tetap terkunci.

| Horizon | V2 naik | Semua hari yang memenuhi syarat | Selisih V2 | Versi 3.1.5 | Interval Wilson 95% V2 |
|---|---:|---:|---:|---:|---:|
| 7 hari | 15/25 · 60,00% | 1.174/2.357 · 49,81% | +10,19 poin | 9/15 · 60,00% | 40,74–76,60% |
| 14 hari | 14/25 · 56,00% | 1.192/2.350 · 50,72% | +5,28 poin | 11/15 · 73,33% | 37,07–73,33% |
| 30 hari | 15/25 · 60,00% | 1.192/2.334 · 51,07% | +8,93 poin | 9/15 · 60,00% | 40,74–76,60% |

Harga harus ditutup lebih tinggi pada D+h daripada D. Harga sama dihitung tidak naik. Jika harga target tidak tersedia, kejadian dikeluarkan dari penyebut horizon tersebut. Seluruh sinyal CoinGecko punya hasil lengkap pada ketiga horizon. Pembanding termasuk hari bersinyal. Jendela dapat beririsan sehingga interval bersifat deskriptif. Angka ini mengukur arah harga, tanpa biaya, slippage atau simulasi eksekusi.

### Kepekaan terhadap periode

| Periode | Naik setelah 7 hari | Pembanding 7 hari | Naik setelah 14 hari | Naik setelah 30 hari |
|---|---:|---:|---:|---:|
| 2022–2025, sesuai laporan awal | 9/11 · 81,82% | 48,26% | 7/11 · 63,64% | 9/11 · 81,82% |
| 2025–14 Des 2026 | 6/12 · 50,00% | 43,34% | 6/12 · 50,00% | 6/12 · 50,00% |
| 2026 hingga 14 Des | 3/9 · 33,33% | 41,06% | 4/9 · 44,44% | 3/9 · 33,33% |

Periode di atas saling beririsan. Periode referensi memakai konteks sejak 1 Januari 2022, dengan hasil paling akhir 31 Desember 2025. Periode lainnya boleh memakai konteks 37 hari sebelumnya. Angka 81,82% pada sampel referensi tidak boleh digunakan sebagai presisi, recall, ataupun F1. Pada seluruh histori, V2 menghasilkan lebih banyak sinyal daripada 3.1.5, dengan tingkat kenaikan yang sama pada 7 dan 30 hari serta lebih rendah pada 14 hari.

### Contoh aktual terakhir pada arsip utama

Pada 20 September 2026 UTC, dua puncak acuan berasal dari 30 Agustus dan 6 September. Penembusan 18 September ditutup pada 112,68 USD. Pada 19 September, low 110,08 masih di atas zona 106,00–108,11 USD. Pada 20 September, low 107,50 masuk ke zona dan penutupan 111,13 mengonfirmasi retest. Penutupan 7, 14 dan 30 hari kemudian masing-masing 121,94 USD (+9,73%), 121,56 USD (+9,39%) dan 106,43 USD (−4,23%). Ini contoh terpisah dari tangkapan layar.

### Pemeriksaan sumber lain

| Sumber | Sinyal | Naik 7 hari | Naik 14 hari | Naik 30 hari |
|---|---:|---:|---:|---:|
| Bitfinex | 9 | 6/9 | 4/9 | 7/9 |
| Bitstamp | 15 | 10/15 | 8/15 | 8/15 |
| Gemini | 16 | 11/16 | 9/16 | 10/16 |

Cakupan tanggal tiap sumber berbeda. Gerakan SOL yang sama dapat muncul di beberapa bursa dan tidak dijumlahkan sebagai bukti independen.

## Standar deteksi bentuk

Standar per pola adalah presisi ≥85%, recall ≥80% dan F1 ≥82% secara bersamaan pada data independen. [Uji ulang historis](retest-tight-benchmark.csv) hanya memiliki 4 positif yang disepakati di Bitfinex dan Bitstamp, 622 negatif dan 55 grafik tanpa konsensus. V2 menemukan 4 dari 4 dan tidak memberi alarm pada 622 negatif. Tujuh sinyal pada grafik tanpa konsensus tidak masuk skor. Pada CoinGecko, 3 dari 25 sinyal belum disepakati dan 22 lainnya belum memiliki label.

**Status independen masih tertunda.** Belum ada grafik baru yang selesai dinilai pada panel `fresh`. Data historis di atas sudah pernah dilihat dalam pengembangan. Tidak ada perubahan pada mesin demo, transaksi atau promosi otomatis.

## Reproduksi

Dari root proyek dengan cache lokal empat sumber, jalankan perintah berikut.

```powershell
.\backsketch.ps1 retest-shape
.\backsketch.ps1 retest-benchmark
Push-Location apps/api
.\.venv\Scripts\python.exe -m scripts.retest_backtest
Pop-Location
```

Hasil di `.local/retest-sol/backtest-v2/summary.csv` dan `.local/retest-sol/backtest-v2/events.csv`. Pilih `venue=coingecko` dan `model=retest-tight-v2` untuk 25 kejadian utama. Tanggal D memakai hari pembukaan UTC. Konfirmasi tersedia sesudah pergantian tanggal UTC dan publikasi harga.
