# Validasi ulang SOL/USD · Support Bounce dan Resistance Rejection

15 Desember 2026 · Coinbase · Candle harian UTC · **Tetap gunakan 3.1.5.** Koreksi sumbu memulihkan dua kasus awal. Pada 60 grafik uji terpisah hasilnya sama dengan mesin lama. Bukti ini belum mendukung aktivasi kandidat.

[Lihat semua 180 grafik per tanggal](CASES.md) · [Angka awal 18 pola](../RESULTS.md) · [Protokol pertama](PROTOCOL.md) · [Protokol uji terpisah](CHECK.md) · [Seluruh kasus terlewat](misses.csv)

## Apa yang diukur

Dua penilai AI terpisah membaca tiap grafik satu per satu tanpa identitas aset, tanggal, sinyal mesin atau jawaban pihak lain. Grafik menampilkan 38 candle dan garis close. Angka 38 selalu merujuk pada candle terakhir D. Kedua pertanyaan terpisah sehingga sebuah grafik boleh memuat dua pola. Penilai melihat urutan yang berlawanan, memakai aturan visual yang sama dan boleh memeriksa OHLC ternormalisasi. Kelompok awal dan tambahan mendapat penilai M dan N. Pengujian ketiga memakai P dan Q. Ada 180 tanggal, 360 pertanyaan dan 720 keputusan penilai. Belum ada konsensus manusia. Kesalahan pembacaan bersama masih mungkin karena penilai berasal dari keluarga model yang sama.

Nilai Y/Y dihitung positif dan N/N negatif. Jika ada tanda ? atau pilihan berlawanan, pertanyaan dikeluarkan. Skor hanya mengukur kesesuaian pola pada D. Tidak ada prediksi harga. Satu sinyal untuk satu pola dan satu tanggal. Kami juga mencatat kesesuaian pivot dalam jarak satu bar dari acuan masing-masing penilai. Angka awal [18 pola](../RESULTS.md) tetap memakai penilai awal. Seluruh 1.080 keputusan pada label awal diperiksa kembali dengan 38 candle dan dengan riwayat kontinu. Skornya cocok dengan arsip. Hanya dua pola dinilai ulang secara visual.

| 60 grafik per kelompok | D awal sampai akhir | Sepakat positif | Sepakat negatif | Berlawanan tegas | Sedikitnya satu ragu | Dinilai |
|---|---|---:|---:|---:|---:|---:|
| Awal | 16 Juni–30 November 2026 | 14 | 85 | 3 | 18 | 99/120 |
| Tambahan | 7 Februari–15 April 2026 | 21 | 72 | 2 | 25 | 93/120 |
| Uji terpisah | 3 Desember 2021–27 Maret 2025 | 18 | 82 | 1 | 19 | 100/120 |

Tanggal dalam kelompok dapat berdekatan. Grafik dapat menggunakan sebagian riwayat yang sama dalam satu kelompok. Tidak ada irisan candle antarketiga kelompok. Kelompok ketiga dipilih dari 177 jendela yang juga tidak beririsan dengan jendela SOL pada arsip lintas aset yang dipakai untuk memilih varian. Tanggal baru berarti baru dinilai, bukan data yang terjadi setelah perancangan. Ketiga kelompok berasal dari arsip yang sama dan pernah digunakan dalam perhitungan aktivitas tanpa label.

## Hasil pada keputusan tegas

Setiap sel TP/valid menunjukkan jumlah yang berhasil ditemukan dari seluruh positif yang disepakati. Pada bagian yang bisa dinilai tidak ada FP untuk keempat mesin. Presisi teramati 100% berasal dari sedikit sinyal. Contohnya di uji terpisah, untuk Support Bounce hanya satu sinyal masuk perhitungan presisi.

| Kelompok dan pola | Dinilai | 3.1.5 | 3.1.6-rc | Alih fungsi | Koreksi sumbu | FN koreksi | Recall koreksi | F1 koreksi |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Awal · Support Bounce | 46 | 7/9 | 6/9 | 6/9 | 8/9 | 1 | 88,89% | 94,12% |
| Awal · Resistance Rejection | 53 | 2/5 | 2/5 | 2/5 | 3/5 | 2 | 60,00% | 75,00% |
| Tambahan · Support Bounce | 43 | 4/9 | 2/9 | 2/9 | 4/9 | 5 | 44,44% | 61,54% |
| Tambahan · Resistance Rejection | 50 | 5/12 | 5/12 | 5/12 | 5/12 | 7 | 41,67% | 58,82% |
| Uji terpisah · Support Bounce | 48 | 1/10 | 1/10 | 1/10 | 1/10 | 9 | 10,00% | 18,18% |
| Uji terpisah · Resistance Rejection | 52 | 4/8 | 4/8 | 4/8 | 4/8 | 4 | 50,00% | 66,67% |

| F1 gabungan | 3.1.5 | 3.1.6-rc | Alih fungsi | Koreksi sumbu | Konfirmasi koreksi di luar konsensus |
|---|---:|---:|---:|---:|---:|
| Awal | 78,26% | 72,73% | 72,73% | 88,00% | 3 |
| Tambahan | 60,00% | 50,00% | 50,00% | 60,00% | 4 |
| Uji terpisah | 43,48% | 43,48% | 43,48% | 43,48% | 1 |

Pada uji terpisah koreksi sumbu memberi 5 TP, 13 FN, 0 FP dan 82 TN pada 100 keputusan. Lima TP memiliki pivot dalam toleransi kedua penilai. Interval 95% presisi 56,55–100%, recall 12,50–50,87%, dan F1 9,52–72,02%. Penilai P sendiri mencatat satu FP pada grafik 57, sedangkan Q ragu. Bila hanya P yang dijadikan acuan presisinya 83,33%. Ini alasan untuk tidak menyebutnya akurasi sempurna. Interval Wilson digunakan untuk proporsi dan bootstrap 1.000 kali per blok tujuh hari untuk F1. Durasi jendela lebih panjang daripada blok sehingga ketidakpastian dapat diremehkan.

## Apa yang berubah

**Peninjauan label awal.** Dari 21 positif awal dua pola, 9 dipertahankan, 4 ditolak kedua penilai, dan 8 tidak mendapat kesepakatan tegas. Dua negatif awal serta tiga label ragu kini sama-sama dinilai positif. Enam keputusan tegas berbalik. Perubahan ini tidak menimpa file label awal.

| Nomor awal | Tanggal D | Hasil baru dari M dan N |
|---|---|---|
| 6 | 4 Juli | Support ditolak dan resistance diterima. Keduanya melihat harga melewati puncak awal lalu surut. |
| 8 | 13 Juli | Support ditolak. Close turun melewati dasar yang dirujuk. |
| 9 | 14 Juli | Support ditolak. Level sebelumnya telah dilanggar atau belum ada dua kunjungan yang terpisah. |
| 18 | 14 Agustus | Support diterima. Sumbu kembali ke dasar nomor 35 dan harga pulih. Deteksi lama sebelumnya dihitung FP. |
| 29 | 21 September | Support ditolak. Sumbu belum mencapai dasar yang dirujuk. |

**Percobaan satu.** [15 variasi](training.csv) memeriksa perubahan fungsi level, pivot lebih baru, pelampauan sementara oleh sumbu dan pemulihan kuat. Di 277 keputusan lintas aset sebelum 2026, dua variasi terbaik masing-masing memiliki 56 TP, 9 FP, 11 FN. 3.1.6-rc menghasilkan 56 TP, 8 FP dan 11 FN. Pemilihan dengan urutan tetap mengunci [alih fungsi](trial.json) sebelum membaca M/N. Hasilnya sama dengan 3.1.6-rc pada kasus tegas. Ada dua sinyal tambahan yang tidak bisa dinilai, satu per kelompok.

**Percobaan dua.** Hasil awal dan tambahan sudah diketahui saat menyusun [koreksi sumbu](../../../apps/api/recognition316/reclaim.py). Hanya uji ketiga yang terpisah untuk perubahan ini. Tetap pertahankan setiap bukti 3.1.5. Saat belum ada bukti, periksa sumbu yang panjangnya minimal sepertiga rentang dan pemulihan ke penutupan sedikitnya 60% rentang. Toleransi penembusan semu, riwayat dan keutuhan zona dijelaskan di [protokol](CHECK.md). Tidak ada penyesuaian sesudah membuka P/Q.

- Nomor 51 awal, 21 November. Harga sempat turun melewati dasar nomor 32 lalu kembali di atasnya. Koreksi memulihkan satu Support Bounce.
- Nomor 53 awal, 23 November. Sumbu atas melewati puncak nomor 32 lalu harga kembali turun. Koreksi memulihkan satu Resistance Rejection.
- Tiga yang masih terlewat di grafik awal adalah nomor 6 dan 34 karena jarak close sebelumnya terhadap level hanya 0,228 dan 0,164 kali rentang tipikal, di bawah 0,25. Nomor 22 memiliki sumbu dan pemulihan sekitar 17% dari rentang D.
- Pada 13 FN uji terpisah, delapan tidak memiliki pivot radius dua di nomor acuan yang persis sama-sama dipilih P dan Q. Lima lainnya memiliki pivot tetapi gagal pada sumbu atau pemulihan. [Diagnostik](misses.csv) mencatat pengelompokan ini sebagai penjelasan terhadap acuan penilai. Ini tidak menetapkan satu-satunya sebab semua jalur mesin gagal.

**Dampak pada riwayat.** [Replay](history.csv) atas 1.989 candle asli Coinbase menghasilkan 168 → 178 Support Bounce dan 150 → 162 Resistance Rejection. Semua 318 sinyal lama bertahan dan 22 sinyal tambahan belum seluruhnya berlabel. Pemindaian berurutan dan replay identik. Peningkatan jumlah sinyal tidak membuktikan peningkatan kualitas. Profil eksperimen terpisah dan 16 aturan lain tidak berubah.

## Artefak dan reproduksi

- [Grafik per tanggal](CASES.md) · [Alasan M dan N](retro-charts.csv) · [Alasan P dan Q](check-charts.csv).
- [Metrik percobaan pertama](metrics.csv) · [Koreksi pada data yang sudah dilihat](retro-metrics.csv) · [Koreksi pada uji terpisah](check-metrics.csv) · [Selisih F1 uji terpisah](check-change.csv).
- [Penilai M](M.tsv) · [N](N.tsv) · [P](P.tsv) · [Q](Q.tsv). Nomor id mengacu ke urutan anonim dalam [manifest M/N](manifest.json) atau [manifest P/Q](check.json). Nomor chart mengacu ke urutan kronologis masing-masing kelompok.
- [Kode eksperimen](../../../apps/api/recognition316/zones.py) · [Validasi putaran pertama](../../../apps/api/recognition316/zone_review.py) · [Uji terpisah](../../../apps/api/recognition316/zone_check.py) · [Tes](../../../apps/api/tests/test_zone_review.py).

Gunakan lingkungan dan snapshot privat pada [panduan awal](../RUNBOOK.md). Diperlukan keluaran recognition316.diagnose dan recognition316.evaluate pada folder lokal. Dari apps/api jalankan perintah ini dengan Python proyek. Perintah prepare hanya untuk membuat ulang grafik anonim. Penilaian M/N dan P/Q sudah dikunci dengan hash. Menjalankan ulang program tidak memanggil penilai baru.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m recognition316.zones
& $py -m recognition316.zone_review prepare
& $py -m recognition316.zone_review evaluate
& $py -m recognition316.zone_check prepare
& $py -m recognition316.zone_check retro
& $py -m recognition316.zone_check evaluate
& $py -m recognition316.zone_diagnostics
& $py -m recognition316.zone_view
& $py -m pytest -q tests/test_zone_review.py tests/test_recognition316.py
```

Buka `.local/recognition316/zones/Audit-Zona-SOL.html` dari root proyek untuk memilih panel, pola dan kasus. Penampil berisi harga asli dan disimpan lokal. Dua formulir manusia pada [panduan awal](../blind/README.md) tetap terpisah dari seluruh suara AI.

**Prioritas berikutnya** adalah menguji definisi pivot dengan penilai manusia pada grafik yang berbeda pendapat dan kasus yang terlewat. Hindari memilih parameter baru dari 60 grafik terakhir yang sudah dibuka.
