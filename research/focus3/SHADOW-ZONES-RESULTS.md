# Hasil lanjutan uji internal Support Bounce dan Resistance Rejection

[Uji khusus Resistance Rejection](RESISTANCE-REBOUND-RESULTS.md) membandingkan dua revisi lanjutan pada Gemini dan Kraken.

[Uji khusus Support Bounce](SUPPORT-BOUNCE-RESULTS.md) mencakup 240 grafik Gemini, Kraken, dan Bitstamp.

Target keduanya adalah presisi 85%, recall 80% dan F1 82%. Dua penilai AI memeriksa tiap grafik secara terpisah tanpa keluaran mesin. Hanya kesepakatan tegas diberi skor. Seluruh keputusan individual berada di penyimpanan lokal privat.

## Panel 80 grafik dari Crypto.com dan Binance.US

Panel berisi 45 tanggal Crypto.com dan 35 Binance.US. Tanggal akhir berbeda dari seluruh tanggal yang telah diberi label untuk kedua pola dalam panel yang dipakai penelitian. Sebagian tanggal dan jendela harga pernah dipakai dalam penelitian lain. Kandidat pertama memperketat sentuhan dan mengizinkan pemulihan setelah support lama diuji. Hasil ini berasal dari aturan yang dikunci sebelum membaca penilaian.

| Pola dan versi | TP | FP | FN | Presisi | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Support Bounce 3.1.5 | 0 | 1 | 4 | 0% | 0% | 0% |
| Support Bounce kandidat sebelumnya | 3 | 1 | 1 | 75% | 75% | 75% |
| Support Bounce revisi pertama | 3 | 0 | 1 | 100% | 75% | 85,71% |
| Resistance Rejection 3.1.5 | 5 | 0 | 5 | 100% | 50% | 66,67% |
| Resistance Rejection kandidat sebelumnya | 3 | 0 | 7 | 100% | 30% | 46,15% |
| Resistance Rejection revisi pertama | 3 | 0 | 7 | 100% | 30% | 46,15% |

Sebelas keputusan support dan sepuluh keputusan resistance belum memiliki konsensus. Masing-masing satu temuan revisi pertama dikeluarkan. Pada 118 grafik yang dipakai untuk merumuskan perubahan, Support Bounce berubah dari satu TP, empat FP dan dua FN menjadi tiga TP, nol FP dan nol FN. Resistance Rejection tetap tiga TP dengan satu FP lebih sedikit. Pada panel lama lain, revisi pertama support kehilangan empat deteksi benar dan menghapus dua alarm palsu. Angka pengembangan tersebut tidak dihitung sebagai uji baru.

## Panel cadangan 24 grafik CoinGecko

Pemeriksaan sapuan sumbu dikembangkan setelah hasil 80 grafik dibuka. Pada 80 grafik itu, uji ulang memberi 4/4 support dan 8/10 resistance terdeteksi tanpa FP yang dapat dinilai. Uji berikutnya memakai 24 tanggal lain yang belum dinilai untuk kedua pola, dengan aturan disegel sebelum dua suara dibuka.

| Pola dan versi | TP | FP | FN | Presisi | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Support Bounce 3.1.5 | 2 | 1 | 0 | 66,67% | 100% | 80% |
| Support Bounce revisi pertama | 2 | 0 | 0 | 100% | 100% | 100% |
| Support Bounce dengan sapuan sumbu | 2 | 0 | 0 | 100% | 100% | 100% |
| Resistance Rejection 3.1.5 | 1 | 1 | 3 | 50% | 25% | 33,33% |
| Resistance Rejection revisi pertama | 0 | 0 | 4 | — | 0% | 0% |
| Resistance Rejection dengan sapuan sumbu | 3 | 0 | 1 | 100% | 75% | 85,71% |

Satu label support dan tujuh label resistance tidak mendapat konsensus, termasuk masing-masing satu deteksi kandidat sapuan sumbu. Skor support 100% ditopang dua positif. Pada panel lama yang telah dibuka, jalur sapuan sumbu menambah satu FP support dan 16 FP resistance tanpa menambah TP di panel-panel lama itu. Jalur tersebut membantu recall resistance pada panel cadangan, tetapi regresi alarm palsu membuatnya tetap layak sebagai kandidat internal saja. Versi aplikasi 3.1.5 tetap menjadi baseline. Pemantauan Bullish Retest berjalan dengan protokolnya sendiri.

## Reproduksi privat

Siapkan snapshot Crypto.com dan Binance.US yang dipakai audit prospektif serta arsip CoinGecko V4. Hash snapshot dan kode wajib cocok. Folder `.local/focus3/shadow-zones-new` dan `.local/focus3/shadow-zones-reserve` menyimpan suara serta hasil lokal. Kedua uji berhasil menyamakan keputusan per grafik dengan pemrosesan kronologis dan menguji bahwa perubahan 32 candle terakhir tidak mengubah keputusan sebelumnya.

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m focus3.shadow_panel
& $py -m focus3.shadow_recheck --replay
& $py -m focus3.shadow_recheck
& $py -m focus3.shadow_recheck --wick-replay
& $py -m focus3.shadow_reserve
& $py -m focus3.shadow_recheck --reserve
Pop-Location
```

[Protokol 80 grafik](SHADOW-ZONES-REFINE.md) · [Kunci 80 grafik](shadow-zones-refine-lock.json) · [Protokol cadangan](SHADOW-ZONES-RESERVE.md) · [Kunci cadangan](shadow-zones-reserve-lock.json)
