# BackSketch web

Jalankan FastAPI dari [panduan root](../../README.md). Buka [landing page](http://127.0.0.1:8100/) atau [workspace](http://127.0.0.1:8100/workspace/). Folder `dist` berisi HTML, CSS, JavaScript dan font yang langsung disajikan server. Edit file di sini, lalu muat ulang halaman. Tidak ada bundler atau proses Node di produksi.

## Alur data

- `workspace/api.js` memulai sesi melalui `GET /api/v1/coins`. Semua panggilan memakai cookie di host yang sama. Gunakan host yang konsisten. Sesi API berlaku 24 jam. Riwayat hasil di UI berlaku untuk tab yang sedang dibuka.
- Workspace membaca cakupan cache terakhir sampai empat tahun. Saat cache kosong dan provider siap, server menentukan empat tahun sampai hari UTC terakhir yang sudah selesai. Server mengambil data yang belum ada dan dapat memakai kredit CoinGecko Pro. Simpan key hanya di `.env` server.
- Tanpa key dan tanpa cache, respons koin memberi header `X-BackSketch-Market: unconfigured` agar pengguna bisa memilih simulasi tanpa meminta harga. [Mode demo langsung](http://127.0.0.1:8100/workspace/?demo=1) menjalankan pemindai lokal. CSV, anotasi dan simulasi tidak dikirim ke API. Untuk kembali, pilih **Manage data** lalu **Connect to server**.
- Chart memerlukan minimal enam candle harian UTC berurutan. Data dengan gap ditolak agar jarak hari dan horizon tetap akurat. Saat periode dipersempit, klien mengecek kembali bar terhadap chart dan mengirim hash periode itu. Hasil yang tidak cocok dengan snapshot atau jumlah kejadian ditolak.
- Aplikasi web menggunakan engine 3.1.5 secara default. Nilai eksplisit `MATCHING_ENGINE_VERSION` tetap diutamakan. Untuk instalasi lama dengan nilai 2.0.0, ubah menjadi 3.1.5 di `.env` lalu mulai ulang server agar tujuh metode OHLC muncul. Factory API dan skrip riset tetap memiliki default sendiri. Titik template diambil dari slot strategi server. Versi disimpan per arah, bullish lalu bearish. Simpan sketsa sebelum menguji. Horizon server 7, 14 atau 30 hari. Daftar strategi dan kejadian menggunakan pagination API v1. Lihat [kontrak API](../../docs/api.md).

## Compare methods

Jalankan satu backtest lalu pilih **Compare methods**. Pilih 2–9 metode pada arah, periode, horizon dan batas gerak yang sama. Sketsa tersimpan satu arah tersedia jika arah tersebut dipilih. Metode Double dan Head & Shoulders serta sketsa menggunakan ambang kemiripan yang sama. Tujuh keluarga berbasis aturan OHLC tidak memakai skor kemiripan. Di mode simulasi dan CSV hanya metode pemindai lokal yang tersedia.

Garis pada grafik menunjukkan persentase kumulatif prediksi benar per tanggal evaluasi. Beberapa hasil di hari yang sama dihitung bersama. Pilihan 90D, 6M (180 hari), 1Y (365 hari) dan All mengatur jendela evaluasi. Hasil yang belum punya harga target ditampilkan terpisah. Jika semua metode bawaan server, **Shared dates** memakai tanggal konfirmasi yang memenuhi syarat riwayat dan target untuk semua metode dari `GET /api/v1/comparisons`. Perbandingan dengan sketsa memakai hasil masing-masing backtest dan memeriksa kesamaan hash data serta versi mesin.

## Liquidity heatmap

- **Test period** menghitung frekuensi penutupan harian per rentang harga. Pilih titik hasil untuk memeriksa sinyal di chart. **Hourly snapshot** memakai [data tersimpan](dist/workspace/coingecko.json) dan tanggal tersendiri.
- **Market depth** menampilkan estimasi biaya USD untuk menggerakkan SOL/USD ±2% per bursa dari [CoinGecko tickers](https://docs.coingecko.com/reference/coins-id-tickers). Workspace menggunakan cookie sesi di `GET /workspace/depth.json`. Feed mengambil halaman pertama berdasarkan trust score, menyaring pasar non-USD, anomali dan kutipan lama. Cache server dibagi per proses selama 120 detik termasuk saat provider gagal. Polling berhenti saat tab tersembunyi, panel ditutup atau hasil dibatalkan.
- **Depth history** menyimpan maksimal 30 observasi bertanggal berbeda dalam memori tab. Nilai terakhir atau snapshot cadangan diberi label saat pembaruan gagal. Depth tidak pernah masuk ke perhitungan backtest. Data ini tidak mengukur posisi likuidasi.

## Pengujian

Gunakan Node.js 22+ dari folder `apps/web` untuk tes frontend. Tes browser memerlukan Playwright yang dapat diimpor oleh Node dan browser Chromium atau Edge yang sesuai. Untuk instalasi sementara di luar source tree, jalankan dari root repo di PowerShell.

```powershell
npm install --prefix .local/web-tests --no-save playwright
$env:NODE_PATH = (Resolve-Path .local/web-tests/node_modules).Path
$env:BROWSER_CHANNEL = "msedge"
Set-Location apps/web
node test.cjs
node tests/contract.cjs
node tests/levels.cjs
node tests/browser.cjs
```

Tes berikut memerlukan PostgreSQL dari setup repo dan environment Playwright di atas. Jalankan dari root repo. Pytest membuat skema sementara dan menyalakan FastAPI pada port localhost acak. Harga dan depth memakai data sintetis. Tes mencakup sesi, penyimpanan versi, perubahan rentang, backtest, detail hasil, pembukaan ulang strategi, perbandingan dan heatmap. Skema dibersihkan setelah tes.

```powershell
Set-Location apps/api
$env:BACKSKETCH_BROWSER = "1"
.\.venv\Scripts\python.exe -m pytest tests/test_web.py -q -s
```
