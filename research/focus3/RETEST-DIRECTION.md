# Bullish Retest SOL/USD harian | Protokol 15 Desember 2026

**Tujuan.** Uji apakah harga penutupan D+7 melebihi penutupan D. Evaluasi 14 dan 30 hari hanya untuk melihat sensitivitas. Gunakan semua temuan pada kalender yang sama per periode. Satu tanggal dihitung sekali per metode. Hari tanpa harga akhir dilaporkan terpisah. Pembanding adalah seluruh hari dengan 37 hari riwayat berturut-turut, termasuk hari bersinyal, serta harga akhir tersedia. Harga berjalan hanya untuk pemantauan. Tidak ada eksekusi order.

**Pemilihan aturan.** Data pengembangan CoinGecko dimulai 10 April 2020 dan berakhir 31 Desember 2024. Eksplorasi mencakup bentuk puncak, lebar, waktu sentuhan, kekuatan candle dan tren. Skor periode itu optimistis. Dua kandidat dipilih sebelum menghitung hasil terpisah untuk 2025 dan 2026.

- Kontrol menggunakan mesin 3.1.5 tanpa perubahan.
- Kandidat utama `retest-20` mempertahankan sinyal kontrol hanya jika harga penutupan saat breakout setidaknya setinggi penutupan tertinggi 20 hari sebelumnya. Ini menyaring sinyal di bawah resistance yang lebih besar. Periksa juga jumlah keberhasilan kontrol yang hilang.
- Kandidat eksplorasi `retest-20-wide` menguji cakupan lebih luas. Puncak lokal dan kunjungan kedua terpisah minimal tiga hari dengan lembah di antaranya. Kunjungan kedua tidak wajib menjadi pivot. Batas selisih 0,65 dan kedalaman lembah minimal 0,50 kali median rentang 14 hari. Breakout bullish wajib memenuhi syarat 20 hari dan ditutup di atas zona. Bekukan batas bawah 0,32 rentang di bawah level terendah dan batas atas 0,25 di atas level tertinggi. Hanya sentuhan pertama pada hari 1-7 yang dapat lolos, dengan low di zona dan close di atasnya. Aturan ini belum dinilai terhadap label visual.

**Evaluasi waktu.** Bandingkan kontrol dan kedua kandidat pada 1 Januari 2025 sampai 14 Desember 2026, termasuk konteks sebelum awal periode, serta rincian per tahun dengan target dibatasi akhir masing-masing tahun. Hasil gabungan lama 2022-2025 sudah diketahui. Seluruh tanggal sampai 14 Desember 2026 pernah tersedia untuk riset lain, sehingga pemisahan ini retrospektif. Tampilkan juga rentang 2022-2025 tanpa konteks eksternal agar dapat dibandingkan langsung dengan laporan proyek. Jangan pilih ulang aturan berdasarkan hasil periode uji. Tanggal prospektif pertama 15 Desember 2026 UTC. Konfirmasi harian tersedia setelah 00.00 UTC esoknya dan saat data telah diterbitkan.

**Interpretasi.** Laporkan benar/dinilai, persentase, selisih terhadap pembanding dan interval Wilson 95% deskriptif. Hari yang berdekatan dapat berbagi pergerakan harga. Kurang dari 30 evaluasi dianggap sampel kecil sesuai konvensi laporan. Aturan tetap eksperimental jika bukti belum cukup atau tidak mengungguli kontrol dan pembanding pada periode uji 7 hari. Tidak ada perubahan otomatis pada mesin aplikasi atau pengujian visual terkunci.

SHA-256 kode detektor `apps/api/focus3/retest_direction.py` dengan baris LF sebelum membuka hasil terpisah untuk 2025 dan 2026

`0d379385c6c1dd287eb7754772e030c5f063087d248273fa73bcc5e457e02e90`
