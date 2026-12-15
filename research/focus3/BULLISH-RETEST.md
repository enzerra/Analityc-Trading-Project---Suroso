# Bullish Retest · Hasil perbaikan

[Audit tanggal dan uji prospektif](RETEST-FORWARD.md) memuat alur untuk menilai candle baru dengan kandidat yang sama.

Target bersama adalah presisi 85%, recall 80%, dan F1 82%. Cakupan evaluasi adalah pola yang sudah terbentuk saat candle harian SOL/USD ditutup.

## Toleransi puncak

[Revisi toleransi](../../apps/api/focus3/retest_width.py) menambah jalur untuk dua titik balik yang berbeda sampai 0,65 kali volatilitas, sebelumnya 0,48. Kedua puncak harus terbentuk jelas. Salah satu harus bertahan setidaknya tiga candle di tiap sisi. Penutupan penembusan, sentuhan pertama, kedalaman uji balik dan pemulihan saat D ditutup tetap diperiksa. Dalam pengembangan, revisi menemukan kembali retest Bitstamp 11 Desember 2023 yang sebelumnya terlewat.

[Uji terkunci](retest-unseen-metrics.csv) mencakup 118 tanggal akhir unik dari 18 Juni 2021 sampai 14 Juni 2026, terdiri atas 65 grafik Bitfinex dan 53 Kraken. Seluruh tanggal akhir berbeda dari yang sudah dipakai panel proyek. Kedua penilai setuju pada semua grafik, termasuk satu positif. Baik kandidat 0,65 maupun versi sebelumnya melewatkannya dan tidak memberi alarm palsu. Presisi tidak terdefinisi, recall 0%, F1 0%. Sebagian jendela harga beririsan dengan histori pengembangan dan keduanya dinilai oleh AI. Tidak tersedia estimasi kuat dengan hanya satu positif.

## Penolakan tepat sebelum breakout

Di grafik Kraken 024, puncak 32 dan 36 memiliki lembah yang jelas. Hari 36 ditutup jauh di bawah high-nya, disusul penutupan di atas kedua puncak pada hari 37. Hari 38 menyentuh zona pertama kalinya dan ditutup kembali di atas. Kandidat awal menuntut candle di kanan puncak kedua sebelum breakout, sehingga tidak membaca puncak 36.

[Revisi kedua](../../apps/api/focus3/retest_eve.py) menerima penolakan pada puncak kedua yang telah terlihat dari sumbu dan penutupannya. Puncak pertama tetap diperiksa sebagai titik balik terkonfirmasi. Pada [uji ulang 118 grafik](retest-unseen-replay-metrics.csv) versi ini menemukan satu positif dari satu, dengan acuan tepat dan tanpa deteksi palsu. Hasil itu adalah pemeriksaan regresi karena grafik 024 memicu perubahan tersebut. Pada 2.166 grafik lama dengan label yang sudah dibuka, kandidat ini memiliki 15 TP, 1 FP dan 1 FN. Satu sinyal juga bertambah pada status tanpa konsensus. Kedua pemeriksaan ulang bersifat diagnostik.

## Pengayaan dan ekspor dataset

Dua penilai meninjau 96 grafik tambahan, terdiri atas 87 grafik Kraken dan 9 Gemini. Tanggal akhirnya berbeda dari 118 grafik uji. Sebagian sudah pernah ditinjau di bursa lain. [Hasil pengayaan](retest-enrichment-metrics.csv) mencakup 92 negatif tegas, satu positif tegas dan tiga belum sepakat. Kedua versi mendeteksi satu positif yang disepakati, tanpa FP atau FN yang dapat dinilai. Dua dari tiga deteksi tidak memiliki konsensus, sehingga angka presisi, recall dan F1 sebesar 100% berasal dari satu deteksi yang dapat dinilai. Interval Wilson 95% untuk presisi dan recall sekitar 20,7–100%. Hasil ini belum membuktikan bahwa ketiga target tercapai pada data independen.

[Dataset label lengkap](retest-expanded-labels.csv) memuat 2.380 grafik, yaitu 18 positif dari 18 tanggal berbeda, 2.245 negatif dan 117 belum sepakat. [Daftar positif](retest-expanded-positive.csv) mencakup dua tambahan dari Kraken. Gunakan kolom `venue_day` untuk menghubungkan label dengan `.local/focus3/retest-expanded-ohlc.csv`. Semua jendela berisi tepat 38 candle. Tanggal dalam histori bisa beririsan lintas bursa. Kolom penilai, catatan, acuan dan label hanya untuk evaluasi. Dataset juga menyediakan label ambigu dengan nilai -1.

[Protokol utama](RETEST-WIDTH.md) · [Protokol revisi](RETEST-EVE.md) · [Keputusan uji](retest-unseen-decisions.csv) · [Keputusan pengayaan](retest-enrichment-decisions.csv)

## Reproduksi

Jalankan dengan lingkungan Python proyek dari folder `apps/api`. Paket disegel bersama snapshot harga. Perbandingan dilakukan terhadap pemrosesan kronologis. Penggantian 32 candle terakhir tidak mengubah keputusan pada prefix.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m focus3.retest_panel
& $py -m focus3.retest_enrichment
& $py -m focus3.retest_check test
& $py -m focus3.retest_check replay
& $py -m focus3.retest_check development
& $py -m focus3.retest_check export
& $py -m pytest -q tests/test_retest_width.py
```

Aplikasi produksi belum menerima kandidat ini. Uji berikutnya membutuhkan tanggal penilaian baru agar perbaikan yang dipicu oleh grafik Kraken 024 mendapat pengujian prospektif.
