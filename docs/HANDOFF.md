# BackSketch · Serah terima pengembangan

14 Desember 2026 · Mesin demo **3.1.5** · Kontrak API **v1** · [README](../README.md) · [PRD](PRD.md) · [Hasil per pola](historis-3.1.5.csv) · [API](api.md)

## Mulai di sini

**BackSketch menjawab pertanyaan “ketika pola ini muncul di masa lalu, seberapa sering harga bergerak sesuai arah yang diuji?”** Pengguna memilih metode, arah, periode dan jarak evaluasi. Mesin mencari kejadian historis, lalu menampilkan grafik beserta harga penutupan saat konfirmasi dan saat evaluasi. Hasil utama adalah hitungan yang bisa diperiksa sampai ke satu grafik.

Untuk memahami proyek tanpa memasang apa pun, baca [contoh Resistance Rejection](hasil-historis.md) dan [tabel 18 pola](#hasil-per-pola). Untuk mengembangkan antarmuka, mulai dari [integrasi API](#integrasi-api). Untuk memperbaiki pengenalan pola, mulai dari [validasi detektor](#validasi-detektor).

| Area | Status saat serah terima |
|---|---|
| Produk | Prototipe lokal untuk riset dan demo. Satu aset pengguna, SOL/USD, candle harian UTC. Belum diluncurkan ke produksi. |
| Mesin 3.1.5 | 9 keluarga metode dengan 18 aturan arah, profil `ohlc-6`, dukungan sketsa pengguna dan pemutaran ulang versi lama. |
| Hasil | 7, 14 atau 30 hari. Ringkasan per arah, grafik per kejadian, bukti bentuk, evaluasi yang belum tersedia, pembanding dan CSV. |
| Antarmuka | Laporan HTML interaktif yang dihasilkan dari API. Bisa dibuka offline setelah dibuat. Frontend aplikasi yang terhubung langsung ke API masih perlu dikembangkan. |
| Penyimpanan | PostgreSQL 17, Alembic revisi `005`, data dan konfigurasi dibekukan per pengujian. Sesi terpisah lewat cookie. |
| Riset | Data banyak aset dan model V4 tersedia sebagai eksperimen terpisah. Alur metode tidak memakai LLM, model V4 atau eksekusi transaksi. |

## Menjalankan dari clone baru

### Windows

Siapkan Git, PowerShell, uv, curl dan tar. Gunakan satu PostgreSQL di port 55432. Jalankan di direktori tempat proyek akan disimpan.

```powershell
git clone --branch main https://github.com/enzerra/Analityc-Trading-Project---Suroso.git BackSketch
Set-Location BackSketch
.\backsketch.ps1 setup
.\backsketch.ps1 status
.\backsketch.ps1 check
.\backsketch.ps1 start-methods
```

Jika repo sudah ada, simpan pekerjaan lokal terlebih dahulu. Dari root repo, gunakan `git switch main` lalu `git pull --ff-only origin main`. Jalankan `setup` untuk instalasi baru. Instalasi Windows yang sudah siap dapat memakai `start` lalu `check`.

- **8100** menjalankan [API utama](http://127.0.0.1:8100/docs). Nilai bawaan repo untuk mesin adalah `2.0.0`. Lihat `MATCHING_ENGINE_VERSION` jika konfigurasi lokal berbeda.
- **8101** menjalankan [demo sembilan metode](http://127.0.0.1:8101/docs) dengan mesin `3.1.5`, DTW, skema `backsketch_methods` dan cookie `bs_methods_session`. Gunakan port ini untuk melanjutkan pekerjaan terbaru.
- `setup` menyiapkan Python 3.12, paket terkunci, PostgreSQL portabel dan migrasi. Pada instalasi baru skrip membuat `.env` dengan password acak. Pertahankan password itu dan biarkan `DATABASE_URL` kosong untuk mode ini.

**Cek pertama tanpa key pasar.** Di Swagger 8101 jalankan `GET /api/v1/coins`, kemudian `GET /api/v1/strategies` dalam sesi yang sama. Harus ada sembilan strategi bertipe `builtin`. Pemeriksaan yang sama dari PowerShell tersedia di bawah ini.

```powershell
$api = "http://127.0.0.1:8101/api/v1"
Invoke-RestMethod "$api/coins" -SessionVariable bs | Out-Null
$catalog = Invoke-RestMethod "$api/strategies?page_size=100" -WebSession $bs
$catalog.items | Where-Object { $_.type -eq "builtin" } | Select-Object name
```

**Untuk data pasar baru**, isi `COINGECKO_API_KEY` di `.env` lokal dengan key CoinGecko Pro yang memiliki akses ke rentang data tersebut. Matikan layanan sesudah pekerjaan aktif selesai agar perubahan lingkungan terbaca saat mulai ulang.

```powershell
.\backsketch.ps1 stop
.\backsketch.ps1 start
.\backsketch.ps1 demo-methods -Horizons 14,7,30
Invoke-Item -LiteralPath .\.local\methods-315\BackSketch.html
```

Perintah terakhir menghasilkan laporan di `.local/methods-315/`. `BackSketch.html` memuat grafik dan filter, `historis.csv` memuat statistik, `Penilaian.html` memuat contoh untuk pemeriksaan visual, dan `audit.json` menyimpan hasil rinci. Salin hasil penting ke folder privat lain atau gunakan `-OutputFolder` berbeda sebelum melakukan eksperimen. `stop-methods` hanya mematikan demo, sementara `stop` juga mematikan API utama dan database lokal.

### Linux, macOS atau Docker

Ikuti [langkah Docker Compose](../README.md#jalankan-lokal-dengan-docker-compose) dari root untuk membuat `.env`, menyalakan database, memasang dependensi dan menjalankan migrasi. Dari `apps/api`, jalankan perintah pertama di terminal server dan kedua di terminal terpisah, dari direktori yang sama. Konfigurasi key untuk data pasar tetap berlaku.

```bash
uv run --locked uvicorn scripts.methods_server:create --factory --host 127.0.0.1 --port 8101 --no-access-log
uv run --locked python -m scripts.methods_demo --horizons 14 7 30
```

Jalur yang diuji saat serah terima adalah Windows. Langkah Docker dan sistem operasi lain belum diuji ulang dalam sesi ini.

## Cara menghitung hasil

1. Ambil OHLC harian dan simpan `dataset_hash`. Hari yang hilang dibiarkan kosong. Detektor harus memiliki riwayat beruntun yang cukup.
2. Tanggal **D** adalah hari konfirmasi. Penentuan pola memakai informasi yang sudah tersedia sampai D. Double dan Head & Shoulders menggabungkan pencocokan bentuk dengan pemeriksaan struktur. Tujuh keluarga lain memakai aturan OHLC.
3. Baca penutupan pada **D + H hari kalender**. Perubahan aktual dalam persen adalah `100 × (penutupan evaluasi − penutupan D) / penutupan D`. Untuk arah naik, perubahan harus lebih besar dari ambang. Untuk arah turun, perubahan harus lebih kecil dari negatif ambang.
4. Dengan ambang 0%, penutupan yang sama dihitung tidak sesuai. Harga evaluasi hilang atau di luar periode menghasilkan `unresolved` dan dikeluarkan dari penyebut. Jika tidak ada evaluasi, persentase kosong.
5. Tingkat keberhasilan historis adalah `100 × correct / evaluated`. Angka pembanding menerapkan arah dan ambang yang sama pada semua tanggal yang layak diuji, termasuk tanggal dengan pola. Selisih dihitung sebelum pembulatan.

**Contoh dari laporan.** Untuk Resistance Rejection selama 14 hari ada 86 temuan. Harga turun 45 kali dan naik 40 kali. Satu kejadian belum memiliki harga evaluasi. Hasilnya **45/85 = 52,94%**. Pada seluruh 1.385 tanggal yang layak diuji, harga turun 711 kali (51,34%). Selisihnya **+1,61 poin persentase**. Periode bisa tumpang tindih. Angka ini bersifat deskriptif dan tidak mengukur laba.

## Hasil per pola

SOL/USD, 1 Januari 2022–31 Desember 2025 UTC, 1.460 candle. Data 23 Mei 2022 kosong. Cakupan `full` memakai semua temuan masing-masing metode dengan batas gerak 0%. Setiap sel horizon menunjukkan **sesuai / bisa diuji (persentase)**. Tanda — berarti belum ada evaluasi.

| Pola | Arah | Temuan | 7 hari | 14 hari | 30 hari |
|---|---|---:|---:|---:|---:|
| Double Bottom | Naik | 20 | 8/20 (40,00%) | 4/20 (20,00%) | 4/19 (21,05%) |
| Double Top | Turun | 9 | 4/9 (44,44%) | 4/9 (44,44%) | 3/9 (33,33%) |
| Inverse Head & Shoulders | Naik | 2 | 1/2 (50,00%) | 0/2 (0,00%) | 1/2 (50,00%) |
| Head & Shoulders | Turun | 1 | 0/1 (0,00%) | 0/1 (0,00%) | 1/1 (100,00%) |
| Support Bounce | Naik | 111 | 44/111 (39,64%) | 51/111 (45,95%) | 52/107 (48,60%) |
| Resistance Rejection | Turun | 86 | 50/85 (58,82%) | 45/85 (52,94%) | 36/84 (42,86%) |
| Resistance Breakout | Naik | 23 | 12/23 (52,17%) | 8/23 (34,78%) | 13/23 (56,52%) |
| Support Breakdown | Turun | 25 | 9/25 (36,00%) | 12/24 (50,00%) | 10/23 (43,48%) |
| Bullish Retest | Naik | 7 | 5/7 (71,43%) | 5/7 (71,43%) | 5/7 (71,43%) |
| Bearish Retest | Turun | 12 | 5/12 (41,67%) | 3/11 (27,27%) | 5/11 (45,45%) |
| Ascending Triangle | Naik | 10 | 4/10 (40,00%) | 5/10 (50,00%) | 5/10 (50,00%) |
| Descending Triangle | Turun | 12 | 3/12 (25,00%) | 5/12 (41,67%) | 6/12 (50,00%) |
| Triple Bottom | Naik | 1 | 1/1 (100,00%) | 0/1 (0,00%) | 0/1 (0,00%) |
| Triple Top | Turun | 0 | — | — | — |
| Bullish Engulfing | Naik | 48 | 25/48 (52,08%) | 24/48 (50,00%) | 20/47 (42,55%) |
| Bearish Engulfing | Turun | 34 | 19/34 (55,88%) | 18/34 (52,94%) | 16/34 (47,06%) |
| Bullish Pin Bar | Naik | 50 | 24/49 (48,98%) | 24/48 (50,00%) | 23/48 (47,92%) |
| Bearish Pin Bar | Turun | 62 | 39/62 (62,90%) | 39/62 (62,90%) | 33/60 (55,00%) |

**513 pasangan pola dan tanggal** tersebar di **437 tanggal**. Satu tanggal bisa memiliki lebih dari satu pola. Ketiga horizon menguji ulang temuan yang sama.

| Horizon | Sesuai | Tidak sesuai | Belum dinilai | Bisa diuji | Hasil gabungan |
|---|---:|---:|---:|---:|---:|
| 7 hari | 253 | 258 | 2 | 511 | 49,51% |
| 14 hari | 247 | 261 | 5 | 508 | 48,62% |
| 30 hari | 233 | 265 | 15 | 498 | 46,79% |

Enam pola mempunyai minimal 30 temuan, enam mempunyai 10–29 dan enam mempunyai 0–9. Antarmuka memberi bintang untuk 1–29 **evaluasi**. Angka 100% pada Triple Bottom selama tujuh hari berasal dari satu kejadian. Gunakan [CSV lengkap](historis-3.1.5.csv) untuk melihat dua cakupan dan jumlah pembanding. Pada cakupan `common`, semua metode yang dibandingkan harus memiliki riwayat cukup serta harga evaluasi pada tanggal terkait.

## Validasi detektor

Ada dua pertanyaan yang perlu dipisahkan di produk dan laporan.

| Pertanyaan | Bukti yang dipakai |
|---|---|
| Apakah bentuk pola di hari D dikenali dengan tepat? | Bandingkan deteksi dengan label visual. Presisi menghitung bagian sinyal yang sesuai label. Recall menghitung bagian contoh positif yang ditemukan. |
| Setelah pola muncul, seberapa sering arah sesuai? | Bandingkan penutupan D dan D + H. Gunakan tabel SOL/USD di atas. |

Riset visual mencakup **1.472 grafik dari 174 aset**. [Pilot v2](../research/labels18/v2/README.md) memuat 912 grafik termasuk pilot awal, [panel pertama](../research/labels18/holdout314/PROTOCOL.md) 336 grafik, dan [panel konfirmasi](../research/labels18/holdout315/README.md) 224 grafik. Setiap grafik berisi 38 candle. Satu AI yang ikut mengembangkan detektor memberi label dengan aset, tanggal, hasil detektor dan harga sesudah D disembunyikan. Konsensus manusia independen masih belum tersedia.

| Konfirmasi 3.1.5 | Grafik | Benar terdeteksi | Sinyal keliru | Terlewat | Presisi | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pilihan, kandidat diperbanyak | 192 | 94 | 7 | 20 | 93,07% | 82,46% | 87,44% |
| Acak, semua pola ditanyakan | 32 | 7 | 1 | 9 | 87,50% | 43,75% | 58,33% |

Hanya panel konfirmasi yang belum terlihat saat 3.1.5 dibekukan. Pada 192 grafik pilihan, jumlah terlewat turun dari 28 ke 20 dan sinyal keliru dari 9 ke 7 dibanding 3.1.3. Pada kelompok pilihan panel pertama, sinyal keliru justru naik dari 9 ke 17. Pada konfirmasi pilihan, Triple Bottom dan Inverse Head & Shoulders masing-masing ditemukan 2 dari 4 kali. Ascending Triangle memberi dua sinyal keliru. Kelompok acak hanya memiliki 16 contoh positif. Gunakan [54 keputusan yang perlu ditelusuri](../research/labels18/holdout315/cases.csv) dan [seluruh perbandingan versi](../research/labels18/holdout315/comparison.csv) untuk investigasi. Jangan gunakan panel yang sudah diketahui sebagai bukti independen bagi revisi selanjutnya.

## Integrasi API

Gunakan satu host dan satu sesi sepanjang alur. Base URL demo adalah `http://127.0.0.1:8101/api/v1`. Pertahankan cookie HttpOnly selama sesi 24 jam. Di browser, gunakan `credentials: "include"` dan atur `ALLOWED_ORIGINS` sesuai origin frontend. Jangan mencampur `localhost` dan `127.0.0.1`.

| Langkah | Operasi | Yang perlu disimpan atau ditampilkan |
|---|---|---|
| 1. Sesi dan katalog | `GET /coins` lalu `GET /strategies` | ID strategi, nama, `patterns.bullish` dan `patterns.bearish`. Baca `rule_type` dan `match_mode`. |
| 2. Grafik | `GET /market/solana?start=2022-01-01&end=2025-12-31` | `bars`, `coverage.gaps` dan `dataset_hash`. Pisahkan tanggal kosong pada grafik. |
| 3. Backtest | `POST /backtests` | Header `Idempotency-Key` berupa UUID baru untuk tindakan baru. Kirim JSON berisi `strategy_id`, `coin_id`, `directions`, `start_date`, `end_date`, `horizon_days`, `min_move_pct` dan `expected_dataset_hash`. |
| 4. Ringkasan | Respons POST atau `GET /backtests/{id}` | Cek `status`, `engine_version`, `warnings`, `summary` dan `counts`. Gunakan `summary.bullish` atau `summary.bearish` untuk satu arah. |
| 5. Bukti per kejadian | `GET /backtests/{id}/matches` lalu `GET /backtests/{id}/matches/{match_id}` | Ambil semua halaman. Detail menyediakan bukti hingga D. Gunakan seri pasar dengan hash yang sama untuk menampilkan candle sesudah D serta `evaluation_date`, `evaluation_price`, `return_pct` dan `outcome` dari hasil. |
| 6. Bandingkan | `GET /comparisons?run_id=<id1>&run_id=<id2>` | Dua sampai sembilan run selesai dengan metode bawaan berbeda dan konfigurasi sama. Respons berisi `full`, `common` dan `common_dates`. |

**Hal yang sering membingungkan saat integrasi**

- `summary.*.accuracy_pct` adalah tingkat keberhasilan arah historis. `score` adalah kemiripan bentuk pada mode `similarity`. Mode `rule` tidak memiliki skor kemiripan dan tidak mendukung `view=top5`.
- Angka pembanding seluruh hari, selisih poin dan hitungan naik/turun/tetap ditambahkan oleh [pembuat laporan](../apps/api/scripts/methods_demo.py). Kontrak REST saat ini belum mengirim semua kolom `historis.csv` secara langsung.
- Bila koneksi terputus, kirim ulang permintaan identik dengan key yang sama. Untuk `409 DATASET_CHANGED`, muat ulang grafik dan kirim pengujian baru dengan hash terbaru. Untuk `401 SESSION_REQUIRED`, buka sesi baru lewat `GET /coins`. Sesi baru tidak mewarisi run lama.
- [OpenAPI](openapi.json), [contoh JSON sintetis](methods-examples.json), [kontrak rinci](api.md) dan [contoh klien Python](../README.md#uji-alur) tersedia untuk pengembangan. Sesuaikan port klien dengan mesin yang dituju.

## Peta kode dan data

| Lokasi | Mulai dari sini untuk mengubah |
|---|---|
| [API](../apps/api/app/) | `main.py` untuk route dan CORS, `session.py` untuk sesi, `market.py` untuk data, `strategy.py` untuk katalog dan sketsa. |
| [Detektor](../apps/api/app/engine/) | `presets.py` untuk profil dan aturan OHLC, `matching.py`, `rules.py` dan `swings.py` untuk pencocokan bentuk. `evaluate.py` menghitung hasil setelah deteksi. |
| [Run](../apps/api/app/runs.py), [hasil](../apps/api/app/results.py), [perbandingan](../apps/api/app/comparisons.py) | Penyimpanan snapshot, replay, daftar kejadian dan kalender yang dapat dibandingkan. |
| [Migrasi](../apps/api/alembic/versions/) | Revisi 005 menambah tujuh keluarga bawaan. Pertahankan kemampuan replay saat menambah versi. |
| [Demo](../apps/api/scripts/) | `methods_server.py` mengatur port demo melalui skrip peluncur, skema dan profil. `methods_demo.py` mengambil hasil dan mengaudit angka. `methods.html`, `BackSketch.js` dan `Penilaian.js` membentuk antarmuka. Ubah sumber di sini agar perubahan tetap ada saat laporan dibuat ulang. |
| [Dataset](../apps/api/dataset/) dan [pengujian](../apps/api/tests/) | Sampling, penilaian visual, validasi data, tes regresi, HTTP dan database. |
| [Pra-V3](../research/pre-v3/README.md), [V3](../research/v3-evidence/README.md), [V4](../research/v4/results/README.md) | Riwayat eksperimen. Kandidat V4 belum memenuhi kriteria uji bayangan. |

**Yang tersedia di Git** mencakup kode, migrasi, lockfile, dokumentasi, contoh sintetis, protokol, hash input, label pilot tersamar dan hasil agregat. **Yang tetap lokal** mencakup `.env`, `.local/`, database, cache harga, arsip T35/T40/T41, model, laporan HTML berisi harga, dan jawaban privat penilai. Jangan meminta pengembang lain mengirim folder database atau kredensialnya.

Untuk mengulangi pengujian visual penuh, baca [prosedur reproduksi](../research/labels18/holdout315/README.md#menjalankan-ulang). `scripts.benchmark18` masih memerlukan arsip `.local/methods/audit.json` versi 3.1.3 dan snapshot pola yang cocok di PostgreSQL. Demo 3.1.5 tidak membuat arsip lama tersebut. CSV dan tes berbasis data sintetis tetap dapat diperiksa dari Git. Pengambilan harga baru dapat menghasilkan hash berbeda jika sumber merevisi data.

## Verifikasi saat serah terima

| Pemeriksaan | Hasil |
|---|---|
| Salinan berkas Git tanpa `.env` atau arsip lokal, Python 3.12 baru dengan `uv sync --locked`, PostgreSQL lokal yang sudah berjalan | 351 tes backend lulus, 4 dilewati karena arsip privat tidak tersedia, 9 di luar pilihan standar. Alembic dan checksum riset lolos. |
| `.\backsketch.ps1 check` pada mesin pengembangan | 355 tes backend standar, 15 tes pra-V3 dan 8 tes V3 lulus. |
| Mesin 3.1.5 dengan arsip riwayat lokal | 363 tes lulus, tes live `test_t09_live` dikecualikan. Hasil ini mencakup tes standar. |
| Lingkungan terpisah [V4](../research/v4/README.md) | 19 tes lulus. Tidak ada pelatihan ulang saat serah terima. |
| Laporan | Seluruh 108 baris CSV sesuai perhitungan dari arsip harga. Katalog HTTP 8101 menampilkan 9 metode. Pengujian Chrome mencakup 162 kombinasi tampilan, navigasi dan lebar layar 320–1440 piksel. |

Dari `apps/api`, jalankan `uv run --locked ruff check`, `uv run --locked ruff format --check`, `uv run --locked alembic check` dan `uv run --locked python -m pytest -q -rs`. Gunakan database pengembangan dengan izin membuat skema. Tes database membuat dan membersihkan skema terpisah.

## Urutan pekerjaan yang disarankan

1. **Hubungkan frontend tim ke API 8101.** Mulai dari Support / Resistance. Selesai bila pengguna dapat memilih arah dan horizon, melihat pembilang serta penyebut, membuka grafik yang tidak sesuai, dan memahami kasus tanpa evaluasi. Gunakan hash dataset untuk memastikan perbandingan setara.
2. **Hilangkan ketergantungan benchmark pada snapshot privat 3.1.3.** Siapkan templat versi lama yang bisa dibangun ulang tanpa data sesi. Uji dari clone bersih dan cocokkan skor pada input yang memiliki hash sama.
3. **Perkuat validasi pola langka.** Tambah contoh positif dan negatif untuk Triple, kedua Head & Shoulders dan Triangle. Bekukan data uji baru, minta dua penilai manusia bekerja terpisah, lalu laporkan presisi, recall dan seluruh regresi per pola. Pisahkan sampel acak dan pilihan.
4. **Perluas cakupan setelah hasil harian stabil.** Data intrahari tersedia di riset. Dukungan produk untuk interval lain dan aset lain masih memerlukan perubahan kontrak, kalender, definisi horizon dan tes. Batas saat ini 1.461 hari per permintaan.
