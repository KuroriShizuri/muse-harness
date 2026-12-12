# Canary parametrik + shadow terdaftar (`scripts/canary_shadow.py`)

Status: terimplementasi sebagai komputasi lokal murni (stdlib,
Python 3.10+) dengan self-test. Modul ini **tidak** menyisipkan
canary ke antrean nyata, tidak memanggil judge, tidak menyimpan
state, dan tidak menjadwalkan rotasi — ia menghasilkan rencana,
keputusan, dan laporan agregat. Penyisipan, penyimpanan seed/kunci,
dan penegakan keputusan adalah pekerjaan proses di luar modul ini
dan belum jalan. Skema `canary-shadow/10`, set template
`canary-templates/2` (ronde 13 EGM12: `isinstance` di
titik validasi diganti cek `type()` — `isinstance`
berkonsultasi ke `__class__` bila type asli bukan
subclass target, jadi subclass yang
`__getattribute__`-nya meledak dulu crash
`RuntimeError` di cek tipe yang tidak cocok (mis.
`GAInt` di `hmac_key_unused`/`shadow_decision`/
`canary_aggregate`/`build_*`/`wilson_ci`, `_echo`
`GAInt` bukan `5`) dan objek spoof property
`__class__` (mengaku list/dict/int/float/`Decimal`/…)
lolos lalu crash `TypeError` di metode kelas dasar.
Sekarang semua cek tipe validasi berbasis
`issubclass(type(v), cls)` (bool: `type(v) is bool`),
yang tidak memanggil `__getattribute__`/`__class__`
property: nilai GA yang sah berperilaku persis nilai
polosnya di semua jalur, spoof ditolak bersih
(`InputError`, `verify_commitment` `False`, argv
exit 2, `_echo` `<NamaTipe>`), metaclass jahat
(`__getattribute__`/`__subclasscheck__`/
`__instancecheck__` metaclass meledak) tidak dipanggil
cek itu, dan `Fraction` GA dibaca lewat slot
descriptor kelas dasar (z `wilson_ci` + `_echo` setara
polosnya; `fget` ronde 12 masih membaca `_numerator`
lewat `__getattribute__`). Nilai normal, CLI/JSON,
dan hash binding/commitment tidak berubah.
Ronde 12 EGM11: bypass subclass
ronde 11 ditutup — dict berkunci non-string tidak lagi
lolos normalisasi apa adanya (nilai berkunci string
tetap dinormalisasi polos, jadi kelas canary subclass
di dict outcome berkunci non-string tidak crash
eq/hash dan tidak keluar sebagai kunci `per_kelas`
non-polos; kunci non-string menjadi sentinel internal
yang ditolak `InputError` kunci string di
metrics/records/items/plan/evaluate dan diabaikan
sebagai field ekstra canary, tanpa memanggil
bool/len/eq/hash dict subclass-nya), parameter bool
`hmac_key_unused` wajib bool persis (subclass
int/str/list yang `__bool__`-nya meledak dan truthy
non-bool lain `InputError`, sama seperti parameter
bool lain), dan `Fraction` subclass yang property
`numerator`/`denominator`-nya meledak dibaca lewat
`fget` kelas dasar sehingga z `wilson_ci` dan `_echo`
setara nilai polosnya (analog `Decimal` property/
method override lewat metode kelas dasar C; nit
`_echo` `maks`/`_depth` subclass dinormalisasi polos).
Ronde 11 EGM10: subclass in-process
jahat — int/float/str/list/dict/set/tuple/bytes/Decimal/
Fraction yang dunder-nya meledak (`repr`/`str`/`format`/
`float`/`eq`/`hash`/`iter`/`getitem`/`items`) dulu crash
menembus `_echo` dan titik format/validasi lain; sekarang
nilai yang diterima dinormalisasi ke tipe polos di titik
validasi lewat metode kelas dasar, jadi nilai subclass
yang sah berperilaku persis nilai polosnya (keputusan/
CAP/rotate sama, output tipe polos JSON-serializable) dan
sisanya `InputError` bersih; `_echo` tidak pernah
memanggil dunder nilai yang di-echo, repr raksasa
(termasuk Decimal/Fraction berdigit raksasa) diringkas
tanpa dimaterialisasi penuh, dan echo tuple 1 elemen/
set kosong kini `(1,)`/`set()` seperti repr Python.
Skema tetap `canary-shadow/10`: semantik nilai normal dan
hash binding/commitment tidak berubah, hanya wilayah yang
dulu crash yang kini berperilaku sebagai nilai polosnya.
Ronde 10 EGM9: cap int in-process
10¹⁸ untuk n/denominator/support/injeksi rotasi — int
raksasa seperti 10¹⁰⁰⁰⁰ dulu crash batas digit int→str di
reasons/`_echo` jalur in-process, sekarang `InputError`
bersih dan n tepat 10¹⁸ tetap `CAP_EXCEEDED`; `_echo`
sendiri tidak crash untuk int/kontainer raksasa;
ronde 9 EGM8: denominator persis
support ditegakkan walau denominator+ESS+estimasi subset
hilang — brier/ece + distinct 0 dan macro/lower95 +
kelas/min support label 0 ditolak, enumerasi den+ESS
hilang berbasis batas atas denominator, z `wilson_ci`
menerima int/Decimal/Fraction via konversi float dengan
formula stabil; ronde 8 EGM7: HALT terbukti tanpa ESS
bila denominator/granularitas/opsi gabungan membuktikan
ESS ≥ 30, validasi z `wilson_ci`; ronde 7 EGM6: lantai Wilson upper95
tanpa fb_estimate/ESS dan Brier tepat 0 vs nilai prob
berbeda; ronde 6 EGM5: kandidat b granularitas
tersaring kompatibel gabungan, denominator hilang diturunkan
dari batas ESS+n dengan opsi subset satu populasi, batas
diskret dua sisi terdeteksi segmen canary; ronde 5 EGM4:
cek silang exact vs macro-F1, ESS gabungan satu populasi,
granularitas estimasi, API canary segmen vs min kelas, echo
error dipotong 64 char;
ronde 4 EGM3: gerbang canary berlabel
support+recall per kelas dengan recall segmen dan segmen > K
memblokir graduate, cek silang metrics-only, cap kunci HMAC
32–128 byte dan cap lebar JSON; ronde 3: anti-degenerat
graduation, ESS menggantikan n, epoch monoton, window
terkunci, binding seleksi, halt berdenominator).

Melengkapi `references/canary-pool-construction.md` (konstruksi pool
dari paket produksi nyata) dan `references/canary-schema.md`
(skema state) — keduanya tetap rancangan; dokumen ini menjelaskan
bagian yang benar-benar ada kodenya.

## Kejujuran batas (baca dulu)

- **Ambang-ambang di sini heuristik internal batch7, bukan standar
  paper.** Angka 5% / 10% / 0,88 / 0,85 / 0,05, K=25 injeksi,
  14 hari, sampling 10% + edge 50%, checkpoint 100 cap 600,
  graduation N≥300, ESS minimum graduation
  (fb/missed ≥100, label/prob ≥300), support anti-degenerat
  (≥2 kelas, support ≥30, prob ≥2 nilai), Brier ≤0,10, recall
  canary ≥0,80 segmen 20–25 dengan support ≥5 + recall ≥0,80
  per kelas, dan ESS halt ≥30 adalah pilihan desain
  internal yang belum terkalibrasi empiris dan tidak dikutip dari
  literatur. Jangan menyebutnya standar; bila data shadow nyata
  terkumpul, ambang ini yang pertama harus ditinjau ulang.
- **Syarat proses dual-human alpha ≥ 0,75 belum jalan.** Label
  shadow yang bisa dipercaya mensyaratkan adjudikasi dua manusia
  dengan kesepakatan antar-penilai (alpha) ≥ 0,75. Proses itu belum
  ada, modul ini tidak menghitung dan tidak menegakkan alpha, dan
  tidak ada data dual-human sampai saat ini. Konsekuensinya: status
  `GRADUATE` dari modul ini hanya berarti "metrik yang diberikan
  melewati ambang", bukan "layak lulus" — tanpa alpha ≥ 0,75 yang
  terdokumentasi, klaim graduation belum sah secara proses.
- **Canary AST-mutated penuh belum ada.** Yang ada template teks
  parametrik: empat kelas cacat (off-by-one, inverted guard,
  missing auth/null check, stale version) dirender dari parameter
  nama/varian/versi yang dipilih deterministik dari seed. Semesta
  content tiap kelas kini ratusan varian parameter (bukan 4 string
  tetap untuk inverted guard / missing auth-null), tetapi ini
  tetap bukan mutasi AST atas kode produksi nyata, bentuknya bisa
  lebih mudah dikenali daripada paket nyata, dan uji kebocoran
  diskriminator di `canary-pool-construction.md` belum dijalankan
  atas template ini. Recall atas canary ini mengukur deteksi
  terhadap template ini, bukan terhadap cacat produksi umumnya.
- **Format seed tidak membuktikan entropi sumbernya.** Modul
  menegakkan format hex ≥128 bit dan menolak pola degenerat yang
  jelas, tetapi seed hex 32 char hasil ketikan manusia tetap bisa
  berentropi rendah. Hasilkan dengan `secrets.token_hex(32)` (atau
  CSPRNG setara) dan simpan sebagai rahasia.

## (a) Canary parametrik

- **Seed terpisah, canary berentropi tinggi.** `canary_seed`
  rahasia wajib hex genap 32–128 char (≥128 bit; bytes 16–64
  in-process). Int, string pendek, non-hex, pola periodik
  periode berapa pun, nyaris-periodik (≥90% cocok), dan
  barisan hex aritmetik ditolak — seed lemah bisa di-brute-force dari
  seleksi shadow atau komitmen yang teramati, lalu isi canary
  berikutnya diramalkan persis (kebocoran fungsional).
  `shadow_seed` bukan rahasia, wajib ada bila `shadow_items`
  diberikan, dan **wajib berbeda** dari `canary_seed` — turunan
  trivial juga ditolak (memuat/termuat/terbalik canary_seed,
  dengan pemisah dibuang, atau berbagi substring ≥16 char;
  mis. `canary_seed + "-shadow"`). Turunan lewat hash seed lain
  tidak bisa dideteksi modul: hasilkan kedua seed independen
  dari CSPRNG. Kunci lama
  `seed` tunggal ditolak. Hash kedua aliran juga terpisah domain
  (`canary:` vs `shadow/v3`) sebagai pertahanan kedua, bukan
  pengganti pemisahan seed.
- `generate_canaries(canary_seed, count)`: deterministik portabel
  (hash SHA-256 atas seed+indeks, bukan RNG platform), seed sama →
  daftar identik persis. Kelas distratifikasi per blok 4 (keempat
  kelas tepat sekali per blok, urutan blok diacak dari seed),
  jadi hitungan per kelas berbeda paling banyak 1. Tiap canary
  internal memuat `spec`, `content`, `locus`, `expected` — hanya
  untuk penyisip in-process.
- Rotasi seed: `rotation_decision(injeksi, hari)` murni (tanpa jam
  dinding): rotasi bila injeksi sejak rotasi terakhir ≥ K=25
  **atau** umur seed ≥ 14 hari; batas inklusif di kedua sisi
  (tepat 25 / tepat 14,0 → rotasi). Modul hanya memutuskan;
  mengganti dan menyimpan seed baru di luar modul.
- Laporan agregat (`canary_aggregate`, output CLI): outcome dict
  wajib berlabel `kelas`; campuran bool+dict (label parsial)
  ditolak, bool semua hanya menghasilkan recall agregat dengan
  `labeled: false` dan `per_kelas` kosong yang jujur. Bila
  `epoch` (epoch rotasi) diberikan, wajib ada di semua outcome
  dan rolling (jendela **terkunci 50** — juga di fungsi publik
  `rolling_recall`, anti cherry-pick lewat jalur mana pun)
  **hanya atas segmen epoch terakhir** — jendela tidak pernah
  mencampur outcome lintas rotasi; epoch wajib monoton
  tak-turun (kembali ke lama maupun turun ke nilai baru yang
  lebih kecil ditolak; string epoch harus urut leksikografis).
  Segmen > K=25 outcome memicu warning rotasi jatuh tempo dan
  **memblokir GRADUATE**. Dilaporkan recall rolling + Wilson
  CI 95% (`wilson_ci(k, n, z=Z95)`: z angka hingga positif
  bertipe int (berapa pun besarnya)/float/`Decimal`/
  `Fraction`, bukan bool — z negatif membalik lower/upper,
  z 0/NaN/inf (termasuk `Decimal`)/tipe lain adalah
  `InputError`; z dikonversi ke float, jadi `Decimal`
  "1.96"/`Fraction(49, 25)` identik z=1.96, z yang meluap
  float memberi interval limit (0, 1), z positif yang
  underflow float memberi (p, p); k/n lebih ketat: int
  abs ≤ 10¹⁸ atau float hingga, `Decimal`/`Fraction`/int
  lebih besar untuk k/n adalah `InputError`; dihitung
  lewat a = z²/n yang stabil, jadi z float besar
  berdampingan n raksasa dan n denormal tidak
  meluap/crash; jalur internal selalu Z95 default),
  recall **segmen** penuh (`segment_recall`),
  support+recall per kelas segmen (`per_kelas`, kelas absen =
  support 0), `class_count`, support/recall minimum per kelas
  atas keempat kelas template, `rolling_per_kelas` (jendela
  terakhir tiap kelas), keputusan rotasi, dan commitment. **Isi canary, lokus, id canary, seed,
  dan kunci HMAC tidak pernah dikeluarkan** — field ekstra pada
  outcome (mis. `content`, `locus`) diabaikan dan tidak
  diteruskan; self-test membuktikannya dengan sentinel.
- Commitment pool: HMAC-SHA256 atas versi pool + canary_seed +
  versi set template, kunci **32–128 byte** non-degenerat (byte
  berbeda ≥8, tidak (nyaris-)periodik; cap 128 diperiksa
  sebelum pemindaian periodik kuadratik, jadi kunci raksasa
  ditolak O(1), bukan DoS O(n²)) dari env
  `CANARY_SHADOW_HMAC_KEY` (tidak pernah dari JSON input, tidak
  pernah dicetak; env non-UTF8, kosong, atau kunci di luar
  32–128 byte = exit 2 bila dipakai). Kunci yang diberikan
  eksplisit in-process (termasuk `b""` kosong) selalu
  divalidasi; hanya `key=None` yang berarti tidak ada kunci. Mengikat laporan ke pool/seed yang dipakai — rotasi
  seed mengubah commitment — tanpa membuka keduanya. Tanpa kunci,
  commitment `null` dengan status eksplisit
  `hmac_key_absent:...`, bukan hash polos yang menyamar jadi HMAC.
  Kustodi kunci dan seed di luar modul. Env HMAC hanya dibaca
  bila commitment benar-benar dibuat: env rusak yang tidak
  dipakai tidak menggagalkan evaluate shadow-only, tetapi
  keberadaannya dilaporkan sebagai warning `tidak dipakai`.

## (b) Shadow terdaftar

| Elemen | Nilai terdaftar |
|---|---|
| Sampling acak dasar | pi = 0,10 |
| Oversample edge | pi = 0,50 (5× laju dasar) |
| Bobot IPW | 1/pi (random 10, edge 2) |
| Checkpoint sequential | N = 100, 200, …, 600 (cap) |
| HALT | (upper95 false-blocker > 0,05 **atau** missed-critical titik > 0,10) **dan** ESS eligible metrik itu ≥ 30 — eksplisit, atau terbukti dari denominator/granularitas/opsi gabungan bila ESS dihilangkan (di bawah) |
| GRADUATE | checkpoint N ≥ 300 **dan** bukti HALT hadir **dan** ESS fb/missed ≥ 100, label/prob ≥ 300 (ESS, bukan n) **dan** support anti-degenerat (≥2 kelas label sejati, support kelas terkecil ≥ 30, support outcome prob terkecil ≥ 30, ≥2 nilai prob) **dan** lower95 macro-F1 ≥ 0,88 **beserta titik macro-F1** **dan** exact ≥ 0,85 **dan** ECE ≤ 0,05 **dan** Brier ≤ 0,10 **dan** bila outcome canary diberikan: gerbang canary penuh di bawah, tanpa HALT |
| Gerbang canary (bila outcome diberikan) | berlabel kelas **dan** epoch, segmen epoch terakhir 20–25 (K) outcome, recall **segmen** ≥ 0,80 (bukan rolling window 50), keempat kelas template hadir dengan support ≥ 5 **dan** recall per kelas ≥ 0,80 |

- Seleksi `select_shadow(items, shadow_seed)`: item terpilih bila
  `hash(shadow_seed, kunci)` uniform < pi(edge), kunci =
  `content_hash` (SHA-256 isi item, wajib di semua item bila ada
  di satu) bila terikat isi, selain itu `id`; deterministik dan
  tidak tergantung urutan input. Terikat isi, mengganti nama id
  tidak mengubah seleksi (grind id mati); tanpa `content_hash`
  plan mengeluarkan warning eksplisit bahwa id bisa di-grind.
  `edge` tetap **deklarasi pemanggil** dan `shadow_seed` bisa
  di-grind sebelum pencatatan — modul tidak bisa membuktikan
  keduanya jujur. Mitigasi proses wajib: daftarkan seed + aturan
  edge sebelum item/outcome terlihat, lalu catat
  `selection_binding` (SHA-256 seed+pi+populasi id/edge/
  content_hash) dari output plan; mengubah seed/edge/id/isi
  sesudahnya mengubah binding dan terdeteksi audit. Record
  evaluasi boleh membawa `id`+`content_hash` berpasangan
  (duplikat ditolak; **semua-atau-tidak** — binding parsial
  ditolak karena record tak terikat bisa ditukar bebas) untuk
  mengikat record ke item terseleksi;
  `pi`/`weight` yang tidak cocok desain ditolak.
- **Semua metrik dari record adalah IPW Hajek berbobot 1/pi**:
  false-blocker (hanya kasus benar-benar bersih yang eligible),
  missed-critical (hanya kasus benar-benar kritis), exact,
  macro-F1 titik (TP/FP/FN berbobot per kelas), Brier, dan ECE
  (bin berbobot). Tidak ada metrik tak-berbobot dari sampel
  oversample — exact/ECE/macro tak-berbobot akan bias ke kasus
  edge yang di-oversample 5×. `null` = tidak eligible.
  Dilaporkan juga ESS `(sum w)²/sum(w²)` dan denominator tiap
  metrik. CI 95% false-blocker adalah aproksimasi konservatif
  (gabungan linearisasi Hajek dan Wilson atas n efektif, diambil
  sisi lebih lebar) — **bukan CI sequential eksak**: pemeriksaan
  berulang tiap 100 tanpa koreksi alpha-spending membuat peluang
  halt/graduate semu lebih besar dari nominal 5%. Ini diketahui
  dan diterima sebagai heuristik, bukan disembunyikan.
- **Graduation degenerat tidak ada.** Record tidak boleh
  eligible false-blocker **dan** missed-critical sekaligus
  (bersih vs kritis saling eksklusif; 300 record yang sama
  tidak lagi mengisi kedua denominator). Label satu kelas,
  prob konstan/satu outcome, dan ECE 0 dengan Brier besar
  (mis. prob 0,5) tertutup gerbang support + Brier di tabel.
  Outcome canary yang diberikan ikut menggerbang penuh:
  bool tanpa kelas, satu kelas saja, tanpa epoch, segmen
  < 20 atau > K=25, recall segmen < 0,80 (segmen 100 dengan
  rolling recall 1 tetapi recall segmen 0,5 tertutup di sini),
  kelas absen/support < 5/recall per kelas < 0,80 — semuanya
  tidak pernah graduate (tanpa outcome canary gerbang ini
  tidak berlaku — ketiadaan bukti canary dinyatakan apa
  adanya, bukan dianggap recall baik). N total besar dengan
  ESS mungil tidak pernah graduate: bobot campur 2/10 membuat
  ESS jauh di bawah n, dan yang digerbang ESS. ESS/support
  hilang = tidak graduate (bukan error); lower95 tanpa titik
  macro-F1 = tidak graduate. Kontradiksi ditolak exit 2:
  ESS > denominator, **ESS tidak layak bobot {2, 10}** pada
  denominatornya (di bawah minimum campuran ~5/9 denominator
  atau di celah antar nilai ESS yang mungkin — nyatakan ESS
  presisi hasil hitung, bukan dibulatkan; ESS 299 pada
  denominator 300 ditolak), **ESS gabungan mustahil** untuk
  satu populasi bobot yang sama (label ESS = N seragam
  berdampingan fb campuran; fb/missed campuran yang berebut
  kolam bobot yang sama), **granularitas estimasi** tidak
  layak denominatornya (seragam: estimasi kelipatan persis
  1/denominator — missed 0,095 pada denominator seragam 100
  ditolak; campuran: pembilang bobot 10a+2c atas kandidat b
  yang **tersaring kompatibel gabungan** saja — label
  denominator 160 ESS 100 kandidat b {10, 60} dengan prob
  b=30 memaksa B=30, jadi exact yang hanya layak pada b=60
  ditolak; estimasi dinyatakan presisi, bukan dibulatkan),
  **denominator hilang mustahil** terhadap batas ESS+n:
  ESS mengurung denominator di ceil(ESS) ≤ den ≤
  min(n, floor(9·ESS/5)) (ESS ≥ 5/9·den minimum campuran),
  dan opsi (den, b) yang tersaring ESS persis + batas
  bawah/persis support (kelas × support terkecil, 2 ×
  support outcome, satu kelas berarti den = support-nya,
  distinct/kelas/min support label 0 berarti den = 0 —
  min support label computed 0 hanya untuk subset kosong,
  tak kosong ≥ 1) +
  granularitas estimasi harus kompatibel dengan satu B
  populasi yang sama, fb/missed disjoint kedua kolam —
  support 2×200 tanpa denominator pada n=300, ESS 99,5
  tanpa denominator layak mana pun, exact 0,951 dengan
  ESS 300 tanpa denominator pada n=300 (den terpaksa 300
  seragam), dan label+prob ESS 600 tanpa denominator
  berdampingan fb/missed campuran B=300 semuanya ditolak;
  denominator persis support di bawah batas bawah
  support/metrik ditolak tanpa syarat (ronde 9), termasuk
  bila denominator+ESS hilang dan estimasi subsetnya
  tidak ada (prob tidak punya estimasi subset, label
  hanya exact): brier/ece berdampingan distinct 0 dan
  macro/lower95 berdampingan kelas/min support label 0
  adalah `InputError`, bukan `CONTINUE`, juga pada n
  raksasa; support 0 sendirian sah (subset kosong),
  support outcome prob 0 berdampingan brier/ece sah (satu
  outcome absen),
  **exact vs macro mustahil** (exact = 1 iff macro-F1 = 1,
  dan batas defisit
  1-macro ≥ min_q max(2(1-exact), q)/(kelas sejati+q) untuk
  q kelas pred-only — exact 0,85 + macro 0,92 pada 2 kelas
  ditolak karena defisit macro 0,08 < 0,15; berlaku juga
  untuk lower95), **fb_eligible + missed_eligible
  > N** (disjoint, termasuk batas bawah dari ESS), support
  mustahil, denominator > N, metrik hadir dengan denominator
  0, lower95 > titik, **upper95 di bawah lantai Wilson-nya**
  (upper95 computed = max(estimasi + z·se, Wilson
  hi(estimasi, ESS)) dan Wilson hi naik terhadap estimasi,
  turun terhadap ESS — tanpa `fb_estimate` lantainya lantai
  estimasi 0, z²/(ESS+z²), jadi upper95 0,01 pada ESS 100
  ditolak walau estimasi dihilangkan, lantai 0,0370; tanpa
  `fb_ess` ESS dikap denominatornya, atau tanpa denominator
  n dikurangi batas bawah missed disjoint), ECE >
  sqrt(Brier), **Brier tepat 0 dengan nilai prob berbeda
  mustahil** (Brier 0 berarti prob = outcome di tiap record,
  jadi nilai prob hanya {0, 1}: distinct > 2 ditolak,
  distinct tepat 2 bila kedua outcome hadir dan tepat 1
  bila satu outcome absen; Brier mungil > 0 dengan distinct
  3 tetap sah), dan bukti
  canary API mustahil (recall segmen 1 dengan recall kelas
  minimum 0,8 pada 4 kelas; class_count < 4 dengan min
  support/recall bukan 0; **terdeteksi segmen di luar batas
  diskret dua sisi** dari min support + min recall atas
  distribusi support 4 kelas — batas bawah minimasi
  Σ ceil(min_recall·t_i) dengan minimum support/recall
  persis, jadi segmen 5/min support 1/min recall 0,5
  memaksa terdeteksi tepat 4 dan recall segmen 0,6 ditolak
  walau ≥ min recall, segmen 13/min recall 0,1 memaksa
  terdeteksi ≥ 4; batas atas dari missed kelas minimum
  terkecil yang terwujud; min recall yang tidak terwujud
  k/t mana pun ditolak walau tanpa recall segmen). HALT pun
  butuh bukti ESS ≥ 30, tetapi **menghilangkan ESS tidak
  menghindar** bila fakta yang dinyatakan membuktikannya:
  ESS minimum campuran bobot {2, 10} pada denominator 54
  tepat 30,0 (b=9 record bobot 10), denominator 53 hanya
  29,446, denominator 100 = 55,559 — jadi upper95 0,90
  dengan `fb_eligible_n=54` tanpa `fb_ess` adalah `HALT`,
  denominator 53 tetap `CONTINUE` (kontrol sah: ESS bisa
  29,446). Denominator lebih kecil pun bisa membuktikan
  lewat granularitas estimasi (missed 27/53 pada
  denominator 53 hanya layak b=0/53, ESS 53) atau opsi
  gabungan satu populasi (label seragam menutupi n memaksa
  ESS subset = denominatornya); bukti dihitung sebagai ESS
  minimum atas b yang kompatibel opsi subset terenumerasi,
  pasangan fb/missed disjoint kedua kolam, dan irisan
  interval B label/prob. Metrik ekstrem dari denominator
  mungil yang tidak membuktikan ESS cukup, atau
  denominator+ESS sama-sama hilang, adalah `CONTINUE`
  (belum terbukti), bukan HALT dan bukan aman — graduate
  tetap tertutup tanpa ESS eksplisit.
- **Override metrics tidak menimpa computed.** Bila `records`
  ada, metrik/ESS eksplisit yang hadir wajib cocok dengan hasil
  hitung IPW (toleransi 1e-6) dan denominator/support sama
  persis; yang bertentangan ditolak. Yang cocok dalam toleransi
  pun **tidak dipakai** — keputusan selalu memakai nilai
  computed, jadi selisih toleransi tidak bisa menggeser metrik
  melewati ambang. `metrics` hanya mengisi yang tidak bisa
  dihitung records, terutama lower95 macro-F1.
- Keputusan hanya di checkpoint: di luar kelipatan 100 status
  selalu `CONTINUE` apa pun metriknya, termasuk metrik ekstrem
  sebelum 100 dan metrik sempurna di 350. Batas HALT ketat
  (tepat 0,05 / tepat 0,10 tidak halt); batas graduation
  inklusif (toleransi float 1e-12 untuk metrik computed tepat di
  batas). HALT mengalahkan GRADUATE. Di cap 600 tanpa graduation
  → `STOP_NO_GRADUATION`; 600 < N ≤ 10¹⁸ → `CAP_EXCEEDED`
  (graduate di luar desain terdaftar tidak diakui); N di atas
  cap int in-process 10¹⁸ → `InputError` (pola cap yang sama
  dengan angka/seed/epoch/k-n Wilson; denominator, support,
  dan injeksi rotasi juga dibatasi 10¹⁸ — int raksasa
  in-process tidak crash batas digit int→str/Overflow float).
  Metrik yang hilang tidak mengarang keputusan.
- **Lower95 macro-F1 tidak dihitung di sini** — harus diberikan
  dari luar dengan metode terdaftar (mis. bootstrap); tanpa itu
  graduation tidak bisa tercapai dari record saja. ECE peka
  terhadap pilihan bin; 10 bin lebar-sama adalah konvensi modul
  ini.

## CLI

```sh
python3 scripts/canary_shadow.py plan --input plan.json
python3 scripts/canary_shadow.py evaluate --input eval.json
python3 scripts/canary_shadow.py --self-test
```

`--input -` membaca stdin. Input rusak — JSON tidak valid, kunci
duplikat di level mana pun, `NaN`/`Infinity`/angka meluap
(`1e999`, int raksasa), surrogate Unicode di kunci/nilai mana pun,
nesting > 64 level (termasuk yang akan memicu RecursionError),
list JSON > 100.000 elemen / objek > 1.024 kunci / total node
> 2.000.000 (cap lebar anti-amplifikasi pemindaian; lebar
diperiksa sebelum anak dimasukkan stack),
env HMAC non-UTF8/kosong/di luar 32–128 byte/degenerat (bila
dipakai; env ada tetapi tidak dipakai = warning, termasuk
env kosong),
tipe salah (bool bukan int,
`metrics` bukan objek), kunci tak dikenal, seed canary lemah,
seed canary = shadow, epoch menurun, window selain 50,
record fb+missed bersamaan, metrik/ESS/support kontradiktif,
nilai di
luar rentang, berkas hilang — exit 2 dengan pesan bersih tanpa
traceback (echo nilai input di pesan error dipotong 64 char
dan tidak crash untuk int/kontainer raksasa — int di atas
10¹⁸ diringkas jumlah bit-nya — jadi kunci/id/angka raksasa
tidak membanjiri stderr; n JSON 19 digit di atas 10¹⁸
ditolak cap int in-process yang sama, exit 2). Jalur
in-process menerima subclass tipe dasar sebagai nilai
polosnya (ronde 11–13 di atas, termasuk dict berkunci
non-string, `Fraction`/`Decimal` property override,
dan subclass `__getattribute__` meledak; objek spoof
property `__class__` bukan subclass asli dan ditolak
bersih);
struktur in-process
`build_plan`/`build_evaluate` lebih dalam dari 64 level
atau lebih dari 2.000.000 node (cap JSON yang sama,
termasuk struktur self-referential) ditolak `InputError`.
Keputusan `HALT`/`STOP_NO_GRADUATION` bukan error:
exit 0, keputusan di JSON.

Contoh input plan (seed contoh berformat benar, **bukan** seed
asli — jangan dipakai):

```json
{"canary_seed": "9f2c41a87bd305e6c19a4f72d8b6503e17a9c4d2f608b53e91a7c3d5f20486b9",
 "shadow_seed": "shadow-2026-12",
 "pool_version": "pool-v1", "canary_count": 20,
 "injections_since_rotation": 3, "days_since_rotation": 3,
 "shadow_items": [{"id": "job-1", "edge": true},
                  {"id": "job-2", "edge": false}]}
```

Contoh input evaluate (metrik lengkap dengan ESS/support; atau
`records` untuk dihitung IPW). Contoh ini berstatus `CONTINUE`,
bukan `GRADUATE`: segmen canary hanya 3 outcome (< 20, kelas
tidak lengkap) walau metrik shadow lolos — gerbang canary
memang bekerja begitu:

```json
{"canary": {"pool_version": "pool-v1",
            "canary_seed": "9f2c41a87bd305e6c19a4f72d8b6503e17a9c4d2f608b53e91a7c3d5f20486b9",
            "outcomes": [
              {"detected": true, "kelas": "off_by_one", "epoch": 3},
              {"detected": true, "kelas": "stale_version", "epoch": 3},
              {"detected": false, "kelas": "inverted_guard", "epoch": 3}]},
 "shadow": {"metrics": {"n": 300, "fb_upper95": 0.04,
                        "missed_critical": 0.05,
                        "macro_f1_lower95": 0.90, "macro_f1": 0.92,
                        "exact": 0.95, "ece": 0.03, "brier": 0.05,
                        "fb_eligible_n": 100,
                        "missed_eligible_n": 100,
                        "label_n": 300, "prob_n": 300,
                        "fb_ess": 100, "missed_ess": 100,
                        "label_ess": 300, "prob_ess": 300,
                        "label_class_count": 2,
                        "label_min_class_support": 100,
                        "prob_min_outcome_support": 100,
                        "prob_distinct_count": 10}}}
```

## Yang belum ada

Penyisipan canary ke antrean/paket nyata; penyimpanan seed, kunci,
dan riwayat outcome; penjadwal rotasi; label shadow dual-human
(alpha ≥ 0,75); canary AST-mutated dari kode produksi; uji
kebocoran diskriminator atas template ini; koreksi sequential
(alpha-spending) untuk CI; penegakan proses pendaftaran
seed/aturan edge sebelum binding dicatat (grind sebelum
pencatatan tidak bisa dicegah modul); kalibrasi empiris semua
ambang, ESS, dan support minimum. Cek opsi subset persis
dibatasi enumerasi (rentang denominator dari ESS ≤ 20.000,
pasangan opsi fb/missed ≤ 400.000, denominator+ESS hilang
batas atas denominatornya — exact_den/cap disjoint — ≤
1.000, kelebihan support segmen canary untuk DP batas
bawah ≤ 1.000): di luar itu hanya batas analitik perlu yang
ditegakkan (denominator persis di bawah batas bawah
support/metrik tetap ditolak analitik di semua ukuran) —
wilayahnya jauh di luar cap graduate 600 /
segmen graduate 20–25, tetapi kontradiksi metrics-only
raksasa di sana bisa lolos sebagai `CAP_EXCEEDED`/`CONTINUE`,
bukan ditolak. Lantai Wilson tanpa ESS memakai kap ESS
(denominator, atau n dikurangi batas bawah missed), bukan
ESS maksimum yang kompatibel gabungan persis — syarat perlu,
bukan cukup. Bukti ESS HALT tanpa ESS mensyaratkan
denominator hadir: denominator+ESS sama-sama hilang tidak
HALT dari granularitas estimasi saja (estimasi rasional
yang memaksa denominator besar bisa lolos `CONTINUE`;
graduate tetap tertutup), dan pasangan fb/missed yang
denominator+ESS-nya hilang hanya menyumbang gabungan
interval B ke bukti itu (syarat perlu, bukan pasangan
disjoint persis), jadi sebagian bukti gabungan bisa
terlewat sebagai `CONTINUE`. Cek Brier hanya untuk Brier tepat 0; Brier yang
dibulatkan ke 0 dari nilai mungil > 0 akan ditolak bila
distinct-nya > 2, jadi nyatakan Brier presisi. `wilson_ci`
menerima z `Decimal`/`Fraction`/int besar hanya lewat
konversi float (presisi di atas float tidak dipertahankan;
meluap float = (0, 1), underflow = (p, p)), dan k/n
`Decimal`/`Fraction` tidak diterima.
