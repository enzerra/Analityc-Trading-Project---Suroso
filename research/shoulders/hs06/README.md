# HS-06 · Dari bentuk ke konfirmasi Head & Shoulders

15 Desember 2026 · [Ringkasan PDF](../../../output/pdf/BackSketch-HS-06.pdf) · [Protokol awal](PROTOCOL.md) · [Detector](../../../apps/api/shoulders/hs06/detector.py) · [Keputusan per grafik](decisions.csv) · [Seluruh metrik](metrics.csv)

**Pertahankan HS-05 sebagai pembanding riset.** HS-06 menambah dua grafik positif Inverse pada tahap kandidat. Keduanya gugur di filter akhir. Sinyal akhir pada panel utama mempertahankan 15 deteksi benar dan menambah satu alarm keliru. Target candidate recall 95% per pola dan standar akhir 85/80/82 belum tercapai. Tidak ada perubahan pada default aplikasi, jalur sketsa, profil lama atau hasil terdahulu.

## Hasil utama

Panel Coinbase USD 1D menggabungkan 88 grafik v2 test dan 96 grafik 314, meliputi 97 aset. Tiap grafik berisi 38 hari berurutan dengan tanggal akhir D dari 9 Juli 2024 sampai 19 November 2026. Setiap pola dinilai sekali pada D. Tanggal mengikuti hari candle UTC, sehingga hasil baru tersedia saat candle ditutup pada awal hari berikutnya. Tidak ada kredit untuk hari sebelum atau setelah D.

| Pola | Versi | TP | FP | FN | TN | Presisi | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| HS | HS-05 | 7 | 4 | 6 | 156 | 63,64% | 53,85% | 58,33% |
| HS | HS-06 | 7 | 4 | 6 | 156 | 63,64% | 53,85% | 58,33% |
| Inverse | HS-05 | 8 | 7 | 8 | 151 | 53,33% | 50,00% | 51,61% |
| Inverse | HS-06 | 8 | 8 | 8 | 150 | 50,00% | 50,00% | 50,00% |

Wilson 95% untuk HS-06 memberi rentang presisi 35,4–84,8% dan recall 29,1–76,8% pada HS. Untuk Inverse keduanya 28,0–72,0%. Ini interval deskriptif per proporsi. Korelasi antarcontoh dari aset atau tanggal yang sama dapat memperbesar ketidakpastian. Perubahan satu FP tidak cukup untuk menyimpulkan bahwa HS-06 secara umum lebih buruk.

Label pilot berasal dari AI. Semua panel pernah dilihat dan 11 kegagalan ditinjau sebelum merancang HS-06. Hasil bersifat eksploratif. Sebanyak 11 label ragu HS dan 10 Inverse dikeluarkan, termasuk empat sinyal HS dan tiga Inverse di masing-masing versi. Pada 80 grafik acak tidak ada positif atau alarm akhir untuk kedua jenis, sehingga recall kelompok itu tidak terdefinisi. Semua positif dan FP akhir berasal dari 104 grafik kategori challenge. Presisi di sini sangat bergantung pada komposisi sampel.

## Bentuk, kandidat, dan sinyal

Bentuk adalah gabungan susunan pivot dari jalur baru sebelum konfirmasi dan kandidat lama. Diagnostik ini mencakup bentuk yang sudah menembus neckline pada hari sebelumnya. Kandidat harus memenuhi aturan konfirmasi tepat pada D sebelum filter HS-05 serta deduplikasi lintas hari. Sinyal harus lolos keduanya. Tidak ada label independen untuk kelima pivot, sehingga hitungan di bawah hanya menguji kesamaan jenis dan tanggal.

| Pola | Tahap | Grafik positif terjangkau | Recall | Grafik negatif terpicu | Susunan unik pada grafik berlabel pasti |
|---|---|---:|---:|---:|---:|
| HS | Bentuk HS-06 | 13/13 | 100% | 27/160 | 64 |
| HS | Kandidat HS-05 | 9/13 | 69,23% | 9/160 | 25 |
| HS | Kandidat HS-06 | 9/13 | 69,23% | 12/160 | 34 |
| HS | Sinyal HS-06 | 7/13 | 53,85% | 4/160 | 11 |
| Inverse | Bentuk HS-06 | 15/16 | 93,75% | 32/158 | 84 |
| Inverse | Kandidat HS-05 | 9/16 | 56,25% | 9/158 | 18 |
| Inverse | Kandidat HS-06 | 11/16 | 68,75% | 15/158 | 41 |
| Inverse | Sinyal HS-06 | 8/16 | 50,00% | 8/158 | 16 |

Untuk candidate recall HS-06, Wilson 95% adalah 42,4–87,3% pada HS dan 44,4–85,8% pada Inverse. Dengan 13 dan 16 kasus positif, target 95% mensyaratkan seluruh positif terjangkau. Untuk target akhir minimal 80% recall perlu 11/13 dan 13/16. **Bahkan bila semua kandidat yang benar lolos filter, masing-masing masih kurang dua kasus** pada panel ini.

## Audit 11 kasus tanpa kandidat HS-05

[Audit awal](audit.csv) menyaring kondisi perlu secara berurutan. Beberapa faktor dapat terjadi bersama. [Hasil audit ulang](recovery.csv) dan [jejak setiap susunan pivot](proposals.csv) memisahkan keterlambatan, penolakan filter, dan penguncian kepala. Sepuluh grafik kini mempunyai minimal satu bentuk, dua mempunyai kandidat dan tidak ada yang menjadi sinyal pada D.

| Kasus | Hasil pemeriksaan |
|---|---|
| GRT, ROSE, APT (HS) serta LINK, ZRX, ARKM, BIGTIME (Inverse) | Pada ketujuh grafik ada bentuk pada D dengan lima tanggal pivot yang sama persis seperti sinyal kedua versi pada D−1. Tidak ada tembus mentah pertama di D pada tripel yang diperiksa. Ketujuh label tetap terlewat. |
| ARPA, HS | Ada bentuk tetapi tidak terkonfirmasi pada D. HS-05 pernah mengusulkan kandidat sejenis di D−2. Kesamaan kelima pivot belum terbukti. |
| MANA, Inverse, 7 April 2026 | Dua kandidat baru. Nilai skew 0,266 dan 0,271 melampaui 0,25. Keduanya juga memiliki retracement 1,00, melebihi 0,35. |
| ZEN, Inverse, 9 Agustus 2026 | Dua kandidat baru. Nilai lead 0,161 dan 0,100 di bawah 0,30. Kandidat kedua juga memiliki skew 0,337. |
| XRP, Inverse | Gerak penutupan terakhir berlawanan dan tidak ditemukan bentuk yang memenuhi syarat. |

Tiga kasus positif lain sudah mendapat kandidat pada HS-05 dan tetap terlewat. BCH gagal pada clarity, AAVE pada lead, dan kepala AKT sudah terkunci. Untuk grafik negatif HNT tanggal 7 Juli 2025, satu dari tiga susunan Inverse baru justru lolos dengan lead 0,560, clarity 0,479, skew 0,083 dan retracement 0,257. Ini satu-satunya FP akhir tambahan.

Kolom `prior_signal05` merujuk pada kecocokan kelima pivot dengan sinyal terdahulu pada prefix grafik itu. Replay tambahan memeriksa sinyal kedua versi pada tujuh tanggal D−1 tersebut. `rejected_by` menjelaskan filter untuk `branch_inspected`, dengan jalur swing dipilih untuk diagnosis bila dua jalur mengusulkan pivot identik. Lolos filter tidak menjamin pemilihan saat kepala sudah digunakan. Kesamaan pivot antarversi belum membuktikan bahwa penilai bermaksud memilih susunan yang sama.

## Metode dan kalibrasi

- **Multi-Scale Pivot Detection** memakai tiga pengali 0,35, 0,80 dan 1,40. Pivot hanya diketahui setelah pembalikan mencukupi. Jika ekstrem datar, pakai titik terakhir.
- **Adaptive Swing Detection** memakai nilai terbesar antara median perubahan absolut close dan setengah rerata True Range untuk maksimal tujuh perubahan terakhir sampai titik ekstrem. Ambang dibekukan pada ekstrem itu. Pivot dan bentuk memakai close, sedangkan high dan low ikut menentukan skala.
- **Multi-Candidate Generation** mencoba kombinasi tiga puncak dan dua lembah yang sudah terkonfirmasi pada skala yang sama. Inverse memakai orientasi terbalik. H merupakan jarak kepala ke lembah terdalam. Maksimum dua langkah puncak di tiap sisi, selisih bahu ≤0,30 H dan paling banyak dua lembah per sisi dalam 0,10 H dari minimum. Formula ini hipotesis tim.
- HS mempertahankan syarat tembus pertama dengan margin atau impuls HS-02. Inverse memakai konfirmasi adaptif HS-04. Filter HS-05 mempertahankan lead minimum 0,30 dan skew maksimum 0,25. Clarity minimum 0,45 untuk HS dan 0,35 untuk Inverse. Jalur swing menerapkan batas maksimum retracement 0,50 dan 0,35 masing-masing. Jalur Inverse lama tetap menggunakan pengecualian retracement aslinya.
- Susunan identik antarjalur dihitung sekali per grafik, jenis dan hari. Pada hari yang sama jalur lama didahulukan. Sinyal yang sudah dikunci tidak dapat diganti. Reset jendela pada gap. Tidak menggunakan arah harga masa depan dalam seleksi.

[Delapan konfigurasi](grid.csv) dievaluasi hanya pada 88 grafik development dari 44 aset sebelum 1 Juni 2024. Semua konfigurasi mencapai 11/12 HS dan 9/9 Inverse pada tahap kandidat. Profil pertama menang dengan total lima grafik negatif terpicu. [Seluruh 44 putaran pengeluaran satu aset](folds.csv) memilih profil sama. [Prediksi tiap aset](oof.csv) hanya menguji stabilitas pemilihan grid. Profil warisan pernah melihat development. [Profil](profile.json) dan [segel](profile.sha256) dikunci sebelum replay pembanding. Tidak ada penyetelan ulang.

## Ablation study

Semua varian menambahkan jalur swing ke kandidat lama. Setiap sel menghitung grafik positif terjangkau dan grafik negatif terpicu, sebelum filter. [Hasil lengkap](ablation.csv) juga memisahkan kontribusi jalur swing.

| Varian | HS positif / negatif | Inverse positif / negatif |
|---|---:|---:|
| HS-05 saja | 9 / 9 | 9 / 9 |
| HS-06 lengkap | 9 / 12 | 11 / 15 |
| Pivot mentah, ambang nol | 10 / 14 | 10 / 14 |
| Puncak berurutan | 9 / 11 | 9 / 13 |
| Hanya satu lembah terdalam per sisi | 9 / 12 | 11 / 15 |
| Skala 0,35 | 9 / 11 | 10 / 13 |
| Skala 0,80 | 9 / 11 | 11 / 15 |
| Skala 1,40 | 9 / 11 | 10 / 12 |

Melewati satu puncak per sisi memulihkan dua positif Inverse dibanding hanya memakai puncak berurutan. Alternatif lembah menambah empat susunan unik tanpa mengubah jumlah grafik positif atau negatif yang terpicu. Skala 0,80 saja menyamai cakupan kedua jenis pada panel ini. Pivot mentah menangkap satu HS lagi dengan tambahan dua grafik negatif HS dan kehilangan satu positif Inverse. Belum ada dasar untuk mengganti konfigurasi dari hasil ini.

## Generalisasi dan regresi

| Kelompok | Grafik | Candidate recall HS-05 → HS-06 | F1 akhir HS-05 → HS-06 |
|---|---:|---:|---:|
| 31 aset yang juga ada di dev, HS | 67 | 3/3 → 3/3 | 40,00% → 40,00% |
| 31 aset yang juga ada di dev, Inverse | 67 | 3/6 → 5/6 | 60,00% → 60,00% |
| 66 aset di luar dev, HS | 117 | 6/10 → 6/10 | 63,16% → 63,16% |
| 66 aset di luar dev, Inverse | 117 | 6/10 → 6/10 | 47,62% → 45,45% |

Kedua kasus positif tambahan hanya muncul pada simbol yang pernah masuk development. Di luar development, grafik negatif yang memicu kandidat meningkat dari 6 ke 8 pada HS dan 7 ke 12 pada Inverse. Tidak ada tambahan positif. Pada 80 grafik acak, HONEY memicu satu kandidat HS yang tertahan filter.

- Panel 315 lama dengan 58 label pasti per jenis memberi F1 akhir HS 66,67% → 50,00% dan Inverse 66,67% → 80,00%. Hanya dua dan empat positif. Hasil ini dipisahkan dari panel utama.
- Stress sintetis memuat 400 contoh per jenis. F1 akhir HS 91,30% → 91,60% dan Inverse 87,96% → 88,27%. Recall Inverse HS-06 masih 158/200 atau 79%. Pada 320 contoh sintetis tambahan per jenis, F1 akhir tetap 63,29% untuk HS dan 76,81% untuk Inverse.
- SOL/USD T35 CoinGecko memakai blok pengenalan 2022–2024 dan 2025 sesuai replay lama. Dari delapan label pasti HS dan sembilan Inverse, ada dua positif per pola. Kedua versi mengusulkan kandidat pada 2/2 HS dan 1/2 Inverse, lalu melewatkan keempat positif pada tahap akhir. Presisi tidak terdefinisi karena tidak ada sinyal pada hari berlabel pasti. Satu sinyal HS dan tujuh Inverse pada hari tanpa label terkait dikeluarkan dari skor.

## Uji arah dan waktu

[Evaluasi arah](direction.csv) menggunakan [sinyal SOL kontinu](events.csv) pada 2022–2025, terpisah dari label pengenalan. Kedua versi menghasilkan tanggal, pivot dan outcome yang sama di CoinGecko. Acuan perubahan harga memakai close D terhadap D+7, D+14 dan D+30 hari kalender. Baseline memakai hari dengan sebelas close berurutan hingga D serta target tersedia. Harga tetap dihitung gagal arah. Tidak ada konflik, hasil netral atau target tak tersedia pada sinyal kedua versi.

| Arah | 7 hari | 14 hari | 30 hari |
|---|---:|---:|---:|
| HS turun | 1/1 | 1/1 | 1/1 |
| Baseline turun | 745/1.432 | 733/1.425 | 717/1.409 |
| Inverse naik | 4/7 | 4/7 | 5/7 |
| Baseline naik | 687/1.432 | 691/1.425 | 692/1.409 |

Horizon dapat beririsan. Wilson 95% untuk 1/1 adalah 20,7–100%, untuk 4/7 adalah 25,0–84,2% dan untuk 5/7 adalah 35,9–91,8%. Satu kejadian HS diukur tiga kali. [Perbandingan penyedia SOL](crosscheck.csv) menghasilkan satu tanggal HS bersama dari tiga tanggal gabungan HS-06 dan enam dari delapan untuk Inverse. Kesamaan tanggal tidak memverifikasi pola.

| Waktu lokal pemindaian 1.460 candle, dua jenis | Median | p95 |
|---|---:|---:|
| HS-05 | 211,3 ms | 400,9 ms |
| HS-06 | 643,7 ms | 1.003,4 ms |

[Satu pemanasan dan 20 putaran bergantian](timing.csv) mengukur pemindaian saja. HS-06 berada di bawah dua detik pada mesin ini. p95 berubah antarproses, sehingga bandingkan hanya dalam putaran yang sama.

## Verifikasi dan reproduksi

[Bukti replay](proof.json) merekam commit `d28642e` dengan perubahan lokal, Python 3.12.10, NumPy 2.5.5, hash sumber, konfigurasi, lockfile, data, label, seed, keluaran dan cutoff. Seluruh data memakai cache lokal terverifikasi. Data Coinbase sampai 30 November 2026 UTC, cutoff SOL T35 pada 1 Januari 2026 UTC. Gap 23 Mei 2022 tidak diisi. Tidak ada duplikasi pasangan aset dan hari antara jendela panel development, v2 test, 314 dan 315.

- Keputusan, label dan pivot HS-05 cocok pada 2.137 baris acuan. Seluruh 29 kasus positif utama cocok dengan [arsip cakupan HS-05](../hs05/coverage.csv) untuk keberadaan kandidat. Pada delapan sinyal HS-06 CoinGecko dan sepuluh Coinbase tidak ada kepala berulang atau perubahan hasil saat prefix dipotong di hari sinyal dan saat OHLC sesudahnya dikalikan tiga hingga 38 hari. Cakupan ini terbatas pada kasus yang diuji.
- Pengujian pertama arsip CSV gagal karena tipe label string dan integer berbeda. Pembaca verifikasi kini menyamakan tipe. Jejak penolakan dan sinyal terdahulu ditambahkan, lalu replay diulang tanpa perubahan profil, label, keputusan atau metrik pengenalan. Dua pengujian tambahan memeriksa tanggal audit dan ledger arah.
- Hasil akhir **90 tes lulus, 2 dilewati** karena riwayat privat untuk forensik T41 tidak tersedia. Ruff check dan format lulus pada delapan berkas HS-06.

Dari `apps/api` dengan virtual environment proyek dan Git di PATH, perintah kalibrasi memverifikasi segel yang ada. Audit dan benchmark memerlukan cache privat dan menulis ulang hasil HS-06. Waktu lokal dapat berubah.

```powershell
python -m shoulders.hs06.audit
python -m shoulders.hs06.calibrate
python -m shoulders.hs06.benchmark
python -m pytest -q shoulders tests/test_t41_forensics.py tests/test_recognition316.py -rs
ruff check shoulders/hs06
ruff format --check shoulders/hs06
```

## Langkah berikutnya

Prioritasnya memisahkan kesalahan waktu konfirmasi dari perbedaan definisi pola. Dua penilai sebaiknya menandai lima pivot, hari tembus pertama dan hari konfirmasi yang dapat diterima secara terpisah pada grafik development yang diacak, termasuk kontrol negatif. Sembunyikan sinyal dan data setelah tanggal penilaian. Periksa kesepakatan antarpenilai sebelum membandingkan dengan mesin. Tujuh kasus D−1 tetap menjadi bahan diagnosis. Menggeser tanggal setelah melihat hasil akan mengubah definisi evaluasi.

[Formulir penilai](../review/README.md) masih kosong. Untuk kelulusan, sepakati definisi dan profil lebih dulu, siapkan blok SOL/USD yang belum dilihat dengan seluruh konteks 38 hari di dalamnya, sertakan seluruh hari layak, dan pisahkan prediksi dari kedua label manusia. Beri kolom khusus untuk waktu tembus dan konfirmasi bila tim menyetujui protokol baru. Uji final independen belum dibuka.
