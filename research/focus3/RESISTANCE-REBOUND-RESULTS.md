# Uji internal Resistance Rejection

Target presisi 85%, recall 80%, F1 82%. Dua penilai AI membaca setiap grafik anonim secara terpisah. Hanya konsensus tegas diberi skor. Semua keluaran per grafik tersimpan di `.local/focus3`.

## Regresi historis

Revisi konteks menuntut dua puncak yang menguji area yang sama, reaksi pada puncak ketika ada resistance terdahulu lebih tinggi, atau sapuan tipis level lokal yang segera ditolak. Pada dua panel pengembangan, seluruh 16 alarm palsu tambahan dari aturan sapuan lama ditolak. Tetap ada satu alarm palsu dari jalur lama, dan kandidat konteks tidak menambah FP di kedua panel tersebut. Revisi rebound mempertahankan hasil pada 16 kasus, menolak kenaikan berlanjut serta overlap dangkal, dan menambah jalur penolakan candle merah pada puncak rebound.

## Uji pertama pada 96 grafik Gemini

| Versi | TP | FP | FN | Presisi | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| 3.1.5 | 6 | 6 | 11 | 50% | 35,29% | 41,38% |
| Sapuan lama | 10 | 6 | 7 | 62,50% | 58,82% | 60,61% |
| Konteks, terkunci sebelum uji | 10 | 7 | 7 | 58,82% | 58,82% | 58,82% |
| Rebound, uji ulang setelah perbaikan | 13 | 3 | 4 | 81,25% | 76,47% | 78,79% |

Dari 96 grafik, 83 memiliki konsensus dan 17 positif. Perubahan rebound dikembangkan dari kesalahan di panel ini. Lima deteksi rebound berada di luar konsensus.

## Uji kedua pada 72 grafik Kraken

Tanggal akhir berbeda dari Gemini dan tiga panel internal sebelumnya. Sebagian periode harga masih beririsan dengan penelitian lintas bursa. Ambil 24 tanggal acak dan 48 dekat puncak. Terdapat 54 label tegas, 14 positif dan 18 tanpa konsensus.

| Versi | TP | FP | FN | Presisi | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| 3.1.5 | 8 | 6 | 6 | 57,14% | 57,14% | 57,14% |
| Sapuan lama, pembanding tambahan | 13 | 1 | 1 | 92,86% | 92,86% | 92,86% |
| Konteks | 13 | 0 | 1 | 100% | 92,86% | 96,30% |
| Rebound, terkunci sebelum uji | 13 | 0 | 1 | 100% | 92,86% | 96,30% |

Rebound melewati ketiga ambang pada panel keseluruhan yang mencakup sampel pilihan. Bagian acak hanya memiliki satu positif yang disepakati, dan terdeteksi oleh semua versi utama. Enam dari 19 deteksi rebound dikeluarkan karena kedua penilai belum sepakat. Acuan cocok dengan kedua penilai pada 11 dari 13 temuan benar. Interval Wilson 95% adalah 77,19–100% untuk presisi dan 68,53–98,73% untuk recall. Skor belum cukup untuk menyimpulkan bahwa target bertahan pada aliran harian biasa.

Keputusan per grafik cocok dengan pemrosesan kronologis. Mengubah 32 candle terakhir tidak mengubah keputusan sebelumnya. Hasil internal tidak memengaruhi aplikasi. Bullish Retest tetap mengikuti uji prospektif tersendiri.

[Protokol Gemini](RESISTANCE-CONTEXT-PROTOCOL.md) · [Protokol Kraken](RESISTANCE-REBOUND-PROTOCOL.md) · [Kunci kandidat terakhir](resistance-rebound-lock.json)

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m focus3.resistance_check
& $py -m focus3.resistance_check --replay
& $py -m focus3.resistance_check --kraken
Pop-Location
```
