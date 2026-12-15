# HS-08 · Kualitas kandidat Head & Shoulders

16 Desember 2026 WIB · [Laporan visual](../../../output/pdf/BackSketch-HS-08.pdf) · [Protokol sebelum replay](PROTOCOL.md) · [Detector](../../../apps/api/shoulders/hs08/detector.py) · [Keputusan](decisions.csv) · [Metrik](metrics.csv)

**Kedua pola belum mencapai syarat presisi ≥85%, recall ≥80% dan F1 ≥82% sekaligus pada panel pasar pembanding.** Di sampel HS-07, satu Inverse tambahan terdeteksi di ABT. Perubahan itu sudah terjadi ketika timing HS-07 digabung dengan filter HS-06. Skor kualitas mengubah pilihan pivot di satu grafik tanpa mengubah keputusan biner pada tanggal acuan. Belum ada alasan untuk mempromosikan skor sebagai syarat produksi.

## Perbandingan utama pada 59 grafik

Kedua versi memakai [grafik yang sama](../hs07/panel.csv) untuk dua jenis pola. Deteksi benar mensyaratkan jenis dan tanggal D yang sesuai. Setiap grafik memiliki satu label per jenis dan satu keputusan biner di D. Label tidak digeser. Penutupan hari D tersedia pada awal hari UTC berikutnya. Arah harga sesudah pola tidak masuk skor atau pengujian ini.

| Pola | Versi | TP | FP | FN | TN | Presisi | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| HS | HS-07 | 8 | 2 | 5 | 44 | 80,00% | 61,54% | 69,57% |
| HS | HS-08 | 8 | 2 | 5 | 44 | 80,00% | 61,54% | 69,57% |
| Inverse | HS-07 | 8 | 3 | 8 | 40 | 72,73% | 50,00% | 59,26% |
| Inverse | HS-08 | 9 | 3 | 7 | 40 | 75,00% | 56,25% | 64,29% |

F1 Inverse naik 5,03 poin persentase. Wilson 95% untuk HS-08 memberi rentang presisi 49,02–94,33% dan recall 35,52–82,29% pada HS, serta presisi 46,77–91,11% dan recall 33,18–76,90% pada Inverse. Interval ini deskriptif dan tidak mengoreksi korelasi antar-aset atau tanggal. Kenaikan satu kasus belum membuktikan perbaikan yang konsisten.

## Panel lengkap 184 grafik

Panel lengkap mencakup 59 grafik di atas ditambah 125 grafik pilot yang sudah pernah dipakai. Semua 13 positif HS dan 16 positif Inverse sudah ada di sampel kecil. Karena itu, tambahan data menguji alarm keliru dan sensitivitas terhadap proporsi negatif. Kedua panel tidak boleh dijumlahkan atau dianggap independen.

| Pola | Versi | TP | FP | FN | TN | Presisi | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| HS | HS-07 | 8 | 5 | 5 | 155 | 61,54% | 61,54% | 61,54% |
| HS | HS-08 | 8 | 4 | 5 | 156 | 66,67% | 61,54% | 64,00% |
| Inverse | HS-07 | 8 | 5 | 8 | 153 | 61,54% | 50,00% | 55,17% |
| Inverse | HS-08 | 9 | 6 | 7 | 152 | 60,00% | 56,25% | 58,06% |

Wilson 95% untuk presisi HS-08 di panel ini adalah 39,06–86,19% pada HS dan 35,75–80,18% pada Inverse. Rentang recall sama dengan sampel kecil. Sebanyak 11 label ragu HS dan 10 Inverse dikeluarkan termasuk lima sinyal HS dan dua Inverse di masing-masing versi. Seluruh FP akhir pada panel ini terjadi pada grafik kategori challenge.

### Perubahan yang menentukan

| Grafik | Label pilot | HS-07 → HS-08 | Penjelasan |
|---|---|---|---|
| ABT, 18 Oktober 2024, Inverse | Positif | Terlewat → terdeteksi | Cabang inverse lama menerima lima pivot tanpa dukungan skala swing. Skor 66,61. |
| APT, 10 Maret 2025, HS | Negatif | Alarm keliru → tertolak | Ketiga susunan gagal filter HS-06. Skor di atas ambang tidak dapat membatalkan penolakan. |
| ACS, 20 Oktober 2024, Inverse | Negatif | Tertolak → alarm keliru | Kandidat lolos cabang inverse lama, sementara cabang swing menolaknya. Skor tinggi 84,31 tidak menjamin kecocokan. |

ABT masuk sampel kecil. APT dan ACS di tabel hanya masuk panel lengkap. APT juga memiliki kasus positif lain pada tanggal berbeda. Pada sampel kecil, 6 dari 8 TP HS dan 6 dari 9 TP Inverse HS-08 bertepatan dengan tembus mentah pertama menurut pivot terpilih. Dua HS dan tiga Inverse baru dikonfirmasi sehari kemudian. HS-07 mencatat 6 dan 5 TP dengan lag nol. Kesesuaian hari label belum membuktikan ketepatan lima pivot, karena label AI tidak memuatnya.

## Bagian yang berpengaruh

[Kontrol dan ablation](metrics.csv) memakai definisi tanggal yang sama. Nilai tabel adalah F1. Profil pembanding tetap dipisahkan dari HS-08.

| Metode | HS 59 | Inverse 59 | HS 184 | Inverse 184 |
|---|---:|---:|---:|---:|
| HS-07 asli | 69,57% | 59,26% | 61,54% | 55,17% |
| Mix, timing HS-07 dan filter HS-06 | 69,57% | 64,29% | 64,00% | 58,06% |
| Rank, tambah peringkat tanpa ambang | 69,57% | 64,29% | 64,00% | 58,06% |
| HS-08, tambah ambang 55 | 69,57% | 64,29% | 64,00% | 58,06% |
| Wide, diagnosis pivot diperluas | 69,57% | 64,29% | 64,00% | 58,06% |

Perbandingan per grafik memastikan hasil biner Mix, Rank, HS-08 dan Wide identik di D di seluruh panel pasar pembanding. Satu perubahan pivot antara Mix dan Rank terjadi di ANKR tanggal 18 April 2025. Susunan dengan pivot kedua tanggal 4 April memperoleh 74,81 dan mengungguli susunan tanggal 3 April yang memperoleh 68,57. Kedua susunan mempunyai kepala dan tanggal sinyal sama. Tidak tersedia anotasi pivot untuk memutuskan apakah pemilihan ini lebih tepat.

### Skor dan pemisahan positif dari negatif

HS-08 memanggil `hs07.retimed` dan `Candidate.passes` dari jalur HS-06 tanpa mengubah ambang keduanya. Satu susunan dapat diajukan lebih dari satu jalur, termasuk cabang inverse lama dengan pengecualian retracement aslinya. Penyatuan pivot mempertahankan seluruh jalur yang mengizinkan. Skor hanya menentukan pilihan di antara kandidat yang lulus minimal satu jalur. Bobot terpilih adalah bentuk 20, keseimbangan durasi 30, kebersihan lintasan 15, tren awal 10, kekuatan tembus 5 dan dukungan skala 20. [Rumus dan aturan tie](PROTOCOL.md) merupakan usulan tim. Skor berada di rentang 0–100 dan tidak mengukur probabilitas atau arah harga.

[Jejak kandidat](proposals.csv) menyimpan komponen, score, jalur dan status seleksi per susunan. [Pemeriksaan kualitas](quality.csv) membandingkan skor tertinggi setiap grafik setelah filter pada D, sebelum ambang dan penguncian kepala. Grafik tanpa kandidat di tahap itu tidak ikut. Hitungan berikut memakai panel lengkap.

| Pola | Positif / negatif dengan kandidat | Median positif | Median negatif | Pasangan dengan skor positif lebih tinggi |
|---|---:|---:|---:|---:|
| HS | 8 / 4 | 78,50 | 80,14 | 18/32 atau 56,25% |
| Inverse | 10 / 7 | 70,58 | 76,97 | 20/70 atau 28,57% |

Setiap grafik positif dibandingkan dengan setiap grafik negatif. Seri mendapat setengah poin dan pasangan tidak independen. Metrik ini hanya menguji urutan skor antargrafik yang menghasilkan kandidat. Seluruh kandidat yang lolos filter di D pada panel pembanding juga lolos ambang. Sinyal Inverse benar di INJ hanya mendapat 55,57, sedangkan alarm keliru GODS mendapat 86,72. Menaikkan ambang dapat membuang kasus yang benar lebih dulu.

## Mengapa target masih terhambat

[Cakupan per tahap](coverage.csv) dihitung sebelum dan sesudah filter, ambang skor serta deduplikasi kepala pada panel kecil.

| Tahap | HS positif / negatif terpicu | Inverse positif / negatif terpicu |
|---|---:|---:|
| Timing HS-07 | 10 / 5 | 12 / 6 |
| Filter HS-06 | 8 / 2 | 10 / 3 |
| Skor ≥55 | 8 / 2 | 10 / 3 |
| Kepala belum terkunci | 8 / 2 | 9 / 3 |

Untuk recall ≥80% diperlukan 11/13 HS dan 13/16 Inverse. Pada jumlah minimal itu, presisi ≥85% membatasi FP menjadi satu HS dan dua Inverse. Dengan kandidat yang lulus filter, batas atas recall sebelum deduplikasi hanya 8/13 dan 10/16. Bahkan jika tidak ada FP, batas atas F1 masing-masing 76,19% dan 76,92%. **Mengubah skor saja tidak bisa memenuhi target pada panel ini.**

- HS kehilangan KSM, APT dan ARPA sebelum filter. BCH dan AAVE tertahan di filter.
- Inverse kehilangan LINK, XRP, BIGTIME dan EGLD sebelum filter. MANA dan ZEN gagal filter. ZRX 13 September 2024 memperoleh 71,09 tetapi kepala tanggal 6 September sudah dikunci sehari sebelumnya.
- Pada diagnosis Wide, penambahan pivot mentah dan perluasan jarak puncak memunculkan kandidat untuk KSM dan ARPA. Keduanya gagal filter. Di panel lengkap, grafik negatif yang mendapat kandidat sebelum filter naik dari 12 ke 16 pada HS dan 15 ke 18 pada Inverse. Tidak ada perubahan keputusan akhir. Profil utama tetap memakai ruang pencarian lama.

## Kalibrasi, kestabilan dan regresi

Hanya 88 grafik v2 development dari 44 aset sebelum 1 Juni 2024 yang digunakan untuk memilih parameter. Sebanyak 81 label pasti HS dan 84 Inverse dinilai. [Grid](grid.csv) berisi 30 kombinasi. [Profil](profile.json) dan [segel](profile.sha256) dikunci sebelum replay. Kedua versi pada development mencapai presisi 100%, recall 91,67% dan F1 95,65% pada HS serta 100% untuk ketiga metrik Inverse. Angka ini tidak dipakai sebagai bukti kelulusan.

Pada development, ambang 55 menolak satu alarm HS untuk MANA pada 9 Oktober 2023 dengan skor 52,44. Tidak ada negatif Inverse yang lolos filter untuk menguji skor di dev. Dalam [44 putaran pengeluaran satu aset](folds.csv), 43 memilih profil yang sama. Tanpa MANA, profil seimbang berambang nol terpilih dan alarm MANA muncul kembali saat aset itu dinilai. [Hasil per aset yang dikeluarkan](oof.csv) untuk HS menjadi 11 TP, satu FP dan satu FN. Uji ini menilai pemilihan profil tambahan, karena baseline pernah melihat development.

Pada stress sintetis seed 151209 dengan 15 kasus positif dan 15 negatif per jenis, HS turun dari 12 ke 10 TP tanpa FP. F1 turun dari 88,89% ke 80,00%. Dua kasus kemiringan neckline yang sebelumnya diterima HS-07 gagal di filter lama. Inverse tetap 10 TP tanpa FP dan F1 80,00%. Ini hasil negatif yang perlu ditindaklanjuti secara terpisah dari pasar.

## Data, verifikasi dan reproduksi

- Sumber lokal terverifikasi Coinbase USD 1D, 38 candle tertutup berurutan per grafik. Sampel 59 grafik dari 50 aset, seed 707, tanggal D dari 2 Agustus 2024 hingga 2 September 2026. Panel lengkap 184 grafik dari 97 aset, tanggal D dari 9 Juli 2024 hingga 19 November 2026. Tidak ada tumpang tindih aset-hari antargrafik dev dan panel pasar. Seluruh label pasar berasal dari pilot AI yang pernah dipakai. Uji final independen tidak dibuka.
- [Bukti replay](proof.json) mencatat commit `d28642e` dalam working tree dengan perubahan lokal, versi Python dan NumPy, lockfile, checksum sumber dan keluaran, seed, cutoff dan identitas data. Sebanyak 354 baris HS-07 cocok dengan arsip, meliputi 176 baris development, 118 sampel pembanding dan 60 sintetis. Pemeriksaan ini mencakup label, keputusan HS-07, pivot HS-07, jumlah kandidat dan keputusan kontrol timing.
- [Riwayat sinyal sampel kecil](events.csv) mencakup hari konteks. Uji prefix dan perubahan suffix pada 35 sinyal HS-07 serta 33 sinyal HS-08 tidak mengubah sinyal terdahulu. Bila sinyal muncul tepat pada akhir seri, satu candle buatan ditambahkan khusus untuk pemeriksaan suffix. Tidak ada duplikasi kepala per jenis. Sampel pembanding hanya memberi skor pada hari terakhir setiap grafik.
- [Waktu eksekusi](timing.csv) untuk 59 grafik pada 10 putaran bergantian setelah satu pemanasan menghasilkan median/p95 lokal 341,8/377,6 ms untuk HS-07 dan 360,3/373,6 ms untuk HS-08. Ini waktu komputasi dua jenis pada batch yang sama, tanpa pembacaan data. Tidak cukup bukti untuk menyimpulkan versi mana lebih cepat.
- Enam uji komponen awal lulus. Hasil akhir **114 tes lulus dan 2 dilewati** karena arsip privat forensik T41 tidak tersedia. Ruff check dan format lulus pada tujuh berkas HS-08.

Perintah berikut dijalankan dari `apps/api` dengan virtual environment proyek dan Git di PATH. Kalibrator memverifikasi segel bila sudah tersedia. Benchmark memerlukan cache privat dan menulis ulang keluaran HS-08, termasuk waktu eksekusi yang dapat berubah.

```powershell
python -m shoulders.hs08.calibrate
python -m shoulders.hs08.benchmark
python -m pytest -q shoulders tests/test_t41_forensics.py tests/test_recognition316.py -rs
ruff check shoulders/hs08
ruff format --check shoulders/hs08
```

## Keputusan riset

Pertahankan Mix sebagai pembanding sederhana untuk eksperimen selanjutnya. Bukti peningkatan dari skor belum cukup. Prioritaskan pemeriksaan kandidat yang gugur sebelum dinilai dan alarm keliru dengan skor tinggi. Dua penilai perlu bekerja terpisah, menandai lima pivot, hari penembusan pertama dan tanggal konfirmasi tanpa melihat prediksi. Gunakan kontrol negatif, termasuk hari tanpa sinyal, dan blok yang belum pernah dipakai untuk klaim final. [Lembar penilai A](../review/penilai-A.csv) dan [lembar penilai B](../review/penilai-B.csv) masih kosong. Tidak ada perubahan ke aplikasi, jalur sketsa maupun parameter baseline.
