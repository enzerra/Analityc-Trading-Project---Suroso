# Bullish Retest SOL/USD | Hasil dan pemantauan

15 Desember 2026 · [Aturan dan pembagian data](RETEST-DIRECTION.md) · [Seluruh angka dan interval 95%](retest-direction-results.csv) · [Kode detektor](../../apps/api/focus3/retest_direction.py)

**Pertahankan versi 3.1.5 sebagai kontrol dan bawaan demo.** Filter penutupan tertinggi 20 hari memperbaiki hasil pada contoh lama. Pada periode evaluasi, filter menghilangkan satu kejadian benar tanpa mengurangi jumlah kesalahan 7 hari. Versi dengan syarat puncak lebih longgar juga belum mengungguli kontrol. Jalankan keduanya sebagai eksperimen.

## Evaluasi pada 1 Januari 2025 hingga 14 Desember 2026

| Sinyal | 7 hari (utama) | 14 hari | 30 hari |
|---|---:|---:|---:|
| Bullish Retest 3.1.5 | 5/8 (62,50%) | 6/8 (75,00%) | 4/8 (50,00%) |
| Retest dengan filter 20 hari | 4/7 (57,14%) | 5/7 (71,43%) | 3/7 (42,86%) |
| Versi lebih longgar dengan filter 20 hari | 4/9 (44,44%) | 2/9 (22,22%) | 3/9 (33,33%) |
| Semua hari yang layak diuji | 306/706 (43,34%) | 310/699 (44,35%) | 301/683 (44,07%) |

Untuk 7 hari, selisih kontrol terhadap seluruh hari layak uji sebesar +19,16 poin persentase. Filter 20 hari menyisakan +13,80 poin. Sinyal yang hilang terjadi pada 11 Agustus 2026 UTC. Harga penutupan naik dari USD 76,23 ke USD 77,00 tujuh hari kemudian. Ada tiga kesalahan yang sama pada kedua metode, yaitu 17 Maret, 13 Mei, dan 8 Juli 2026.

Angka gabungan menutupi perbedaan besar antarperiode. Kontrol benar 3/3 pada 2025 dan hanya 2/5 pada 2026 hingga 14 Desember. Pada 2026 saja, kontrol 40,00% berada sedikit di bawah pembanding 41,06%. Filter utama benar 1/4 dan versi longgar 3/8. Untuk 2025 dan 2026 gabungan, interval Wilson 95% pada 7 hari sebesar 30,57–86,32% untuk kontrol dan 25,05–84,18% untuk filter utama. Dengan jumlah sekecil ini, selisih akurasi belum meyakinkan. Tanggal yang berdekatan dapat berbagi sebagian periode evaluasi.

## Mengapa hasil di contoh lama lebih tinggi?

| Periode, horizon 7 hari | 3.1.5 | Filter 20 hari | Versi longgar | Semua hari |
|---|---:|---:|---:|---:|
| Pengembangan 2020–2024 | 4/7 (57,14%) | 4/4 (100%) | 20/30 (66,67%) | 52,43% |
| Contoh 2022–2025 | 5/7 (71,43%) | 5/5 (100%) | 11/17 (64,71%) | 48,26% |
| Evaluasi 2025–2026 | 5/8 (62,50%) | 4/7 (57,14%) | 4/9 (44,44%) | 43,34% |
| Seluruh riwayat 2020–2026 | 9/15 (60,00%) | 8/11 (72,73%) | 24/39 (61,54%) | 49,81% |

Contoh 2022–2025 mencakup data pengembangan dan tahun pertama evaluasi. Filter mengeluarkan dua sinyal salah pada 1 Maret 2022 dan 20 Februari 2023. Skor 5/5 masih bergantung pada data yang dipakai untuk memilih aturan. Baris-baris ini beririsan dan tidak boleh dijumlahkan. Pengujian waktu ini bersifat retrospektif. Data proyek lama sudah mencakup tanggal-tanggal ini dan hasil agregat 2022–2025 sudah diketahui.

Pengukuran menggunakan kenaikan penutupan SOL/USD dari hari D sampai tepat D+7, D+14 atau D+30 hari kalender. Harga yang sama dihitung tidak sesuai. Hari tanpa target dipisahkan. Angka ini tidak mengukur laba, biaya transaksi, atau kecocokan bentuk dengan penilaian visual. [Uji visual terkunci](RETEST-FORWARD.md) tetap terpisah.

## Cara memantau dari PowerShell

Dari root proyek, pilih satu perintah sesuai kebutuhan.

| Perintah | Hasil |
|---|---|
| `.\backsketch.ps1 retest-live` | Perbarui data harian, catat keputusan hari terakhir dan baca harga spot sekali. |
| `.\backsketch.ps1 retest-live -Watch` | Baca harga spot setiap 60 detik selama terminal aktif. Perbarui candle setelah pergantian hari UTC. Hentikan dengan Ctrl+C. |
| `.\backsketch.ps1 retest-check` | Hitung ulang dari cache lokal tanpa akses jaringan atau penambahan observasi. |

Pemasangan awal membutuhkan `COINGECKO_API_KEY` di `.env` untuk [OHLC harian CoinGecko Pro](https://docs.coingecko.com/reference/coins-id-ohlc-range). Riwayat awal memerlukan sekitar 14 permintaan. Setiap pembaruan mengambil tanggal yang belum tersimpan. Penutupan yang belum tersedia dicoba lagi setelah 15 menit saat pemantauan aktif. [Harga spot](https://docs.coingecko.com/reference/simple-price) berasal dari endpoint publik. Harga berusia lebih dari lima menit ditolak. Keterlambatan atau kegagalan harga spot tidak mengubah keputusan harian.

**Kapan sinyal tersedia?** Candle untuk 15 Desember 2026 UTC baru ditutup pada 16 Desember pukul 07.00 WIB. Pemantau menunggu publikasi candle tertutup. Harga spot di tengah hari tidak dapat memicu konfirmasi. Selama pemantau berjalan, sinyal dan ketiadaan sinyal disimpan satu kali per tanggal di `.local/retest-sol/forward/`. Hanya hari yang tercatat sebelum candle berikutnya ditutup yang masuk kelompok `observed`. Hari saat pemantau tidak dijalankan tidak diisi mundur dalam kelompok tersebut. Hasil 7 hari baru tersedia setelah data targetnya masuk.

File privat berada di `.local/retest-sol/`. Lihat `summary.csv` untuk akurasi dan pembanding, `events.csv` untuk bukti per kejadian sepanjang riwayat, serta `status.json` untuk tanggal terakhir, status dan checksum. File harga dan keputusan prospektif tetap di luar Git.

## Verifikasi

- Riwayat berisi 2.439 candle dari 10 April 2020 hingga 14 Desember 2026. Tidak ada candle 23 Mei 2022. Kekosongan memutus riwayat. Seluruh rasio kontrol, jumlah kejadian dan pembanding pada contoh 2022–2025 cocok dengan [laporan 3.1.5](../../docs/historis-3.1.5.csv).
- Memotong data setelah 31 Desember 2024, 31 Desember 2025, 11 Agustus 2026 dan 19 September 2026 tidak mengubah keputusan pada bagian sebelumnya.
- Setelah pengujian sintetis, detektor longgar diperbaiki agar tiga high identik tidak membentuk puncak di tengah. Perbandingan berkas sebelum dan sesudah perbaikan menunjukkan hasil dan rincian kejadian identik hingga byte terakhir. Kode kontrol dan ambang tidak berubah.
- SHA-256 data terurai `7d4bc1dc966c5159388c59f580cb3e76eb7350923bf55e223043a49253fdf4fa`.
- SHA-256 detektor setelah koreksi, baris LF `9b8f13f0b6145253892a75723c24ae70ee4f75091d920fde1cb4c43d172e1d7f`.
