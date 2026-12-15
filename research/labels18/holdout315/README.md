# Deteksi 18 pola · Konfirmasi versi 3.1.5

14 Desember 2026 · [Protokol](PROTOCOL.md) · [Jawaban terkunci](pilot.json) · [Manifest](manifest.json) · [Seluruh skor](comparison.csv) · [Kasus yang salah di 3.1.3 atau 3.1.5](cases.csv)

**Pada 192 grafik pilihan baru, 3.1.5 menemukan 94 dari 114 pola positif dengan 7 sinyal keliru.** Pada 32 grafik acak hasilnya 7 dari 16 dengan 1 sinyal keliru. Kedua kelompok membaik dibandingkan 3.1.3 pada panel ini. Pada dua set uji sebelumnya jumlah sinyal keliru di kelompok pilihan meningkat. Pola langka masih memerlukan lebih banyak contoh dan penilai independen.

Buka `.local/datasets/holdout315/Audit.html` untuk menelusuri 54 keputusan pada 50 grafik. Pilih **Kesalahan baru** untuk melihat lima keputusan yang memburuk dibandingkan 3.1.3. Gunakan `.local/datasets/holdout315/pilot/Lihat.html` untuk semua 224 grafik, termasuk yang meragukan. Keduanya dapat dibuka tanpa jaringan di komputer pengujian.

## Bukti dan batasan

Dua panel tambahan memakai data harian Coinbase Exchange dalam USD selama 1 Juni 2024 hingga 30 November 2026 UTC. [Panel pertama](../holdout314/PROTOCOL.md) memuat 336 grafik dari 56 aset. Panel konfirmasi memuat 224 grafik dari 40 aset lain. Seluruh 96 aset ini terpisah dari 78 aset [pilot v2](../v2/README.md). Setiap grafik berisi 38 hari berturut-turut hingga hari D tanpa pengulangan candle pada aset yang sama. Satu aset dapat muncul pada beberapa tanggal.

Satu AI yang juga mengembangkan mesin menilai grafik sesuai [panduan visual](../PROTOCOL.md). Identitas aset, tanggal, keluaran detektor dan harga setelah D disembunyikan. Jawaban setiap panel dikunci sebelum membandingkan versi. **Belum ada konsensus penilai manusia independen.** Hasil mengukur kesesuaian bentuk pada hari D. Angka ini tidak mengukur peluang harga naik, turun, atau laba.

3.1.4 menurunkan jumlah pola terlewat pada panel pertama, tetapi menaikkan jumlah sinyal keliru. Setelah melihat hasil itu, pengembangan dilanjutkan dengan pemeriksaan bentuk yang lebih ketat. Angka 3.1.5 pada panel pertama bersifat deskriptif. Hanya panel kedua yang masih baru saat aturan 3.1.5 dibekukan. Aturan dipertahankan sesudah uji tersebut, termasuk ketika hasil per pola memburuk.

## Konfirmasi pada 40 aset baru

Grafik pilihan memperbanyak kandidat melalui peringkat bentuk kasar, lalu menanyakan kedua arah dalam satu keluarga. Grafik acak menanyakan semua 18 pola. Dari 960 pertanyaan ada 130 jawaban positif, 774 negatif dan 56 ragu. Sebanyak 35 jawaban ragu pada pilihan dan 21 pada acak dikeluarkan dari skor, begitu pula pola yang tidak ditanyakan.

| Sampel | Versi | TP | FP | FN | TN | Presisi | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Pilihan | 3.1.3 | 86 | 9 | 28 | 226 | 90,53% | 75,44% | 82,30% |
| Pilihan | 3.1.4 | 94 | 9 | 20 | 226 | 91,26% | 82,46% | 86,64% |
| Pilihan | 3.1.5 | 94 | 7 | 20 | 228 | 93,07% | 82,46% | 87,44% |
| Acak | 3.1.3 | 6 | 2 | 10 | 537 | 75,00% | 37,50% | 50,00% |
| Acak | 3.1.4 | 8 | 1 | 8 | 538 | 88,89% | 50,00% | 64,00% |
| Acak | 3.1.5 | 7 | 1 | 9 | 538 | 87,50% | 43,75% | 58,33% |

TP menghitung pola yang ditemukan dengan benar, FP sinyal keliru, FN pola terlewat dan TN penolakan tepat. Presisi adalah bagian sinyal yang sesuai label. Recall adalah bagian pola positif yang ditemukan. F1 adalah rata-rata harmonik keduanya. Baris mikro menghitungnya dari jumlah keputusan, tanpa merata-ratakan skor per pola. Pada sampel acak hanya ada 16 contoh positif. Tiga belas di antaranya merupakan pantulan support atau penolakan resistance.

### Seluruh pola pada 192 grafik pilihan

Panah menunjukkan perubahan 3.1.3 ke 3.1.5. Angka positif mengikuti label visual. Rincian per pola pada sampel acak dan pilihan tersedia di [comparison.csv](comparison.csv).

| Pola | Positif | Ditemukan (TP) | Terlewat (FN) | Keliru (FP) |
|---|---:|---:|---:|---:|
| Double Bottom | 7 | 5 → 5 | 2 → 2 | 0 → 0 |
| Double Top | 5 | 5 → 5 | 0 → 0 | 0 → 0 |
| Inverse Head & Shoulders | 4 | 1 → 2 | 3 → 2 | 1 → 1 |
| Head & Shoulders | 2 | 0 → 0 | 2 → 2 | 0 → 0 |
| Support Bounce | 4 | 3 → 4 | 1 → 0 | 3 → 2 |
| Resistance Rejection | 9 | 7 → 7 | 2 → 2 | 1 → 1 |
| Resistance Breakout | 7 | 6 → 6 | 1 → 1 | 0 → 0 |
| Support Breakdown | 7 | 6 → 7 | 1 → 0 | 1 → 1 |
| Bullish Retest | 5 | 4 → 4 | 1 → 1 | 0 → 0 |
| Bearish Retest | 3 | 2 → 2 | 1 → 1 | 0 → 0 |
| Ascending Triangle | 10 | 7 → 7 | 3 → 3 | 1 → 2 |
| Descending Triangle | 8 | 5 → 6 | 3 → 2 | 0 → 0 |
| Triple Bottom | 4 | 3 → 2 | 1 → 2 | 2 → 0 |
| Triple Top | 7 | 1 → 5 | 6 → 2 | 0 → 0 |
| Bullish Engulfing | 8 | 7 → 8 | 1 → 0 | 0 → 0 |
| Bearish Engulfing | 8 | 8 → 8 | 0 → 0 | 0 → 0 |
| Bullish Pin Bar | 8 | 8 → 8 | 0 → 0 | 0 → 0 |
| Bearish Pin Bar | 8 | 8 → 8 | 0 → 0 | 0 → 0 |

### Kasus yang perlu diperiksa

- **Triple Bottom** pada PNG tanggal 23 Agustus 2025. Tiga dasar pada 6, 12 dan 19 Agustus diikuti sumbu bawah 0,13268 pada 22 Agustus. Nilai tersebut masih menyentuh zona hingga 0,13289. Mesin menghitungnya sebagai kunjungan tambahan sehingga menolak pola. Penilai visual menerima pola. Dua sinyal keliru lama pada LQTY dan METIS tersaring.
- **Inverse Head & Shoulders** pada OSMO tanggal 16 Maret 2026 berhasil ditemukan. JTO dan ONDO tetap terlewat. INV tetap memberi sinyal keliru. Pada uji v2 sebelumnya 3.1.5 melewatkan seluruh 10 contoh positif, dibanding 9 pada 3.1.3.
- **Triangle** turun pada ILV tanggal 30 Mei 2025 berhasil ditemukan. Untuk segitiga naik, satu sinyal keliru pada OSMO tersaring tetapi dua sinyal keliru baru muncul pada MDT dan PNG.
- **Triple Top** pada QI tanggal 25 Oktober 2024. Penutupan 0,012281 berada 0,000069 di bawah 0,01235. Aturan penembusan baru meminta jarak di atas 0,0000735. Pada panel ini ada lima contoh lain yang sebelumnya terlewat dan berhasil ditemukan.

## Pengujian ulang pada data yang sudah pernah dilihat

| Sampel | Versi | TP | FP | FN | TN | Presisi | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Panel pertama, pilihan | 3.1.3 | 101 | 9 | 52 | 361 | 91,82% | 66,01% | 76,81% |
| Panel pertama, pilihan | 3.1.4 | 117 | 25 | 36 | 345 | 82,39% | 76,47% | 79,32% |
| Panel pertama, pilihan | 3.1.5 | 117 | 17 | 36 | 353 | 87,31% | 76,47% | 81,53% |
| Panel pertama, acak | 3.1.3 | 14 | 5 | 13 | 808 | 73,68% | 51,85% | 60,87% |
| Panel pertama, acak | 3.1.4 | 18 | 7 | 9 | 806 | 72,00% | 66,67% | 69,23% |
| Panel pertama, acak | 3.1.5 | 16 | 6 | 11 | 807 | 72,73% | 59,26% | 65,31% |
| Uji v2, pilihan | 3.1.3 | 165 | 13 | 64 | 517 | 92,70% | 72,05% | 81,08% |
| Uji v2, pilihan | 3.1.5 | 181 | 17 | 48 | 513 | 91,41% | 79,04% | 84,78% |
| Uji v2, acak | 3.1.3 | 2 | 7 | 3 | 555 | 22,22% | 40,00% | 28,57% |
| Uji v2, acak | 3.1.5 | 3 | 5 | 2 | 557 | 37,50% | 60,00% | 46,15% |

## Perubahan pada sembilan keluarga

- **Double dan Head & Shoulders** memeriksa tinggi formasi dan jarak penembusan. Pencarian bahu mengizinkan perbedaan durasi, lalu memeriksa keseimbangan, tinggi kepala dan jarak kedua bahu dari garis leher.
- **Support dan resistance** memeriksa arah kedatangan, reaksi penutupan dan sumbu yang melewati zona. **Breakout dan breakdown** memerlukan penutupan yang cukup jauh. **Retest** memeriksa pasangan titik yang memenuhi syarat dan hanya menerima percobaan pertama dalam tujuh hari.
- **Triangle** mengevaluasi pasangan titik bergantian meski ada ayunan kecil di tengah. Garis miring harus bertahan, sumbu tidak boleh menyimpang terlalu jauh dan harga harus menembus sebelum kedua garis bertemu.
- **Triple** mencari tiga kunjungan ke zona yang sama. Kedua ayunan pemisah diukur dari ekstrem sebenarnya, kemudian diperiksa jarak waktu, besar pergerakan dan penembusan pertama.
- **Engulfing** dapat mengikuti tren lima penutupan atau dua gerakan berturut-turut menuju ekstrem lokal. **Pin Bar** memerlukan badan yang terlihat dan sumbu dominan minimal 65% dari rentang harian.

Aturan ada di [presets.py](../../../apps/api/app/engine/presets.py), [swings.py](../../../apps/api/app/engine/swings.py) dan [matching.py](../../../apps/api/app/engine/matching.py). Mesin 3.1.5 memakai profil `ohlc-6`. Versi sebelumnya tersedia untuk pemutaran ulang.

## Menjalankan ulang

Dari root proyek, gunakan lingkungan Python API dan PostgreSQL lokal. Pengujian ulang memakai templat yang sama dari `.local/methods/audit.json` demo 3.1.3 dan skema `backsketch_methods`. Simpan keduanya. Bila data panel belum tersedia, jalankan `fetch` lalu `pilot` sebagai pengganti `verify` untuk setiap panel pada pemakaian pertama. Data mentah disimpan lokal dan diperiksa terhadap hash [panel pertama](../holdout314/inputs.json) dan [panel konfirmasi](inputs.json).

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
foreach ($panel in "314","315") {
    & $py -m dataset.holdout314 verify --panel $panel
    foreach ($version in "3.1.3","3.1.4","3.1.5") {
        & $py -m scripts.benchmark18 --holdout $panel --version $version
    }
}
Pop-Location
.\backsketch.ps1 demo-methods -Horizons 14,7,30
```

Hasil mesin per keputusan ada di `.local/datasets/holdout315/benchmark-315/details.csv`. Hilangkan opsi `--holdout` untuk [dataset v2](../v2/README.md). Pengujian memulai setiap grafik dengan 38 hari yang sama, menggunakan DTW ambang 85 untuk Double dan Head & Shoulders, dan hanya menghitung konfirmasi tepat pada D. Pemindaian riwayat panjang bisa berbeda.

Demo SOL/USD 2022–2025 pada port 8101 menghasilkan 513 pasangan pola dan tanggal konfirmasi yang unik, sama untuk horizon 7, 14, dan 30 hari. Sebanyak 436 ada pada kedua versi, 77 baru dan 61 sinyal lama tidak muncul lagi. Perubahan tersebut belum dilabeli satu per satu untuk SOL. Buka `.local/methods-315/BackSketch.html` untuk hasil lengkap. API utama port 8100 tetap memakai konfigurasi terpisah.
