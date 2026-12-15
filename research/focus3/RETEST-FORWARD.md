# Uji prospektif Bullish Retest

## Audit tanggal

Ada 2.403 tanggal kalender UTC dari 17 Mei 2020 sampai 14 Desember 2026. Sebanyak 2.047 sudah ada di dataset Bullish Retest, dan 356 sisanya sudah tercakup dalam penelitian lain atau daftar pengecualian paket sebelumnya. Gabungan keduanya menyisakan nol tanggal dalam rentang tersebut. Tiga tanggal teoritis lebih awal berdasarkan 38 hari sejak pencatatan SOL pada 7 April adalah 14–16 Mei 2020. Ketiganya mendahului perdagangan spot SOL/USD langsung yang dilaporkan pada 26 Juli 2020. [Riwayat pencatatan SOL](https://solana.com/ja/news/solana-foundation-transparency-reports)

Pemeriksaan Binance.US memberi 1.695 baris dari 18 September 2020 sampai candle berjalan 15 Desember 2026. Crypto.com memberi 1.933 baris dari 30 Agustus 2021 sampai 14 Desember 2026. Keduanya memberi nol tanggal akhir baru yang cocok untuk uji. Pencarian arsip bursa baru berguna hanya jika menyediakan periode yang tidak ada pada kalender yang sudah dipakai. [Binance.US](https://docs.binance.us/) · [Crypto.com](https://exchange-developer.crypto.com/exchange/v1/docs/api/rest/public-get-candlestick)

## Penilaian kandidat terkunci

Tanggal akhir prospektif pertama adalah 15 Desember 2026 UTC dan baru tertutup pada 16 Desember pukul 07.00 WIB. Uji memakai data Coinbase SOL/USD UTC. Setiap grafik memuat 38 candle, sehingga jendela awal memakai sebagian harga konteks dari arsip. Jendela pertama yang seluruh candlenya sesudah batas arsip berakhir pada 21 Januari 2027 UTC. Setiap paket mencakup seluruh tanggal yang dipilih secara kronologis tanpa penyaringan berdasarkan pola. Paket dapat berisi 1 sampai 30 tanggal. Kandidat dan komponen skornya disegel sebelum periode tersebut dibuka.

`prepare` menolak candle berjalan, data berlubang dan volume kosong, lalu membuat grafik anonim dan manifest harga. Untuk setiap grafik, dua sesi terpisah menilai bentuk pada hari D, tanpa hasil algoritma, tanggal, atau keputusan satu sama lain. Setiap sesi memberi label `Y:puncak1,puncak2,breakout`, `N` atau `?`, dan catatan singkat. Simpan suara sebagai `A.tsv` dan `B.tsv` di folder grafik, dengan kolom literal tab `id`, `t`, `note`.

`score` memeriksa dua suara per grafik, menyimpan keputusan individual, memeriksa hasil terhadap pemrosesan kronologis, dan menghitung metrik semua paket yang sudah dinilai tanpa tanggal ganda. Target kumulatif adalah presisi 85%, recall 80%, dan F1 82%. Kasus dengan penilai tidak sepakat dikeluarkan dan dihitung terpisah. Jumlah positif serta interval kepercayaan tetap penting untuk membaca metrik. Skor dengan penyebut kosong tidak lulus.

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m focus3.retest_forward status
# Saat candle 15 Desember tutup, siapkan paketnya.
& $py -m focus3.retest_forward prepare --start 2026-12-15 --end 2026-12-15
# Setelah dua penilaian selesai.
& $py -m focus3.retest_forward score --start 2026-12-15 --end 2026-12-15
Pop-Location
```

Pola dinilai saat candle ditutup. Laporan uji historis dan daftar 18 positif yang sudah tersedia ada di [hasil sebelumnya](BULLISH-RETEST.md).
