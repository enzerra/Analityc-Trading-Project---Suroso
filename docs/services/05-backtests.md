# M5 · Eksekusi dan rekam jejak backtest

[PRD](../PRD.md) · [HTTP](../api.md) · [T19–T21](../../tasks/todo.md#t19) · [T25–T27](../../tasks/todo.md#t25)

**Tujuan** — Satu permintaan yang valid menghasilkan satu hasil konsisten. Pengguna dapat mengulangi pengiriman saat koneksi putus dan membuka kembali hasil lama walau strategi atau data kemudian direvisi.

## Jalur sukses

1. Terima `RunRequest`, sesi dan `Idempotency-Key`. Periksa tipe, tanggal, aset dan parameter. Normalisasi urutan arah dan terapkan default sebelum menghitung hash permintaan. Abaikan ID pemilik dari klien dengan cara menolak field tersebut.
2. Periksa kepemilikan strategi. Periksa lebih dulu apakah ini pengiriman ulang yang selesai. Untuk run baru, pesan ID atomik dan ambil versi aktif dari M2. Dua arah diminta sekaligus harus tersedia. Jika salah satu kosong, kembalikan 422 sebelum memanggil CoinGecko.
3. Minta satu `MarketSeries` dari M1. Pastikan setidaknya ada satu window utuh sesuai panjang yang diizinkan untuk setiap arah. Jika tidak ada, kembalikan 422 `INSUFFICIENT_DATA`. Jika window tersedia tetapi tidak ada yang cocok, lanjutkan sampai hasil 200.
4. Bekukan data, gap, jenis harga, konfigurasi efektif, versi mesin dan kedua snapshot yang diminta. Kirim hanya input numerik ke M3. Teruskan sinyal ke M4 dengan harga dari snapshot yang sama.
5. Simpan seluruh match, summary dan peringatan lalu tandai `completed` dalam satu transaksi. Kembalikan representasi yang sama seperti GET detail ringkasan. Jangan menahan transaksi database selama panggilan jaringan atau komputasi.
6. Untuk penambahan arah, kirim request baru dengan dua arah dan key baru. Jalankan keduanya lagi. Tampilkan versi aktual dan hash baru jika data berubah. Dilarang menjumlahkan dua summary dari run berbeda.

## Penyimpanan milik M5

| Tabel | Data dan batas |
|---|---|
| `backtests` | UUID, owner_id, strategy_id, coin_id, start/end, directions, horizon_days, threshold, min_move_pct, status, request_hash, idempotency_key, config JSONB, engine_version, dataset_hash, dataset_snapshot JSONB, summary, warnings, error_code, created_at, finished_at |
| `backtest_patterns` | FK run, pattern_id, direction dan pattern_snapshot JSONB. Unik `(backtest_id,direction)` |
| `matches` | UUID, FK run dan pola, direction, start_date, confirmation_date, evaluation_date, score, harga konfirmasi dan target, return_pct, outcome, reason, evidence, in_sample, conflict. Indeks `(backtest_id,direction,confirmation_date)` |

Usulan MVP menyimpan seri 1D yang benar-benar digunakan di `dataset_snapshot`, termasuk gap. Hash saja tidak dapat memulihkan harga yang direvisi. Konfirmasi izin penyimpanan dan penyajian sebelum publikasi. Jika syarat lisensi berubah, tinjau retensi dan kemampuan replay.

## Retry, transaksi dan timeout

- Klien membuat UUID acak untuk setiap niat menjalankan. Klaim melalui INSERT dengan batas unik `(owner_id,idempotency_key)`. Duplikat identik yang selesai mengembalikan ID lama. Duplikat aktif menghasilkan 409 `RUN_IN_PROGRESS`. Key sama dengan input berbeda menghasilkan 409 `IDEMPOTENCY_CONFLICT`.
- Usulan status internal `running → completed` atau `running → failed`. Simpan `attempt_id` dan `deadline_at` untuk membedakan percobaan. Saat melewati deadline, tutup percobaan lama secara kondisional. Penulis akhir wajib mencocokkan ID percobaan dan status aktif. Hasil terlambat dibuang.
- Run gagal menyimpan kode galat aman. Pengiriman ulang key yang sama mengulang hasil gagal. Gunakan key baru untuk percobaan baru setelah kegagalan pasti. Jika respons hilang sesudah commit, kirim ulang key lama untuk mendapat hasil yang sudah tersimpan.
- Gunakan operasi sinkron FastAPI dengan komputasi di luar event loop dan batas konkurensi CPU. Periksa deadline pada setiap batch window, hentikan dengan 503 `BACKTEST_TIMEOUT` dan rollback penulisan hasil. Usulan timeout total 30 detik dari awal run. Target p95 10 detik adalah ukuran kinerja terpisah.
- Pada kegagalan satu arah, gagalkan run dua arah secara utuh. Perbedaan antara run satu arah yang sengaja diminta dan run dua arah yang gagal terlihat lewat status dan `directions`.

## Bukti penerimaan

Uji dua POST bersamaan, hilang respons setelah commit, kegagalan di tengah penyimpanan, proses berhenti sebelum commit dan penyelesaian terlambat. Hanya satu set hasil sukses boleh terlihat per key. Ubah cache serta strategi sesudah run lalu replay secara internal dari snapshot. Tanggal, arah, skor, alasan dan statistik harus sama. Bandingkan tanpa UUID baru, durasi dan timestamp pencatatan.
