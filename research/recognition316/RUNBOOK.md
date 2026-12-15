# I · Reproduksi lokal

Gunakan Windows PowerShell dari root proyek, Python 3.12 pada lingkungan API dan dependensi yang dikunci di proyek. Kode aplikasi 3.1.5 tetap utuh. Kandidat riset tidak memerlukan migrasi atau perubahan variabel versi produksi. CLI di bawah hanya menulis artefak riset dan berkas privat lokal.

## Prasyarat data

- Pertahankan arsip [V4](../v4/README.md), data awal T35/T40/T41, [v2](../labels18/v2/README.md) dan [holdout 314/315](../labels18/holdout315/README.md) sesuai manifest. Lihat petunjuk masing-masing untuk penyiapan dari mesin baru. Diperlukan berkas lokal pilot/labels.npz dan benchmark-315/details.csv pada ketiga panel. Untuk membangun ulang pembanding setelah menyiapkan basis data demo dan panel, jalankan `python -m scripts.benchmark18 --version 3.1.5` di apps/api, lalu tambahkan `--holdout 314` dan `--holdout 315` pada dua eksekusi berikutnya.
- Simpan arsip asli CoinGecko tambahan dan Yahoo di `.local/recognition316`. Berkas harga privat dan HTML dengan OHLC tidak ditambahkan ke Git. Kunci CoinGecko hanya dipakai untuk mengambil data yang belum ada. Jangan menyalin .env atau kunci ke laporan dan log.
- Hasil cek ulang tergantung snapshot yang sama. Penyedia bisa merevisi data atau menghentikan akses historis. Pembaca memeriksa hash input. Untuk Yahoo, bandingkan juga dengan hash yang diterbitkan dalam [catatan sumber](SOURCES.md). Jika hash berubah, buat eksperimen versi terpisah sebelum membuat klaim replikasi.
- Pustaka utama menggunakan [konfigurasi terkunci](profile.json). Profil default konstruktor hanya geometri. Gunakan load_profile() untuk mereplikasi hasil 18 pola terpilih. Label AI dan profil dinilai terpisah. [Protokol](PROTOCOL.md) menetapkan toleransi nol dan kronologi.

## Langkah penelitian

Perintah berikut menggunakan cache bila sudah tersedia. Dua perintah pertama dapat mengakses jaringan jika snapshot tidak ada. Pada lingkungan yang sudah disiapkan, replay, penyusunan grafik dan penghitungan skor dilakukan luring.

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m recognition316.inputs daily
& $py -m scripts.extra15
& $py -m scripts.t41_forensics
& $py -m scripts.t41_visual
& $py -m scripts.blind316 prepare
& $py -m scripts.blind316 pilot
& $py -m recognition316.diagnose
& $py -m recognition316.sweep
& $py -m recognition316.fit
& $py -m recognition316.evaluate
& $py -m recognition316.additional
& $py -m recognition316.simulate
& $py -m recognition316.history
& $py -m recognition316.viewer
Pop-Location
```

- prepare membuat ulang dua formulir. pilot membaca jawaban AI yang sudah disimpan dan memeriksa kesamaan hasil. Proses ini tidak meminta AI menilai ulang. [Prosedur dua penilai](blind/README.md) menghasilkan keluaran privat terpisah di luar skor AI.
- diagnose menjalankan kode sumber 3.1.5 dan menghentikan proses jika keputusan berbeda dari arsip. sweep mengukur ambang asli. fit mengulang pemilihan parameter waktu dan menolak penimpaan jika profil berubah. SHA-256 yang direproduksi adalah `03fbcb9c7840eb3321ddf7754864891957ba5206d70a32ba30bbbb7516dc204a`.
- evaluate membandingkan arsip dan label baru tanpa mengubah parameter. additional membuat ringkasan, ketidakpastian berpasangan, audit pilot dan distribusi umur. simulate menghitung ulang kedua jalur dengan empat proses dan dapat memerlukan beberapa menit. Opsi `--cached-legacy` hanya untuk hasil legacy-*.csv yang sudah dihitung dari data dan versi sama. history membaca log tersebut serta events-*.csv. viewer menggabungkan keputusan dengan harga lokal.
- Lihat [metrics.csv](metrics.csv) untuk skor, [comparison.csv](comparison.csv) untuk format berdampingan, [parity.csv](parity.csv) untuk hash dan [periods.csv](periods.csv) untuk cakupan. CSV memakai titik desimal dan skala 0–1 untuk proporsi. Halaman Markdown memakai koma desimal dan persen.

## Pengujian

```powershell
.\backsketch.ps1 check
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m pytest -q tests/test_recognition316.py tests/test_blind316.py tests/test_t41_forensics.py
& .\.venv\Scripts\ruff.exe check recognition316 scripts/blind316.py scripts/extra15.py scripts/t41_forensics.py scripts/t41_visual.py tests/test_recognition316.py tests/test_blind316.py tests/test_t41_forensics.py

$env:MATCHING_ENGINE_VERSION = "3.1.5"
$env:BACKSKETCH_REVIEW_DIR = (Resolve-Path ../../.local/history/T41).Path
$env:BACKSKETCH_OHLC_DIR = (Resolve-Path ../../.local/history/T35).Path
$env:BACKSKETCH_HOLDOUT_DIR = (Resolve-Path ../../.local/history/T40).Path
& $py -m pytest -q -o addopts="" -m "live or performance" -k "not test_t09_live"
Pop-Location
```

Gunakan sesi PowerShell tersendiri untuk variabel pengujian. Pemeriksaan proyek 15 Desember menghasilkan 405 tes API, 15 tes studi/audit dan 8 tes bukti lulus. Delapan tes tambahan histori dan performa lulus. Satu tes jaringan test_t09_live tidak dijalankan. Akses data riil harian melalui pembaca riset sudah diuji. Penampil perbandingan lokal diuji di Chrome luring pada lebar 320, 390 dan 1.440 piksel untuk seluruh 41 kasus. Penampil historis memuat 58 kasus. Pengujian offline tidak menggantikan pemantauan langsung terhadap bursa.

## Membatalkan eksperimen

Tidak ada rute API, migrasi, pengaturan permanen atau data produksi yang harus dikembalikan. Pertahankan proses aplikasi yang sudah ada dan hentikan pemanggilan pustaka riset bila tidak dibutuhkan. Simpan profil, label, hash dan snapshot lokal agar audit dapat diulang.

[Ke laporan utama](README.md)
