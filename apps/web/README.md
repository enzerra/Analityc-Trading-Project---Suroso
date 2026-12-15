# BackSketch web

Jalankan FastAPI dari [panduan root](../../README.md). Buka [landing page](http://127.0.0.1:8100/) atau [workspace](http://127.0.0.1:8100/workspace/). Folder `dist` berisi HTML, CSS, JavaScript dan font yang langsung disajikan server. Edit file di sini, lalu muat ulang halaman. Tidak ada bundler atau proses Node di produksi.

## Alur data

- `workspace/api.js` memulai sesi melalui `GET /api/v1/coins`. Semua panggilan memakai cookie di host yang sama. Gunakan host yang konsisten. Sesi API berlaku 24 jam. Riwayat hasil di UI berlaku untuk tab yang sedang dibuka.
- Workspace membaca cakupan cache terakhir sampai empat tahun. Saat cache kosong dan provider siap, rentang awal mengikuti demo tim dari 1 Januari 2022 sampai 31 Desember 2025. Server mengambil data yang belum ada dan dapat memakai kredit CoinGecko Pro. Simpan key hanya di `.env` server.
- Tanpa key dan tanpa cache, respons koin memberi header `X-BackSketch-Market: unconfigured` agar pengguna bisa memilih simulasi tanpa meminta harga. [Mode demo langsung](http://127.0.0.1:8100/workspace/?demo=1) menjalankan pemindai lokal. CSV, anotasi dan simulasi tidak dikirim ke API. Untuk kembali, pilih **Manage data** lalu **Connect to server**.
- Chart memerlukan minimal enam candle harian UTC berurutan. Data dengan gap ditolak agar jarak hari dan horizon tetap akurat. Saat periode dipersempit, klien mengecek kembali bar terhadap chart dan mengirim hash periode itu. Hasil yang tidak cocok dengan snapshot atau jumlah kejadian ditolak.
- API utama mendukung dua keluarga pola bawaan dan sketsa custom. Titik template diambil dari slot strategi server. Versi disimpan per arah, bullish lalu bearish. Simpan sketsa sebelum menguji. Horizon server 7, 14 atau 30 hari. Daftar strategi dan kejadian menggunakan pagination API v1. Lihat [kontrak API](../../docs/api.md).
- Heatmap membaca [snapshot CoinGecko](dist/workspace/coingecko.json) yang bertanggal. Aktivitas harga dan kedalaman pasar pada snapshot tidak mengukur likuidasi aktual. Snapshot ini tidak menjadi input backtest. Demo penelitian sembilan metode dan perbandingan tetap memakai [alur tim](../../docs/draw-pattern.md).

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

Tes berikut memerlukan PostgreSQL dari setup repo dan environment Playwright di atas. Jalankan dari root repo. Pytest membuat skema sementara dan menyalakan FastAPI pada port localhost acak. Hanya provider harga yang diganti dengan candle sintetis. Tes mencakup sesi, penyimpanan versi, perubahan rentang, backtest, detail hasil, pembukaan ulang strategi dan heatmap. Skema dibersihkan setelah tes.

```powershell
Set-Location apps/api
$env:BACKSKETCH_BROWSER = "1"
.\.venv\Scripts\python.exe -m pytest tests/test_web.py -q -s
```
