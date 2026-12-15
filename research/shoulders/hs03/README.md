# HS-03 · Deteksi Head & Shoulders di pasar asli

**Keputusan 15 Desember 2026 — Pertahankan HS-02 sebagai pembanding riset. HS-03 belum layak menggantikannya.** Di dua panel di luar kalibrasi, HS-03 memangkas 8 alarm keliru tetapi kehilangan 4 deteksi benar HS-02 dan menemukan 1 kasus Inverse tambahan. F1 turun sekitar 0,65 poin persentase pada tiap pola. Hasil SOL sendiri tidak mengalami perbaikan pada tanggal berlabel. Tidak ada perubahan metode aktif 3.1.5.

## 1. Hasil utama

Panel utama berisi 184 grafik Coinbase USD 1D yang berbeda dari 97 aset. Tanggal akhir berkisar 9 Juli 2024 sampai 19 November 2026. Angka ini menggabungkan **v2 test + 314** sesuai [protokol](PROTOCOL.md). Untuk setiap grafik, ketiga mesin menerima 38 candle yang sama dan dinilai pada D yang sama. Per jenis, 173 dan 174 keputusan memiliki label tegas. Label ragu dikeluarkan, masing-masing 11 dan 10.

| Pola | Model | TP | FP | FN | TN | Presisi | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| HS | 3.1.5 | 6 | 5 | 7 | 155 | 54,55% | 46,15% | 50,00% |
| HS | HS-02 | 9 | 6 | 4 | 154 | 60,00% | 69,23% | **64,29%** |
| HS | HS-03 | 7 | 2 | 6 | 158 | **77,78%** | 53,85% | 63,64% |
| Inverse | 3.1.5 | 3 | 4 | 13 | 154 | 42,86% | 18,75% | 26,09% |
| Inverse | HS-02 | 6 | 11 | 10 | 147 | 35,29% | 37,50% | **36,36%** |
| Inverse | HS-03 | 5 | 7 | 11 | 151 | 41,67% | 31,25% | 35,71% |

**Target pengguna 85/80/82** mensyaratkan ketiganya terpenuhi bersamaan untuk setiap jenis pada pasar independen. Kedua jenis gagal secara angka. Pada jumlah positif panel ini, HS memerlukan sedikitnya 11 dari 13 TP dan Inverse 13 dari 16 TP untuk memenuhi recall. Dengan tepat 11 atau 13 TP, presisi 85% membolehkan maksimal 1 atau 2 FP masing-masing. Hitungan ini hanya menjelaskan jarak ke target pada sampel yang ada.

**Batas bukti.** Semua 13 HS dan 16 Inverse positif berasal dari sampel challenge yang diperkaya bentuk tertentu. Dari 80 grafik acak per tipe, tidak ada positif berlabel dan HS-03 tidak memicu sinyal. Recall kelompok acak tidak terdefinisi. Presisi gabungan tidak dapat diterapkan langsung pada pasar sehari-hari. Deteksi HS-03 pada 3 HS dan 2 Inverse yang berlabel ragu tidak diberi kredit maupun penalti. Panel memakai penilaian pilot AI terdahulu. Angka agregatnya sudah pernah tersedia dalam proyek. Panel-panel ini ditahan dari kalibrasi HS-03, tetapi **belum memenuhi validasi pasar independen**.

### Seberapa pasti perbedaannya?

| Pola HS-03 | Wilson 95% presisi | Wilson 95% recall | Perubahan F1 vs HS-02, poin persentase | Interval bootstrap 95% |
|---|---:|---:|---:|---:|
| HS | 45,3–93,7% | 29,1–76,8% | −0,65 | −22,42 sampai +18,71 |
| Inverse | 19,3–68,0% | 14,2–55,6% | −0,65 | −21,57 sampai +17,58 |

Kedua interval selisih F1 mencakup nol. Selisih kecil di sampel ini belum cukup untuk menyimpulkan salah satu profil lebih baik secara umum. Analisis tambahan setelah penguncian menggunakan [bootstrap berpasangan](paired.csv) 5.000 kali per aset dengan seed 31503. Seluruh grafik satu aset bergerak bersama, masing-masing 96 dan 95 aset dengan label tegas. Interval bersifat deskriptif dan belum memperhitungkan korelasi lintas aset pada tanggal yang sama.

## 2. Perbandingan per panel

Setiap sel menyatakan **presisi / recall / F1** dalam persen. Tanda — berarti penyebut presisi nol. Lihat [metrik lengkap](metrics.csv) untuk jumlah kejadian, interval dan kelompok sampel.

| Panel | Pola | 3.1.5 | HS-02 | HS-03 |
|---|---|---:|---:|---:|
| v2 dev, kalibrasi | HS | 100 / 58,3 / 73,7 | 71,4 / 41,7 / 52,6 | 100 / 66,7 / 80 |
| v2 dev, kalibrasi | Inverse | 100 / 66,7 / 80 | 85,7 / 66,7 / 75 | 100 / 66,7 / 80 |
| v2 test | HS | 40 / 28,6 / 33,3 | 62,5 / 71,4 / 66,7 | 75 / 42,9 / 54,5 |
| v2 test | Inverse | — / 0 / 0 | 50 / 40 / 44,4 | 75 / 30 / 42,9 |
| 314 | HS | 66,7 / 66,7 / 66,7 | 57,1 / 66,7 / 61,5 | 80 / 66,7 / 72,7 |
| 314 | Inverse | 42,9 / 50 / 46,2 | 22,2 / 33,3 / 26,7 | 25 / 33,3 / 28,6 |
| 315, regresi | HS | — / 0 / 0 | 100 / 50 / 66,7 | 100 / 50 / 66,7 |
| 315, regresi | Inverse | 66,7 / 50 / 57,1 | 60 / 75 / 66,7 | 75 / 75 / 75 |
| SOL T35, regresi | HS | — / 0 / 0 | 100 / 100 / 100 | 100 / 100 / 100 |
| SOL T35, regresi | Inverse | — / 0 / 0 | 100 / 50 / 66,7 | 100 / 50 / 66,7 |

Pada panel 315 yang sudah pernah dilihat, HS-03 mempertahankan 3 dari 4 Inverse dan mengurangi FP dari 2 ke 1. Pada 314, 6 dari 7 FP Inverse panel utama terjadi di sana. Jadi perbaikan 315 tidak konsisten di kelompok aset lain.

### SOL/USD 1D, CoinGecko 2022–2025

Label T35 hanya mencakup 8 hari untuk HS dan 9 untuk Inverse. Kedua profil HS menemukan HS pada 19 April 2023 dan 7 Maret 2025 serta Inverse pada 2 Maret 2025. Keduanya melewatkan Inverse pada 29 Agustus 2023. 3.1.5 melewatkan keempat tanggal. Seluruh metode menghasilkan 0 FP pada 6 negatif HS dan 7 negatif Inverse.

Pada contoh 29 Agustus, salah satu susunan lima pivot yang masuk akal memiliki beda dua titik leher sekitar 63,6% tinggi pola, melampaui batas mutlak 45%. Close bahu kanan juga sudah melewati proyeksi leher sekitar 0,18% tinggi pola. Menandainya di D akan melanggar aturan penembusan pertama untuk susunan itu. Pivot ini adalah perkiraan untuk diagnosis dan belum dianotasi manusia.

HS-03 masih menghasilkan 1 HS dan 6 Inverse pada tanggal T35 tanpa label, dibanding 13 dan 15 untuk HS-02. Perubahan ini tidak membuktikan berkurangnya FP. Bahkan pada 2 dari 2, batas bawah Wilson 95% hanya 34,2%. [Perbandingan penyedia](crosscheck.csv) pada rangkaian kontinu menunjukkan hanya 1 dari 3 tanggal HS gabungan CoinGecko dan Coinbase muncul di keduanya. Untuk Inverse, 6 dari 8 tanggal muncul di keduanya. Kesamaan tanggal tidak memvalidasi pola.


## 3. Perubahan HS-03 dan penyebab kegagalan

[Detector HS-03](../../../apps/api/shoulders/hs03/detector.py) adalah profil Python terpisah. Input hanya close harian yang sudah ditutup sampai D. Untuk Inverse, tanda close dibalik. Tiga puncak a, c, e membentuk bahu kiri, kepala, bahu kanan. Dua lembah b dan f membentuk garis leher. Tinggi H adalah selisih kepala dan lembah yang lebih rendah.

- **Kualitas sebelum penguncian.** Tren dibandingkan terhadap median lima hari sebelum a serta tiga hari pertama dari rentang itu. Bahu sangat dangkal memerlukan simetri lebih ketat. Saring penembusan yang sangat besar jika tren masuk lemah. Bahu tidak boleh bertukar posisi dengan kepala.
- **Riak dan geometri.** Batas hasil kalibrasi untuk beda bahu, beda kedua lembah dan riak masing-masing 0,20 H. Leher dapat mencapai 0,45 H hanya ketika tren masuk ≥1 H dan depth minimum ≥0,20. Riak juga dibatasi 60% dari ruasnya. Detail kondisi tetap ada pada fungsi `shapes`. Angka ini hipotesis tim.
- **Konfirmasi.** Tunggu maksimum 1,5 kali jarak kepala ke bahu kanan untuk penembusan. Harus terjadi penembusan pertama setelah bahu kanan pada D. Sentuhan saja tidak cukup. Pilih kandidat terbaik pada D dari kepala yang belum terkunci. Bila kualitas sama, gunakan urutan tanggal pivot. Sinyal lama tetap utuh. Gap memulai ulang pencarian. Tidak ada template yang dibandingkan dengan dirinya sendiri.
- **Kalibrasi.** Gunakan [16 konfigurasi](grid.csv) bersama untuk dua pola pada 88 grafik v2 dev, 44 aset, sebelum 1 Juni 2024. Prioritaskan rasio metrik terlemah terhadap target. [Konfigurasi nomor 1](profile.json) terpilih lagi pada 34 dari 44 percobaan [mengeluarkan satu aset](stability.csv). Pembagian ini menguji sensitivitas pemilihan saja. Tidak ada kalibrasi berdasarkan arah atau replay pembanding.

### Apa yang berubah dari HS-02?

| Kasus berlabel positif | Hasil HS-03 | Pengamatan pada pivot yang memicu salah satu model |
|---|---|---|
| BCH, 8 Sep 2025, HS | Hilang | Tilt 43,1% H dan depth 14,2%, terlalu dangkal untuk pengecualian leher miring. |
| AAVE, 3 Nov 2025, HS | Hilang | Riak 21,4% H, di atas batas 20%. |
| OP, 9 Des 2025, Inverse | Hilang | Riak 23,9% H. |
| ZEN, 9 Agu 2026, Inverse | Hilang | Beda bahu 29,6% H dan riak 33,2% H. |
| FET, 29 Jun 2025, Inverse | Ditemukan | Rasio durasi 1,33. Jeda yang lebih panjang masih memenuhi batas baru 1,5. |

Dari [diagnosis per kasus](diagnosis.csv), 12 dari 17 FN gagal menghasilkan kandidat awal dan 5 sisanya tersaring oleh profil. Tidak ada FN yang hanya disebabkan deduplikasi kepala di panel utama. Pada 12 kasus pertama, 8 tidak punya susunan pivot dengan penembusan pertama tepat di D, 1 memiliki arah langkah terakhir yang tidak sesuai, 3 memiliki susunan dengan penembusan pertama tetapi gagal pada syarat bentuk atau konfirmasi lain. Ini diagnosis aturan mesin, belum membuktikan kesalahan label. Kolom `closest_prior_days` memeriksa tipe sama pada hari sebelumnya, tanpa menganggapnya kepala yang sama. Detail pivot menjelaskan kandidat masing-masing model. Satu kandidat bisa melanggar beberapa syarat.

**Regresi sintetis.** Pada stress lama dengan 400 kasus per tipe, F1 HS-03 mencapai 92,18% HS dan 90,71% Inverse, di bawah HS-02 sebesar 97,44% dan 98,73%. Pada stress tambahan 320 kasus per tipe, F1 turun dari 93,02% ke 71,43% untuk HS dan dari 93,42% ke 75,38% untuk Inverse. HS-03 hanya menemukan 1/40 HS dan 4/40 Inverse pada bahu tidak seimbang (`uneven`). Batas asimetri 0,20 berisiko membuang variasi yang sebenarnya diterima rubrik. Data buatan ini hanya untuk diagnosis.

**Implikasi.** Jangan melonggarkan semua ambang berdasarkan lima contoh tersebut. Penelitian berikutnya perlu membedakan bentuk dengan kemiringan atau riak wajar dari penembusan prematur, terutama untuk Inverse. Kaji ulang letak lima pivot dan tanggal penembusan memakai anotasi buta pada panel pengembangan. Hasil di sini sudah terpapar dan harus dikeluarkan dari uji independen berikutnya.

## 4. Arah dan kecepatan

[Backtest arah](direction.csv) dilakukan sesudah deteksi. Harga acuan close D, target D + 7/14/30 hari kalender. Arah benar berarti turun untuk HS atau naik untuk Inverse. Nilai tetap dihitung sebagai gagal arah. Target yang tidak tersedia dikeluarkan dari penyebut dan ditandai unresolved. Ini pengukuran arah historis sederhana, tanpa biaya atau simulasi eksekusi. [Daftar sinyal](events.csv) mencatat waktu ketersediaan data, lima pivot, return dan outcome.

| SOL/USD kontinu | Jenis | 7 hari | 14 hari | 30 hari |
|---|---|---:|---:|---:|
| 3.1.5 | HS | 0/1 | 0/1 | 1/1 |
| HS-02 | HS | 8/16 | 9/16 | 7/15 |
| HS-03 | HS | 3/3 | 3/3 | 3/3 |
| Semua hari layak | Turun | 745/1.432 | 733/1.425 | 717/1.409 |
| 3.1.5 | Inverse | 1/2 | 0/2 | 1/2 |
| HS-02 | Inverse | 6/16 | 8/16 | 10/16 |
| HS-03 | Inverse | 3/7 | 3/7 | 4/7 |
| Semua hari layak | Naik | 687/1.432 | 691/1.425 | 692/1.409 |

Tiga HS yang arahnya benar pada tiap horizon adalah tiga kejadian yang sama. Wilson 95% untuk 3/3 masih 43,9–100%. Inverse 3/7 setara 42,9% dan 4/7 setara 57,1%. Ada satu target HS-02 belum tersedia pada 30 hari. Tidak ada konflik atau return tepat nol di sinyal ketiga metode. Baseline arah memakai minimal 11 candle berurutan sampai D dan target tersedia. Periode dapat beririsan. Pengenalan T35 mengikuti pemisahan lama 2022–2024 dan 2025. Arah memakai seluruh deret kontinu dengan reset pada gap, sehingga jumlah sinyal bisa berbeda.

| [Waktu lokal](timing.csv), 1.460 candle SOL, dua tipe | Median | p95 |
|---|---:|---:|
| 3.1.5 | 525,0 ms | 1.981,5 ms |
| HS-02 | 140,3 ms | 572,3 ms |
| HS-03 | 63,2 ms | 212,9 ms |

Satu pemanasan kemudian 20 pengukuran bergiliran per model. Pengukuran meliputi pemanggilan detector lokal dan konversi input yang diperlukan, tanpa jaringan, pembacaan berkas dan evaluasi arah. Angka dapat berubah sesuai beban mesin. Tidak terjadi perubahan sinyal pada pemeriksaan prefix serta perubahan hingga 38 close sesudah konfirmasi untuk seluruh 10 sinyal HS-03 CoinGecko dan 8 sinyal Coinbase. Ini batas cakupan uji look-ahead.


## 5. Jejak audit dan reproduksi

- [Protokol](PROTOCOL.md), [segel HS-03](profile.sha256), [profil lengkap](profile.json), [bukti replay](proof.json), [keputusan per kasus](decisions.csv), [diagnosis](diagnosis.csv), [kode](../../../apps/api/shoulders/hs03/). Commit acuan `d28642e9d52a44452541b74b427946b3e9e2af27` dengan perubahan lokal dan berkas belum terlacak. Python 3.12.10, NumPy 2.5.5, dependensi sesuai `apps/api/uv.lock`. Parameter, kode detector serta sumber data tercatat dengan SHA-256. Tidak mengubah arsip patokan.
- Pemulihan memakai [Coinbase Exchange candles](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles) melalui pembaca proyek. 11 seri dasar, 67 seri tambahan dan 56 seri untuk 314. Percobaan pertama memakai SOL harian langsung gagal mencocokkan batch. Hasil itu dikeluarkan. Sesuai pembentuk v4, agregasi SOL diulang dari 24 jam berurutan. Semua seri dan paket sekarang cocok dengan hash. Sebanyak 336 + 576 + 336 grafik dipulihkan, hanya 88 dev + 88 v2 test + 96 panel 314 yang mendapat pertanyaan HS. Sebanyak 64 grafik relevan dari arsip 315 lokal ditambahkan terpisah. Setiap grafik ditanya untuk kedua tipe. Seluruh jendela lintas aset diperiksa agar tidak memakai ulang candle aset yang sama. T35 dan seri kontinu lainnya terpisah dari hitungan utama.
- Tanggal akhir sumber Coinbase 30 November 2026 UTC. Seed sampling 180314, 180315 dan 314018, arsip lokal 315 memakai label lama. T35 berakhir pada penutupan 31 Desember 2025 yang tersedia 1 Januari 2026 UTC. Gap 23 Mei 2022 tidak diisi. Seed stress 151209 dan 151231. [Rubrik bentuk](../../labels18/PROTOCOL.md) dan [angka pembanding publik](../../recognition316/metrics.csv) berasal dari proyek.
- Fixture riak pertama memuat penembusan sah lebih awal. Fixture diperbaiki untuk mengisolasi riak bahu kanan. Penyesuaian sintaks oleh Ruff pada kalibrator sebelum replay tidak mengubah hash grid, detector, konfigurasi, data dev dan stabilitas. Setelah penguncian tidak ada pemilihan ulang. Total 1.608 baris acuan lama untuk 315, T35 serta dua stress cocok dalam pemeriksaan regresi. Matriks kesalahan 3.1.5 juga cocok untuk v2, 314, 315 dan T35. Uji final tetap tertutup.
- Pemeriksaan mencakup suffix, gap, cutoff, tie, pencerminan, duplikasi, keutuhan arsip, pemisahan sampel, metrik, diagnosis dan arah. Sebanyak 57 tes lulus. Ruff check dan format lulus untuk 10 berkas Python. Dua uji forensik T41 dilewati karena snapshot privat riwayat SOL lama tidak tersedia. Tidak ada angka baru untuk T40 atau T41.

Perintah dari `apps/api` dalam virtual environment proyek dengan Git di PATH. Jalankan `python -m shoulders.hs03.restore` hanya bila perlu memulihkan cache Coinbase. Replay tetap membutuhkan arsip privat T35, 315 serta Coinbase SOL pembanding yang terverifikasi. `calibrate` memeriksa segel yang sudah ada. Perintah benchmark menulis ulang keluaran HS-03 termasuk waktu mesin, dan perintah diagnosis memperbarui dua tabel analisis tambahan.

```powershell
python -m shoulders.hs03.calibrate
python -m shoulders.hs03.benchmark
python -m shoulders.hs03.diagnose
python -m pytest -q shoulders tests/test_t41_forensics.py tests/test_recognition316.py -rs
ruff check shoulders/hs03
ruff format --check shoulders/hs03
```

## 6. Yang masih dibutuhkan untuk validasi independen

Siapkan blok SOL/USD spot harian baru dengan periode tetap yang belum digunakan, seluruh konteks 38 hari berada di dalam blok, dan OHLC tertutup beserta waktu UTC, sumber serta checksum. Sertakan semua D yang memenuhi syarat termasuk hari tanpa sinyal. Gunakan [panduan penilaian](../review/README.md) dengan [profil terkunci HS-03](profile.json) untuk studi ini. Dua orang menilai masing-masing grafik secara terpisah tanpa prediksi atau candle setelah D. Isi [penilai A](../review/penilai-A.csv) dan [penilai B](../review/penilai-B.csv) untuk kedua tipe, termasuk lima posisi pivot untuk setiap positif. Pisahkan [prediksi](../review/prediksi.csv) dari label. Kunci jumlah observasi dan aturan konflik sebelum uji. Belum ada paket penilaian manusia baru. Hasil saat ini tidak dapat memberi status lulus independen.
