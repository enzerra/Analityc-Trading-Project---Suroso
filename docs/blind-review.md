# T41 · Penilaian visual SOL/USD

**Pembaruan 14 Desember 2026** — Perintah `review pilot` dan `review merge` kini menyertakan [V3](engine-v3.md). Prediksi V3 berasal dari arsip kejadian yang diverifikasi terhadap implementasi HTTP. Pilot sudah pernah dipakai untuk memilih kandidat ini. Protokol dan tabel historis V1–V2 di bawah tetap seperti saat pengukuran awal.

13 Desember 2026 · [T40](engine-v2.md) · [Label awal](../apps/api/review/pilot.csv) · [Protokol](../apps/api/review/study.py)

## Protokol sebelum pengukuran

- Bekukan logika kedua mesin di `6220e20`. Bandingkan 1.0.0 dan 2.0.0 untuk empat aturan bawaan, kedua arah, DTW, ambang 85, horizon 14 hari dan batas gerak 0%. Jangan sesuaikan parameter dengan hasil T41.
- Gunakan seluruh 631 penutupan harian SOL/USD lengkap dari [CoinGecko OHLC](https://docs.coingecko.com/reference/coins-id-ohlc-range) pada 10 April 2020 hingga 31 Desember 2021. SHA-256 seri setelah normalisasi API adalah `4e2ef8a4810da1b9e72f13d6fd49f2c38160a75e6971a208ee84c068d47dc1ca`. Hentikan penilaian bila data berubah.
- Untuk setiap hari dari 26 April 2020 hingga 31 Desember 2021, gambar 17 penutupan sampai hari tersebut, termasuk hari konfirmasi. Normalisasi per jendela ke rentang 0–1. Hilangkan sumbu nilai, tanggal dan hari berikutnya. Sertakan semua jendela lengkap tanpa penyaringan berdasarkan mesin, pivot atau return. Enam belas hari pertama membentuk konteks saja.
- Penilaian awal dilakukan oleh satu asisten AI pada 16 lembar grafik dengan urutan acak deterministik berdasarkan kode `pilot`, sebelum menjalankan kedua mesin pada periode ini. Grafik pilot diperkecil menjadi 236 × 104 piksel. Simpan hasil sebagai CSV lengkap dengan tanggal setelah penilaian. SHA-256 CSV dengan akhir baris LF adalah `9136caec829d40709be33970c6e02d9e5709c30e16603c93a9c27aace9d57ac8`.
- Dua penilai manusia masing-masing menerima satu workbook privat dengan urutan dan ID berbeda. Minta keduanya bekerja sendiri, tanpa akses ke CSV, kode, hasil mesin atau jawaban penilai lain. ID hanya menyamarkan tanggal dalam workbook. Siapa pun yang memiliki kode sumber dapat merekonstruksi urutannya. Penilaian manusia masih menunggu.
- Periode ini mendahului data kalibrasi 2022–2024. Jendela harian berbagi hingga 16 penutupan sehingga observasi saling berkaitan. Analisis ini retrospektif. Pisahkan hasilnya dari sampel pilihan T35 dan T40. Penilaian AI dapat terpengaruh pengetahuan tentang desain mesin, resolusi gambar dan interpretasi visual.

## Aturan anotasi dan pengukuran

Titik hijau paling kanan harus menjadi penutupan pertama yang melewati garis leher setelah titik balik terakhir. Sentuhan, penembusan lebih awal dan struktur yang belum selesai diberi `NONE`. Abaikan fluktuasi kecil. Gunakan `?` jika ragu. Nilai dari bentuk yang terlihat tanpa batas numerik tambahan.

| Kode | Bentuk dan konfirmasi |
|---|---|
| DB | Double Bottom, dua lembah sebanding, tutup di atas puncak tengah |
| DT | Double Top, dua puncak sebanding, tutup di bawah lembah tengah |
| HS | Head & Shoulders, puncak tengah jelas tertinggi, bahu sebanding, tembus ke bawah proyeksi garis dua lembah |
| IH | Inverse Head & Shoulders, lembah tengah jelas terendah, bahu sebanding, tembus ke atas proyeksi garis dua puncak |
| DB+IH atau DT+HS | Dua bentuk searah terkonfirmasi pada tanggal yang sama |

Setiap hari yang jelas memberi empat keputusan biner. Hitung TP, FP, FN dan TN per jenis pola dan tanggal konfirmasi yang sama persis. Keluarkan semua keputusan pada hari `?` dan hari pembentuk konteks. Catat deteksi di luar penilaian secara terpisah. F1 mikro = 2 × TP ÷ (2 × TP + FP + FN). Precision = TP ÷ (TP + FP). Recall = TP ÷ (TP + FN). Penyebut nol menghasilkan nilai tidak tersedia. Metrik ini menilai kecocokan bentuk. Ketepatan arah dan profitabilitas berada di luar cakupan pengukuran.

Untuk dua penilai, cocokkan berdasarkan tanggal melalui pemetaan ID. Gunakan label hanya jika keduanya memilih kode identik yang pasti. Perbedaan jawaban atau setidaknya satu `?` menghasilkan `?` untuk seluruh hari tersebut. Simpan hasil konsensus terpisah dari pilot.


## Hasil pilot AI

[Perbandingan per tanggal](t41-results.csv) · [Tes replay](../apps/api/tests/test_review_live.py) · [Tes impor dan penilaian](../apps/api/tests/test_review.py)

Label pilot dan metode dibekukan di commit `c553796`. Dari 615 grafik, 547 diberi `NONE`, 40 diberi `?` dan 28 memiliki satu pola. Jadi ada 575 tanggal yang dinilai atau 2.300 pasangan tanggal dan jenis pola. Masing-masing mesin memberikan dua sinyal DB pada hari ragu, 28 Juni dan 23 Agustus 2020. Keduanya dikeluarkan dari perhitungan, dan tidak ada deteksi selama 16 hari awal.

| Mesin | TP | FP | FN | TN | Precision | Recall | F1 mikro |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1.0.0 | 2 | 1 | 26 | 2.271 | 66,67% | 7,14% | 12,90% |
| 2.0.0 | 3 | 4 | 25 | 2.268 | 42,86% | 10,71% | 17,14% |

| Pola | Positif | TP / FP / FN v1 | TP / FP / FN v2 | Precision v1 / v2 | Recall v1 / v2 |
|---|---:|---:|---:|---:|---:|
| DB | 13 | 1 / 0 / 12 | 1 / 0 / 12 | 100% / 100% | 7,69% / 7,69% |
| DT | 12 | 1 / 0 / 11 | 1 / 0 / 11 | 100% / 100% | 8,33% / 8,33% |
| HS | 1 | 0 / 1 / 1 | 1 / 2 / 0 | 0% / 33,33% | 0% / 100% |
| IH | 2 | 0 / 0 / 2 | 0 / 2 / 2 | — / 0% | 0% / 0% |

Kedua mesin cocok pada DB 22 Juli 2020 dan DT 11 Juni 2021. V2 juga cocok pada HS 26 November 2020. Precision turun dengan tiga kesalahan tambahan. Contoh yang perlu diperiksa setelah penilaian manusia selesai meliputi hal berikut.

- Pada 16 April 2021 kedua versi mendeteksi HS. Pada 13 Mei 2021 hanya v2 mendeteksi HS. Pilot memilih DT pada kedua tanggal itu. Untuk setiap salah klasifikasi, mesin mendapat satu FP untuk HS dan satu FN untuk DT.
- Pada 27 Mei 2020 dan 2 Juni 2021 v2 mendeteksi IH. Pilot memilih `NONE` pada keduanya.

**Pemeriksaan setelah pengukuran.** Untuk 25 pola visual yang dilewatkan v2, jalankan fungsi `confirm` pada seluruh ukuran jendela yang didukung, terlepas dari skor DTW. Tidak ada yang memenuhi aturan struktur. Pada 24 kasus, selisih dua ekstrem atau bahu yang dipilih mesin melebihi 12,5% rentang pivot terakhir. Satu kasus gagal pada pemeriksaan struktur lainnya. Penurunan ambang skor saja tidak akan meloloskan 25 kasus ini. Pemeriksaan ini belum menentukan apakah sumber selisihnya pemilihan pivot, toleransi atau label visual.

**Keputusan.** Pertahankan parameter dan versi aplikasi saat ini sampai ada penilaian manusia. V2 melewatkan sebagian besar pola yang ditandai pilot. Selisih satu deteksi benar pada 28 contoh positif belum cukup untuk menyimpulkan keunggulan yang konsisten. Analisis ini tidak mengukur hasil transaksi atau kemampuan meramal harga.

## Reproduksi dan tinjauan manusia

Mulai dari [instalasi lokal](../README.md) lalu jalankan dari `apps/api` dengan dependensi pengembangan. Untuk menampilkan hasil tersimpan dan menguji logika impor secara offline, jalankan perintah berikut.

```bash
uv run --locked python -m review pilot
uv run --locked python -m pytest -q tests/test_review.py
```

Untuk menguji ulang API dan membuat workbook baru, isi `BACKSKETCH_REVIEW_DIR` dengan lokasi folder privat yang berisi respons mentah CoinGecko dalam file `ohlc_*.json`. Setiap file memuat array baris OHLC. Jika variabel itu tidak disetel, dua perintah berikut menggunakan `COINGECKO_API_KEY` pada server dan masing-masing dapat memakai empat panggilan API sebelum retry. Tes replay memerlukan PostgreSQL. Gunakan folder keluaran kosong di luar repo.

```bash
uv run --locked python -m pytest -q -s -m live -k t41
uv run --locked python -m review export /tmp/t41
```

Berikan hanya `BackSketch-Review-A.xlsx` kepada penilai A dan hanya `BackSketch-Review-B.xlsx` kepada penilai B. Jangan sertakan repo atau laporan. Minta masing-masing membaca tab Panduan dan mengisi kolom C di tab Penilaian sampai 615 baris lengkap. Kolom D opsional. Biarkan kode, urutan, grafik dan format XLSX tetap utuh. Simpan file yang dikembalikan di folder privat.

Setelah kedua jawaban terkumpul, gunakan perintah ini untuk menghitung konsensus dan metrik terhadap deteksi yang sudah dibekukan. Tidak ada panggilan API atau penggunaan database untuk langkah ini.

```bash
uv run --locked python -m review merge /tmp/t41/BackSketch-Review-A.xlsx /tmp/t41/BackSketch-Review-B.xlsx /tmp/t41/BackSketch-Consensus.csv
```

Impor memeriksa penanda A/B, urutan kode, kelengkapan dan nilai jawaban. Rumus di kolom C ditolak. Operator harus menjaga integritas file gambar dan independensi penilai. Skrip tidak memverifikasi identitas manusia yang mengisi lembar tersebut. CSV baru berisi tanggal, jawaban A, jawaban B dan konsensus. Program menampilkan jumlah kesepakatan pasti, perbedaan, kasus ragu dan skor per versi. File yang sudah ada tidak ditimpa. Simpan file dan catatan penilai secara privat.

**Verifikasi 13 Desember 2026.** 106 tes standar lulus pada masing-masing versi. Satu uji replay terpisah memverifikasi semua deteksi per tanggal terhadap CSV pada cache CoinGecko. Kedua workbook dibuka kembali, dibandingkan dengan ekspor baru dan diuji dengan jawaban sintetis pada salinan privat. Hasil aktual dari penilai manusia belum tersedia.
