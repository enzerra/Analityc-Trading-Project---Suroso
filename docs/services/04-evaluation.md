# M4 · Evaluasi arah dan statistik

[PRD](../PRD.md) · [T16–T18](../../tasks/todo.md#t16) · [T26–T27](../../tasks/todo.md#t26)

**Tujuan** — Menjelaskan setiap nilai akurasi dengan kejadian yang dapat ditelusuri. M4 menerima sinyal yang sudah dipilih M3. Hasil evaluasi tidak dapat mengubah urutan atau pemilihan sinyal.

## Per sinyal

`evaluate(signal, series, end_date, horizon_days, min_move_pct) → Outcome`. Gunakan jenis harga dan dataset yang sama sepanjang run. `D` adalah hari perdagangan konfirmasi. `H` bernilai 7, 14 atau 30 hari kalender.

1. Hitung tanggal target `E = D + H` di kalender UTC. Simpan E sekalipun harga belum tersedia.
2. Jika E melewati akhir periode, hasil `unresolved` dengan alasan `OUTSIDE_PERIOD`. Jika E ada di periode tetapi harga E kosong, gunakan `MISSING_TARGET`. Keduanya memiliki `evaluation_price` dan `return_pct` bernilai `null`. Jangan mengambil tanggal terdekat.
3. Bila D dan E tersedia, hitung `return_pct = 100 × (price[E] / price[D] − 1)`. Gap setelah D sebelum E tetap dicatat dalam cakupan. Evaluasi ini hanya membutuhkan dua harga ujung.
4. Untuk bullish, benar bila return > batas minimum. Untuk bearish, benar bila return < negatif batas minimum. Bandingkan melalui aritmetika desimal, misalnya `100 × (price[E] − price[D]) > min_move_pct × price[D]` untuk bullish. Simpan presisi untuk audit. Bulatkan hanya tampilan.

| Arah | Harga D → E | Batas | Outcome | Alasan |
|---|---|---|---|---|
| Bullish | 100 → 103 | 2% | `correct` | +3% melampaui batas |
| Bearish | 100 → 98 | 2% | `incorrect` | −2% tepat di batas |
| Bearish | 100 → 97 | 2% | `correct` | −3% di bawah −2% |
| Bullish | 100 → 100 | 0% | `incorrect` | Harga tetap |
| Keduanya | 100 → kosong | 0% | `unresolved` | Tidak masuk penyebut |

## Per arah dan gabungan

`aggregate(outcomes, requested_directions) → Summary` hanya menerima outcome satu run. Hasil per arah memuat `found`, `evaluated`, `correct`, `incorrect`, `unresolved`, `accuracy_pct`, `mean_return_pct` dan `median_return_pct`.

- `found = evaluated + unresolved` dan `evaluated = correct + incorrect`. Akurasi = `100 × correct / evaluated`. Penyebut nol memberi `null`. Jika seluruh hasil yang dievaluasi salah, angka yang benar adalah 0%.
- Hitung mean dan median dari return mentah yang dievaluasi per arah. Gunakan rata-rata dua nilai tengah untuk jumlah genap. Keduanya `null` jika tidak ada evaluasi. Gabungan P0 hanya menjumlahkan hitungan dan menghitung akurasi tertimbang.
- Satu arah diminta → arah lain dan `overall` bernilai `null`. Dua arah diminta dan salah satu menghasilkan nol temuan → arah itu berisi hitungan nol dan akurasi `null`. Gabungan tetap dihitung dari seluruh evaluasi yang tersedia.
- Bila kedua arah terkonfirmasi di tanggal yang sama, beri flag konflik pada kedua baris. `conflict_dates` menghitung tanggal unik. `overlap_pairs` menghitung pasangan interval sinyal berbeda yang beririsan minimal satu hari, tiap pasangan satu kali. Dua arah pada tanggal sama dihitung sebagai dua uji arah. Independensi statistik tidak diasumsikan.
- Gunakan `LOW_SAMPLE_SIZE` bila ada kelompok yang diminta dengan 1–29 evaluasi, `NO_MATCHES` bila seluruh arah kosong, `NO_EVALUABLE_MATCHES` bila ada temuan namun semua belum terselesaikan. Sertakan `IN_SAMPLE` dan `DIRECTION_CONFLICT` bila relevan.

**Patokan AC10** — Contoh sintetis dengan 280 benar dari 300 bullish dan 300 benar dari 400 bearish menghasilkan 580/700 = **82,86%**. Menambahkan tiga unresolved menghasilkan 703 temuan, 700 evaluasi dan akurasi yang sama.

## Fixture lintas modul

Gunakan 12 hari sintetis berturut-turut mulai 1 Januari 2025. Harga close adalah `[100,90,80,90,100,101,102,103,104,105,106,110]`. Template bullish custom memiliki titik `(0,100), (2,80), (4,100)`. Gunakan MAE, ambang 100, H=7, batas 0%, dan sumber template di luar periode.

| Perubahan tunggal | Jawaban yang harus diperoleh |
|---|---|
| Input lengkap | Satu sinyal 1–5 Januari, skor 100. Target 12 Januari, return +10%, benar. `overall=null` |
| Periode berhenti 11 Januari | Sinyal 5 Januari tetap ada. Satu unresolved, nol evaluasi, akurasi null |
| Harga 12 Januari berubah jadi 90 | Sinyal tetap sama. Return −10%, salah, akurasi 0% |
| Hapus 3 Januari | Tidak ada window yang boleh menyambungkan 2 dan 4 Januari. Nol sinyal |
| Ubah panjang panah saja | Daftar sinyal identik |
| Masukkan harga lain setelah 12 Januari | Semua sinyal yang sudah dikonfirmasi hingga 12 Januari identik |

Jalankan variasi ini lewat fungsi murni dan jalur HTTP. Uji dengan data sintetis terpisah dari laporan akurasi historis.
