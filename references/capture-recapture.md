# Blind-spot dua pass (`scripts/capture_recapture.py`)

Status: komputasi lokal murni (stdlib, Python 3.10+), self-test
terdaftar di `SCRIPTS_SELF_TEST`. Modul ini tidak menjalankan pass
peninjauan, tidak menanam canary, dan tidak menyimpan state; ia
menghitung estimator dari hitungan 2x2 yang diberikan pemanggil.
Skema `capture-recapture/1`.

## Definisi

Dua pass atas populasi cacat yang sama: `n11` ditemukan keduanya,
`n10` hanya pass A, `n01` hanya pass B, `n00` tidak ditemukan
keduanya (tidak teramati — inilah blind-spot yang diestimasi).
`D = n11+n10+n01` teramati.

- **Lincoln–Petersen:** `N = (n11+n10)(n11+n01)/n11`. Tak terdefinisi
  bila `n11 = 0` (dilaporkan `null`). Mengasumsikan independensi
  antar-pass dan peluang tangkap homogen.
- **Chapman:** `N = ((n11+n10+1)(n11+n01+1)/(n11+1)) - 1`, koreksi
  bias sampel kecil; tetap mengasumsikan independensi.
- **Chao lower bound (bias-corrected):**
  `N >= D + f1(f1-1)/(2(f2+1))`, `f1 = n10+n01`, `f2 = n11`.
  Ini batas bawah di bawah heterogenitas peluang tangkap, bukan
  estimasi titik; nilai sebenarnya bisa jauh di atasnya.
- **Koreksi dependensi dari canary:** bank canary yang ditanam
  memberi tabel penuh termasuk `c00` yang diketahui, sehingga odds
  ratio dependensi terukur: `psi = (c11*c00)/(c10*c01)`, lalu
  `n00_corr = psi * n10 * n01 / max(1, n11)`,
  `N_corr = D + n00_corr`. `psi = 1` setara independensi;
  `psi > 1` korelasi positif (kedua pass menemukan/melewatkan item
  yang sama) dan LP meremehkan N. Sel canary nol memakai smoothing
  Haldane–Anscombe +0,5 dan ditandai di output.
- **Yule Q:** `Q = (psi-1)/(psi+1)` di [-1, 1] dari tabel canary.
  `Q > 0,6` → `decorrelation_insufficient`: dua pass terlalu
  berkorelasi untuk dipercaya sebagai sumber independen. Koreksi
  psi tetap dilaporkan, tetapi tinjauan manusia wajib.
  `Q < -0,6` → `negative_dependence_extreme`: dependensi negatif
  ekstrem (`psi << 1`) mengecilkan `n00_corr` nyaris ke nol;
  sama tidak boleh dipercaya tanpa manusia (canary mungkin tidak
  mewakili populasi, atau kedua pass saling menghindari item
  yang sama secara artifisial).
- **CI bootstrap deterministik** (seed bawaan tetap, bisa diganti):
  resampling multinomial **tersmoothing Jeffreys +0,5 pseudocount
  per sel** (peluang resampling sebanding hitungan+0,5, total
  resampling tetap total teramati) atas hitungan teramati dan
  tabel canary penuh; persentil 2,5/97,5 untuk `N_corr` (atau
  Chapman tanpa canary). Smoothing ini wajib, bukan kosmetik:
  tanpa itu sel singleton nol tidak pernah muncul di resample dan
  CI degenerat `[N, N]` — overlap sempurna `n11=100, n10=n01=0`
  dulu memberi CI `[100, 100]` dan lolos tanpa tinjauan. Total
  > 5000 memakai aproksimasi normal binomial — dinyatakan di
  field `method` output.

## Bendera tinjauan manusia (heuristik internal)

`human_review_required` bila salah satu: `n11 = 0` atau `n11 < 10`,
**singleton nol** (`n10 = 0` atau `n01 = 0`: estimasi titik
`n00 = 0` adalah nilai batas, bukan bukti blind-spot nol — CI
tersmoothing tidak degenerat tetapi keputusan tetap wajib
manusia), `Q > 0,6`, `Q < -0,6` (dependensi negatif ekstrem),
**total canary < 30** (`canary_kecil`; psi/Q dari bank sekecil
itu terlalu berisik untuk dipercaya, betapa pun tenangnya titik;
field `canary_total`), fraksi terlewat terestimasi
`(titik-D)/titik > 0,10`, **fraksi terlewat tersirat batas atas
CI** `(upper-D)/upper > 0,10` (field
`estimated_missed_fraction_ci_upper`: titik yang tenang tidak
boleh menutupi ekor atas yang lebar — regresi
`n11=1000, n10=n01=224`, canary `1/1/1/1` memberi titik terlewat
0,033 dan lebar CI relatif < 1 tetapi CI-upper menyiratkan
~0,44 terlewat, dan dulu lolos tanpa tinjauan), lebar CI relatif
> 1,0, CI degenerat lebar-nol (jaring pengaman, mis. psi sangat
kecil sehingga variasi resample di bawah presisi float), atau
psi tidak tersedia (tanpa canary, dependensi tidak terukur).
Ambang ini pilihan desain internal yang belum terkalibrasi
empiris, bukan standar literatur.

## Kejujuran batas

- Koreksi psi mengasumsikan odds ratio dependensi canary sama
  dengan populasi nyata. Asumsi ini **tidak terverifikasi** dari
  data teramati: canary yang lebih mudah, lebih sulit, atau
  berkorelasi dengan cara berbeda membuat koreksi salah, bisa
  salah arah. Canary harus semirip mungkin distribusinya dengan
  cacat nyata dan ditanam tanpa diketahui pass peninjau.
- Populasi diasumsikan tertutup selama dua pass (tidak ada cacat
  baru/diperbaiki di antaranya) dan item yang sama harus bisa
  dicocokkan antar-pass tanpa error pencocokan; error pencocokan
  menggelembungkan `n10/n01` dan mengecilkan `n11`.
- Heterogenitas peluang tangkap di dalam pass (item sulit untuk
  semua orang) adalah persis korelasi positif yang membuat LP
  meremehkan; Chao hanya memberi batas bawah untuk itu.
- Self-test simulasi (kopula Gaussian, rho 0/0,3/0,6/0,9, seed
  tetap) membuktikan arah bias LP dan bahwa koreksi psi lebih dekat
  ke kebenaran **di bawah model simulasi itu**, termasuk canary
  rho yang sama. Itu verifikasi implementasi, bukan bukti bahwa
  canary nyata berperilaku sama.
- Angka keluar adalah alat triase blind-spot ("kira-kira berapa
  yang terlewat, dan seberapa tidak pasti"), bukan bukti jumlah
  cacat sebenarnya dan bukan pengganti pass ketiga/manusia.

## Penggunaan

```sh
echo '{"n11":40,"n10":10,"n01":10,"canary":{"c11":30,"c10":10,"c01":10,"c00":30}}' \
  | python3 scripts/capture_recapture.py estimate --input -
python3 scripts/capture_recapture.py --self-test
```

Input rusak (tipe salah, bool sebagai hitungan, negatif, kunci
asing/duplikat, NaN, hitungan di atas cap) = exit 2 pesan bersih.
Tinjauan manusia wajib bukan error: exit tetap 0.
