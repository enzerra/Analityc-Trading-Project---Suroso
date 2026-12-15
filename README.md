# BackSketch · API Solana

**[Head & Shoulders dan Inverse HS-08](research/shoulders/hs08/README.md)** · Modul riset dari [trading-suroso](https://github.com/sropi/trading-suroso/tree/6e247f00aaf775f415967dc0c0bc9b4c9b9af934). Jalankan `.\backsketch.ps1 shoulders` untuk memindai candle SOL/USD harian yang sudah tutup dari cache CoinGecko yang sama dengan Retest. Hasil berisi tanggal konfirmasi dan lima pivot di `.local/shoulders/hs08-sol.csv`. Data tetap lokal. [Laporan PDF](output/pdf/BackSketch-HS-08.pdf). Kedua pola masih di bawah target pada panel pasar. Preset default tetap 3.1.5.

Perintah `.\backsketch.ps1 check` juga menguji modul HS-01 sampai HS-08. Semua berkas publik diperiksa. Satu tes tambahan memeriksa metadata Coinbase privat bila `.local/zec-to-sol/coinbase/metadata.json` tersedia.

**[Bullish dan Bearish Pin Bar SOL/USD](research/pinbar/README.md)** · Jalankan `.\backsketch.ps1 pinbar` dengan cache CoinGecko dan Bitstamp. Kandidat V2 mencapai ambang presisi, recall dan F1 pada pilot AI. Penilaian independen masih menunggu dua formulir lengkap. Backtest arah harga tersedia terpisah.

**[Bullish Retest SOL/USD v2](research/focus3/RETEST-TIGHT.md)** · Versi eksperimen dapat dipantau lewat `retest-check` dan `retest-live`. Dengan cache empat sumber, jalankan `.\backsketch.ps1 retest-benchmark` untuk uji ulang dan `.\backsketch.ps1 retest-blind` untuk meninjau grafik anonim. Uji independen lewat `retest-shape` masih menunggu data dan penilaian baru.

**[Uji deteksi bentuk untuk 18 pola](research/focus3/RETEST-SHAPE.md)** · Setelah memperbarui cache SOL/USD, jalankan `.\backsketch.ps1 retest-shape`. Evaluasi memisahkan presisi, recall dan F1 tiap pola dari backtest arah. Kandidat Bullish Retest baru menunggu penilaian independen.

**[Pantau Bullish Retest SOL/USD](research/focus3/RETEST-DIRECTION-RESULTS.md)** · Setelah setup, jalankan `.\backsketch.ps1 retest-live` untuk memeriksa harga spot serta sinyal harian, atau tambahkan `-Watch` untuk memantau. Gunakan `.\backsketch.ps1 retest-check` untuk menguji ulang cache tanpa jaringan. Kedua kandidat riset dibandingkan dengan 3.1.5 secara terpisah dari API demo.

**[Gambar pola sendiri dan bandingkan dengan metode bawaan](docs/draw-pattern.md)** · Demo lokal SOL/USD 1D. Setelah membuat laporan `demo-methods`, jalankan `.\backsketch.ps1 demo-draw` dan buka [127.0.0.1:8102](http://127.0.0.1:8102). Pilih arah, gambar pola lalu klik **Cari pola**. Demo membaca snapshot laporan yang sama dan tidak menyimpan sketsa.

**Baru melanjutkan proyek ini? Mulai dari [panduan serah terima tim](docs/HANDOFF.md).** Panduan mencakup alur produk, langkah dari clone baru, peta kode, hasil uji, keterbatasan data, dan pekerjaan berikutnya. Untuk sembilan metode gunakan demo port **8101**.

**[Hasil historis SOL/USD per pola](docs/hasil-historis.md)** · [CSV untuk 18 pola](docs/historis-3.1.5.csv). Pilih metode, arah dan horizon 7, 14 atau 30 hari. Klik nama pola untuk memeriksa kejadian yang sesuai, berlawanan atau belum bisa dinilai.

**[Demo 3.1.5 dan uji deteksi 18 pola](research/labels18/holdout315/README.md)** · 560 grafik tambahan dari 96 aset, termasuk 224 grafik untuk konfirmasi akhir. [Perbandingan tiga versi](research/labels18/holdout315/comparison.csv). Skor ini mengukur kecocokan bentuk dengan label visual AI.

**[Dataset visual 18 pola v2](research/labels18/v2/README.md)** · 912 grafik, 78 aset, 2.848 penilaian AI, 493 contoh positif. [Pertumbuhan per pola](research/labels18/v2/growth.csv) · [Hasil deteksi 3.1.3](research/labels18/v2/benchmark.csv) · [Versi awal](research/labels18/README.md). Fitur backtest pengguna tetap memakai SOL/USD.

**[Arsip 3.1.3 · 9 metode dan 18 pola](docs/engine-v3.1.md)** — Uji support, resistance, breakout, retest, segitiga, triple, engulfing, pin bar dan dua keluarga lama pada SOL/USD. [Audit pola terlewat](docs/hasil-fn.csv) · [Validasi 494 grafik](docs/validasi-494.csv) · [Skor lengkap 27 backtest](docs/methods-results-3.1.3.csv) · [Contoh JSON](docs/methods-examples.json).

Di Windows yang sudah menjalankan setup, gunakan perintah berikut dari root.

```powershell
.\backsketch.ps1 demo-methods -Horizons 14,7,30
Invoke-Item -LiteralPath .\.local\methods-315\BackSketch.html
```

API demo terpisah di [127.0.0.1:8101/docs](http://127.0.0.1:8101/docs) dengan skema PostgreSQL `backsketch_methods`. API biasa tetap memakai konfigurasi sendiri di 8100. Gunakan `stop-methods` untuk menghentikan demo saja. Laporan HTML memuat data harga lokal dan dapat dibuka tanpa internet.

Backend untuk menyimpan pola grafik dan menghitung seberapa sering harga bergerak sesuai arah yang diuji pada candle harian SOL/USD. FastAPI menjalankan enam modul dalam satu proses dengan PostgreSQL. Mesin menyediakan pola custom, Double Bottom / Top dan Head & Shoulders / Inverse.

[Evaluasi visual T41](docs/blind-review.md) · [Mesin v2 dan hasil perbandingan](docs/engine-v2.md) · [PRD](docs/PRD.md) · [API](docs/api.md) · [OpenAPI](docs/openapi.json) · [Contoh JSON sintetis](docs/examples.json) · [Hasil uji](docs/validation.md) · [Checklist](tasks/todo.md)

[Uji lokal V3 dan Top 5](docs/engine-v3.md) · [Riset V3](research/v3-evidence/README.md) · [Laporan V3](research/v3-evidence/BackSketch-Riset-V3.pdf) · [Riset pra-V3](research/pre-v3/README.md)

[Dataset pengembangan V4](research/v4/README.md) mencakup data pasar, sketsa, pola sintetis, validasi per tahun dan dua paket penilaian offline. Proses ini berjalan terpisah dari API.

[Hasil eksperimen arah V4](research/v4/results/README.md) membandingkan Random Forest, XGBoost, LightGBM dan MultiROCKET-Hydra ringkas pada 14 seri. [Panduan eksperimen](research/v4/README.md#eksperimen-model-arah) menjelaskan cara melatih dan memeriksa kembali prediksinya. Eksperimen ini terpisah dari demo 3.1.5.

## Windows dengan PowerShell

[Laporan pengujian Windows dan cara mengulangnya](docs/windows-validation.md)

Jalankan dari root repositori dengan Git, uv, curl dan tar di PATH. Mode ini menggunakan PostgreSQL 17 portabel di folder proyek. Gunakan satu cara menjalankan database pada port 55432.

```powershell
.\backsketch.ps1 setup
.\backsketch.ps1 status
```

Perintah `setup` memasang Python 3.12 dan paket sesuai lockfile, memeriksa SHA-256 [arsip PostgreSQL dari EDB](https://www.enterprisedb.com/download-postgresql-binaries), membuat database lokal, menjalankan migrasi, lalu membuka layanan pada [127.0.0.1:8100/docs](http://127.0.0.1:8100/docs). Untuk instalasi baru, skrip membuat `.env` berisi password acak. Jika file sudah ada, pertahankan `POSTGRES_PASSWORD`, kosongkan `DATABASE_URL` dan masukkan key CoinGecko Pro ke `COINGECKO_API_KEY` untuk data pasar. Setelah mengubah konfigurasi, jalankan `stop` lalu `start`.

| Perintah dari root | Kegunaan |
|---|---|
| `.\backsketch.ps1 start` | Menyalakan kembali database dan API setelah restart Windows |
| `.\backsketch.ps1 status` | Memeriksa proses lokal dan katalog SOL |
| `.\backsketch.ps1 check` | Memeriksa migrasi, tes backend offline, checksum dan kedua rangkaian tes riset |
| `.\backsketch.ps1 demo` | Memulai layanan bila perlu dan menjalankan dua strategi bawaan serta satu pola custom pada SOL/USD 2022–2025. Menampilkan Top 5 per arah dan bukti pivot DC bila tersedia |
| `.\backsketch.ps1 start-methods` | Menyalakan API demo V3.1 tanpa membuat backtest |
| `.\backsketch.ps1 demo-methods` | Menjalankan sembilan metode pada 2022–2025 untuk 14 hari dan menulis laporan ke `.local/methods-315` |
| `.\backsketch.ps1 stop-methods` | Menghentikan API demo V3.1 saja |
| `.\backsketch.ps1 stop` | Menghentikan API utama, API demo bila berjalan dan PostgreSQL lokal tanpa menghapus data |

Demo membuat sesi dan hasil baru di database. Jika cache kosong, pengambilan harga memakai sembilan permintaan CoinGecko sebelum retry. Setiap sesi terpisah dari browser. Untuk mencoba lewat Swagger, panggil **GET /api/v1/coins** terlebih dahulu, lalu **GET /api/v1/strategies** dari host yang sama. Nomor versi di Swagger adalah versi API. Cek `engine_version` pada hasil backtest untuk versi mesin.

Simpan `.env` dan `.local` secara privat. Folder `.local` berisi database, password admin, binari, serta log `postgres.log` dan `api.log`. Hindari membagikan atau menghapusnya. Hentikan proses setelah backtest aktif selesai. Untuk database eksternal atau Docker gunakan langkah manual berikut.

## Jalankan lokal dengan Docker Compose

Gunakan Python 3.12, uv, Docker Compose dan PostgreSQL 17. Perintah berikut dimulai dari root repo. Untuk instalasi baru, buat `.env` dengan password unik. Perintah ini mempertahankan file yang sudah ada.

```bash
python3 - <<'PY'
import os, secrets
from pathlib import Path
if not Path(".env").exists():
    with os.fdopen(os.open(".env", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
        f.write("POSTGRES_PASSWORD=" + secrets.token_hex(32) + "\n")
PY
docker compose up -d --wait db
cd apps/api
uv sync --locked --python 3.12
uv run --locked alembic upgrade head
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8100 --no-access-log
```

Swagger UI tersedia di [localhost:8100/docs](http://127.0.0.1:8100/docs). PostgreSQL lokal hanya mendengarkan pada 127.0.0.1 port 55432. Untuk server lain, isi `DATABASE_URL` PostgreSQL melalui environment. Migrasi memakai konfigurasi yang sama dengan API.

Sediakan `COINGECKO_API_KEY` sebagai secret runtime server sebelum mengambil harga baru. Proses tetap bisa menjalankan OpenAPI, sesi, strategi, tes offline dan cache yang masih segar tanpa key. Simpan kredensial di luar Git dan frontend. Lihat [.env.example](.env.example) untuk nama variabel. Sesudah mengubah environment, mulai ulang proses API. Jangan mengganti password volume PostgreSQL aktif hanya dengan mengedit file.

## Uji alur

Gunakan satu sesi HTTP untuk seluruh langkah. Jalankan contoh dari `apps/api` saat API aktif. Pada cache kosong, permintaan empat tahun memakai sembilan potongan CoinGecko bila tidak perlu retry.

```bash
uv run --locked python - <<'PY'
from uuid import uuid4
import httpx

with httpx.Client(base_url="http://127.0.0.1:8100/api/v1/", timeout=65) as c:
    c.get("coins").raise_for_status()
    strategies = c.get("strategies").raise_for_status().json()["items"]
    method = next(s for s in strategies if s["name"].startswith("Double"))
    start, end = "2022-01-01", "2025-12-31"
    chart = c.get("market/solana", params={"start": start, "end": end}).raise_for_status().json()
    body = dict(strategy_id=method["id"], coin_id="solana", start_date=start,
                end_date=end, directions=["bullish", "bearish"],
                expected_dataset_hash=chart["dataset_hash"])
    r = c.post("backtests", headers={"Idempotency-Key": str(uuid4())}, json=body)
    data = r.raise_for_status().json()
    print(data["summary"], data["warnings"])
    url = f"backtests/{data['id']}/matches"
    items = c.get(url).raise_for_status().json()["items"]
    if items:
        print(c.get(url + "/" + items[0]["id"]).raise_for_status().json())
PY
```

- Mulai dengan GET `/api/v1/coins`. Cookie HttpOnly berlaku 24 jam. Setelah sesi kedaluwarsa, sesi baru tidak mengambil alih data sesi lama. Gunakan host yang sama secara konsisten, misalnya `127.0.0.1` untuk frontend dan API, atau proxy satu situs.
- Untuk browser lintas origin, tambahkan origin eksplisit ke `ALLOWED_ORIGINS` dan gunakan `credentials: "include"`. Cookie SameSite=Lax memerlukan situs yang sama. HTTPS harus diteruskan dengan benar oleh proxy tepercaya agar cookie Secure.
- POST memerlukan UUID baru untuk tindakan baru. Bila koneksi terputus, ulangi body dan key yang sama. Setelah gagal pasti, pakai key baru. PUT memakai `expected_version`. Lihat [contoh custom](docs/api.md#strategi).
- Untuk [uji V3](docs/engine-v3.md), isi `MATCHING_ENGINE_VERSION=3.0.0` di `.env`. Versi bawaan repo tetap `2.0.0`. Pilih `1.0.0` untuk mereproduksi mesin awal. Restart setelah perubahan. Setiap run merekam `engine_version` untuk replay.
- Untuk melihat lima kecocokan teratas di luar sampel, panggil GET `/api/v1/backtests/{id}/matches?direction=bullish&view=top5`. Urutan default tetap kronologis.
- Default sementara DTW, ambang 85, horizon 14 hari dan batas gerak 0%. `ALGORITHM=mae` mengaktifkan pembanding. Batas 2 run aktif per proses dan 30 detik per run dapat diubah. Gunakan satu worker saat menguji batas ini.

## Verifikasi

Semua perintah berikut dijalankan dari `apps/api`. Gunakan database pengembangan atau uji. Setiap tes database membuat dan menghapus skema PostgreSQL unik sehingga role pengujian perlu hak CREATE SCHEMA. Tes standar tidak memakai jaringan eksternal.

```bash
uv run --locked python -m pytest -q
uv run --locked ruff check app tests alembic review
uv run --locked ruff format --check app tests alembic review
uv run --locked alembic check
```

T41 membandingkan tiga versi terhadap 615 grafik SOL/USD dari 2020–2021. Jalankan `uv run --locked python -m review pilot` untuk melihat hasil offline. Lihat [prosedur penilaian, ekspor dan impor Excel](docs/blind-review.md). Label awal dibuat satu asisten AI. Validasi oleh dua penilai manusia masih terbuka.

T40 memakai data terpisah Januari–November 2026. Gunakan `BACKSKETCH_HOLDOUT_DIR` untuk file privat 2026 dan lihat [protokol evaluasi](docs/engine-v2.md).

Uji opt-in berikut dapat memakai kredit CoinGecko. T09 selalu membaca provider. Untuk T35, T36 dan T39, variabel opsional `BACKSKETCH_OHLC_DIR` dapat menunjuk ke folder privat dengan file `ohlc_*.json` berisi array OHLC respons asli 2022–2025. Tanpa folder, tiap tes mengambil data sekali sebelum memakai cache. T35 memeriksa hash sebelum memakai label lama. Menjalankan ulang T35 hanya mereproduksi laporan yang sudah pernah dilihat.

```bash
uv run --locked python -m pytest -q -s -m live -k t09
uv run --locked python -m pytest -q -s -m live -k t35
uv run --locked python -m pytest -q -s -m performance -k t36
uv run --locked python -m pytest -q -s -m live -k t39
uv run --locked python -m pytest -q -s -m live -k t40
```

Untuk memperbarui kontrak dari aplikasi, jalankan `uv run --locked python -c 'from app.main import app; import json; print(json.dumps(app.openapi(), ensure_ascii=False, indent=2))' > ../../docs/openapi.json`. Contoh JSON berasal dari fixture 12 hari dan tidak memuat kredensial.

## Operasional

- Hentikan server dengan Ctrl+C. Dari root, `docker compose stop db` mempertahankan volume. Migrasi terbaru adalah `004`. Tes T38 menguji turun ke base dan naik lagi hanya pada skema sementara kosong. Sebelum memigrasikan data bernilai, buat dan uji pemulihan backup. Untuk rollback gunakan versi aplikasi dan backup database yang berpasangan. Downgrade seed ditolak bila hasil memakai template tersebut.
- Penyimpanan snapshot dan cache berada di PostgreSQL. Sesi kedaluwarsa membatasi akses, tanpa penghapusan fisik otomatis. Sebelum publikasi, tentukan retensi dan izin distribusi, pembatasan trafik di proxy, domain HTTPS, aturan lomba, atribusi dan masa berlaku akses. Jangan mengekspos layanan pengembangan langsung ke publik.
- Data pasar berasal dari [CoinGecko](https://www.coingecko.com/en/api). [Referensi OHLC](https://docs.coingecko.com/reference/coins-id-ohlc-range) dan [pemakaian API](https://docs.coingecko.com/reference/api-usage). Hasil historis hanya mengukur ketepatan arah. Sistem tidak mengirim order.
