# M6 · Pembacaan hasil dan detail kejadian

[PRD](../PRD.md) · [HTTP](../api.md) · [T22–T24](../../tasks/todo.md#t22)

**Tujuan** — Dari satu angka akurasi, pengguna bisa membuka setiap kejadian penyusunnya dan memeriksa interval, konfirmasi, harga evaluasi dan alasan. M6 membaca tabel M5 serta snapshot run. Membuka hasil lama tidak memanggil provider atau memindai ulang.

## Kontrak internal

| Panggilan | Respons | Kasus batas |
|---|---|---|
| `get_run(session, id)` | Ringkasan, versi, konfigurasi, cakupan dan peringatan | Arah yang belum diuji tampil `null` |
| `list_matches(session, id, direction?, page, page_size, view)` | Baris kejadian dan metadata halaman setelah filter | Halaman melewati hasil memberi daftar kosong dan total sebenarnya |
| `get_match(session, id, match_id)` | Baris lengkap, segmen historis beku, pivot, neckline, pola dan target | Harga evaluasi unresolved tetap `null`, alasan wajib ada |

**Urutan pemeriksaan** — Validasi sesi, temukan run dan periksa pemilik, lalu cari match dengan pasangan `backtest_id` dan `match_id`. Sesi hilang 401, pemilik lain 403, ID atau pasangan salah 404. Endpoint match memerlukan run selesai. Jika belum selesai kembalikan 409 `RUN_NOT_COMPLETE`. Status gagal tidak menampilkan match parsial.

### Daftar dan detail

- Untuk `view=chronological` (default), urutkan menurut `confirmation_date` naik, `direction` secara alfabetis, `start_date` dan `id`. Gunakan urutan yang sama di setiap halaman. Filter arah memengaruhi daftar dan `total_items` saja. Ringkasan tetap mewakili seluruh run.
- Untuk [`view=top5`](../engine-v3.md), pilih satu arah dan saring kejadian di luar sampel. Urutkan menurut skor dan singkirkan interval yang terlalu tumpang tindih sebelum pagination.
- Selalu kembalikan `start_date`, `confirmation_date` dan `evaluation_date`. Dua tanggal pertama membatasi bentuk yang ditemukan. Tanggal ketiga menandai target. Untuk `OUTSIDE_PERIOD`, target tetap tertera tanpa menambah data setelah akhir run.
- Detail menyertakan harga riil pada window dari snapshot, koordinat template asli yang relatif, bukti pivot bila ada, serta harga aktual untuk konfirmasi dan evaluasi. Semua tanggal berupa ISO UTC. Klien memetakan tanggal dan harga ke chart.
- Bila hash data chart saat ini berbeda dari hash hasil historis untuk periode yang sama, gunakan segmen beku dari detail. Bedakan indikator `in_sample`, `conflict` dan `unresolved`.

### Uji penelusuran

Gunakan [fixture 12 hari](04-evaluation.md#fixture-lintas-modul). Buka ringkasan lalu daftar dan detail. Harus terlihat lima candle struktur 1–5 Januari, konfirmasi 5 Januari di 100 dan target 12 Januari di 110. Ulangi sesudah perubahan cache. Dua pembacaan detail harus identik.

Uji 51 match dengan ukuran halaman 50. Gabungkan kedua halaman dan bandingkan dengan 51 ID unik. Ulangi filter satu arah dan periksa total. Coba ID match milik run lain. Pastikan query gagal tanpa mengembalikan data strategi atau harga privat.
