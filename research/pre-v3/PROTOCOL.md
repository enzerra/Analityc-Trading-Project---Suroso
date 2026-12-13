# BackSketch - protokol riset sebelum perbandingan

13 Desember 2026 | basis kode 45df83b | eksperimen terpisah, tanpa perubahan aplikasi

## Hipotesis dan literatur

Deteksi kejadian SOL/USD pada penutupan D, pencarian bentuk sketsa, dan arah setelah D+14 adalah tiga tugas terpisah. Prioritas pertama adalah pengenalan kejadian yang dapat dijelaskan. Sinyal perlu menunjukkan titik balik asli dan penutupan yang pertama melintasi garis leher. Jangan mengganti pilihan arah pengguna. Sesuai PRD, AI prediktif tetap di luar fungsi inti.

- Giorgino, JSS 31(7), bagian 3.4, https://doi.org/10.18637/jss.v031.i07 mendukung batas distorsi temporal. Pertahankan DTW terbatas dan kendali MAE.
- Mannino & Abouzied, CHI 2018, https://github.com/huda-lab/qetch mendukung pengujian pada sketsa manusia yang mengalami distorsi lokal. Gunakan hanya koordinat dari delapan tugas pada lembar Valid di SketchesInfo.xlsx. Ini rancangan evaluasi sendiri.
- Fu dkk., 2007, https://doi.org/10.1016/j.engappai.2006.07.003 dan Lo dkk., 2000, https://doi.org/10.3386/w7613 merupakan rujukan konseptual yang ditelusuri melalui sumber sekunder https://github.com/wwsscc/CSCI653 . Naskah asli keduanya belum terverifikasi langsung. Periksa contoh implementasi terbuka untuk PIP dan directional change di https://github.com/neurotrader888/TechnicalAnalysisAutomation . Hindari menetapkan kejadian mundur ke tanggal ekstrem sesuai peringatan quantmod dan TTR.
- Soft-DTW, https://proceedings.mlr.press/v70/cuturi17a.html dan https://proceedings.mlr.press/v130/blondel21a.html lebih cocok untuk optimisasi diferensiabel. Belum ada alasan memindahkan ambang DTW ke soft-DTW. MiniRocket, https://github.com/angus924/minirocket , memerlukan label klasifikasi yang kredibel. Jangan melatih pada 1 HS dan 2 IH dari T41. Model peramalan seperti Chronos tidak langsung menentukan konfirmasi struktur.

## A. Deteksi bentuk

Hipotesis utama adalah apakah menyaring perubahan kecil dengan directional change (DC) membantu memilih pivot. Bandingkan dengan titik penting secara visual (PIP) dan pivot lokal terakhir v2. Uji setiap pemilih dengan toleransi kesamaan ekstrem 1/8 dan 1/4 rentang pivot. Angka kedua adalah uji sensitivitas dua kali lipat, bukan angka dari jurnal. Tidak ada pencarian parameter lanjutan.

- LOCAL menggunakan pivot versi 2.0.0. PIP menggunakan kedua ujung dan memilih 3 atau 5 ekstrem lokal secara rekursif dengan deviasi vertikal terbesar terhadap garis interpolasi. DC mensyaratkan ayunan dan pembalikan minimal 1/8 rentang penutupan sebelum candle terakhir dalam jendela. Perhitungan DC dimulai dari kedua kemungkinan arah melalui ekstrem yang masih berjalan. Ambil 3 atau 5 pivot terakhir yang sudah dikonfirmasi di dalam jendela. Abaikan ekstrem di ujung sebagai pivot. Hanya gunakan penutupan yang ada sampai D.
- Semua kandidat memakai aturan urutan dan penembusan pertama yang sama, skor DTW v2 >= 85, jendela 5-17 atau 7-13, deduplikasi v2, tanpa melintasi gap. Pastikan LOCAL 1/8 identik dengan hasil mesin produksi pada tiap tanggal. Harga asli digunakan untuk struktur dan return. Variasi ini adalah adaptasi lokal.
- Panel utama T41 memuat semua tanggal lengkap 2020-2021 dengan label pasti. Keluarkan 40 tanggal ragu serta 16 hari awal. Bandingkan jenis dan tanggal persis. Ukur precision, recall, F1 mikro dan jumlah FP. Laporkan jumlah deteksi yang tidak dinilai. T35 2022-2024, 2025 dan T40 2026 dipindai terpisah sebagai regresi dengan sampel pilihan. Nilai tiap aturan hanya pada tanggal berlabel untuk aturan itu. Jangan gabungkan panel. Verifikasi checksum ketiga seri. Semua periode telah terlihat.
- Bandingkan juga kebenaran arah 14 hari dan strategi selalu naik atau selalu turun pada sinyal bertarget lengkap yang sama. Hitung per sinyal, termasuk sinyal di luar label bentuk. Abaikan return nol sebagai keberhasilan. Ini deskriptif, tanpa klaim keunggulan investasi.
- Calon untuk validasi lanjutan harus menaikkan F1 dan recall T41 tanpa menurunkan precision T41 ataupun F1 pada satu pun panel regresi dibanding LOCAL 1/8. Bila tidak ada yang lulus, pertahankan baseline dan identifikasi kompromi. Aturan ini tidak cukup untuk rilis. Diperlukan penilai manusia dan data baru.

## B. Pencarian sketsa

Gunakan data mentah publik Qetch Batch_2634095_batch_results.csv (SHA-256 a0bb41e03dadfafbda9a2d95074750ac3b91c7dd5d94a0b624333f0239634c30). Ambil hanya kolom koordinat cwh, fp, hasb, ihas, rb, sd, sp, sr pada 150 baris, tanpa menyaring mutu gambar berdasarkan pilihan penulis. Balik koordinat vertikal, rata-ratakan ordinat untuk absis berulang, interpolasi 32 titik dan normalisasi 0-1. Tandai kurva datar atau tidak lengkap. Jangan sertakan identitas dalam hasil.

Untuk tiap sketsa cari tugas yang sama di antara delapan gambar dari setiap baris lain. Rata-ratakan Top-1 dan reciprocal rank (MRR), dengan nilai ekspektasi atas posisi seri. Acak seragam memberi Top-1 12,5%. Bandingkan MAE, DTW band 3, rata-rata seimbang jarak MAE dan DTW serta DTW setelah penyederhanaan kedua kurva menjadi tujuh PIP. Hitung interval persentil 95% untuk selisih Top-1 terhadap DTW dengan 2.000 bootstrap baris berpasangan, seed 41, bobot baris yang sama pada kedua sisi dan tanpa pasangan dengan indeks sumber sama. Gunakan 150 baris sebagai unit, bukan seluruh pasangan sebagai pengamatan independen.

Utamakan Top-1, gunakan MRR untuk pemeriksaan. Usulkan perubahan hanya jika batas bawah selisih terhadap DTW positif dan MRR tidak turun. Uji ini adalah proksi sketsa ke sketsa, bukan penilaian kebenaran chart harga terhadap sketsa. Wajib uji sketsa ke chart asli sebelum adopsi.
