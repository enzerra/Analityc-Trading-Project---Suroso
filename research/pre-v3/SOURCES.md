# Catatan sumber | 13 Desember 2026

Telaah terarah, bukan tinjauan sistematis. Sumber dipilih karena relevan dengan distorsi waktu, pencarian sketsa, pemilihan pivot, kausalitas dan evaluasi. Akses jaringan langsung ke beberapa portal dibatasi. Arsip naskah PMLR, JOSS, paket CRAN dan materi penulis dapat dibaca. URL penerbit berfungsi sebagai referensi bibliografi. Kolom sumber yang dibaca membedakan versi yang tersedia.

## [01] T. Giorgino (2009) · Computing and Visualizing Dynamic Time Warping Alignments in R

JSS 31(7). Naskah versi paket, bagian 3.4. Jendela Sakoe-Chiba membatasi pergeseran waktu. Lebar tiga adalah setelan BackSketch.

[Referensi](https://doi.org/10.18637/jss.v031.i07) · [Sumber yang dibaca](https://raw.githubusercontent.com/cran/dtw/master/inst/doc/dtw.pdf)

## [02] M. Mannino & A. Abouzied (2018) · Expressive Time Series Querying with Hand-Drawn Scale-Free Sketches

CHI. Ringkasan penulis, kode dan data riset dibaca. Distorsi lokal sketsa memotivasi uji mandiri. Peringkat delapan pilihan di sini bukan hasil makalah.

[Referensi](https://github.com/huda-lab/qetch) · [Sumber yang dibaca](https://raw.githubusercontent.com/huda-lab/qetch/master/README.md)

## [03] M. Cuturi & M. Blondel (2017) · Soft-DTW

ICML, PMLR 70. Naskah lengkap. Loss diferensiabel bagi deret waktu.

[Referensi](https://proceedings.mlr.press/v70/cuturi17a.html) · [Sumber yang dibaca](https://raw.githubusercontent.com/mlresearch/v70/gh-pages/cuturi17a/cuturi17a.pdf)

## [04] M. Blondel, A. Mensch & J.-P. Vert (2021) · Differentiable Divergences Between Time Series

AISTATS, PMLR 130. Naskah lengkap. Soft-DTW mentah bisa negatif. Paper mengajukan koreksi bias.

[Referensi](https://proceedings.mlr.press/v130/blondel21a.html) · [Sumber yang dibaca](https://raw.githubusercontent.com/mlresearch/v130/gh-pages/blondel21a/blondel21a.pdf)

## [05] S. M. Law (2019) · STUMPY

JOSS. Naskah lengkap. Matrix Profile dapat mencari motif berulang dan subsekuens terdekat.

[Referensi](https://doi.org/10.21105/joss.01504) · [Sumber yang dibaca](https://raw.githubusercontent.com/openjournals/joss-papers/master/joss.01504/10.21105.joss.01504.pdf)

## [06] A. Dempster, D. F. Schmidt & G. I. Webb (2021) · MiniRocket

KDD. Abstrak dan implementasi penulis. Transformasi kernel dilanjutkan klasifikasi linear. Bukti dari UCR tidak mengukur konfirmasi pola SOL.

[Referensi](https://doi.org/10.1145/3447548.3467231) · [Sumber yang dibaca](https://raw.githubusercontent.com/angus924/minirocket/main/README.md)

## [07] A. Dempster dkk. (2023) · HYDRA

Data Mining and Knowledge Discovery. Abstrak dari penulis. Kernel kompetitif untuk klasifikasi deret waktu.

[Referensi](https://doi.org/10.1007/s10618-023-00939-3) · [Sumber yang dibaca](https://raw.githubusercontent.com/angus924/hydra/main/README.md)

## [08] Amazon Science · Chronos

Dokumentasi penulis untuk keluarga model peramalan probabilistik. Inference pada SOL tidak dilakukan.

[Referensi](https://github.com/amazon-science/chronos-forecasting) · [Sumber yang dibaca](https://raw.githubusercontent.com/amazon-science/chronos-forecasting/main/README.md)

## [09] Lo, Mamaysky & Wang (2000) dan Fu dkk. (2007) · Rujukan tentang pola finansial

Rujukan sekunder melalui proyek CSCI653 dan daftar pustakanya. Jurnal Fu dkk. di https://doi.org/10.1016/j.engappai.2006.07.003 . Naskah asli kedua karya tidak dapat dikonfirmasi langsung. Angka eksperimen tidak berasal dari keduanya.

[Referensi](https://doi.org/10.3386/w7613) · [Sumber yang dibaca](https://raw.githubusercontent.com/wwsscc/CSCI653/HEAD/README.md)

## [10] Contoh terbuka · Perceptually Important Points (PIP)

Contoh teknis independen. Adaptasi penelitian ini hanya mengizinkan ekstrem lokal sebagai titik interior saat menyaring harga.

[Referensi](https://github.com/neurotrader888/TechnicalAnalysisAutomation/blob/main/perceptually_important.py) · [Sumber yang dibaca](https://raw.githubusercontent.com/neurotrader888/TechnicalAnalysisAutomation/main/perceptually_important.py)

## [11] Contoh terbuka · Directional Change (DC)

Contoh teknis independen. Penelitian ini memakai close dan ambang absolut 1/8 rentang sebelum D, berbeda dengan contoh berbasis persentase.

[Referensi](https://github.com/neurotrader888/TechnicalAnalysisAutomation/blob/main/directional_change.py) · [Sumber yang dibaca](https://raw.githubusercontent.com/neurotrader888/TechnicalAnalysisAutomation/main/directional_change.py)

## [12] J. A. Ryan · quantmod, findPeaks

Dokumentasi paket. Konfirmasi titik balik membutuhkan perubahan arah.

[Referensi](https://github.com/cran/quantmod/blob/master/man/peak.Rd) · [Sumber yang dibaca](https://raw.githubusercontent.com/cran/quantmod/HEAD/man/peak.Rd)

## [13] J. Ulrich · TTR, ZigZag

Dokumentasi paket. Nilai terakhir masih dapat berubah selama titik balik belum terkonfirmasi.

[Referensi](https://github.com/cran/TTR/blob/master/R/ZigZag.R) · [Sumber yang dibaca](https://raw.githubusercontent.com/cran/TTR/master/R/ZigZag.R)

## [14] Scikit-learn · Cross-validation of time series

Dokumentasi metodologi. Jaga urutan waktu saat menguji generalisasi.

[Referensi](https://scikit-learn.org/stable/modules/cross_validation.html#cross-validation-of-time-series-data) · [Sumber yang dibaca](https://raw.githubusercontent.com/scikit-learn/scikit-learn/main/doc/modules/cross_validation.rst)

## [15] Scikit-learn · Precision, recall and F-measures

Dokumentasi metrik. Perhitungan di sini diterapkan langsung pada kejadian per tanggal dan aturan.

[Referensi](https://scikit-learn.org/stable/modules/model_evaluation.html#precision-recall-f-measure-metrics) · [Sumber yang dibaca](https://raw.githubusercontent.com/scikit-learn/scikit-learn/main/doc/modules/model_evaluation.rst)

## [16] NumPy 2.5.5 · interp

Implementasi dan dokumentasi resmi. Urutan koordinat-x bergerak naik. Koordinat berulang dirata-ratakan sebelum interpolasi.

[Referensi](https://github.com/numpy/numpy/blob/v2.5.5/numpy/lib/_function_base_impl.py) · [Sumber yang dibaca](https://raw.githubusercontent.com/numpy/numpy/v2.5.5/numpy/lib/_function_base_impl.py)

## [17] FinChaPS · Contoh klasifikasi gambar sintetis

Ringkasan repositori saja. Pendekatan ini memakai citra candlestick sintetis, berbeda dengan penutupan harga harian dan waktu penembusan yang diperlukan BackSketch.

[Referensi](https://github.com/smiratjik/FinChaPS) · [Sumber yang dibaca](https://raw.githubusercontent.com/smiratjik/FinChaPS/HEAD/README.md)

## Bahan eksperimen

- [Dataset dan skrip studi Qetch](https://github.com/huda-lab/qetch/tree/master/Crowd-Study%20Data). File yang digunakan adalah Batch_2634095_batch_results.csv, daftar delapan tugas pada tab Valid dari [SketchesInfo.xlsx](https://raw.githubusercontent.com/huda-lab/qetch/master/Crowd-Study%20Data/SketchesInfo.xlsx), [konvensi sumbu Y](https://raw.githubusercontent.com/huda-lab/qetch/master/Crowd-Study%20Data/create-fig-and-csv-from-mturk-results.py), [keterangan penyaringan penulis](https://raw.githubusercontent.com/huda-lab/qetch/master/Crowd-Study%20Data/filter-sketches-from-mturk-results.py) dan [kode Qetch](https://raw.githubusercontent.com/huda-lab/qetch/HEAD/Server/public/js/services/qetchQueryAPI.js). Studi lokal memakai seluruh 1.200 gambar dari delapan pertanyaan termasuk yang kurang jelas, tanpa menyaring 270 gambar sebagaimana dicatat di workbook. Tidak mengklaim replikasi angka peneliti. Hanya statistik agregat yang dibagikan.
- Data SOL/USD harian CoinGecko. [Rujukan endpoint](https://docs.coingecko.com/reference/coins-id-ohlc-range). Pengujian menggunakan arsip lokal pada tiga hash yang dibekukan sebelumnya, tanpa pengambilan ulang.
- Sumber lokal BackSketch 45df83b meliputi docs/PRD.md, docs/engine-v2.md, docs/blind-review.md, apps/api/app/engine, apps/api/review, tests/labels.json, tests/labels_2026.json dan migrasi template 004_builtin.py di apps/api/alembic/versions. Tidak ada perubahan untuk aplikasi atau frontend.
