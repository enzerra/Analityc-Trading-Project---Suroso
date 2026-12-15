# Uji internal Support Bounce dan Resistance Rejection

[Hasil lanjutan](SHADOW-ZONES-RESULTS.md) memuat dua revisi dan pengujian pada 104 tanggal tambahan.

Kandidat Support Bounce memakai revisi pemulihan `focus3.recovery`. Kandidat Resistance Rejection memakai aturan yang dikunci di putaran ketiga, yang diteruskan oleh modul yang sama. Pembanding memanggil mesin 3.1.5 dengan preset DTW dan ambang 85 yang digunakan untuk reproduksi lama. Kedua mesin membaca 38 candle identik dan hanya keluaran pada penutupan D yang dibandingkan. Hash implementasi dan manifest harga disimpan di [berkas kunci](shadow-zones-lock.json).

Panel historis berisi 118 tanggal SOL/USD harian dari Bitfinex dan Kraken. Grafiknya pernah dipakai untuk penilaian Bullish Retest; penilaian untuk dua pola ini dilakukan terpisah. Beberapa jendela harga beririsan sehingga 118 tanggal tidak bisa dianggap sebagai 118 kejadian pasar yang independen secara statistik. Dua penilai AI melihat setiap grafik anonim secara terpisah, dengan akses pada OHLC anonim bila dibutuhkan. Kategori positif, negatif, dan ragu dicatat untuk masing-masing pola. Hanya Y/Y dan N/N ikut skor. Kesepakatan bentuk, kecocokan titik acuan, jumlah sinyal yang tidak dinilai, serta interval disimpan terpisah.

Pemeriksaan Coinbase memakai candle terakhir yang sudah ditutup. Tanggal 14 Desember 2026 adalah pemeriksaan operasional pada hari historis yang sudah tersedia. Hasilnya tidak digabungkan ke panel historis untuk memutuskan kelulusan. Pasokan candle baru dapat dibandingkan dengan menentukan tanggal setelah penutupan UTC.

Jalankan perintah lokal dari `apps/api`. Tidak ada koneksi dari alat ini ke API aplikasi, dashboard publik atau jalur notifikasi. Keluaran dan suara penilai berada di direktori yang diabaikan Git `.local/focus3/shadow-labels`.

## Hasil keseluruhan panel

Kedua penilai menyelesaikan seluruh 118 grafik. Pada Support Bounce, 107 keputusan memiliki konsensus tegas, dengan tiga contoh positif. Pada Resistance Rejection, 114 memiliki konsensus tegas, juga dengan tiga contoh positif. Hasil pemeriksaan Coinbase atas tanggal 14 Desember terpisah, dengan konsensus tegas untuk kedua pola.

| Pola dan mesin | TP | FP | FN | Presisi | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Support Bounce 3.1.5 | 0 | 7 | 3 | 0% | 0% | 0% |
| Support Bounce kandidat | 1 | 4 | 2 | 20% | 33,33% | 25% |
| Resistance Rejection 3.1.5 | 1 | 4 | 2 | 20% | 33,33% | 25% |
| Resistance Rejection kandidat | 3 | 1 | 0 | 75% | 100% | 85,71% |

Target presisi 85%, recall 80% dan F1 82% harus tercapai bersamaan pada pola yang sama. Kedua kandidat belum melewati semua ambang di panel ini. Empat sinyal kandidat Support Bounce berada pada grafik tanpa kesepakatan dan dikeluarkan dari skor. Tidak ada sinyal kandidat Resistance Rejection yang dikeluarkan. Dengan tiga contoh positif per pola, hasil panel ini masih sensitif terhadap satu keputusan penilai.

## Perintah uji

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m focus3.shadow_zones live
& $py -m focus3.shadow_zones score-live --day 2026-12-14
& $py -m focus3.shadow_zones score-history
```

Untuk panel historis, letakkan `A.tsv` dan `B.tsv` di direktori privat tersebut. Untuk pemeriksaan Coinbase, letakkan kedua file di subdirektori tanggal D. Header suara memakai tab literal untuk `id`, `s`, `r` dan `note`. Jalankan penilaian setelah kedua suara lengkap. Keputusan per grafik dan metrik disimpan pada folder yang sama. Bullish Retest menggunakan [jalur prospektif tersendiri](RETEST-FORWARD.md).
