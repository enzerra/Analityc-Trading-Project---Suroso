# A dan C · Dari harga mentah ke keputusan pada D

## Alur 3.1.5 yang diaudit

1. [market.py](../../apps/api/app/market.py) mengambil SOL/USD harian, menggunakan cache PostgreSQL, dan memeriksa timestamp dalam milidetik pada tengah malam UTC. Timestamp berarti waktu tutup menurut [dokumentasi OHLC CoinGecko](https://docs.coingecko.com/reference/coins-id-ohlc-range). Hari D adalah tanggal UTC sebelumnya. Fungsi parse menolak harga tidak positif, tidak terbatas, OHLC mustahil dan duplikat bertentangan. Duplikat identik disatukan. Hari yang belum selesai dilewati. Coverage mencatat hari hilang. [Pembaca riset](../../apps/api/recognition316/inputs.py) memakai validasi lebih ketat atas waktu ganda, urutan dan volume. Harga penutupan menjadi price untuk DTW.
2. [runs.py](../../apps/api/app/runs.py) membekukan pasar dan pola untuk permintaan backtest serta memanggil scan per pola. Seri awal mengikuti rentang permintaan. Pembentukan sebelum awal rentang dapat tidak terlihat. Replay kontinu riset menggunakan data sebelum periode laporan. Untuk replikasi panel lama batas seri asli tetap berlaku.
3. [Migrasi 004](../../apps/api/alembic/versions/004_builtin.py) menyediakan dua templat Double dan dua bahu. [matching.py](../../apps/api/app/engine/matching.py) memakai 5–17 candle untuk Double dan 7–13 untuk bahu pada jalur jendela penuh. Celah waktu menggugurkan jendela. Harga akhir pada salinan untuk skor dibatasi hingga 20% rentang di luar ekstrem sebelumnya. Nilai mentah tetap dipakai untuk konfirmasi. Interpolasi linier ke 32 titik, normalisasi min–maks per seri, dan penolakan kurva datar mendahului DTW. Pita ±3, biaya absolut, prioritas seri diagonal lalu vertikal lalu horizontal. Skor adalah 100 × (1 − biaya per langkah), dibatasi 0–100.
4. Ambang 85 hanya membuka pemeriksaan [aturan pembalikan](../../apps/api/app/engine/rules.py). Urutan, ekstrem, simetri, garis leher, tren lima penutupan atau impuls lokal, tinggi serta jarak antarbelokan masih diperiksa. [swings.py](../../apps/api/app/engine/swings.py) juga mencari inti pivot pada hari tanpa kecocokan jalur utama. Detail 11 kegagalan dan tiga FP SOL tersedia dalam [audit eksekusi](t41.md).
5. [presets.py](../../apps/api/app/engine/presets.py) menetapkan ohlc-6. Empat belas arah lain memakai aturan OHLC. Umumnya ada konteks 30 candle, radius pivot dua, median rentang 14 dan setengah zona seperempat rentang tipikal. Retest memiliki batas tujuh hari. Pin mensyaratkan badan 4%–⅓, sumbu utama ≥65%, seberang ≤⅙. Engulfing memeriksa dua badan, rasio dan tren. Mengubah ambang DTW tidak memengaruhi ketujuh keluarga ini.
6. Untuk kemiripan, dedupe memilih skor tertinggi per tanggal dan arah dalam satu scan. Ia menekan kandidat searah yang tumpang tindih sedikitnya 50% (IoU) dalam tiga hari dari sinyal yang disimpan. Jalur OHLC menghasilkan satu bukti per aturan dan D. Peringkat top_five bersifat retrospektif. Daftar yang masuk peringkat dapat bergeser saat data baru tiba. Daftar ini tidak dijadikan log konfirmasi live.
7. API yang diperiksa menjalankan backtest pada permintaan. Belum ada jurnal FORMING/CONFIRMED/INVALIDATED persisten yang mengalir dari bursa. Kandidat diuji sebagai pustaka streaming dan simulasi lokal. Tidak ada perubahan skema, versi API, proses order atau algoritma terpasang.

## Cara membaca audit penolakan

[diagnose.py](../../apps/api/recognition316/diagnose.py) menyadap percabangan kode lama hanya saat dipanggil eksplisit. File [errors315.csv](errors315.csv) memiliki satu baris untuk setiap perbedaan tegas 3.1.5 pada tiga arsip. Jejak memuat kondisi sumber, nomor baris, frekuensi dan bukti penerimaan. Beberapa fungsi memproses banyak jendela dalam satu panggilan sehingga jejak dapat memuat percobaan sebelumnya. Jangan menyimpulkan baris terakhir selalu penyebab tunggal. Untuk SOL gunakan [trace per jendela](t41-cases.csv) dan [diagnostik pilot](pilot-errors.csv).

[errors.csv](errors.csv) menggabungkan sel berlabel yang salah pada salah satu mesin. Kolom label, baseline dan candidate bernilai 1 atau 0. Dua baris SOL-38 dan SOL-continuous menilai tanggal yang sama dalam dua konteks. [reversals.csv](reversals.csv) juga menampilkan penerimaan tak berlabel dengan nilai −1. Tidak ada penalti untuk −1. Pada kandidat, reason memberikan alasan bukti terpilih, alasan menunggu atau penolakan terakhir. Ini ringkasan per pola dan waktu, bukan daftar lengkap seluruh kombinasi titik yang ditolak.

## Definisi kandidat

Lihat [core.py](../../apps/api/recognition316/core.py), [profil terpilih](profile.json) dan [eksperimen](ablation.csv). Arah bearish memakai pencerminan tanda dengan high dan low dipertukarkan. Penjelasan di bawah mengikuti orientasi bullish. Semua harga dan level yang dilaporkan kembali ke koordinat asli.

- W membatasi umur titik awal dalam interval sebelum D. W=10 memungkinkan titik awal D−10. Konteks radius, tren dan volatilitas dapat melampaui batas itu. Profil mencoba batas 10/15/20/30/45/60/90/120. Skala log adalah kelas umur titik pertama, tanpa membuat salinan sinyal untuk tiap W. Pada retest, skala dan batas mengacu ke struktur saat breakout.
- U dihitung tanpa candle D. Median memakai sampai 14 rentang high−low. ATR sederhana memakai sampai 13 true range berurutan dari 14 candle sebelumnya, termasuk celah terhadap close sebelumnya. Blend adalah rerata kedua ukuran. Percent adalah kontrol tetap 2,5% dari close sebelumnya. Periode awal memakai data yang ada. Ini basis toleransi riset, tanpa pembobotan Wilder.
- Pivot penutupan pada radius r memerlukan r candle di kanan yang telah ditutup paling lambat D. Radius 1/2/4/8 diperiksa dari kecil ke besar. Pada plateau dipilih ujung terakhir. Pivot high/low untuk zona memakai radius dua dan harus sudah diketahui pada D−1. Tidak ada penghalusan terpusat atau penggeseran tanggal ke titik pivot.
- Mode geometry menerapkan bentuk dan proporsi. Mode pivot mengurangi pemeriksaan spesifik keluarga. Pada level sederhana kedua mode dapat identik. Mode free, band dan bank menambahkan DTW pada inti dari pivot pertama ke terakhir, setelah pemeriksaan geometri. Free tanpa batas pita efektif, band berpita tiga, bank memilih skor tertinggi dari delapan templat berpita. Variasi meliputi simetri, dua distorsi waktu, dua amplitudo ujung, gangguan sinus kecil dan dua lebar puncak. Templat tetap programatik. Tidak ada pelatihan harga masa depan.

| Pasangan | Syarat pokok dan konfirmasi | Profil terkunci per arah, urutan sesuai kolom kiri |
|---|---|---|
| Double Bottom / Double Top | Dua ekstrem dengan pemisah. Tren masuk minimal 35% tinggi H dari ekstrem dalam konteks sebelumnya dan titik pertama melewati median tren. H ≥ 0,22 U. Selisih ujung ≤ min(0,38 H, 0,24 H + 0,20 U). Penyimpangan kaki maksimum 0,10 H. Penutupan pertama melewati leher, jarak minimum 0,025 H. | Geometri 120 ATR / geometri 120 blend |
| Inverse Head & Shoulders / Head & Shoulders | Tiga ekstrem, kepala melampaui kedua bahu, dua titik leher diproyeksikan linier. Geometri menambah rasio durasi maksimum 4, tonjolan kepala dan masing-masing bahu ≥ 19% H, batas tinggi, selisih dan kaki seperti Double. Mode pivot mempertahankan tren, urutan, kepala dan penembusan pertama, melepas filter proporsi serta margin akhir. | Pivot 120 / geometri 120 percent |
| Support Bounce / Resistance Rejection | Satu pivot lalu sentuhan kembali dalam ±w, w=U/4. Penutupan di luar zona pada sisi asal. Tidak boleh ada kerusakan level oleh close lebih dari w atau wick lebih dari 2w di antara keduanya. Periksa arah kedatangan dan pemulihan minimal 20% rentang D. | Geometri 120 blend / 30 blend |
| Resistance Breakout / Support Breakdown | Dua dari enam ekstrem terakhir, jarak ≥3 bar dan beda ≤2w. Batas pusat adalah rerata. Belum pernah ada close melewati tepi sejak pivot pertama. Konfirmasi pada close minimal 1,2w dari pusat. Wick saja tidak cukup. | Geometri 30 blend / 120 blend |
| Bullish Retest / Bearish Retest | Cari penembusan menurut konfigurasi retest sendiri dalam tujuh bar sebelumnya. Bekukan pusat serta lebar saat itu. Sentuhan pertama harus masuk zona tanpa melampaui sisi jauh, lalu close kembali di sisi tembus. Sentuhan gagal menghabiskan peluang tersebut. | Keduanya geometri 120 blend |
| Ascending / Descending Triangle | Dua titik per sisi berselang-seling. Sisi datar sesuai zona dan sisi lain bergerak lebih dari w sehingga rentang mengecil. Pastikan close tetap di dalam dan D sebelum perpotongan. Penembusan harus melampaui tepi. Mode geometri juga membatasi pelanggaran wick. | Geometri 120 median / pivot 120 blend |
| Triple Bottom / Triple Top | Tiga dari tujuh pivot, selisih level ≤0,8 U. Antar-kunjungan ≥3 bar, rasio jarak ≤3. Kedalaman kedua pemisah ≥ maksimum dari 0,75 U, 1,5 kali sebaran dan 40% jarak leher. Periksa kerusakan, kunjungan keempat dan penembusan kedua pemisah dengan margin 2,5% kedalaman. Geometri meminta minimal dua bar tiap kaki. | Pivot 120 blend / geometri 120 median |
| Bullish / Bearish Engulfing | Dua badan berlawanan, badan kedua lebih besar dan meliputi badan pertama. Kedua rasio ≥10%, badan kedua ≥30%. Periksa tekanan sebelumnya melalui median empat close atau dua gerakan berturut-turut. | Keduanya geometri, konteks enam bar |
| Bullish / Bearish Pin Bar | Badan 4%–⅓, sumbu utama ≥65%, sisi jauh ≤⅙ dan posisi close di ujung yang sesuai. Varian geometri menambahkan tekanan sebelumnya, mode pivot terpilih melepasnya. | Keduanya pivot, satu bar |

Pada mode tanpa DTW nilai threshold terserialisasi sebagai nilai bawaan struktur konfigurasi dan tidak ikut memutuskan. Beberapa varian seri karena konteks 38 bar tidak bisa membedakan batas yang lebih panjang. Profil hasil seri mengikuti urutan percobaan, sehingga angka 120 tidak menyatakan optimum empiris.

## Jurnal dan batas operasional

[stream.py](../../apps/api/recognition316/stream.py) menolak candle terlalu dini, duplikat, waktu terbalik, OHLC tidak valid dan bucket melenceng. Waktu at adalah **waktu tutup logis**, bukan jam paket diterima. Waktu aktual kedatangan data, latensi jaringan dan revisi vendor tidak diukur.

- FORMING muncul saat struktur terpilih masih menunggu konfirmasi. Satu kandidat aktif per arah pola. Kandidat yang digantikan, rusak, kedaluwarsa atau terputus celah menghasilkan INVALIDATED saat perubahan teramati. Kandidat yang masih aktif pada akhir seri dibiarkan aktif.
- CONFIRMED adalah kejadian final. Pola satu atau dua candle dan kejadian tanpa tahap menunggu bisa langsung terkonfirmasi. first_seen lalu sama dengan at. Tidak dibuat status lama secara retroaktif.
- UID menyertakan seri, resolusi, arah aturan, titik acuan UTC dan waktu awal episode. Kunci pencegahan konfirmasi ulang memakai pola dan titik acuan pada satu seri. Jika rekonstruksi pivot berubah, dua susunan yang serupa secara visual dapat memiliki kunci berbeda. Satu pola lintas resolusi atau dua metode berbeda juga dapat menjelaskan gerakan yang sama.
- Pemindai menyimpan sampai 126 bar terbaru dan keputusan breakout sebelumnya. Replay historis memakai prefiks sampai 133 bar, menghitung ulang sampai tujuh penembusan tanpa cache. Keduanya berbagi aturan dan pencatatan status. Konsistensi tidak membuktikan kebenaran bentuk. Log dan himpunan konfirmasi tumbuh sepanjang umur instans. Untuk restart gunakan replay dari sumber lengkap. Belum ada checkpoint proses, koreksi vendor, atau daemon produksi.

Contoh integrasi dari folder apps/api dengan data terkunci, tanpa layanan eksternal.

```python
from recognition316.fit import load_profile
from recognition316.inputs import DAY, RULES, gecko, iso
from recognition316.stream import Scanner

def explain(k, at, decision):
    if k == 0:
        print(iso(at), RULES[k], decision.state, decision.reason)

scanner = Scanner("CoinGecko-SOL-USD", DAY, load_profile(), logger=explain)
for candle in gecko():
    for event in scanner.push(candle, asof=candle.time + DAY):
        print(event.uid, event.state, iso(event.at), iso(event.first_seen))
```

Dalam integrasi berjalan, kirim waktu UTC yang benar-benar sudah diketahui sebagai asof. Hitung pola sekali per candle yang telah selesai. Jangan memasukkan bar parsial atau mencampur penyedia dalam satu instans.

[Ke laporan utama](README.md)
