# Head & Shoulders · Perbandingan HS-01 dan HS-02

**Keputusan 15 Desember 2026 — pertahankan preset 3.1.5.** HS-02 layak dilanjutkan sebagai kandidat penelitian. Kedua pola masih **belum lulus** uji pasar independen. Sampel SOL lama memiliki dua contoh positif per jenis. Hasil sebelumnya sudah diketahui dan memengaruhi rancangan HS-02. Label pasar independen belum tersedia.

| Pola di SOL/USD 1D | 3.1.5 | recognition316 | HS-01 | HS-02 |
|---|---:|---:|---:|---:|
| Head & Shoulders terdeteksi dari dua contoh positif | 0 | 0 | 0 | **2** |
| Inverse Head & Shoulders terdeteksi dari dua contoh positif | 0 | 2 | 0 | **1** |
| Alarm keliru pada 6 negatif HS / 7 negatif Inverse | 0 / 0 | 0 / 3 | 0 / 0 | **0 / 0** |

Sumber hasil mencakup [metrik setiap profil](metrics02.csv), [keputusan tiap kasus](decisions02.csv), [pemeriksaan antarpenyedia](crosscheck.csv) dan [backtest arah](direction02.csv). Angka ambang mengikuti permintaan pengguna serta [protokol tim](../stage1/PROTOCOL.md). Atribusi sebagai standar resmi Solana belum terverifikasi.

## 1. Cara membaca kelulusan

Tiap jenis memerlukan precision ≥85%, recall ≥80% dan F1 ≥82% sekaligus pada data pasar independen. Tanggal konfirmasi dan jenis harus tepat. Tidak ada rata-rata antarjenis untuk menentukan kelulusan. Nilai kosong berarti penyebut nol. Kolom `meets` di CSV hanya membandingkan angka dengan ambang. Status independensi dicatat terpisah sebagai `false` dalam [bukti evaluasi](proof02.json).

### Panel T35 · SOL/USD CoinGecko 2022–2025

| HS-02 | TP / FP / FN / TN | Presisi | Recall | F1 | Deteksi tanpa label |
|---|---:|---:|---:|---:|---:|
| Head & Shoulders | 2 / 0 / 0 / 6 | 100% | 100% | 100% | 13 |
| Inverse | 1 / 0 / 1 / 7 | 100% | 50% | 66,67% | 15 |

Hanya 8 pertanyaan HS dan 9 Inverse yang memiliki jawaban di [label T35](../../apps/api/tests/labels.json). Sebanyak 28 sinyal pada replay per blok tidak memiliki label. Presisi seluruh pasar belum diketahui. Untuk HS, interval Wilson 95% pada 2 dari 2 hanya 34,24–100%. Untuk Inverse, interval recall 1 dari 2 sebesar 9,45–90,55%.

- **19 April 2023, HS.** Geometri lokal memulihkan kasus dengan bahu kanan tepat menyentuh perpanjangan garis leher sebelum penembusan.
- **7 Maret 2025, HS.** Konfirmasi tipis melewati garis setelah pergerakan terakhir cukup besar. Cabang geometri saja melewatkannya.
- **2 Maret 2025, Inverse.** Pengukuran kedua sisi secara terpisah memulihkan pola. Harga 14 hari berikutnya justru turun 29,19%. Kebenaran pola dan kebenaran arah adalah pertanyaan berbeda.
- **29 Agustus 2023, Inverse.** Masih terlewat. Proyeksi garis pada rangkaian pivot pendek sudah dilewati sebelum D. Kandidat lain tidak memenuhi syarat bentuk. Pertahankan syarat penembusan pertama. Perlu penilaian ulang titik acuan secara buta sebelum merevisi aturan.

### Panel 315 · 40 aset Coinbase, bukan sampel SOL independen

Sebanyak 64 pertanyaan per jenis diajukan pada sampel terpilih dan acak. Enam jawaban ragu per jenis dikeluarkan. [Panel lama ini memakai satu penilai AI](../labels18/holdout315/README.md). Angka gabungan di bawah hanya merangkum masing-masing jenis.

| Jenis | Versi | TP / FP / FN | Presisi | Recall | F1 |
|---|---|---:|---:|---:|---:|
| HS | 3.1.5, recognition316 dan HS-01 | 0 / 0 / 2 | — | 0% | 0% |
| HS | **HS-02** | 1 / 0 / 1 | 100% | 50% | **66,67%** |
| Inverse | 3.1.5 dan HS-01 | 2 / 1 / 2 | 66,67% | 50% | 57,14% |
| Inverse | recognition316 | 4 / 6 / 0 | 40% | 100% | 57,14% |
| Inverse | **HS-02** | 3 / 2 / 1 | 60% | 75% | **66,67%** |

Pada 26 kasus terpilih yang dinilai per jenis, HS-02 mencatat HS 1 TP, 0 FP, 1 FN dan Inverse 3 TP, 1 FP, 1 FN. Pada 32 kasus acak per jenis tidak ada positif. Ada satu FP Inverse dan nol FP HS. Satu sinyal HS dan tiga Inverse muncul pada grafik dengan label ragu. Kesalahan yang perlu ditinjau adalah kasus 142 dan 34 yang terlewat serta alarm Inverse 20 dan 112. Nomor kasus menggunakan indeks mulai nol dalam arsip.

## 2. Perubahan algoritma dan uji komponen

[HS-01](../../apps/api/shoulders/detector.py) mencari lima ekstrem utama dalam maksimal 38 penutupan berturut-turut. Riak kecil di dalam ruas diperbolehkan. Detector memeriksa tren masuk, tonjolan kepala, keseimbangan bahu, garis leher miring dan penembusan pertama. Inverse memakai refleksi harga. Sinyal yang sudah dikunci tidak diganti. Satu kepala menghasilkan paling banyak satu sinyal per jenis.

[HS-02](../../apps/api/shoulders/local.py) mempertahankan jalur pertama, menilai kedalaman bahu terhadap lembah di sisi yang sama, dan memakai langkah penutupan terakhir sebagai bukti tambahan untuk penembusan tipis. Selisih tinggi bahu mentah dibatasi 30% dari tinggi formasi. Kedalaman minimum dan langkah terakhir minimum masing-masing 10% sesuai definisi [protokol kedua](PROTOCOL_02.md). Sentuhan saja tidak meloloskan D. Perubahan ini menambah sensitivitas dan risiko alarm palsu.

**Ablation.** Pada panel sintetis tambahan, HS-01 menemukan 58/160 HS dan 75/160 Inverse. Penambahan geometri menghasilkan 99/160 dan 104/160. Dengan konfirmasi tipis, HS-02 menghasilkan 140/160 dan 142/160, dengan satu dan dua FP. Pada panel 315, geometri saja menambah satu FP Inverse terhadap HS-01. Jalur penembusan tipis memulihkan satu positif untuk masing-masing jenis.

### Hasil sintetis terpisah

| Panel | Pola | TP / FP / FN | Presisi HS-02 | Recall HS-02 | F1 HS-02 |
|---|---|---:|---:|---:|---:|
| Stress awal | HS | 190 / 0 / 10 | 100% | 95% | 97,44% |
| Stress awal | Inverse | 195 / 0 / 5 | 100% | 97,50% | 98,73% |
| Stress tambahan | HS | 140 / 1 / 20 | 99,29% | 87,50% | 93,02% |
| Stress tambahan | Inverse | 142 / 2 / 18 | 98,61% | 88,75% | 93,42% |

Label sintetis berasal dari konstruksi, tanpa pemilihan menggunakan arah harga. Pengujian awal menjadi regresi untuk HS-02. Tambahan memakai seed tersendiri dan keluarga kurva yang serupa dengan validation. Ini belum mengukur generalisasi ke pasar. [Grid pertama](grid.csv) mencakup 24 kombinasi pada 800 grafik validation. [Grid kedua](grid02.csv) mencakup 12 kombinasi pada 640 grafik validation baru. Parameter dikunci sebelum masing-masing replay.

## 3. Backtest arah terpisah

SOL/USD CoinGecko dari 1 Januari 2022 hingga 31 Desember 2025, 1.460 candle. Gap 23 Mei 2022 memutus konteks. Berbeda dari pengukuran bentuk T35 yang diulang per blok 2022–2024 dan 2025, backtest memakai riwayat kontinu. Konteks lintas tahun memberi satu tambahan HS pada 13 Januari 2025. Terdapat 16 sinyal HS dan 16 Inverse. D adalah tanggal candle konfirmasi. Bukti tersedia pukul 00.00 UTC pada D+1.

| Horizon | HS sesuai turun | Hari layak turun | Inverse sesuai naik | Hari layak naik |
|---|---:|---:|---:|---:|
| 7 hari | 8/16 · 50% | 52,03% | 6/16 · 37,50% | 47,97% |
| 14 hari | 9/16 · 56,25% | 51,44% | 8/16 · 50% | 48,49% |
| 30 hari | 7/15 · 46,67% | 50,89% | 10/16 · 62,50% | 49,11% |

Ambang arah 0%. Tidak ada konflik atau hasil datar. Satu target HS 30 hari tidak dapat dinilai. Interval Wilson 95% untuk 10/16 adalah 38,64–81,52%. Horizon dan kejadian bisa bertumpang tindih. Sampel kecil ini belum mendukung klaim keuntungan. [Daftar sinyal dan return](events02.csv) memuat lima tanggal acuan, waktu tersedia, target, serta hasil masing-masing horizon.

Coinbase menemukan 14 HS dan 16 Inverse pada periode sama. Kesamaan tanggal kedua sumber adalah 11 dari 19 tanggal unik HS dan 13 dari 19 Inverse. Keduanya mengukur periode yang sama. Ketidaksamaan ini perlu diperiksa saat menentukan sumber anotasi.

## 4. Verifikasi dan langkah yang masih diperlukan

- [Profil pertama](profile.json) dan [profil kedua](second.json) merekam sumber, seed, hash data validation dan parameter. [Bukti HS-01](proof.json) dan [bukti HS-02](proof02.json) mencatat cutoff, hash hasil dan audit. HEAD `d28642e`, working tree berisi riset lokal yang belum di-commit. Python 3.12.10 dan NumPy 2.5.5 dari lockfile API.
- Pemeriksaan prefix serta perubahan suffix pada 62 tanggal konfirmasi gabungan dua sumber tidak menemukan perubahan sinyal lama. p95 HS-02 sebesar 184,39 ms pada mesin lokal, dua pemanasan lalu 20 pengulangan, dua arah sekaligus, data siap di memori. HS-01 sebesar 82,92 ms. Perbedaan beban komputer dapat memengaruhi pengukuran.
- Uji ulang dari `apps/api` dengan `python -m pytest -q shoulders tests/test_t41_forensics.py tests/test_recognition316.py -rs`. Hasil 46 lulus, dua tes tambahan T41 dilewati karena memerlukan arsip privat lengkap. `ruff check shoulders` dan `ruff format --check shoulders` lulus.
- Untuk mengulang eksperimen, gunakan salinan kerja dengan snapshot privat yang cocok. Jalankan `python -m shoulders.study`, `python -m shoulders.replay`, `python -m shoulders.calibrate` lalu `python -m shoulders.second`. Profil terkunci diperiksa kembali dan replay menulis ulang tabel, termasuk waktu. Jangan hapus segel untuk mengubah hasil. Simpan keluaran baru terpisah dari arsip ini.
- Tidak ada pembukaan test final, perubahan API, aplikasi, preset, atau push. [Panduan anotasi](review/README.md) merinci data dan peran dua penilai untuk uji pasar independen.
