# Uji prospektif internal Resistance Rejection

Mulai dari tanggal D 15 Desember 2026 UTC. Untuk tiap blok tujuh tanggal kalender, pilih empat tanggal acak secara deterministik sebelum melihat data harga atau label. Algoritma pemilihan sudah dikunci. Tidak ada penggantian tanggal karena sinyal, ketidaksetujuan penilai, atau hasil sementara. Setiap tanggal memakai 38 candle harian spot Coinbase SOL/USD sampai D tertutup. Sebagian jendela awal memuat candle historis dan jendela dapat saling beririsan.

Dua sesi AI menilai setiap grafik anonim secara terpisah. Mereka hanya mendapat nomor candle dan grafik. Tetapkan label `Y:nomor_puncak` bila candle D mendekati resistance dari bawah, menguji puncak terdahulu dan ditutup kembali di bawahnya dengan penolakan yang terlihat. Untuk beberapa acuan, gunakan `Y:24,30`. Gunakan `N` bila pola tidak ada dan `?` bila meragukan. Simpan sebagai `A.tsv` dan `B.tsv` di folder tanggal dengan tab literal dan kolom `id`, `r`, `note`. Untuk paket satu grafik, id selalu 1. Hasil mesin, tanggal, dan jawaban sesi lain tidak ditampilkan kepada penilai. Kesepakatan Y/Y dan N/N masuk perhitungan. Jumlah keputusan ambigu serta deteksi yang dikeluarkan tetap dicatat.

Target adalah presisi ≥85%, recall ≥80%, dan F1 ≥82%. Untuk menghentikan pemantauan karena hasil konsisten, ketiga ambang harus terpenuhi pada hasil kumulatif dan dua blok lengkap terakhir berturut-turut. Blok ditutup ketika telah memiliki minimal 28 grafik terpilih dan lima positif yang disepakati. Blok tidak beririsan berdasarkan tanggal D. Batas tersebut disegel sebelum hasil baru tersedia. Interval statistik tetap dilaporkan sebagai konteks. Sampel yang kecil atau harga yang beririsan membatasi interpretasi. Hasil untuk kandidat terkunci tidak dipakai untuk menyetel ulang kandidat. Hasil satu pola tidak masuk ke skor Bullish Retest.

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m focus3.resistance_forward status
& $py -m focus3.resistance_forward prepare --day 2026-12-15
# Jalankan score setelah kedua suara tersedia.
& $py -m focus3.resistance_forward score --day 2026-12-15
Pop-Location
```

`status` menunjukkan tanggal yang sudah ditutup dan masih menunggu penilaian. Urutkan tanggapan dari tanggal tertua yang terpilih. Hari yang belum tersedia di API dicoba lagi tanpa menggantinya. Perintah dapat dilanjutkan setelah interupsi. Paket, suara, manifest dan rincian deteksi berada di `.local/focus3/resistance-forward`. Penilaian laporan hanya menampilkan statistik agregat. Pembanding 3.1.5 memakai 38 candle yang sama. Pemantauan lokal tidak mengubah API, notifikasi, atau layanan produksi.
