# M3 · Pencocokan pola dan konfirmasi

[PRD](../PRD.md) · [T13–T15](../../tasks/todo.md#t13) · [T25–T30](../../tasks/todo.md#t25)

**Tujuan** — Untuk setiap hari D, hasil pencarian harus sudah bisa dihitung dengan seri yang berhenti di D. Menambahkan harga setelah D mempertahankan semua sinyal yang sudah terkonfirmasi hingga D.

## Versi mesin

[Mesin 3.0.0](../engine-v3.md) memakai Directional Change khusus Double, beserta waktu konfirmasi masing-masing pivot. Aturan untuk kedua pola bahu dan pola custom mengikuti 2.0.0.

[Mesin 2.0.0](../engine-v2.md) menjadi default untuk run baru. Untuk pola bawaan, versi ini mengubah pilihan durasi, toleransi dua ekstrem dan batas pengaruh harga terakhir saat skoring. Bagian A–C di bawah mendokumentasikan baseline 1.0.0. Prosedur custom, kalender, penembusan, deduplikasi dan aturan kausal tetap berlaku. Replay mengikuti versi saat run dibuat.

## Kontrak dan urutan

`scan(series, pattern, match_config) → Signal[]` bekerja per arah. `match_config` berisi algoritma, ambang, aturan dan versi mesin. Hasil memuat `pattern_id, direction, start_date, confirmation_date, confirmation_price, score, rule_type, evidence`. `evidence` menyimpan tanggal pivot dan nilai neckline yang dipakai jika relevan. M3 tidak menerima horizon atau harga evaluasi sebagai dasar keputusan.

### A. Bentuk dan kandidat

1. Gunakan harga close harian M1. Pecah seri menjadi blok tanggal berurutan. Kandidat harus seluruhnya berada dalam satu blok dan di dalam periode. Jangan memadatkan kalender dengan menghapus tanggal yang hilang.
2. Untuk durasi T selang hari antara ujung template, pakai faktor 0,75 · 0,875 · 1 · 1,125 · 1,25. Panjang window dalam jumlah sampel adalah `max(5, 1 + floor(T × faktor + 0,5))`. Urutkan dan hilangkan panjang ganda. Contoh T=4 memberi 5 dan 6 sampel. Buang ukuran yang tidak muat. Tiap metode bawaan juga memerlukan pivot yang cukup.
3. Interpolasi linear template serta setiap window secara terpisah ke 32 posisi berjarak sama dari ujung pertama sampai terakhir. Gunakan offset waktu asli, termasuk kedua ujung. Lalu normalisasi masing-masing dengan `(x − min) / (max − min)`. Tolak template datar. Lewati kandidat datar termasuk jika hasil resampling menjadi datar.
4. Geser satu hari dari tanggal konfirmasi terawal ke terbaru. Pada setiap D, bandingkan semua panjang yang berakhir di D. Jangan gunakan statistik normalisasi dari periode di luar window.

### B. Skor

| Metode | Definisi jarak | Tujuan |
|---|---|---|
| MAE | Rata-rata 32 selisih absolut pada indeks yang sama | Baseline yang mudah diuji dan diukur |
| DTW | Total biaya jalur minimum dibagi jumlah pasangan indeks di jalur itu | Membandingkan pola dengan sedikit perubahan kecepatan |

DTW memakai biaya lokal `abs(a[i] − b[j])`, jalur dari (0,0) sampai (31,31), batas `abs(i − j) ≤ 3` dan langkah diagonal, vertikal atau horizontal. Sel di luar batas bernilai tak terjangkau. Jika biaya total sama, pilih pendahulu diagonal, lalu vertikal, lalu horizontal. Sertakan pasangan awal dan akhir saat menghitung panjang jalur.

Kedua metode memakai `score = clamp(100 × (1 − distance), 0, 100)`. Lolos bila skor mentah ≥ ambang, default 85. Gunakan presisi float64 dan bulatkan hanya saat serialisasi. Skor menunjukkan kemiripan bentuk. Ukur keberhasilan mendeteksi label dan ketepatan arah secara terpisah.

### C. Aturan bawaan

Usulan v1 memakai pivot internal ketat dengan satu tetangga kiri dan kanan. Puncak lebih tinggi dari keduanya, lembah lebih rendah. Plateau tidak membentuk pivot. Pivot di hari P baru diketahui setelah close P+1. Semua pivot harus sudah diketahui saat D. Bila dua ekstrem bertipe sama berurutan, ambil yang lebih ekstrem dan pilih yang lebih awal saat seri. Gunakan urutan terakhir yang memenuhi tipe di bawah. Tolak jika jumlah pivot kurang.

- **Double Bottom.** Urutan lembah A, puncak B, lembah C. `abs(A−C) ≤ 0,05 × R`, dengan R rentang harga window. Neckline di B. Konfirmasi pada penutupan pertama di atas B setelah C. Double Top membalik ketiga jenis pivot dan arah penembusan.
- **Head & Shoulders.** Puncak bahu kiri, lembah L, puncak kepala, lembah K, puncak bahu kanan. Kepala harus lebih tinggi dari kedua bahu. Usulan toleransi selisih bahu ≤ 0,05 × R. Proyeksikan garis melalui L dan K secara linear ke tanggal penilaian. Konfirmasi pada penutupan pertama di bawah garis setelah bahu kanan. Inverse membalik semua perbandingan harga dan arah penembusan.
- **Penembusan.** Untuk arah naik, close D−1 ≤ garis pada D−1 dan close D > garis pada D. Untuk arah turun gunakan ≥ lalu <. Tolak jika sudah ada penembusan sesudah pivot terakhir dan sebelum D. Menyentuh garis saja belum cukup.
- **Custom.** Periksa bentuk serta ambang saja. Nama metode yang ditulis pengguna tidak mengaktifkan validator bawaan.

Contoh seed awal sintetis berikut memakai satu titik per hari berurutan mulai t=0. Simpan sebagai template versi 1. Tujuannya agar pengujian positif memiliki jawaban pasti. Sebelum demo, ukur variasi durasi terhadap label historis terpisah.

| Template | Harga sintetis berurutan | Hasil yang diharapkan |
|---|---|---|
| Double Bottom | 105, 96, 90, 95, 100, 95, 90, 97, 102 | Bullish pada indeks 8, neckline 100 |
| Double Top | 95, 104, 110, 105, 100, 105, 110, 103, 98 | Bearish pada indeks 8, neckline 100 |
| Head & Shoulders | 95, 105, 100, 115, 100, 105, 98 | Bearish pada indeks 6, neckline 100 |
| Inverse Head & Shoulders | 105, 95, 100, 85, 100, 95, 102 | Bullish pada indeks 6, neckline 100 |

Untuk tiap baris, uji window identik dengan template, lalu ganti harga terakhir menjadi 100. Validator wajib menolak versi kedua meski ambang kemiripan diturunkan. Tambahkan fixture neckline miring untuk kedua arah.

### D. Deduplikasi kausal

1. Kelompokkan kandidat yang lolos skor dan aturan per arah dan tanggal konfirmasi. Pilih skor mentah tertinggi, lalu `start_date` paling awal. Jika tetap seri, pakai urutan ID template yang stabil.
2. Untuk pemenang hari ini, bandingkan dengan semua sinyal searah yang diterima dalam tiga hari kalender terakhir. `IoU = hari irisan / hari gabungan`, kedua ujung interval dihitung.
3. Buang pemenang jika ada interval dengan IoU ≥ 0,5 **dan** selisih konfirmasi ≤ 3 hari. Pertahankan sinyal pertama meski kandidat baru lebih mirip. Lanjut ke hari berikutnya. Arah berlawanan tetap dihitung.
4. Contoh interval hari 1–6 dan 3–8 memiliki IoU 4/8 dan selisih 2 hari. Hanya sinyal pertama tersimpan. Hari 1–10 dan 5–14 berjarak 4 hari sehingga keduanya diterima meski beririsan.

## Bukti penerimaan

- Skala harga positif dan pergeseran harga konstan mempertahankan bentuk. Template identik mendapat 100. Skor tepat 85 lolos ambang 85.
- Jalankan seri terpotong dan seri panjang. Bandingkan sinyal sampai tanggal potong, termasuk tanggal, harga, skor dan urutan. Perubahan outcome setelah horizon tersedia diperiksa di M4.
- Uji aturan struktur langsung, lalu uji melalui `scan` dengan ambang aktif. Catat jumlah window diperiksa, ditolak karena gap, lolos skor, lolos aturan dan tersisa setelah deduplikasi. Untuk gap, hitung posisi yang tidak boleh dinilai terpisah dari window valid.
