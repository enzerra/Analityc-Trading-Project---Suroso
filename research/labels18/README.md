# Dataset visual 18 pola

**[Buka versi 2](v2/README.md)** untuk 912 grafik dan hasil uji detektor 3.1.3. Halaman ini mendokumentasikan 336 grafik versi awal yang dipertahankan dalam versi 2.

14 Desember 2026 · [Protokol dan kriteria](PROTOCOL.md) · [Jumlah per pola](counts.csv) · [Manifest](manifest.json) · [Kumpulan jawaban pilot](pilot.json)

**Buka `.local/datasets/labels18/pilot/Lihat.html` untuk melihat grafik dan penilaian.** Pilih pola lalu pilih Ya untuk memeriksa contoh positif. Filter juga bisa memisahkan grafik acak, grafik pilihan, aset dan periode. Harga di layar berskala 0 sampai 1 agar grafik mudah dibandingkan. Arsip NumPy mempertahankan OHLC asli.

## Isi dan batas penggunaan

Satu penilai AI melihat grafik tanpa keluaran detektor, tanggal, nama aset, harga absolut atau harga sesudah D. Penilaian mengacu pada bentuk, arah tren sebelum pola dan waktu konfirmasi. Ketika badan candle berimpit atau sentuhan zona sulit dibaca, penilai juga memeriksa angka relatif yang tersedia hingga D. Pilot dibuat oleh asisten yang juga mengembangkan mesin. Konsensus dua penilai manusia masih belum tersedia.

Terdapat 336 grafik harian Coinbase USD dari arsip [V4](../v4/README.md). Tanggal D terpilih berkisar dari 28 Mei 2020 hingga 25 November 2026. Tiap grafik memiliki 38 candle berturut-turut yang tidak dipakai lagi di grafik lain untuk aset yang sama. Data meliputi ADA, AVAX, BCH, BTC, DOGE, DOT, ETH, LINK, LTC, SOL dan XLM. SOL memiliki 28 grafik dan 184 penilaian. Seri SOL Coinbase dapat berbeda dari data CoinGecko dalam backtest. Riset ini tidak mengaktifkan aset lain di API.

| Sampel | Grafik | Ya | Tidak | Ragu |
|---|---:|---:|---:|---:|
| Acak, pengembangan | 24 | 5 | 418 | 9 |
| Acak, uji | 24 | 5 | 420 | 7 |
| Pilihan, pengembangan | 144 | 67 | 196 | 25 |
| Pilihan, uji | 144 | 56 | 198 | 34 |
| **Jumlah** | **336** | **133** | **1.232** | **75** |

Ada 80 penilaian per pola. Sebanyak 48 berasal dari grafik acak dengan kuota per aset. Sebanyak 32 berasal dari grafik pilihan yang hanya menanyakan dua arah keluarga terkait. Peringkat untuk memilih grafik memakai kemiripan kasar dan proporsi harga, tanpa memanggil mesin BackSketch. Kedua kelompok berbeda distribusi. Setiap jawaban diberikan secara visual dan terpisah untuk tiap pola.

| Pola | Positif pengembangan | Positif uji | Negatif total | Ragu total |
|---|---:|---:|---:|---:|
| Double Bottom | 4 | 1 | 73 | 2 |
| Double Top | 3 | 0 | 71 | 6 |
| Inverse Head & Shoulders | 1 | 1 | 75 | 3 |
| Head & Shoulders | 1 | 1 | 77 | 1 |
| Support Bounce | 4 | 5 | 63 | 8 |
| Resistance Rejection | 7 | 3 | 63 | 7 |
| Resistance Breakout | 6 | 6 | 63 | 5 |
| Support Breakdown | 6 | 6 | 61 | 7 |
| Bullish Retest | 4 | 1 | 69 | 6 |
| Bearish Retest | 1 | 0 | 73 | 6 |
| Ascending Triangle | 5 | 3 | 69 | 3 |
| Descending Triangle | 6 | 3 | 67 | 4 |
| Triple Bottom | 0 | 2 | 73 | 5 |
| Triple Top | 2 | 4 | 74 | 0 |
| Bullish Engulfing | 2 | 5 | 72 | 1 |
| Bearish Engulfing | 5 | 5 | 69 | 1 |
| Bullish Pin Bar | 8 | 8 | 59 | 5 |
| Bearish Pin Bar | 7 | 7 | 61 | 5 |

Jangan mengukur akurasi arah harga dari label ini. Tanggal uji dimulai 1 Juni 2024 dan jendela yang melintasi batas dibuang. Beberapa periode juga pernah dipakai dalam riset V4 dan evaluasi SOL. Jaga pemisahan waktu dan laporkan tiap kelompok secara terpisah. Grafik antaraset pada tanggal berdekatan masih bisa berkorelasi. Tanpa contoh positif di bagian uji, recall Double Top dan Bearish Retest belum dapat dihitung. Triple Bottom belum punya contoh positif di bagian pengembangan. Tambah sampel independen sebelum mengambil kesimpulan produksi.

## Struktur berkas lokal

Di bawah `.local/datasets/labels18/pilot/` tersedia berkas berikut.

- `labels.csv` menyimpan satu baris per pertanyaan dengan aset, tanggal D UTC, periode, kelompok, aturan, jawaban dan status.
- `labels.npz` berisi `ohlc[336,38,4]` dengan urutan `fields`, `y[336,18]`, `states`, `rules`, `day`, `asset`, `split` dan `group`. Gunakan `np.load(path, allow_pickle=False)`.
- `counts.csv` dan `manifest.json` memuat ringkasan dan checksum. Salinan agregat ada di folder dokumen ini.

Nilai 1 berarti pola terkonfirmasi dan 0 berarti tidak. Nilai −1 berarti ragu atau berbeda pendapat, sementara −2 berarti pertanyaan tidak diajukan. Hanya nilai 0 dan 1 yang layak dihitung sebagai label tegas. Masker yang tepat adalah `y >= 0`. Sebanyak 4.608 sel tidak ditanyakan. Jangan mengubahnya menjadi negatif.

## Reproduksi dari root proyek

Gunakan Python 3.12 dari lingkungan API dan arsip V4 privat. Tidak perlu key, jaringan, atau PostgreSQL. Jalankan perintah verifikasi jika keluaran sudah tersedia. Perintah pembuatan mengharuskan direktori tujuan baru agar data lama terjaga.

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m dataset.labels18 verify
& $py -m dataset.labels18 pilot --out ..\..\.local\datasets\labels18\pilot-ulangan
& $py -m dataset.labels18 export --out ..\..\.local\datasets\labels18\review-ulangan
Pop-Location
```

## Penilaian terpisah

Di folder `.local/datasets/labels18/review`, masing-masing penilai hanya menerima satu berkas, `Penilai-A.html` atau `Penilai-B.html`. Jangan berikan laporan pilot, jawaban lain, atau folder riset kepada penilai sebelum menyerahkan jawaban. ID dan urutan berbeda untuk tiap penilai. Kode menyamarkan identitas grafik dan dapat direkonstruksi oleh pemegang sumber data.

Berkas HTML bekerja tanpa internet. Draf bisa disimpan lokal dan diimpor kembali. Setelah seluruh pertanyaan diisi, tombol unduh menghasilkan JSON. Contoh perintah berikut mengasumsikan kedua JSON sudah berada di folder review.

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
$folder = "..\..\.local\datasets\labels18\review"
$a = Join-Path $folder "BackSketch-18-A.json"
$b = Join-Path $folder "BackSketch-18-B.json"
& $py -m dataset.labels18 merge --pair $a $b
& $py -m dataset.labels18 verify --pair $a $b
Pop-Location
```

Hasil disimpan di `.local/datasets/labels18/consensus`. Penggabungan menolak penilai atau paket tertukar, jawaban belum lengkap, ID asing dan kunci ganda. Status `agree` hanya muncul jika keduanya memilih Ya atau keduanya memilih Tidak. Status `conflict` menandai jawaban tegas yang berbeda, dan `unsure` berarti sedikitnya satu penilai ragu. Jawaban pilot tidak ikut menentukan hasil.
