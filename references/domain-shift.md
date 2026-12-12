# Gate pergeseran domain per-slice + OOD (`scripts/domain_shift.py`)

Status: komputasi lokal murni (stdlib, Python 3.10+), self-test
terdaftar di `SCRIPTS_SELF_TEST`. Modul tidak memanggil judge dan
tidak menyimpan state. Skema `domain-shift/1`.

## Strata dan metrik per-slice

Record berlabel (`y_true`, `y_pred` 0/1; kelas positif =
cacat/blocker) diiris menurut tiga dimensi: `language`, ukuran
bundle (`bundle_tokens`: small < 4000, medium 4000–15999,
large >= 16000), dan `root`. Per slice: n, TP/FP/FN/TN, presisi,
recall, F1, laju false-blocker `FP/(FP+TN)`, dan batas bawah
Wilson 95% untuk F1.

Wilson F1 di sini **pseudo-count**: sukses `2TP`, percobaan
`2TP+FP+FN`, sehingga p = F1 persis. Itu bukan interval eksak
untuk F1 (TP terhitung dua kali; FP/FN tidak independen). Ia
dipakai sebagai batas bawah konservatif yang monoton terhadap n —
slice kecil dihukum ketidakpastian — dan tidak boleh dikutip
sebagai "CI 95% F1" tanpa label pseudo-count ini. False-blocker
juga melaporkan batas atas Wilson (proporsi binomial sungguhan,
interval itu sah untuk laju tersebut).

## Shrinkage empirical-Bayes (slice sparse)

Di dalam tiap dimensi, prior Beta(alpha, beta) diestimasi
method-of-moments dari slice-slice dimensi itu: rata-rata gabungan
mu, varians antar-slice dikurangi varians sampling rata-rata,
kappa = alpha+beta diklamp 2..200. Nilai menyusut slice =
`(2TP + alpha)/(2TP+FP+FN + kappa)`. Slice sparse (mis. F1 mentah
0 dari 2 item) ditarik ke rata-rata dimensi; slice besar nyaris
tidak berubah. Bila slice-slice dimensi memang heterogen, kappa
kecil dan shrinkage lemah — sesuai maksudnya.

Shrinkage **tidak** dipakai meloloskan gate. Gate memakai Wilson
lower mentah supaya slice buruk tidak disembunyikan prior; nilai
menyusut hanya untuk membaca slice sparse tanpa over-reaksi.

## Gate slice terburuk

Slice `n >= 30` dinilai penuh, dan begitu pula **sel interaksi
`language x root`** (field `interaction_cells`/`failing_cells`):
satu sel buruk dapat terdilusi di kedua marginalnya — simulasi
kalibrasi (8 sel, satu sel buruk sens 0,70/spec 0,94 dan 7 sel
sens 0,95/spec 0,99, prevalensi 0,5, 200 ulangan, seed
`Random(20261213 ^ crc32("probe-cellsize-sel buruk_halus-1200"))`):
PASS palsu marginal 70,5% pada `n_sel=1200`, kandidat
gate sel 0/200, dan n lebih besar mengunci dilusi itu.
Trade-off multiplisitasnya: PASS mensyaratkan semua sel lolos
batas Wilson, jadi PASS-rate stokastik judge homogen bagus
turun seiring jumlah sel tanpa ada sel yang sungguh buruk —
simulasi yang sama, 8 sel homogen sens 0,85/spec 0,98/
prevalensi 0,5: PASS 0% / 42% / 82% pada `n_sel` 400 / 800 /
1200 (200 ulangan, seed `"probe-cellsize-homogen bagus-<n>"`);
homogen sens 0,95/spec 0,99: 43% / 100% / 100%. Itu biaya
disengaja gate sel terburuk tanpa koreksi multiplisitas:
kegagalan homogennya INSUFFICIENT_DATA, bukan FAIL terbukti
buruk, dan `n_sel` lebih besar — bukan ambang lebih longgar —
yang memulihkan PASS-rate. Lolos bila
**semua** slice dan sel yang dinilai punya F1 Wilson-lower
>= 0,80 **dan** batas **atas** Wilson false-blocker <= 0,05 — bukan laju titiknya: 5/215 = 0,023
lolos sebagai titik tetapi batas atasnya 0,053, masih konsisten
dengan laju sejati di atas ambang, jadi tidak PASS. Status
tidak-lolos dibedakan tanpa mengubah ambang kebijakan
0,80/0,05 (himpunan PASS menyempit persis pada lubang
interaksi/kelengkapan di bawah): **FAIL** hanya bila
ada slice/sel **terbukti buruk** (batas Wilson sisi sebaliknya pun
melewati ambang: F1 Wilson-upper < 0,80 atau false-blocker
Wilson-lower > 0,05; field `failure_kind=terbukti_buruk`,
daftar `proven_bad_slices`); gagal lain — titik lolos tetapi
batas belum membuktikan, atau metrik tak terukur — adalah
**INSUFFICIENT_DATA** `belum_cukup_data` (daftar
`insufficient_evidence_slices`), bukan vonis judge buruk. Ini
menutup lubang kalibrasi gate lama yang memvonis FAIL judge
homogen bagus pada hampir semua n realistis karena batas atas
Wilson false-blocker <= 0,05 mustahil dibuktikan pada n kecil.
**Kelengkapan cakupan fail-closed:** slice marginal atau sel
`language x root` yang hadir (present) di record
dengan `n < 30` memblokir PASS menjadi
`INSUFFICIENT_DATA` dan terdaftar di
`incomplete_slices`/`incomplete_cells` (`coverage_complete`
false) — termasuk bahasa n=29 semua-TN yang F1-nya tak terukur
(20 bahasa seperti itu dulu tetap PASS) dan slice kecil
teramati baik. Slice kecil yang **teramati buruk** (F1 titik
< 0,80 atau false-blocker titik > 0,05 — mis. n=29 semua salah)
juga tetap terdaftar di `small_bad_slices`. Slice/sel yang tidak
hadir sama sekali tidak dinilai dan bukan bukti aman
(`coverage_scope`); PASS hanya menyatakan cakupan yang hadir.
Biaya jujurnya: cakupan kecil yang sah menahan PASS sampai
datanya cukup — itu maksud fail-closed-nya. Tanpa slice yang
bisa dinilai hasilnya juga `INSUFFICIENT_DATA`, bukan lolos. FAIL terbukti
buruk didahulukan atas INSUFFICIENT_DATA. Metrik mikro keseluruhan
dilaporkan tetapi tidak menutupi slice gagal — self-test membuktikan
kasus mikro F1 > 0,95 dengan gate FAIL karena satu slice buruk.
Slice semua-TN (F1 tak terdefinisi, false-blocker 0) tidak lolos
syarat F1 bila n >= 30: tidak ada bukti deteksi di slice itu —
statusnya INSUFFICIENT_DATA, bukan FAIL, karena tidak ada bukti
buruk juga. Sebaliknya slice tanpa kasus bersih (false-blocker
tak terukur) juga tidak lolos: tak terukur bukan bukti <= 0,05,
dan sama-sama INSUFFICIENT_DATA.

## Gate OOD

Pemanggil memberikan vektor fitur numerik referensi dan kandidat —
tanpa embedding eksternal; pilihan fitur dan skalanya tanggung
jawab pemanggil. Sesudah standardisasi per dimensi oleh simpangan
baku referensi (std 0 → skala 1), kandidat lolos hanya bila
**kedua** syarat terpenuhi: (i) jarak Euclidean ke centroid
referensi <= persentil-95 jarak referensi (nearest-rank);
(ii) **dukungan tetangga terdekat** — jarak ke vektor referensi
terdekat <= persentil-95 jarak leave-one-out tetangga-terdekat
referensi. Syarat (ii) menutup kekosongan antar-klaster: kandidat
di titik tengah dua klaster jauh berjarak ~0 dari centroid
tetapi tidak punya referensi di dekatnya, dan sekarang abstain
dengan alasan `nearest_neighbor_support`. Referensi untuk
tetangga dibatasi subsample deterministik stride maks 2000
vektor (`nn_reference_used`/`nn_reference_subsampled` di output;
pencarian eksak kd-tree atas subsample itu). Referensi duplikat
persis memberi ambang tetangga 0 — kandidat harus persis sama
dengan referensi untuk lolos syarat (ii), fail-closed. Gagal
syarat mana pun → `ABSTAIN_HUMAN_TRIAGE`. Referensi < 20 vektor
→ `HUMAN_TRIAGE` fail-closed.

Kejujuran: ambang p95 menandai ~5% referensi itu sendiri sebagai
OOD menurut konstruksi, dan syarat tetangga menambah abstain pada
kandidat sah yang jarang dari distribusi yang sama. Standardisasi
per dimensi tetap buta korelasi antar-fitur (bukan Mahalanobis),
dan subsample tetangga melemahkan deteksi kekosongan sempit pada
referensi sangat besar. Ini gate triase "terlihat asing, manusia
lihat dulu", bukan detektor OOD terkalibrasi dan bukan bukti
kandidat aman bila di dalam ambang.

## Kejujuran batas

- Ambang 0,80 / 0,05 / n>=30 / bucket ukuran / p95 adalah
  heuristik internal, belum terkalibrasi empiris, bukan standar.
- Interaksi `language x root` kini dinilai sebagai sel, tetapi
  interaksi lain (bahasa X hanya buruk pada bundle large) tetap
  tidak terlihat kecuali marginal kebetulan menangkapnya.
  Slice yang tidak pernah muncul di data
  berlabel tidak dinilai sama sekali — ketiadaan slice bukan bukti
  keamanan slice itu; gate OOD adalah satu-satunya jaring untuk
  wilayah yang belum terlabeli, dengan batas di atas.
- Label `y_true` diasumsikan benar; error label menggeser semua
  metrik slice tanpa terdeteksi modul ini.
- Banyak slice/sel berarti banyak peluang satu slice/sel gagal
  membuktikan ambang karena kebetulan (multiplisitas tanpa
  koreksi; angka PASS-rate homogen di bagian gate di atas);
  gate ini sengaja konservatif (worst-slice/cell), jadi
  FAIL terbukti buruk adalah sinyal investigasi slice itu, dan
  INSUFFICIENT_DATA berarti kumpulkan data slice lebih banyak
  (orde ~1200/slice untuk judge bagus pada prevalensi 0,5
  menurut simulasi kalibrasi), bukan vonis judge buruk.

## Penggunaan

```sh
python3 scripts/domain_shift.py evaluate --input eval.json
python3 scripts/domain_shift.py --self-test
```

Input rusak = exit 2 pesan bersih. Gate FAIL/INSUFFICIENT_DATA dan
ABSTAIN bukan error: exit tetap 0, keputusan ada di JSON.
