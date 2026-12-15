# Data uji independen yang perlu disiapkan tim

Panduan berlaku untuk dua pola pada SOL/USD 1D. File CSV di sini hanya memuat header. Sampai saat ini belum ada jawaban penilai. Simpan salinan kerja dan semua data privat di luar Git.

## Koordinator

1. Pilih satu penyedia SOL/USD spot dan kunci periode, aturan sampel, jumlah observasi serta profil [HS-02](../second.json) sebelum mengumpulkan hasil. Gunakan periode prospektif setelah penguncian atau blok lama yang dapat dibuktikan belum pernah diakses. Jangan menggunakan ulang SOL 2022–2025, periode 2026 yang sudah dilihat, atau panel 315 untuk klaim independen.
2. Siapkan OHLC 1D mentah dengan `date,close_at,open,high,low,close` dan sumber. `date` adalah hari UTC. `close_at` adalah pukul 00.00 UTC hari berikutnya. Gunakan hanya candle tertutup. Jangan mengisi gap. Catat checksum, periode, izin akses dan siapa pernah melihat data.
3. Tampilkan 38 penutupan berurutan sampai D dalam tiap grafik. Seluruh konteks harus berada di blok baru. Acak kode `case_id` dan urutan. Sembunyikan tanggal, bursa, jawaban algoritma serta semua candle setelah D. Sertakan hari tanpa sinyal. Jangan memilih hanya hasil pencarian.
4. Simpan pemetaan tanggal terpisah. Buat dua baris untuk setiap `case_id`, satu `head_shoulders` dan satu `inverse_head_shoulders`, pada file kedua penilai. Bagikan hanya bagian masing-masing. Kunci kedua jawaban sebelum membuka prediksi. Siapkan [file prediksi](prediksi.csv) terpisah untuk semua kombinasi kasus dan aturan, termasuk deteksi nol, dari replay kausal yang sama. Pakai 1 bila terkonfirmasi tepat di D, 0 bila tidak.
5. Teruskan ke evaluasi akhir hanya setelah audit independensi dan persetujuan untuk membuka test final. Kebutuhan jumlah contoh positif harus disepakati sebelum studi berdasarkan ketidakpastian yang dapat diterima. Dua kasus lama per pola tidak memadai.

## Penilai A dan B

Gunakan [lembar A](penilai-A.csv) dan [lembar B](penilai-B.csv) secara terpisah. Isi `reviewer` dengan kode anonim berbeda. Untuk setiap baris tentukan `label` sendiri.

- `Y` berarti pola lengkap terkonfirmasi tepat pada titik 38. Untuk HS, cari tren naik, bahu kiri, lembah, kepala yang lebih tinggi, lembah kedua, lalu bahu kanan yang sebanding. Garis leher melewati kedua lembah. D adalah penutupan pertama di bawah garis sesudah bahu kanan. Untuk Inverse, balik semua arah.
- `N` berarti tidak ada pola lengkap pada D, termasuk baru menyentuh garis, sudah tembus lebih awal atau belum tembus. `?` berarti tidak yakin.
- Untuk `Y` isi `p1` hingga `p5` dengan lima posisi titik balik dalam urutan naik dari 1 sampai 37. Catat alasan singkat di `note`. Jangan menilai berdasarkan kenaikan atau penurunan setelah D.

## Skor setelah penutupan panel

Dari `apps/api`, jalankan `python -m shoulders.review <file-A> <file-B> <file-prediksi>` dengan tiga jalur file privat. Utilitas menolak baris ganda, penilai yang sama dan cakupan tidak lengkap. Hanya Y/Y dan N/N masuk perhitungan. Kesepakatan mengacu pada pola dan D. Titik ekstrem dikumpulkan untuk audit terpisah. Kasus ragu dan perbedaan pendapat dilaporkan. Kolom `meets` menguji tiga ambang numerik per pola. Pemeriksaan independensi dan kecukupan sampel tetap diperlukan.
