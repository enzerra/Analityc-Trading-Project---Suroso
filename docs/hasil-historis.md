# Seberapa sering harga bergerak sesuai pola?

BackSketch 3.1.5 · SOL/USD harian · 1 Januari 2022 hingga 31 Desember 2025 · [Hasil 18 pola](historis-3.1.5.csv)

## Membaca contoh Resistance Rejection

Pada cakupan **Semua temuan** dan evaluasi **14 hari**, mesin menemukan 86 kejadian. Harga penutupan 14 hari kemudian lebih rendah pada 45 kejadian, lebih tinggi pada 40 kejadian dan sama pada 0 kejadian. Satu tanggal evaluasi berada di luar periode. Jadi **45 dari 85 kejadian yang bisa dinilai sesuai arah turun (52,94%)**.

Untuk melihat pembandingnya, gunakan seluruh tanggal dengan riwayat yang cukup untuk metode tersebut dan harga penutupan pada hari evaluasi. SOL juga turun pada 711 dari 1.385 tanggal itu (51,34%). Selisihnya +1,61 poin persentase, dihitung sebelum pembulatan. Pembanding mencakup tanggal dengan maupun tanpa pola.

| Pola dan arah | Hari | Sesuai / diuji | Persentase | Belum dinilai | Seluruh hari layak uji | Selisih (poin) |
|---|---:|---:|---:|---:|---:|---:|
| Support Bounce · naik | 7 | 44 / 111 | 39,64% | 0 | 48,13% | −8,49 |
| Support Bounce · naik | 14 | 51 / 111 | 45,95% | 0 | 48,59% | −2,65 |
| Support Bounce · naik | 30 | 52 / 107 | 48,60% | 4 | 49,45% | −0,85 |
| Resistance Rejection · turun | 7 | 50 / 85 | 58,82% | 1 | 51,87% | +6,96 |
| Resistance Rejection · turun | 14 | 45 / 85 | 52,94% | 1 | 51,34% | +1,61 |
| Resistance Rejection · turun | 30 | 36 / 84 | 42,86% | 2 | 50,55% | −7,69 |

## Menelusuri kejadian

Buka `.local/methods-315/BackSketch.html`. Pilih **Support / Resistance** lalu klik **Resistance Rejection**. Pilih **Tidak sesuai** pada filter grafik. Pada 22 Maret 2022, misalnya, harga penutupan sebesar USD 90,50. Pada 5 April 2022 harga menjadi USD 126,61. Kenaikan 39,90% tersebut berlawanan dengan arah turun yang diuji. Klik lagi nama pola untuk kembali ke kedua arah. Filter grafik hanya mengubah contoh yang terlihat. Jumlah di atas grafik tetap mencakup semua hasil untuk pola dan cakupan yang dipilih.

- **Semua temuan** memakai kebutuhan riwayat masing-masing metode. Temuan tanpa harga evaluasi masuk kolom belum dinilai dan tidak memengaruhi persentase.
- **Hari yang sama** membatasi hasil pada tanggal yang memiliki cukup riwayat bagi seluruh metode terpilih serta harga evaluasi yang tersedia. Opsi ini muncul saat membandingkan beberapa metode. Satu hari yang kosong dalam data SOL/USD, 23 Mei 2022, memutus riwayat beruntun.
- **Arah yang diuji** adalah hipotesis metode. Grafik menampilkan harga aktual pada tanggal konfirmasi D dan penutupan tepat D + 7, 14 atau 30 hari kalender UTC. Pergerakan harus melebihi ambang minimum. Jika ambangnya 1%, kenaikan tepat 1% masuk hitungan naik tetapi belum memenuhi syarat keberhasilan.
- **Sampel kecil** ditandai bintang bila ada 1–29 evaluasi. Tanda — berarti tidak ada evaluasi. Pada 14 hari, misalnya, Triple Bottom hanya muncul sekali dan Triple Top tidak muncul. Hindari menarik kesimpulan umum dari jumlah itu.

Sejumlah kejadian berdekatan dapat berbagi hari pengamatan. Selisih terhadap pembanding bersifat deskriptif. Hasil ini tidak membuktikan pengaruh pola atau keuntungan transaksi. Kesesuaian bentuk pola terhadap label visual diuji [secara terpisah](../research/labels18/holdout315/README.md).

## Membuat ulang laporan

Jalankan dari root proyek yang sudah disiapkan di Windows.

```powershell
.\backsketch.ps1 demo-methods -Horizons 14,7,30
Invoke-Item -LiteralPath .\.local\methods-315\BackSketch.html
```

File `historis.csv` di folder yang sama memuat 108 baris untuk 18 pola, tiga horizon dan dua cakupan. Setiap horizon menguji ulang kejadian yang sama. Jangan menjumlahkan baris antarhorizon atau antarcakupan sebagai kejadian baru.

| Kolom | Arti |
|---|---|
| `pattern`, `direction`, `scope` | Nama aturan, arah dan cakupan `full` atau `common` |
| `found`, `evaluated`, `unresolved` | Jumlah temuan, yang bisa dinilai dan yang belum bisa dinilai |
| `up`, `down`, `flat` | Gerak aktual, tanpa ambang minimum |
| `correct`, `incorrect`, `success_pct` | Sesuai atau tidak sesuai syarat dan persentase dari yang bisa dinilai |
| `baseline_hits`, `baseline_days`, `baseline_pct` | Hasil untuk arah, ambang, cakupan dan horizon yang sama pada seluruh hari layak uji |
| `difference_pp` | Persentase keberhasilan pola dikurangi persentase pembanding sebelum pembulatan |

Persentase dan selisih tanpa penyebut tersedia dibiarkan kosong dalam CSV. Untuk membuat percobaan terpisah gunakan folder keluaran lain.

```powershell
.\backsketch.ps1 demo-methods -Methods support -Direction bearish -Horizons 14 -Minimum 1 -OutputFolder .local\resistance-1pct
```
