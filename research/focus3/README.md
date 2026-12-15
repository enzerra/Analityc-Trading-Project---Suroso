# Deteksi tiga pola SOL/USD · 15 Desember 2026

Lanjutan untuk dua pola tersedia di [uji Bitfinex dan Bitstamp](CROSS-VENUE.md). Hasil berikut tetap disimpan sebagai catatan sebelum revisi lintas bursa.

**Keputusan sementara.** Pertahankan aplikasi di 3.1.5. Hanya Resistance Rejection mencapai presisi 85%, recall 80% dan F1 82% secara bersamaan pada uji terakhir. Jumlah positif masih kecil. Tidak ada penyesuaian setelah hasil ini dibuka.

## Uji terakhir pada 723 tanggal Coinbase

Tanggal akhir dari 25 Juli 2021 sampai 30 Desember 2024 belum dinilai dalam putaran terdahulu. Setiap grafik diperiksa oleh dua penilai AI. [Kunci suara](last-votes.json) mengikat 1.446 penilaian. Ketiga putaran mencakup 1.782 tanggal unik, 1.438 Coinbase dan 344 CoinGecko. Setiap grafik diuji terhadap tiga pola sehingga ada 5.346 pasangan tanggal dan pola.

| Pola | Dinilai | TP | FP | FN | Presisi | Recall | F1 | Acuan cocok keduanya |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Resistance Rejection | 619 | 7 | 0 | 1 | 100% | 87,50% | 93,33% | 6/7 |
| Support Bounce | 561 | 23 | 1 | 9 | 95,83% | 71,88% | 82,14% | 21/23 |
| Bullish Retest | 714 | 0 | 0 | 0 | — | — | — | — |

Dari 2.169 keputusan, 275 tidak mendapat kesepakatan tegas. **51 dari 82 deteksi kandidat dikeluarkan** termasuk 21 dari 28 resistance dan 30 dari 54 support. Presisi 100% berlaku hanya pada tujuh temuan resistance yang dapat dinilai. Interval Wilson 95% presisi resistance 64,6–100% dan recall 52,9–97,8%. Untuk support masing-masing 79,8–99,3% dan 54,6–84,4%. Retest tanpa positif dan tanpa temuan tidak memiliki skor terukur.

| Mesin pada tanggal yang sama | TP | FP | FN | F1 gabungan |
|---|---:|---:|---:|---:|
| Tahap 1 | 35 | 52 | 5 | 55,12% |
| Putaran 1 | 24 | 17 | 16 | 59,26% |
| Putaran 2 | 34 | 7 | 6 | 83,95% |
| Putaran 3 | 30 | 1 | 10 | 84,51% |

Dari putaran kedua ke ketiga, enam alarm palsu support hilang dan empat pantulan benar ikut hilang. Grafik 13 dan 466 gugur pada filter rentang atau jarak, 192 dan 199 pada syarat pemulihan. Satu alarm palsu tersisa pada 498 saat harga mendatar. Pada resistance, 394 terlewat saat kedua penilai memilih puncak 33. [Catatan](review.json) mencakup seluruh 11 kesalahan akhir. [Rincian setiap keputusan](last-decisions.csv) dan [skor lengkap](last-metrics.csv) memuat empat versi. Hasil per grafik cocok dengan pemrosesan berurutan. Penggantian 32 candle terakhir tidak mengubah keputusan sebelumnya.

**Prioritas lanjutan.** Minta penilaian manusia secara buta untuk sinyal tanpa konsensus, terutama 51 temuan di atas. Cari pasangan puncak dan uji balik pertama di data berikutnya untuk menambah positif retest. Uji pelonggaran syarat pemulihan support pada periode lain setelah mengunci aturan. Seluruh tanggal Coinbase yang memenuhi syarat dalam arsip ini sudah dipakai atau dikecualikan. Jangan memakai ulang skor di sini sebagai bukti independen sesudah penyetelan berikutnya.

## Batas eksperimen

Sumber utama adalah Coinbase SOL/USD harian UTC. CoinGecko menjadi pembanding terpisah pada putaran kedua. Pertanyaan untuk tiap gambar adalah apakah bentuk sudah terkonfirmasi ketika hari D ditutup. Tidak ada prediksi harga, imbal hasil atau transaksi. Tanggal D memakai waktu buka UTC. Data hari itu tersedia saat 00.00 UTC hari berikutnya. [Protokol dan tambahannya](PROTOCOL.md) ditulis sebelum membuka skor uji.

- [Paket utama](packet.json) berisi 360 grafik dengan 38 candle berurutan per grafik. Seluruh tanggal terakhir berbeda dari audit tahap 1. Dua penilai AI per gambar bekerja dalam sesi terpisah tanpa sinyal, tanggal, atau label lain. X/Y memeriksa nomor 1–120, X/Z 121–240 dan Y/Z 241–360. Seluruhnya berasal dari keluarga model yang sama sehingga bias bersama tetap mungkin. Belum ada penilaian manusia.
- Support Bounce dan Resistance Rejection memakai 90 grafik pengembangan 2021–22 dan 106 validasi 2023–24. Bullish Retest memiliki nol dan dua positif tegas pada dua periode itu. Keduanya dipakai untuk pengembangan retest setelah analisis kesalahan. Karena itu, skor retest pada dua periode ini tidak bisa dipakai untuk menyatakan keberhasilan.
- [Paket tambahan](extra.json) menambah 180 tanggal lain yang dipilih dari harga mentah dekat dua puncak. V dan W memeriksa seluruh gambar secara terpisah. 100 grafik sebelum 2025 menjadi validasi baru khusus retest. 80 sisanya dipakai untuk menguji ketiga pola pada tanggal 2025–26. Semua tanggal akhir berbeda. Sebagian jendela harga bisa beririsan di dalam kelompok, dengan paket lain dan dengan arsip penelitian lama.
- Uji utama tetap 150 grafik dengan D dari 10 Februari 2025 hingga 24 Oktober 2026. Sebanyak 50 tanggal diambil secara acak. Sisanya dipilih untuk memperbanyak contoh di dekat ekstrem dan batas harga. Awal jendela paling dini pada 4 Januari 2025. Tidak ada irisan candle dengan periode pengembangan, validasi atau ekstensi Desember. Data pilihan tidak mewakili frekuensi alami.
- Ekstensi mencakup semua 14 candle baru tanggal 1–14 Desember 2026 dari unduhan Coinbase. Harga dan volume dua hari tumpang tindih cocok persis dengan arsip V4. Jendela grafik pertama dimulai pada 25 Oktober 2026. Sampel ini belum sepenuhnya prospektif karena konteks November mendahului akhir arsip dan semua harga sudah tersedia sebelum eksperimen. Sampel 38 candle yang seluruhnya sesudah arsip baru mungkin untuk D 7 Januari 2027 jika tidak ada celah.

## Perubahan mesin

[Implementasi](../../apps/api/focus3/engine.py) memakai titik balik lokal yang sudah terkonfirmasi sebelum D. Seluruh keputusan memakai maksimal 38 candle. Jika ada hari hilang, mesin membuang konteks sebelum celah.

1. **Support Bounce dan Resistance Rejection** mengukur kedekatan sumbu terhadap setiap titik balik yang masih utuh. Keduanya memeriksa arah datang, reaksi harga sejak candle titik balik, kedalaman penembusan sebelumnya dan kekuatan penutupan. Ambang sumbu dan jarak penutupan memiliki parameter sendiri. Dengan demikian, kerapatan sentuhan tidak otomatis menentukan jarak penutupan yang diperlukan.
2. **Bullish Retest** menilai pasangan puncak terpisah saat hari penembusan ditutup. Keduanya harus memiliki lembah di antaranya. Penutupan wajib melampaui batas atas zona dan margin. Lebar dan pasangan puncak dikunci ketika ditembus. Hanya sentuhan pertama dalam satu hingga tujuh hari yang dapat diterima. Penembusan internal ini khusus untuk retest dan bisa berbeda dari keluaran Resistance Breakout pada tahap 1.
3. [Pemilihan profil](../../apps/api/focus3/study.py) membandingkan 55 pilihan per pola pantulan dan 52 pilihan retest, termasuk kontrol tahap 1. Seleksi mengutamakan tiga ambang per pola, F1, lalu jumlah alarm palsu sesuai protokol. [Semua percobaan](profiles.csv) mencantumkan opsi yang lolos penyaringan dan opsi terpilih. [Profil](profile.json) serta [hash profil](profile.sha256) dikunci sebelum penilaian uji.

4. [Putaran kedua](../../apps/api/focus3/revised.py) membedakan titik balik kecil, besar dan berulang. Penolakan kuat dengan badan candle bisa sah meski sumbunya pendek. Retest membedakan puncak sekunder, mengizinkan satu sumbu tinggi yang sudah dilewati saat penembusan, serta menolak sentuhan kedua. Lihat [protokol](REPLICATION.md) dan [kunci](replication-lock.json).
5. [Putaran ketiga](../../apps/api/focus3/finalist.py) memeriksa rentang candle terhadap volatilitas 14 hari sebelumnya dan posisi terhadap ekstrem empat hari terakhir. Syarat pemulihan lebih ketat untuk titik balik satu hari. Mesin memeriksa kembali sumbu yang jelas di level utuh. Aturan ini simetris untuk support dan resistance. Retest tetap memakai putaran kedua karena tidak ada positif yang disepakati pada kedua panel replikasi. Lihat [protokol akhir](FINAL-PROTOCOL.md) dan [kunci](last-lock.json).

## Hasil sebelumnya

- Pada 150 grafik uji pertama, tahap 1 menghasilkan 28 TP, 9 FP, 5 FN. Putaran pertama menghasilkan 24 TP, 3 FP, 9 FN. F1 keduanya 80%. Support Bounce memiliki 9 TP, 2 FP dan 2 FN. Resistance Rejection memperoleh presisi 93,75% dan recall 75% dengan 15 TP, 1 FP dan 5 FN. Kedua retest terlewat. Sebanyak 77 dari 450 keputusan dikeluarkan, termasuk 26 deteksi. Pada 80 grafik tambahan, putaran pertama memberi 2 TP, 2 FP dan 2 FN.
- Pada 14 hari terbaru, 38 dari 42 keputusan disepakati. Satu Resistance Rejection 10 Desember terlewat pada putaran pertama. Kedua revisi berikutnya menemukannya saat [pengujian ulang](development-replay.csv). Pengulangan ini menggunakan contoh yang sudah diketahui. Contoh lain adalah dua retest dari 150 grafik awal yang akhirnya ditemukan keduanya, tetapi acuan puncak dan hari tembus belum cocok dengan kedua penilai.
- [Putaran kedua](replication-metrics.csv) menggunakan 175 tanggal Coinbase tersisa dari 2025–26. Jumlah alarm palsu turun dari 19 ke 5 dengan 5 TP dan 0 FN. Presisi kedua pola pantulan masing-masing 50%, recall 100%. Support memiliki tiga positif, resistance dua. Ada 65 dari 525 keputusan yang tidak tegas, termasuk 22 dari 32 deteksi. Sebanyak 344 grafik CoinGecko periode sebelumnya memberi 15 TP, 8 FP dan 3 FN pada 920 dari 1.032 keputusan. F1 support 72%, resistance 75%. Tidak ada positif retest tegas di kedua panel. Lihat [keputusan putaran kedua](replication-decisions.csv).
- Setiap putaran berikutnya memakai hasil yang sudah dibuka untuk pengembangan. Kelulusan tidak dapat ditentukan dengan menggabungkan hasil ketiga putaran. Sampel akhir berisi sisa tanggal yang memenuhi syarat sehingga contoh ekstrem yang sudah dipilih sebelumnya kurang terwakili. Seluruh penilaian bersifat historis.

## Membaca bukti

TP adalah pola yang ditemukan pada tanggal benar, FP alarm palsu, FN pola terlewat, TN penolakan benar. Presisi mengukur proporsi temuan benar, recall mengukur bagian contoh positif yang berhasil ditemukan, F1 menyeimbangkan keduanya. Tanda kosong berarti penyebut tidak tersedia. Hanya keputusan tegas yang disepakati kedua penilai dihitung. Status ragu atau perselisihan tidak diubah menjadi negatif.

[Skor lengkap](metrics.csv) memuat jumlah yang dikeluarkan, termasuk deteksi tanpa label tegas, serta interval Wilson 95% untuk presisi dan recall. F1 serta selisih F1 berpasangan memakai 1.000 pengambilan ulang per blok kalender 38 hari. Selang bersifat deskriptif. Kolom `pivot_both` memerlukan acuan cocok dengan kedua penilai dalam toleransi satu hari. Retest memerlukan pula dua puncak berbeda dan hari penembusan. Kecocokan acuan dilaporkan terpisah dari kecocokan jenis pola dan D.

[Keputusan per grafik](decisions.csv) mencantumkan label dan alasan kedua penilai serta hasil kedua mesin. [Kesalahan](errors.csv) memuat kasus ketika salah satu mesin keliru. [Catatan pemeriksaan waktu](replay.json) mencakup histori penuh dan hasil mengganti 32 harga terakhir. Perhitungan dari grafik terpotong dibandingkan dengan evaluasi berurutan pada hari yang sama.

## Reproduksi

Siapkan arsip V4 dan berkas pendahulu sesuai [panduan tahap 1](../stage1/README.md). Perintah pertama memakai cache jika ada. Unduhan hanya memerlukan data publik Coinbase. Jika sumber merevisi harga, pemeriksaan hash akan menghentikan reproduksi. Simpan versi arsip baru secara terpisah.

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m focus3.packet --download
& $py -m focus3.extra
& $py -m focus3.study
& $py -m focus3.evaluate
& $py -m focus3.replication
& $py -m focus3.verify
& $py -m focus3.verify --development
& $py -m focus3.last
& $py -m focus3.verify --final
& $py -m focus3.viewer
& $py -m pytest -q tests/test_focus3.py
Pop-Location
```

HTML dan harga mentah berada di `.local/focus3` dan diabaikan Git. Aplikasi tetap memakai 3.1.5. Modul ini berjalan sebagai eksperimen lokal terpisah.
