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
batas) wajib dibaca.

## PPI rectifier

Untuk theta = rata-rata label sebenarnya populasi:

```
theta_hat = mean_populasi(f) + (1/N) * sum_berlabel (y_i - f_i)/pi_i
```

dengan f prediksi/skor judge di [0,1] untuk seluruh populasi
(sensus) atau sampel tak berlabel besar (varians mean(f) lalu
`var/n`). Tanpa N populasi dipakai bentuk Hajek berbobot.
Varians rectifier: estimator desain Poisson-sampling (HT) atau
sandwich Hajek. CI normal 95% diklamp ke [0,1]. Pembanding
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
lebar CI rata-rata PPI sekitar 0,051 vs human-only 0,129 pada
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
