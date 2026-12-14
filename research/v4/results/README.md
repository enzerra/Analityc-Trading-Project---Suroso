# BackSketch V4 · Prediksi arah SOL/USD 14 hari

**MultiROCKET-Hydra ringkas** terpilih dari hasil 2024–2025 dan belum lolos syarat uji bayangan. **V3 tetap aktif.**

Pada 2026 kandidat benar **149/321** kali (46,42%) pada seri harian CoinGecko. Selisih akurasi terhadap mayoritas data latih sebesar **+1,87 poin persentase**. Interval bootstrap 95% berkisar dari −14,95 sampai +20,56 poin persentase. Interval ini mencakup nol. Belum ada bukti kuat bahwa kandidat mengungguli mayoritas.

Sebagai pembanding, tebakan selalu turun benar 178/321 kali (55,45%). Angka ini menggambarkan proporsi harga yang turun. Menebak satu arah menghasilkan balanced accuracy 50% ketika kedua arah muncul.

## Hasil utama

Kolom 2024, 2025 dan 2026 menampilkan balanced accuracy, rata-rata tingkat keberhasilan untuk arah naik dan turun. Kolom terakhir menghitung seluruh prediksi, termasuk harga datar sebagai salah. Pemilihan hanya memakai rata-rata 2024 dan 2025.

| Metode | 2024 | 2025 | Rerata 2024–25 | 2026 | Benar 2026 | Akurasi 2026 |
|---|---:|---:|---:|---:|---:|---:|
| Random Forest | 40,91% | 47,49% | 44,20% | 41,55% | 132/321 | 41,12% |
| XGBoost | 43,64% | 46,70% | 45,17% | 43,22% | 136/321 | 42,37% |
| LightGBM | 44,46% | 44,70% | 44,58% | 44,96% | 140/321 | 43,61% |
| MultiROCKET-Hydra ringkas | 46,56% | 56,42% | 51,49% | 47,15% | 149/321 | 46,42% |
| Mayoritas data latih | 50,00% | 50,00% | 50,00% | 50,00% | 143/321 | 44,55% |
| Momentum 20 candle | 45,53% | 57,38% | 51,46% | 41,00% | 133/321 | 41,43% |
| Selalu naik | 50,00% | 50,00% | 50,00% | 50,00% | 143/321 | 44,55% |
| Selalu turun | 50,00% | 50,00% | 50,00% | 50,00% | 178/321 | 55,45% |

Jumlah tanggal uji dan hasil datar per tahun penutupan (UTC)

- 2024 mencakup 352 tanggal dengan 0 harga datar.
- 2025 mencakup 351 tanggal dengan 0 harga datar.
- 2026 mencakup 321 tanggal dengan 0 harga datar.

## Perbandingan dengan sinyal pola V3

Ada **42 dari 43** kejadian V3 yang punya label dan tanggal uji 14 hari yang cocok. Satu tanggal dapat memuat beberapa pola. Perbandingan ini hanya berlaku untuk kejadian bersama pada 2024–2026. Model arah tidak mengukur kualitas pencarian sketsa atau ketepatan pengenalan bentuk.

| Tahun | Metode | Benar | Akurasi |
|---|---|---:|---:|
| 2024 | MultiROCKET-Hydra ringkas | 2/10 | 20,00% |
| 2024 | V3 | 2/10 | 20,00% |
| 2025 | MultiROCKET-Hydra ringkas | 9/14 | 64,29% |
| 2025 | V3 | 4/14 | 28,57% |
| 2026 | MultiROCKET-Hydra ringkas | 6/18 | 33,33% |
| 2026 | V3 | 8/18 | 44,44% |
| Gabungan | Mayoritas data latih | 19/42 | 45,24% |
| Gabungan | Momentum 20 candle | 19/42 | 45,24% |
| Gabungan | MultiROCKET-Hydra ringkas | 17/42 | 40,48% |
| Gabungan | V3 | 14/42 | 33,33% |

## Syarat uji bayangan

- [ ] Balanced accuracy di atas 50% setiap tahun
- [x] Akurasi 2026 mengungguli mayoritas dan momentum
- [x] Akurasi pada kejadian yang sama setidaknya menyamai V3
- [ ] Batas bawah selisih terhadap mayoritas di atas nol

## Uji tambahan MultiROCKET-Hydra ringkas pada 2026

Setiap baris memakai model yang dilatih ulang untuk seri dan horizon itu. Beberapa seri berasal dari transaksi yang sama. Baca terpisah.

| Sumber dan interval SOL/USD | Horizon | Prediksi | Akurasi | Balanced accuracy | Mayoritas | Momentum |
|---|---:|---:|---:|---:|---:|---:|
| CoinGecko 1 hari | 7 hari | 328 | 53,35% | 54,68% | 42,07% | 50,91% |
| CoinGecko 1 hari | 14 hari | 321 | 46,42% | 47,15% | 44,55% | 41,43% |
| CoinGecko 1 hari | 30 hari | 305 | 51,48% | 52,66% | 42,95% | 38,36% |
| Coinbase 1 hari | 7 hari | 287 | 52,96% | 53,13% | 56,45% | 51,92% |
| Coinbase 1 hari | 14 hari | 273 | 50,55% | 50,76% | 54,95% | 42,86% |
| Coinbase 1 hari | 30 hari | 241 | 58,92% | 59,55% | 46,06% | 41,08% |
| Coinbase 4 jam | 7 hari | 1886 | 47,77% | 48,41% | 57,79% | 54,08% |
| Coinbase 4 jam | 14 hari | 1802 | 50,33% | 50,53% | 57,05% | 55,88% |
| Coinbase 4 jam | 30 hari | 1610 | 47,45% | 47,58% | 45,40% | 51,24% |
| Coinbase 1 jam | 7 hari | 7643 | 50,01% | 50,17% | 58,18% | 49,13% |
| Coinbase 1 jam | 14 hari | 7307 | 50,70% | 50,05% | 57,89% | 51,68% |
| Coinbase 1 jam | 30 hari | 6539 | 50,05% | 50,15% | 44,67% | 50,13% |

## Batas interpretasi

- Seluruh tahun ini pernah ditinjau dalam riset terdahulu. Pengujian 2026 terpisah dari pemilihan kandidat namun tetap retrospektif. Periode pasar baru dibutuhkan.
- Jendela 14 hari saling tumpang tindih. Interval memakai 5.000 sampel blok melingkar 28 hari berpasangan dan hanya berlaku untuk selisih utama tahun 2026.
- Tiga model pohon memakai sembilan indikator dan kurva 32 titik. MultiROCKET-Hydra ringkas hanya memakai kurva. Paket fitur dan model dinilai bersama.
- Akurasi arah tidak mengukur laba, biaya transaksi, slippage atau risiko kerugian.

[Protokol](../PROTOCOL-ML.md) · [Cara mengulang](../README.md) · [Seluruh 14 seri dan 4 pembanding](scores.csv) · [Per kejadian V3, agregat tahunan](v3_comparison.csv) · [Keputusan](decision.json)
