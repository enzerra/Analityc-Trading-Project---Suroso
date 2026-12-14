# Protokol eksperimen arah SOL/USD · 14 Desember 2026

Dirumuskan sebelum menjalankan empat kandidat pada dataset V4. Ini analisis retrospektif. Periode dan hasil V3 sudah pernah dilihat. Tidak ada registrasi publik atau sampel pasar baru.

## Sasaran dan pembanding

Uji utama memakai seri harian CoinGecko SOL/USD dan arah 14 hari setelah penutupan. Uji sekunder mencakup 7 dan 30 hari serta replikasi pada Coinbase SOL/USD harian. Periksa seri 1 jam, 4 jam dan 10 aset pendukung secara terpisah sebagai eksplorasi. Jangan menggabungkan periode yang tumpang tindih atau memilih penyedia berdasarkan skor terbaik.

Pakai pembagian waktu dataset V4 dengan model baru per seri, horizon dan tahun. Pengujian 2024 memakai latihan sebelum 2024. Perluas latihan untuk 2025 dan 2026. Hanya gunakan label berstatus ok, dengan waktu target latih sebelum awal blok uji. Harga datar dikeluarkan dari latihan biner. Kedua arah dihitung salah pada harga datar untuk akurasi seluruh tanggal, mengikuti V3. Balanced accuracy merupakan rata-rata recall naik dan turun di tanggal dengan pergerakan. Laporkan jumlah datar. Jangan memakai tanggal, identitas seri, hasil masa depan atau label AI sebagai fitur.

Bandingkan dengan selalu naik, selalu turun, mayoritas arah data latih (seri memilih naik) dan momentum 20 candle berdasarkan tanda perubahan, nol memilih naik. Untuk V3, gunakan sinyal tersimpan DC untuk Double dan LOCAL untuk bahu. Tanggal pola D pada arsip berarti tutup D+1 pukul 00.00 UTC. Cocokkan dengan prediksi hari itu. Hitung per kejadian yang mempunyai label D+14 valid di kedua evaluasi. Laporkan cakupan, hasil arah V3 dan kandidat pada kejadian yang sama. Tidak ada penyesuaian ambang menggunakan hasil uji.

## Empat kandidat

Gunakan seed 141. Random Forest, XGBoost dan LightGBM dilatih pada sembilan indikator numerik dan 32 koordinat bentuk terakhir. MultiROCKET-Hydra memakai kedua transformasi deret waktu dari aeon pada kurva 32 titik dengan pengklasifikasi ridge. Gunakan varian ringkas agar dapat diulang pada CPU lokal. Pembandingan mengukur paket fitur dan pengklasifikasi. Gunakan keputusan biner bawaan tanpa interpretasi probabilitas. Tidak ada pencarian hiperparameter.

## Keputusan

Urutkan kandidat berdasarkan rata-rata balanced accuracy 2024 dan 2025 berbobot sama pada uji utama. Bila seri, pilih nama pertama secara alfabet. Nilai 2026 dibaca terpisah. Ukur ketidakpastian selisih akurasi kandidat terpilih terhadap mayoritas latihan dengan bootstrap berpasangan, 5.000 pengulangan, blok melingkar 28 hari pada 2026. Jangan anggap jendela yang tumpang tindih independen.

V3 tetap aktif. Untuk maju ke uji bayangan pada periode baru, usulan awal adalah balanced accuracy di atas 50% pada tiap tahun uji utama, mengungguli momentum dan mayoritas pada akurasi 2026, batas bawah interval selisih terhadap mayoritas positif, serta tidak menurunkan akurasi pada kejadian V3 yang sebanding. Tanpa periode baru, tidak ada keputusan promosi produksi. Evaluasi ini tidak mengukur laba.
