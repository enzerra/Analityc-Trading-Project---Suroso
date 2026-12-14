# Rancangan eksperimen lanjutan · 14 Desember 2026

Rancangan ini ditulis sebelum menghitung tabel baru. Eksplorasi lokal, tanpa registrasi publik. Hasil enam setelan lama sudah dilihat. Seluruh tanggal SOL dan gambar Qetch pernah dipakai. Pengujian ini membantu memilih eksperimen berikutnya. Tidak ada periode uji independen atau perubahan pada server.

## A. Pencarian sketsa ke harga asli

Gunakan tiga pertanyaan saham di Gambar 1 Mannino dan Abouzied (CHI 2018) serta Datasets/info.txt dari Qetch. Ambil ketiga kolom gambar dari seluruh 150 baris yang sama dengan studi pra-V3, termasuk sketsa sulit. Kunci sumber dengan SHA-256. Gunakan Adj Close berurutan dari file penulis untuk menghindari lonjakan akibat stock split.

| Kode | Target | Bulan inklusif | Panjang sumber |
|---|---|---|---:|
| hasb | AMZN, Head & Shoulders | Oktober 1999–Maret 2000 | 150 hari |
| ihas | ALK, inverse | Agustus–Desember 1998 | 108 hari |
| cwh | AMZN, Cup with Handle | Juli–November 1999 | 95 hari |

Tanggal batas persis tidak diberikan dalam info.txt. Untuk uji utama, ambil semua sesi di bulan tersebut sebagai wilayah relevan dan lebarnya sebagai ukuran jendela. Untuk uji kepekaan, pusatkan durasi kalender dari kolom terakhir di dalam rentang bulan dan hitung jumlah sesi aktual. Asumsi ini berlaku untuk seluruh metode. Pencarian meliputi semua jendela bergeser satu sesi pada seluruh riwayat aset yang bersangkutan. Gunakan informasi durasi yang sama untuk semua metode. Tidak ada fitur tanggal pada skor.

Semua kurva diinterpolasi ke 32 titik dan dinormalisasi min–maks. Bandingkan DTW produksi (band 3, L1 per langkah), MAE, DTW band 6, penalti ala ADTW (+0,03 tiap langkah horizontal/vertikal, band 3), adaptasi shapeDTW (rata-rata L1 potongan lokal 5 titik, tepi diulang, band 3), dan DTW band 3 setelah satu kali perataan [1,2,1]/4 kedua kurva dan normalisasi ulang. Perubahan ini bersifat lokal, tanpa tuning. Minimum biaya total menentukan jalur, lalu bagi biaya dengan panjang jalur. Pertahankan urutan seri saat skor sama.

Ambil lima jendela teratas setelah membuang tetangga yang memiliki IoU ≥ 0,50 terhadap hasil sebelumnya. Hit@K berarti ada jendela yang IoU-nya ≥ 0,50 dengan wilayah target di K teratas, K = 1 atau 5. Ulangi pada batas relevansi 0,70 tanpa mengubah deduplikasi. Utamakan Hit@5 makro. Hitung selisih berpasangan terhadap V2 dengan bootstrap atas 150 baris, 5.000 ulangan, seed 141. Interval hanya mewakili variasi baris sketsa pada tiga target yang sama. Ukur juga berapa sketsa yang memberikan skor V2 ≥ 85 meskipun jendela terbaik meleset. Ini uji pemeringkatan pada durasi diketahui, terpisah dari logika sinyal harian. Kandidat hanya layak maju jika batas bawah selisih utama positif, Hit@1 tidak turun dan Hit@5 tidak turun pada salah satu dari tiga target atau pada agregat uji durasi kedua.

## B. Konfirmasi pola SOL/USD

Gunakan events.csv yang terkunci. Uji penggantian pemilih pivot hanya untuk DB dan DT. Pertahankan HS dan IH V2. Bandingkan V2, LOCAL 25%, PIP 25%, DC 25%, kesepakatan PIP dan DC, gabungan keduanya, serta mayoritas dua dari LOCAL, PIP, DC pada toleransi 25%. Angka 25% berlaku atas rentang harga pivot. DC tetap memakai ambang pembalikan 1/8 rentang sebelum candle konfirmasi. Penggabungan dilakukan sesudah deduplikasi masing-masing pemilih, pada jenis dan tanggal yang identik. Ini simulasi suara atas kejadian, tanpa deduplikasi lintas metode tambahan.

Gunakan aturan kelayakan studi sebelumnya. F1 dan recall mikro T41 harus naik, precision T41 tidak boleh turun, dan F1 pada masing-masing dari tiga panel lain minimal sama dengan V2. Utamakan temuan yang memenuhi semua syarat. Laporkan trade-off jika tak ada yang lolos. Hitung pula F1 per keluarga, banyaknya sinyal di luar label, ketepatan arah D+14 dan pembanding selalu naik/turun pada kejadian yang sama. Laporkan ketidakpastian selisih F1 T41 melalui bootstrap blok sirkular berpasangan atas 615 hari beserta seluruh jenis, 28 hari per blok, 5.000 ulangan, seed 141. Tanggal ragu masuk garis waktu dan tidak diberi nilai. Tidak menggabungkan panel dan tidak mengklaim keunggulan finansial. Interval per metode tidak dikoreksi untuk seleksi ganda.
