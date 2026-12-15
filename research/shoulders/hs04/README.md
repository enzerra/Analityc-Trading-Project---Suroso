# HS-04 · Deteksi Head & Shoulders dan Inverse

**15 Desember 2026. Kedua pola belum mencapai standar 85/80/82 pada panel pembanding.** HS-04 memperbaiki F1 Inverse dengan mengorbankan presisi HS biasa. Pertahankan HS-02 dan HS-03 sebagai pembanding. Belum ada dasar untuk mengganti metode aktif aplikasi. [Laporan visual tiga halaman](../../../output/pdf/BackSketch-HS-04.pdf) · [Protokol sebelum pengujian](PROTOCOL.md) · [Kode penelitian](../../../apps/api/shoulders/hs04/)

## Hasil utama

Panel utama mempertahankan 184 grafik Coinbase USD 1D dari 97 aset pada studi HS-03, terdiri atas v2 test dan 314. Tanggal akhir berkisar 9 Juli 2024 sampai 19 November 2026. Setiap mesin berjalan dari awal grafik 38 hari yang sama. Satu keberhasilan mensyaratkan jenis dan tanggal D tepat. Sinyal sehari lebih awal atau lebih lambat tidak diberi kredit pada D.

| Pola | Versi | TP | FP | FN | TN | Presisi | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| HS | HS-02 | 9 | 6 | 4 | 154 | 60,00% | 69,23% | **64,29%** |
| HS | HS-03 | 7 | 2 | 6 | 158 | **77,78%** | 53,85% | 63,64% |
| HS | HS-04 | 8 | 7 | 5 | 153 | 53,33% | 61,54% | 57,14% |
| Inverse | HS-02 | 6 | 11 | 10 | 147 | 35,29% | 37,50% | 36,36% |
| Inverse | HS-03 | 5 | 7 | 11 | 151 | 41,67% | 31,25% | 35,71% |
| Inverse | HS-04 | 8 | 9 | 8 | 149 | **47,06%** | **50,00%** | **48,48%** |

Target pengguna berlaku bersamaan pada masing-masing pola dengan presisi ≥85%, recall ≥80%, F1 ≥82% pada pasar independen. Dari 13 HS dan 16 Inverse positif di panel ini, recall memerlukan setidaknya 11 dan 13 TP. Tepat pada jumlah tersebut, presisi membolehkan maksimal 1 dan 2 FP. Selisih dari HS-04 masih besar.

**Cakupan.** Ada 173 label tegas HS dan 174 Inverse. Sebelas label ragu HS dan sepuluh Inverse dikeluarkan, termasuk empat sinyal HS-04 untuk masing-masing jenis. Semua positif berasal dari kelompok challenge yang dipilih untuk memperbanyak bentuk langka. Pada 80 grafik acak per jenis tidak ada positif berlabel maupun sinyal HS-04. Recall kelompok acak tidak terdefinisi. Angka presisi gabungan tidak mewakili frekuensi alami pasar.

**Batas bukti.** Seluruh panel adalah regresi eksploratif dan sudah pernah digunakan dalam proyek. Kesalahan HS-03 terlihat sebelum perancangan HS-04. Label lintas aset memakai pilot AI lama. Panel pembanding dikeluarkan dari pemilihan parameter, tetapi tidak memenuhi syarat uji independen. Uji final tidak dibuka.

### Ketidakpastian

| Jenis HS-04 | Wilson 95% presisi | Wilson 95% recall | Selisih F1 vs HS-03 | Interval 95% selisih | Selisih F1 vs HS-02 |
|---|---:|---:|---:|---:|---:|
| HS | 30,1–75,2% | 35,5–82,3% | −6,49 pp | −21,78 hingga +10,33 pp | −7,14 pp |
| Inverse | 26,2–69,0% | 28,0–72,0% | +12,77 pp | −2,43 hingga +31,09 pp | +12,12 pp |

pp berarti poin persentase. [Bootstrap berpasangan per aset](paired.csv) memakai 5.000 pengulangan, seed 41503, sebanyak 96 aset HS dan 95 aset Inverse dengan label tegas. Semua interval selisih mencakup nol. Korelasi lintas aset di tanggal yang sama masih mungkin. Kenaikan Inverse belum dapat digeneralisasi.

## Apa yang berubah

Semua angka di bawah merupakan hipotesis tim. [Detector HS-04](../../../apps/api/shoulders/hs04/detector.py) hanya memakai close yang sudah ditutup sampai D. Tanda close dicerminkan untuk Inverse. Lima pivot pada indeks a, b, c, f, e berturut-turut mewakili bahu kiri, lembah pertama, kepala, lembah kedua dan bahu kanan. H adalah selisih kepala dan lembah lebih rendah. Semua jarak harga dinyatakan dalam satuan H.

1. **Adaptive neckline confirmation.** Garis lurus tetap melalui b dan f. Zona sama dengan 0,50 kali median perubahan absolut close dari lima hari sebelum a sampai e, dibatasi 0,02–0,15 H. Zona tidak berubah sesudah e. Pada tembus mentah pertama, langkah minimal 0,10 H dari jarak sisi asal minimal 1,5 kali zona dapat langsung mengonfirmasi. Tiga langkah berturut yang masing-masing setidaknya setengah median perubahan dan minimal 0,05 H juga cukup bila sudah tembus 0,05 H. Selain itu harus mencapai batas zona. Penetrasi dangkal boleh menunggu paling lama dua hari, selama close dan jarak tembus terus menguat. Kembali ke sisi asal membatalkan susunan itu. Tidak ada pemunduran tanggal. Jalur ini dapat mengonfirmasi setelah tembus mentah pertama sehingga hasil aturan ketat juga dilaporkan.
2. **Toleransi noise.** Batas awal riak terbesar 0,20 H menjadi 0,35 H bila tren ≥0,30 H, depth ≥0,18, tilt ≤0,25 H dan salah satu ukuran beda bahu ≤0,12 H. Ujung ruas harus tetap ekstrem, retracement maksimum 60% panjang vertikal ruas dan total gerak berlawanan maksimum 0,50 H per ruas.
3. **Keseimbangan bahu.** Gunakan 65% selisih absolut tinggi mentah ditambah 35% selisih absolut tinggi terhadap lembah masing-masing. Batas gabungan 0,22 H dengan batas absolut 0,32 H. Beda tinggi kedua lembah maksimum 0,45 H. Tren lemah atau bahu dangkal memerlukan syarat lebih ketat.
4. **Pemilihan.** Maksimal 38 candle berurutan, reset saat gap, batas tunggu setelah bahu kanan 1,5 kali jarak kepala ke bahu kanan. Urutan kualitas dan pemecah seri deterministik mengikuti HS-03. Satu sinyal per kepala dan jenis, paling banyak satu per D dan jenis. Sinyal lama tidak ditimpa. Tidak ada pencarian template terhadap dirinya sendiri.

[Grid 18 profil](grid.csv) memakai 88 grafik dev dari 44 aset sebelum 1 Juni 2024. Prioritasnya adalah rasio metrik terlemah terhadap target, lalu minimum F1 dan minimum presisi. [Profil 10](profile.json) terpilih lagi 43 dari 44 kali ketika [satu aset dikeluarkan](stability.csv). Profil dan sumber dikunci sebelum replay. Tidak ada pemilihan ulang setelah hasil pasar atau arah diketahui.

## Ablation dan contoh konkret

| Varian | HS TP / FP / FN | F1 HS | Inverse TP / FP / FN | F1 Inverse |
|---|---:|---:|---:|---:|
| HS-04 lengkap | 8 / 7 / 5 | 57,14% | 8 / 9 / 8 | 48,48% |
| Konfirmasi tetap HS-03 | 8 / 6 / 5 | 59,26% | 6 / 9 / 10 | 38,71% |
| Adaptif, wajib tembus mentah pertama di D | 8 / 6 / 5 | 59,26% | 6 / 9 / 10 | 38,71% |
| Tanpa tambahan toleransi noise | 8 / 6 / 5 | 59,26% | 5 / 8 / 11 | 34,48% |
| Batas bahu dan tilt HS-03 | 7 / 4 / 6 | 58,33% | 8 / 8 / 8 | 50,00% |

Setiap varian mengubah satu komponen dari HS-04. Efek dapat bertumpang tindih. Tabel ini tidak digunakan untuk mengganti profil terkunci.

- Konfirmasi yang menunggu satu hari menambah dua TP Inverse pada FET 29 Juni 2025 dan INJ 10 November 2025 dibanding aturan ketat. Keduanya mendapat kredit karena konfirmasi terjadi tepat di D berlabel. Pada HS, penantian satu hari menambah FP ALICE 13 Juli 2026. Semua deteksi lain dengan label tegas terjadi pada hari tembus mentah pertama.
- Dibanding HS-03, HS-04 mempertahankan seluruh TP utama dan memperoleh HS pada BCH serta Inverse pada INJ, OP dan ABT. Tambahan FP sebanyak lima HS dan dua Inverse mengurangi manfaat tersebut. Pada XRP 3 November 2025, label positif Inverse terlewat dan mesin menandai HS yang berlabel negatif.
- Dibanding batas bahu HS-03 dalam ablation, perubahan keseimbangan hanya menambah satu TP HS dan empat FP lintas kedua jenis. Perbaikan berikutnya perlu menilai apakah biaya FP ini sepadan dengan tambahan deteksi, menggunakan label baru. Aturan yang lebih longgar secara seragam berisiko merugikan HS.

## Panel terpisah

| Panel | Jenis | F1 HS-02 | F1 HS-03 | F1 HS-04 |
|---|---|---:|---:|---:|
| Dev, kalibrasi | HS | 52,63% | 80,00% | 90,91% |
| Dev, kalibrasi | Inverse | 75,00% | 80,00% | 94,12% |
| v2 test | HS | 66,67% | 54,55% | 57,14% |
| v2 test | Inverse | 44,44% | 42,86% | 58,82% |
| 314 | HS | 61,54% | 72,73% | 57,14% |
| 314 | Inverse | 26,67% | 28,57% | 37,50% |
| 315, regresi lama | HS | 66,67% | 66,67% | 66,67% |
| 315, regresi lama | Inverse | 66,67% | 75,00% | 66,67% |
| SOL T35 | HS | 100% | 100% | 66,67% |
| SOL T35 | Inverse | 66,67% | 66,67% | 66,67% |
| Stress sintetis | HS | 97,44% | 92,18% | 95,29% |
| Stress sintetis | Inverse | 98,73% | 90,71% | 93,05% |
| Extra sintetis | HS | 93,02% | 71,43% | 92,31% |
| Extra sintetis | Inverse | 93,42% | 75,38% | 92,36% |

HS-04 pada dev mencatat presisi 100% untuk kedua pola dengan recall 10/12 HS dan 8/9 Inverse. Keunggulan di data kalibrasi tidak bertahan di luar dev. Pada bahu tidak seimbang di extra sintetis, HS-04 menemukan 37/40 di tiap pola dibanding 1/40 dan 4/40 untuk HS-03. Hasil sintetis tidak digunakan sebagai bukti generalisasi pasar.

## SOL/USD dan backtest arah

Pengenalan SOL CoinGecko memakai blok 2022–2024 dan 2025 sesuai T35. Label mencakup 8 hari HS dan 9 hari Inverse. HS-04 menemukan HS 19 April 2023 dan Inverse 2 Maret 2025. Inverse 29 Agustus 2023 tetap terlewat. Tidak ada FP pada negatif berlabel. Empat sinyal HS dan sepuluh Inverse muncul pada tanggal tanpa label.

**Kasus 7 Maret 2025.** HS-02 dan HS-03 menandai HS pada D yang benar. Dengan pivot identik, zona HS-04 sebesar 10,14% H. Jarak di bawah garis leher baru 4,35% pada 7 Maret, 9,55% pada 8 Maret dan 37,04% pada 9 Maret. HS-04 mengonfirmasi dua hari terlambat. Tanggal 7 tetap FN, tanggal 9 tidak berlabel. Pengecekan lintas penyedia pada seri kontinu menunjukkan 4 dari 5 tanggal HS gabungan dan 11 dari 13 Inverse muncul di kedua penyedia. [Kesamaan penyedia](crosscheck.csv) tidak membuktikan label.

[Backtest arah](direction.csv) memakai seri kontinu, acuan close D dan target 7/14/30 hari kalender. HS menguji penurunan, Inverse kenaikan. Penyebut hanya mencakup target tersedia, harga tetap berarti gagal arah. Baseline semua hari mensyaratkan 11 candle berurutan hingga D dan target tersedia. Tidak ada konflik atau return nol pada sinyal. Satu target 30 hari HS-02 belum tersedia. [Peristiwa terperinci](events.csv) memuat waktu tersedia, pivot dan hasil.

| Model | Jenis | 7 hari | 14 hari | 30 hari |
|---|---|---:|---:|---:|
| HS-02 | HS | 8/16 | 9/16 | 7/15 |
| HS-03 | HS | 3/3 | 3/3 | 3/3 |
| HS-04 | HS | 4/5 | 3/5 | 3/5 |
| Semua hari | Turun | 745/1.432 | 733/1.425 | 717/1.409 |
| HS-02 | Inverse | 6/16 | 8/16 | 10/16 |
| HS-03 | Inverse | 3/7 | 3/7 | 4/7 |
| HS-04 | Inverse | 7/11 | 6/11 | 8/11 |
| Semua hari | Naik | 687/1.432 | 691/1.425 | 692/1.409 |

Pada 30 hari, 8/11 Inverse memiliki interval Wilson 95% sebesar 43,4–90,3%. Sampel kecil dan horizon dapat beririsan. Angka arah terpisah dari pengenalan pola.

## Reproduksi

- [Bukti dan checksum](proof.json) mencatat Python, NumPy, commit `d28642e`, working tree dengan perubahan lokal, lockfile, data, sumber dan keluaran. [Segel HS-04](profile.sha256) melindungi profil dan keputusan kalibrasi. Data berasal dari cache lokal terverifikasi yang sama dengan [HS-03](../hs03/README.md). Tidak ada unduhan atau pemakaian kredit data baru. Cutoff sumber Coinbase 30 November 2026 UTC. T35 selesai 1 Januari 2026 pukul 00.00 UTC dengan 1.460 candle. Gap 23 Mei 2022 tidak diisi.
- [Keputusan dan pivot](decisions.csv) memuat indikator varian, jarak tembus, zona, noise dan lag hari. [Metrik](metrics.csv) mencakup semua subkelompok. Sebanyak 2.159 baris acuan lama cocok untuk kedua baseline, termasuk label, keputusan dan pivot. Uji prefix dan perubahan suffix pada 16 kejadian CoinGecko serta 17 Coinbase tidak menemukan sinyal HS-04 yang berubah. Ini batas cakupan pengujian look-ahead.
- [Waktu lokal](timing.csv) untuk kedua tipe dalam empat tahun, satu pemanasan dan 20 pengulangan bergiliran. Median dan p95 masing-masing 273,1 dan 507,8 ms untuk HS-02, 111,1 dan 217,1 ms untuk HS-03, serta 133,8 dan 236,8 ms untuk HS-04. Waktu tidak mencakup I/O atau evaluasi arah.
- Percobaan awal memperlihatkan dua ekspektasi fixture yang salah untuk ambang tetap dan satu pola sintetis bertahap yang gagal. Fixture dikoreksi dan jalur tiga langkah ditambahkan sebelum kalibrasi. Setelah itu pemeriksaan gabungan menghasilkan 67 tes lulus, 2 tes forensik T41 dilewati karena arsip privat tidak tersedia. Ruff check dan format lulus untuk tujuh berkas HS-04.

Dari `apps/api` dalam virtual environment proyek dengan Git tersedia. Kalibrator memverifikasi segel bila profil sudah ada. Benchmark memerlukan cache privat dan menulis ulang keluaran HS-04 termasuk waktu mesin.

```powershell
python -m shoulders.hs04.calibrate
python -m shoulders.hs04.benchmark
python -m pytest -q shoulders tests/test_t41_forensics.py tests/test_recognition316.py -rs
ruff check shoulders/hs04
ruff format --check shoulders/hs04
```

Untuk menguji standar secara independen, siapkan periode SOL/USD 1D yang belum terpapar dengan seluruh konteks 38 hari dalam blok itu. Bekukan cakupan sebelum menghitung skor. Dua penilai perlu menandai semua hari yang layak termasuk tanpa sinyal, kedua pola, tanggal konfirmasi dan lima pivot positif tanpa prediksi atau candle sesudah D. Gunakan [panduan dan formulir lama](../review/README.md) dengan profil HS-04 terkunci. Catat tembus mentah dan konfirmasi tegas secara terpisah untuk kajian waktu. Jangan menggeser tanggal label lama atau memilih salah satunya setelah melihat prediksi.
