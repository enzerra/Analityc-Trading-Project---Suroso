# Dasar ilmiah evaluasi pola BackSketch pada SOL/USD

**Keputusan yang didukung literatur** adalah menguji pembentukan kandidat pada beberapa skala, memeriksa geometri sebelum menerima kemiripan tinggi, dan mencatat kapan setiap bukti pertama kali tersedia. Belum ada studi di bawah yang memvalidasi 18 pola BackSketch pada SOL/USD dengan label independen dan pemindaian candle demi candle. Nilai 85, lebar pita DTW, pengali ATR, serta target precision dan recall tetap perlu diuji.

Telaah terarah ini memeriksa kelima DOI awal, sembilan studi tambahan, dan kode acuan untuk tiga definisi teknis. Data yang disebut adalah data yang dilaporkan penulis. Data mentah serta proses anotasi mereka belum direplikasi. Implikasi untuk BackSketch berupa usulan pengujian. Untuk mengetahui perubahan yang benar-benar diuji, gunakan laporan eksperimen proyek.

## Lima rujukan awal

### 1. Lo, Mamaysky & Wang (2000) — penghalusan, ekstrem lokal, dan keterlambatan

[Foundations of Technical Analysis](https://doi.org/10.1111/0022-1082.00265) dimuat dalam *The Journal of Finance* 55(4), Agustus 2000. Halaman Wiley juga mencatat tanggal daring 17 Desember 2002. Penulis memakai regresi kernel nonparametrik pada jendela bergulir. Perubahan tanda turunan kurva menentukan calon ekstrem. Harga asli di sekitar titik tersebut menentukan ekstrem untuk aturan bentuk. Dalam pengujian, jendela 35 hari ditambah jeda 3 hari memisahkan ekstrem akhir dari waktu deteksi. Data CRSP mencakup saham NYSE/AMEX dan Nasdaq periode 1962–1996, dikelompokkan dalam tujuh subperiode lima tahun. Penulis membandingkan distribusi imbal hasil harian bersyarat dan tanpa syarat. Lihat [naskah di Columbia, bagian II.B dan III](https://business.columbia.edu/sites/default/files-efs/pubfiles/19268/Lo-Mamaysky_wang_foundations.pdf).

**Batas dan implikasi.** Uji distribusi imbal hasil tidak mengukur recall bentuk. Satu panjang jendela membatasi durasi yang terjangkau. Uji beberapa durasi dengan pembanding tanpa penghalusan. Jika menguji kernel, gunakan bobot satu sisi. Pivot di indeks i yang memerlukan r candle di kanan baru tersedia saat i + r ditutup. Simpan kedua waktu dan tunggu bukti konfirmasi lain, misalnya penutupan yang menembus neckline.

### 2. Wan & Si (2017) — aturan geometri yang dapat diperiksa

[A formal approach to chart patterns classification in financial time series](https://doi.org/10.1016/j.ins.2017.05.028) merumuskan 53 pola dalam lima kategori menggunakan logika orde pertama. Penulis menyederhanakan deret menjadi titik penting secara visual (*perceptually important points*, PIP) untuk aturan berbasis titik, lalu membandingkan aturan dengan templat, jarak Euclidean dan DTW. Mereka menggunakan harga penutupan NYSE Composite, Hang Seng Index dan Amazon pada 2005–2015, serta candlestick untuk kategori tertentu. Singkatan “HIS” di sorotan penerbit merujuk pada HSI di abstrak. [Metode dan sumber data pada halaman penerbit](https://www.sciencedirect.com/science/article/abs/pii/S002002551631636X) dan [naskah penulis, eksperimen dan tabel 4](https://www.researchgate.net/publication/317132069_A_formal_approach_to_chart_patterns_classification_in_financial_time_series).

**Batas dan implikasi.** Jumlah kecocokan sulit ditafsirkan tanpa inventaris kejadian valid dan negatif. Pisahkan syarat wajib seperti urutan pivot, posisi kepala dan arah konfirmasi dari toleransi simetri, tinggi dan durasi. Catat nilai setiap syarat yang gagal. Pemilihan PIP dapat berubah jika batas kanan berubah, sehingga titik sementara hanya layak untuk mengusulkan kandidat.

### 3. Wan & Si (2018) — durasi segmen dan bentuk yang mirip

[A hidden semi-Markov model for chart pattern matching in financial time series](https://doi.org/10.1007/s00500-017-2703-7) terbit daring pada 10 Juli 2017, kemudian di *Soft Computing* 22, 6525–6544 pada 2018. HSMM-CP mewakili tahap bentuk dengan segmen garis, durasi dan galat. Algoritme Viterbi mencari urutan tahap. Penulis melatih model dengan variasi sintetis, menguji enam bentuk termasuk Head & Shoulders Top dan Triple Top, lalu memindai HSI 2003–2012, NYSE AMEX Composite dan DJIA 2004–2014. [Naskah penulis, algoritme 1 dan bagian 6.1–6.2](https://www.researchgate.net/publication/318459889_A_hidden_semi-Markov_model_for_chart_pattern_matching_in_financial_time_series).

**Batas dan implikasi.** Keunggulan rata-rata akurasi dan recall berasal dari pengujian sintetis. Tabel 10–12 menghitung temuan pada indeks. Uji rasio durasi antarkaki serta selisih tinggi kepala terhadap kedua bahu dalam satuan volatilitas. Catat konflik Triple dengan Head & Shoulders. Hindari mengubah label masa lalu berdasarkan lintasan Viterbi yang dihitung ulang setelah data baru masuk.

### 4. Uzun dkk. (2024) — aturan OHLC dan validasi manual

[Candlestick Pattern Recognition in Cryptocurrency Price Time-Series Data Using Rule-Based Data Analysis Methods](https://doi.org/10.3390/computation12070132) memeriksa Advance Block, Doji Star dan Evening Star pada OHLCV harian ETH, BTC, LTC. Penulis melaporkan periode koleksi 1 Januari 2013–31 Mei 2024, pengisian data hilang ke depan dan belakang, serta anotasi manual Ethereum oleh beberapa ahli dengan konsensus dan Cohen’s kappa. Mereka juga membandingkan label dengan pergerakan pasar. [Artikel, bagian 3.1–3.3 dan 5](https://www.mdpi.com/2079-3197/12/7/132).

**Batas dan implikasi.** Cakupan ETH penuh sejak 2013 tidak dapat diasumsikan karena [Ethereum diluncurkan 30 Juli 2015](https://blog.ethereum.org/2015/07/30/ethereum-launches). Pengisian ke belakang berisiko memakai masa depan. Pemeriksaan terhadap arah harga dapat mencampur mutu bentuk dan hasil prediksi. Pertahankan OHLC asli, tandai celah, serta pisahkan anotasi bentuk dari hasil pasar. Untuk Engulfing dan Pin Bar, validasi ulang definisi body, wick, lokasi close dan konteks tren karena tiga pola studi berbeda.

### 5. Bailey, Borwein, López de Prado & Zhu (2017) — pemilihan pemenang di antara banyak konfigurasi

[The Probability of Backtest Overfitting](https://doi.org/10.21314/JCF.2016.322) tercatat daring pada September 2016 di [metadata Crossref](https://api.crossref.org/works/10.21314/JCF.2016.322) dan masuk [Journal of Computational Finance, edisi April 2017](https://www.risk.net/journal-of-computational-finance/volume-20-number-4-april-2017). Metode *combinatorially symmetric cross-validation* (CSCV) membandingkan peringkat konfigurasi terbaik di sampel pelatihan dengan peringkatnya pada bagian komplemen. PBO mengukur peluang pemenang itu jatuh di bawah median pada data di luar sampel. [Naskah penulis, bagian 2.2, gambar 3 dan contoh musiman](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf) memuat strategi riil dan simulasi 8.800 kombinasi pada 1.000 harga harian hasil *random walk*.

**Batas dan implikasi.** Contoh strategi riil tidak menyediakan label bentuk SOL. Pembagian simetris dapat memilih blok waktu lebih baru sebagai data latih. Catat seluruh kombinasi dan laporan kegagalannya, pilih parameter dari validasi lampau dan pertahankan pengujian terakhir tetap tertutup. Jangan menyebut perubahan F1 sebagai PBO.

## Penelitian tambahan

### Representasi bentuk dan klasifikasi deret waktu

**Fu, Chung, Luk & Ng (2007).** [Stock time series pattern matching](https://doi.org/10.1016/j.engappai.2006.07.003) membandingkan PIP berdasarkan jarak Euclidean, tegak lurus dan vertikal, kemudian memakai templat atau aturan. Studi memuat deret sintetis dan harga riil, termasuk 2.532 titik HSI untuk pengujian efisiensi. Lihat [abstrak di institusi penulis](https://research.polyu.edu.hk/en/publications/stock-time-series-pattern-matching-template-based-vs-rule-based-a/) dan [naskah, bagian eksperimen](https://www.academia.edu/27611096/Stock_time_series_pattern_matching_Template_based_vs_rule_based_approaches). Panjang berbeda dapat dibandingkan setelah peringkasan, tetapi pengurangan titik berisiko menghilangkan pullback singkat. Uji PIP vertikal dan pivot langsung pada batas jendela yang sama, lalu periksa kembali nilai high dan low asli.

**Wan, Gong & Si (2016).** [Effect of segmentation on financial time series pattern matching](https://www.sciencedirect.com/science/article/pii/S1568494615006341) membandingkan PIP, agregasi per potongan, aproksimasi garis dan titik balik pada Hang Seng serta contoh Head & Shoulders sintetis positif dan negatif. PIP memberi hasil baik terutama bersama aturan atau pendekatan hibrida. Ruang pola sintetis terbatas. Agar pengaruh pemilihan titik dapat diukur, pertahankan aturan geometri, jendela dan batas waktu tetap ketika mengganti segmentasi. Hitung berapa label yang gugur sebelum masuk ke tahap skor.

**Ratanamahatana & Keogh (2004).** [Everything you know about Dynamic Time Warping is Wrong, tabel 2](https://www.cs.ucr.edu/~ratana/TDM04RatanamahatanaKeogh.pdf) menguji tujuh himpunan klasifikasi termasuk Trace, Leaf dan TwoPatterns. Pada deret yang disamakan panjangnya, mereka memvariasikan pita penyelarasan dari diagonal sampai tanpa batas. Lebar terbaik berbeda antarhimpunan. Tugas tersebut mengklasifikasikan contoh tersegmentasi. Pada SOL, bandingkan DTW bebas dengan pita Sakoe–Chiba pada pasangan kandidat dan templat yang sama. Gunakan panjang setara atau jarak relatif terhadap diagonal yang disesuaikan panjang kedua deret. Laporkan jalur yang tidak mungkin secara terpisah dari skor rendah. Uji berapa pola asimetris hilang saat pita dipersempit.

**Bagnall dkk. (2017).** [The great time series classification bake off](https://link.springer.com/article/10.1007/s10618-016-0483-9) membandingkan 18 algoritme dan dua pembanding dalam satu kerangka dengan 100 pengambilan sampel ulang per himpunan pada 85 himpunan UCR. Desain ini menekankan konsistensi praproses dan pembanding. Pengacakan potongan jendela yang saling tumpang tindih di pasar dapat menempatkan satu kejadian pada dua bagian data. Bandingkan semua metode pada rekaman candle dan label yang sama menggunakan urutan waktu. Ukur juga kemampuan menemukan awal dan akhir formasi.

### Skala, volatilitas, dan zona harga

**Glattfelder, Dupuis & Olsen (2011).** [Patterns in high-frequency FX data, algoritme 2](https://www.sg.ethz.ch/publications/2011/glattfelder2011patterns-in-high-frequency/Patterns_in_high_frequency_FX_data_discovery_of_12_empirical_scaling_laws.pdf) menelaah lima tahun data tick 13 pasangan valuta sampai November 2007. Perubahan arah dikonfirmasi setelah pembalikan cukup besar dari ekstrem berjalan. Mengubah ambang mengubah skala kejadian. Data OHLC kehilangan urutan tick. Jika satu candle menyentuh dua batas, jangan menyimpulkan urutan high dan low dari OHLC saja. Uji konfirmasi berdasarkan close, pertahankan waktu pembalikan yang diketahui, dan satukan bukti beberapa skala yang merujuk pada pivot serta konfirmasi yang sama.

**Gerlach dkk. (2019).** [Dissection of Bitcoin’s multiscale bubble history, bagian 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC6689597/) memakai BTC/USD harian Bitstamp dari Datastream. Untuk rentang utama 2012–2018, penulis menggunakan 550 pasangan pengali dan panjang jendela volatilitas untuk menentukan toleransi pembalikan. Toleransi berupa pengali kali simpangan baku historis. Sebagian penentuan fase koreksi memakai awal gelembung berikutnya sehingga hanya cocok untuk analisis retrospektif. Uji toleransi persen, simpangan baku perubahan harga dan ATR secara terpisah. Samakan satuan melalui ATR dibagi harga acuan. Tetapkan skala dari data sampai T−1 ketika menilai besar penembusan di T agar candle ekstrem tidak memperlebar batasnya sendiri. Studi ini tidak menentukan pengali ATR untuk SOL.

**Chung & Bellotti (2021).** [Evidence and Behaviour of Support and Resistance Levels in Financial Time Series, bagian 2.2 dan 3](https://arxiv.org/pdf/2101.07410) adalah pracetak. Penulis memakai ekstrem bergulir, zona di sekitar harga, jumlah pantulan sebelumnya dan probabilitas pantul bersyarat pada EUR/USD, Lloyds dan Brent per menit pada 2018. Mereka menemukan hubungan dengan jumlah pantulan serta usia level. Lebar zona memengaruhi hasil, dan persamaan (1) mengambil rata-rata perubahan absolut hingga akhir deret. Hitung lebar hanya dari riwayat, pisahkan sentuhan dengan keluarnya harga dari zona, bekukan level sebelum breakout, lalu tunggu candle berikutnya untuk retest. Ukur kesalahan di zona yang lama dan yang baru secara terpisah.

### Validasi yang mempertahankan urutan waktu dan risiko seleksi

**Cerqueira, Torgo & Mozetič (2020).** [Evaluating time series forecasting models](https://doi.org/10.1007/s10994-020-05910-7) membandingkan validasi silang, pemisahan waktu dan evaluasi berurutan. Edisi jurnal memakai 174 seri nyata dan tiga sintetis, sedangkan [versi awal](https://arxiv.org/abs/1905.11744) melaporkan 62 seri nyata. Pada seri nonstasioner, pengujian pada beberapa periode sesudah pelatihan memberi estimasi yang baik. Sasaran studinya galat ramalan. Untuk deteksi kejadian, geser batas latih dan validasi ke depan, gunakan data sebelumnya untuk pemanasan, dan nilai hanya konfirmasi dalam blok evaluasi. Singkirkan dari pelatihan setiap label yang memerlukan bukti setelah batas waktu.

**Sullivan, Timmermann & White (1999).** [Data-Snooping, Technical Trading Rule Performance, and the Bootstrap](https://doi.org/10.1111/0022-1082.00163) memperluas kelompok awal 26 aturan pada 100 tahun data harian DJIA. Uji *Reality Check* dengan bootstrap mempertimbangkan pencarian di seluruh kelompok aturan. Ukuran hasilnya kinerja aturan trading. Untuk F1, simpan daftar semua parameter, templat dan jendela yang dicoba, termasuk kombinasi yang gagal. Jangan memperlakukan 30, 90, 180 dan 365 hari dengan tanggal akhir sama sebagai empat replikasi independen. Jika mengestimasi ketidakpastian selisih metode, pertahankan pasangan hasil dan ketergantungan waktu dalam blok.

## Definisi teknis yang dapat diperiksa

Kode TA-Lib v0.6.4 berikut menjadi acuan definisi. Kode ini tidak menyediakan data uji atau bukti efektivitas di SOL dan tidak mengharuskan penambahan pustaka.

- [ATR, perhitungan dan pemanasan](https://raw.githubusercontent.com/TA-Lib/ta-lib/v0.6.4/src/ta_func/ta_ATR.c) memakai rata-rata awal lalu pembaruan Wilder. Bedakan dari rata-rata bergerak sederhana atas true range. Laporkan periode, metode, titik awal dan perilaku setelah celah. Perbedaan inisialisasi dapat mengubah hasil replay.
- [Engulfing, baris 203–234](https://raw.githubusercontent.com/TA-Lib/ta-lib/v0.6.4/src/ta_func/ta_CDLENGULFING.c) membedakan cakupan penuh dua body berlawanan warna dari keadaan satu ujung sama. Uji khusus saat open sekarang sama dengan close sebelumnya. Nilai 80 dan 100 hanya mengodekan dua kondisi bentuk tersebut.
- [Hammer, baris 232–253](https://raw.githubusercontent.com/TA-Lib/ta-lib/v0.6.4/src/ta_func/ta_CDLHAMMER.c) memeriksa body kecil, sumbu bawah panjang, sumbu atas pendek dan posisi relatif terhadap low sebelumnya. Hammer hanya pembanding untuk Pin Bar. Uji konteks tren dari candle sebelumnya, lokasi close dan kasus range nol secara eksplisit. Fungsi Hammer serta Engulfing ini tidak memeriksa arah tren.

## Bagaimana membedakan penyebab pola terlewat

| Pertanyaan | Uji yang memisahkan penyebab | Bukti yang perlu dicatat |
|---|---|---|
| Apakah bentuk masuk ke pemindai? | Ubah hanya skala dan pemilihan pivot. | Persentase label yang mendapat kandidat, jendela, waktu tersedianya pivot terakhir. |
| Apakah bentuk yang salah mendapat skor tinggi? | Tahan kandidat tetap, bandingkan geometri saja, DTW bebas, DTW berpita dan gabungan. | Kesalahan antarjenis, biaya jalur, templat terpilih dan syarat geometri pertama yang gagal. |
| Apakah toleransi terlalu sempit pada pasar bergejolak? | Bandingkan toleransi dengan satuan harga yang setara dan kelompok volatilitas yang ditentukan dari riwayat. | Recall, alarm palsu per 30 hari teranotasi dan jeda per kelompok. |
| Apakah sinyal masih muncul tepat waktu? | Putar ulang setiap prefiks dan ubah hanya candle sesudah T. | Identitas, jenis dan waktu seluruh konfirmasi sampai T harus tetap. Perubahan status berikutnya menjadi kejadian baru. |
| Apakah kenaikan berlaku pada pasar baru? | Bekukan konfigurasi dan toleransi waktu sebelum pengujian akhir. Cocokkan formasi dengan label satu lawan satu. | Laporkan dukungan tiap kelas dan cakupan tinjauan. Periode tanpa tinjauan lengkap tidak cukup untuk menyatakan semua deteksi lain palsu. |

Jika satu dari beberapa variasi mendapat skor tertinggi, bandingkan juga tingkat alarm palsu setelah pemilihan skor maksimum. Penambahan templat dan jendela memperbanyak kesempatan untuk kebetulan cocok. Tanpa label bentuk independen pada periode yang belum digunakan, hasil tersebut tetap eksploratif.

## Sumber observasi tambahan 15 menit

Unduhan HTTPS dari [Yahoo Finance, SOL-USD interval 15 menit](https://query1.finance.yahoo.com/v8/finance/chart/SOL-USD?period1=1792195200&period2=1797292800&interval=15m) menyediakan seri agregat berkode CCC. Verifikasi sertifikat gagal untuk endpoint Coinbase dan [arsip OHLCVT Kraken](https://support.kraken.com/articles/360047124832-downloadable-historical-ohlcvt-open-high-low-close-volume-trades-data) pada mesin pengujian. Seri Yahoo perlu dianalisis terpisah dari seri bursa tunggal.

- Rentang berdasarkan awal candle mulai 17 Oktober 2026 pukul 00.00 UTC hingga sebelum 15 Desember 2026 pukul 00.00 UTC. Sebanyak 5.655 dari 5.664 slot memiliki OHLC valid. Dalam 30 hari terakhir tersedia 2.871 dari 2.880 slot.
- Sembilan baris kosong berada antara 18 November pukul 21.45 dan 23.45 UTC, inklusif. Pemindai perlu memulai segmen baru pada 19 November pukul 00.00 UTC. Tidak ada imputasi. Sebanyak 1.786 candle melaporkan volume nol, sehingga gunakan data ini hanya untuk pengujian bentuk berdasarkan OHLC.
- Dari folder `apps/api`, jalankan `python -m scripts.extra15` dengan lingkungan Python proyek. Simpan berkas JSON mentah dan metadata di `.local/recognition316/extra15/` karena riwayat intraday yang dapat diunduh bergeser seiring waktu. SHA-256 respons mentah percobaan ini adalah `8d7166df31c9419f588333e6a6738609fe20bb79a64b1f02a99b8c027fd01561`. Periksa kesesuaian hash sebelum mengklaim replikasi identik.
