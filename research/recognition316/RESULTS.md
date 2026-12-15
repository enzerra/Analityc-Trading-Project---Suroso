# D–E · Perbandingan per pola

Setiap panah menunjukkan **3.1.5 → kandidat terkunci**. n menghitung keputusan yang berlabel tegas. Valid = TP + FN. Sinyal = TP + FP hanya pada sel yang dinilai. Tanda — berarti penyebut nol. Gabungan menggunakan jumlah TP, FP dan FN seluruh kelas. Angka dibulatkan dari [comparison.csv](comparison.csv). Lihat [metrics.csv](metrics.csv) untuk TN, pengecualian, keterlambatan, duplikasi, alarm per 30 hari dan interval 95%, serta [paired.csv](paired.csv) untuk ketidakpastian selisih F1.

## Pilot baru SOL/USD · 60 grafik Coinbase, konteks 38 candle

Satu penilai AI terpisah menilai semua 18 pola pada 30 tanggal acak dan 30 tanggal berturut-turut. Ada 34 label positif pada tujuh pola. Tidak ada dasar untuk menghitung recall sebelas pola lainnya. Ketiadaan positif dapat terjadi pada sampel kecil. Sinyal di tanggal berlabel negatif tetap dihitung sebagai FP. Pemindaian dengan seluruh riwayat memberi hitungan sama pada kedua kelompok. Jangan menggabungkan skor kedua panjang konteks.

| Pola | n | Valid | Sinyal | TP | FN | FP | Presisi % | Recall % | F1 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Double Bottom | 60 | 0 | 0 → 1 | 0 → 0 | 0 → 0 | 0 → 1 | — → 0,00 | — → — | — → 0,00 |
| Double Top | 60 | 0 | 0 → 1 | 0 → 0 | 0 → 0 | 0 → 1 | — → 0,00 | — → — | — → 0,00 |
| Inverse Head & Shoulders | 60 | 0 | 0 → 3 | 0 → 0 | 0 → 0 | 0 → 3 | — → 0,00 | — → — | — → 0,00 |
| Head & Shoulders | 60 | 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — → — | — → — | — → — |
| Support Bounce | 50 | 15 | 6 → 6 | 5 → 5 | 10 → 10 | 1 → 1 | 83,33 → 83,33 | 33,33 → 33,33 | 47,62 → 47,62 |
| Resistance Rejection | 53 | 6 | 3 → 3 | 3 → 3 | 3 → 3 | 0 → 0 | 100,00 → 100,00 | 50,00 → 50,00 | 66,67 → 66,67 |
| Resistance Breakout | 60 | 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — → — | — → — | — → — |
| Support Breakdown | 57 | 1 | 1 → 1 | 1 → 1 | 0 → 0 | 0 → 0 | 100,00 → 100,00 | 100,00 → 100,00 | 100,00 → 100,00 |
| Bullish Retest | 59 | 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — → — | — → — | — → — |
| Bearish Retest | 58 | 0 | 1 → 0 | 0 → 0 | 0 → 0 | 1 → 0 | 0,00 → — | — → — | 0,00 → — |
| Ascending Triangle | 60 | 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — → — | — → — | — → — |
| Descending Triangle | 59 | 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — → — | — → — | — → — |
| Triple Bottom | 60 | 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — → — | — → — | — → — |
| Triple Top | 60 | 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — → — | — → — | — → — |
| Bullish Engulfing | 58 | 3 | 3 → 3 | 3 → 3 | 0 → 0 | 0 → 0 | 100,00 → 100,00 | 100,00 → 100,00 | 100,00 → 100,00 |
| Bearish Engulfing | 57 | 3 | 0 → 1 | 0 → 1 | 3 → 2 | 0 → 0 | — → 100,00 | 0,00 → 33,33 | 0,00 → 50,00 |
| Bullish Pin Bar | 57 | 3 | 1 → 1 | 1 → 1 | 2 → 2 | 0 → 0 | 100,00 → 100,00 | 33,33 → 33,33 | 50,00 → 50,00 |
| Bearish Pin Bar | 58 | 3 | 2 → 2 | 2 → 2 | 1 → 1 | 0 → 0 | 100,00 → 100,00 | 66,67 → 66,67 | 80,00 → 80,00 |
| **Gabungan** | 1046 | 34 | 17 → 22 | 15 → 16 | 19 → 18 | 2 → 6 | 88,24 → 72,73 | 44,12 → 47,06 | 58,82 → 57,14 |

## Uji waktu 2026 · lintas aset

Sebanyak 146 aset dengan penutupan jendela paling awal 7 Februari. Seluruh jendela 38 hari berada dalam 2026. Ini pengujian retrospektif dengan label lama. Sebagian besar positif berasal dari grafik pilihan. Hasil tiap kelompok tersedia dalam baris 2026-challenge dan 2026-random.

| Pola | n | Valid | Sinyal | TP | FN | FP | Presisi % | Recall % | F1 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Double Bottom | 52 | 4 | 5 → 6 | 4 → 4 | 0 → 0 | 1 → 2 | 80,00 → 66,67 | 100,00 → 100,00 | 88,89 → 80,00 |
| Double Top | 51 | 5 | 4 → 5 | 4 → 5 | 1 → 0 | 0 → 0 | 100,00 → 100,00 | 80,00 → 100,00 | 88,89 → 100,00 |
| Inverse Head & Shoulders | 67 | 7 | 3 → 9 | 1 → 4 | 6 → 3 | 2 → 5 | 33,33 → 44,44 | 14,29 → 57,14 | 20,00 → 50,00 |
| Head & Shoulders | 67 | 5 | 3 → 4 | 1 → 2 | 4 → 3 | 2 → 2 | 33,33 → 50,00 | 20,00 → 40,00 | 25,00 → 44,44 |
| Support Bounce | 61 | 15 | 17 → 17 | 13 → 13 | 2 → 2 | 4 → 4 | 76,47 → 76,47 | 86,67 → 86,67 | 81,25 → 81,25 |
| Resistance Rejection | 61 | 18 | 14 → 15 | 12 → 13 | 6 → 5 | 2 → 2 | 85,71 → 86,67 | 66,67 → 72,22 | 75,00 → 78,79 |
| Resistance Breakout | 58 | 14 | 11 → 11 | 11 → 11 | 3 → 3 | 0 → 0 | 100,00 → 100,00 | 78,57 → 78,57 | 88,00 → 88,00 |
| Support Breakdown | 61 | 8 | 9 → 9 | 8 → 8 | 0 → 0 | 1 → 1 | 88,89 → 88,89 | 100,00 → 100,00 | 94,12 → 94,12 |
| Bullish Retest | 49 | 9 | 4 → 4 | 3 → 3 | 6 → 6 | 1 → 1 | 75,00 → 75,00 | 33,33 → 33,33 | 46,15 → 46,15 |
| Bearish Retest | 54 | 1 | 1 → 1 | 1 → 1 | 0 → 0 | 0 → 0 | 100,00 → 100,00 | 100,00 → 100,00 | 100,00 → 100,00 |
| Ascending Triangle | 65 | 5 | 4 → 5 | 2 → 3 | 3 → 2 | 2 → 2 | 50,00 → 60,00 | 40,00 → 60,00 | 44,44 → 60,00 |
| Descending Triangle | 62 | 13 | 8 → 10 | 6 → 7 | 7 → 6 | 2 → 3 | 75,00 → 70,00 | 46,15 → 53,85 | 57,14 → 60,87 |
| Triple Bottom | 78 | 7 | 2 → 15 | 1 → 5 | 6 → 2 | 1 → 10 | 50,00 → 33,33 | 14,29 → 71,43 | 22,22 → 45,45 |
| Triple Top | 84 | 6 | 5 → 5 | 4 → 4 | 2 → 2 | 1 → 1 | 80,00 → 80,00 | 66,67 → 66,67 | 72,73 → 72,73 |
| Bullish Engulfing | 55 | 6 | 6 → 6 | 6 → 6 | 0 → 0 | 0 → 0 | 100,00 → 100,00 | 100,00 → 100,00 | 100,00 → 100,00 |
| Bearish Engulfing | 56 | 15 | 15 → 16 | 14 → 15 | 1 → 0 | 1 → 1 | 93,33 → 93,75 | 93,33 → 100,00 | 93,33 → 96,77 |
| Bullish Pin Bar | 69 | 11 | 11 → 11 | 11 → 11 | 0 → 0 | 0 → 0 | 100,00 → 100,00 | 100,00 → 100,00 | 100,00 → 100,00 |
| Bearish Pin Bar | 68 | 25 | 25 → 25 | 25 → 25 | 0 → 0 | 0 → 0 | 100,00 → 100,00 | 100,00 → 100,00 | 100,00 → 100,00 |
| **Gabungan** | 1118 | 174 | 147 → 174 | 127 → 140 | 47 → 34 | 20 → 34 | 86,39 → 80,46 | 72,99 → 80,46 | 79,13 → 80,46 |

## SOL/USD · empat pembalikan pada label lama

### T35 · sampel pilihan 2022–2025

| Pola | n | Valid | Sinyal | TP | FN | FP | Presisi % | Recall % | F1 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Double Bottom | 11 | 4 | 0 → 3 | 0 → 2 | 4 → 2 | 0 → 1 | — → 66,67 | 0,00 → 50,00 | 0,00 → 57,14 |
| Double Top | 12 | 4 | 1 → 2 | 1 → 2 | 3 → 2 | 0 → 0 | 100,00 → 100,00 | 25,00 → 50,00 | 40,00 → 66,67 |
| Inverse Head & Shoulders | 9 | 2 | 0 → 5 | 0 → 2 | 2 → 0 | 0 → 3 | — → 40,00 | 0,00 → 100,00 | 0,00 → 57,14 |
| Head & Shoulders | 8 | 2 | 0 → 0 | 0 → 0 | 2 → 2 | 0 → 0 | — → — | 0,00 → 0,00 | 0,00 → 0,00 |
| **Gabungan** | 40 | 12 | 1 → 10 | 1 → 6 | 11 → 6 | 0 → 4 | 100,00 → 60,00 | 8,33 → 50,00 | 15,38 → 54,55 |

### T40 · sampel pilihan 2026

| Pola | n | Valid | Sinyal | TP | FN | FP | Presisi % | Recall % | F1 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Double Bottom | 15 | 4 | 2 → 7 | 2 → 2 | 2 → 2 | 0 → 5 | 100,00 → 28,57 | 50,00 → 50,00 | 66,67 → 36,36 |
| Double Top | 15 | 6 | 1 → 5 | 0 → 2 | 6 → 4 | 1 → 3 | 0,00 → 40,00 | 0,00 → 33,33 | 0,00 → 36,36 |
| Inverse Head & Shoulders | 6 | 2 | 0 → 6 | 0 → 2 | 2 → 0 | 0 → 4 | — → 33,33 | 0,00 → 100,00 | 0,00 → 50,00 |
| Head & Shoulders | 6 | 3 | 0 → 0 | 0 → 0 | 3 → 3 | 0 → 0 | — → — | 0,00 → 0,00 | 0,00 → 0,00 |
| **Gabungan** | 42 | 15 | 3 → 18 | 2 → 6 | 13 → 9 | 1 → 12 | 66,67 → 33,33 | 13,33 → 40,00 | 22,22 → 36,36 |

### T41 · review 2020–2021

| Pola | n | Valid | Sinyal | TP | FN | FP | Presisi % | Recall % | F1 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Double Bottom | 575 | 13 | 6 → 15 | 5 → 9 | 8 → 4 | 1 → 6 | 83,33 → 60,00 | 38,46 → 69,23 | 52,63 → 64,29 |
| Double Top | 575 | 12 | 4 → 9 | 4 → 7 | 8 → 5 | 0 → 2 | 100,00 → 77,78 | 33,33 → 58,33 | 50,00 → 66,67 |
| Inverse Head & Shoulders | 575 | 2 | 1 → 21 | 1 → 1 | 1 → 1 | 0 → 20 | 100,00 → 4,76 | 50,00 → 50,00 | 66,67 → 8,70 |
| Head & Shoulders | 575 | 1 | 2 → 7 | 1 → 1 | 0 → 0 | 1 → 6 | 50,00 → 14,29 | 100,00 → 100,00 | 66,67 → 25,00 |
| **Gabungan** | 2300 | 28 | 13 → 52 | 11 → 18 | 17 → 10 | 2 → 34 | 84,62 → 34,62 | 39,29 → 64,29 | 53,66 → 45,00 |

## Replikasi panel 3.1.5

Terdapat irisan dengan validasi parameter tahun 2024–2025. Angka kandidat di bagian ini hanya deskriptif.

### Pilihan · 192 grafik dengan dua pertanyaan per grafik

| Pola | n | Valid | Sinyal | TP | FN | FP | Presisi % | Recall % | F1 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Double Bottom | 15 | 7 | 5 → 7 | 5 → 7 | 2 → 0 | 0 → 0 | 100,00 → 100,00 | 71,43 → 100,00 | 83,33 → 100,00 |
| Double Top | 13 | 5 | 5 → 5 | 5 → 5 | 0 → 0 | 0 → 0 | 100,00 → 100,00 | 100,00 → 100,00 | 100,00 → 100,00 |
| Inverse Head & Shoulders | 26 | 4 | 3 → 6 | 2 → 4 | 2 → 0 | 1 → 2 | 66,67 → 66,67 | 50,00 → 100,00 | 57,14 → 80,00 |
| Head & Shoulders | 26 | 2 | 0 → 0 | 0 → 0 | 2 → 2 | 0 → 0 | — → — | 0,00 → 0,00 | 0,00 → 0,00 |
| Support Bounce | 14 | 4 | 6 → 6 | 4 → 4 | 0 → 0 | 2 → 2 | 66,67 → 66,67 | 100,00 → 100,00 | 80,00 → 80,00 |
| Resistance Rejection | 16 | 9 | 8 → 8 | 7 → 7 | 2 → 2 | 1 → 1 | 87,50 → 87,50 | 77,78 → 77,78 | 82,35 → 82,35 |
| Resistance Breakout | 15 | 7 | 6 → 6 | 6 → 6 | 1 → 1 | 0 → 0 | 100,00 → 100,00 | 85,71 → 85,71 | 92,31 → 92,31 |
| Support Breakdown | 16 | 7 | 8 → 8 | 7 → 7 | 0 → 0 | 1 → 1 | 87,50 → 87,50 | 100,00 → 100,00 | 93,33 → 93,33 |
| Bullish Retest | 14 | 5 | 4 → 4 | 4 → 4 | 1 → 1 | 0 → 0 | 100,00 → 100,00 | 80,00 → 80,00 | 88,89 → 88,89 |
| Bearish Retest | 12 | 3 | 2 → 2 | 2 → 2 | 1 → 1 | 0 → 0 | 100,00 → 100,00 | 66,67 → 66,67 | 80,00 → 80,00 |
| Ascending Triangle | 32 | 10 | 9 → 11 | 7 → 9 | 3 → 1 | 2 → 2 | 77,78 → 81,82 | 70,00 → 90,00 | 73,68 → 85,71 |
| Descending Triangle | 29 | 8 | 6 → 6 | 6 → 6 | 2 → 2 | 0 → 0 | 100,00 → 100,00 | 75,00 → 75,00 | 85,71 → 85,71 |
| Triple Bottom | 28 | 4 | 2 → 4 | 2 → 3 | 2 → 1 | 0 → 1 | 100,00 → 75,00 | 50,00 → 75,00 | 66,67 → 75,00 |
| Triple Top | 29 | 7 | 5 → 6 | 5 → 6 | 2 → 1 | 0 → 0 | 100,00 → 100,00 | 71,43 → 85,71 | 83,33 → 92,31 |
| Bullish Engulfing | 16 | 8 | 8 → 8 | 8 → 8 | 0 → 0 | 0 → 0 | 100,00 → 100,00 | 100,00 → 100,00 | 100,00 → 100,00 |
| Bearish Engulfing | 16 | 8 | 8 → 8 | 8 → 8 | 0 → 0 | 0 → 0 | 100,00 → 100,00 | 100,00 → 100,00 | 100,00 → 100,00 |
| Bullish Pin Bar | 16 | 8 | 8 → 8 | 8 → 8 | 0 → 0 | 0 → 0 | 100,00 → 100,00 | 100,00 → 100,00 | 100,00 → 100,00 |
| Bearish Pin Bar | 16 | 8 | 8 → 8 | 8 → 8 | 0 → 0 | 0 → 0 | 100,00 → 100,00 | 100,00 → 100,00 | 100,00 → 100,00 |
| **Gabungan** | 349 | 114 | 101 → 111 | 94 → 102 | 20 → 12 | 7 → 9 | 93,07 → 91,89 | 82,46 → 89,47 | 87,44 → 90,67 |

### Acak · 32 grafik dengan 18 pertanyaan per grafik

| Pola | n | Valid | Sinyal | TP | FN | FP | Presisi % | Recall % | F1 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Double Bottom | 32 | 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — → — | — → — | — → — |
| Double Top | 31 | 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — → — | — → — | — → — |
| Inverse Head & Shoulders | 32 | 0 | 0 → 4 | 0 → 0 | 0 → 0 | 0 → 4 | — → 0,00 | — → — | — → 0,00 |
| Head & Shoulders | 32 | 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — → — | — → — | — → — |
| Support Bounce | 29 | 9 | 5 → 6 | 5 → 5 | 4 → 4 | 0 → 1 | 100,00 → 83,33 | 55,56 → 55,56 | 71,43 → 66,67 |
| Resistance Rejection | 27 | 4 | 1 → 2 | 1 → 2 | 3 → 2 | 0 → 0 | 100,00 → 100,00 | 25,00 → 50,00 | 40,00 → 66,67 |
| Resistance Breakout | 31 | 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — → — | — → — | — → — |
| Support Breakdown | 30 | 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — → — | — → — | — → — |
| Bullish Retest | 31 | 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — → — | — → — | — → — |
| Bearish Retest | 32 | 0 | 1 → 1 | 0 → 0 | 0 → 0 | 1 → 1 | 0,00 → 0,00 | — → — | 0,00 → 0,00 |
| Ascending Triangle | 32 | 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — → — | — → — | — → — |
| Descending Triangle | 32 | 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — → — | — → — | — → — |
| Triple Bottom | 32 | 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — → — | — → — | — → — |
| Triple Top | 32 | 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — → — | — → — | — → — |
| Bullish Engulfing | 30 | 2 | 0 → 1 | 0 → 1 | 2 → 1 | 0 → 0 | — → 100,00 | 0,00 → 50,00 | 0,00 → 66,67 |
| Bearish Engulfing | 31 | 0 | 0 → 1 | 0 → 0 | 0 → 0 | 0 → 1 | — → 0,00 | — → — | — → 0,00 |
| Bullish Pin Bar | 29 | 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — → — | — → — | — → — |
| Bearish Pin Bar | 30 | 1 | 1 → 1 | 1 → 1 | 0 → 0 | 0 → 0 | 100,00 → 100,00 | 100,00 → 100,00 | 100,00 → 100,00 |
| **Gabungan** | 555 | 16 | 8 → 16 | 7 → 9 | 9 → 7 | 1 → 7 | 87,50 → 56,25 | 43,75 → 56,25 | 58,33 → 56,25 |

## Tiga arsip lintas aset lengkap · pengembangan dan pengujian tercampur

| Pola | n | Valid | Sinyal | TP | FN | FP | Presisi % | Recall % | F1 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Double Bottom | 275 | 46 | 44 → 55 | 41 → 45 | 5 → 1 | 3 → 10 | 93,18 → 81,82 | 89,13 → 97,83 | 91,11 → 89,11 |
| Double Top | 263 | 37 | 34 → 39 | 33 → 36 | 4 → 1 | 1 → 3 | 97,06 → 92,31 | 89,19 → 97,30 | 92,96 → 94,74 |
| Inverse Head & Shoulders | 316 | 29 | 16 → 49 | 11 → 20 | 18 → 9 | 5 → 29 | 68,75 → 40,82 | 37,93 → 68,97 | 48,89 → 51,28 |
| Head & Shoulders | 312 | 27 | 18 → 28 | 13 → 18 | 14 → 9 | 5 → 10 | 72,22 → 64,29 | 48,15 → 66,67 | 57,78 → 65,45 |
| Support Bounce | 230 | 56 | 56 → 58 | 47 → 48 | 9 → 8 | 9 → 10 | 83,93 → 82,76 | 83,93 → 85,71 | 83,93 → 84,21 |
| Resistance Rejection | 235 | 62 | 52 → 54 | 47 → 49 | 15 → 13 | 5 → 5 | 90,38 → 90,74 | 75,81 → 79,03 | 82,46 → 84,48 |
| Resistance Breakout | 249 | 50 | 41 → 43 | 41 → 43 | 9 → 7 | 0 → 0 | 100,00 → 100,00 | 82,00 → 86,00 | 90,11 → 92,47 |
| Support Breakdown | 250 | 53 | 51 → 51 | 48 → 48 | 5 → 5 | 3 → 3 | 94,12 → 94,12 | 90,57 → 90,57 | 92,31 → 92,31 |
| Bullish Retest | 263 | 37 | 25 → 24 | 24 → 22 | 13 → 15 | 1 → 2 | 96,00 → 91,67 | 64,86 → 59,46 | 77,42 → 72,13 |
| Bearish Retest | 271 | 34 | 31 → 26 | 27 → 23 | 7 → 11 | 4 → 3 | 87,10 → 88,46 | 79,41 → 67,65 | 83,08 → 76,67 |
| Ascending Triangle | 303 | 40 | 31 → 34 | 25 → 27 | 15 → 13 | 6 → 7 | 80,65 → 79,41 | 62,50 → 67,50 | 70,42 → 72,97 |
| Descending Triangle | 300 | 47 | 36 → 44 | 27 → 32 | 20 → 15 | 9 → 12 | 75,00 → 72,73 | 57,45 → 68,09 | 65,06 → 70,33 |
| Triple Bottom | 311 | 25 | 13 → 42 | 10 → 19 | 15 → 6 | 3 → 23 | 76,92 → 45,24 | 40,00 → 76,00 | 52,63 → 56,72 |
| Triple Top | 321 | 34 | 19 → 30 | 17 → 24 | 17 → 10 | 2 → 6 | 89,47 → 80,00 | 50,00 → 70,59 | 64,15 → 75,00 |
| Bullish Engulfing | 255 | 49 | 47 → 50 | 46 → 47 | 3 → 2 | 1 → 3 | 97,87 → 94,00 | 93,88 → 95,92 | 95,83 → 94,95 |
| Bearish Engulfing | 261 | 57 | 55 → 61 | 53 → 57 | 4 → 0 | 2 → 4 | 96,36 → 93,44 | 92,98 → 100,00 | 94,64 → 96,61 |
| Bullish Pin Bar | 256 | 60 | 60 → 60 | 60 → 60 | 0 → 0 | 0 → 0 | 100,00 → 100,00 | 100,00 → 100,00 | 100,00 → 100,00 |
| Bearish Pin Bar | 256 | 60 | 61 → 61 | 59 → 59 | 1 → 1 | 2 → 2 | 96,72 → 96,72 | 98,33 → 98,33 | 97,52 → 97,52 |
| **Gabungan** | 4927 | 803 | 690 → 809 | 629 → 677 | 174 → 126 | 61 → 132 | 91,16 → 83,68 | 78,33 → 84,31 | 84,26 → 84,00 |

[Ke laporan utama](README.md) · [Audit T35 per tanggal](t41.md) · [Daftar semua kesalahan](errors.csv)
