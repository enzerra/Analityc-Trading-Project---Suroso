# HS-08 · Protokol penilaian kualitas

Dirancang 15 Desember 2026 WIB pada basis kode d28642e. Tujuan pengguna adalah memakai timing HS-07 dan filter HS-06, lalu meningkatkan precision, recall dan F1 menjadi minimal 85%, 80% dan 82% serentak per jenis. Seluruh rumus skor di sini merupakan hipotesis tim. Pekerjaan terbatas pada riset, tanpa mengubah baseline, definisi label atau aplikasi.

## Urutan pengujian

1. Bekukan sumber data, fitur, grid dan urutan seleksi. Uji komponen manual dan sintetis, termasuk gap, cutoff, seri dengan harga yang diubah skalanya, tie, duplikasi, penguncian kepala dan perubahan suffix. Kueri eksternal dan self-match sketsa tidak berlaku pada classifier bawaan.
2. Gunakan hanya 88 grafik development v2 sebelum 1 Juni 2024 untuk pemilihan parameter. Sebelum perancangan, distribusi kandidat development serta hasil HS-07 sudah diperiksa. Ulang pemilihan dengan mengeluarkan satu aset bergantian. Kunci satu profil bersama, kode, identitas data dan parameter sebelum replay. Profil induk pernah memakai development. Pengujian ini hanya mengukur stabilitas seleksi tambahan.
3. Bandingkan terutama pada [59 grafik HS-07](../hs07/panel.csv) menggunakan label dan tanggal sama, seed 707. Jalankan juga panel v2 test + 314 dari HS-06 secara lengkap, 184 grafik termasuk 59 grafik tadi. Panel penuh menguji sensitivitas pada penambahan negatif. Jangan menjumlahkan kedua panel. Gunakan hanya snapshot lama yang pernah terekspos. Tidak ada uji final atau data independen. Pisahkan stress sintetis `cases(151209, count=3)` dari pasar.
4. Setiap grafik memuat 38 candle harian tertutup Coinbase USD tanpa gap dan memiliki satu hari acuan D. Hitung keputusan tepat pada D untuk setiap jenis, tanpa toleransi tanggal. Label ragu dikeluarkan per jenis. Jangan memakai arah sesudah D. SHA-256, verifikasi batch, identitas label, kronologi dan pemeriksaan irisan aset-hari wajib. Bandingkan ulang keputusan HS-07 dan kontrol terhadap arsip sebelumnya. Profil tidak boleh diubah setelah melihat hasil pembanding.
5. Laporkan TP, FP, FN, TN, precision, recall, F1 tanpa pembulatan saat menentukan ambang, interval Wilson 95% untuk dua proporsi pertama, kasus berubah, serta jumlah positif yang punya kandidat pada setiap tahap. Ukur lag dari tembus mentah sampai konfirmasi. Uji prefix dan suffix pada seluruh sinyal dua versi di 59 grafik. Ukur waktu median dan p95 untuk batch itu selama 10 putaran bergantian setelah satu pemanasan.

## Varian dan batas cakupan

- **HS-07** asli memakai profil yang terkunci. **Mix** ialah kontrol `timing` lama, yaitu hasil `hs07.retimed` dengan `hs06.select`. Pertahankan band 0,50, tunggu maksimal satu candle, ambang HS-06 per jenis dan pengecualian retracement pada jalur Inverse lama. Tidak menerima kandidat yang gagal seluruh jalur filter.
- **Rank** mengganti prioritas cabang dengan peringkat skor pada kandidat unik yang lolos timing dan filter, tanpa ambang skor. **HS-08** memakai peringkat ini dan ambang pilihan development. Satukan lima pivot identik. Hanya kepala yang belum terkunci boleh dipilih, maksimal satu sinyal per jenis per tanggal. Jika skor sama, utamakan kualitas geometri swing lama lalu urutan tanggal pivot terbesar. Kepala dan jenis yang sudah keluar tidak boleh digunakan kembali.
- **Wide** merupakan diagnosis terpisah dengan profil kualitas HS-08 yang sama. Tambahkan pivot dari pembalikan close mentah dan periksa semua jarak puncak yang tersedia di jendela. Pertahankan toleransi lembah, keseimbangan, timing dan filter. Skala mentah tidak menyumbang suara ke skor dukungan. Jangan mempromosikan diagnosis ini lewat hasil pembanding.
- [Arsip HS-07](../hs07/decisions.csv) sudah memperlihatkan batas atas recall dengan kandidat yang sama, 10/13 HS dan 12/16 Inverse sebelum filter. Skor tidak dapat memulihkan pola yang tidak mencapai tahap ini. Jangan mengurangi jumlah positif atau memindahkan tanggal demi target.

## Komponen skor

Skor antara 0 dan 100 mengurutkan bentuk. Tidak ada interpretasi probabilitas. Gunakan hanya prefix sampai konfirmasi. `clip` membatasi nilai ke [0,1].

| Komponen | Rumus | Seimbang | Bentuk | Stabilitas |
|---|---|---:|---:|---:|
| Bentuk | Rerata clip(clarity) dan clip(1 − 2 × skew) | 20 | 35 | 20 |
| Waktu | Rasio durasi lebih pendek terhadap yang lebih panjang dari bahu ke kepala | 20 | 15 | 30 |
| Kebersihan | Rerata efisiensi jalur dan 1 − retracement maksimum aktual | 20 | 15 | 15 |
| Tren | clip(lead / 0,75) | 15 | 15 | 10 |
| Tembus | clip(gap akhir / (2 × zona HS-07)) | 10 | 10 | 5 |
| Dukungan | Banyaknya skala swing asli yang mendukung lima pivot tersebut dibagi 3 | 15 | 10 | 20 |

Efisiensi jalur ialah rerata lima rasio jarak absolut antartitik terhadap total perubahan absolut close dalam ruas, termasuk bahu kanan sampai D. Ruas dengan lintasan datar mendapat nol. Retracement dihitung dari harga aktual juga untuk Inverse lama, terpisah dari izin filter. Nilai akhir ialah jumlah komponen dikalikan bobot kolomnya.

Uji ketiga bobot dengan ambang 0 dan 40 sampai 80 berjarak 5. Maksimalkan rasio terendah dari enam metrik terhadap target, kemudian minimum F1, minimum precision, TP total, dan FP lebih sedikit. Jika tetap seri pilih ambang lebih rendah untuk melindungi recall, lalu urutan bobot tabel. Ambang nol sah bila tidak ada bukti manfaat penolakan tambahan. Bila hasil Rank dan HS-08 sama, laporkan apa adanya.
