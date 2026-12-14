# Kontrak API BackSketch v1

[PRD](PRD.md) · [Rencana](../tasks/plan.md) · [Checklist](../tasks/todo.md)

**Implementasi 1.0.0** — [Unduh OpenAPI](openapi.json), [contoh JSON dari tes](examples.json) dan [contoh metode V3.1](methods-examples.json) untuk integrasi. Mulai dengan GET `/api/v1/coins` dan pertahankan cookie. Data di contoh bersifat sintetis. [Bukti dan batas pengujian](validation.md).

[Mesin 3.1](engine-v3.1.md) menambahkan tujuh keluarga dan perbandingan. Demo di port 8101 menggunakan [mesin 3.1.5](../research/labels18/holdout315/README.md) dengan profil `ohlc-6` dan cookie `bs_methods_session` tersendiri. Gunakan URL dasar yang sama untuk semua panggilan dalam satu sesi. Versi 3.1.0 sampai 3.1.4 tetap tersedia untuk memutar ulang hasil sebelumnya.

Server memakai DTW dan [mesin 2.0.0](engine-v2.md) untuk run baru secara default. API tetap v1. Baca `engine_version` dari respons setiap run. File contoh lama memuat hasil mesin 1.0.0 yang tetap dapat dibuka. Versi dipilih oleh server. Gunakan key baru bila membandingkan dua versi. Lihat `config.algorithm` dan `counts` per arah pada respons run. Setiap hitungan menunjukkan `checked`, `skipped_gap`, `passed_score`, `passed_rule` dan `accepted`. API mengembalikan 415 `JSON_REQUIRED` bila penulisan tidak memakai application/json. Batas body 64 KiB. Contoh dan skema ini untuk integrasi satu situs.

## Aturan lintas endpoint

[Mesin 3.0.0](engine-v3.md) tersedia untuk uji lokal. Server menyimpan profil `config.double_rules` pada run V3. Profil berlaku khusus untuk Double Top dan Double Bottom. Run yang menggunakan aturan ini menampilkan peringatan `EXPERIMENTAL_ENGINE`. Pengaturan versi dan parameter pivot hanya berasal dari server.

- Base `/api/v1`, JSON, nama field `snake_case`. ID entitas UUID. Tanggal `YYYY-MM-DD` inklusif dan timestamp ISO 8601 UTC berakhiran Z. `coin_id="solana"`, `currency="usd"`, `timeframe="1d"`. Tolak field tambahan pada input dan arah duplikat.
- Usulan sesi demo dimulai lewat GET `/coins`. Jika belum ada sesi valid, server membuat ID acak minimal 128 bit, menyimpan hash dan menetapkan cookie `bs_session` dengan `HttpOnly`, `Secure` di HTTPS dan masa berlaku 24 jam. Permintaan berikutnya membawa cookie. Sesi aktif tetap sama saat GET diulang.
- Untuk origin berbeda, klien memakai credentials. Batasi CORS ke daftar origin eksplisit. Periksa Origin setiap penulisan dari browser dan terima JSON saja. Gunakan `SameSite=Lax` pada situs yang sama. Jika deployment lintas situs memerlukan `SameSite=None`, wajib HTTPS dan uji kebijakan cookie browser serta proteksi CSRF sebelum demo. Asumsi awal demo satu situs.
- `GET /coins` dan `GET /market/{coin_id}` bersifat publik. Sesi diperlukan untuk strategi dan hasil. Server menentukan pemilik. POST strategi dan backtest membawa header `Idempotency-Key` UUID. Pertahankan key bila mengulang permintaan yang responsnya hilang. Perubahan isi membutuhkan key baru.
- Daftar strategi dan match memakai `page` mulai 1, `page_size` default 50, rentang 1–100. Respons `{items, page, page_size, total_items}`. Untuk seri pasar, satu respons berisi seluruh hari dalam rentang sah.

## Sepuluh operasi

| Metode dan jalur relatif | Input | Sukses |
|---|---|---|
| GET `/coins` | Tanpa parameter | 200 `CoinList` dan cookie bila perlu |
| GET `/market/{coin_id}` | `start` dan `end` berpasangan atau keduanya kosong | 200 `MarketSeries` |
| GET `/strategies` | Pagination | 200 `Page<Strategy>` berisi versi aktif per arah |
| POST `/strategies` | `CreateStrategy` | 201 `Strategy` |
| PUT `/strategies/{id}/patterns/{direction}` | `bullish` atau `bearish` dan `PutPattern` | 200 `PatternSnapshot` |
| POST `/backtests` | `RunRequest` | 200 `RunResult` untuk run sinkron selesai |
| GET `/backtests/{id}` | ID run | 200 `RunResult` |
| GET `/backtests/{id}/matches` | Pagination, `direction` dan `view` | 200 `Page<Match>` |
| GET `/backtests/{id}/matches/{match_id}` | ID run dan match | 200 `MatchDetail` |
| GET `/comparisons` | Param `run_id` diulang 2–9 kali | 200 `Comparison` |

### Metode dan perbandingan V3.1

Gunakan `patterns.bullish.match_mode` atau slot bearish untuk membedakan `similarity` dari `rule`. Metode berbasis aturan menyimpan `points=[]`. Nilai `duration_days` menunjukkan kebutuhan riwayat sebelum tanggal sinyal. Untuk pin bar nilainya nol. Sketsa custom tetap memerlukan minimal tiga titik dan durasi dua hari.

`config.rule_profile` menyimpan versi aturan OHLC. Hanya mode `similarity` memakai `config.algorithm` dan `similarity_threshold`. Pada mode `rule`, `score` dan `counts.passed_score` bernilai null, dan permintaan `view=top5` menghasilkan 422. `counts.eligible_days` menghitung hari dengan riwayat lengkap. Untuk hasil lama kolom ini bisa kosong. Lihat `evidence.rule`, `reason`, `zone`, `pivots`, `neckline`, `breakout_date` dan `candles` bila tersedia.

Jalankan POST terpisah untuk setiap metode dengan `expected_dataset_hash` sama dan `Idempotency-Key` unik. Kirim ID hasil, bukan ID strategi, misalnya `GET /api/v1/comparisons?run_id=<uuid1>&run_id=<uuid2>`. Hanya metode bawaan berbeda dari sesi yang sama dengan status selesai. Server memeriksa hash, versi mesin, aset, interval, tanggal, arah, horizon, algoritma, ambang kemiripan dan batas gerak. GET membaca snapshot tersimpan.

`items` mengikuti urutan permintaan. `full` berisi ringkasan asli dan `common` membatasi sinyal ke `common_dates` dengan riwayat cukup untuk seluruh metode dan target tersedia. Gunakan `full_warnings` dan `common_warnings` untuk peringatan. Hitung jumlah sampel tiap arah dari `evaluated`. Jika tidak ada sampel, tampilkan tanda kosong. Untuk satu arah gunakan kolom arah tersebut karena `overall` kosong. Status 409 berlaku untuk run yang belum selesai atau tidak sebanding, 422 untuk duplikasi, custom atau jumlah ID keliru, 403 untuk pemilik lain.

## Data pasar

`CoinList` memuat `items` dengan satu objek berisi `coin_id`, `symbol="SOL"`, `name="Solana"`, `currency`, `resolution` dan `coverage`. Untuk cache baru, `coverage=null` sampai ada pengambilan sukses. Pembuatan sesi tidak bergantung pada API eksternal. `MarketSeries` membawa `dataset_hash` SHA-256, `fetched_at` dan representasi [M1](services/01-market.md). Contoh parsial untuk tiga hari dengan gap internal berikut sengaja hanya memperlihatkan cakupan dan bar.

```json
{
  "coin_id": "solana", "currency": "usd", "resolution": "1d",
  "source": "coingecko", "price_kind": "ohlc_close",
  "coverage": {
    "requested_start": "2022-05-22", "requested_end": "2022-05-24",
    "actual_start": "2022-05-22", "actual_end": "2022-05-24",
    "expected_days": 3, "available_days": 2, "gaps": ["2022-05-23"]
  },
  "bars": [
    {"date":"2022-05-22","close_at":"2022-05-23T00:00:00Z","open":100,"high":105,"low":95,"close":102,"price":102},
    {"date":"2022-05-24","close_at":"2022-05-25T00:00:00Z","open":103,"high":106,"low":99,"close":104,"price":104}
  ],
  "warnings": ["DATA_GAPS"]
}
```

Untuk membandingkan chart dengan hasil, gunakan periode dan jenis harga yang sama. `RunRequest` boleh menyertakan `expected_dataset_hash` dari chart. Jika berbeda, kembalikan 409 `DATASET_CHANGED` dan minta pemuatan ulang. Ketika field ini kosong, M5 membekukan seri terbaru yang lolos validasi.

## Strategi

`CreateStrategy` menerima nama wajib dan deskripsi opsional. Contoh berikut adalah body POST.

```json
{"name":"Lembah uji","description":"Pola custom untuk fixture 12 hari"}
```

`Strategy` mengembalikan `id`, `name`, `description`, `type`, `read_only` dan `patterns`. Setiap slot `patterns.bullish` dan `patterns.bearish` berisi snapshot aktif atau `null`. POST ulang dengan key dan payload sama mengembalikan ID dan respons awal. Simpan key, hash dan respons pembuatan secara atomik, unik per sesi dan operasi. Key sama dan body berbeda menghasilkan 409.

Contoh `PutPattern` untuk jalur bullish. `expected_version=0` membuat slot pertama. Server menambahkan `pattern_id`, `strategy_id`, `direction`, `version` dan `rule_type` pada respons dan menghilangkan `expected_version`. Slot bearish memakai `prediction.direction="down"`. Panjang panah opsional di klien, hanya arah yang diperlukan backend.

```json
{
  "expected_version": 0, "duration_days": 4,
  "points": [{"t":0,"p":100},{"t":2,"p":80},{"t":4,"p":100}],
  "prediction": {"direction":"up"},
  "source_start": "2024-01-01", "source_end": "2024-01-05"
}
```

## Backtest

`strategy_id`, `coin_id`, `directions`, `start_date`, `end_date` wajib. `timeframe` default `1d`. `directions` memuat satu atau dua arah unik. Batas `similarity_threshold` 0–100 inklusif, `min_move_pct` ≥ 0, seluruh angka harus berhingga. Horizon 7, 14 atau 30. Contoh berikut memakai ketiga default numerik.

```json
{
  "strategy_id": "11000000-0000-4000-8000-000000000001",
  "coin_id": "solana", "timeframe": "1d",
  "start_date": "2022-01-01", "end_date": "2025-12-31",
  "directions": ["bullish","bearish"],
  "horizon_days": 14, "similarity_threshold": 85, "min_move_pct": 0
}
```

`RunResult` memuat `id`, `status`, `strategy_id`, `directions`, `config` efektif, `pattern_versions`, `engine_version`, `dataset_hash`, `price_kind`, `coverage`, `summary`, `warnings`, `created_at`, `finished_at`. Untuk `running` atau `failed`, summary kosong (`null`). Kegagalan menyertakan `error`. Contoh potongan hasil selesai untuk dua arah berikut hanya menunjukkan perhitungan.

```json
{
  "id":"22000000-0000-4000-8000-000000000002",
  "status":"completed",
  "directions":["bullish","bearish"],
  "summary":{
    "bullish":{"found":10,"evaluated":9,"correct":7,"incorrect":2,"unresolved":1,"accuracy_pct":77.78,"mean_return_pct":2.5,"median_return_pct":2.1},
    "bearish":{"found":8,"evaluated":8,"correct":5,"incorrect":3,"unresolved":0,"accuracy_pct":62.5,"mean_return_pct":-1.1,"median_return_pct":-0.8},
    "overall":{"found":18,"evaluated":17,"correct":12,"incorrect":5,"unresolved":1,"accuracy_pct":70.59},
    "conflict_dates":0,"overlap_pairs":2,"in_sample_count":0
  },
  "warnings":["LOW_SAMPLE_SIZE"]
}
```

| Kondisi | Respons dan interpretasi |
|---|---|
| Satu arah selesai | `status=completed`, slot yang belum diminta dan `overall` bernilai `null`. Request kedua menguji ulang dua arah |
| Tidak ada kecocokan | 200, `found=0`, `evaluated=0`, `accuracy_pct=null`, `NO_MATCHES` |
| Seluruh target belum tersedia | 200, `found>0`, `unresolved=found`, `accuracy_pct=null`, `NO_EVALUABLE_MATCHES` |
| Seluruh evaluasi salah | 200, `evaluated>0`, `correct=0`, `accuracy_pct=0` |
| Tidak cukup hari berurutan | 422 `INSUFFICIENT_DATA` beserta informasi cakupan |
| Ada konflik | Kedua sinyal disimpan, `conflict=true` per baris dan `DIRECTION_CONFLICT` di run |

## Kejadian

GET `/backtests/{id}/matches` memakai `view=chronological` secara default. Gunakan `view=top5&direction=bullish` atau `view=top5&direction=bearish` untuk melihat hingga lima hasil tersimpan dengan skor tertinggi di luar sampel. Untuk run dua arah, `view=top5` memerlukan `direction` atau server mengembalikan 422. Seleksi dilakukan sebelum pagination. Penjelasan filter dan batas interpretasi tersedia di [panduan V3](engine-v3.md).

`Match` memuat data berikut. `reason` menjelaskan status unresolved. Saat target hilang, tanggal target terisi dan dua nilai keuangan terkait bernilai `null`. Contoh ini berasal dari [fixture satu arah](services/04-evaluation.md#fixture-lintas-modul), terpisah dari run dua arah di atas.

```json
{
  "id":"33000000-0000-4000-8000-000000000003",
  "pattern_id":"44000000-0000-4000-8000-000000000004",
  "direction":"bullish","score":100,
  "start_date":"2025-01-01","confirmation_date":"2025-01-05",
  "evaluation_date":"2025-01-12","confirmation_price":100,
  "evaluation_price":110,"return_pct":10,"outcome":"correct",
  "reason":null,"in_sample":false,"conflict":false
}
```

`MatchDetail` menambahkan `backtest_id`, `dataset_hash`, `bars` dari awal sampai konfirmasi dan `pattern_snapshot`. Daftar dan detail menyertakan `evidence`. Untuk bawaan, `evidence.pivots` berisi daftar objek `{date,price,kind}` dan `evidence.neckline` berisi dua titik `{date,price}` pada D−1 dan D. Untuk Double V3, setiap pivot juga memuat `confirmed_on`, dan `evidence.dc_step` berisi besar pembalikan dalam USD. Custom mengembalikan daftar kosong untuk pivot dan neckline.

## Kesalahan

Gunakan satu bentuk, termasuk error validasi Pydantic. `details` opsional untuk field invalid atau batas cakupan. Kembalikan ID permintaan melalui `X-Request-ID`. Jangan kirim respons mentah provider.

```json
{"error":{"code":"UNSUPPORTED_ASSET","message":"Hanya SOL/USD yang didukung.","details":{"field":"coin_id"}}}
```

| HTTP | Kode stabil | Tindakan klien |
|---|---|---|
| 401 | `SESSION_REQUIRED` | Mulai sesi lagi dan beri tahu pengguna jika sesi lama kedaluwarsa |
| 403 / 404 | `FORBIDDEN`, `READ_ONLY` / `NOT_FOUND` | Hentikan aksi. Muat ulang daftar yang boleh diakses |
| 409 | `VERSION_CONFLICT`, `DATASET_CHANGED` | Muat ulang versi atau harga sebelum mengirim perubahan |
| 409 | `RUN_IN_PROGRESS`, `RUN_NOT_COMPLETE`, `IDEMPOTENCY_CONFLICT` | Untuk run aktif tunggu dan ulangi key yang sama. Untuk konflik input gunakan key baru |
| 413 / 422 | `PAYLOAD_TOO_LARGE` / `VALIDATION_ERROR`, `UNSUPPORTED_ASSET`, `MISSING_PATTERN`, `INSUFFICIENT_DATA` | Perbaiki input berdasarkan detail |
| 429 | `RATE_LIMITED` | Hormati `Retry-After` |
| 502 / 503 | `UPSTREAM_ERROR` / `BACKTEST_TIMEOUT`, `UPSTREAM_TIMEOUT`, `SERVICE_BUSY` | Tampilkan gangguan dengan request ID. Ulangi sesuai status percobaan di M5 |
| 500 | `INTERNAL_ERROR` | Simpan request ID untuk investigasi tanpa membocorkan detail server |
