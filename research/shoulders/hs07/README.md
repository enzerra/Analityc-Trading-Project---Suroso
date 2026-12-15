# HS-07 · Timing konfirmasi dan filter pada sampel kecil

15 Desember 2026 · [Laporan PDF](../../../output/pdf/BackSketch-HS-07.pdf) · [Protokol awal](PROTOCOL.md) · [Panel terkunci](panel.csv) · [Kode riset](../../../apps/api/shoulders/hs07/) · [Metrik lengkap](metrics.csv)

**HS-07 meningkatkan F1 kedua pola pada 59 grafik pembanding. Keduanya masih di bawah target 85/80/82.** HS bertambah satu deteksi benar bersih. Inverse mempertahankan jumlah deteksi benar dan menghindari satu alarm keliru. Variasi timing baru dengan filter lama memberi hasil Inverse paling baik di sampel ini. HS-07 tetap profil riset. Aplikasi, metode sketsa dan baseline sebelumnya tidak berubah.

## Hasil pembanding utama

| Pola | Versi | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| HS | HS-06 | 7 | 2 | 6 | 44 | 77,78% | 53,85% | 63,64% |
| HS | HS-07 | 8 | 2 | 5 | 44 | **80,00%** | **61,54%** | **69,57%** |
| Inverse | HS-06 | 8 | 4 | 8 | 39 | 66,67% | 50,00% | 57,14% |
| Inverse | HS-07 | 8 | 3 | 8 | 40 | **72,73%** | 50,00% | **59,26%** |

Delta F1 dihitung dari proporsi tanpa pembulatan. HS bertambah 5,93 poin persentase dan Inverse 2,12 poin. Interval Wilson 95% HS-07 untuk presisi dan recall pada HS berturut-turut 49,02–94,33% dan 35,52–82,29%. Pada Inverse rentangnya 43,44–90,25% dan 28,00–72,00%. Ini interval deskriptif per proporsi, tanpa koreksi korelasi antar-aset atau hari. Perubahan satu kasus tidak cukup untuk menyimpulkan perbaikan yang konsisten.

Untuk melewati recall 80% di panel ini dibutuhkan setidaknya 11/13 HS dan 13/16 Inverse. Pada jumlah TP minimum itu, maksimal satu FP HS dan dua FP Inverse agar presisi ≥85%. Ketiga syarat termasuk F1 ≥82% dinilai bersamaan per jenis, tanpa pembulatan. **Dengan seluruh kandidat HS-07 pada D sekalipun, batas atas recall hanya 10/13 HS dan 12/16 Inverse.** Mengendurkan filter saja tidak akan menutup kekurangan.

## Data dan batas klaim

- Saya memilih seluruh 29 grafik dengan satu label positif dan label lain negatif yang pasti dari arsip pilot v2 test dan 314. Sepuluh negatif acak dan 20 negatif challenge diambil dari grafik dengan dua label negatif, menurut urutan hash tetap dengan seed 707. Prediksi tidak menentukan pemilihan. Setiap grafik dipakai untuk dua pola pada seluruh varian. Total 46 negatif HS dan 43 negatif Inverse. Sampel terdiri atas 31 grafik v2 test dan 28 grafik 314 dari 50 aset Coinbase USD 1D, masing-masing 38 candle berurutan. Tanggal akhir grafik antara 2 Agustus 2024 dan 2 September 2026 UTC.
- Ini sampel kecil dengan proporsi positif lebih tinggi dari [panel 184 grafik sebelumnya](../hs06/README.md). Angka HS-06 dihitung kembali pada **59 grafik yang sama**. Pada sampel ini HS-06 memiliki dua FP HS dan empat FP Inverse. Pada 184 grafik sebelumnya ada empat dan delapan. Perbedaan presisi antarukuran sampel tidak menunjukkan perubahan detector. Semua alarm keliru akhir ada di kelompok challenge.
- Periode sudah dilihat, label dibuat AI dan [audit HS-06](../hs06/recovery.csv) memotivasi hipotesis timing. Tidak ada label independen untuk susunan pivot. Uji ini mengukur kecocokan jenis dan tanggal dengan label pilot. Tidak ada pergeseran tanggal, kredit D±1, pembukaan data final atau penyetelan setelah melihat hasil. Harga sesudah D, return dan akurasi arah tidak dipakai.
- [Keputusan](decisions.csv) berisi satu baris per grafik dan jenis dengan hasil keempat varian. [Jejak kandidat](proposals.csv) memuat bentuk pada D yang melewati garis dan bergerak searah, termasuk alasan seleksi, nilai filter dan lag. [Riwayat sinyal](events.csv) memisahkan tembus mentah, tanggal sinyal dan kapan candle sudah ditutup. Sinyal di dalam konteks sebelum D tidak diberi skor karena label hanya tersedia untuk D.

## Perubahan metode

[Detector](../../../apps/api/shoulders/hs07/detector.py) memakai bentuk dan tiga skala pivot HS-06. Orientasi Inverse dibalik. H adalah jarak kepala ke lembah terdalam di antara dua titik neckline. Semua perhitungan memakai candle tertutup yang tersedia sampai hari keputusan. Setiap grafik mulai tanpa status lama. Jendela kausal maksimal 38 hari dan direset jika ada gap.

1. **Timing.** Tembus mentah terjadi pada close pertama di luar neckline setelah bahu kanan. Band HS-07 sebesar setengah median perubahan absolut close dari lima hari sebelum bahu kiri sampai bahu kanan, dibatasi 0,05 H sampai 0,25 H. Tembus kuat atau impuls yang memenuhi [syarat sebelumnya](PROTOCOL.md) langsung dikonfirmasi. Tembus tipis dapat menunggu maksimal satu hari. Jarak di sisi tembus harus bertambah dan langkah akhir harus searah. Sinyal yang telah keluar tidak boleh digeser atau diulang.
2. **Filter.** Lima pivot harus muncul bersama pada setidaknya satu skala swing. Filter inti menilai tren awal, kejelasan bentuk, ketimpangan bahu dan neckline, serta retracement aktual di lima ruas. Untuk HS dan Inverse, lead minimum sama-sama 0,30, skew maksimum 0,25. Clarity minimum berturut-turut 0,45 dan 0,35. Retracement maksimum 0,50 dan 0,35. Profil mengizinkan kompensasi satu kelemahan ringan dengan beberapa syarat tambahan. Di pasar pembanding, semua sinyal pada D berasal dari jalur inti. Belum ada bukti manfaat kompensasi di pasar ini.
3. **Seleksi.** Utamakan jalur inti, jumlah skala yang mendukung, kualitas geometri, lalu urutan tanggal pivot sebagai pemutus seri. Kunci satu sinyal per kepala dan jenis. Maksimum satu per jenis per hari. Penentuan profil tidak menerima nama aset atau label saat inferensi.

### Dampak timing dan filter secara terpisah

| Varian | HS TP / FP | HS F1 | Inverse TP / FP | Inverse F1 |
|---|---:|---:|---:|---:|
| HS-06 | 7 / 2 | 63,64% | 8 / 4 | 57,14% |
| Hanya timing baru | 8 / 2 | 69,57% | 9 / 3 | **64,29%** |
| Hanya filter baru | 7 / 2 | 63,64% | 7 / 4 | 51,85% |
| HS-07 lengkap | 8 / 2 | 69,57% | 8 / 3 | 59,26% |

Kontrol timing memakai seleksi HS-06 dan menerapkan filter swing lama untuk kandidat yang baru memenuhi timing. Kontrol filter mencakup prioritas baru serta penguncian kepala pada kandidat yang sudah memenuhi timing HS-06. Efek perubahan bisa saling berinteraksi. Pada Inverse, timing baru bersama filter lama memberi precision 75,00%, recall 56,25% dan F1 64,29%. Ini kandidat eksperimen lanjutan yang masih di bawah ketiga ambang. Tidak ada penggantian profil sesudah replay.

### Grafik yang mengubah hasil

| Perubahan di D | Kasus | Bukti |
|---|---|---|
| HS baru terdeteksi | GRT 1 Juni 2026 dan ROSE 19 Agustus 2025 | Kelima pivot identik dengan sinyal HS-06 satu hari sebelumnya. Keduanya baru melewati ambang HS-07 pada D. |
| HS terlewat | KSM 18 Agustus 2025 | Jarak tembus 0,113 H, batas 0,170 H. |
| Inverse baru terdeteksi | ARKM 6 Mei 2026 | Konfirmasi satu hari setelah tembus mentah, dengan lima pivot yang sama seperti HS-06. |
| Inverse baru terdeteksi | AKT 20 Oktober 2024 | HS-06 mengunci kepala tanggal 10 Oktober pada 14 Oktober. HS-07 memilih susunan pivot berbeda dengan kepala sama pada D. |
| Inverse terlewat | EGLD 13 Februari 2026 | Jarak tembus 0,021 H, batas 0,092 H. |
| Inverse terlewat | ABT 18 Oktober 2024 | Lima pivot HS-06 tidak didukung bersama oleh skala swing. Alternatifnya memiliki lead 0,063. Kontrol timing dengan filter lama tetap mendeteksinya. |
| FP Inverse dihindari | HNT 7 Juli 2025 | Kandidat yang dipilih HS-06 hanya menembus 0,042 H saat batas 0,181 H. Kandidat lain yang memenuhi timing gagal filter. |

Tiga dari tujuh kasus sinyal sehari lebih awal pada audit HS-06 sekarang cocok dengan D. LINK, APT dan BIGTIME masih lebih awal. Pada ZRX, kepala sudah terkunci pada hari sebelumnya. Alarm salah yang tersisa terjadi pada HNT dan XRP untuk HS serta CELR, GODS dan HFT untuk Inverse.

**Audit tembus pertama.** [Panduan label](../review/README.md) mensyaratkan tembus pertama pada D. Hipotesis HS-07 sengaja memisahkan tembus mentah dan konfirmasi. Dari deteksi yang cocok dengan label, HS-06 juga memenuhi syarat lag nol pada 7 HS dan 6 Inverse. HS-07 memenuhi keduanya pada 6 HS dan 5 Inverse. Jika tembus mentah pertama juga wajib untuk memberi kredit, cakupan positif HS-07 turun menjadi 6/13 dan 5/16. Kemajuan F1 pada tanggal label tidak membuktikan pengenalan tembus pertama yang lebih baik. Dua penilai perlu memeriksa lima pivot, waktu tembus dan waktu konfirmasi secara terpisah tanpa melihat prediksi.

## Kalibrasi dan regresi

| Data | Pola | Versi | TP / FP / FN | Precision | Recall | F1 |
|---|---|---|---:|---:|---:|---:|
| Development | HS | HS-06 | 11 / 1 / 1 | 91,67% | 91,67% | 91,67% |
| Development | HS | HS-07 | 11 / 0 / 1 | 100% | 91,67% | 95,65% |
| Development | Inverse | Keduanya | 9 / 0 / 0 | 100% | 100% | 100% |
| Stress sintetis | HS | Keduanya | 12 / 0 / 3 | 100% | 80,00% | 88,89% |
| Stress sintetis | Inverse | HS-06 | 11 / 0 / 4 | 100% | 73,33% | 84,62% |
| Stress sintetis | Inverse | HS-07 | 10 / 0 / 5 | 100% | 66,67% | 80,00% |

Development terdiri dari 88 grafik v2 sebelum 1 Juni 2024. Tujuh label ragu HS dan empat label ragu Inverse dikeluarkan. Sembilan positif Inverse adalah seluruh contoh pasti yang tersedia di dev. Angka development melampaui target untuk kedua versi. Angka tersebut tidak dipakai untuk menyatakan lulus. Di dev, HS-07 menghapus FP HS pada MANA 9 Oktober 2023. Pada stress sintetis dengan 30 kasus per jenis, satu deteksi Inverse hilang.

[Grid](grid.csv) berisi 12 konfigurasi bersama. Empat profil dengan pengali 0,50 seri. Sesuai prioritas yang ditetapkan, [profil terpilih](profile.json) menggunakan waktu tunggu maksimum sehari dan kompensasi aktif. [Seluruh 44 pengulangan](folds.csv) yang mengeluarkan satu aset bergantian memilih profil ini. [Prediksi per aset yang dikeluarkan](oof.csv) mengukur stabilitas pemilihan konfigurasi. Metode warisan pernah melihat development. [Segel](profile.sha256) mencakup identitas panel, kode pemilihan dan detector. Tidak ada penyesuaian setelah pembanding dibuka.

## Pemeriksaan dan reproduksi

- [Bukti eksekusi](proof.json) memuat commit `d28642e` dengan perubahan lokal, versi Python dan NumPy, lockfile, hash data dan label, identitas sumber, seed, serta cutoff terakhir 3 September 2026 pukul 00.00 UTC. Data berasal dari cache lokal terverifikasi. Tidak ada overlap aset-hari antara jendela development dan sampel pembanding. Panel final tetap tertutup.
- Sebanyak 294 keputusan pasar HS-06 cocok dengan arsip untuk label, tanggal, keputusan, kandidat unik dan pivot terpilih. Tidak ada pengulangan kepala per jenis atau perubahan sinyal sesudah pengujian prefix dan suffix atas 36 sinyal HS-06 serta 35 sinyal HS-07. Angka ini mencakup hari konteks. Masing-masing versi memiliki 21 sinyal yang dinilai tepat pada D. Untuk sinyal di ujung grafik, pengujian suffix menambahkan candle buatan khusus uji integritas, yang tidak masuk evaluasi pasar.
- [Waktu eksekusi](timing.csv) diukur dalam 10 putaran bergantian setelah satu pemanasan, tanpa pembacaan data. Untuk 59 grafik, median dan p95 lokal HS-06 adalah 117,4 dan 123,4 ms. HS-07 mencapai 120,0 dan 122,8 ms. Selisih terlalu kecil untuk klaim kecepatan dan tidak mengukur satu riwayat empat tahun.
- Pada persiapan awal, penulisan manifest gagal karena direktori keluaran belum ada. Fungsi penyimpan kini memastikan direktori tersedia. Panel disimpan sebelum pemilihan profil. Enam uji awal lulus. Hasil akhir **102 tes lulus dan 2 dilewati** karena riwayat privat forensik T41 tidak tersedia. Ruff check dan format lulus pada delapan berkas HS-07.

Dari `apps/api` dengan virtual environment proyek dan Git di PATH, jalankan perintah berikut. Pembuat panel dan kalibrator memverifikasi segel yang sudah ada. Benchmark memerlukan cache privat dan menulis ulang hasil HS-07, termasuk waktu eksekusi yang dapat berubah.

```powershell
python -m shoulders.hs07.panel
python -m shoulders.hs07.calibrate
python -m shoulders.hs07.benchmark
python -m pytest -q shoulders tests/test_t41_forensics.py tests/test_recognition316.py -rs
ruff check shoulders/hs07
ruff format --check shoulders/hs07
```

## Keputusan riset

Prioritaskan kontrol timing baru dengan filter lama untuk perbandingan berikut pada data development lain. Besarnya efek di sini hanya satu kasus Inverse. Periksa kembali perbedaan definisi tembus pertama dan konfirmasi pada grafik buta dengan dua penilai. Sertakan kasus tanpa sinyal. Tentukan profil dan aturan sebelum evaluasi baru. Formulir [penilai A](../review/penilai-A.csv) dan [penilai B](../review/penilai-B.csv) belum berisi jawaban. Uji final independen tetap memerlukan data yang belum dilihat dan persetujuan terpisah.
