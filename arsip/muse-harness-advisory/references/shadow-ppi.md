# Shadow Dawid–Skene / PPI (`scripts/shadow_ppi.py`) — simulasi, bukan produksi

Status: alat desain + simulasi (stdlib, Python 3.10+), self-test
terdaftar di `SCRIPTS_SELF_TEST`. Modul ini **tidak** menjalankan
shadow nyata, tidak memanggil judge/manusia, dan tidak membuktikan
apa pun tentang populasi nyata. Output simulasi berlabel
`SIMULATION_ONLY_NOT_PRODUCTION`. Tidak ada klaim superioritas:
self-test memuat rezim f acak di mana PPI tidak lebih sempit
daripada human-only. Skema `shadow-ppi/1`.

## Desain sampling discordant + IPW

Rencana shadow: item di mana judge dan penilai kedua tidak sepakat
(discordant) disampling untuk label manusia dengan peluang
`pi_discordant` (bawaan simulasi 0,5), item concordant dengan
`pi_concordant` (0,1). Kedua pi diketahui menurut desain dan wajib
dicatat saat sampling; bobot inverse-probability `1/pi`
mengoreksi oversample. Rata-rata naif tanpa bobot atas sampel
berlabel bias menurut konstruksi (simulasi bawaan: bias naif
sekitar -0,028 terhadap prevalensi 0,3) dan hanya dilaporkan
sebagai peringatan. ESS sampel berlabel dilaporkan supaya biaya
oversample terhadap ukuran sampel efektif terlihat.

## Dawid–Skene EM dua penilai

EM atas empat pola label 00/01/10/11 mengestimasi prevalensi laten,
sensitivitas/spesifisitas tiap penilai, dan posterior
`P(y=1 | pola)`. Asumsi: label penilai independen bersyarat pada
kelas laten. Dengan dua penilai biner model punya 5 parameter
melawan 3 derajat bebas pola — nyaris jenuh, sangat bergantung
pada asumsi independensi dan inisialisasi `sens=spec=0,8` yang
memilih orientasi label (anti label-switching). Penilai yang
berkorelasi errornya (mis. dua judge sekeluarga) melanggar asumsi
dan membuat posterior terlalu percaya diri. Hasil EM adalah
diagnostik kesepakatan, bukan pengganti label manusia, dan
peringatan degenerat (pola hilang, sens+spec <= 1, prevalensi di
batas) wajib dibaca. EM kini dijalankan dari 10 inisialisasi
(termasuk orientasi terbalik sens/spec < 0,5): solusi dengan
loglik dalam 1,0 dari maksimum dilaporkan sebagai rentang
prevalensi setara-loglik di `identifiability`, dengan kode
`DS_NOT_IDENTIFIED` bila rentangnya > 0,05 (status
`NOT_IDENTIFIED`, `point_estimate_flagged=true`), dan
`DS_LABEL_SWITCH_EQUIVALENT` bila solusi setara sens/spec < 0,5
ada. Ini bukan hiasan: pola eksak prevalensi 0,30 (sens
0,90/0,80, spec 0,85/0,90) memberi loglik identik pada
prevalensi 0,23-0,51, dan penilai sejati sens=spec=0,30 dulu
dilaporkan EM tunggal sebagai prevalensi 0,62/sens ~0,72 tanpa
peringatan. Sampel oversample discordant mentah tanpa bobot
bias besar (prevalensi 0,44 vs sejati 0,30 pada desain
pi_d=0,5/pi_c=0,1): nyatakan `oversampled: true` dan berikan
`weights` = 1/pi per item; tanpa bobot statusnya
`INSUFFICIENT_DATA` + kode `OVERSAMPLE_UNWEIGHTED`. Modul tidak
bisa mendeteksi oversample dari label saja. Bobot konstan
(variasi nol) pada oversample ditolak terstruktur
(`OVERSAMPLE_CONSTANT_WEIGHTS` + `INSUFFICIENT_DATA`): bobot
konstan tidak mengoreksi apa pun. Toleransi setara-loglik
diskalakan bobot rata-rata sehingga invarian skala bobot, dan
non-konvergensi EM primer berkode `DS_NOT_CONVERGED`.
Toleransi konvergensi EM dikap `tol <= 1e-6` (di atasnya
`InputError`): tol besar mis. 0,05/0,9 berhenti di
iterasi pertama/awal nyaris di inisialisasi tetapi mengaku
`converged` (tol=0,9 dulu status OK 1 iterasi).

## PPI rectifier

Untuk theta = rata-rata label sebenarnya populasi:

```
theta_hat = mean_populasi(f) + (1/N) * sum_berlabel (y_i - f_i)/pi_i
```

dengan f prediksi/skor judge di [0,1] untuk seluruh populasi
(sensus) atau sampel tak berlabel besar (varians mean(f) lalu
`var/n`). Tanpa N populasi dipakai bentuk Hajek berbobot.
Varians rectifier: estimator desain Poisson-sampling (HT) atau
sandwich Hajek. CI 95% kritis t Satterthwaite terkap 3,0
diklamp ke [0,1]; human-only di-union Wilson atas ESS (nol
positif tersampling dulu memberi CI [0,0] palsu, coverage
0,54-0,79 prevalensi rendah). Satterthwaite saja tidak cukup:
pada pi_discordant=0,5/prevalensi 0,30/N=2000 coverage PPI
0,60-0,66 pada pi_concordant=0,01 (ESS median ~27), 0,78-0,81
pada 0,02, 0,95 pada 0,05, 0,96-0,98 pada 0,10 (400 ulangan x
2 seed). Karena itu lantai decision-grade: pi berlabel
minimum < 0,10 atau ESS < 30 -> `status=INSUFFICIENT_DATA`,
kode `PI_BELOW_DECISION_FLOOR`/`ESS_SMALL`, dan CI PPI di-union
Wilson ESS (coverage rezim terflag 1,00, lebar 0,15-0,36 --
konservatif, bukan decision-grade). Tanpa deklarasi
`design_pi_min` statusnya juga `INSUFFICIENT_DATA` + kode
`DESIGN_PI_MIN_UNDECLARED` (lantai hanya memeriksa pi
teramati; stratum pi kecil nol-tersampling tak terlihat) --
rezim sehat yang mendeklarasikan `design_pi_min>=0,10` tetap
decision-grade. SE PPI selalu diberi lantai momen-kedua
residual per stratum pi (batas atas Wilson z=1,0 atas
mean(r^2) per stratum): SE plug-in tepat 0 (mis. 30 item
y=f, pi=0,10, ESS=30, dulu CI [0,5,0,5] status OK) atau
theta/human di luar [0,1] (mis. theta=4, dulu CI terklamp
[1,1] status OK) kini `INSUFFICIENT_DATA` + union Wilson
ESS. Sampel `f_unlabeled` kecil identik juga bukan
decision-grade: dulu `var_f=0` hilang dari SE/df sehingga
`f_unlabeled=[0,5, 0,5]` memberi CI sempit status OK.
Kini varians `mean(f)` diberi lantai momen-kedua (batas
atas Wilson z=1,0 atas `mean((f-mean)^2)`, dibagi
`n_f-1`), komponen `df_f=n_f-1` selalu masuk
Satterthwaite walau `var_f` plug-in 0, dan `n_f<30`
(`F_UNLABELED_SMALL`) atau `var_f` tepat 0 semua skor
identik (`F_UNLABELED_ZERO_VARIANCE`, juga pada n_f
besar) berstatus `INSUFFICIENT_DATA` + union Wilson ESS.
Sensus `f_population_mean` tidak terkena. Field
`f_unlabeled_n`/`f_var_mean_plugin`/`f_var_mean_floor`/
`f_var_mean_effective`/`f_df` melaporkan komponennya.
df Satterthwaite PPI/human < 5 juga berstatus
`INSUFFICIENT_DATA` berkode `SATTERTHWAITE_DF_BELOW_5`, bukan
OK berperingatan saja. Konsistensi desain HT diperiksa bila
`population_n` + `design_pi_min` terdeklarasi:
E[n berlabel] >= N*design_pi_min (ekor bawah Chernoff KL
Binomial(N, d)) dan E[sum(1/pi)] = N (batas Bernstein,
varians <= N(1-d)/d); batas ekor < 1e-3 -> `INSUFFICIENT_DATA`
berkode `N_LABELED_BELOW_DESIGN_EXPECTATION` /
`SUM_INV_PI_INCONSISTENT_WITH_POPULATION_N` + union Wilson
ESS, diagnostik di field `design_consistency` (mis. 30 item
pi=0,10, N=100000, design 0,10 dulu OK ber-CI lebar ~0,001).
Lolos pemeriksaan konsistensi bukan bukti pi/N benar:
rasio menengah `sum(1/pi)/N` atau n moderat di bawah
ekspektasi dapat lolos batas ekor >= 1e-3, terutama pada
N kecil/`design_pi_min` kecil -- pemeriksaan hanya
menangkap inkonsistensi ekstrem (dinyatakan di
`design_consistency.interpretation` dan caveat output).
Bobot oversample DS rasio maks/min <= 1,01 ditolak konstan;
rasio 1,01-1,10 hanya peringatan berkode
`OVERSAMPLE_WEIGHTS_NEAR_CONSTANT` (bobot sah oversample
ringan bisa bervariasi sekecil itu). `warning_codes` DS
terdedup. Status simulasi juga `INSUFFICIENT_DATA` bila separuh
repetisi terflag atau terflag+terlewati mencapai separuh
repetisi diminta.
Pembanding
human-only memakai sampel berlabel yang sama (n sama) dengan IPW.
Lantai pi fail-closed: pi berlabel `< 1e-6` (bobot IPW `> 1e6`)
ditolak bersih (exit 2) di mode HT maupun Hajek — dulu pi
`1e-200` crash `OverflowError` di ESS dan pi `1e-100` memberi
theta HT sekitar `1e98` tanpa peringatan, CI terklampnya
menyembunyikan degenerasi itu. Lapisan kedua: magnitudo
estimator (theta/human-only/rectifier/SE) `> 10`, sepuluh kali
rentang estimand `[0,1]`, juga ditolak, karena pi tepat di
lantai dengan `population_n` kecil tetap bisa memberi theta
sekitar `1e4`. Theta moderat di luar `[0,1]` atau ESS `< 2`
(satu bobot mendominasi; SE dapat meremehkan ketidakpastian)
diterima hanya dengan peringatan eksplisit di `warnings`.
ESS dihitung dalam bentuk terskala bobot maksimum dan varians
HT sebagai `(1-pi)*w^2` (bukan `/pi^2` yang underflow), dan
overflow aritmetika estimator yang tersisa ditangkap menjadi
penolakan bersih yang sama, bukan traceback/inf/nan.

PPI lebih sempit **hanya bila f berkorelasi cukup dengan y**.
Simulasi bawaan (f sens 0,9/spec 0,85, 400 repetisi, seed tetap):
bias PPI dan human-IPW keduanya < 0,001 terhadap prevalensi,
lebar CI rata-rata PPI sekitar 0,067 (dengan lantai SE;
coverage simulasi sehat ~0,985) vs human-only 0,132 pada
n berlabel rata-rata sekitar 415. Rezim f acak (sens=spec=0,5,
sampling seragam): PPI tetap nyaris tak bias tetapi CI-nya tidak
lebih sempit. Angka-angka ini sifat parameter simulasi, bukan
janji untuk judge nyata.

## Repetisi kosong/singleton dan denominator — baca ini

Repetisi simulasi dengan < 2 item berlabel tidak punya estimator.
Repetisi itu **dilewati dan dihitung**
(`reps_skipped_empty`/`reps_skipped_singleton`), bukan crash
stokastik bergantung seed dan bukan diam-diam tetap masuk
denominator (dulu pi kecil memberi bias `-prevalensi` dan
coverage 0 seolah hasil, atau crash pada repetisi 1 item).
Semua rata-rata/coverage memakai `denominator_reps =
reps_evaluated` yang terhitung eksplisit. Bila tidak ada repetisi
terestimasi, `status = INSUFFICIENT_DATA` dan metrik `null`
(bukan nol). Bila `reps_evaluated < 10` atau mayoritas repetisi
terlewati, status juga `INSUFFICIENT_DATA` dengan metrik tetap
dilaporkan atas denominator terhitung — bersyarat pada repetisi
yang terestimasi, dan pengkondisian itu sendiri bisa menyeleksi.
pi kecil yang sah karena itu menghasilkan status, bukan crash.
Mayoritas repetisi berstatus insufficient di estimator (lantai
pi/ESS di atas) juga membuat status simulasi
`INSUFFICIENT_DATA`, dengan `frac_reps_insufficient_data`
terhitung; metrik tetap dilaporkan.
Pi desain simulasi di bawah lantai pi estimator (`1e-6`) tetap
boleh dieksplorasi: repetisi yang kebetulan menyampling >= 2
item berlabel pi itu ditolak estimator, dilewati, dan dihitung
di `reps_skipped_estimator_error`.
Strata pi=1 bercampur pi kecil juga sah di simulasi: repetisi di
mana strata pi<1 kebetulan nol tersampling tetap dihitung (CI
sempitnya jujur gagal coverage), sedangkan pemanggilan `ppi`
standalone dengan semua pi=1 dan `population_n` tak konsisten
tetap ditolak.

## Estimand dan coverage — baca ini

CI menargetkan **rata-rata populasi terrealisasi** (finite
population mean), bersyarat pada populasi yang terwujud; varians
desain tidak memuat fluktuasi populasi itu sendiri terhadap
parameter prevalensi. Simulasi melaporkan keduanya: coverage
terhadap rata-rata terrealisasi sekitar 0,95 (PPI) / 0,94
(human-only), tetapi terhadap parameter prevalensi hanya sekitar
0,85 / 0,91 pada parameter bawaan. Mengutip coverage pertama
sebagai coverage terhadap prevalensi sebenarnya adalah kesalahan;
bila estimand yang diinginkan parameter superpopulasi, varians
antar-populasi harus ditambah dan modul ini tidak melakukannya.

## Kejujuran batas

- Simulasi mengasumsikan label manusia = kebenaran tanpa error,
  pi diketahui persis, parameter tetap selama shadow. Label
  manusia bererror, pi salah catat, atau pergeseran distribusi
  selama pengumpulan membuat estimator bias tanpa terdeteksi.
- Discordance didefinisikan terhadap penilai kedua; bila penilai
  kedua berkorelasi kuat dengan judge, strata discordant kecil
  dan oversample tidak membeli informasi sebanyak yang terlihat.
- Dawid–Skene dan PPI menjawab pertanyaan berbeda (diagnostik
  penilai vs estimasi rata-rata); posterior DS tidak dimasukkan
  ke rectifier, dan mencampurnya tanpa desain baru tidak sah.
- Antrean aktif berbasis disagreement/proxy canary hanya
  memprioritaskan item untuk dilabeli; ia tidak menciptakan
  label manusia dan tidak mengubah status pre-human. Item
  yang masuk antrean karena disagreement adalah persis strata
  discordant desain ini -- pi-nya tetap wajib tercatat dan
  lantai pi/ESS tetap berlaku, kalau tidak estimasi antrean
  itu bias seleksi.
- Sebelum produksi: pi harus benar-benar tercatat per item,
  label manusia perlu pengukuran kesepakatan antar-manusia, dan
  ambang keputusan dari CI harus ditetapkan sebelum melihat data.

## Penggunaan

```sh
echo '{}' | python3 scripts/shadow_ppi.py simulate --input -
python3 scripts/shadow_ppi.py dawid-skene --input labels.json
python3 scripts/shadow_ppi.py ppi --input ppi.json
python3 scripts/shadow_ppi.py --self-test
```

Input rusak = exit 2 pesan bersih.
