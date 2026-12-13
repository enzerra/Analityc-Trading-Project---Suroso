# T41 · Penilaian visual SOL/USD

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
