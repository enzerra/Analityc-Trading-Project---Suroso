# Support Bounce dan Bullish Retest · 15 Desember 2026

[Laporan khusus Bullish Retest](BULLISH-RETEST.md) memuat penyesuaian toleransi setelah uji lintas bursa ini dan dataset yang diperluas.

**Support memenuhi ambang pada kedua panel gabungan per bursa. Bullish Retest belum memenuhi ambang.** Target tiap pola adalah presisi 85%, recall 80%, F1 82% sekaligus. Penilai melihat bentuk di hari terakhir. Tidak ada klaim tentang arah harga, imbal hasil atau kesiapan produksi.

## Bitstamp setelah penyesuaian retest

Panel terakhir berisi 144 grafik dari 1.580 candle harian SOL/USD pada 18 Agustus 2022–14 Desember 2026. Tanggal akhir tidak berulang dengan sampel Bitfinex. Ada 94 tanggal yang pernah digunakan di panel Coinbase sebelumnya. Grafik memerlukan 38 candle berurutan dengan volume positif. Terdapat masing-masing 48 grafik acak, dekat penembusan, dan dekat dasar. Pengayaan ini mengubah frekuensi pola. Dua sesi AI yang sama menilai gambar tanpa mengetahui bursa, tanggal, jawaban lain atau sinyal mesin. Keduanya dapat berbagi bias. Belum ada label manusia.

| Pola | Dinilai | TP / FP / FN | Presisi | Recall | F1 | Acuan cocok |
|---|---:|---|---:|---:|---:|---:|
| Support Bounce | 112 | 7 / 0 / 0 | 100% | 100% | 100% | 6/7 |
| Bullish Retest | 128 | 0 / 0 / 1 | — | 0% | 0% | — |

Hasil pada panel ini sama sebelum dan sesudah revisi retest. Ada 32 label support yang tidak tegas termasuk 10 dari 17 temuan mesin, serta 16 label retest yang tidak tegas. Ketujuh support yang disepakati berasal dari kelompok dekat dasar. Interval Wilson 95% untuk presisi dan recall support adalah 64,6–100%. Tidak ada positif tegas pada 48 grafik acak. Retest tanpa deteksi tidak memiliki presisi terukur.

**Retest 124, 11 Desember 2023.** Kedua penilai memilih puncak 13 dan 29 serta penembusan 35. Mesin menemukan puncak 13 dan 30. Selisihnya 0,643 kali volatilitas, melebihi batas 0,48. Pemeriksaan diagnostik pada batas 0,65 menghasilkan pasangan pada saat penembusan. Pemeriksaan tersebut belum membuktikan bahwa syarat lebih longgar aman terhadap alarm palsu. Kandidat yang diuji tetap terkunci. Membutuhkan sampel baru untuk menguji perubahan itu. Memilih ambang hanya agar satu contoh ini lolos akan membiaskan hasil.

[Protokol Bitstamp](STAMP.md) · [Manifest](stamp.json) · [Kunci algoritma](stamp-lock.json) · [Kunci penilai](stamp-votes.json) · [Keputusan](stamp-decisions.csv) · [Metrik](stamp-metrics.csv)

## Apa yang berubah

- [Support Bounce](../../apps/api/focus3/recovery.py) kini memeriksa dasar yang sempat dilewati sumbu, asalkan seluruh penutupan berikutnya tetap bertahan. Syarat tambahan untuk sapuan dalam mencakup dasar utama, sumbu bawah panjang dan penutupan kembali di atas dasar. Pada 723 tanggal Coinbase yang dipakai untuk pengembangan, enam dari sembilan pantulan yang sebelumnya terlewat ditemukan kembali. Recall naik dari 23/32 menjadi 29/32 dengan satu FP. Hasil tersebut adalah uji regresi.
- [Bullish Retest](../../apps/api/focus3/pair.py) memperoleh pemeriksaan tambahan setelah uji Bitfinex. Mesin membedakan pendekatan dari sentuhan tepat di puncak. Pasangan lama yang masih terlihat pada grafik dan pasangan lokal yang memiliki puncak besar sebelumnya dapat diperiksa. Sentuhan pertama, bentuk sumbu dan pemulihan saat penutupan tetap diperlukan. Pada uji ulang pengembangan, perubahan ini mendeteksi ketiga retest Bitfinex yang terlewat. Tidak ada perubahan pada Resistance Rejection atau pada aplikasi produksi 3.1.5.

## Bitfinex sebelum penyesuaian retest

Dari 2.119 candle harian 25 Februari 2021–14 Desember 2026 diambil 240 grafik. Sebanyak 168 tanggal akhirnya beririsan dengan panel riset sebelumnya dari bursa lain. Pengujian membandingkan kandidat putaran ketiga dengan revisi support. Masing-masing dari 80 grafik acak, 80 dekat level support, dan 80 dekat zona retest dinilai untuk kedua pola.

| Pola | TP / FP / FN | Presisi | Recall | F1 | Acuan cocok |
|---|---|---:|---:|---:|---:|
| Support sebelumnya | 26 / 2 / 2 | 92,86% | 92,86% | 92,86% | 22/26 |
| Support revisi | 28 / 2 / 0 | 93,33% | 100% | 96,55% | 24/28 |
| Retest keduanya | 6 / 0 / 3 | 100% | 66,67% | 80% | 3/6 |

Dua pantulan tambahan pada 24 Februari 2022 dan 3 Desember 2026 cocok dengan penilai. Tiga sinyal support tambahan lain belum disepakati. Seluruh 65 label support dan 34 label retest yang meragukan dikeluarkan, termasuk 31 dari 61 deteksi support dan 8 dari 14 deteksi retest. Presisi support di kelompok acak hanya 75% dari delapan temuan tegas. Semua sembilan retest positif berasal dari kelompok yang sengaja dipilih dekat penembusan. Interval Wilson 95% recall support 87,9–100%, recall retest 35,4–87,9%.

Retest 125 memakai puncak di awal jendela, 153 sempat mendekati tanpa menyentuh harga puncak, dan 154 memiliki puncak lebih tinggi sebelum pasangan lokal. Ketiganya menjadi contoh pengembangan untuk revisi selanjutnya. Jangan menganggap skor uji ulang sebagai kelulusan.

## Dataset retest

[Semua label](retest-labels.csv) mencakup 2.166 grafik dengan 16 positif tegas dari 16 tanggal berbeda, 2.036 negatif tegas dan 114 tanpa konsensus. [Daftar positif](retest-positive.csv) memuat enam dari penelitian awal, sembilan Bitfinex dan satu Bitstamp. Kolom label memakai 1, 0 dan -1. Jangan memperlakukan -1 sebagai negatif. Kolom a dan b memuat keputusan dua penilai, marks memuat nomor candle dari 1 sampai 37. Kolom catatan dapat menjelaskan pola lain pada gambar yang sama.

Hubungkan kolom `venue_day` dengan `.local/focus3/retest-ohlc.csv` lalu urutkan `bar` dari 1 sampai 38. Ada 82.308 baris karena satu tanggal pasar bisa masuk ke beberapa jendela. Kolom sampel, label, acuan dan catatan hanya untuk evaluasi. Jangan memasukkannya sebagai fitur. Pisahkan jendela serta tanggal lintas bursa bila membentuk uji berikutnya. Data yang telah dipakai untuk pengembangan tidak lagi independen.

Kedua uji memeriksa keputusan per grafik terhadap pemrosesan kronologis dan mengubah 32 candle terakhir untuk memastikan keputusan sebelumnya tetap sama. Tidak ditemukan perbedaan pada 480 pemeriksaan Bitfinex dan 288 pemeriksaan Bitstamp.

## Reproduksi

Gunakan arsip pengembangan dan lingkungan Python di [panduan sebelumnya](README.md). Snapshot Bitstamp berada di direktori yang sama dengan snapshot Bitfinex. Snapshot Bitfinex disimpan di `.local/focus3/raw/bitfinex.json`. Pemeriksaan hash akan berhenti jika data berubah. Jangan mengganti manifest terkunci ketika menguji periode lain.

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m focus3.transfer
& $py -m focus3.crosscheck
& $py -m focus3.stamp
& $py -m focus3.crosscheck --stamp
& $py -m focus3.retest_data
& $py -m focus3.viewer
& $py -m pytest -q tests/test_transfer.py tests/test_focus3.py
Pop-Location
```

[Protokol](TRANSFER.md) · [Daftar grafik](transfer.json) · [Kunci kode dan data](transfer-lock.json) · [Kunci penilai](transfer-votes.json) · [Hasil rinci](transfer-decisions.csv) · [Metrik dan interval](transfer-metrics.csv)

Dashboard lokal `.local/focus3/BackSketch-Bitfinex.html` membandingkan putaran 3 dengan revisi saat ini. Dashboard `.local/focus3/BackSketch-Bitstamp.html` membandingkan kandidat sebelum dan sesudah revisi retest. Acuan yang cocok dalam toleransi satu candle untuk kedua penilai dicatat terpisah di `pivot_both`. Kolom `target` bernilai satu bila ketiga ambang titik sekaligus terpenuhi pada baris tersebut. Kelulusan dinilai pada seluruh sampel per pola, bukan pada subkelompok atau agregat mikro.
