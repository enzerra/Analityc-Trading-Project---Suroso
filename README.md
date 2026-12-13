# BackSketch · API Solana

Backend untuk menyimpan pola chart dan menguji prediksi bullish atau bearish pada candle harian SOL/USD. FastAPI menjalankan enam modul dalam satu proses dengan PostgreSQL. Mesin menyediakan pola custom, Double Bottom / Top dan Head & Shoulders / Inverse.

[Evaluasi visual T41](docs/blind-review.md) · [Mesin v2 dan hasil perbandingan](docs/engine-v2.md) · [PRD](docs/PRD.md) · [API](docs/api.md) · [OpenAPI](docs/openapi.json) · [Contoh JSON sintetis](docs/examples.json) · [Hasil uji](docs/validation.md) · [Checklist](tasks/todo.md)

[Riset sebelum V3 dan cara menjalankan 15 tes](research/pre-v3/README.md) · [Laporan PDF](research/pre-v3/BackSketch-Riset-Model.pdf)

## Jalankan lokal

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
- Mesin default `MATCHING_ENGINE_VERSION=2.0.0` memperluas durasi pola bawaan. Pilih `1.0.0` untuk mereproduksi mesin lama. Restart setelah perubahan. Setiap run merekam versi di `engine_version` dan tetap bisa diputar ulang.
- Default sementara DTW, ambang 85, horizon 14 hari dan batas gerak 0%. `ALGORITHM=mae` mengaktifkan pembanding. Batas 2 run aktif per proses dan 30 detik per run dapat diubah. Gunakan satu worker saat menguji batas ini.

## Verifikasi

Semua perintah berikut dijalankan dari `apps/api`. Gunakan database pengembangan atau uji. Setiap tes database membuat dan menghapus skema PostgreSQL unik sehingga role pengujian perlu hak CREATE SCHEMA. Tes standar tidak memakai jaringan eksternal.

```bash
uv run --locked python -m pytest -q
uv run --locked ruff check app tests alembic review
uv run --locked ruff format --check app tests alembic review
uv run --locked alembic check
```

T41 membandingkan dua versi terhadap 615 grafik SOL/USD dari 2020–2021. Jalankan `uv run --locked python -m review pilot` untuk melihat hasil offline. Lihat [prosedur penilaian, ekspor dan impor Excel](docs/blind-review.md). Label awal dibuat satu asisten AI. Validasi oleh dua penilai manusia masih terbuka.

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
