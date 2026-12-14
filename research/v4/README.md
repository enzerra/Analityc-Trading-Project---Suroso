# Dataset pengembangan BackSketch V4

14 Desember 2026 · [Manifest dan checksum](manifest.json) · [Sumber terkunci](inputs.json) · [Kode](../../apps/api/dataset) · [Audit](audit.py)

**Tujuan** — Siapkan input untuk eksperimen pencarian bentuk dan klasifikasi arah. [Hasil eksperimen arah](results/README.md) tersedia terpisah dari API. V3 tetap melayani permintaan pengguna.

## Isi hasil lokal

Di root proyek, buka `.local/datasets/v4/`. Berkas `.npz` dapat dibaca dengan NumPy dan `allow_pickle=False`. Data mentah, jawaban, paket penilai, model dan prediksi per tanggal tetap di direktori lokal yang diabaikan Git. Repo menyimpan metadata, hash dan hasil agregat.

## Eksperimen model arah

Lihat [protokol](PROTOCOL-ML.md), [laporan](results/README.md), [skor per seri](results/scores.csv) dan [keputusan](results/decision.json). Evaluasi utama memprediksi arah SOL/USD 14 hari sejak penutupan harian CoinGecko. Setiap metode diuji terpisah pada 14 seri, tiga horizon dan tiga tahun dengan jendela latih yang bertambah. Ada 504 pelatihan dan 504 evaluasi pembanding. Pemilihan memakai 2024–2025. Seluruh data tetap historis.

Tiga model pohon memakai sembilan indikator dan kurva 32 titik. Model keempat memakai kurva yang sama dengan [MultiRocket](https://www.aeon-toolkit.org/en/stable/api_reference/auto_generated/aeon.transformations.collection.convolution_based.MultiRocket.html) (`n_kernels=168`) dan [HydraTransformer](https://www.aeon-toolkit.org/en/stable/api_reference/auto_generated/aeon.transformations.collection.convolution_based.HydraTransformer.html) (`n_kernels=8`, `n_groups=8`) dari aeon. Varian ringkas ini menggabungkan fitur MultiROCKET dengan akar hitungan Hydra, kemudian memakai standardisasi dan RidgeClassifier. Semua transformasi yang belajar dari data hanya memakai blok latih. Konfigurasi tetap ada di [models.py](models.py).

### Menjalankan di Windows

Siapkan snapshot privat di `.local/datasets/v4` sesuai [reproduksi dataset](#reproduksi). Eksperimen membaca berkas lokal tanpa API, PostgreSQL atau key. Gunakan lingkungan terpisah dari backend. Jalankan dari root proyek.

```powershell
Set-Location research/v4
if (!(Test-Path .venv/Scripts/python.exe)) { uv venv --python 3.12 .venv }
$py = ".\.venv\Scripts\python.exe"
uv pip sync --python $py --only-binary :all: requirements-win-py312.txt
uv pip check --python $py
& $py -m pytest -q
& $py benchmark.py train --series all
& $py publish.py
```

Perintah akhir memeriksa tanggal, checksum dan prediksi, lalu menulis tiga berkas agregat beserta ringkasannya ke `research/v4/results/`. Perintah ini hanya bekerja secara lokal. Untuk mengulang verifikasi saja jalankan `& $py benchmark.py replay --series all`. Tanpa `--series all`, perintah di `benchmark.py` memakai CoinGecko SOL/USD harian dan laporan lokal hanya berisi seri itu. Opsi `--models XGBoost LightGBM` dapat membatasi **pelatihan**. Evaluasi memerlukan keempat metode.

Hasil sementara berada di `.local/models/v4-02/` per seri, model dan horizon. Setiap kelompok tiga tahun disimpan setelah lengkap, sehingga pelatihan dapat dilanjutkan. Tersimpan 36 model untuk seri utama dan 504 arsip prediksi untuk semua seri. Hanya muat berkas pickle buatan sendiri dari lokasi tepercaya. Checksum mendeteksi perubahan berkas dan tidak menjamin asalnya.

Untuk melatih ulang dari nol, gunakan direktori baru dengan `--out ../../.local/models/v4-ulangan` pada perintah pelatihan dan pemeriksaan. Jangan memilih ulang parameter berdasarkan skor 2026. Hasil mentah bergantung pada versi pustaka, platform dan perangkat keras.

## Ringkasan data pasar

| Seri | Candle | Contoh dengan fitur | Label arah 14 hari tersedia |
|---|---:|---:|---:|
| CoinGecko SOL/USD 1 hari, acuan BackSketch | 2.425 | 2.359 | 2.289 |
| Coinbase SOL/USD 1 jam | 47.803 | 47.669 | 45.317 |
| Coinbase SOL/USD 4 jam | 11.948 | 11.816 | 11.228 |
| Coinbase SOL/USD 1 hari | 1.989 | 1.857 | 1.759 |
| Coinbase 10 aset lain, 1 hari | 22.529 | 22.199 | 21.639 |
| **Total 14 seri** | **86.694** | **85.900** | **82.232** |

Total menghitung setiap interval sebagai satu observasi. Banyak jendela memakai harga yang sama. Seri 4 jam dan harian SOL Coinbase berasal dari penggabungan seri 1 jam. Hindari menghitungnya sebagai sampel independen atau menggabungkan semua baris menjadi satu garis waktu.

### Sumber dan batas data

- [OHLC CoinGecko](https://docs.coingecko.com/reference/coins-id-ohlc-range) SOL/USD 10 April 2020 sampai 30 November 2026 UTC berasal dari tiga arsip T41, T35 dan T40. Hash tiap panel dicocokkan dengan arsip V3. Tanggal 23 Mei 2022 kosong dan tetap menjadi gap. Tanggal candle menunjukkan hari mulai, sedangkan `close_at` berada pada 00.00 UTC hari berikutnya.
- [Market Chart CoinGecko](https://docs.coingecko.com/reference/coins-id-market-chart-range) menyediakan volume 24 jam dalam USD pada timestamp penutupan. Nilai ini berbeda dari volume perdagangan di satu bursa. Untuk fitur volume, pakai nilai dua hari sebelumnya karena provider dapat merevisi data. Arsip retrospektif ini tidak menjamin rekonstruksi versi harga yang tersedia secara langsung pada masa lalu.
- [Coinbase Exchange](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles) memakai awal interval dalam detik UTC dan volume aset dasar per candle. Data SOL per jam dimulai pada Juni 2021. Sebanyak 413 interval dengan nol transaksi dikeluarkan. Dua candle awal yang terisolasi tidak memenuhi pemanasan fitur. Agregasi 4 jam dan harian mensyaratkan seluruh jam tersedia dan sejajar waktu UTC. Tidak ada pengisian harga dari bursa lain.
- Aset pendukung USD meliputi BTC, ETH, LTC, BCH, LINK, ADA, DOGE, AVAX, DOT dan XLM. Permintaan mencakup rentang acuan. Hari pertama yang tersedia bergantung pada aset. Pemilihan aset ini untuk eksplorasi dan mengandung bias seleksi.

### Format dan pemisahan waktu

Di setiap direktori seri, `candles.npz` memuat OHLC, volume dan `close_at`. Berkas `X.npz` dan `y.npz` berpasangan pada `close_at`. Setiap baris dimulai setelah 34 candle berurutan. Setelah gap, semua indikator dimulai kembali.

- **X** memuat perubahan 1 dan 20 candle dalam persen, RSI Wilder 14, ATR Wilder 14 relatif terhadap close, MACD EMA 12/26, garis sinyal EMA 9 dan histogram relatif terhadap close, volatilitas log return 20 candle, rasio volume terhadap rata-rata 20 candle sebelumnya, dan kurva 17 penutupan yang diinterpolasi menjadi 32 titik dengan skala 0–1. Satuan waktu indikator mengikuti candle. `regime` adalah kategori deskriptif naik, turun atau menyamping dari pergerakan log 20 candle terhadap simpangan baku log return dikali akar 20. Ambang ini bersifat eksploratif.
- **y** berisi perubahan persen harga penutupan dan arah `up`, `down` atau `flat` pada 7, 14 dan 30 **hari kalender**. Hanya gunakan status `ok`. Status `gap` menandai interval yang terputus, `boundary` berarti melewati batas blok dan `pending` berarti tanggal target sesudah akhir arsip. Nilai yang belum tersedia menjadi string kosong dan NaN. Tersedia 84.066, 82.232 dan 78.040 label untuk ketiga horizon.
- **Evaluasi** memakai blok berdasarkan waktu penutupan UTC. Blok awal sebelum 2024 menjadi data latih. Model diuji pada 2024, lalu jendela latih diperluas untuk 2025 dan 2026. Label yang melewati batas dibuang pada semua blok. Riwayat sebelum batas boleh menjadi konteks fitur. Pelajari skala dan parameter hanya dari blok latih. Jangan masukkan tanggal, ID atau nama blok ke model.

Contoh dari direktori `apps/api` untuk memilih pasangan X dan y tanpa mengacak waktu.

```python
from dataset.build import DEST, verify_output
from dataset.folds import walk_forward

verify_output(DEST)
for year, (x_train, y_train), (x_test, y_test) in walk_forward(
    DEST / "coingecko_SOL_USD_1d", horizon=14
):
    print(year, x_train["curve"].shape, x_test["curve"].shape)
```

Tahun 2024–2026 sudah pernah dianalisis. Untuk menilai generalisasi, bekukan pilihan algoritma dan batas kesalahan terlebih dahulu lalu gunakan periode berikut yang belum pernah diperiksa.

## Pola dan sketsa

| Berkas | Penggunaan |
|---|---|
| `sol_patterns.npz` | 2.393 jendela asli 17 hari SOL/USD CoinGecko yang lengkap. `day` adalah tanggal candle terakhir, `x17` kurva relatif, `x32` versi interpolasi. |
| `pilot_labels.npz` | 654 jendela punya setidaknya satu label awal. Kolom DB, DT, HS, IH memakai 1 positif, 0 negatif, −1 tidak diketahui. Hanya 55 pasangan hari dan jenis berlabel positif. Label AI dan sampel pilihan terdahulu dipisahkan dari konsensus manusia. |
| `qetch.npz` | 1.200 sketsa, 150 peserta, 8 tugas. 840 latih, 176 validasi, 184 uji, dipisahkan per peserta. Hanya koordinat normalisasi, kode tugas, kelompok anonim dan pembagian. Sumber [Qetch](https://github.com/huda-lab/qetch/tree/42193ccad9bc85cceff3bc854a103d5aecfeaca0) mencakup saham dan seri lain. Sketsa ini belum mengukur relevansi pada SOL. |
| `synthetic_train.npz` | 50.000 kurva dengan 32 titik. Masing-masing 10.000 Double Bottom, Double Top, Head & Shoulders, Inverse dan bentuk tanpa penembusan akhir. Label mengikuti desain pembangkit. Hanya untuk latihan dan tes teknis. |

## Penilaian manusia

Gunakan berkas privat `.local/v4-review/Penilai-A.html` dan `Penilai-B.html` di browser masing-masing penilai. Keduanya menampilkan grafik yang sama dalam urutan dan ID berbeda. Jangan memperlihatkan harga setelah titik terakhir, skor mesin atau jawaban orang lain. Paket Excel T41 lama tetap terpisah.

1. Pilih pola yang baru terkonfirmasi pada titik hijau. Gunakan NONE bila tidak ada dan ? bila ragu. Progres disimpan lokal jika browser mengizinkan.
2. Unduh JSON secara berkala. Gunakan **Muat jawaban** untuk melanjutkan pada perangkat lain. Hindari berbagi file mentah di ruang publik.
3. Untuk menggabungkan dua ekspor, letakkan keduanya di `.local/v4-review/`. Jalankan dari `apps/api`.

```powershell
$review = "../../.local/v4-review"
& .\.venv\Scripts\python.exe -m dataset merge "$review/BackSketch-V4-A.json" "$review/BackSketch-V4-B.json" "$review/BackSketch-Consensus.npz"
```

Hanya kesepakatan eksplisit menjadi label. Perbedaan, ragu dan kosong menghasilkan −1. Hasil parsial dapat digabungkan untuk memantau cakupan. Berikan nama keluaran baru untuk setiap revisi. Belum ada konsensus manusia saat paket ini dibuat.

## Reproduksi

Gunakan lingkungan Python 3.12 dari [setup](../../README.md#windows-dengan-powershell). Input lama yang diperlukan adalah `.local/history/{T41,T35,T40}/ohlc_*.json` dan `.local/Batch_2634095_batch_results.csv`. Input tambahan berada di `.local/v4-input/`. Pengunduhan hanya diperlukan bila cache belum lengkap. Satu permintaan CoinGecko Pro untuk volume harian memakai key dari konfigurasi lokal. Coinbase memakai endpoint publik tanpa key. Jika data provider berubah, build berhenti saat checksum berbeda.

```powershell
# Mulai dari root proyek
Set-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m dataset verify
$env:PYTHONPATH = (Get-Location).Path
& $py ../../research/v4/audit.py
& $py -m pytest -q -k dataset

# Hanya untuk mengisi cache atau membuat salinan baru
& $py -m dataset fetch
& $py -m dataset --folder ../../.local/datasets/ulangan build
& $py -m dataset --folder ../../.local/datasets/ulangan review --out ../../.local/penilai-ulangan
```

Build menolak menimpa direktori yang ada. Pada mesin ini dua build dari cache sama menghasilkan 46 berkas identik secara SHA-256. Audit memeriksa 257.700 pasangan contoh dan horizon beserta 126 pembagian evaluasi. Hash kompresi atau pembulatan dapat berubah di platform lain. Manifest, angka dan data sendiri tetap harus diperiksa sebelum mengganti versi.
