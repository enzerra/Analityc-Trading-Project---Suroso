# Perluasan 02 · 14 Desember 2026

Ikuti [aturan visual awal](../PROTOCOL.md) untuk seluruh pertanyaan. Bekukan 576 grafik sebelum penilaian. Hash paket pilot baru `cde9738cb55c5cf34db84733ab5279b2898684b2b81052259797989402aed8ce`. Grafik berasal dari 67 pasangan USD lain di [Coinbase Exchange](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles). Batas periode, panjang jendela dan unit waktu mengikuti paket awal. Bentuk grafik dinilai terpisah dari prediksi detektor dan tanpa melihat hari sesudah D. Anotasi tetap pilot AI.

Pertahankan seluruh grafik, jawaban dan pembagian periode dari versi awal. Setiap aset baru harus berbeda dari aset sebelumnya. Buang candle tanpa volume serta jendela dengan tanggal kosong, candle datar atau rentang maksimum lebih dari atau sama dengan sepuluh kali median rentang. Untuk tiap periode, ambil delapan grafik acak masing-masing dari aset berbeda. Nilai semua 18 pola di setiap grafik acak. Ambil grafik pilihan tanpa memakai kembali satu pun candle. Nilai kedua arah dalam keluarga yang ditanyakan. Batasi tiap aset hingga tiga grafik pilihan per keluarga per periode.

| Keluarga | Grafik per periode | Total tambahan |
|---|---:|---:|
| Double | 32 | 64 |
| Head & Shoulders | 40 | 80 |
| Support / Resistance | 24 | 48 |
| Breakout / Breakdown | 24 | 48 |
| Retest | 40 | 80 |
| Triangle | 32 | 64 |
| Triple | 40 | 80 |
| Engulfing | 24 | 48 |
| Pin Bar | 24 | 48 |

Peringkat memakai maksimum dan minimum pada beberapa blok harga pendek, ukuran gerak relatif, serta bentuk badan dan sumbu. Gunakan kedua orientasi harga untuk mencari kandidat. Peringkat hanya untuk memilih grafik agar tersedia lebih banyak contoh langka. Jangan mengisi jawaban dari peringkat. Tetap catat grafik yang gagal atau ragu. Jangan menyetel kriteria berdasarkan hasil uji atau menggabungkan distribusi grafik pilihan dan acak untuk memperkirakan frekuensi populasi.
