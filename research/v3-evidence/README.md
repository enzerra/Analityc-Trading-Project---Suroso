# BackSketch | Bukti untuk pemilihan algoritma V3

14 Desember 2026 · [Laporan 10 halaman](BackSketch-Riset-V3.pdf) · [22 rujukan dan 2 sumber data](SOURCES.md) · [Protokol sebelum perhitungan](PROTOCOL.md) · [Eksperimen sebelumnya](../pre-v3/README.md)

**Keputusan** — Bandingkan Directional Change (DC) khusus Double Top/Bottom dengan V2 dan pivot lokal 25% pada periode baru. Pertahankan Head & Shoulders serta inverse V2 dan DTW band 3 untuk custom. Eksperimen di folder ini berjalan terpisah dari server, tanpa mengubah model aktif, API, frontend atau database.

## Mengapa berbeda dari studi sebelumnya?

Eksperimen lama mengganti pemilih pivot untuk seluruh jenis pola. Kali ini, hanya aturan Double yang berubah. Kami menghitung ulang kombinasi kejadian yang sudah dikunci dalam [events.csv](../pre-v3/events.csv). Pada 2025, satu keberhasilan kandidat DC berasal dari Head & Shoulders versi V2. Kedua kasus Double tetap terlewat. Perubahan F1 keseluruhan dapat menutupi kegagalan satu keluarga.

| Aturan Double | F1 T41 | F1 2022-24 | F1 2025 | F1 Jan-Nov 2026 | Syarat eksplorasi |
|---|---:|---:|---:|---:|---|
| V2, lokal 12,5% | 17,14% | 93,33% | 40,00% | 60,87% | Acuan |
| Lokal 25% | 41,86% | 93,33% | 40,00% | 66,67% | Lolos |
| PIP 25% | 50,00% | 93,33% | 33,33% | 66,67% | Turun 2025 |
| **DC 25%** | **51,06%** | **93,33%** | **40,00%** | **70,97%** | **Lolos** |
| PIP dan DC | 47,83% | 93,33% | 40,00% | 70,97% | Lolos |
| PIP atau DC | 53,06% | 93,33% | 33,33% | 66,67% | Turun 2025 |
| Mayoritas dua dari tiga | 47,83% | 93,33% | 40,00% | 66,67% | Lolos |

Syarat awal meminta kenaikan recall dan F1 T41, precision T41 minimal sama dan F1 tiap panel lain minimal sama. Di antara kandidat yang lolos, DC mencapai F1 T41 tertinggi. Pada T41, DC mendeteksi 12 dari 28 pola dengan 7 deteksi keliru dan 3 sinyal di luar penilaian. V2 mendeteksi 3 dengan 4 deteksi keliru dan 2 sinyal di luar penilaian. Precision DC 63,16% dan recall 42,86%. **DC belum terbukti lebih unggul dari pivot lokal yang juga dilonggarkan ke 25%.** Selisih 9,20 poin memiliki interval bootstrap eksploratif -0,87 sampai +21,76. Label AI, sampel kecil dan penggunaan ulang periode membatasi kesimpulan.

Sinyal yang tidak memiliki label bentuk tetap dihitung pada evaluasi arah bila harga target ada. Pada 2026, 8 dari 18 sinyal DC tepat arah, sementara 10 dari 18 naik. Pembanding selalu naik/turun dievaluasi di tanggal sinyal yang sama, termasuk tiap kejadian bila beberapa aturan aktif. Perbandingan antarmodel memakai tanggal sinyal berbeda dan tidak mengukur keuntungan portofolio.

## Spesifikasi implementasi yang disarankan

1. Untuk setiap penutupan D, evaluasi jendela Double 5-17 candle yang lengkap dan berakhir pada D. Gunakan harga asli untuk struktur, serta salinan dengan pembatasan candle terakhir khusus untuk skor bawaan V2. Jaga algoritma sketsa terpisah.
2. Pada setiap jendela, tetapkan langkah pembalikan DC sebesar `(max(close sebelum D) - min(close sebelum D)) / 8`. Lewati rentang datar. Lacak ekstrem terbaru dan konfirmasi pivot saat pembalikan mencapai langkah tersebut. Langkah dihitung ulang per jendela. Jangan menganggap pivot lama sudah diketahui pada tanggal ekstrem. Simpan waktu ekstrem dan waktu konfirmasi. [Implementasi eksperimen](../pre-v3/study.py)
3. Untuk Double Bottom, minta lembah-puncak-lembah. Untuk Double Top, balik urutannya. Beda dua ekstrem luar tidak boleh melebihi 25% rentang ketiga pivot. Angka ini merupakan toleransi geometri, bukan perubahan harga 25%. Minta penembusan ketat pertama pada D setelah pivot terakhir dan skor minimal 85. Gunakan deduplikasi yang sama dengan [V2](../../apps/api/app/engine/matching.py).
4. Dalam eksperimen lama, pemeriksa struktur diganti sementara di proses terpisah dan bukti pivot tidak disimpan. Implementasi backend perlu menghasilkan objek bukti asli, menyimpan parameter dan versi, serta menguji replay, deteksi dua arah, seluruh prefix waktu, gap, biaya dan isolasi sesi. Pertahankan versi sebelumnya agar snapshot lama dapat diputar ulang.
5. Jalankan kandidat tanpa mengubah respons pengguna sampai penilaian manusia dan periode uji baru selesai. Tentukan batas alarm palsu per 100 hari sebelum melihat skor baru. Tampilkan precision, recall dan cakupan label per jenis.

## Apa yang dipelajari dari 450 sketsa?

Data berasal dari [Gambar 1 Qetch](https://huda-lab.github.io/papers/qetch-chi.pdf) dan [catatan periode milik peneliti](https://raw.githubusercontent.com/huda-lab/qetch/42193ccad9bc85cceff3bc854a103d5aecfeaca0/Datasets/info.txt). Kami menguji tiga pertanyaan saham, masing-masing 150 gambar, pada harga penutupan tersesuaikan AMZN dan ALK. Hasil adalah eksperimen lokal dengan rentang perkiraan. Tidak ada klaim replikasi angka makalah atau pengukuran pada sketsa SOL.

- DTW V2 menemukan interval acuan di urutan pertama pada 101/450 sketsa dan di lima besar pada 354/450. Urutan acak dengan filter tumpang tindih yang sama mencapai sekitar 23,06% pada lima besar.
- Perataan ringan lalu DTW mencapai 359/450, atau +1,11 poin persentase, dengan interval berpasangan -1,56 hingga +3,78. Hasil inverse turun dari 112 menjadi 108. Tidak ada kandidat yang memenuhi seluruh kriteria penggantian.
- Semua hasil pertama DTW mendapat skor minimal 85. Ada 349 yang tidak cukup tumpang tindih dengan target. Sketsa dapat cocok dengan tempat lain. Nilai similarity tidak dapat ditafsirkan sebagai probabilitas atau tingkat keberhasilan arah.
- Untuk validasi berikutnya, kumpulkan sketsa SOL dari pengguna yang berbeda. Pisahkan pengguna dan rentang waktu untuk pelatihan serta pengujian. Nilai pencarian target dengan Hit@5 dan relevansi beberapa bentuk yang sama-sama valid dengan nDCG@5. Minta penilaian tanpa menampilkan skor mesin atau kelanjutan harga.

## Cara audit dan reproduksi

Python 3.12.10 dan NumPy 2.5.5 sesuai lingkungan API. Tidak ada dependensi baru pada aplikasi. Perintah berikut dimulai dari root repo setelah [setup](../../README.md#windows-dengan-powershell), di sesi PowerShell baru.

```powershell
$env:PYTHONUTF8 = "1"
$env:OPENBLAS_NUM_THREADS = "1"
$api = (Resolve-Path apps/api).Path
$python = Join-Path $api ".venv\Scripts\python.exe"
$env:PYTHONPATH = "$api;$((Resolve-Path research/pre-v3).Path)"
Set-Location research/v3-evidence
& $python -m pytest -q test_evidence.py ../pre-v3/test_audit.py ../pre-v3/test_study.py
& "$api\.venv\Scripts\ruff.exe" check .
& $python votes.py
```

Tes dan `votes.py` hanya memerlukan file yang disertakan di repo. Penghitungan ulang penuh berikut menggunakan data privat yang sudah tersedia lokal. Skrip menulis kembali CSV keluaran. Jalankan pada salinan kerja bila ingin mempertahankan seluruh berkas apa adanya.

```powershell
$env:BS_T35 = (Resolve-Path ../../.local/history/T35).Path
$env:BS_T40 = (Resolve-Path ../../.local/history/T40).Path
$env:BS_T41 = (Resolve-Path ../../.local/history/T41).Path
& $python audit.py
& $python retrieval.py
& $python controls.py
Get-Content checksums.sha256 | ForEach-Object {
    $expected, $file = $_ -split "  "
    if ((Get-FileHash -LiteralPath $file).Hash -ne $expected) { throw "Checksum berbeda pada $file" }
}
```

Data eksternal tetap di `.local` dan diabaikan Git. [Arsip sumber Qetch](https://github.com/huda-lab/qetch/tree/42193ccad9bc85cceff3bc854a103d5aecfeaca0) memuat `Crowd-Study Data/Batch_2634095_batch_results.csv` untuk `.local/`, lalu `Datasets/AMZN Prices.csv` dan `Datasets/ALK Prices.csv` untuk `.local/stockquery/`. File koordinat hanya dibaca pada kolom gambar. Harga SOL/USD tersimpan sebagai `ohlc_*.json` per periode yang mengikuti [prosedur pra-V3](../pre-v3/README.md). Tidak ada kunci, data individu atau harga mentah dalam paket keluaran. Pindah platform dapat mengubah digit akhir float.

| Berkas | Isi |
|---|---|
| [votes.csv](votes.csv) | 28 kombinasi panel dan aturan, metrik deteksi, cakupan dan evaluasi arah |
| [retrieval.csv](retrieval.csv) dan [retrieval_by_target.csv](retrieval_by_target.csv) | Perbandingan enam metode, dua durasi, tiga target dan dua ambang IoU |
| [audit.csv](audit.csv) | Diagnosis tambahan 43 kasus positif Double. Kolom sequence sampai pass menghitung jendela, setiap baris adalah satu tanggal dan jenis |
| [paired.csv](paired.csv) dan [chance.csv](chance.csv) | Kontrol tambahan sesudah studi utama. Selisih F1 terhadap kontrol dan rata-rata pengacakan 10.000 kali per target, seed 142 |
| [checksums.sha256](checksums.sha256) | SHA-256 untuk protokol dan enam CSV. Protokol lokal tidak memiliki stempel waktu pihak luar |

Penelusuran mencakup makalah asli, arsip institusi, prosiding, pracetak dan repositori data. Istilah utama mencakup *chart pattern recognition*, *directional change*, *perceptually important points*, *query by sketch*, *human-annotated rankings*, *dynamic time warping*, *shapelet*, *technical trading* dan *backtest overfitting*. Prioritas diberikan pada hasil yang dapat diperiksa dan sesuai dengan tugas serta informasi yang tersedia saat D. Ini telaah terarah. Tidak ada meta-analisis lintas tugas atau klaim bahwa semua publikasi telah terjaring.
