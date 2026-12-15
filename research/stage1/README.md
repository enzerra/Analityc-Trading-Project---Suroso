# BackSketch · Tahap 1 dari 4 · Lima pola SOL/USD

**15 Desember 2026. Pertahankan versi 3.1.5 sebagai default.** Kandidat menangkap enam pola tambahan dari 19 contoh positif pada data uji dan mempertahankan seluruh enam temuan lama. Ia juga menghasilkan empat alarm palsu baru dan menghilangkan satu alarm palsu lama. Presisi tetap 66,67%. Belum ada pola yang memenuhi ketiga target sekaligus pada kelompok uji. Kandidat hanya berjalan lewat alat riset di [apps/api/stage1](../../apps/api/stage1). API, basis data, pengaturan aplikasi dan 13 pola lain tetap seperti semula.

[Protokol](PROTOCOL.md) · [Profil terkunci](profile.json) · [Skor lengkap](metrics.csv) · [Keputusan tiap grafik](decisions.csv) · [Kasus salah kedua mesin](errors.csv) · [Tinjauan 13 kesalahan kandidat](review.json) · [Simulasi](activity.csv)

Buka `.local/stage1/BackSketch-Lima.html` pada komputer proyek. Pilih pola dan kelompok, lalu buka **Semua kesalahan** atau **Pola bersamaan**. Penampil memperlihatkan 38 candle, zona masing-masing mesin, acuan, alasan, dan kedua penilaian. Nomor grafik 1–180 berlaku di dalam masing-masing paket baru atau audit. Nilai 38 selalu berarti candle terakhir D. Berkas HTML dan OHLC tetap di folder lokal.

## Hasil uji utama

60 grafik Coinbase SOL/USD harian dengan D pada 8 Februari 2025 sampai 25 September 2026. Tiap grafik memuat lima pertanyaan terpisah. Dari 300 pertanyaan, 19 positif, 241 negatif, 32 dengan sedikitnya satu penilai ragu dan 8 dengan keputusan tegas berlawanan. Sebanyak 260 masuk hitungan. Delapan dari 26 deteksi kandidat berada di 40 pertanyaan tanpa kesepakatan. Kebenaran delapan deteksi itu belum diketahui.

| Pola | Dinilai / 60 | Positif | TP | FP | FN | TN | Presisi | Recall | F1 3.1.5 → kandidat | Acuan cocok / TP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Support Bounce | 39 | 5 | 3 | 1 | 2 | 33 | 75% | 60% | 57,14% → 66,67% | 2/3 |
| Resistance Rejection | 52 | 3 | 2 | 3 | 1 | 46 | 40% | 66,67% | 0% → 50% | 2/2 |
| Resistance Breakout | 56 | 4 | 4 | 1 | 0 | 51 | 80% | 100% | 66,67% → 88,89% | 2/4 |
| Support Breakdown | 55 | 4 | 2 | 0 | 2 | 51 | 100% | 50% | 40% → 66,67% | 2/2 |
| Bullish Retest | 58 | 3 | 1 | 1 | 2 | 54 | 50% | 33,33% | 40% → 40% | 1/1 |
| **Gabungan** | **260/300** | **19** | **12** | **6** | **7** | **235** | **66,67%** | **63,16%** | **42,86% → 64,86%** | **9/12** |

TP berarti pola ditemukan pada hari yang benar. FP adalah alarm palsu, FN pola terlewat, TN penolakan benar. Presisi menjawab berapa banyak deteksi yang benar. Recall menjawab berapa banyak contoh positif yang ditemukan. F1 menyeimbangkan keduanya. Gabungan dihitung dari jumlah kasus. **Semua angka ini mengukur kemiripan bentuk dengan hasil tinjauan visual.** Harga sesudah D, peluang arah, imbal hasil dan transaksi tidak dievaluasi.

Kriteria utama mengharuskan jenis dan tanggal konfirmasi sama. Kolom acuan memeriksa apakah titik yang mendasari keputusan juga sama dengan kedua penilai dalam toleransi satu candle. Untuk pantulan perlu satu titik, penembusan dua titik berbeda, dan retest memerlukan pula candle breakout. Hanya 9 dari 12 kecocokan kandidat lulus pemeriksaan lebih ketat ini, dibanding 3 dari 6 pada versi lama. Dua penilai yang setuju pada nama pola masih dapat menunjuk level berbeda.

### Kekuatan bukti

- Target minimum tiap pola adalah presisi 85%, recall 80%, F1 82%. Sasaran ideal masing-masing 95%, 90%, 92%. Resistance Breakout mendekati target tetapi satu dari lima deteksinya salah. Keempat contoh positif ditemukan, namun hanya dua memakai acuan yang cocok dengan kedua penilai. Support Breakdown memberi dua deteksi benar dan melewatkan dua contoh lain.
- Interval 95% gabungan kandidat adalah 43,75–83,72% untuk presisi, 41,04–80,85% untuk recall dan 48,28–76,92% untuk F1. Selisih F1 +22,01 poin persentase dengan [interval berpasangan](paired.csv) +4,60 hingga +44,45 poin. Wilson digunakan untuk proporsi, bootstrap 1.000 kali per blok kalender 38 hari untuk F1 dan selisih. Blok dengan jendela yang beririsan masih bisa berkorelasi. Interval bersifat deskriptif. Contoh positif per pola hanya tiga sampai lima.
- Jika penilai R digunakan sendiri, F1 kandidat 61,22% pada 283 keputusan tegas. Untuk S sendiri, F1 56,52% pada 274 keputusan. Keduanya lebih rendah dari skor kesepakatan. Khusus Support Bounce, 21 dari 60 penilaian belum memiliki kesepakatan tegas.
- Seluruh [180 grafik baru](new.json) mendapat dua tinjauan AI terpisah, R dan S, dengan urutan berlawanan. Pada [180 grafik lama](audit.json), M/N dan P/Q menyediakan penilaian lama untuk dua pola pertama. T dan U meninjau tiga pola sisanya secara terpisah. Total 360 grafik, 1.800 pasangan grafik dan pola, 3.600 putusan termasuk 720 putusan lama. Mereka berasal dari keluarga model yang sama dan dapat berbagi bias. Belum ada validasi manusia.

## Pemisahan data dan pemilihan parameter

| Kelompok | Grafik | Dinilai | Positif | TP | FP | FN | F1 3.1.5 → kandidat |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pengembangan 2021–22 | 60 | 252 | 14 | 12 | 1 | 2 | 60,00% → 88,89% |
| Validasi 2023–24 | 60 | 256 | 19 | 13 | 0 | 6 | 46,15% → 81,25% |
| Uji 2025–26 | 60 | 260 | 19 | 12 | 6 | 7 | 42,86% → 64,86% |
| ↳ Uji acak | 30 | 129 | 10 | 7 | 3 | 3 | 40,00% → 70,00% |
| ↳ Uji pilihan | 30 | 131 | 9 | 5 | 3 | 4 | 46,15% → 58,82% |
| Seluruh sampel baru, deskriptif | 180 | 768 | 52 | 37 | 7 | 15 | 48,65% → 77,08% |
| Audit lama, deskriptif | 180 | 813 | 59 | 35 | 10 | 24 | 63,64% → 67,31% |

Setiap periode baru berisi 30 tanggal acak dari tanggal yang masih memenuhi syarat dan 30 pilihan berbasis harga mentah di dekat ekstrem atas, ekstrem bawah, atau batas yang baru dilewati. Dua subkelompok uji di tabel merupakan bagian dari 60 grafik uji. Tanggal D baru berbeda dari tanggal audit lama dan tidak ada irisan candle antarperiode baru. Jendela dalam satu periode dan jendela audit lama bisa beririsan. Arsip historis ini sebelumnya tersedia bagi proyek. Angka gabungan 77,08% mencakup data untuk memilih parameter. Gunakan 64,86% sebagai hasil uji historis utama.

[Sebanyak 43 kombinasi pola dan profil](ablation.csv) mencakup sepuluh pilihan untuk setiap aturan selain retest dan tiga untuk retest. Urutan pemilihan menggunakan F1 validasi, jumlah FP yang lebih kecil, F1 pengembangan dan urutan tetap. Profil terkunci sebelum membuka skor uji. [Hash label](sealed.json), hash kode mesin dan hash profil diperiksa saat reproduksi. Tidak ada penyetelan ulang menggunakan kesalahan pada 60 grafik uji.

## Cara lima aturan bekerja

1. **Support Bounce** mencari lembah terdahulu yang sudah terkonfirmasi. Sumbu bawah D menguji zona yang masih utuh dan penutupan kembali di atasnya. Arah datang, pemulihan dan kedalaman sumbu ikut diperiksa.
2. **Resistance Rejection** memakai logika cermin dari puncak. Sumbu atas D menguji resistance dan penutupan kembali di bawah zona.
3. **Resistance Breakout** membutuhkan sedikitnya dua puncak terpisah. Penutupan pertama harus melampaui batas atas, margin dan perubahan minimum. Sumbu saja tidak cukup.
4. **Support Breakdown** memakai syarat sebaliknya di bawah zona dua lembah atau lebih.
5. **Bullish Retest** memakai level serta lebar zona yang terkunci pada Resistance Breakout terkonfirmasi. Sentuhan pertama dalam satu sampai tujuh hari harus bertahan dan menutup di atas zona. Sentuhan gagal mengakhiri peluang itu.

[Kode mesin](../../apps/api/stage1/engine.py) memeriksa ekstrem dengan 1, 2, 3 atau 5 tetangga di kedua sisi. Hanya tetangga yang sudah tutup sebelum D yang bisa dipakai. Pusat zona berada di tengah rentang ekstrem terpilih. Anggota satu kelompok dipisahkan sedikitnya tiga candle. Ukuran volatilitas adalah campuran seimbang median rentang dan rata-rata true range 14 candle sebelumnya. Setengah lebar zona sebesar 0,33 kali ukuran tersebut untuk Support Bounce dan kedua penembusan, 0,25 untuk Resistance Rejection. Retest mewarisi lebar breakout. Skor kekuatan zona hanya untuk mengurutkan kandidat.

### Apa yang perlu diperbaiki pada iterasi baru

[Catatan 13 kasus uji](review.json) ditulis setelah penilaian dan disertakan di penampil. Angka berikut adalah nomor grafik pada paket baru.

| Pola | Alarm palsu | Terlewat | Hal yang perlu diteliti |
|---|---|---|---|
| Support Bounce | 109 | 134, 151 | Doji yang menyentuh kedua sisi, perbedaan acuan dekat dan lama, pivot tepat sebelum D |
| Resistance Rejection | 46, 53, 62 | 162 | Puncak lokal di tengah pergerakan sempit, batas badan dibanding sumbu |
| Resistance Breakout | 32 | — | Puncak kecil yang terlampaui sebelum puncak utama |
| Support Breakdown | — | 13, 37 | Margin penutupan dan lembah yang belum terkonfirmasi |
| Bullish Retest | 157 | 35, 164 | Pemilihan zona saat beberapa kelompok puncak bersaing dan definisi penembusan pertama |

Prioritas perbaikan selanjutnya adalah mengurangi alarm palsu Resistance Rejection, menyepakati definisi level retest dan menyelesaikan ketidaksepakatan Support Bounce. Gunakan 13 kesalahan ini dan tiga deteksi dengan acuan berbeda untuk merumuskan hipotesis pada iterasi berikutnya. Klaim perbaikan memerlukan sampel uji lain.

## Pemutaran berurutan

Arsip Coinbase mencakup 1.989 candle dari 18 Juni 2021 hingga 30 November 2026 dan tiga hari hilang. Mesin mereset konteks pada celah. Hari D adalah tanggal buka UTC, keputusan tersedia pukul 00.00 UTC hari berikutnya. Masukan hanya sampai penutupan D. Waktu pertama terlihat dipisahkan dari konfirmasi. Dari 26 deteksi kandidat pada panel uji, 17 pertama tercatat ketika konfirmasi dan 9 terlihat satu sampai empat hari lebih awal. Jarak tanggal kecocokan TP nol karena protokol memerlukan tanggal persis.

| Pola | 30 hari | 90 hari | 180 hari | 365 hari | Seluruh arsip 3.1.5 → kandidat |
|---|---:|---:|---:|---:|---:|
| Support Bounce | 6 | 22 | 33 | 68 | 168 → 332 |
| Resistance Rejection | 3 | 15 | 31 | 53 | 150 → 239 |
| Resistance Breakout | 0 | 1 | 5 | 10 | 39 → 58 |
| Support Breakdown | 1 | 4 | 5 | 9 | 30 → 54 |
| Bullish Retest | 0 | 1 | 3 | 7 | 20 → 30 |

Angka jendela adalah jumlah konfirmasi kandidat hingga 30 November 2026 dengan riwayat sebelumnya. Jendela 365 hari memuat 364 candle. Frekuensi deteksi meningkat dari 407 menjadi 713 untuk keseluruhan arsip. Ada empat hari dengan beberapa pola searah dan 31 hari dengan arah berlawanan. Setiap pola tetap dicatat sendiri. Tidak tersedia label lengkap harian untuk menghitung laju alarm palsu bulanan.

- [Pemeriksaan waktu](replay.json) memeriksa 78.260 zona dan 1.491 transisi. Dua jalur pemutaran memberikan keluaran identik. Mengganti harga 32 candle terakhir tidak mengubah keputusan sebelumnya. Tidak ditemukan acuan masa depan atau duplikasi identitas. Hasil untuk 328 deteksi dari 13 pola lain diteruskan apa adanya oleh pembanding.
- [Perbandingan konteks](context.csv) menunjukkan untuk kedua mesin, keputusan pada potongan 38 candle dan pada riwayat penuh sama pada seluruh 1.800 kasus. [Skor riwayat penuh](continuous.csv) dan [jurnal status](events.csv) tersedia terpisah. Simulasi ini memakai data arsip.
- [Audit lama](../recognition316/zones/README.md) tetap berguna sebagai pemeriksaan regresi. Pada 180 grafik lama, presisi gabungan turun dari 96,55% ke 77,78% sementara recall naik dari 47,46% ke 59,32%. Ini alasan tambahan menahan aktivasi.

## Reproduksi lokal

Gunakan Python 3.12 dari lingkungan API. Siapkan [arsip V4](../v4/README.md) yang sama, `.local/recognition316/baseline.csv`, panel dan label pendahulu sesuai [panduan audit](../recognition316/RUNBOOK.md). Jika berkas baseline belum ada, jalankan `python -m recognition316.diagnose` di apps/api setelah seluruh input pendahulu tersedia. Perintah berikut menggunakan arsip lokal. Perintah fit menguji apakah proses pemilihan menghasilkan profil terkunci yang sama.

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m stage1.panels
& $py -m stage1.fit
& $py -m stage1.evaluate
& $py -m stage1.history
& $py -m stage1.sensitivity
& $py -m stage1.viewer
& $py -m stage1.ballots prepare
& $py -m pytest -q tests/test_stage1.py
Pop-Location
```

Untuk menjalankan kandidat pada data harian tertutup di Python, gunakan `Live(load_profile())` dari `stage1.engine` dan `stage1.fit`. Konstruktor tanpa parameter memakai profil referensi eksperimen. `push(candle, asof=...)` menerima waktu Unix dalam detik UTC. Gunakan instans terpisah untuk setiap rangkaian. Tidak ada perintah yang mengaktifkan kandidat di server.

### Validasi manusia dan tahap berikutnya

Formulir `.local/stage1/human/A.html` dan `B.html` memuat 180 grafik baru tanpa keputusan mesin, tanggal, atau jawaban pihak lain. Dua orang menilai secara terpisah sebelum membuka penampil hasil. Setiap penilai mengunduh JSON. Jalankan perintah berikut dari apps/api dengan lokasi hasil unduhan masing-masing. Penguncian menolak penggantian berkas oleh jawaban berbeda. Label kosong, ragu dan perbedaan pilihan tetap tidak dinilai. Hasil manusia tersimpan terpisah di `.local/stage1/human/scores.csv`. Belum tersedia jawaban manusia pada saat laporan ini ditulis.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m stage1.ballots lock "$HOME\Downloads\jawaban-A.json"
& $py -m stage1.ballots lock "$HOME\Downloads\jawaban-B.json"
& $py -m stage1.ballots consensus
& $py -m stage1.sensitivity --human
```

Untuk uji prospektif, pertahankan profil terkunci dan arsipkan candle harian Coinbase SOL/USD yang baru ditutup setelah akhir arsip. Tanpa celah sejak 1 Desember 2026, D pertama dengan seluruh 38 candle di luar arsip adalah 7 Januari 2027, tersedia 8 Januari pukul 00.00 UTC. Tetapkan tanggal dan jumlah sampel sebelum membuka keputusan mesin. Pisahkan data ini dari paket uji historis. Uji tersebut belum dapat dilakukan pada tanggal laporan.

**Pembagian berikutnya hanya peta jalan.** Tahap 2 mencakup Bearish Retest, Bullish dan Bearish Engulfing, Bullish dan Bearish Pin Bar. Tahap 3 mencakup Double Bottom, Double Top, Triple Bottom dan Triple Top. Tahap 4 mencakup Inverse Head & Shoulders, Head & Shoulders, Ascending Triangle dan Descending Triangle. Fokus saat ini tetap lima pola tahap 1.
