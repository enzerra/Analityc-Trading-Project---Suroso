# Penilaian buta SOL/USD harian

**Belum ada konsensus manusia.** Pada 15 Desember 2026 satu penilai AI meninjau grafik tanpa melihat keluaran detektor, kode deteksi atau label lama. Penilai mengetahui angka agregat historis dari permintaan penelitian dan mengikuti [panduan visual](../../labels18/PROTOCOL.md). Ini merupakan pilot untuk menguji prosedur dan mengukur kesepakatan dengan satu penilai. Jangan gunakan jawaban ini untuk memilih parameter atau menyatakan target kualitas tercapai.

## Pemilihan dan urutan

Sumber lokal `.local/datasets/v4/coinbase_SOL_USD_1d/candles.npz` memasok OHLC asli, volume dan waktu tutup. Tanggal D selalu tanggal buka UTC. Jendela berisi D dan 37 hari sebelumnya. Volume harus positif. Periksa urutan, duplikasi, batas UTC dan geometri OHLC. Lewati jendela tidak lengkap tanpa mengisi celah. Data 8 Mei 2026 hilang sehingga D pertama yang memenuhi syarat sejak 1 Juni adalah 15 Juni.

| Nomor grafik | Pemilihan D | Valid | Tidak valid | Ragu |
|---|---|---:|---:|---:|
| 1–30 | Sampel tanpa pengembalian dengan Python 3.12 `Random(316).sample`, 15 Juni–24 September 2026 | 21 | 499 | 20 |
| 31–60 | Semua hari 1–30 November 2026 | 13 | 513 | 14 |

Blok November menggunakan histori sejak 25 September sehingga kedua kelompok tidak berbagi candle. Setiap kelompok memiliki jendela yang saling tumpang tindih. Karena itu 60 grafik dan 1.080 penilaian tidak independen secara statistik. Sebagian konteks Juni mendahului periode uji. Tidak ada pemilihan berdasarkan pola. Hanya tujuh jenis memperoleh contoh positif, termasuk 15 support bounce dan satu support breakdown. Recall jenis lain belum terukur.

Setelah mengunci sampel, penilai membuka grafik menurut urutan waktu dan menjawab semua pola sebelum membuka grafik berikutnya. Gambar hanya menampilkan 38 candlestick, garis penutupan, nomor candle, dan OHLC dua candle terakhir. Harga ditampilkan relatif terhadap pembukaan pertama yang disetarakan dengan 100. Tidak ada nama aset, tanggal, garis metode, pivot otomatis, atau candle sesudah D.

## Format dan batas bukti

[pilot.json](pilot.json) berisi satu baris per grafik. Urutan 18 pertanyaan mengikuti `dataset.sample18.RULES`. Setiap tanda dipilih secara eksplisit. `+` berarti valid, `-` berarti syarat keluarga pola tidak terpenuhi pada D dan `?` berarti ragu. Nomor candle dan alasan mengikuti setiap tanda positif atau ragu sesuai urutan. Penolakan menggunakan alasan baku per keluarga. [ai.json](ai.json) memetakan jawaban ke tanggal. Untuk hasil positif, awal adalah titik pertama yang ditandai dan akhir adalah D. Untuk jawaban negatif, tanggal awal dan akhir menunjukkan seluruh rentang pemeriksaan. Pivot menyimpan tanggal buka, termasuk candle konfirmasi bila ditandai. Waktu konfirmasi hanya diberikan untuk jawaban valid dan selalu tengah malam UTC berikutnya.

Saat pemeriksaan manual, penilai menemukan kemungkinan salah baca support pada grafik 6 setelah membuka grafik berikutnya. Dasar sekitar candle 33 tampak jauh di bawah sumbu candle 38. Jawaban awal tetap tercatat. Minta adjudikasi terpisah setelah dua penilai manusia mengunci jawaban mereka. Batas zona dan ukuran badan kecil juga membuka ruang perbedaan antarpenilai.

| Objek sebelum penghitungan skor | SHA-256 |
|---|---|
| Sampel OHLC dan pemetaan tanggal | `362f964cd83d5cb50a297306c489e9f770e015cbc4a2a25a4b1b97fd56105f36` |
| Jawaban asli `pilot.json` | `f606d8d75c8d97df7edc12e6fb616fbfd27610f4c965a3e91bfc0e0ece7b7116` |
| Label AI `ai.json` | `131822f2b15b7c6a707ea86b4fd9db792dfc6dff71fd289645fd83410932fcf2` |

## Dua penilai manusia

Dari `apps/api`, gunakan lingkungan pengembangan terkunci dengan NumPy dan Pillow.

```powershell
uv run --frozen python -m scripts.blind316 prepare
uv run --frozen python -m scripts.blind316 pilot
uv run --frozen python -m pytest tests/test_blind316.py -q
```

1. Pisahkan `.local/recognition316/blind/A.html` dan `B.html`. Masing-masing penilai hanya menerima satu berkas HTML mandiri di lingkungan terpisah. Jangan berikan README ini, jawaban, hasil deteksi atau akses repositori. Gunakan panduan dalam formulir. Berkas memuat seluruh gambar untuk penggunaan luring. Kemandirian penilai dan larangan melihat ke depan perlu diawasi penyelenggara.
2. Setiap penilai memilih pola dan status, menandai pivot dengan klik grafik atau mengetik nomor, menentukan awal serta mengisi alasan. Candle akhir selalu 38. Simpan setiap penilaian. Grafik yang sudah dikunci tidak dapat dibuka kembali lewat formulir. Progres disimpan lokal bila peramban mengizinkan. Unduh setelah selesai. Jika ada pertanyaan kosong, biarkan tanpa label.
3. Simpan kedua unduhan akhir dalam folder privat di atas. Impor sekali untuk tiap penilai dan catat hash sebelum menyatukan jawaban. Perintah akan menolak penimpaan bila hasil berbeda. Pembatasan ini membantu audit dan tidak mengautentikasi identitas penilai.

```powershell
uv run --frozen python -m scripts.blind316 lock ../../.local/recognition316/blind/jawaban-A.json
uv run --frozen python -m scripts.blind316 lock ../../.local/recognition316/blind/jawaban-B.json
uv run --frozen python -m scripts.blind316 consensus
uv run --frozen python -m recognition316.human
```

Perintah terakhir menggunakan hasil `recognition316.evaluate` dari pemindaian awal. Jalankan sesudah kedua penilai selesai. Periksa `.local/recognition316/blind/metrics-human.csv` serta `pairs-human.csv`. Sel tanpa konsensus dikeluarkan dari skor dan jawaban AI tidak digunakan sebagai pengganti.

Hanya status tegas yang sama untuk identitas grafik dan jenis pola yang sama masuk `consensus.json`. Kedua alasan dan set pivot tetap tersimpan dalam `evidence` untuk adjudikasi. Laporkan jumlah ragu, tidak dijawab dan berbeda secara terpisah dari hasil yang bisa dinilai. Jangan masukkan sumber AI atau otomatis ke dalam konsensus manusia. Penilaian ini menguji bentuk pada D dan tidak mengukur hasil transaksi.
