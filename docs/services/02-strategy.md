# M2 · Strategi dan versi template

[PRD](../PRD.md) · [HTTP](../api.md) · [T10–T12](../../tasks/todo.md#t10)

**Tujuan** — Pengguna dapat menyimpan satu arah, mengujinya, lalu menambahkan arah kedua. Riwayat run selalu menunjuk ke geometri yang benar pada saat pemindaian.

## Kontrak internal

| Operasi | Hasil | Kegagalan |
|---|---|---|
| `create(session, name, description?)` | Strategi custom baru dengan dua slot arah kosong | Nama kosong atau melebihi batas → 422 |
| `list_visible(session, page, page_size)` | Strategi bawaan dan milik sesi, termasuk template aktif agar bisa dibuka ulang | Sesi salah tidak mendapat item privat |
| `put_pattern(session, strategy_id, direction, expected_version, body)` | Versi berikut untuk arah tersebut | Bawaan atau pemilik lain → 403. Versi usang → 409 |
| `resolve(session, strategy_id, directions)` | Satu `PatternSnapshot` per arah yang diminta dari satu pembacaan konsisten | Strategi hilang → 404. Slot yang diminta kosong → 422 `MISSING_PATTERN` |

`PatternSnapshot` memuat ID strategi dan pola, nama, tipe, arah, versi, `duration_days`, `points`, `prediction`, `source_start`, `source_end` dan `rule_type`. Kirim M3 hanya geometri, durasi, arah dan aturan. Prediksi menjadi metadata untuk tampilan dan evaluasi.

## Geometri dan sumber

- Nama setelah trim 1–80 karakter. Usulan batas 3–128 titik dan 64 KiB per payload. Harga `p` positif dan berhingga. `t` merupakan offset hari UTC bulat dari titik pertama. Mulai 0, naik ketat dan berakhir pada `duration_days`. Rentang harga harus positif.
- Struktur memakai titik waktu dan harga dari chart. Simpan panah di `prediction`. Untuk bullish gunakan `up`, bearish `down`. Mengubah panjang panah tanpa mengubah arah tidak boleh memengaruhi deteksi. Arah berlawanan perlu template tersendiri.
- Untuk gambar historis custom, sertakan `source_start` dan `source_end` dari candle SOL yang sudah tutup. Selisih hari harus sama dengan durasi. Tolak titik masa depan. Template bawaan memiliki kedua tanggal sumber `null`.
- Jika interval pola yang diuji beserta horizon menyentuh interval sumber historis, beri tanda `in_sample`. Tampilkan jumlah dan peringatan. Pengujian holdout memakai periode setelah interval sumber dan parameter yang dibekukan lebih dulu.

## Skema dan konkurensi

`strategies(id UUID PK, owner_id, name, description, type, created_at)`. Pemilik berasal dari sesi server. `owner_id` kosong hanya untuk `builtin`. Buat indeks pemilik. Kode tipe custom dan builtin dipilih server.

`strategy_patterns(id UUID PK, strategy_id FK, direction, version, points JSONB, prediction JSONB, duration_days, source_coin, source_start, source_end, rule_type)`. Kunci unik `(strategy_id,direction,version)`. `source_coin` dibatasi ke SOL. Versi lama immutable.

Untuk PUT, kunci baris strategi, baca versi terbaru arah terkait, periksa `expected_version`, lalu tambah satu versi secara atomik. Versi awal yang diharapkan 0. Pengulangan payload yang tepat sama dengan versi aktif boleh mengembalikan versi aktif tanpa duplikat. Dua edit berbeda dari versi awal yang sama menghasilkan satu sukses dan satu 409. Klien memuat ulang setelah konflik.

## Bukti penerimaan

1. Buat strategi, simpan bullish v1, buka ulang daftar dan cocokkan setiap titik. Uji bullish saja berhasil. Meminta kedua arah saat bearish kosong menghasilkan 422.
2. Tambahkan bearish v1, ubah bullish menjadi v2. Hasil lama tetap memakai v1. Pemilik lain dan penulisan ke bawaan menghasilkan 403, tanpa versi tambahan.
3. Uji tiga titik datar, waktu kembar, harga negatif, sumber masa depan, arah panah salah, payload berlebih dan konflik versi. Setiap kegagalan meninggalkan data lama utuh.
