# Uji internal lanjutan Support Bounce

Tiga revisi diuji secara bertahap pada 240 grafik spot SOL/USD. Setiap grafik punya 38 candle harian UTC dan diperiksa satu per satu oleh dua penilai AI yang bekerja terpisah. Ketiga panel memakai tanggal akhir yang berbeda dari satu sama lain dan dari tiga panel internal awal. Beberapa periode dan jendela harga masih bisa beririsan dengan panel historis lain. Sebagian tanggal sengaja dipilih dekat dasar harga. Hasil agregat mengukur deteksi pola di panel transfer.

## Hasil saat label panel pertama kali dibuka

| Panel dan versi | TP | FP | FN | Presisi | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Gemini 96 · sapuan lama | 15 | 3 | 7 | 83,33% | 68,18% | 75% |
| Gemini 96 · revisi 1 | 16 | 4 | 6 | 80% | 72,73% | 76,19% |
| Kraken 72 · sapuan lama | 11 | 0 | 10 | 100% | 52,38% | 68,75% |
| Kraken 72 · revisi 1 | 12 | 0 | 9 | 100% | 57,14% | 72,73% |
| Kraken 72 · revisi 2 | 11 | 0 | 10 | 100% | 52,38% | 68,75% |
| Bitstamp 72 · 3.1.5 | 18 | 1 | 11 | 94,74% | 62,07% | 75% |
| Bitstamp 72 · sapuan lama | 21 | 0 | 8 | 100% | 72,41% | 84% |
| Bitstamp 72 · revisi 3 | 21 | 0 | 8 | 100% | 72,41% | 84% |

**Target recall 80% dengan presisi dipertahankan belum tercapai pada panel uji independen.** Di Bitstamp, 17 dari 72 penilaian tidak tegas. Ini mencakup empat deteksi revisi ketiga. Dua penilai sepakat pada 29 positif, delapan di antaranya terlewat. Untuk mencapai sedikitnya 80% pada penyebut ini diperlukan 24 temuan benar, tiga di atas hasil saat ini. Pada kelompok acak, hanya satu positif tegas dan kedua kandidat melewatkannya. Interval Wilson 95% presisi Bitstamp 84,54–100% dan recall 54,28–85,30%.

## Perubahan dan hasil pengembangan

- [Revisi 1](../../apps/api/focus3/support_reclaim.py) mengenali dasar yang telah bertahan pada penutupan walaupun sempat dilewati sumbu. Pada panel Coinbase lama, pemutaran ulang berubah dari 26 TP dan dua FP menjadi 30 TP dan satu FP. Di Gemini perubahan tidak mempertahankan presisi kandidat lama.
- [Revisi 2](../../apps/api/focus3/support_response.py) memakai kemiripan dasar, sumbu yang jelas, dan kekuatan pemulihan. Setelah koreksi dari kasus Gemini, uji ulangnya mencapai 20/22 tanpa alarm palsu yang disepakati. Kraken memperlihatkan bahwa hasil itu belum bertahan pada transfer berikutnya.
- [Revisi 3](../../apps/api/focus3/support_restored.py) meminta sentuhan dekat pada dasar yang sudah direbut kembali serta penutupan yang kuat. Pada uji ulang Kraken, deteksi naik dari 11/21 ke 15/21 tanpa FP yang disepakati. Hasil pengembangan ini tidak menggantikan hasil Bitstamp.

Pada delapan kasus Bitstamp yang terlewat, tiga terganjal status zona telah ditembus, dua dianggap respons terlalu kecil atau jauh dari ekstrem terbaru, dua tidak memiliki pivot yang dipilih mesin, dan satu gugur pada syarat kontak atau pemulihan. Hasil per grafik cocok dengan pemrosesan kronologis. Mengganti 32 candle terakhir tidak mengubah keputusan pada bagian sebelumnya. Seluruh suara dan sinyal per grafik ada di `.local/focus3/support-gemini`, `.local/focus3/support-kraken`, dan `.local/focus3/support-bitstamp`. Kandidat masih digunakan secara internal. Pemantauan Resistance Rejection dan Bullish Retest tetap terpisah.

[Protokol awal](SUPPORT-RECLAIM-PROTOCOL.md) · [Protokol Kraken](SUPPORT-RESPONSE-PROTOCOL.md) · [Protokol Bitstamp](SUPPORT-RESTORED-PROTOCOL.md) · [Kunci revisi terakhir](support-restored-lock.json)

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m focus3.support_check gemini
& $py -m focus3.support_response_check gemini
& $py -m focus3.support_response_check kraken
& $py -m focus3.support_response_check kraken --restored
& $py -m focus3.support_response_check bitstamp
Pop-Location
```
