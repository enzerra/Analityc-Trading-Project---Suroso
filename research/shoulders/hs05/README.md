# HS-05 · Profil terpisah dan generalisasi lintas aset

**15 Desember 2026. Belum memenuhi standar 85/80/82.** Dibanding keluarga asal, HS-05 mengurangi alarm keliru dari 6 menjadi 4 untuk HS dan dari 9 menjadi 7 untuk Inverse. Inverse mempertahankan 8 deteksi benar. HS kehilangan dua deteksi benar. Pada SOL/USD kedua jenis melewatkan seluruh contoh positif berlabel. Tidak ada perubahan ke metode produksi.

[Laporan visual](../../../output/pdf/BackSketch-HS-05.pdf) · [Protokol](PROTOCOL.md) · [Kode penelitian](../../../apps/api/shoulders/hs05/) · [Keputusan per grafik](decisions.csv) · [Metrik](metrics.csv)

## 1. Hasil utama

Kedua tipe dinilai pada 184 grafik Coinbase USD 1D dari 97 aset di panel v2 test dan 314. Setiap grafik berisi 38 hari berurutan, tanggal akhir 9 Juli 2024 sampai 19 November 2026. Yang dinilai adalah kejadian tepat pada D dengan jenis yang sama. Tidak ada kredit untuk konfirmasi di tanggal lain. Angka ambang pengguna harus dicapai sekaligus per pola pada pasar independen, tanpa pembulatan.

| Pola | Profil | TP | FP | FN | TN | Presisi | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| HS | HS-02, asal | 9 | 6 | 4 | 154 | 60,00% | 69,23% | **64,29%** |
| HS | HS-03 | 7 | 2 | 6 | 158 | 77,78% | 53,85% | 63,64% |
| HS | HS-04 | 8 | 7 | 5 | 153 | 53,33% | 61,54% | 57,14% |
| HS | HS-05 | 7 | 4 | 6 | 156 | 63,64% | 53,85% | 58,33% |
| Inverse | HS-02 | 6 | 11 | 10 | 147 | 35,29% | 37,50% | 36,36% |
| Inverse | HS-03 | 5 | 7 | 11 | 151 | 41,67% | 31,25% | 35,71% |
| Inverse | HS-04, asal | 8 | 9 | 8 | 149 | 47,06% | 50,00% | 48,48% |
| Inverse | HS-05 | 8 | 7 | 8 | 151 | 53,33% | 50,00% | **51,61%** |

Pada HS, alarm per 100 kasus negatif turun dari 3,75 ke 2,50. Pada Inverse turun dari 5,70 ke 4,43. Total 11 label ragu HS dan 10 Inverse dikeluarkan, termasuk 4 sinyal HS dan 3 Inverse HS-05. Pada 80 grafik acak per jenis tidak ada label positif dan tidak ada FP untuk kontrol gabungan maupun HS-05. Recall kelompok itu tidak terdefinisi. Seluruh contoh positif dan FP utama berasal dari kelompok challenge. Presisi tidak bisa langsung dianggap mewakili frekuensi pasar alami.

### Seberapa besar pengaruhnya?

| HS-05 | Wilson 95% presisi | Wilson 95% recall | Selisih F1 terhadap asal | Interval 95% selisih F1 |
|---|---:|---:|---:|---:|
| HS | 35,4–84,8% | 29,1–76,8% | −5,95 pp | −25,93 sampai +11,54 pp |
| Inverse | 30,1–75,2% | 28,0–72,0% | +3,13 pp | 0,00 sampai +7,72 pp |

pp berarti poin persentase. [Bootstrap berpasangan](paired.csv) mengambil ulang aset sebanyak 5.000 kali dengan seed 51503. Terdapat 96 aset dengan label tegas HS dan 95 Inverse. Semua grafik satu aset ikut bersama. Kedua interval memuat nol. Korelasi lintas aset pada hari yang sama tetap mungkin.

## 2. Generalisasi lintas aset

[Profil](profile.json) hanya memakai 88 grafik v2 dev dari 44 aset untuk menentukan parameter. Semua grafik satu simbol masuk atau keluar bersama. Pada panel pembanding, 31 aset memiliki simbol yang sama dengan dev pada tanggal berbeda. Sebanyak 66 aset lainnya tidak muncul dalam kalibrasi HS-05. Semua panel lama sudah terlihat dalam proyek, termasuk v2 test dan 314. Panel tersebut memakai label pilot AI terdahulu. **Aset di luar kalibrasi belum memenuhi syarat uji independen.** Uji final tetap tertutup.

| Kelompok | Jenis | TP asal → HS-05 | FP asal → HS-05 | F1 asal → HS-05 | Presisi HS-05 | Recall HS-05 |
|---|---|---:|---:|---:|---:|---:|
| 66 aset lain, 117 grafik | HS | 6 → 6 | 5 → 3 | 57,14 → 63,16% | 66,67% | 60,00% |
| 66 aset lain, 117 grafik | Inverse | 5 → 5 | 7 → 6 | 45,45 → 47,62% | 45,45% | 50,00% |
| 31 aset sama, 67 grafik | HS | 3 → 1 | 1 → 1 | 85,71 → 40,00% | 50,00% | 33,33% |
| 31 aset sama, 67 grafik | Inverse | 3 → 3 | 2 → 1 | 54,55 → 60,00% | 75,00% | 50,00% |

Pada 66 aset lain, masing-masing hanya ada 10 contoh positif. HS-03 masih memberikan F1 HS paling tinggi di kelompok ini, 66,67%. Pada 31 aset sama, hanya ada tiga HS positif. Hilangnya BCH dan AAVE berdampak besar. Keterpisahan aset saja belum menjamin perbaikan di periode berbeda.

### Kalibrasi dan validasi bergiliran

| Metode pengukuran | Jenis | TP / FP / FN | Presisi | Recall | F1 |
|---|---|---:|---:|---:|---:|
| Dev penuh | HS | 11 / 1 / 1 | 91,67% | 91,67% | 91,67% |
| Dev penuh | Inverse | 8 / 0 / 1 | 100% | 88,89% | 94,12% |
| Satu aset dikeluarkan bergiliran | HS | 11 / 1 / 1 | 91,67% | 91,67% | 91,67% |
| Satu aset dikeluarkan bergiliran | Inverse | 7 / 0 / 2 | 100% | 77,78% | 87,50% |

Pada setiap giliran, pilih profil dari 43 aset lalu prediksi seluruh grafik aset yang tersisa. [Hasil tiap giliran](folds.csv) · [Prediksi di luar lipatan](oof.csv). Konfigurasi akhir dipilih kembali pada seluruh dev. Profil yang sama dipilih 44/44 kali untuk HS dan 43/44 untuk Inverse. Validasi ini memeriksa pemilihan ambang di dalam dev. Bentuk filter dan keluarga asal sudah dipengaruhi penelitian sebelumnya. Skor dev penuh optimistis.

## 3. Mengapa recall masih rendah?

[Audit setelah penguncian](coverage.csv) menghitung jumlah kasus positif yang memiliki setidaknya satu usulan tepat di D, sebelum ketiga filter tambahan atau deduplikasi. HS memasukkan semua kandidat pada retracement maksimum 0,50. Inverse memakai aturan HS-04 yang dikunci. Audit tidak mengubah kandidat, parameter, keputusan atau tanggal.

| Tahap pada panel utama | HS | Inverse |
|---|---:|---:|
| Positif berlabel | 13 | 16 |
| Minimal agar recall ≥80% | 11 | 13 |
| Ada kandidat tepat D | 9 | 9 |
| Ada kandidat lolos filter | 7 | 9 |
| Sinyal terkunci tepat D | 7 | 8 |
| Batas atas recall dengan kandidat yang tersedia | 69,23% | 56,25% |

Dari 14 FN, 11 tidak mempunyai kandidat pada hari acuan, dua disaring, dan satu Inverse AKT 20 Oktober 2024 gugur karena kepala sudah terkunci. Bahkan jika semua kandidat diterima tanpa FP, kedua jenis masih kekurangan kandidat untuk memenuhi recall. Angka batas atas khusus untuk himpunan kandidat dan label saat ini.

- **HS.** Penolakan BCH 8 September 2025 dipicu kejelasan 0,166 di bawah 0,45. AAVE 3 November 2025 memiliki dukungan tren −0,060 di bawah 0,30. FP lama pada ENS dan dua kejadian BOBA hilang, tetapi FP baru pada ASM muncul. Pengurangan bersih dua FP.
- **Inverse.** FP LINK 9 Juni 2025 gagal pada kejelasan serta ketimpangan. HNT 19 Maret 2025 gagal pada tren. Semua TP dari HS-04 tetap terdeteksi.
- **SOL T35.** HS 19 April 2023 gagal kejelasan dan ketimpangan. HS 7 Maret 2025 gagal tren dan kejelasan. Inverse 2 Maret 2025 gagal ketimpangan. Inverse 29 Agustus 2023 tidak punya kandidat. HS-05 memperoleh 0/2 untuk tiap pola, sedangkan HS-02 menemukan 2/2 HS dan HS-04 menemukan 1/2 Inverse. Tidak ada FP pada enam negatif HS dan tujuh negatif Inverse. Presisi berlabel tak terdefinisi. Satu sinyal HS dan tujuh Inverse berada pada hari tanpa label.

## 4. Perubahan versi dan ablation

Pengguna memilih HS-02 untuk jalur HS dan HS-04 untuk Inverse. [Kode](../../../apps/api/shoulders/hs05/detector.py) memanggil pembentuk kandidat asal. Tanpa filter dan tanpa perubahan retracement, hasil kontrol `split` wajib sama sampai ke pivot dan tanggal dengan masing-masing keluarga. Pada HS, konfirmasi tetap pada tembus pertama, dan dua tingkat deduplikasi mengikuti HS-02. Pada Inverse, zona serta penantian sampai dua close tetap mengikuti HS-04. Evaluasi hanya memakai prefix close 1D yang sudah ditutup, maksimum 38 hari kontinu dan reset saat gap. Satu keluaran per kepala per tipe dan per tanggal per tipe. Tidak ada pencocokan template terhadap dirinya sendiri.

Semua ambang baru merupakan hipotesis tim. [Protokol](PROTOCOL.md) menjelaskan rumus. Filter mengukur tren masuk dan posisi kepala terhadap konteks, kejelasan bagian terkecil pola relatif terhadap tinggi serta pergerakan normal, dan ketimpangan bahu serta leher. Input tidak mencakup identitas aset, label, return atau kalender sebagai fitur. [Grid](grid.csv) menguji 36 konfigurasi HS serta 18 konfigurasi Inverse, ditambah satu kontrol tiap jenis. Ambang tren minimum 0,30 dan ketimpangan maksimum 0,25 terpilih pada keduanya. Kejelasan minimum HS 0,45 dan Inverse 0,35. Retracement 0,50 hanya berlaku untuk HS. Nilai retracement pada objek konfigurasi Inverse tidak digunakan. [Segel](profile.sha256) dibuat sebelum replay.

| Eksperimen | HS TP / FP / FN | F1 HS | Inverse TP / FP / FN | F1 Inverse |
|---|---:|---:|---:|---:|
| Kontrol gabungan | 9 / 6 / 4 | 64,29% | 8 / 9 / 8 | 48,48% |
| HS-05 | 7 / 4 / 6 | 58,33% | 8 / 7 / 8 | 51,61% |
| Tanpa filter tren | 8 / 7 / 5 | 57,14% | 8 / 8 / 8 | 50,00% |
| Tanpa filter kejelasan | 8 / 4 / 5 | 64,00% | 8 / 7 / 8 | 51,61% |
| Tanpa filter ketimpangan | 7 / 6 / 6 | 53,85% | 8 / 7 / 8 | 51,61% |
| Retracement HS asal | 7 / 4 / 6 | 58,33% | 8 / 7 / 8 | 51,61% |

Menonaktifkan kejelasan memulihkan satu HS benar tanpa menambah FP utama. Ini diagnosis setelah penguncian. Tidak dilakukan pemilihan ulang. Efek filter bisa bertumpang tindih.

## 5. Regresi, arah dan waktu

| Panel | HS-05 F1 HS | HS-05 F1 Inverse |
|---|---:|---:|
| v2 test | 50,00% | 62,50% |
| 314 | 66,67% | 40,00% |
| 315, regresi lama | 66,67% | 66,67% |
| SOL T35 | 0% | 0% |
| Stress sintetis, 400 kasus per tipe | 91,30% | 87,96% |
| Extra sintetis, 320 kasus per tipe | 63,29% | 76,81% |

[Arah](direction.csv) dinilai secara terpisah pada SOL/USD CoinGecko 2022–2025 kontinu. Pengenalan T35 mengikuti blok lama 2022–2024 dan 2025. Arah memakai close D dan D+7/14/30 hari kalender. Harga tetap dihitung gagal arah, target tidak tersedia dikeluarkan. Baseline mensyaratkan sebelas close berurutan hingga D dan target tersedia. Satu target HS-02 pada 30 hari tidak tersedia. Tidak ada konflik atau hasil netral pada sinyal. [Riwayat sinyal](events.csv) mencatat waktu tersedia dan outcome.

| Profil | Arah | 7 hari | 14 hari | 30 hari |
|---|---|---:|---:|---:|
| HS-02 | HS turun | 8/16 | 9/16 | 7/15 |
| HS-05 | HS turun | 1/1 | 1/1 | 1/1 |
| Semua hari | Turun | 745/1.432 | 733/1.425 | 717/1.409 |
| HS-04 | Inverse naik | 7/11 | 6/11 | 8/11 |
| HS-05 | Inverse naik | 4/7 | 4/7 | 5/7 |
| Semua hari | Naik | 687/1.432 | 691/1.425 | 692/1.409 |

Satu HS yang sama dihitung di ketiga horizon. Wilson 95% untuk 1/1 masih 20,7–100% dan untuk 5/7 sebesar 35,9–91,8%. Periode dapat beririsan. [Pengecekan penyedia](crosscheck.csv) menemukan irisan 1 dari 2 tanggal HS gabungan serta 6 dari 8 Inverse di CoinGecko dan Coinbase. Kesamaan tanggal tidak membuktikan kebenaran label.

| [Waktu lokal](timing.csv) dua tipe, 1.460 candle | Median | p95 |
|---|---:|---:|
| HS-02 | 492,1 ms | 560,1 ms |
| HS-03 | 211,9 ms | 242,0 ms |
| HS-04 | 234,1 ms | 265,4 ms |
| HS-05 | 364,8 ms | 427,2 ms |

Satu pemanasan lalu 20 putaran bergiliran. Pengukuran tidak mencakup jaringan, pembacaan arsip atau evaluasi arah.

## 6. Audit dan tindak lanjut

- [Bukti replay](proof.json) merekam baseline `d28642e`, working tree dengan perubahan lokal, Python 3.12.10, NumPy 2.5.5, lockfile, seed, hash data, label dan keluaran. [Arsip HS-04](../hs04/README.md) tetap utuh. Semua data dari cache lokal yang sudah diverifikasi. Sumber Coinbase sampai 30 November 2026 UTC. Cutoff T35 pada 1 Januari 2026 UTC. Gap 23 Mei 2022 tidak diisi.
- Sebanyak 2.163 baris acuan cocok, mencakup label, keputusan dan pivot ketiga baseline. Pemeriksaan prefix serta perubahan suffix tidak mengubah delapan sinyal HS-05 CoinGecko dan sembilan Coinbase. Ini cakupan uji look-ahead. Sebanyak 77 tes lulus, 2 uji forensik T41 dilewati karena arsip privat tidak tersedia. Ruff check dan format lulus untuk delapan berkas HS-05.
- Belum ada bukti untuk mengganti metode aktif. Prioritas riset selanjutnya adalah memeriksa 11 kasus tanpa kandidat untuk membedakan masalah ekstraksi pivot, tren dan waktu konfirmasi. Minta dua penilai menandai lima pivot dan tanggal tembus secara buta pada data pengembangan sebelum revisi berikutnya. Untuk kelulusan independen gunakan blok SOL/USD baru, 38 hari konteks di dalam blok, seluruh hari layak termasuk hari tanpa sinyal, dan [formulir terpisah](../review/README.md) dengan profil HS-05 serta protokol yang disepakati sebelum membuka hasil.

Dari `apps/api` dalam virtual environment proyek, dengan Git di PATH. Kalibrator memeriksa segel yang sudah ada. Benchmark dan diagnosis memerlukan cache privat, dan menulis ulang keluaran HS-05 termasuk waktu lokal.

```powershell
python -m shoulders.hs05.calibrate
python -m shoulders.hs05.benchmark
python -m shoulders.hs05.coverage
python -m pytest -q shoulders tests/test_t41_forensics.py tests/test_recognition316.py -rs
ruff check shoulders/hs05
ruff format --check shoulders/hs05
```
