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
- **Chao dua-pass (bias-corrected), batas bawah ekspektasi:**
  `D + f1(f1-1)/(4(f2+1))`, `f1 = n10+n01`, `f2 = n11` (bentuk
  tak terkoreksi `f1^2/(4 f2)` adalah plug-in dari
  Cauchy-Schwarz `E[n00] >= (E[f1]/2)^2/E[f2]`; `f1/f2`
  teramati menggantikan `E[f1]/E[f2]`). **Faktor 4 hanya sah
  bila tiap item `i` punya peluang tangkap `p_i` yang sama di
  kedua pass** — heterogenitas antar-item boleh, beda
  antar-pass tidak. Hanya di bawah asumsi itu
  `E[f1] = sum 2 p_i(1-p_i)`, `E[f2] = sum p_i^2`,
  `E[n00] = sum (1-p_i)^2`, dan `E[n10] = E[n01]`. Bila `p_i`
  beda antar-pass batasnya runtuh: homogen `p_A=0,9`,
  `p_B=0,1` (N=1000: `n11=90, n10=810, n01=10`) memberi
  Chao=2755, ~2,76 x N sejati — bukan batas bawah sama sekali;
  singleton sangat asimetris atau Chao jauh di atas estimasi
  titik karena itu wajib tinjauan (lihat bendera). Faktor 2
  adalah Chao1 Poisson/banyak-sampel dan salah di sini: pada
  rho=0 ia bias +25% dan melampaui N sejati pada ~99% ulangan
  simulasi. Ini batas dalam ekspektasi, bukan batas keras per
  sampel (pada rho=0 versi faktor 4 tetap di atas N pada
  ~47-54% ulangan karena noise) dan bukan estimasi titik;
  field `chao_bound_kind` menyatakan asumsi `p_i` sama ini di
  output.
- **Koreksi dependensi dari canary:** bank canary yang ditanam
  memberi tabel penuh termasuk `c00` yang diketahui, sehingga odds
  ratio dependensi terukur: `psi = (c11*c00)/(c10*c01)`, lalu
  `n00_corr = psi * n10 * n01 / max(1, n11)`,
  `N_corr = D + n00_corr`. `psi = 1` setara independensi;
  `psi > 1` korelasi positif (kedua pass menemukan/melewatkan item
  yang sama) dan LP meremehkan N. Sel canary nol memakai smoothing
  Haldane–Anscombe +0,5 dan ditandai di output. Ketidakpastian psi
  dilaporkan sebagai `psi_se_log` (SE delta-method
  `sqrt(1/c11+1/c10+1/c01+1/c00)` atas sel yang sama dengan psi)
  dan `psi_ci95` — **dilaporkan, bukan gerbang tinjauan**: flag
  SE>0,30 dalam simulasi kalibrasi membuat review ~100% di hampir
  semua rezim tanpa mengurangi bahaya mismatch canary (SE median
  mismatch justru kecil). Tabel canary ekstrem tidak crash:
  psi dihitung di skala log (Q = tanh(log psi / 2)), CI psi
  `null` bila psi tidak finite > 0 atau batas exp-nya di luar
  rentang float (mis. `c11=c00=10^154, c10=c01=1` dan
  `c11=c00=1, c10=c01=10^200` di self-test), dan `estimate()`
  menolak tabel di atas cap hitungan dengan error bersih.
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
  resampling multinomial **empat sel** populasi (`n11, n10, n01`,
  dan `n00` terestimasi; total resampling `round(estimasi titik)`)
  **tersmoothing Jeffreys +0,5 pseudocount per sel** dan tabel
  canary penuh; persentil **bias-corrected (BC, akselerasi 0)**
  untuk `N_corr` (atau Chapman tanpa canary; di batas
  `n00_hat=0` persentil polos, karena geseran BC dapat
  menyempitkan interval batas sampai nyaris/sampai degenerat —
  dan field `method` menyatakan cabang yang benar-benar
  dipakai, tidak mengklaim BC di batas itu). Resampling 3 sel
  teramati saja menahan D tetap, menghilangkan varians `n00`,
  dan CI nominal 95% undercover 80-92% pada simulasi kalibrasi
  (N=200, C=200). Coverage 4-sel BC mentah pada grid lebar:
  **0,87-0,997** (24 skenario canary N=50/200/1000, 300
  ulangan/skenario, bootstrap 300) — klaim lama 92,4-94,4%
  hanya 4 skenario. Batas persentil karena itu dilebarkan di
  skala log dari titik x1,3 (subset 8 skenario
  terburuk/sehat: coverage 0,956-0,992, 250 ulangan,
  bootstrap 500, lebar naik ~35-50%), batas bawah diklamp
  ke D teramati. CI psi delta-method pada grid yang sama
  coverage 0,93-0,99. Alternatif BCa/parametric-Dirichlet
  tidak diadopsi: belum terkalibrasi di grid ini, dan
  pelebaran log di atas adalah kalibrasi yang terukur.
  Dependensi tanpa canary tetap bias yang tidak
  dicover bootstrap mana pun (coverage 0% pada rho=0,6 tanpa
  canary; bendera `psi_tidak_tersedia` wajib tinjauan).
  Smoothing ini wajib, bukan kosmetik:
  tanpa itu sel singleton nol tidak pernah muncul di resample dan
  CI degenerat `[N, N]` — overlap sempurna `n11=100, n10=n01=0`
  dulu memberi CI `[100, 100]` dan lolos tanpa tinjauan.
  Smoothing mengurangi, tidak menghapus, degenerasi: kasus
  ekstrem sangat kecil (mis. `n11=1, n10=n01=0`) tetap bisa
  lebar-nol dan ditangkap bendera `ci_degenerat`. Total
  > 5000 memakai aproksimasi normal binomial — dinyatakan di
  field `method` output.

## Bendera tinjauan manusia (heuristik internal)

`human_review_required` bila salah satu: `n11 = 0` atau `n11 < 10`,
**singleton nol** (`n10 = 0` atau `n01 = 0`: estimasi titik
`n00 = 0` adalah nilai batas, bukan bukti blind-spot nol — CI
tersmoothing biasanya tidak degenerat di sini, tidak dijamin,
tetapi keputusan tetap wajib manusia),
**singleton asimetris**
(`singleton_asimetris_ekstrem`: rasio `max(n10,n01)/min(n10,n01)
>= 2` — singleton nol satu sisi rasionya tak hingga,
dilaporkan `ratio: null`, dan z yang menentukan flag, mis.
`n10=100, n01=0` memberi z=10 dan terflag — dan
`|n10-n01|/sqrt(f1) >= 2`, field terstruktur
`singleton_asymmetry` — di bawah `p_i` sama kedua
pass `E[n10]=E[n01]` dan bersyarat pada `f1`,
`n10 ~ Binomial(f1, 0,5)`, jadi asimetri sebesar itu meragukan
asumsi Chao faktor 4; ambang lama >=3/>=3 terlalu tumpul di
asimetri sedang — simulasi kalibrasi (populasi N=200, 20000
ulangan/rezim, seed per rezim
`Random(20261213 ^ crc32("probe-asym-<rezim>"))`): deteksi
`p_A=0,7/p_B=0,45` 43,1% -> 95,6%, `p_A=0,7/p_B=0,5`
14,6% -> 78,2%. Flag palsu <= 1,34% hanya pada rezim yang
disimulasikan (homogen p=0,5: 0,11%; homogen p=0,8: 0,97%;
kopula rho=0,6, p=0,5: 1,34%; semua N=200), bukan batas
universal: bersyarat pada `f1` kecil laju eksaknya jauh lebih
tinggi dan tak monoton karena diskret (`f1=36`: 6,52%;
`f1=4`: 12,5%). Biaya flag palsu itu tinjauan ekstra, bukan
vonis; regresi `p_A=0,9/p_B=0,1` di self-test),
**Chao melampaui estimasi titik secara material**
(`chao_melebihi_estimasi_titik`: Chao `> 1,05` x titik — batas
bawah ekspektasi yang jauh di atas titik adalah inkonsistensi
internal asumsi `p_i` sama / psi; lampauan epsilon tidak
ditandai karena di bawah homogenitas Chao ~ LP ~ titik adalah
noise biasa), `Q > 0,6`, `Q < -0,6` (dependensi negatif ekstrem),
**total canary < 30** (`canary_kecil`; psi/Q dari bank sekecil
itu terlalu berisik untuk dipercaya, betapa pun tenangnya titik;
field `canary_total`), fraksi terlewat terestimasi
`(titik-D)/titik > 0,10`, **fraksi terlewat tersirat batas atas
CI** `(upper-D)/upper > 0,10` (field
`estimated_missed_fraction_ci_upper`: titik yang tenang tidak
boleh menutupi ekor atas yang lebar; fraksi terlewat titik
`null` pada singleton nol (titik n00=0 nilai batas, bukan
0,0) dan fraksi CI-upper `null` pada CI degenerat — regresi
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
  meremehkan; Chao hanya memberi batas bawah ekspektasi untuk
  itu, dan hanya bila `p_i` item yang sama berlaku di kedua
  pass. Pass yang sistematis lebih kuat/lemah (mis. model atau
  prompt berbeda) melanggar asumsi itu: Chao bisa jauh di atas
  N sejati, dan bendera asimetri singleton / Chao-di-atas-titik
  adalah detektornya, bukan perbaikannya.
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
