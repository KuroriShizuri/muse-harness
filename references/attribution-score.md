# Skor atribusi multi-defect (attribution score) — antrean batch67

Implementasi: `scripts/attribution_score.py` (stdlib saja, Python
3.10+), terdaftar di self-test `scripts/ci_calibration.py`.
`attribution_score.py score berkas.json` mencetak laporan JSON
**compact satu baris** ber-cap keluaran 64 juta karakter
(EGM10-M1, di bawah); `--self-test` menjalankan
pemeriksaannya sendiri.

## Masalah

Verdict yang benar belum berarti atribusi yang benar. Pada bundle
dengan beberapa cacat yang ditanam (graft 2–4 cacat + distractor),
judge bisa mengembalikan TIDAK VALID sambil menunjuk kriteria, berkas,
atau lokasi yang salah — atau menemukan satu cacat dan melewatkan
sisanya. Scorer ini menilai penunjukan itu sendiri: prediksi cacat
dicocokkan ke ground truth, dan yang tidak cocok dilaporkan, bukan
dibuang diam-diam.

## Aturan pencocokan

Sepasang (prediksi, gold) hanya boleh dicocokkan bila **semua**
terpenuhi:

1. `file` identik persis;
2. IoU span ≥ ambang (default 0,5). Span adalah `[awal, akhir]`
   **inklusif** dalam satuan yang konsisten (nomor baris atau offset —
   pemanggil yang memastikan konsistensinya; scorer tidak tahu). IoU
   dihitung eksak sebagai `Fraction` dan ambang dibandingkan sebagai
   Fraction desimalnya, jadi span raksasa yang IoU float-nya
   membulat ke ambang (tepat di bawah 0,5 terbaca 0,5) tidak lolos
   palsu;
3. ada label prediksi yang ekuivalen dengan label gold. Label =
   primary (`criterion`/`primary`) + `secondary` (multi-label).
   Ekuivalensi hanya dari `equivalence_classes` yang diberikan
   pemanggil; tanpa kelas, hanya label identik yang cocok. Wakil
   kanonis sebuah kelas adalah anggota terkecilnya sesudah sort
   kanonis (permutasi kelas/anggota tidak mengubahnya), dan metrik
   per-code dihitung atas code kanonis.

Pencocokan adalah assignment bipartite yang memaksimalkan jumlah
pasangan layak lebih dulu, lalu meminimalkan total biaya
`biaya_label + alpha * (1 - IoU) - epsilon_blocker`, dengan
`biaya_label` = tingkat primary 0 (primary–primary ekuivalen), 0,25
(primary satu sisi ekuivalen secondary sisi lain), atau 0,5 (hanya
secondary–secondary), **dikurangi reward TP atas label irisan**:
code kanonis `c` bernilai `0,4/(P_c+G_c)`, dengan `P_c`/`G_c` total
kemunculan label itu di semua prediksi/gold **semua bundle**
(akuntansi global). Biaya pasangan bisa negatif.

Reward TP ini menggantikan penalti symmetric-difference ronde 3
yang **buta komposisi** (temuan EGM3-A): prediksi kurang-secondary
(FN) seri dengan prediksi lengkap+secondary sampah (FP) pada
`|XOR|` yang sama, dan pemenang serinya bisa berbalik hanya karena
nama label sampahnya, skor ikut berubah. Akuntansi globalnya label
sampah terhitung FP entah prediksinya cocok atau tak cocok (kecuali
ter-suppress), sedangkan label gold yang hanya dibawa prediksi
lengkap menjadi TP bila prediksi itu yang cocok dan FP+FN bila ia
yang kalah — yang membedakan pilihan adalah TP yang diraih, bukan
jumlah XOR, dan nama label sampah tidak masuk biaya sama sekali.
Bobot `1/(P_c+G_c)` adalah marginal macro-F1 code itu
(`F1_c = 2·TP_c/(P_c+G_c)` pada akuntansi mentah tanpa supresi),
diskalakan agar TP code langka (`P_c+G_c=2`) bernilai 0,2, yaitu
FP+FN yang dihindari (2 × 0,1); TP code yang sering muncul bernilai
lebih kecil bagi macro-F1. Prediksi bersih vs ber-sampah dengan
irisan TP yang sama memang seri secara akuntansi (per-code-nya
identik di kedua pilihan). Prediksi dan gold diurutkan kanonis
tanda tangan struktural (file, span, blocker-dulu, jumlah label,
specificity, jumlah + fitur specificity/reward
ancestor/descendant precedence, ukuran kelas ekuivalensi
**eksak** + fitur anggotanya, multiset reward label), lalu isi
label (primary/secondary) sebagai pemutus bebas-urutan — id
hanya sesudah isi identik — sebelum matching/supresi,
dan temuan yang **identik persis** (file, span, blocker, primary,
secondary) di-dedup berbagi satu slot matching: assignment
bipartite berkapasitas **unit per temuan ground-truth dan per
prediksi**, jadi duplikat eksak tidak menjadi dua TP dan satu
prediksi tidak mencocokkan dua gold (duplikat non-wakil tetap
dinilai FP/FN/supresi penuh). Bobot pasangan cocok persis
(exact) = **1,0**; kontribusi supresi didiskon **0,5 < 1**
(manfaat seri + nilai slot assignment supresi). Urutan proses
bundle juga kanonis: tanda struktural penuh per cacat +
**multiset relasi internal bundle** (pasangan layak cocok dan
layak supresi beserta tingkat/IoU/reward/blocker-nya) + digest
isi bundle sebagai pemutus bebas-urutan terakhir — pool
anggaran global yang jenuh tidak bergantung urutan input bundle
**tanpa `bundle_id` sekalipun** (temuan EGM7-B2: tanda lama
yang hanya menghitung ancestor/descendant seri, urutan proses
jatuh ke id posisional, skor agregat berbalik mengikuti
permutasi bundle), laporan tetap urutan input. Multiset
fitur/reward/isi masuk tanda sebagai **digest berukuran
tetap** (EGM8: tuple fitur ancestor/kelas ribuan elemen dan
tuple reward 64 Fraction membuat perbandingan sort sebanding
faktor label/relasi per perbandingan); urutan digest bukan
urutan leksikografis isinya dan tabrakan digest (blake2b 16
byte) diabaikan. Kualifikasi: digest isi memakai nama label,
jadi renaming bisa mengubah urutan proses bundle yang
struktural+relasinya seri persis saat pool jenuh; permutasi
tidak pernah mengubahnya. Seri biaya diputus
fitur struktural invarian renaming/id, bukan nama label, bukan
urutan input, dan bukan id otomatis posisional: (i) kredit epsilon
konsekuensi supresi (maks 4e-10) — prediksi yang bila cocok bisa
menyerap prediksi lain yang tak cocok (relasi
ekuivalensi/`precedence_pairs` + IoU ke induk dan gold induk;
manfaatnya FP primary yang hilang, secondary yang menjadi
TP/terduplikasi, false blocker yang terhindari) didahulukan,
karena pemenang seri menentukan apakah yang kalah terserap atau
menjadi false blocker (temuan EGM4: DATA vs CODE+[TEST] seri
biaya persis, `false_blockers` berbalik mengikuti permutasi input
tanpa id); (ii) epsilon jumlah label (5e-12/label, yang berlabel
lebih sedikit lebih bersih); digit seri manfaat + komposisi
(di bawah); baru isi label sebagai pemutus bebas-urutan
terakhir. Kredit epsilon itu
**jenuh** untuk manfaat besar — `B/(B+0,01)` membuat manfaat 50
vs 40 laporan terserap sama-sama membulat ke kredit terskala
yang sama dan pemenang berbalik mengikuti permutasi (temuan
EGM6, `false_blockers` 41 vs 51) — karena itu manfaat supresi
dihitung **eksak sebagai Fraction ter-diskon 0,5** dan
dikodekan sebagai digit integer di bawah biaya Hungarian
terkuantisasi, diskalakan KPK penyebut nilai yang hadir
(manfaat sub-mikro pun eksak: 0,9·10⁻⁶ + 0,9·10⁻⁶ mengalahkan
10⁻⁶ + 0), diikuti digit **komposisi manfaat** leksikografik —
false blocker terserap terbanyak, jumlah terserap, TP
secondary tergabung, sampah secondary tersedikit, duplikat
secondary terserap — lalu peringkat kunci pasangan (tanda
struktural + isi label). Komposisi wajib: total manfaat bisa
seri persis (1/5) dengan komposisi berbeda, kandidat A
menyerap false blocker dan kandidat B menyerap penalti label
senilai sama, dan seri itu dulu jatuh ke id posisional
sehingga `false_blockers` berbalik 1 vs 2 mengikuti permutasi
tanpa id (temuan EGM7-B1); false blocker didahulukan adalah
keputusan eksplisit yang sama dengan epsilon seri blocker.
Basis tiap digit melebihi total penalti maksimum digit itu
atas semua pasangan assignment, jadi urutan digit
**leksikografik antar pasangan**, bukan hanya per pasangan
(digit lama bisa meluber: dua pasangan berpenalti maksimum
mengalahkan selisih biaya satu kuantum — EGM7-M1). Seri
terkuantisasi diputus manfaat + komposisi eksak terbesar,
bukan urutan input/id posisional, sebesar apa pun manfaatnya.
Kualifikasi digit: KPK penyebut di atas 1024 bit jatuh ke
skala 10²⁴ (selisih total manfaat di bawah ~10⁻²¹ bisa salah
urut) — EGM8: batas ini berlaku selalu, bukan hanya komponen
berkerja besar, karena KPK penyebut manfaat bisa tumbuh
ribuan bit dari banyak penyebut prima walau komponennya
kecil dan perkalian int raksasanya sendiri kerja tak
terbebankan. EGM11-B3 menutup sumbernya di hulu: semua
jumlah `Fraction` manfaat kredit, nilai slot supresi,
reward irisan label, dan tujuan DP/lokal diskalakan ulang
ke grid 10²⁴ begitu penyebut hasil melewati 256 bit
(penyebut bobot adalah hitungan kemunculan code; 540 code
berhitungan prima dulu membuat manfaat berpenyebut 5523
bit, +3,19 detik gcd int raksasa tak terbebankan pool).
Di bawah 256 bit jumlah tetap eksak — kasus seri kecil dan
sub-mikro tidak berubah; di atasnya galat skala ulang
≤0,5·10⁻²⁴ per penjumlahan, kualifikasi ~10⁻²¹ yang sama. Mengganti nama label
sampah tidak mengubah pemenang maupun skor selama
manfaat/komposisi/struktural membedakannya, permutasi input
tidak mengubah hasil, dan urutan laporan mengikuti urutan
kanonis itu.

**Seri blocker diputuskan eksplisit** (catatan EGM3, hierarki
epsilon EGM4): `epsilon_blocker` = 1e-9 per sisi blocker (prediksi
blocker dan/atau gold blocker), di atas kredit supresi + epsilon
jumlah label (jumlah keduanya < 1e-9). Pada biaya yang seri
(selisih < 1e-9 dianggap seri), prediksi blocker yang dicocokkan
— yang tak cocok adalah non-blocker, bukan false blocker — dan
gold blocker yang dicocokkan — yang terlewat adalah non-blocker.
Di luar epsilon seri itu, blocker bukan dimensi biaya: prediksi
non-blocker berlabel/lokasi lebih baik tetap bisa mengalahkan
prediksi blocker.
Diselesaikan dengan algoritme Hungarian **rectangular** asli
O(min(n,m)² · max(n,m)) atas **submatriks layak** (baris/kolom
tanpa tepi layak dibuang) yang dipecah **komponen konflik**
bipartite (komponen terpisah independen persis; diagonal
800×800 = 800 komponen 1×1 selesai sekejap) — sisi yang lebih
kecil menjadi baris (transpose bila prediksi lebih banyak
daripada gold), tanpa mem-pad matriks ke persegi dan tanpa
dummy: tepi tak-layak berbiaya BIG memprioritaskan
kardinalitas maksimum, baru biaya layak minimum. Tepi kandidat dibangun **sparse lewat indeks label/berkas**
(EGM8-B3: matriks biaya 1000×1000 label disjoint ber-63
secondary dulu membayar irisan label sejuta pasangan = 25
detik sebelum IoU/cap sempat memeriksa, dan matriks
manfaat/komposisi/peringkat padatnya ber-reset per bundle;
kini label disjoint = nol tepi kandidat, cek IoU integer
mendahului irisan label, irisan di-cache per pasangan tanda
tangan label, dan enumerasi + tepi/irisan yang benar-benar
dibangun dibebankan **pool konstruksi global 4 juta satuan**
per unit sebelum dibangun — di atas sisa pool ditolak
fail-closed). Bebangan irisan per cache-miss adalah
**3 × min(jumlah label prediksi, gold) pasangan tanda
tangan aktual itu** (iterasi sisi kecil + lookup bobot +
jumlah `Fraction` atas irisan), bukan rata-rata label
bundle (EGM10-B1: filler 1-label menarik rata-rata turun
ke ~10 sehingga 34 bundle 80×80 ber-64 label + 920 filler
lolos pool padahal jumlah `Fraction` irisan 63 label per
pasangan berjalan 23,3 detik; kini bentuk itu ditolak
pool konstruksi ~2,8 detik dan 1 bundle yang sama tetap
diterima). Pola rata-rata yang sama di relasi internal
tanda bundle juga dihapus: estimasi dasar relasi dicek
sebelum tanda tangan dibangun, lalu irisan
prediksi–gold, irisan secondary–induk, dan digest reward
secondary dibebankan per unit aktual yang sama
(3 × min label kedua sisi; digest secondary
3 × jumlah secondary-nya) sebelum dibangun — melewati
sisa pool relasi degradasinya penanda ukuran + pool
habis, bukan digest `Fraction` tak terbebankan. Total kerja Hungarian Σ min²·max per komponen
dibebankan **pool matching global seluruh input 20 juta
satuan** (EGM8-B4: cap per bundle dulu membuat 250 bundle
200×200 padat masing-masing di bawah cap tetapi totalnya
~270 detik; kini bundle yang menghabiskan pool ditolak
sebelum Hungarian-nya, penolakan dini saat komponen tumbuh
melewati sisa pool saat tepi dibangun) **ditolak fail-closed
exit 2** (matriks layak padat 800×800 = 512 juta satuan,
> 100 detik loop Python — EGM7-M2), bukan dinilai lambat
diam-diam: pecah bundle atau kurangi cacat per bundle.
Konsekuensi jujur cap ini: matching padat di atas ~271×271
satu bundle, atau total padat setara di banyak bundle,
ditolak walau dulu diterima lambat. Mem-pad ke persegi membuat kasus rectangular
seperti 500 prediksi × 2 gold kubik 500³; bentuk rectangular
menyelesaikannya dalam hitungan milidetik. Bukan greedy
(greedy urutan-input bisa merebut gold yang satu-satunya cocok untuk
prediksi lain) dan bukan brute-force (hanya oracle self-test untuk n
kecil, dibandingkan atas matriks acak ber-seed tetap, termasuk
bentuk rectangular lebar/tinggi dan tepi tak-layak). Biaya
diskalakan ke int dengan faktor 10¹²; selisih biaya di bawah 10⁻¹²
satuan bisa seri (kualifikasi skala: alpha yang sangat kecil membuat
selisih lokasi di bawah resolusi itu tak terbedakan).

## Supresi duplikat pasca-matching (dedup eksak saja, tanpa dedup buta)

**Tidak ada dedup buta sebelum pencocokan** — hanya dedup temuan
yang identik persis (kapasitas unit, di atas). Dedup pra-matching
yang buta terhadap gold menelan cacat yang sebenarnya berbeda:
dua cacat ber-span sama berkode berbeda yang sama-sama terdaftar
`specificity` dinilai separuh walau prediksinya persis, dan rantai
tumpang tindih transitif A–B–C menelan C. Karena itu matching
berjalan atas semua prediksi **berbeda** lebih dulu (sadar-gold),
dan duplikat ditangani sesudahnya lewat matching/FP:

- Prediksi yang **cocok** ke gold mana pun tidak pernah dibuang.
  Dua prediksi yang masing-masing cocok ke gold berbeda — termasuk
  ber-span sama, berkode ekuivalen, atau terhubung pasangan
  precedence — keduanya dinilai penuh.
- Pemenang atas satu gold dipilih biaya label+lokasi matching, bukan
  precedence: prediksi generik ber-lokasi persis tidak dibuang demi
  prediksi spesifik yang bergeser.
- Sesudah matching, prediksi **tak cocok** boleh di-suppress
  (dilaporkan di `deduped_predicted` dengan `kept_id` + `reason`,
  tidak dihitung FP) hanya bila ia label pesaing atas cacat yang sama
  dengan prediksi yang **cocok**: berkas sama, IoU span ≥ ambang
  terhadap prediksi cocok itu **dan terhadap gold induknya** (N3 —
  tanpa syarat gold, span bergeser berantai bisa IoU ≥ ambang ke
  prediksi cocok yang sendiri bergeser dari gold, tetapi hanya 0,25
  ke gold-nya; itu cacat lain, bukan duplikat), primary berbeda, dan
  salah satu dari (a) primary ekuivalen (`reason: equivalence`), atau
  (b) pasangan eksplisit `precedence_pairs: [[generik, spesifik], …]`
  menyatakan primary-nya generik dari primary induk
  (`reason: precedence_pair`). Relasi pasangan ini ditutup
  transitif **hanya sampai kedalaman dmax=2** (EGM6: `[A,B]` +
  `[B,C]` berarti A generik dari C dan boleh ter-suppress
  langsung oleh induk C yang cocok, tetapi rantai 3 langkah
  tidak mengimplikasikan supresi — daftarkan pasangan
  langsungnya bila diinginkan; tetap wajib lolos syarat IoU ke
  induk + gold induk; `parameters` menggemakan pasangan
  terkanonisasi terurut + `precedence_depth_cap` + audit).
  Closure penuh tanpa cap **kuadratik** (rantai 2000 pasangan =
  2.001.000 pasangan closure; hub 1000 generik → MID → 1000
  spesifik = 1.002.000 pasangan dari 2000 pasangan masukan),
  jadi DAG precedence dibuktikan asiklik dengan **Tarjan SCC**
  iteratif, ancestor tiap spesifik di-precompute kedalaman ≤ 2
  sebagai **tuple terurut** (iterasi bebas `PYTHONHASHSEED`,
  EGM13-M1; keanggotaan hanya dipakai audit sampel terbatas),
  pasangan
  > 8192 / closure > 65536 pasangan / kerja konstruksi ancestor
  di atas cap ditolak fail-closed, dan **audit subsumption
  sampel deterministik** (stride atas closure terurut + sampel
  negatif aritmetika indeks, tanpa acak/hash) memverifikasi
  lookup terhadap BFS kedalaman ≤ dmax beserta invariant
  kedalaman sampel ≤ dmax pada setiap input. Yang tidak
  transitif adalah supresinya: tidak pernah lewat prediksi
  ter-suppress lain.
- Bila beberapa induk cocok memenuhi syarat, assignment **semua**
  prediksi ter-suppress ke induknya dipilih **bersama (joint)**,
  bukan greedy sekuensial per prediksi (temuan EGM3-B): pilihan
  induk prediksi pertama bisa menghabiskan slot label yang
  dibutuhkan prediksi kedua — label yang sudah tergabung tidak
  memberi TP kedua — sehingga optimum bersama terlewat walau tiap
  langkah greedy tampak terbaik saat itu. Tujuan bersamanya nilai
  slot label tergabung: slot (induk, label secondary baru di luar
  label induk sendiri) bernilai reward TP `0,4/(P_c+G_c)` bila
  labelnya milik gold induk dan penalti FP `0,2/(P_c+G_c)` bila
  bukan, dihitung **sekali per slot** walau beberapa prediksi
  ter-suppress mengaktifkannya ke induk yang sama; seri nilai
  diputus jumlah IoU ke gold induk, jumlah IoU ke induk, jumlah
  specificity induk tertransformasi `s/(1+s)`, lalu tie-break
  **struktural slot TP teraktifkan terbanyak dan slot FP
  teraktifkan tersedikit**, baru tuple kunci isi induk
  terkecil (berkas, span, blocker, primary, secondary; id
  terakhir) menurut urutan kanonis ter-suppress. Tie-break
  TP/FP wajib mendahului kunci induk (temuan EGM5): nilai slot
  berbobot bisa seri persis antara assignment 2 TP + 1 FP dan
  1 TP + 2 FP (penyebut kemunculan code berbeda), dan
  `kept_id` posisional/eksplisit adversarial membalik pilihan
  induk dan skor per-code/micro mengikuti permutasi input. Urutan tujuan
  yang sama dipakai DP eksak, pencarian lokal (kunci awal
  greedy/pairwise/IoU, kandidat dan delta gerak, perbandingan
  akhir), pilihan satu item, dan pemangkasan dominasi: opsi
  yang terdominasi di semua konteks (slot positif ekstra / slot
  negatif yang dihindari + tie-break tidak lebih buruk;
  slot-set identik hanya menyisakan tie-break terbaik)
  dipangkas lebih dulu, dan syarat slot ekstranya membuktikan
  pendominasi tidak pernah lebih buruk TP/FP-nya di konteks
  mana pun (ekstra pendominasi tanpa slot FP, ekstra
  terdominasi tanpa slot TP).
  Nilai slot assignment bersama didiskon 0,5 < exact 1,0 secara
  seragam (urutan optimum tidak berubah). Konstruksi opsi
  supresi sendiri diindeks per primary kanonis induk dan
  estimasinya — Σ item kandidat induk × (12 + 6×|secondary
  item|) + sort opsi per item, berfaktor tahap
  konstruksi/pangkas slot-identik/komponen/tabel lokal —
  dibebankan pool konstruksi global **sebelum opsi dibangun**
  (EGM8-B2: 200 induk + 200 generik ber-63 secondary dulu
  14,6 detik konstruksi/pangkas/tabel di luar pool mana pun,
  cap 500 ~91 detik; kini ditolak fail-closed di atas sisa
  pool, TP/FP/nilai slot opsi dihitung sekali saat konstruksi
  dan disimpan, tabel lokal diestimasi sebelum dibangun dan
  slotnya diremap lokal komponen). EGM17: TP/FP/nilai slot
  diagregat per (item, label secondary yang sudah dimiliki
  induk, label secondary milik gold induk), jadi jumlah
  Fraction nilai berjalan sekali per tanda induk/gold berbeda
  — bukan per opsi × label (28 ribu opsi ber-63 secondary dari
  input ~0,1 MB dulu 1,76 juta tambah Fraction, ~6–8
  detik/RSS ~204–216 MB, karena faktor label lama 2 melewatkan
  hash slot + komponen + tabel per label; kini faktor label 6
  dan bentuk itu ditolak cap memori di bawah). Cap memori opsi
  per bundle Σ kandidat × (1 + |secondary|) ≤ 262.144 unit
  dicek dari agregat hitungan kandidat sebelum satu opsi pun
  dibangun (EGM17-B2: 210 ribu opsi ber-1 secondary dari input
  ~0,08 MB dulu RSS ~342 MB padahal estimasi kerjanya lolos
  pool — pool membebankan kerja, bukan memori yang hidup
  bersamaan; kasus sah 340×660 opsi secondary-0 = 224.400 unit
  tetap diterima, bentuk tepat di batas cap terukur RSS
  ≤ ~225 MB/≤ ~2,5 detik; kandidat yang akhirnya tersaring
  berkas/IoU ikut terhitung cap, harga fail-closed-nya).
  Assignment bersama
  diselesaikan **eksak** per komponen konflik
  (prediksi ter-suppress yang berbagi slot) dengan DP
  parent-pointer atas himpunan slot teraktifkan, selama sisa
  **pool anggaran kerja global seluruh input** tidak terlampaui
  — satu pool DP/lokal/pangkas/kredit seri untuk semua komponen
  konflik semua bundle, tidak di-reset per komponen/bundle
  (anggaran per komponen saja membuat total kerja tak terbatas
  mengikuti jumlah komponen). Kerja **nyata** yang dihitung:
  transisi = keadaan lapisan × jumlah opsi item (anggaran lama
  keadaan × item melewatkan faktor opsi dan penyalinan tuple
  pilihan — n=25 beropsi 16 lolos anggaran lama tetapi berjalan
  puluhan detik), kerja slot per transisi, **kerja mask sebesar
  bit-length mask slot** (operasi OR/AND/hash mask int raksasa
  per transisi berbiaya sebanding bit-length-nya — mask
  kuadratik bila slot sangat banyak; mask dibangun lewat
  bytearray, bukan `sum(1 << s)`), pengurutan peringkat
  keadaan, konstruksi mask per opsi, dan keadaan kumulatif
  semua lapisan termasuk ukuran mask kuncinya. Label per cacat
  dibatasi primary + secondary ≤ 64 dan span ≤ 128 bit agar
  slot per opsi/mask dan aritmetika IoU tidak meledak dari satu
  cacat raksasa (di atasnya input ditolak fail-closed).
  Komponen di luar anggaran memakai pencarian lokal bersama
  berbatas pool global yang sama (assignment awal
  greedy/pairwise/IoU/bergilir sejauh anggaran memungkinkan,
  gerak satu prediksi sampai optimum lokal atau anggaran
  evaluasi habis; pool lokal habis = opsi struktural terbaik
  per item dengan urutan tujuan yang sama; komponen 500×500
  selesai dalam hitungan detik, bukan berjam-jam) yang **tidak
  dijamin optimum global** — lihat kejujuran heuristik.
- Registrasi `specificity`/`precedence` **saja tidak memicu
  supresi** — peringkat specificity bukan relasi generik→spesifik
  atas sepasang kode. Keduanya hanya tie-break pemilihan induk
  supresi. Ujung `precedence_pairs` dan kunci specificity
  dikanonisasi lewat `equivalence_classes`: anggota kelas mewarisi
  specificity/pasangan wakilnya; specificity yang bertentangan di
  dalam satu kelas, pasangan duplikat/terbalik/siklus/ekuivalen
  ditolak fail-closed.
- Arah pasangan asimetris: generik yang kalah dari spesifik yang
  cocok terserap (spesifik benar mengimplikasikan generik), tetapi
  spesifik tak cocok di samping generik yang cocok tetap FP/false
  blocker (generik benar tidak mengimplikasikan spesifik).
- Primary identik yang tumpang tindih tidak di-suppress (laporan
  ganda berkode sama kena FP), dan bila tidak ada induk yang cocok
  tidak ada supresi sama sekali — semua yang tak cocok adalah FP.
- Secondary prediksi ter-suppress digabung ke label induknya
  **hanya** untuk akuntansi per-code (sesudah matching; tidak
  mengubah kelayakan atau biaya pasangan, dan tidak pernah membuat
  `label_exact_match` benar). Primary yang ter-suppress tidak
  digabung.

## Metrik

- Per-code precision/recall/F1 atas label kanonis: pada pasangan
  cocok, label irisan = TP, label prediksi-saja = FP, label
  gold-saja = FN; prediksi tak cocok = FP semua labelnya, gold tak
  cocok = FN semua labelnya. Macro-F1 = rata-rata F1 semua code yang
  muncul (None bila tidak ada code sama sekali — bukan 1,0 palsu);
  micro juga dilaporkan.
- Strict bundle exact-match: semua gold ketemu **dan** nol prediksi
  tak cocok (dengan demikian juga nol false blocker; false blocker =
  prediksi tak cocok dengan `blocker: true`, dilaporkan tersendiri di
  `false_blockers`). Distractor non-blocker tetap merusak strict
  karena ia prediksi tak cocok, tetapi tidak dihitung false blocker.
- `label_exact_match` lebih ketat dan **tidak komposit**: primary
  kanonis tiap pasangan cocok harus sama, himpunan label kanonis
  prediksi cocok itu **sendiri** (tanpa secondary gabungan dari
  prediksi ter-suppress) identik dengan gold, **dan** nol prediksi
  ter-suppress di bundle. Secondary yang hanya lengkap lewat
  penggabungan supresi tetap dapat kredit TP per-code, tetapi bukan
  label-exact, dan laporan generik ekstra yang terserap tetap
  laporan ekstra. Primary/secondary yang tertukar juga bukan
  label-exact walau himpunannya sama dan per-code-nya TP penuh.
  Bundle bisa strict-exact tanpa label-exact (mis. primary prediksi
  = secondary gold, atau ada laporan terserap). Keputusan eksplisit:
  `label_exact_match` (dan strict) menilai **label saja** —
  ketidakcocokan flag blocker pada pasangan yang cocok (prediksi
  non-blocker atas gold blocker atau sebaliknya) tidak merusaknya,
  dan span yang hanya lolos ambang IoU bukan span identik juga
  tidak; blocker hanya dinilai lewat `false_blockers` untuk prediksi
  tak cocok.
- `unmatched_predicted` dan `unmatched_gold` selalu dilaporkan per
  bundle beserta kriteria, berkas, dan span-nya.

## Kejujuran heuristik — baca sebelum memakai angkanya

- **Ambang IoU 0,5 dan alpha (default 1,0) adalah heuristik antrean
  batch67, bukan standar.** Tidak diambil dari literatur, tidak
  dikalibrasi atas data bundle nyata, dan tidak ada bukti 0,5 adalah
  batas yang tepat untuk span cacat di harness ini. Angka 0,5
  dipinjam dari konvensi longgar deteksi objek; span baris cacat
  bukan kotak objek. Biaya label 0 / 0,25 / 0,5 sama arbitrernya
  (tidak bisa diubah pemanggil; mengubahnya berarti mengubah kode).
  Skala reward TP 0,4 dan penalti FP slot supresi 0,2 sama
  arbitrernya: bobot relatif antar code diturunkan dari marginal
  macro-F1 akuntansi mentah, tetapi skala absolutnya terhadap
  tingkat primary/alpha adalah pilihan heuristik, dan bobot
  dihitung dari kemunculan mentah sebelum supresi (supresi yang
  memaafkan primary mengubah penyebut akuntansi sebenarnya), jadi
  matching tidak diklaim optimum macro-F1 persis bila
  tingkat/lokasi/supresi ikut menukar.
  Ambang/alpha bisa diubah (`alpha`, `iou_threshold` di input atau
  `--alpha`/`--iou-threshold` di CLI) justru karena belum ada dasar
  untuk membekukannya — laporan selalu mencetak parameter yang
  dipakai di `parameters`.
- **Equivalence classes, specificity, dan precedence_pairs adalah
  masukan pemanggil, bukan kebenaran scorer.** Kelas yang terlalu
  longgar menggelembungkan skor; pasangan generik→spesifik yang salah
  menyerap FP yang seharusnya dihitung. Scorer hanya menegakkan
  konsistensi bentuknya (kelas tidak tumpang tindih, pasangan
  asiklik, dan sebagainya) dan bahwa supresi tidak pernah membuang
  prediksi yang cocok ke gold.
- **Span inklusif adalah konvensi scorer ini.** Ground truth yang
  dicatat sebagai rentang setengah-terbuka `[awal, akhir)` harus
  dikonversi pemanggil sebelum dinilai; scorer tidak bisa mendeteksi
  konvensi yang salah, dan IoU-nya akan bergeser diam-diam.
- **Skor ini belum divalidasi terhadap penilaian manusia** atas
  atribusi judge yang nyata. Self-test membuktikan aritmetika dan
  assignment-nya (Hungarian = brute-force untuk n kecil, graft 2–4
  cacat + distractor, equivalence, multi-label, supresi
  pasca-matching P1–P4, N1 reward TP + N2 induk sadar-secondary +
  N3 gate IoU ke gold (masing-masing atas semua permutasi inputnya),
  A seri komposisi/renaming label sampah + bobot global langka vs
  sering, B assignment supresi bersama mengalahkan greedy
  (renaming id induk/specificity, semua permutasi), EGM4 seri
  DATA vs CODE+[TEST] tanpa id/renaming + anggaran DP nyata,
  parent-pointer vs brute-force, pangkas dominasi, lokal berbatas
  kerja 200×200, EGM5 seri supresi 2 TP + 1 FP vs 1 TP + 2 FP
  (tanpa id + renaming id, konsisten DP/lokal/pangkas) +
  anggaran global antar komponen + mask bit-length/batas label
  + Hungarian rectangular vs brute-force, EGM6 saturasi kredit
  50 vs 40 (24 permutasi blok + 30 shuffle) + semua 720
  permutasi kasus kecil + shuffle 50× kasus besar multi-bundle
  skor identik + dedup eksak kapasitas unit + DAG precedence
  Tarjan/dmax=2/ancestor tuple terurut/audit deterministik/cap closure
  hub+rantai, EGM7 komposisi manfaat seri 1/5 (24 permutasi
  tanpa id + id eksplisit adversarial) + saturasi pool
  2 bundle × 1000 prediksi tanpa bundle_id (permutasi bundle +
  balik prediksi) + id campuran eksplisit/otomatis dua urutan
  + digit seri leksikografik/sub-mikro eksak + cap Hungarian
  padat 800×800/komponen diagonal 800 + ukuran kelas eksak +
  crash fail-closed (int raksasa, nesting 100 ribu, lone
  surrogate), seri blocker eksplisit, closure transitif
  precedence_pairs, label_exact
  non-komposit + blocker beda, IoU Fraction span raksasa, skala
  biaya, primary tertukar, IoU tepat di batas), bukan bahwa metriknya
  mengukur kualitas atribusi yang sebenarnya.
- Assignment supresi bersama eksak hanya sampai pool anggaran
  kerja nyata DP **global seluruh input** (transisi keadaan ×
  opsi + kerja slot/mask bit-length + keadaan kumulatif; semua
  komponen/bundle berbagi pool yang sama, komponen diproses
  urutan kanonis); di atasnya pencarian lokal berbatas pool
  global yang sama bisa berhenti di optimum lokal (atau
  kehabisan anggaran evaluasi, lalu pilihan struktural terbaik
  per item) yang bukan optimum bersama. Bundle graft 2–4 cacat
  jauh di bawah anggaran itu, tetapi input adversarial dengan
  banyak prediksi ter-suppress yang berbagi slot — atau sangat
  banyak bundle/komponen menengah — bisa melampauinya, dan
  bundle yang diproses belakangan (urutan proses kanonis tanda
  struktural + relasi internal + isi bundle, bukan urutan
  input — saturasi pool tidak membalik skor mengikuti
  permutasi bundle) mendapat sisa pool yang lebih kecil.
  Kredit seri konsekuensi supresi adalah potensi penyerapan
  (prediksi yang dihitung bisa saja cocok ke gold lain pada
  assignment akhir) dan hanya dihitung untuk pasangan tepi
  kandidat matching (EGM16-B1: manfaat seluruh induk x gold
  yang tidak dipakai matching — 660 SPEC + 340 GEN identik,
  precedence GEN->SPECi, 660 ribu entri + dict gate penuh
  dari input 0,17 MB = 11,97 detik/RSS 576 MB — tidak lagi
  dibangun; gate berkas+IoU dihitung on-the-fly per entri
  terserap pada gold tepinya); bila estimasi manfaat tepinya
  (faktor puluhan per entri: 24 + 8/entri terserap +
  4/label calon TP) melampaui sisa pool kredit global atau
  cap 65536 entri ia dihitung tanpa gate gold (komposisi
  TP/sampah dari calon secondary apa adanya), dan bila kerja
  dasar grupnya sendiri melampaui sisa pool kredit +
  manfaat + komposisinya nol untuk bundle itu, seri diputus
  kunci isi label — permutasi tetap tidak membalik skor,
  tetapi renaming label bisa, pada bundle yang pool-nya
  habis dan strukturalnya seri persis. Ia hanya memutus seri
  di bawah epsilon blocker, bukan mengklaim optimum
  matching+supresi bersama.
- **Scope cap/pool jujur (EGM8 + EGM9 + EGM10 + EGM11).** Semua pool kerja
  adalah global seluruh input dan tidak di-reset per
  bundle/komponen: matching Hungarian 20 juta satuan,
  konstruksi tepi/opsi 4 juta, relasi internal tanda bundle
  600 ribu (alokasi urutan (digest isi, `bundle_id`); di
  atas pool relasi terdegradasi penanda ukuran dan
  degradasi itu menghabiskan sisa pool relasi, bundle
  berikutnya langsung penanda tanpa konstruksi — alokasi
  itu membuat permutasi bundle tidak mengubah bundle mana
  yang terdegradasi, termasuk bundle ber-isi persis sama
  ber-`bundle_id` eksplisit beda yang dulu seri digest
  sehingga skor per-`bundle_id` berbalik permutasi saat
  pool relasi+kredit jenuh — EGM12-B1), kredit seri 2 juta
  (manfaat hanya tepi kandidat matching, faktor puluhan per
  entri + cap 65536 entri; di atas pool/cap tanpa gate gold,
  kandidat dasar di atas pool nol — EGM16-B1), konstruksi
  opsi supresi terkalibrasi 12/opsi + 6/label secondary +
  sort opsi per item + agregat Fraction per tanda induk/gold
  + cap memori opsi 262.144 unit per bundle pra-konstruksi
  (EGM17), DP transisi/slot/keadaan,
  lokal 3 juta,
  pangkas berpasangan 200 ribu; ditambah cap linear total
  cacat 100 ribu, total label 1 juta, total karakter string
  8 juta, berkas 64 MiB, closure precedence 65536. Kerja yang
  dulu bocor di luar pool mana pun — loop secondary kredit
  (46,5 detik kelas 400, ~290 detik cap 1000), konstruksi
  opsi/pangkas/tabel supresi (14,6 detik 200+200 GEN63, ~91
  detik cap 500), irisan label matriks biaya (25 detik
  1000×1000 disjoint, ~21 menit 50 bundle), cap Hungarian
  per bundle (250 bundle 200×200 ~270 detik), konstruksi
  daftar kandidat relasi/kredit sebelum cek estimasi pool
  (EGM9: precedence [A{i}, B] 500 A{i} + 500 B per bundle
  250.500 tuple/bundle, 99 bundle 8,4 detik pool relasi
  utuh; pola sama kredit seri 5,9 detik), irisan label
  matching/relasi dibebankan rata-rata label yang ditarik
  turun filler 1-label (EGM10-B1: 34 bundle 80×80 ber-64
  label + 920 filler diterima 23,3 detik) — kini diestimasi
  dari agregat hitungan sebelum daftar kandidat dibangun
  dan ditolak fail-closed atau
  terdegradasi deterministik sesudah kerja sebanding pool +
  fase linear ber-cap, orde detik di VM ini (terukur: B1
  ditolak ~0,5 detik, B2 ~0,1 detik, B3 1000×1000 disjoint
  dinilai ~1,1 detik, B4 ditolak ~6 detik sesudah dua
  matching padat sah menghabiskan pool). Itu bukan janji
  di bawah sepuluh detik untuk semua input sah terburuk:
  input yang menjenuhkan cap label 1 juta sekaligus beberapa
  pool bisa belasan detik di VM ini; yang dijanjikan hanya
  tidak ada lagi kerja superlinear tak terbebankan yang
  tumbuh mengikuti jumlah bundle/komponen/label di luar
  pool/cap di atas. Input padat sah di atas pool (matching
  padat > ~271×271 total setara, opsi supresi kandidat ×
  (1 + secondary) di atas cap memori 262.144 unit per bundle,
  tepi kandidat sangat banyak) ditolak exit 2 dan harus
  dipecah bundle-nya — itu harga fail-closed-nya, dinyatakan
  apa adanya.
- **Output CLI compact ber-cap (EGM10-M1).** Laporan dicetak
  JSON compact satu baris (`separators` rapat, tanpa
  indent — `indent=2` dulu mengamplifikasi laporan padat
  label menjadi 204 MB / RSS ~2 GB; pada probe sintetis
  2000 cacat × 64 label compact 3,2× lebih kecil dari
  indent). Di atas cap 64 juta karakter (cap tetap)
  ditolak fail-closed exit 2 tanpa JSON parsial (pecah
  bundle-nya). Encode dipilih dari estimasi total laporan
  pra-scoring (batas atas serialisasi: label kanonis +
  `per_code` + `parameters` + string mentah berbobot
  repetisi + `kept_id` terpanjang × jumlah prediksi +
  overhead struktural): estimasi ≤ cap memakai encode C
  **sekali jalan** (`json.dumps`, EGM14-M1; stringnya
  terbukti ≤ cap), estimasi di atas cap memakai encode
  streaming satu lintasan ber-cap yang berhenti begitu
  cap terlampaui tanpa membangun string utuh dan tanpa
  menulis apa pun (EGM15) — `iterencode` dua lintasan
  lama (hitung + tulis chunk demi chunk) atas laporan
  48 juta karakter terukur 14,9 detik/RSS 390 MB, dan
  `dumps` tanpa syarat atas amplifikasi wakil kanonis
  membangun string ~470 MB sebelum ditolak (di bawah).
  Laporan sah di bawah cap yang estimasinya berlebih
  tetap tercetak persis sama lewat jalur streaming.
- **Estimasi per_code pra-scoring + pesan error terpotong
  (EGM11-B1/B2).** Cap keluaran lama baru ketahuan sesudah
  dict laporan dibangun: 15625 prediksi ber-63 secondary
  distinct (label 1 juta) membangun ~1 juta entri
  `per_code` selama 12,6 detik/RSS 658 MB lalu exit 2.
  Kini estimasi ukuran entri `per_code` (code kanonis
  distinct × overhead JSON 104 karakter + panjang code
  ter-escape) dihitung di pra-pindai dan ditolak
  fail-closed di atas 32 juta karakter (separuh cap
  keluaran) **sebelum** validasi bundle/scoring/
  `per_code_out` dibangun, dengan gerbang eksak yang sama
  sebelum `per_code_out` dibangun; bentuk pemecah di atas
  kini ditolak ~0,2 detik. Code distinct yang akhirnya
  tidak masuk `per_code` (primary generik ter-suppress)
  ikut terhitung — ini cap distinct/estimasi fail-closed,
  bukan ukuran laporan eksak. Pesan error juga tidak lagi
  melewati cap itu: kunci asing/duplikat/span/nilai
  raksasa dulu dicetak utuh ke stderr (4 juta kunci asing
  = 46,9 MB/10,6 detik termasuk sort-nya; satu kunci
  60 juta karakter = 60 MB) — kini semua pesan hanya
  memuat jumlah + contoh terpotong ≤80 karakter (kunci
  asing dihitung tanpa sort), berukuran ratusan karakter
  berapa pun besar inputnya.
- **Estimasi label wakil kanonis pra-scoring (EGM15).**
  Estimasi `per_code` distinct tidak melihat repetisi
  wakil kelas ekuivalensi per cacat: 9 kelas wakil
  512 karakter beranggota pendek `Z0..Z8` × 100 bundle ×
  1000 prediksi ber-secondary `Z0..Z8` lolos semua cap
  input (anggota pendek, 9 code distinct, label 1 juta)
  tetapi laporan menggemakan wakil 512 di `labels` tiap
  cacat — string serialisasi ~470 MB, RSS 613 MB, 8,2
  detik, baru ditolak cap keluaran sesudah scoring +
  `dumps`. Kini pra-pindai yang sama menghitung panjang
  wakil kanonis ter-escape per kemunculan label
  **distinct per cacat** (persis himpunan `labels`
  unmatched dan batas atas `matched_labels` irisan,
  termasuk secondary gabungan cacat ter-suppress;
  secondary sekelas menyatu ke satu wakil, tidak
  dihitung per anggota) dan menolak fail-closed di atas
  cap keluaran 64 juta karakter **sebelum** validasi
  bundle/scoring — bentuk pemecah di atas kini ditolak
  ~0,8 detik termasuk parse input 13,7 MB. Estimasi
  menghitung kedua sisi gold+predicted dan label cocok
  di kedua sisinya, jadi laporan yang sebenarnya di
  bawah cap bisa ikut tertolak: harga fail-closed
  estimasi, dinyatakan apa adanya. Amplifikasi
  serialisasi lain yang tidak ditolak estimasi ini
  (wakil terulang di `parameters`
  specificity/pasangan, `kept_id` panjang terulang di
  `deduped_predicted`) dibatasi encode streaming
  ber-cap di atas: berhenti di cap, memori serialisasi
  terbatas cap + satu chunk, stdout tetap kosong.
- **Berkas khusus + jumlah Fraction terurut + tulis laporan
  (EGM12-B2/M1/M2).** Cap berkas 64 MiB ditegakkan pada
  baca biner terbatas (total paling banyak cap + 1 byte),
  bukan `st_size`: symlink ke `/dev/zero` (st_size 0) dulu
  dibaca tanpa batas sampai `MemoryError` exit 1 dan FIFO
  tanpa penulis menggantung — kini keduanya exit 2 cepat
  (`os.open` `O_NONBLOCK`; FIFO yang penulisnya sudah
  membuka tetap dibaca sampai EOF, penulis yang baru
  datang belakangan tidak ditunggu, dan penulis yang
  membuka lalu diam/menetes tanpa EOF ber-timeout baca
  total 30 detik EGM15 — `select` tanpa timeout dulu
  menggantung selamanya). Jumlah `Fraction`
  yang diskalakan ulang ke grid 10²⁴ bergantung urutan
  penjumlahan, jadi secondary/irisan label/slot diiterasi
  **terurut** — dulu secondary tanda kredit `frozenset`
  membuat manfaat kredit berbeda antar proses mengikuti
  `PYTHONHASHSEED`. `OSError` saat menulis laporan
  (`BrokenPipeError` pipa tertutup, `ENOSPC` `/dev/full`,
  termasuk yang baru gagal di flush shutdown) menjadi
  exit 2 + pesan stderr kecil (fd yang gagal disenyapkan
  ke `/dev/null` agar flush shutdown tidak mengubahnya
  jadi exit 120), bukan traceback exit 1/120; JSON parsial
  yang sudah terlanjur tertulis sebelum kegagalan di
  tengah streaming tidak bisa ditarik kembali.
- **Encoding keluaran + amplifikasi parse + ancestors
  terurut (EGM13-B1/B2/M1).** Laporan JSON kini
  `ensure_ascii=True` (murni ASCII `\uXXXX`): label
  non-ASCII di stdout ber-encoding ascii
  (`PYTHONIOENCODING=ascii`) dulu `UnicodeEncodeError` di
  tengah streaming sesudah JSON parsial tertulis +
  traceback exit 1, dan ringkasan self-test ber-em dash
  ikut meledak; kini laporan utuh exit 0, print
  ringkasan/error dicek encoding-nya sebelum menulis
  (tidak muat -> `backslashreplace` utuh, tanpa parsial),
  dan `UnicodeEncodeError` tulis apa pun exit 2. Cap byte
  input saja tidak membatasi amplifikasi parse: 10 juta
  `[]` (30 MB) dulu membangun 10 juta list kosong (RSS
  814 MB) sebelum cap bundle menolak — kini token
  struktural JSON (`{` `[` `,` di luar string) ber-cap
  2,2 juta pada pra-pindai byte **sebelum** `json.loads`
  (di atas kebutuhan sah maksimum terhitung ~1,97 juta
  token: 2048 bundle + 100 ribu cacat + 1 juta label +
  kelas/specificity/pasangan maksimum sekaligus),
  ditolak exit 2 dengan memori terbatas cap token;
  kurung/koma di dalam string tidak dihitung (kutip
  ter-escape tidak menutup string). Cap token itu saja
  tidak membatasi objek k:v: objek 2,2 juta entri
  (koma+kurung pas di bawah cap) dulu ter-parse jadi dict
  raksasa RSS 729 MB sebelum kunci asing ditolak — kini
  kolon di luar string (entri objek) ber-cap tersendiri
  722.544 pada pra-pindai yang sama (EGM14-B1),
  terkalibrasi kebutuhan sah maksimum persis (100 ribu
  cacat × 7 kunci + 2048 bundle × 3 kunci + specificity
  16384 + kunci tingkat atas; sah maksimum 722.535 kolon
  tetap lolos), di atasnya ditolak exit 2 sebelum parse
  dengan memori terbatas. Pra-pindai persisnya juga
  tidak lagi loop Python per byte atas run backslash
  sebelum kutip (EGM15 minor: run 20 juta backslash
  dulu 1,7 detik, kini ~0,1 detik jendela `rstrip` C
  membesar; segmen luar string pendek dihitung
  langsung tanpa empat `bytes.count`). Ancestors precedence
  kini tuple terurut dan iterasi ancestor kredit/turunan
  supresi/slot frozenset diurutkan — urutan kandidat
  terserap tidak lagi mengikuti `PYTHONHASHSEED`,
  sehingga jumlah `Fraction` manfaat antar entri
  terserap (skala ulang grid 10²⁴) bebas hashseed.
- Scorer bukan gerbang: exit 0 berarti berhasil dinilai, seberapa pun
  buruk metriknya. Exit 2 khusus input rusak (fail-closed: JSON
  rusak atau bersarang terlalu dalam (nesting 100 ribu),
  kunci JSON duplikat di level mana pun, kunci tak dikenal,
  tipe salah, span terbalik, id eksplisit duplikat, kelas
  ekuivalensi tumpang tindih, pasangan precedence bertentangan,
  flag CLI duplikat (`--alpha`/`--iou-threshold` dua kali),
  alpha/ambang/specificity di luar rentang **termasuk int
  raksasa** (specificity maks 10¹⁵; dulu `OverflowError` exit
  1), **lone surrogate** di string mana pun (dulu
  `UnicodeEncodeError` saat print exit 1), kerja matching/
  konstruksi di atas pool, laporan compact di atas cap
  keluaran, estimasi per_code + label kanonis di atas cap
  pra-scoring, token struktural + entri objek JSON di
  atas cap pra-pindai byte, timeout baca FIFO, berkas
  hilang — EGM7-B4/EGM10/EGM11/EGM13/EGM14/EGM15; pesan errornya
  sendiri terpotong jumlah+panjang, EGM11-B2). Keputusan
  lulus/gagal atas metrik adalah milik pemanggil.

## Format input

Lihat docstring `scripts/attribution_score.py` untuk skema lengkap
dan contoh. Bentuk ringkas: objek dengan `bundles` (tiap bundle
`gold` + `predicted`), atau satu bundle langsung sebagai
`gold` + `predicted` tingkat atas; kunci global opsional
`equivalence_classes`, `specificity` **atau** `precedence`,
`precedence_pairs` (pasangan eksplisit `[generik, spesifik]`, ditutup
transitif sampai kedalaman dmax=2, maks 8192 pasangan / 65536
pasangan closure), `alpha`,
`iou_threshold`. Tiap cacat: `criterion`/`primary`, `secondary`
opsional (primary + secondary ≤ 64 label, total label
seluruh input ≤ 1 juta, string ≤ 512 karakter), `file`,
`span` (akhir ≤ 128 bit), `blocker` opsional (default true),
`id` opsional. Id/`bundle_id` otomatis **menghindari
tabrakan id eksplisit** dan melekat pada isi yang sama bebas
permutasi (urutan digest isi kanonis, bukan leksikografis
isi): campuran id eksplisit `pred-2`/`bundle-2` + tanpa id
diterima di urutan mana pun (dulu diterima/ditolak bergantian
mengikuti urutan — EGM7-B3). Digest isi bundle untuk
`bundle_id` otomatis memuat id cacat sebagai pemutus seri
isi (EGM11 minor: bundle ber-isi persis sama ber-id cacat
eksplisit beda dulu seri digest sehingga pasangan
`bundle_id`/id cacat berbalik mengikuti permutasi bundle).
