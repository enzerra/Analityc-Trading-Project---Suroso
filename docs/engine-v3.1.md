# BackSketch 3.1.3 · Uji dan bandingkan metode

> Arsip hasil 3.1.3. Demo di port 8101 kini memakai [versi 3.1.5](../research/labels18/holdout315/README.md) dan menyimpan laporan di `.local/methods-315`. Simpan arsip `.local/methods` untuk mengulang pengujian.

14 Desember 2026 · [API](api.md) · [OpenAPI](openapi.json) · [Contoh JSON sintetis](methods-examples.json) · [Hasil 3.1.3](methods-results-3.1.3.csv) · [Arsip 3.1.2](methods-results-3.1.2.csv) · [Arsip 3.1.1](methods-results-3.1.1.csv) · [Arsip 3.1.0](methods-results.csv)

## Audit pola yang terlewat

**Versi 3.1.3 menemukan 19 pola tambahan dan mempertahankan 478 sinyal lama pada SOL/USD harian 2022–2025.** Hasil ini menyangkut kesesuaian bentuk. Dari 19 sinyal baru, arah harga sesuai pada 9 dari 19 setelah 7 hari, 7 dari 19 setelah 14 hari, dan 9 dari 18 setelah 30 hari. Satu kasus terakhir belum memiliki harga target 30 hari dalam rentang data.

[Pemeriksaan 18 aturan](hasil-fn.csv) · [Penilaian awal 22 grafik](audit-fn-312.csv) · [Perbandingan label lama](fn-labels.csv) · [Rincian 39 kasus](fn-legacy-cases.csv)

Pencarian pembanding menghitung ulang kemungkinan pola dari OHLC hingga hari D tanpa memanggil detektor, membaca skor mesin atau menggunakan harga sesudah D. Dari 25.556 kombinasi aturan dan hari dengan riwayat cukup, 25.078 tidak memiliki sinyal pada 3.1.2. Pencarian ini mencakup seluruh 478 sinyal lama dan mengusulkan 22 kandidat lain. Grafik 22 kandidat ditinjau satu per satu oleh AI sebelum perbaikan. Pemeriksaan ulang membandingkan aturan, tanggal, pivot, zona dan tanggal penembusan yang relevan pada ketiga horizon. Satu kejadian hanya dihitung sekali.

| Keluarga | Kandidat tambahan | Ditemukan kembali | Seluruh sinyal 3.1.3 |
|---|---:|---:|---:|
| Double | 8 | 4 Bottom dan 3 Top | 29 |
| Head & Shoulders | 3 | 3 Inverse | 3 |
| Support / Resistance | 0 | 0 | 192 |
| Breakout / Breakdown | 0 | 0 | 48 |
| Retest | 2 | 2 bearish | 22 |
| Triangle | 7 | 3 naik dan 3 turun | 11 |
| Triple | 2 | 1 Top | 1 |
| Engulfing | 0 | 0 | 79 |
| Pin Bar | 0 | 0 | 112 |

Tiga usulan tetap disisihkan. Pantulan Double Bottom 9 April 2025 terlalu kecil untuk dipastikan. Pada 8 Mei 2025 harga sudah ditutup di luar sisi miring segitiga sebelum penembusan resistance. Triple Top 18 Desember 2025 merujuk pada rangkaian lama yang sudah mendapat sentuhan keempat. Rangkaian lebih baru terkonfirmasi 17 Desember.

### Perubahan detektor

- **Double dan Head & Shoulders.** Jika pencocokan jendela penuh tidak menemukan pola pada D, mesin juga mencoba rangkaian tiga atau lima titik balik. Setiap segmen harus mempertahankan kedua ekstrem dan koreksi di dalamnya maksimal setengah rentang segmen. Durasi ayunan disetarakan untuk menghitung skor. Kemiringan garis leher Head & Shoulders disesuaikan hanya pada salinan untuk skor. Penembusan pertama tetap memakai harga dan tanggal asli. Algoritme serta batas skor mengikuti permintaan, dalam audit ini DTW 85. Penghitung `checked` juga mencakup perbandingan tambahan.
- **Kejelasan pola.** Pada jalur tambahan Double, kedua sisi pantulan minimal 1/8 rentang sejak satu hari sebelum pivot pertama hingga D−1. Pada kedua jalur Head & Shoulders, selisih kepala terhadap setiap bahu serta jarak tiap bahu ke pivot leher tetangganya harus melebihi 1/8 tinggi pola. Batas ini pilihan eksperimen proyek.
- **Retest.** Jika beberapa pasangan pivot ditembus pada hari yang sama, masing-masing mempertahankan zona aslinya sampai kontak pertama. Maksimal satu sinyal per aturan per hari.
- **Segitiga.** Sisi miring maupun datar dapat muncul lebih dulu. Penutupan yang keluar lewat sisi miring sebelum konfirmasi membatalkan pola. Lihat [Ascending Triangle](https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/ascending-triangle) dan [Descending Triangle](https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/descending-triangle).
- **Triple.** Mesin juga menelusuri rangkaian lima pivot sebelumnya selama ayunan tambahan tidak membatalkan zona. Sentuhan baru setelah pivot ketiga terkonfirmasi membatalkan rangkaian lama. Lihat [Triple Top](https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/triple-top-reversal) dan [Triple Bottom](https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/triple-bottom-reversal).

### Pengujian terhadap label historis

Label terdahulu hanya tersedia untuk empat aturan Double dan Head & Shoulders. Kecocokan memerlukan aturan dan tanggal D yang sama. T35 dan T40 memakai contoh pilihan. [Pilot T41](blind-review.md) menilai jendela 17 penutupan secara visual dan mengecualikan label ragu. Periode ini memiliki cara pengambilan sampel berbeda. Angka gabungan di bawah hanya menjumlahkan contoh yang diperiksa.

| Data | Label positif | Terdeteksi 3.1.2 → 3.1.3 | Terlewat di 3.1.3 | Terdeteksi pada label negatif 3.1.2 → 3.1.3 |
|---|---:|---:|---:|---:|
| T35, 2022–2025 | 12 | 2 → 2 | 10 | 0 → 0 |
| T40, Januari–November 2026 | 15 | 5 → 5 | 10 | 3 → 3 |
| T41, April 2020–Desember 2021 | 28 | 8 → 9 | 19 | 2 → 3 |

Sebanyak **16 dari 55 label positif cocok**. Satu kecocokan tambahan pada 11 Maret 2021 disertai satu deteksi tambahan pada label negatif 2 Desember 2021. Untuk 39 sisanya, pemeriksaan pembanding mencatat syarat terakhir yang dicapai oleh kombinasi pivot terbaik. Ada 18 kasus tren awal, 10 simetri, 5 penembusan garis leher atau keutuhan pivot terakhir, 3 ekstrem awal, 1 susunan pivot, 1 posisi kepala dan 1 koreksi di dalam ayunan. Diagnosis ini bergantung pada urutan pemeriksaan. Label tidak menyediakan koordinat pivot pilihan penilai.

Pemeriksaan tambahan pada T40 dan T41 menemukan lima usulan yang tersisa di luar sinyal 3.1.3. Dua segitiga pada 28 Maret dan 7 Juli 2021 sudah keluar lewat sisi miring. Pola pembalikan pada 5 September 2020, 16 Agustus dan 28 September 2026 tidak memenuhi syarat ukuran bahu, kepala atau pantulan.

Data ini sudah digunakan dalam pengembangan, termasuk pemeriksaan dua Head & Shoulders yang lemah di T40 dan T41. Pencarian pembanding juga berbagi beberapa asumsi dengan mesin. Keberhasilan menemukan 19 kandidat yang dipilih belum mengukur kemampuan menemukan semua pola. Tujuh keluarga lain belum memiliki label independen untuk mengukur berapa banyak pola yang masih terlewat.

## Arsip audit 494 grafik

[Hasil per grafik](validasi-494.csv) menggunakan nomor tetap sesuai urutan metode, arah naik lalu turun, dan tanggal UTC. Versi 3.1.1 memuat 494 kejadian pada 435 tanggal berbeda. Setiap grafik ditinjau secara visual oleh AI sampai penutupan hari konfirmasi D. Pemeriksaan terpisah menghitung ulang bukti dari harga OHLC. Penilaian bentuk tidak membaca label atau harga setelah D.

Pada data yang sama, **477 kejadian tetap, satu dikoreksi dan 16 tersaring**. Hasilnya sama pada evaluasi 7, 14 dan 30 hari. Pemeriksaan membandingkan titik pivot dan geometri per aturan dan tanggal sehingga perubahan di tanggal yang sama tetap terlihat. Keputusan versi 3.1.2 disimpan terpisah dari run sebelumnya.

| Pola | Grafik awal | Tetap | Pivot dikoreksi | Tersaring | Sisa |
|---|---:|---:|---:|---:|---:|
| Double | 26 | 21 | 1 | 4 | 22 |
| Head & Shoulders | 1 | 0 | 0 | 1 | 0 |
| Support / Resistance | 192 | 192 | 0 | 0 | 192 |
| Breakout | 48 | 48 | 0 | 0 | 48 |
| Retest | 20 | 20 | 0 | 0 | 20 |
| Triangle | 8 | 5 | 0 | 3 | 5 |
| Triple | 0 | 0 | 0 | 0 | 0 |
| Engulfing | 87 | 79 | 0 | 8 | 79 |
| Pin Bar | 112 | 112 | 0 | 0 | 112 |

### Alasan perubahan

- **Double nomor 2, 3, 5, 21 dan 25.** Titik pertama harus mencapai ekstrem tren lima hari sebelumnya. Pada nomor 3, tanggal konfirmasi 19 April 2022 tetap sama. Lembah awal berpindah dari 14 ke 11 April dan puncak tengah dari 16 ke 13 April. Pilih *Lihat pivot awal* pada laporan untuk membandingkannya. Empat contoh lain tersaring. Lihat [Double Bottom](https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/double-bottom-reversal) dan [Double Top](https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/double-top-reversal).
- **Head & Shoulders nomor 27.** Bahu kanan berimpit dengan garis leher yang naik. Mesin mensyaratkan jarak positif untuk kedua bahu dan kepala di sisi pola. Aturan dicerminkan untuk pola inverse. Lihat [Head & Shoulders](https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/head-and-shoulders-top).
- **Descending Triangle nomor 291, 292 dan 294.** Dua yang pertama memiliki garis atas hampir datar. Nomor 292 juga melebar. Pada nomor 294 proyeksi garis atas sudah melewati pusat zona pada D. Lihat [Descending Triangle](https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/descending-triangle).
- **Engulfing nomor 308, 312, 324, 333, 338, 357, 372 dan 382.** Badan candle pertama hanya mencapai 10% rentang atau kurang. Nomor 312 tepat di batas dan tersaring dengan hitungan desimal. Lihat [Bullish Engulfing](https://chartschool.stockcharts.com/table-of-contents/chart-analysis/candlestick-charts/candlestick-bullish-reversal-patterns) dan [Bearish Engulfing](https://chartschool.stockcharts.com/table-of-contents/chart-analysis/candlestick-charts/candlestick-bearish-reversal-patterns).

Sebanyak 23 dari 192 sinyal Support / Resistance diberi catatan *respons tipis*. Untuk support, jarak dari low ke close kurang dari seperenam rentang hari itu. Untuk resistance, gunakan jarak dari high ke close. Seluruhnya memenuhi aturan sentuhan dan penutupan di luar zona, sehingga tetap disertakan. Sinyal pada hari berdekatan bisa merujuk ke level yang sama.

Ambang angka adalah pilihan desain proyek. Sampel yang memicu perubahan juga digunakan dalam uji ulang. Hasil audit menunjukkan dampak penyaringan. Pengukuran presisi dan recall memerlukan label pembanding independen, termasuk pada hari tanpa sinyal. Tidak ada penilaian visual Triple karena data awal tidak memuat pola itu.

## Arsip audit 30 grafik pertama

Sebanyak **23 dari 30** contoh awal tetap terdeteksi. [Catatan untuk tiap grafik](validasi-30.csv) mempertahankan nomor, aturan dan tanggal awal. Sampel berasal dari sinyal pertama serta terakhir per aturan yang muncul pada 3.1.0. Ada 16 aturan dan 27 tanggal unik. Tiga tanggal memuat dua pola berbeda. Triple Top dan Triple Bottom tidak ditemukan.

Seluruh contoh memenuhi geometri dasar yang didefinisikan proyek pada 3.1.0. Tinjauan visual AI atas grafik sampai D menemukan tujuh pembalikan dengan konteks lemah. Pemeriksaan harga terpisah dari detektor dan pengulangan seluruh 27 backtest menghasilkan keputusan berikut untuk 7, 14 dan 30 hari.

| Sampel | Pola | Keputusan versi 3.1.1 |
|---|---|---|
| 3 dan 4 | Double Top | Tersaring karena M muncul setelah penurunan |
| 5 | Inverse Head & Shoulders | Tersaring karena kenaikan mendahului bahu kiri |
| 6 dan 7 | Head & Shoulders | Tersaring karena tren naik sebelum bahu kiri tidak terbukti |
| 25 dan 26 | Bearish Engulfing | Tersaring karena tren awal tidak mendukung. Badan kedua nomor 26 juga hanya 7,1% dari rentang hariannya |
| 1, 2, 8–24 dan 27–30 | Double Bottom, Support / Resistance, Breakout, Retest, Triangle, Bullish Engulfing dan Pin Bar | Lolos dengan bukti yang sama persis |

Pemeriksaan tren mengikuti prinsip pembalikan pada [Double Top](https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/double-top-reversal), [Head & Shoulders](https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/head-and-shoulders-top) dan [Bearish Engulfing](https://chartschool.stockcharts.com/table-of-contents/chart-analysis/candlestick-charts/candlestick-bearish-reversal-patterns). Jendela lima hari, uji kemiringan dan ambang badan adalah pilihan eksperimen proyek untuk grafik harian pendek. Sampel ini dipakai untuk mengembangkan filter. Proporsi yang lolos hanya mengukur dampak filter pada sampel tersebut. Penilaian manusia independen, grafik tanpa deteksi dan data di luar pengembangan masih dibutuhkan untuk mengukur presisi dan recall.

## Contoh membaca hasil

Hipotesis yang diuji adalah harga SOL akan turun setelah menyentuh resistance lalu ditutup kembali di bawah zona. Pada SOL/USD harian 2022–2025 ada **87** temuan Resistance Rejection. Untuk 14 hari, satu target berada di luar periode. Dari 86 yang bisa dinilai, **46 benar dan 40 salah, akurasi 53,49%**. Ini persentase historis sesuai arah. Laba perdagangan, biaya dan tingkat keberhasilan pada masa mendatang tidak dihitung.

Pilih Support / Resistance, Prediksi Turun, Semua temuan, dan 14 hari. Ganti filter Hasil untuk memeriksa prediksi benar, salah, atau belum dinilai. Periksa harga penutupan D dan H pada keterangan di bawah grafik. Sorot candle untuk melihat harga pembukaan, tertinggi, terendah dan penutupan (OHLC). D menandai hari konfirmasi, H hari evaluasi, B hari penembusan untuk retest. Bidang kuning menunjukkan zona, titik ungu menunjukkan pivot. Garis putus-putus ungu menunjukkan neckline. Kolom Hasil menyaring contoh kejadian saja sehingga persentase metode tetap utuh.

## Menjalankan

Setelah [setup Windows](../README.md#windows-dengan-powershell), jalankan dari root proyek. Gunakan PowerShell dan Python 3.12.

```powershell
.\backsketch.ps1 demo-methods -Horizons 14,7,30
Invoke-Item -LiteralPath .\.local\methods\BackSketch.html
Invoke-Item -LiteralPath .\.local\methods\Penilaian.html

# Contoh satu arah atau satu metode, disimpan terpisah
.\backsketch.ps1 demo-methods -Methods support -Direction bearish -Horizons 14 -OutputFolder .local\resistance
.\backsketch.ps1 demo-methods -StartDate 2023-01-01 -EndDate 2025-12-31 -Methods breakout,retest,triangle -Horizons 7,30 -Minimum 1 -OutputFolder .local\pilihan
```

Tanpa opsi, demo menguji sembilan metode dua arah dengan H=14, batas 0%, Januari 2022 sampai Desember 2025. Opsi `-Direction` menerima `bullish`, `bearish` dan `both`. `-Minimum` dalam persen. Setiap pemanggilan menyimpan run baru di PostgreSQL dan mengganti berkas dalam folder laporan yang dipilih. Simpan laporan dan `audit.json` secara privat karena berisi harga historis. Pengujian ulang membaca snapshot dari tabel yang sama, tanpa perlu mengambil ulang harga.

Demo memakai API lokal [port 8101](http://127.0.0.1:8101/docs), skema PostgreSQL `backsketch_methods` dan cookie `bs_methods_session`. Gunakan `start-methods` untuk menjalankan API saja dan `stop-methods` sebelum memuat ulang kode. Konfigurasi server biasa di port 8100 tidak diubah oleh demo. Untuk penggunaan di server utama, hentikan versi lama setelah semua run selesai, jalankan migrasi Alembic sampai 005 lalu pilih `MATCHING_ENGINE_VERSION=3.1.3` ketika memulai proses baru. Versi 3.1.0, 3.1.1 dan 3.1.2 tetap dapat memutar ulang hasil lama sesuai profilnya. Jangan menurunkan migrasi yang templatnya sudah dipakai. Foreign key melindungi riwayat tersebut.

Jika arsip proyek `.local/history/T35/ohlc_*.json` tersedia, demo memvalidasi hash sebelum memakai data 2022–2025. Arsip tidak lengkap memicu kesalahan. Tanpa arsip atau untuk rentang lain, permintaan yang belum tersimpan dapat memakai kredit CoinGecko Pro. API menerima maksimal empat tahun, hingga 1.461 hari, termasuk batas periode.

## Katalog

| Opsi Methods | Bullish | Bearish | Hari sebelumnya |
|---|---|---|---:|
| double | Double Bottom | Double Top | 8 |
| shoulders | Inverse Head & Shoulders | Head & Shoulders | 10 |
| support | Support Bounce | Resistance Rejection | 30 |
| breakout | Resistance Breakout | Support Breakdown | 30 |
| retest | Bullish Retest | Bearish Retest | 37 |
| triangle | Ascending Triangle | Descending Triangle | 30 |
| triple | Triple Bottom | Triple Top | 30 |
| engulfing | Bullish Engulfing | Bearish Engulfing | 6 |
| pin-bar | Bullish Pin Bar | Bearish Pin Bar | 0 |

Dua keluarga lama dan sketsa memakai geometri [V3](engine-v3.md). Tujuh keluarga berikutnya memakai profil OHLC `ohlc-4` pada versi 3.1.3, `ohlc-3` pada versi 3.1.2 dan `ohlc-2` pada 3.1.1. Versi 3.1.0 memakai `ohlc-1` dan hanya mensyaratkan 4, 6 dan 1 hari sebelumnya untuk Double, Head & Shoulders dan Engulfing.

- **Tren sebelum pembalikan sejak 3.1.1.** Ambil lima penutupan harian berurutan tepat sebelum pivot pertama Double atau Head & Shoulders, atau sebelum candle pertama Engulfing. Untuk pola bullish, kemiringan regresi linear dan perubahan dari awal ke akhir harus sama-sama negatif. Untuk bearish keduanya harus positif. Riwayat terputus atau datar tidak lolos. Jika jendela dengan skor tertinggi gugur, kandidat lain pada tanggal yang sama tetap diperiksa. Pin Bar tetap mengukur bentuk satu candle.

- **Zona.** Periksa 30 hari lengkap sebelum D. Pivot high lebih tinggi atau low lebih rendah secara ketat dari dua tetangga di kiri dan kanan. Pivot baru diketahui dua hari kemudian. Abaikan candle yang sekaligus menjadi kedua jenis pivot. Setengah lebar zona W sebesar seperempat median high dikurangi low dari masing-masing 14 candle sebelumnya. Lewati W nol. Gap memulai ulang riwayat.
- **Pantulan.** Cari pivot relevan terbaru minimal tiga hari sebelum D. Pusat zona adalah harga pivot. Penutupan sebelumnya dan D di sisi asal, ekstrem D di dalam zona termasuk tepi. Tidak boleh ada penutupan menembus sisi berlawanan setelah pivot.
- **Penembusan.** Dua puncak atau lembah berjarak minimal tiga hari dan berbeda maksimal 2W menentukan pusat di titik tengah. Cari pasangan terbaru dengan penutupan pertama melewati batas luar zona sejak pivot awal. Tandai pasangan yang sudah ditembus agar perubahan W tidak memicu sinyal ulang.
- **Retest.** Bekukan setiap zona breakout. Pada kontak pertama selama hari 1–7, ekstrem harus di zona dan penutupan bertahan di sisi tembus. Kontak yang gagal membatalkan percobaan itu. Bila beberapa retest berhasil pada hari sama, ambil breakout terbaru. Sinyal dilaporkan setelah tersedia 37 hari sebelumnya.
- **Segitiga.** Gabungkan pivot berurutan sejenis menjadi satu ekstrem. Untuk pola naik, gunakan empat pivot terakhir berselang-seling. Sejak 3.1.3 urutan dapat dimulai dari lembah atau puncak. Kedua puncak berjarak harga maksimal 2W. Lembah kedua lebih tinggi dan masih di bawah zona. Tunggu penutupan pertama di atasnya. Cerminkan untuk pola turun. Mulai 3.1.2, perubahan sisi miring harus lebih dari W, rentang pasangan puncak dan lembah kedua harus lebih kecil dari rentang pasangan pertama, serta penutupan penembusan harus terjadi sebelum proyeksi sisi miring mencapai pusat zona.
- **Triple.** Tiga ekstrem sejenis dari lima pivot berurutan berada dalam W dari median ketiganya. Kedua ekstrem pemisah harus di luar zona. Konfirmasi setelah ekstrem terakhir saat harga penutupan pertama melewati yang lebih tinggi dari dua puncak untuk Triple Bottom atau lebih rendah dari dua lembah untuk Triple Top.
- **Engulfing.** Dua badan tidak datar berlawanan arah. Badan kedua mencakup seluruh badan pertama dan melewati sedikitnya satu ujung. Sejak 3.1.1 badan kedua harus lebih panjang dari sepertiga rentang high–low candle kedua. Mulai 3.1.2, badan pertama juga harus melebihi 10% rentang candle pertama. Arah mengikuti candle kedua.
- **Pin bar.** Badan lebih dari nol dan maksimal 1/3 rentang. Sumbu dominan minimal 2/3 dan sumbu lain maksimal 1/6. Sumbu bawah dominan memberi hipotesis naik, sumbu atas memberi hipotesis turun.

## Hasil uji SOL/USD

Rentang 1 Januari 2022 sampai 31 Desember 2025 UTC memuat 1.460 candle CoinGecko. Data 23 Mei 2022 kosong. SHA-256 dataset `0ea8d7b3462b09f2cc634be7c1c2b026168a4b38e0fde2ba54e4ed6c4f082567`. Sebanyak 27 run menghasilkan 1.491 baris kejadian lintas tiga horizon. Sinyal yang sama muncul kembali di horizon lain. Per horizon, 3.1.0 menghasilkan 612 sinyal, 3.1.1 menghasilkan 494, 3.1.2 menghasilkan 478 dan 3.1.3 menghasilkan 497.

Untuk H=14 terdapat 1.371 hari yang dapat diperiksa bersama. Setiap metode memakai sinyal masing-masing di tanggal itu, termasuk saat metode lain tidak memberi sinyal. Akurasi merupakan jumlah benar dibagi jumlah yang bisa dinilai. Harga datar atau pergerakan tepat pada ambang dihitung salah. Hari target yang kosong atau melewati akhir rentang tidak masuk penyebut. Tidak ada penggabungan sampel lintas metode.

| Metode | Benar / dinilai pada hari bersama | Akurasi | Seluruh temuan yang dinilai |
|---|---:|---:|---:|
| Double | 7 / 28 | 25,00% | 7 / 29 |
| Head & Shoulders | 1 / 2 | 50,00% | 1 / 3 |
| Support / Resistance | 99 / 191 | 51,83% | 99 / 191 |
| Breakout | 21 / 47 | 44,68% | 21 / 47 |
| Retest | 9 / 21 | 42,86% | 9 / 21 |
| Triangle | 4 / 11 | 36,36% | 4 / 11 |
| Triple | 0 / 1 | 0,00% | 0 / 1 |
| Engulfing | 39 / 77 | 50,65% | 39 / 79 |
| Pin Bar | 63 / 103 | 61,17% | 64 / 110 |

Hasil historis memakai data yang sama untuk pengembangan dan evaluasi. Tanggal yang tumpang tindih serta sedikitnya kejadian pada beberapa metode membatasi interpretasi.

### Validasi bentuk

Buka `Penilaian.html` secara terpisah. Periksa bentuk pada D, pilih Sesuai, Tidak sesuai atau Ragu dan unduh JSON sebelum menutup halaman. Pada periode dan opsi yang sama, paket baru berisi 31 contoh yang dipilih ulang dari 3.1.3. Audit 30 grafik menggunakan salinan 3.1.0 yang dibekukan sebelum perubahan. Setiap grafik berhenti di D, tanpa label hasil masa depan.

Untuk mereproduksi ketiga laporan dari arsip privat, jalankan perintah berikut dari root. Sediakan snapshot lengkap versi 3.1.0, 3.1.1, 3.1.2 dan 3.1.3 pada folder masing-masing dengan horizon yang sama. Opsi `--history` menambahkan pemeriksaan label lama dari arsip T35, T40 dan T41 menggunakan templat run 3.1.2 di PostgreSQL demo. Tanpa opsi tersebut audit utama berjalan dari dua berkas `audit.json` dan penilaian CSV. Simpan HTML dan JSON secara privat karena memuat harga historis.

```powershell
Push-Location apps/api
.\.venv\Scripts\python.exe -m scripts.validate_samples ..\..\.local\methods-review ..\..\.local\methods-494
.\.venv\Scripts\python.exe -m scripts.validate_all ..\..\.local\methods-494 ..\..\.local\methods-312 ..\..\.local\methods-494
.\.venv\Scripts\python.exe -m scripts.audit_omissions ..\..\.local\methods-312 ..\..\.local\methods --history ..\..\.local\history
Pop-Location
Invoke-Item -LiteralPath .\.local\methods-review\Validasi-30.html
Invoke-Item -LiteralPath .\.local\methods-494\Validasi-494.html
Invoke-Item -LiteralPath .\.local\methods-312\False-Negative.html
```
