# BackSketch | Membandingkan sketsa dan metode bawaan

Demo lokal ini menambahkan sketsa ke laporan metode 3.1.5. Sketsa dan sembilan metode memakai candle SOL/USD 1D, periode, batas perubahan minimum dan horizon dari file audit yang sama. Jalur sketsa bersifat eksperimental. Engine default, API 8100, API metode 8101, database dan berkas laporan statis tetap menggunakan kontrak lama.

## Menjalankan demo

Setelah [setup Windows](../README.md#windows-dengan-powershell), buka PowerShell di root repo. Jika laporan `.local/methods-315/audit.json` sudah tersedia, langsung jalankan perintah kedua. Pembuatan laporan baru dapat memakai kredit CoinGecko.

```powershell
.\backsketch.ps1 demo-methods -Horizons 14,7,30
.\backsketch.ps1 demo-draw
```

Buka [demo sketsa](http://127.0.0.1:8102/) dan biarkan terminal aktif. Tekan Ctrl+C untuk menghentikannya. Untuk laporan di folder lain gunakan `.\backsketch.ps1 demo-draw -OutputFolder .\.local\nama-folder`. Tanpa argumen, demo mencari `.local/methods-315` lalu `.local/tes-asli-315`. Nama folder terpilih tampil di terminal. Periksa periode di halaman sebelum membandingkan hasil.

Alternatif dari `apps/api` dengan environment terkunci dan hasil audit lokal yang sudah ada.

```sh
uv run --locked python -m scripts.draw_demo --audit ../../.local/methods-315/audit.json
```

## Mencoba sketsa

1. Pilih arah **Naik** atau **Turun** dan horizon yang tersedia. Pilihan arah hanya memengaruhi evaluasi setelah deteksi.
2. Klik minimal lima titik berurutan dari kiri ke kanan atau tarik satu garis. **Contoh W** dan **Contoh M** menyediakan bentuk sintetis. Gunakan **Urungkan** untuk menghapus titik terakhir.
3. Klik **Cari pola**. Baris sketsa muncul bersama metode bawaan. Mengedit gambar membatalkan hasil sketsa sebelumnya. Mengubah horizon atau arah memakai deteksi yang sama. **Kedua arah** hanya menampilkan metode bawaan supaya satu sketsa tidak dihitung dua kali.
4. Lihat penutupan harian dan garis oranye sketsa pada grafik. Garis sketsa dinormalisasi ke rentang close selama pola. Tanggal D adalah tanggal candle terakhir. Sinyal baru tersedia pukul 00.00 UTC pada D+1. Evaluasi memakai close D dan close D+H. Target di luar periode atau hilang diberi status belum dinilai.
5. Gunakan **Hari yang sama** untuk membatasi evaluasi pada kalender bersama metode bawaan. Sketsa hanya masuk bila seluruh tanggal itu juga punya cukup riwayat untuk sketsa. Pilih **Semua temuan** untuk melihat seluruh sinyal termasuk yang belum bisa dievaluasi.

## Kontrak integrasi

- [Demo Python](../apps/api/scripts/draw_demo.py) memverifikasi checksum, tanggal, candle tertutup dan hasil audit sebelum menampilkan halaman. Demo mendengarkan hanya pada loopback. Sketsa dikirim ke proses lokal, diproses di memori dan tidak ditulis ke database atau ke audit. File audit, harga mentah, gambar, kredensial dan arsip pribadi tetap di luar Git.
- [Adapter sketsa](../research/hybrid/draw.py) menerima koordinat layar ternormalisasi. Nilai x meningkat ketat dan y dibalik ke orientasi harga. Panjang input 5–512 titik. Setelah penyederhanaan, sembilan batas ruas termasuk kedua ujung memakai Pilot 0.4c dengan filter global dan lokal. Bentuk lain mengikuti fallback Pilot 0.4. Rentang kosong memutus riwayat. Tidak ada pencarian parameter saat demo berjalan.
- Scoring memakai Qetch-inspired, PIP-ED5 dan Structural Validation. Bobot Hybrid 50/30/20. Hybrid dan Support minimal 0,85. Mulai 21 candle diperlukan bukti berulang. Temporal Deduplication mempertahankan sinyal terdahulu. Formulasi terinspirasi [referensi Qetch berlisensi MIT](https://github.com/huda-lab/qetch/tree/42193ccad9bc85cceff3bc854a103d5aecfeaca0). Implementasi proyek membandingkan 17 sampel per ruas, memakai penalti durasi serta amplitudo, dan menggabungkan skor PIP serta struktur.
- [Evaluator yang sama](../apps/api/app/engine/evaluate.py) menghitung hasil per arah. Perubahan yang tepat di batas minimum masuk kategori tidak sesuai menurut aturan demo 3.1.5. Angka kemiripan tidak mengukur peluang untung. Satu pola yang muncul di beberapa horizon tetap satu kejadian. Sketsa yang meniru chart yang sudah dilihat hanya layak untuk eksplorasi.
- Profil dibaca dari parameter tersimpan 0.3, 0.4 dan 0.4b. Repositori menyertakan modul Python yang diperlukan demo. Lampiran privat dan panel eksperimen lama tidak diperlukan untuk menjalankannya.

## Pemeriksaan

Dari `apps/api` dengan PostgreSQL lokal untuk fixture metode, jalankan `uv run --locked python -m pytest -q tests/test_draw_demo.py tests/test_methods_demo.py tests/test_methods_api.py`. Tes memakai input sintetis, memeriksa sembilan metode, arah, gap, target hilang, perubahan suffix, validasi snapshot dan isolasi sketsa.
