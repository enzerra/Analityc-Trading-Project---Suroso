# M1 · Data pasar SOL/USD

[PRD](../PRD.md) · [HTTP](../api.md) · [T04–T09](../../tasks/todo.md#t04)

**Tujuan** — Chart dan engine harus membaca seri harian yang sama. Hanya M1 yang berkomunikasi dengan CoinGecko. Konsumen menerima tanggal, asal, satuan dan kekosongan data secara eksplisit.

## Kontrak internal

- `load_series(coin_id, start, end, price_kind) → MarketSeries`. Aset `solana`, mata uang `usd` dan resolusi `1d`. Tanggal inklusif. API memilih jenis harga dari kebijakan server.
- `MarketSeries` memuat `bars` terurut, `coverage`, `source`, `price_kind`, `resolution`, `fetched_at` dan `dataset_hash`. `coverage` berisi rentang diminta dan aktual, `expected_days`, `available_days` serta daftar `gaps`.
- Setiap `Bar` berisi `date`, `close_at`, `open`, `high`, `low`, `close`, `price`. Untuk `ohlc_close`, `price = close`. Pada mode alternatif `daily_price`, gunakan tanggal sampel UTC dan `price` asli, sementara `close_at` dan keempat kolom OHLC bernilai `null`. Pisahkan kedua cache dan versinya. P0 menjalankan `ohlc_close`.

## Kalender yang digunakan

Untuk hari D, candle mewakili interval dari D pukul 00.00 UTC hingga sesaat sebelum D+1 pukul 00.00 UTC. CoinGecko menandai waktu tutup. Jadi `date = UTC(close_at) − 1 hari`. Ambil timestamp tutup dari `start + 1` sampai `end + 1` inklusif dan filter ulang di aplikasi. Abaikan candle belum tutup. [Dokumentasi OHLC](https://docs.coingecko.com/reference/coins-id-ohlc-range)

| Permintaan hari perdagangan | Rentang tanggal tutup yang diminta | Hasil yang diharapkan |
|---|---|---|
| 1–3 Januari 2025 | 2–4 Januari 2025 | 3 hari bila seluruh candle tersedia |
| 22–24 Mei 2022 | 23–25 Mei 2022 | Pada snapshot uji ada 22 dan 24 Mei. Gap pada 23 Mei |
| 1 Januari 2022–31 Desember 2025 | 2 Januari 2022–1 Januari 2026 | 1.461 hari kalender. Sembilan potongan dengan batas 180 tanggal tutup |

Hari terakhir maksimum kemarin UTC dan tetap bergantung pada publikasi provider. Default empat tahun kalender yang sudah tutup. Untuk tanggal khusus, panjang maksimum empat tahun kalender inklusif. Hitung batas lewat aritmetika kalender, termasuk 29 Februari.

## Proses pengambilan

1. Validasi parameter sebelum membaca cache atau memanggil provider. Hanya backend mengirim `x-cg-pro-api-key` ke `pro-api.coingecko.com`. Baca `COINGECKO_API_KEY` dari secret runtime. Jangan masukkan key ke query, database atau log.
2. Baca tanggal yang sudah tersedia, interval yang pernah diperiksa dan waktu terakhir sinkron. Gabungkan hari belum diperiksa yang berurutan. Batasi setiap potongan menjadi 180 tanggal tutup inklusif. Ambil `GET /api/v3/coins/solana/ohlc/range` dengan `vs_currency=usd` dan `interval=daily`.
3. Usulan batas per percobaan 5 detik, maksimum dua retry untuk gangguan koneksi, 429 dan 5xx. Hormati `Retry-After` atau gunakan jeda bertambah. Jika anggaran keseluruhan habis, kembalikan error dan hentikan retry. Hindari retry otomatis untuk 400, 401 dan 403.
4. Periksa format `[timestamp_ms, open, high, low, close]`, tengah malam UTC, angka positif berhingga serta `low ≤ min(open,close) ≤ max(open,close) ≤ high`. Urutkan. Gabungkan duplikat identik. Jika satu respons berisi harga bertentangan untuk timestamp yang sama, gagalkan potongan tersebut.
5. Simpan tiap potongan valid dalam transaksi dengan catatan rentang pemeriksaan. Jika potongan berikut gagal, retry dapat meneruskan sisanya. Catat gap internal hanya dari respons sukses. Kegagalan jaringan atau payload rusak tidak boleh dianggap hari tanpa perdagangan.
6. Pada dua request paralel, lakukan upsert dengan kunci unik dan lindungi data baru dari respons yang diambil lebih awal. Usulan cache ulang untuk gap dan dua hari terakhir setelah 1 jam, hanya saat diminta. Sediakan penyegaran eksplisit dalam proses sinkronisasi backend.
7. Bekukan satu salinan seri untuk run. Hash SHA-256 dari JSON kanonis berisi identitas seri, periode diminta, tanggal dan harga terurut serta gap. Gunakan desimal ternormalisasi, UTC, kunci terurut, UTF-8. Keluarkan waktu pengambilan dan ID acak dari hash.

## Penyimpanan

| Tabel | Kontrak |
|---|---|
| `coins` | `id` PK, `symbol`, `name`. Seed tunggal `solana` |
| `market_prices` | FK coin, currency, date, source, price_kind, price, open/high/low/close, close_at, fetched_at. Unik pada `(coin_id,currency,date,source,price_kind)` |
| `market_sync_ranges` | Identitas seri, start/end, checked_at dan tanggal kosong yang dikonfirmasi untuk potongan sukses. Simpan hanya setelah validasi |

## Bukti penerimaan

- Dua permintaan identik pada cache segar mengembalikan hash sama. Permintaan kedua menghasilkan nol panggilan provider. Perubahan satu close mengubah hash.
- Rentang lebih awal atau lebih akhir dari cakupan yang didukung menghasilkan 422 `INSUFFICIENT_DATA` beserta batas tersedia. Jika semua potongan sukses dan ada gap di tengah, kembalikan 200 dengan `DATA_GAPS`. Input valid dengan seri kosong memerlukan diagnosis cakupan. Respons rusak menghasilkan 502.
- Fixture 23 Mei berasal dari pengamatan 13 Desember 2026. Provider bisa merevisi riwayat. Simpan fixture regresi sintetis dengan gap tersebut dan laporkan setiap perbedaan pada pemeriksaan live, tanpa memaksa data aktual sama dengan fixture.
- Jendela pencarian tidak boleh melintasi gap. Evaluasi memakai tanggal target persis. Jangan isi candle dengan interpolasi atau sampel dari `market_chart/range`. [Definisi seri harga harian](https://docs.coingecko.com/reference/coins-id-market-chart-range)
