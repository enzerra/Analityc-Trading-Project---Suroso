# Uji terpisah 3.1.3 dan 3.1.4

Pilih 56 pasangan baru USD di Coinbase Exchange dengan sedikitnya 700 candle harian valid sejak 1 Juni 2024 hingga 30 November 2026 UTC. [Data harian](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles) dibekukan berdasarkan hash. Kecualikan semua 78 aset pilot. Gunakan 38 hari berurutan per grafik tanpa satu pun candle yang dipakai bersama pada aset yang sama.

Gunakan pemilihan bentuk kasar [versi 2](../v2/PROTOCOL.md) dengan seed 314018. Ambil 48 grafik acak dari aset berbeda, lalu 288 grafik pilihan. Alokasikan 48 untuk masing-masing keluarga Head & Shoulders, Triangle, Triple, 32 untuk Double, 16 untuk Support/Resistance dan masing-masing 24 untuk Breakout, Retest, Engulfing, Pin Bar. Acak menanyakan semua pola dan pilihan menanyakan kedua arah dalam keluarga.

Gunakan [kriteria awal](../PROTOCOL.md) dan penilaian visual AI dengan identitas, tanggal, keluaran mesin dan harga sesudah D tersembunyi. Jawaban yang meragukan tidak masuk skor. Bekukan jawaban sebelum menghitung skor. Gunakan hanya bagian pengembangan v2 untuk menyetel detektor. Jangan memilih versi atau mengubah ambang berdasarkan hasil uji baru. Jika ada regresi laporkan juga.

Uji kedua versi dengan templat yang sama, DTW ambang 85 untuk Double dan Head & Shoulders, hari konfirmasi tepat D. Laporkan TP, FP, FN, TN, presisi, recall, F1 dan jumlah ragu secara terpisah per kelompok serta per pola. Jumlahkan keputusan untuk skor mikro. Uji ini memeriksa generalisasi ke aset lain pada tanggal historis, tanpa klaim prediksi ke masa depan atau keuntungan trading.
