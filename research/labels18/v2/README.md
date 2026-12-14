# Dataset visual 18 pola · versi 2

14 Desember 2026 · [Pertumbuhan per pola](growth.csv) · [Jumlah per kelompok](counts.csv) · [Uji deteksi 3.1.3](benchmark.csv) · [Protokol](PROTOCOL.md) · [Manifest](manifest.json)

**Buka `.local/datasets/labels18-v2/pilot/Lihat.html` dari folder proyek.** Pilih nama pola dan jawaban **Ya** untuk melihat contoh positif. Filter periode, kelompok dan aset membatasi grafik yang ditampilkan. Data harga asli tersedia di `pilot/labels.npz` dan jawaban per pola di `pilot/labels.csv`.

## Cakupan

Versi ini mempertahankan [336 grafik awal](../README.md) berikut harga, jawaban dan periode masing-masing. Tambahan 576 grafik harian dari 67 aset lain menghasilkan **912 grafik dari 78 aset**. Jumlah contoh positif naik dari 133 ke 493. Setiap pola mendapat tambahan positif di kedua periode. Kini tiap pola memiliki 16 hingga 40 contoh positif secara keseluruhan dan sedikitnya 7 pada periode uji.

| Pola yang sebelumnya jarang | Awal | Tambahan | Total | Pengembangan | Uji |
|---|---:|---:|---:|---:|---:|
| Bearish Retest | 1 | 24 | 25 | 12 | 13 |
| Head & Shoulders | 2 | 17 | 19 | 12 | 7 |
| Inverse Head & Shoulders | 2 | 17 | 19 | 9 | 10 |
| Triple Bottom | 2 | 14 | 16 | 9 | 7 |
| Double Top | 3 | 19 | 22 | 13 | 9 |

Satu penilai AI yang juga mengembangkan mesin memeriksa grafik tersamar mengikuti [kriteria visual](../PROTOCOL.md). Nama aset, tanggal, harga sesudah hari terakhir D dan hasil detektor disembunyikan. Peringkat bentuk kasar membantu memilih kandidat. Penilai menentukan jawaban sebelum pengujian mesin. [Jawaban baru](pilot.json) dan [jawaban awal](../pilot.json) disimpan terpisah. **Label ini masih bersifat awal dan belum divalidasi dua manusia independen.**

Setiap grafik berisi 38 candle harian UTC berurutan. Satu candle per aset hanya boleh dipakai sekali. Grafik pengembangan berakhir sebelum 1 Juni 2024 dan grafik uji dimulai paling awal pada tanggal tersebut. Sebanyak 28 grafik SOL berasal dari versi awal. Seluruh aset tambahan digunakan untuk riset. API pengguna tetap memakai SOL/USD.

| Periode dan cara memilih | Grafik | Ya | Tidak | Ragu |
|---|---:|---:|---:|---:|
| Pengembangan acak | 32 | 7 | 558 | 11 |
| Pengembangan pilihan | 424 | 252 | 517 | 79 |
| Uji acak | 32 | 5 | 562 | 9 |
| Uji pilihan | 424 | 229 | 530 | 89 |
| **Total** | **912** | **493** | **2.167** | **188** |

Grafik acak mendapat 18 pertanyaan. Grafik pilihan mendapat dua pertanyaan sesuai keluarga pola. Dari 2.848 jawaban, 2.660 tegas. Matriks label menggunakan 1 untuk Ya, 0 untuk Tidak, −1 untuk Ragu dan −2 untuk pola yang tidak ditanyakan. Dua kategori terakhir dikeluarkan dari perhitungan skor.

## Hasil deteksi pada periode uji

Mesin 3.1.3 memulai setiap grafik dengan 38 candle yang sama dengan penilai. Deteksi harus cocok dengan pola dan hari konfirmasi D. Pemindaian riwayat panjang dapat memberi hasil berbeda karena konteks sebelumnya. Skor mengukur kesesuaian deteksi dengan label visual. Arah harga setelah D dan laba transaksi tidak diuji.

| Sampel | Benar terdeteksi | Sinyal keliru | Terlewat | Benar negatif | Presisi | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pilihan | 165 | 13 | 64 | 517 | 92,70% | 72,05% | 81,08% |
| Acak | 2 | 7 | 3 | 555 | 22,22% | 40,00% | 28,57% |

Presisi menyatakan berapa banyak sinyal mesin yang sesuai label. Recall menyatakan berapa banyak pola berlabel positif yang ditemukan. Baris `micro` di [benchmark.csv](benchmark.csv) menghitung skor dari total keputusan tiap kelompok. Kolom skor kosong bila penyebut nol.

Pada grafik pilihan, mesin menemukan 0 dari 7 Triple Bottom, 1 dari 10 Inverse Head & Shoulders dan 4 dari 13 Descending Triangle. Kelompok ini sengaja memperbanyak kandidat pola sehingga skornya tidak mewakili frekuensi pasar. Kelompok acak hanya memiliki lima contoh positif pada periode uji. Bukti ini masih terbatas untuk menilai performa umum, terutama pada SOL sendiri. Gunakan periode pengembangan untuk menyelidiki kesalahan dan sisihkan data baru untuk menguji perubahan aturan.

## Menjalankan ulang

Jalankan dari root proyek dengan lingkungan Python API. Verifikasi memakai [arsip V4](../../v4/README.md) lokal dan data tambahan di `.local/p18-02-input`. Perintah `fetch` mengambil halaman yang belum tersedia dan memeriksa [hash input](inputs.json). Untuk instalasi baru jalankan `fetch`, `pilot` dan `export` sebelum verifikasi. Gunakan `--out` dengan folder baru untuk membuat salinan pilot atau formulir.

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m dataset.expand18 verify
& $py -m scripts.benchmark18
Pop-Location
```

Pengujian mesin memerlukan `.local/methods/audit.json` dari demo 3.1.3 dan salinan pola demo di skema PostgreSQL `backsketch_methods`. Hasil lokal berada di `.local/datasets/labels18-v2/benchmark-313/`. Cocokkan `details.csv` dengan label berdasarkan aset, hari UTC dan pola. Kolom `status` menandai tiap keputusan, termasuk `FN` untuk pola terlewat dan `FP` untuk sinyal keliru.

## Penilaian manusia

Bagikan hanya satu formulir per orang dari `.local/datasets/labels18-v2/review/`, yaitu `Penilai-A.html` atau `Penilai-B.html`. Simpan kedua hasil ekspor pada folder itu. Urutan dan kode grafik berbeda. Kedua penilai harus mengisi seluruh paket tanpa melihat hasil pilot atau mesin.

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
$folder = "..\..\.local\datasets\labels18-v2\review"
$a = Join-Path $folder "BackSketch-18-A.json"
$b = Join-Path $folder "BackSketch-18-B.json"
& $py -m dataset.expand18 merge --pair $a $b
& $py -m dataset.expand18 verify --pair $a $b
Pop-Location
```

Folder `consensus` menyimpan kesepakatan, konflik dan jawaban ragu secara terpisah dari pilot. Laporan di atas memakai pilot AI saja.
