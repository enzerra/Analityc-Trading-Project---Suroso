# Bullish Retest | Validasi bentuk SOL/USD

Pembaruan berikutnya ada di [Bullish Retest v2](RETEST-TIGHT.md). Hasil v1 di bawah tetap menjadi pembanding.

15 Desember 2026 · [Detektor](../../apps/api/focus3/retest_shape.py) · [Kode terkunci](retest-shape-lock.json) · [Audit 18 pola](shape-archive.csv) · [Uji ulang SOL](retest-shape-replay.csv)

**Status kandidat `retest-first-v1` masih menunggu bukti independen.** Mesin demo 3.1.5 tetap aktif. Perubahan hanya berlaku pada detektor eksperimental Bullish Retest. Untuk 17 pola lainnya, penilaian menggunakan 3.1.5 sebagai kontrol.

## Standar tiap pola

Pada grafik yang sama, jenis pola dan tanggal konfirmasinya harus cocok. TP berarti sinyal tepat, FP berarti sinyal keliru, dan FN berarti pola terlewat. Ketiganya dinilai hanya pada label tegas.

| Ukuran | Rumus | Minimum |
|---|---|---:|
| Presisi | TP / (TP + FP) | 85% |
| Recall | TP / (TP + FN) | 80% |
| F1 | 2 TP / (2 TP + FP + FN) | 82% |

Setiap pola harus memenuhi ketiga ambang sekaligus sebelum pembulatan, di satu panel dan satu versi. Tidak ada kompensasi dari pola lain. Penyebut nol tidak dihitung sebagai kelulusan. Ketidaksepakatan, jawaban ragu dan deteksi yang dikecualikan dilaporkan terpisah. Interval Wilson 95% untuk presisi dan recall membantu membaca ketidakpastian pada sampel kecil. [Backtest arah harga](RETEST-DIRECTION-RESULTS.md) memakai pengukuran lain dan tidak masuk skor di sini.

## Hasil yang sudah tersedia

| Data Bullish Retest | Versi | TP / FP / FN | Presisi | Recall | F1 |
|---|---|---:|---:|---:|---:|
| [SOL/USD Coinbase, uji tahap 1](../stage1/README.md), 58 keputusan tegas | 3.1.5 | 1 / 1 / 2 | 50,00% | 33,33% | 40,00% |
| [Konfirmasi lintas aset](../labels18/holdout315/README.md), grafik pilihan | 3.1.5 | 4 / 0 / 1 | 100% | 80,00% | 88,89% |
| Konfirmasi lintas aset, grafik acak | 3.1.5 | 0 / 0 / 0 | - | - | - |
| SOL/USD CoinGecko, uji ulang 327 negatif tegas | retest-first-v1 | 0 / 0 / 0 | - | - | - |

Pada 192 grafik pilihan lintas aset, delapan pola mencapai ketiga angka minimum. Pada 32 grafik acak, satu pola mencapai angka minimum dengan satu positif, tiga berada di bawah ambang dan 14 tidak memiliki positif. Panel lama dinilai AI. Hasil lintas aset tidak memvalidasi kandidat SOL yang baru. Pada panel SOL tahap 1, tidak satu pun dari lima pola yang diuji memenuhi ketiga ambang untuk 3.1.5.

### Rincian 3.1.5 pada grafik pilihan lintas aset

| Pola | Presisi | Recall | F1 | Ketiga angka tercapai |
|---|---:|---:|---:|:---:|
| Double Bottom | 100% | 71,43% | 83,33% | Tidak |
| Double Top | 100% | 100% | 100% | Ya |
| Inverse Head & Shoulders | 66,67% | 50,00% | 57,14% | Tidak |
| Head & Shoulders | - | 0% | 0% | Tidak |
| Support Bounce | 66,67% | 100% | 80,00% | Tidak |
| Resistance Rejection | 87,50% | 77,78% | 82,35% | Tidak |
| Resistance Breakout | 100% | 85,71% | 92,31% | Ya |
| Support Breakdown | 87,50% | 100% | 93,33% | Ya |
| Bullish Retest | 100% | 80,00% | 88,89% | Ya |
| Bearish Retest | 100% | 66,67% | 80,00% | Tidak |
| Ascending Triangle | 77,78% | 70,00% | 73,68% | Tidak |
| Descending Triangle | 100% | 75,00% | 85,71% | Tidak |
| Triple Bottom | 100% | 50,00% | 66,67% | Tidak |
| Triple Top | 100% | 71,43% | 83,33% | Tidak |
| Bullish Engulfing | 100% | 100% | 100% | Ya |
| Bearish Engulfing | 100% | 100% | 100% | Ya |
| Bullish Pin Bar | 100% | 100% | 100% | Ya |
| Bearish Pin Bar | 100% | 100% | 100% | Ya |

## Perubahan pada bentuk Bullish Retest

Kandidat menggunakan pasangan puncak dan breakout dari `retest-eve`. Batas atas ditetapkan dari harga kedua puncak, volatilitas sebelum penembusan, dan harga tutup breakout. Batas yang sama berlaku untuk sentuhan awal dan penutupan hari D. Sentuhan sebelumnya menghabiskan kesempatan tersebut. Penutupan di dalam atau tepat pada batas zona tidak mengonfirmasi pola. Sesudah breakout yang kuat, pendekatan dekat hanya diterima jika sumbu bawah dan pemulihan harga cukup besar.

| Pemeriksaan pada 2.365 jendela harian CoinGecko, masing-masing 38 candle | retest-eve | retest-first-v1 |
|---|---:|---:|
| Sinyal | 28 | 25 |
| Tanggal breakout dengan lebih dari satu sinyal | 2 | 0 |
| Penutupan sinyal di dalam atau di bawah zona yang dilaporkan | 2 | 0 |

Riwayat 10 April 2020 sampai 14 Desember 2026 memuat satu celah. Jendela yang melintasinya dikeluarkan. Dua penembusan dengan sinyal ganda terjadi pada 30 Januari 2021 dan 8 Mei 2026. Berkurangnya duplikasi belum membuktikan kenaikan presisi atau recall.

Dari [arsip Bullish Retest](retest-expanded-labels.csv), 344 grafik CoinGecko cocok sampai ke hash OHLC [manifest](replication.json). Ada 327 negatif tegas dan 17 tanpa konsensus. Empat sinyal baru pada subset ini semuanya tanpa konsensus. Dilarang menganggap keempatnya benar atau salah. Label dari bursa lain tidak dipindahkan ke grafik CoinGecko. Seluruh contoh lama, termasuk yang mengarahkan perbaikan, hanya untuk diagnosis.

## Penilaian buta prospektif

Dari root, jalankan `.\backsketch.ps1 retest-live` untuk memperbarui cache. Jalankan `.\backsketch.ps1 retest-shape` untuk membuat formulir, memverifikasi hasil serta menghitung ulang laporan tanpa jaringan. Pemeriksaan bentuk memakai OHLC CoinGecko harian. Protokol Coinbase lama dan hasilnya tetap terpisah.

1. Setiap tanggal baru yang memiliki 38 candle berturut-turut dan sudah tutup mendapat formulir dalam `.local/retest-sol/shape/review/YYYY-MM-DD/`. Keputusan, sidik jari grafik dan versi kode dibekukan. Tanggal dipilih tanpa melihat sinyal. Simpan file prediksi di sisi analis.
2. Dua penilai manusia yang bekerja sendiri-sendiri masing-masing menerima hanya `A.html` atau `B.html`. Grafik menyembunyikan tanggal, hasil mesin dan seluruh harga setelah D. Jawab semua 18 pola. Untuk retest yang valid, tandai dua pivot dan satu breakout pada candle 31 sampai 37.
3. Simpan `jawaban-A.json` dan `jawaban-B.json` di folder tanggal yang tepat lalu ulangi `retest-shape`. Jawaban dari masing-masing penilai dikunci. Pemeriksaan identitas A/B dan hash tidak dapat menjamin sendiri bahwa penilai betul-betul independen.
4. Baca `.local/retest-sol/shape/prospective.csv`. Kolom `thresholds` hanya menilai angka. Gunakan `independent_result` pada panel `fresh` untuk keputusan per pola. Hasil tertunda jika ada tanggal yang belum dinilai atau data kosong. `no_positives` tidak lulus. Hasil tidak mengubah aplikasi otomatis.

Tanggal akhir baru pertama 15 Desember 2026 UTC tutup pada 16 Desember pukul 07.00 WIB. Jendela awal masih memuat sebagian riwayat pengembangan dan masuk `context_overlap`. Jendela pertama dengan seluruh 38 candle baru berakhir 21 Januari 2027 UTC dan tutup pada 22 Januari pukul 07.00 WIB. Jendela berurutan dalam panel baru tetap dapat saling tumpang tindih. Bekukan aturan selama evaluasi dan gunakan panel baru untuk setiap penyetelan selanjutnya.
