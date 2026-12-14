#!/usr/bin/env python3
"""Skor atribusi multi-defect: prediksi vs ground truth (antrean batch67).

Menilai apakah judge/pemeriksa menunjuk cacat yang BENAR — kriteria,
berkas, dan lokasi — bukan sekadar verdict yang benar. Satu bundle bisa
memuat banyak cacat (graft 2-4 cacat + distractor adalah kasus uji
utamanya); pencocokan prediksi <-> ground truth adalah assignment
bipartite minimum-cost yang diselesaikan dengan algoritme Hungarian
rectangular asli O(min(n,m)^2 * max(n,m)) (potensial, bukan greedy,
bukan brute-force — brute-force hanya dipakai di --self-test untuk
n kecil sebagai oracle; matriks TIDAK di-pad ke persegi, jadi
1000 prediksi x 1 gold tidak menjadi kubik 1000^3).

Syarat sepasang (prediksi, gold) BOLEH dicocokkan (semua wajib):
  1. berkas sama persis (string `file` identik);
  2. IoU span >= ambang (default 0,5). Span = [awal, akhir] INKLUSIF
     dalam satuan yang konsisten (nomor baris atau offset); panjang =
     akhir-awal+1. IoU dihitung eksak sebagai Fraction dan ambang
     dibandingkan sebagai Fraction desimalnya, jadi span raksasa
     yang IoU float-nya membulat ke ambang (mis. tepat di bawah 0,5
     terbaca 0,5) tidak lolos palsu;
  3. kriteria cocok: ada label prediksi yang ekuivalen dengan label
     gold. Label = primary (`criterion`/`primary`) + `secondary`
     (multi-label). Ekuivalensi dari `equivalence_classes` yang
     diberikan pemanggil — tanpa kelas, hanya label identik yang cocok.

Biaya pasangan yang layak (lebih kecil = lebih baik; bisa negatif):
  biaya_label + alpha * (1 - IoU) - epsilon_blocker
  biaya_label = tingkat_primary
                - jumlah reward TP atas label kanonis irisan
  reward TP code c = 0,4 / (P_c + G_c)
  tingkat_primary = 0    primary prediksi ekuivalen primary gold
                    0,25 primary salah satu sisi ekuivalen secondary
                         sisi lain
                    0,5  hanya secondary-secondary yang ekuivalen
P_c/G_c adalah total kemunculan label kanonis c di SEMUA prediksi/
gold SEMUA bundle (akuntansi global, dihitung sebelum matching).
Ini menggantikan penalti symmetric-difference ronde 3 yang buta
komposisi: prediksi kurang-secondary (FN) seri dengan prediksi
lengkap+secondary sampah (FP) pada |XOR| yang sama, dan pemenang
serinya bisa berbalik hanya karena nama label sampahnya — skor ikut
berubah. Akuntansi globalnya: label sampah terhitung FP entah
prediksinya cocok atau tak cocok (kecuali ter-suppress), sedangkan
label gold yang hanya dibawa prediksi lengkap menjadi TP bila
prediksi itu yang cocok dan FP+FN bila ia yang kalah; yang
membedakan pilihan adalah TP yang diraih, bukan jumlah XOR.
Bobot 1/(P_c+G_c) adalah marginal macro-F1 code c (F1_c =
2*TP_c/(P_c+G_c) pada akuntansi mentah tanpa supresi), diskalakan
agar TP code langka (P_c+G_c=2) bernilai 0,2 = dua kesalahan label
(FP+FN yang dihindari) x 0,1; TP code yang sering muncul bernilai
lebih kecil bagi macro-F1. Prediksi bersih vs ber-sampah dengan
irisan TP yang sama memang seri secara akuntansi (per-code-nya
identik: sampah FP di kedua pilihan) — seri itu diputus fitur
struktural invarian renaming/id, BUKAN nama label sampah dan bukan
id otomatis posisional: (i) kredit epsilon konsekuensi supresi —
prediksi yang bila cocok bisa menyerap prediksi lain yang tak cocok
(relasi ekuivalensi/precedence_pairs + IoU ke induk dan gold induk;
manfaat akuntansinya FP primary yang hilang, secondary yang menjadi
TP/terduplikasi, dan false blocker yang terhindari) didahulukan,
karena pilihan pemenang seri menentukan apakah yang kalah terserap
atau menjadi false blocker (EGM4: DATA vs CODE+[TEST] seri biaya,
false_blockers berbalik mengikuti urutan input tanpa id); (ii)
epsilon jumlah label (prediksi/gold berlabel lebih sedikit lebih
bersih pada seri akuntansi); digit seri manfaat + komposisi
(lihat di bawah); baru isi label sebagai pemutus bebas-urutan
terakhir. Kunci urutan kanonis prediksi+gold adalah tanda
struktural lalu isi label (id hanya sesudah isi identik), jadi
mengganti nama label sampah tidak mengubah pemenang maupun
skor selama manfaat/komposisi/struktural membedakannya, dan
permutasi input tidak mengubah hasil.
epsilon_blocker = 1e-9 per
sisi blocker (prediksi blocker dan/atau gold blocker): keputusan
eksplisit seri blocker — pada biaya yang seri (selisih < 1e-9
dianggap seri), prediksi blocker yang dicocokkan (yang tak cocok
adalah non-blocker, bukan false blocker) dan gold blocker yang
dicocokkan (yang terlewat adalah non-blocker). Blocker bukan
dimensi biaya selain epsilon seri ini.
Assignment memaksimalkan JUMLAH pasangan layak lebih dulu, baru
meminimalkan total biaya (tepi tak-layak diberi biaya BIG yang lebih
besar dari total biaya layak maksimum yang mungkin, jadi minimisasi
total otomatis meminimalkan jumlah tepi BIG). Ambang IoU 0,5 dan alpha
(default 1,0) adalah HEURISTIK antrean batch67 — bukan standar, belum
terkalibrasi; lihat references/attribution-score.md. Biaya diskalakan
ke int dengan faktor 10^12 untuk Hungarian eksak: selisih biaya di
bawah 10^-12 satuan biaya bisa seri (kualifikasi skala — alpha yang
sangat kecil membuat selisih lokasi di bawah resolusi itu tak
terbedakan).

Tidak ada dedup BUTA sebelum pencocokan, tetapi ada sort kanonis
+ dedup temuan EKSAK sebelum scoring (EGM6): prediksi/gold
diurutkan tanda tangan struktural (tanpa id/nama label) dan
temuan yang identik persis (berkas, span, blocker, primary,
secondary) berbagi SATU slot matching — kapasitas unit per
temuan ground-truth dan per prediksi dalam assignment bipartite
Hungarian, jadi duplikat eksak tidak menjadi dua TP dan satu
prediksi tidak mencocokkan dua gold. Duplikat non-wakil tetap
dinilai penuh sesudah matching (ter-suppress, atau FP/FN).
Matching tetap sadar-gold untuk cacat yang berbeda: dua
prediksi berbeda yang masing-masing cocok ke gold berbeda tidak
pernah dibuang, dan pemenang atas satu gold dipilih biaya
label+lokasi, bukan precedence yang membuang kecocokan lokasi
persis. Bobot pasangan cocok persis (exact) = 1,0; kontribusi
supresi didiskon 0,5 < 1 (manfaat seri + nilai slot), jadi
laporan terserap tidak pernah bernilai setara temuan exact.
Seri biaya terkuantisasi — termasuk seri akibat SATURASI kredit
epsilon supresi B/(B+0,01) yang selisih manfaat besarnya jatuh
di bawah skala int/float (EGM6: 50 vs 40 laporan terserap
berbalik mengikuti permutasi) — diputus digit seri leksikografik
di bawah biaya Hungarian: total manfaat supresi EKSAK (Fraction
ter-diskon, diskalakan KPK penyebutnya — manfaat sub-mikro pun
eksak), lalu KOMPOSISI manfaat (false blocker terserap, jumlah
terserap, TP secondary, -sampah secondary, duplikat secondary;
EGM7 B1: manfaat seri 1/5 ber-komposisi beda dulu membalik
false_blockers 1 vs 2 mengikuti permutasi tanpa id), lalu
peringkat kunci pasangan (tanda struktural + isi label). Basis
tiap digit melebihi total penalti maksimum digit itu atas semua
pasangan, jadi urutannya leksikografik antar pasangan, bukan
hanya per pasangan (EGM7 M1). Bukan urutan input/id posisional.
Urutan proses bundle juga kanonis (tanda struktural penuh +
multiset relasi internal bundle + digest isi bundle sebagai
pemutus bebas-urutan terakhir; multiset fitur/reward/isi
masuk tanda sebagai digest berukuran tetap agar perbandingan
sort tidak sebanding faktor label/relasi — urutan digest
bukan urutan leksikografis isinya, tabrakan digest diabaikan)
agar saturasi pool anggaran global tidak bergantung urutan
input bundle tanpa bundle_id sekalipun (EGM7 B2); alokasi
pool relasi + urutan proses memutus seri digest isi dengan
bundle_id (EGM12 B1: bundle identik ber-bundle_id eksplisit
beda dulu kebagian relasi/kredit mengikuti urutan input dan
skor per-bundle_id berbalik permutasi saat pool jenuh);
laporan tetap urutan input. Tepi kandidat matching dibangun sparse
lewat indeks label/berkas (cek IoU integer sebelum irisan
label; matriks biaya/manfaat/komposisi/peringkat padat tidak
pernah dibangun — EGM8 B3), dikecilkan ke komponen konflik;
kerja Hungarian total komponen dibebankan pool matching
GLOBAL seluruh input 20 juta satuan (bukan cap segar per
bundle — EGM8 B4: 250 bundle 200x200 padat dulu ~270 detik),
di atas sisa pool ditolak fail-closed (matriks layak padat
800x800, EGM7 M2). Sesudah matching, prediksi TAK cocok boleh
di-suppress (dilaporkan `deduped_predicted`, bukan false positive)
hanya bila ia label pesaing atas cacat yang sama dengan prediksi yang
COCOK: berkas sama, IoU span >= ambang terhadap prediksi cocok itu
DAN terhadap gold induknya (N3 — tanpa syarat gold, span bisa
bergeser berantai: IoU >= ambang ke prediksi cocok yang sendiri
bergeser dari gold, tetapi hanya 0,25 ke gold-nya; itu cacat lain,
bukan duplikat), primary berbeda, DAN salah satu dari:
  (a) primary-nya ekuivalen dengan primary prediksi cocok; atau
  (b) pasangan eksplisit `precedence_pairs` [generik, spesifik]
      menyatakan primary-nya generik dari primary prediksi cocok.
      Relasi pasangan ini ditutup transitif HANYA sampai
      kedalaman dmax=2 (EGM6): [A,B] + [B,C] berarti A generik
      dari C dan boleh ter-suppress langsung oleh induk C yang
      cocok, tetapi rantai 3 langkah tidak mengimplikasikan
      supresi (pemanggil mendaftarkan pasangan langsungnya bila
      menginginkannya). Closure penuh tanpa cap kuadratik
      (rantai/hub pasangan), jadi pasangan/closure/kerja
      konstruksi ancestor ber-cap fail-closed, asiklik
      dibuktikan Tarjan SCC, ancestor di-precompute untuk
      tuple terurut (iterasi bebas hashseed), dan audit
      subsumption sampel deterministik
      memverifikasi invariant kedalaman <= dmax. Tetap wajib
      lolos syarat IoU ke induk + gold induk; supresi TIDAK
      transitif lewat prediksi ter-suppress lain.
Bila beberapa induk cocok memenuhi syarat, assignment SEMUA
prediksi ter-suppress ke induknya dipilih BERSAMA (joint), bukan
greedy sekuensial per prediksi: pilihan induk prediksi pertama bisa
menghabiskan slot label yang dibutuhkan prediksi kedua (label yang
sudah tergabung tidak memberi TP kedua), sehingga optimum bersama
terlewat walau tiap langkah greedy tampak terbaik saat itu. Tujuan
bersamanya adalah nilai slot label tergabung: slot (induk, label
secondary baru yang belum ada di label induk sendiri) bernilai
reward TP 0,4/(P_c+G_c) bila labelnya milik gold induk, dan penalti
FP 0,2/(P_c+G_c) bila bukan; slot yang diaktifkan beberapa prediksi
ter-suppress ke induk yang sama dihitung SEKALI (gabungan himpunan).
Seri nilai diputus jumlah IoU ke gold induk, jumlah IoU ke induk,
jumlah specificity induk (ditransformasi s/(1+s)), lalu tie-break
STRUKTURAL jumlah slot TP teraktifkan terbanyak dan slot FP
teraktifkan tersedikit, baru tuple id induk terkecil menurut
urutan kanonis ter-suppress. Tie-break TP/FP wajib mendahului
kept_id: nilai slot berbobot bisa seri persis antara assignment
2 TP + 1 FP dan 1 TP + 2 FP (penyebut kemunculan code berbeda),
dan kept_id — apalagi id otomatis posisional untuk induk tanpa
id — membalik pilihan mengikuti permutasi input, skor per-code/
micro ikut berbalik (EGM5). Urutan yang sama dipakai DP eksak,
pencarian lokal, dan pemangkasan dominasi (opsi terdominasi tidak
pernah lebih baik TP/FP-nya di konteks mana pun). Assignment
bersama ini diselesaikan eksak per komponen konflik (prediksi
ter-suppress yang berbagi slot) dengan DP atas himpunan slot
teraktifkan, selama anggaran kerja NYATA DP tidak terlampaui:
perkiraan transisi = keadaan per lapisan x jumlah opsi item itu
(bukan hanya keadaan x item — opsi per item dan penyalinan tuple
pilihan adalah kerja dominan yang dulu tidak terhitung: n=25
beropsi 16 lolos anggaran lama tetapi berjalan puluhan detik),
ditambah kerja slot per transisi, kerja mask sebesar bit-length
mask slot (operasi int raksasa per transisi tidak gratis —
mask kuadratik bila slot sangat banyak), pengurutan peringkat
keadaan, dan keadaan kumulatif untuk parent-pointer DP.
Anggaran itu GLOBAL untuk seluruh input (semua komponen semua
bundle berbagi satu pool DP/lokal/pangkas/kredit seri/
matching/konstruksi/relasi), bukan di-reset per komponen/
bundle — banyak komponen menengah tidak lagi masing-masing
menghabiskan anggaran penuh. Kerja konstruksi yang dulu
bocor di luar pool mana pun kini diestimasi sebelum dibangun
dan dibebankan pool konstruksi global 4 juta satuan
(enumerasi tepi kandidat matching + tepi/irisan tanda tangan
label per unit, konstruksi opsi supresi + pangkas slot +
komponen + tabel lokal — EGM8 B2/B3, estimasi opsi
terkalibrasi 12/opsi + 6/label secondary + sort opsi per
item EGM17 (faktor label EGM16 sebesar 2 melewatkan hash
slot + komponen + tabel per label: 28 ribu opsi ber-63
secondary dari input ~0,1 MB berjalan ~6-8 detik/RSS
~204-216 MB) dan cap memori opsi per bundle
Sigma kandidat x (1 + secondary) <= 262144 unit dicek
sebelum opsi dibangun (210 ribu opsi ber-1 secondary dulu
RSS ~342 MB); TP/FP/nilai slot opsi diagregat per
(item, label secondary yang terserap induk, label TP
gold) sehingga loop Fraction per opsi x label hilang —
di atas cap/sisa pool ditolak fail-closed), loop
kredit supresi hanya menghitung manfaat pasangan tepi
kandidat matching (bukan seluruh induk x gold — EGM16 B1:
660 ribu entri tak terpakai 11,97 detik/RSS 576 MB) dengan
gate on-the-fly tanpa dict gate penuh, dibebankan faktor
puluhan per entri + cap entri ke pool kredit (di atas pool/
cap degradasi tanpa gate gold, kandidat dasar di atas pool
kredit nol), dan relasi internal
tanda bundle dibebankan pool relasi global 600 ribu satuan
dengan alokasi urutan (digest isi, bundle_id) (di atas pool
penanda
ukuran; estimasi pasangan kandidat relasi/kredit dari
agregat hitungan SEBELUM daftar kandidat dibangun dan
degradasi relasi menghabiskan sisa poolnya — EGM9 B1/M1,
konstruksi kandidat dulu bocor berulang per bundle dengan
pool utuh). Irisan label matching + relasi internal
dibebankan per pasangan tanda tangan AKTUAL sebesar
3 x min(jumlah label kedua sisi) SEBELUM irisan/jumlah
Fraction/digest-nya dibangun — bukan rata-rata label
bundle (EGM10 B1: filler 1-label menarik rata-rata turun
sehingga 34 bundle 80x80 ber-64 label + 920 filler lolos
pool konstruksi padahal kerja Fraction irisan 63 label
per pasangan berjalan 23,3 detik; rata-rata tidak dipakai
lagi di kedua jalur itu, dan di atas sisa pool relasi
degradasinya penanda ukuran + pool habis). Label per
cacat dibatasi (primary + secondary
<= 64), total kemunculan label seluruh input <= 1 juta,
string label/berkas/id <= 512 karakter, dan total karakter
string cacat <= 8 juta, agar fase linear per label/karakter
tidak meledak dari cap per cacat x total cacat. Opsi yang
terdominasi di semua konteks (slot positif ekstra / slot negatif
yang dihindari + tie-break tidak lebih buruk) dipangkas sebelum
DP/lokal. Komponen yang melampaui anggaran memakai pencarian
lokal bersama berbatas kerja global yang sama (mulai dari
greedy/pairwise/IoU sejauh anggaran memungkinkan, gerak satu
prediksi sampai optimum lokal atau anggaran habis; anggaran
lokal global habis = pilihan struktural terbaik per item) —
jalur cadangan itu TIDAK dijamin optimum global dan dinyatakan
apa adanya di references/attribution-score.md.
Registrasi `specificity`/`precedence` saja TIDAK memicu supresi —
peringkat specificity bukan relasi generik->spesifik atas sepasang
kode (dua cacat berbeda ber-span sama yang kodenya sama-sama
terdaftar specificity adalah dua cacat, bukan satu). Arah (b)
asimetris dengan sengaja: generik yang kalah dari spesifik yang cocok
terserap (spesifik benar mengimplikasikan generik), tetapi spesifik
tak cocok di samping generik yang cocok tetap false positive
(generik benar tidak mengimplikasikan spesifik). Primary identik yang
tumpang tindih juga TIDAK di-suppress: laporan ganda berkode sama
kena penalti FP. Secondary prediksi ter-suppress digabung ke label
prediksi cocok HANYA untuk akuntansi per-code (penggabungan sesudah
matching — tidak mengubah kelayakan/biaya pasangan, dan TIDAK
pernah membuat label_exact_match benar; lihat di bawah).
Prediksi tak cocok lain selalu false positive, termasuk yang kalah
dari gold yang sama tanpa relasi eksplisit/ekuivalensi.

Metrik per-code (code = label kanonis; wakil kelas ekuivalensi =
anggota terkecil sesudah sort kanonis): atas pasangan cocok, label irisan =
TP, label prediksi-saja = FP, label gold-saja = FN; prediksi tak
cocok = FP semua labelnya, gold tak cocok = FN semua labelnya.
precision/recall/F1 per code + macro-F1 (rata-rata F1 semua code yang
muncul) + micro. Strict bundle exact-match: semua gold ketemu DAN nol
prediksi tak cocok (yang berarti juga nol false blocker; false
blocker = prediksi tak cocok dengan blocker=true, dilaporkan
tersendiri). `label_exact_match` lebih ketat lagi dan TIDAK
komposit: primary kanonis tiap pasangan cocok harus sama, himpunan
label kanonis prediksi cocok itu SENDIRI (tanpa secondary gabungan
dari prediksi ter-suppress) identik dengan gold, DAN nol prediksi
ter-suppress di bundle — secondary yang hanya lengkap lewat
penggabungan supresi tetap dapat kredit TP per-code, tetapi bukan
label-exact, dan laporan generik ekstra yang terserap tetap laporan
ekstra. Primary/secondary yang tertukar juga bukan label-exact walau
himpunannya sama. Keputusan eksplisit: label_exact_match (dan
strict) menilai LABEL saja — ketidakcocokan flag blocker pada
pasangan yang cocok (prediksi non-blocker atas gold blocker atau
sebaliknya) TIDAK merusaknya, dan span yang hanya lolos ambang IoU
bukan span identik juga tidak; blocker hanya dinilai lewat
false_blockers untuk prediksi tak cocok. Prediksi/gold yang
tidak cocok selalu dilaporkan per bundle (unmatched_*), tidak pernah
dibuang diam-diam.

Format input JSON (kunci tak dikenal ditolak — fail-closed):

  {
    "equivalence_classes": [["K-DOC-01", "K-DOC-02"]],
    "specificity": {"K-CODE-01": 10, "K-GEN-01": 1},
    "precedence_pairs": [["K-GEN-01", "K-CODE-01"]],
    "alpha": 1.0,
    "iou_threshold": 0.5,
    "bundles": [
      {"bundle_id": "B1",
       "gold":      [{"id": "g1", "criterion": "K-CODE-01",
                      "secondary": ["K-TEST-03"],
                      "file": "a.py", "span": [10, 20],
                      "blocker": true}],
       "predicted": [{"id": "p1", "primary": "K-CODE-01",
                      "file": "a.py", "span": [11, 19]}]}
    ]
  }

Bentuk satu bundle tanpa "bundles" juga diterima: {"gold": [...],
"predicted": [...], ...kunci global yang sama...}. `precedence`
(daftar code dari paling spesifik) adalah alternatif `specificity`
(keduanya sekaligus ditolak); keduanya hanya peringkat (tie-break
pemilihan induk supresi), bukan pemicu dedup. `precedence_pairs`
adalah daftar pasangan eksplisit [generik, spesifik] — satu-satunya
relasi precedence yang memicu supresi pasca-matching, ditutup
transitif hanya sampai kedalaman dmax=2 (closure [A,B]+[B,C] =>
A generik dari C, rantai 3 langkah tidak; `parameters`
menggemakan pasangan terkanonisasi terurut + depth cap + audit
subsumption); pasangan duplikat/terbalik/siklus (Tarjan
SCC)/ekuivalen ditolak, dan pasangan > 8192 / closure kedalaman
<= 2 > 65536 pasangan / kerja konstruksi ancestor di atas cap
ditolak fail-closed (closure tanpa cap kuadratik). Bundle >
2048, total anggota equivalence_classes > 16384, dan entri
specificity/precedence > 16384 juga ditolak. Ujung pasangan dan kunci
specificity dikanonisasi lewat equivalence_classes (anggota kelas
mewarisi specificity/pasangan wakilnya; specificity yang bertentangan
di dalam satu kelas ditolak). `id`/`bundle_id` opsional: id
otomatis menghindari tabrakan id eksplisit (campuran
"pred-2" eksplisit + tanpa id diterima di urutan mana pun) dan
melekat pada isi yang sama bebas permutasi (urutan digest
isi kanonis, bukan posisional — EGM7 B3/EGM8), `blocker`
default true, `secondary` default [] (primary + secondary
maks 64 label per cacat, total label maks 1 juta, string
maks 512 karakter, span maks 128 bit, specificity maks
1e15).

Penggunaan:
  python3 attribution_score.py score berkas.json [--alpha X]
                                                 [--iou-threshold Y]
  python3 attribution_score.py --self-test

Laporan CLI dicetak JSON COMPACT satu baris (tanpa indent —
EGM10 M1: indent=2 mengamplifikasi laporan padat label
menjadi 204 MB / RSS ~2 GB) dan ber-cap
MAX_OUTPUT_CHARS karakter: di atas cap ditolak fail-closed
exit 2 tanpa JSON parsial (pecah bundle-nya). EGM15:
estimasi laporan pra-scoring menghitung panjang wakil
kanonis ter-escape per kemunculan label distinct per cacat
(9 kelas wakil 512 beranggota pendek Z0..Z8 x 100 bundle x
1000 prediksi dulu membangun string serialisasi ~470 MB /
RSS 613 MB selama 8,2 detik baru ditolak cap keluaran;
estimasi per_code distinct EGM11 hanya melihat 9 code) dan
menolaknya sebelum scoring di atas cap keluaran; encode
laporan lalu dipilih dari estimasi total laporan
pra-scoring — batas atas <= cap memakai encode C sekali
jalan (EGM14 M1), di atasnya encode streaming ber-cap
berhenti begitu cap terlampaui tanpa membangun string utuh
dan tanpa menulis apa pun ke stdout, sehingga amplifikasi
serialisasi lain (parameters/kept_id terulang) juga
terbatas cap + satu chunk. EGM11 B1: estimasi ukuran entri per_code
(code kanonis distinct x overhead JSON + panjang code)
dihitung di pra-pindai dan ditolak fail-closed di atas
32 juta karakter SEBELUM scoring/per_code_out dibangun —
cap keluaran lama baru ketahuan sesudah dict laporan
raksasa dibangun (15625 prediksi ber-63 secondary distinct,
label 1 juta: 12,6 detik/RSS 658 MB lalu exit 2). Pesan
error juga dipotong jumlah+panjangnya (EGM11 B2: kunci
asing/duplikat/span tidak lagi dicetak utuh ke stderr),
jumlah Fraction manfaat/nilai slot/reward irisan/DP
diskalakan ulang ke grid 10^24 bila penyebutnya melewati
256 bit (EGM11 B3: penyebut prima berurutan tidak lagi
tumbuh ribuan bit tak terbebankan; di bawah ambang itu
tetap eksak, galat skala ulang < ~10^-21), dan digest isi
bundle untuk bundle_id otomatis memuat id cacat sebagai
pemutus seri isi (permutasi bundle ber-isi sama ber-id
cacat beda tidak lagi membalik pasangan bundle_id/id).
EGM12: cap berkas input ditegakkan pada baca biner terbatas
MAX_INPUT_BYTES + 1 byte, bukan st_size (symlink /dev/zero
dulu MemoryError exit 1, FIFO tanpa penulis hang; kini
exit 2 cepat, penulis FIFO yang baru datang belakangan
tidak ditunggu), jumlah Fraction secondary/irisan/slot
diiterasi terurut agar skala ulang grid tidak bergantung
urutan frozenset/PYTHONHASHSEED, dan OSError tulis laporan
(BrokenPipeError/ENOSPC, termasuk flush shutdown) menjadi
exit 2 + pesan stderr kecil, bukan traceback exit 1/120.
EGM13: laporan JSON ensure_ascii=True (label non-ASCII di
stdout ber-encoding ascii dulu UnicodeEncodeError di tengah
streaming = JSON parsial + traceback exit 1; kini laporan
murni ASCII \\uXXXX dan UnicodeEncodeError tulis apa pun
exit 2), token struktural JSON ({ [ , di luar string)
ber-cap MAX_JSON_STRUCTURAL_TOKENS pada pra-pindai byte
SEBELUM json.loads (10 juta [] 30 MB dulu RSS 814 MB
sebelum cap bundle sempat menolak; kini ditolak exit 2
dengan memori terbatas cap token), dan ancestors precedence
tuple terurut (bukan frozenset) + iterasi ancestor kredit
terurut — urutan kandidat terserap tidak lagi mengikuti
PYTHONHASHSEED sehingga jumlah Fraction manfaat antar
entri terserap bebas hashseed.
EGM14: kolon (entri objek k:v) di luar string ber-cap
tersendiri MAX_JSON_OBJECT_ENTRIES pada pra-pindai yang
sama — cap token struktural saja membiarkan objek 2,2 juta
entri k:v (koma+kurung pas di bawah cap) ter-parse menjadi
dict raksasa (RSS 729 MB terukur reviewer) sebelum kunci
asing ditolak; cap entri terkalibrasi kebutuhan sah maksimum
(100 ribu cacat x 7 kunci + 2048 bundle x 3 kunci +
specificity 16384 + kunci tingkat atas) sehingga input sah
maksimum tetap lolos, di atasnya ditolak exit 2 sebelum
parse dengan memori terbatas. Laporan JSON di-encode C
sekali jalan (json.dumps) lalu panjangnya dicek cap yang
sama sebelum ditulis — iterencode dua lintasan (hitung +
tulis) atas laporan 48 juta karakter dulu 14,9 detik/RSS
390 MB terukur reviewer.
EGM15: amplifikasi keluaran wakil kanonis ekuivalensi
ditutup estimasi label pra-scoring + encode streaming
ber-cap di atas; FIFO berpenulis yang tidak kunjung
mengirim data/EOF kini ber-timeout baca total
MAX_INPUT_READ_TIMEOUT_SECONDS (dulu select tanpa timeout
menggantung selamanya), dan pra-pindai token menghitung
run backslash sebelum kutip dengan jendela rstrip C
membesar + segmen luar string pendek dihitung langsung
(run 20 juta backslash dulu 1,7 detik loop Python per
byte; kutip ter-escape/run panjang kini sebanding kerja C).

Exit: 0 = berhasil dinilai (metrik buruk BUKAN kegagalan skrip — ini
scorer, bukan gerbang); 2 = input rusak/tidak sah (fail-closed:
JSON rusak/terlalu dalam bersarang, kunci JSON duplikat, tipe salah,
kunci tak dikenal, span terbalik, id eksplisit duplikat, kelas
ekuivalensi tumpang tindih, alpha/ambang/specificity di luar
rentang termasuk int raksasa, lone surrogate, kerja matching/
konstruksi di atas pool global, total label/string di atas
cap, laporan compact di atas cap keluaran, estimasi label
kanonis di atas cap pra-scoring, token struktural
+ entri objek JSON di atas cap pra-pindai, timeout baca
FIFO, berkas hilang —
EGM7 B4: tidak ada crash exit 1 untuk
kelas-kelas itu). Stdlib saja, Python 3.10+.
"""
import hashlib
import json
import math
import os
import select
import sys
import time
from fractions import Fraction
from pathlib import Path

DEFAULT_IOU_THRESHOLD = 0.5
DEFAULT_ALPHA = 1.0
MAX_ALPHA = 1000.0
MAX_DEFECTS_PER_SIDE = 1000
# Label per cacat (primary + secondary) dibatasi: secondary tak
# terbatas membuat slot supresi per opsi — dan mask DP atas slot
# itu — meledak dari satu cacat (mask int raksasa, kerja kuadratik
# bit-length-nya). 64 jauh di atas kebutuhan kriteria judge nyata;
# di atasnya input ditolak fail-closed, bukan dinilai lambat.
MAX_LABELS_PER_DEFECT = 64
# Total kemunculan label (primary + secondary semua cacat semua
# bundle) + total karakter string cacat juga ber-cap global
# (EGM8): fase linear per label (validasi, bobot global, tanda,
# info label, akuntansi per-code) berjalan beberapa kali atas
# total itu, jadi cap per cacat x cap total cacat saja
# (100000 x 64 = 6,4 juta label) membuat fase "linear" itu
# sendiri puluhan detik. Di atas cap input ditolak fail-closed
# dari pra-pindai panjang daftar mentah, sebelum validasi.
MAX_TOTAL_LABELS = 1000000
MAX_TOTAL_STRING_CHARS = 8000000
# String label/berkas/id adalah kode/path pendek; string raksasa
# membuat perbandingan sort/hash/strip sebanding panjangnya di
# banyak fase. Di atas cap ditolak fail-closed.
MAX_STRING_LENGTH = 512
# Span adalah nomor baris/offset: nilai di luar 64 bit bukan lokasi
# nyata, dan int raksasa membuat aritmetika Fraction IoU kuadratik
# bit-length. Span raksasa 10^30 (~100 bit) di self-test tetap sah.
MAX_SPAN_BIT_LENGTH = 128
# Biaya float -> int untuk Hungarian eksak. 10^12: selisih biaya
# >= 10^-12 terbedakan; di bawah itu bisa seri (kualifikasi skala).
# Dengan alpha <= 1000 biaya layak maks ~1000,5 -> terskala ~10^15,
# dan BIG di _optimal_matching ~10^18 untuk n=1000 — int Python
# eksak dan inf Hungarian dihitung dari matriks, jadi aman.
_COST_SCALE = 10 ** 12
# Reward TP per label irisan: _TP_REWARD_SCALE / (P_c + G_c) dengan
# P_c/G_c total kemunculan global code c (semua bundle). Skala 0,4
# membuat TP langka (P_c+G_c=2) bernilai 0,2 = FP+FN yang dihindari
# (2 x 0,1, satuan kesalahan label lama). Penalti FP slot supresi
# separuhnya per penyebut yang sama: satu kesalahan label.
_TP_REWARD_SCALE = 0.4
_FP_PENALTY_SCALE = 0.2
# Bobot code tak dikenal (penyebut 1): konstanta bersama agar
# dict.get default tidak membangun Fraction baru per label
# (default argumen dievaluasi tiap panggilan — 640 ribu label
# berarti 1,28 juta konstruksi Fraction sia-sia, EGM8).
_BOBOT_DEFAULT = (Fraction(1, 5), Fraction(1, 10))
# Konstanta Fraction bersama: Fraction(str(x)) per entri loop
# kredit/supresi membayar parse string + regex per entri
# (sejuta entri = detik-detik sia-sia, EGM8).
_FALSE_BLOCKER_FRACTION = Fraction(1, 5)
_SUPPRESSION_DISCOUNT_FRACTION = Fraction(1, 2)
# Epsilon seri blocker: prediksi/gold blocker didahulukan dicocokkan
# pada biaya seri; selisih biaya < epsilon ini dianggap seri.
_BLOCKER_TIE_EPSILON = 1e-9
# Hierarki epsilon seri di bawah blocker (jumlah keduanya < 1e-9,
# jadi blocker tetap menang atas seri lain): kredit konsekuensi
# supresi maks 4e-10 (prediksi yang bila cocok menyerap prediksi
# lain yang tak cocok — yang kalah tidak jadi FP/false blocker),
# lalu epsilon jumlah label 5e-12/label (maks 10 label terhitung).
# Keduanya fitur struktural invarian renaming label/id: manfaat
# supresi dihitung dari relasi + bobot akuntansi label yang
# terserap, bukan nama labelnya; id hanya pemutus seri terakhir.
_SUPPRESSION_TIE_EPSILON = 4e-10
_LABEL_COUNT_TIE_EPSILON = 5e-12
# Bobot menghindari satu false blocker dalam manfaat supresi seri
# (satuan yang sama dengan penalti FP label langka 0,2).
_FALSE_BLOCKER_TIE_WEIGHT = 0.2
# Anggaran kerja perhitungan kredit supresi seri (grup prediksi x
# grup gold x grup terserap); di atasnya kredit memakai potensi
# supresi tanpa gate gold (tetap invarian permutasi/renaming),
# dan bila perkiraan kerja grupnya sendiri melampaui sisa
# anggaran global, kredit nol untuk bundle itu (dinyatakan di
# references/attribution-score.md).
_SUPPRESSION_CREDIT_WORK_BUDGET = 2000000
# EGM16 B1: cap entri manfaat kredit (pasangan grup induk x
# gold yang benar-benar dihitung). Manfaat dulu dihitung untuk
# SEMUA induk x gold walau hanya tepi kandidat matching yang
# memakainya (660 SPEC + 340 GEN identik, precedence
# GEN->SPECi, gold 660 SPEC + 340 lain: 660 ribu entri
# manfaat + dict gate 661 ribu entri dari input 0,17 MB =
# 11,97 detik/RSS 576 MB, padahal tepi matching hanya 660
# diagonal). Kini manfaat hanya pasangan tepi kandidat
# matching (pemanggil score_input), dict gate penuh dihapus
# (gate dihitung on-the-fly per entri terserap x gold tepi),
# dan bebangan per entri berfaktor puluhan (terukur ~13
# mikrodetik/entri manfaat 1 entri terserap: Fraction
# kali+tambah, kredit float, 3 dict) — di atas cap entri ini
# atau sisa pool kredit degradasi ke potensi tanpa gate gold
# seperti sebelumnya, bukan entri tak terbatas.
_SUPPRESSION_CREDIT_MAX_ENTRIES = 65536
# Anggaran DP assignment supresi bersama sebelum jatuh ke
# pencarian lokal; lihat suppress_duplicates. Pool-nya GLOBAL
# untuk seluruh input (semua komponen konflik semua bundle
# berbagi satu anggaran, tidak di-reset per komponen/bundle —
# anggaran per komponen saja membuat total kerja tak terbatas
# mengikuti jumlah komponen). Kerja NYATA yang dihitung:
# transisi = keadaan lapisan x opsi item (anggaran lama hanya
# keadaan x item, melewatkan faktor opsi dan penyalinan tuple
# pilihan — n=25 beropsi 16 lolos anggaran lama tetapi berjalan
# puluhan detik), kerja slot = transisi x slot opsi (loop
# tambahan nilai) DITAMBAH kerja mask transisi x kata-mask
# (bit-length mask slot / 30 bit per digit int Python: operasi
# OR/AND/hash mask int raksasa per transisi berbiaya sebanding
# bit-length-nya, bukan O(1) — mask kuadratik) dan pengurutan
# peringkat keadaan, dan keadaan kumulatif semua lapisan
# (memori parent-pointer DP, termasuk ukuran mask kuncinya).
_SUPPRESSION_DP_STATE_BUDGET = 120000
_SUPPRESSION_DP_TRANSITION_BUDGET = 800000
_SUPPRESSION_DP_SLOT_WORK_BUDGET = 1600000
_SUPPRESSION_DP_CUMULATIVE_STATE_BUDGET = 300000
# Anggaran kerja pencarian lokal cadangan, dalam satuan evaluasi
# opsi x (1 + jumlah slot opsi): membatasi total gerak yang
# dievaluasi semua assignment awal, jadi komponen 500x500 pun
# selesai tepat waktu (hasil terbaik sejauh anggaran dipakai).
# Pool global yang sama: komponen/bundle berikutnya memakai
# sisanya, dan bila habis pilihan jatuh ke opsi struktural
# terbaik per item (nilai standalone, IoU, specificity, TP/FP,
# kept_id) — deterministik, bukan tak terbatas.
_SUPPRESSION_LOCAL_WORK_BUDGET = 3000000
# Anggaran pemangkasan opsi terdominasi berpasangan (satuan
# pasangan opsi, banding Fraction tie-break itu mahal); hanya
# untuk item beropsi <= 64 — di atasnya pemangkasan slot-set
# identik (linear) saja yang jalan, agar pemangkasan sendiri
# tidak menjadi ledakan kuadratik komponen 500x500. Pool global.
_SUPPRESSION_PRUNE_WORK_BUDGET = 200000
_SUPPRESSION_PRUNE_MAX_OPTIONS = 64
# EGM6: bobot pasangan cocok persis (exact) = 1,0; kontribusi
# supresi selalu didiskon di bawahnya (0,5) — laporan terserap
# tidak pernah bernilai setara temuan cocok persis. Diskon ini
# menskalakan manfaat seri supresi + nilai slot assignment
# supresi secara seragam (urutan optimum slot tidak berubah,
# tetapi bobotnya eksplisit < exact).
EXACT_MATCH_WEIGHT = 1.0
SUPPRESSION_DISCOUNT = 0.5
# EGM6: relasi precedence hanya ditutup sampai kedalaman
# dmax=2 ([A,B]+[B,C] => A generik dari C; rantai 3 langkah
# TIDAK mengimplikasikan supresi — pemanggil yang menginginkannya
# mendaftarkan pasangan langsungnya). Closure penuh tanpa cap
# kuadratik: rantai n pasangan menghasilkan n(n-1)/2 pasangan
# closure, hub 1000 generik -> MID -> 1000 spesifik menghasilkan
# 10^6 pasangan dari 2000 pasangan masukan. Karena itu pasangan,
# closure terwujud, dan kerja konstruksi ancestor semuanya
# ber-cap dan ditolak fail-closed di atasnya; ancestor lookup
# sesudah precompute adalah tuple TERURUT (EGM13 M1: bukan
# frozenset — urutan iterasinya mengikuti PYTHONHASHSEED dan
# urutan kandidat kredit/manfaat ikut berbalik antar proses;
# keanggotaan hanya dipakai audit sampel terbatas).
PRECEDENCE_DEPTH_CAP = 2
MAX_PRECEDENCE_PAIRS = 8192
MAX_PRECEDENCE_CLOSURE_PAIRS = 65536
# Batas kerja bitmask: pasangan (<=8192) x kata-mask node
# (<=16384/64=256) <= 2.097.152 operasi kata C; cap di atasnya
# sebagai pengaman bila cap pasangan/node berubah.
MAX_PRECEDENCE_CLOSURE_WORK = 4194304
MAX_BUNDLES = 2048
MAX_TOTAL_DEFECTS = 100000
MAX_INPUT_BYTES = 64 * 1024 * 1024
# EGM13 B2: cap token struktural JSON ({ [ , di luar string)
# pada pra-pindai byte sebelum json.loads. Cap byte saja
# tidak membatasi amplifikasi parse: 10 juta [] (30 MB)
# membangun 10 juta list kosong (RSS 814 MB terukur) sebelum
# cap bundle/total cacat sempat menolaknya. Setiap elemen/
# kunci objek sesudah yang pertama menyumbang satu koma dan
# setiap kontainer satu kurung buka, jadi jumlah objek
# Python hasil parse O(token ini). Cap di atas kebutuhan
# sah maksimum terhitung ~1,97 juta token (2048 bundle +
# 100 ribu cacat x 7 kunci + 1 juta label + kelas
# ekuivalensi/specificity/pasangan precedence maksimum
# sekaligus); di atas cap ditolak fail-closed exit 2
# sebelum parse, memori terbatas cap token + byte input.
# EGM14 B1: cap itu saja TIDAK membatasi objek k:v — objek
# 2,2 juta entri menyumbang 2.199.999 koma + 1 kurung =
# pas di bawah cap, lalu ter-parse jadi dict 2,2 juta entri
# (RSS 729 MB terukur reviewer) sebelum kunci asing sempat
# ditolak. Kolon di luar string (= entri objek) karena itu
# ber-cap tersendiri MAX_JSON_OBJECT_ENTRIES di bawah,
# terkalibrasi kebutuhan sah maksimum.
MAX_JSON_STRUCTURAL_TOKENS = 2200000
# Cap laporan CLI (EGM10 M1): JSON compact satu baris, bukan
# indent=2 yang mengamplifikasi laporan padat label (204 MB /
# RSS ~2 GB terukur reviewer). Di atas cap ini ditolak
# fail-closed exit 2 tanpa JSON parsial. EGM14 M1: encode C
# sekali jalan (json.dumps) + cek panjang sebelum tulis —
# iterencode dua lintasan atas laporan 48 juta karakter dulu
# 14,9 detik/RSS 390 MB. EGM15: dumps hanya dipakai bila
# estimasi total laporan pra-scoring (batas atas, dihitung
# normalize_input) <= cap ini, jadi string serialisasinya
# terbukti <= cap; estimasi di atas cap memakai encode
# streaming ber-cap yang berhenti begitu cap terlampaui
# tanpa string utuh (amplifikasi parameters/kept_id
# terulang yang tidak ditolak estimasi label di bawah tetap
# terbatas cap + satu chunk, bukan dibangun penuh dulu).
MAX_OUTPUT_CHARS = 64 * 1024 * 1024
# EGM15: cap estimasi label kanonis laporan, dicek di
# pra-pindai normalize_input SEBELUM validasi bundle/
# scoring: jumlah atas semua cacat dari panjang ter-escape
# (+ kutip/koma) tiap label kanonis DISTINCT per cacat —
# persis himpunan `labels` unmatched dan batas atas
# `matched_labels` (irisan, termasuk secondary gabungan
# cacat ter-suppress yang labelnya terhitung di cacatnya
# sendiri). Wakil kelas panjang yang terulang per cacat
# dulu tidak terlihat cap mana pun: anggota pendek Z0..Z8
# lolos cap karakter string, 9 code distinct lolos estimasi
# per_code, tetapi laporan menggemakan wakil 512 sebanyak
# 100 ribu cacat x 9 label = string ~470 MB/RSS 613 MB/8,2
# detik baru ditolak cap keluaran sesudah scoring + dumps.
# Di atas cap keluaran ditolak fail-closed pra-scoring;
# estimasi menghitung kedua sisi (gold+predicted) dan
# label cocok di kedua sisinya, jadi laporan yang
# sebenarnya di bawah cap bisa ikut tertolak — harga
# fail-closed yang dinyatakan, pecah bundle-nya.
MAX_LABEL_REPORT_ESTIMATE_CHARS = MAX_OUTPUT_CHARS
# EGM15 minor: timeout baca total berkas input. FIFO
# berpenulis yang tidak kunjung mengirim data/EOF (atau
# meneteskan byte tanpa selesai) dulu menggantung selamanya
# di select tanpa timeout; kini lewat batas ini ditolak
# InputError exit 2. Berkas reguler tidak pernah menunggu,
# jadi batas ini hanya menyentuh FIFO/pipe lambat.
MAX_INPUT_READ_TIMEOUT_SECONDS = 30.0
# EGM11 B1: cap estimasi entri per_code laporan, dicek di
# pra-pindai normalize_input dari code kanonis distinct
# SEBELUM validasi bundle/scoring/per_code_out dibangun.
# Tiap entri per_code JSON compact minimal ~99 karakter
# overhead (kunci + tp/fp/fn/precision/recall/f1/support/
# predicted) + panjang code ter-escape; overhead 104
# memberi margin digit hitungan. Separuh cap keluaran:
# sisa laporan (bundle/unmatched/parameters) masih punya
# ruang, dan dict per_code/per_code_out yang dibangun
# terbatas ~300 ribu entri code pendek — bukan 1 juta
# entri yang dulu dibangun penuh (RSS 658 MB, 12,6 detik)
# hanya untuk ditolak cap keluaran sesudahnya. Code
# distinct yang akhirnya tidak masuk per_code (primary
# generik ter-suppress) ikut terhitung estimasi: ini cap
# distinct/estimasi fail-closed, dinyatakan apa adanya.
MAX_PER_CODE_ESTIMATE_CHARS = 32 * 1024 * 1024
_PER_CODE_ENTRY_OVERHEAD = 104
# EGM11 B3: jumlah Fraction (manfaat kredit supresi, nilai
# slot, reward irisan, tujuan DP/lokal) diskalakan ulang
# ke grid 10^24 begitu penyebut hasil melewati bit ini.
# Penyebut bobot adalah hitungan kemunculan code; code
# berhitungan prima berurutan membuat penyebut jumlah
# tumbuh sebagai hasil kali prima (540 prima = manfaat
# berpenyebut 5523 bit, +3,19 detik kerja gcd/penjumlahan
# int raksasa yang tidak dibebankan pool mana pun).
# Di bawah ambang jumlah tetap EKSAK (semua kasus seri
# kecil/sub-mikro tidak berubah); skala ulang hanya
# mengorbankan selisih total di bawah ~10^-21, kualifikasi
# yang sama dengan fallback KPK digit seri.
_FRACTION_MAX_DENOMINATOR_BITS = 256
_FRACTION_RESCALE = 10 ** 24
MAX_EQUIVALENCE_MEMBERS = 16384
MAX_SPECIFICITY_ENTRIES = 16384
# EGM14 B1: cap entri objek JSON (kolon di luar string)
# pada pra-pindai byte sebelum json.loads, terkalibrasi
# kebutuhan sah maksimum persis: tiap cacat maks 7 kunci
# (_DEFECT_KEYS), tiap bundle maks 3 kunci (_BUNDLE_KEYS),
# specificity maks MAX_SPECIFICITY_ENTRIES entri, plus
# kunci tingkat atas (maks 10 _TOP_KEYS; +16 memberi ruang
# bentuk bundles/single sekaligus). Total 722.544 — input
# sah maksimum (722.535 kolon: 7 kunci atas bentuk bundles
# + 2048x3 + 100000x7 + 16384) tetap lolos; objek asing
# 2,2 juta entri ditolak sebelum dict-nya dibangun.
MAX_JSON_OBJECT_ENTRIES = (
    MAX_TOTAL_DEFECTS * 7 + MAX_BUNDLES * 3
    + MAX_SPECIFICITY_ENTRIES + 16)
_SUBSUMPTION_AUDIT_SAMPLE = 64
# Specificity adalah peringkat, bukan besaran fisik: nilai di
# atas cap ini (termasuk int raksasa yang float()-nya overflow)
# ditolak fail-closed, bukan crash OverflowError (EGM7 B4).
MAX_SPECIFICITY = 10 ** 15
# Kerja Hungarian matching dibatasi fail-closed (EGM7 M2):
# matriks layak padat 800x800 adalah min^2*max = 512 juta
# satuan loop Python (> 100 detik); submatriks layak +
# komponen konflik dikecilkan dulu, lalu total kerja komponen
# di atas cap ini ditolak exit 2, bukan dinilai berjam-jam.
# 20 juta satuan ~ 3 detik Hungarian padat di VM ini
# (200x200 = 8 juta terukur ~1,3 detik termasuk digit seri).
# EGM8 B4: cap ini adalah POOL GLOBAL seluruh input, bukan
# di-reset per bundle — 250 bundle 200x200 padat dulu masing-
# masing di bawah cap tetapi totalnya ~270 detik; kini bundle
# yang membuat total Σ min^2*max komponen melewati pool
# ditolak sebelum Hungarian-nya jalan (komponen yang tumbuh
# melewati sisa pool ditolak saat konstruksi tepi kandidat).
MAX_MATCHING_WORK = 20000000
# Pool konstruksi global (EGM8 B2/B3): enumerasi tepi kandidat
# matching (posting indeks label / pasangan seberkas + irisan
# label per pasangan tanda tangan berbeda + pengkodean digit
# seri per tepi) dan konstruksi opsi supresi (pasangan
# kandidat ter-suppress x induk x (1 + secondary), termasuk
# pangkas slot-identik, komponen konflik, dan tabel lokal)
# diestimasi SEBELUM dibangun dan dibebankan ke pool ini;
# estimasi di atas sisa pool ditolak fail-closed, bukan
# dibangun dulu baru ketahuan mahal (200 induk + 200 generik
# ber-63 secondary dulu 14,6 detik di luar pool mana pun;
# matriks biaya 1000x1000 label disjoint dulu 25 detik).
_WORK_CONSTRUCTION_BUDGET = 4000000
# EGM17 B2: cap memori opsi supresi per bundle, dalam unit
# Sigma_item kandidat_induk x (1 + |secondary item|) — batas
# atas jumlah opsi x (1 + slot per opsi) SEBELUM filter
# berkas/IoU/primary, dicek dari agregat hitungan kandidat
# sebelum satu opsi pun dibangun. Pool konstruksi saja
# membebankan kerja, bukan memori yang hidup bersamaan:
# 300 induk x 700 generik ber-1 secondary = 210 ribu opsi
# (dict opsi + frozenset slot + tabel lokal salinannya)
# dari input ~0,08 MB dulu RSS ~342 MB padahal estimasi
# konstruksinya lolos pool. Cap 262144 unit menahan kasus
# sah EGM16 (340 x 660 opsi secondary-0 = 224.400 unit,
# RSS ~185 MB) dan membatasi bentuk terburuk yang diterima
# (opsi secondary-0/1/63 di batas cap) ke RSS orde yang
# sama; di atas cap ditolak fail-closed exit 2 sebelum
# konstruksi, termasuk kandidat yang akhirnya tersaring
# berkas/IoU — harga fail-closed yang dinyatakan, pecah
# bundle-nya. Cap per bundle (memori opsi bebas sesudah
# bundle selesai); total kerja antar bundle tetap dibatasi
# pool konstruksi global di atas.
_SUPPRESSION_OPTION_MEMORY_BUDGET = 262144
# Pool relasi internal bundle global (EGM8): multiset relasi
# untuk tanda bundle dulu ber-cap potensial 100 ribu PER
# BUNDLE (reset mengikuti jumlah bundle, faktor labelnya pun
# tak dibebankan). Kini estimasi kerja relasi (posting +
# pasangan kandidat + entri + irisan tanda tangan + sort)
# dibebankan ke pool global ini dengan alokasi urutan
# (digest isi, bundle_id) (bebas permutasi, termasuk bundle
# identik ber-id eksplisit — EGM12 B1); bundle di atas sisa
# pool
# memakai penanda ukuran saja, seperti cap lama. EGM9 B1:
# estimasi pasangan supresi dari agregat hitungan sebelum
# daftar kandidat dibangun, degradasi menghabiskan sisa
# pool, pool habis langsung penanda tanpa konstruksi.
# EGM10 B1: irisan/digest relasi dibebankan per pasangan
# tanda tangan aktual 3 x min(label kedua sisi) sebelum
# dibangun (bukan rata-rata label yang ditarik turun
# filler 1-label); di atas sisa pool degradasi penanda
# ukuran + pool habis, sama seperti degradasi estimasi.
_RELATION_WORK_BUDGET = 600000


def _anggaran_global_baru():
    """Satu pool anggaran kerja untuk SELURUH input.

    score_input membuat satu pool dan meneruskannya ke kredit
    seri + supresi tiap bundle; tiap komponen konflik mengurangi
    pool yang sama. Tanpa ini anggaran per komponen/bundle
    membuat total kerja DP/lokal/pangkas/kredit tak terbatas
    mengikuti jumlah komponen/bundle (EGM5). Pemanggil langsung
    fungsi supresi tanpa pool mendapat pool segar sebesar
    anggaran satu input.
    """
    return {"dp_transisi": _SUPPRESSION_DP_TRANSITION_BUDGET,
            "dp_slot": _SUPPRESSION_DP_SLOT_WORK_BUDGET,
            "dp_keadaan": _SUPPRESSION_DP_CUMULATIVE_STATE_BUDGET,
            "lokal": _SUPPRESSION_LOCAL_WORK_BUDGET,
            "pangkas": _SUPPRESSION_PRUNE_WORK_BUDGET,
            "kredit": _SUPPRESSION_CREDIT_WORK_BUDGET,
            "matching": MAX_MATCHING_WORK,
            "konstruksi": _WORK_CONSTRUCTION_BUDGET,
            "relasi": _RELATION_WORK_BUDGET}


def _bebankan_kerja(anggaran, kunci, jumlah, konteks):
    """Bebankan estimasi kerja ke pool global SEBELUM kerja itu
    dibangun; di atas sisa pool ditolak fail-closed (EGM8:
    kerja konstruksi tidak boleh bocor di luar pool/cap lalu
    baru ketahuan mahal sesudah dibangun)."""
    if jumlah > anggaran[kunci]:
        raise InputError(
            f"{konteks}: estimasi kerja {jumlah} satuan melebihi "
            f"sisa pool {kunci} global {anggaran[kunci]} satuan "
            f"(input terlalu padat/besar untuk dinilai dalam "
            f"anggaran kerja — pecah bundle atau kurangi "
            f"cacat/label per bundle)")
    anggaran[kunci] -= jumlah


def _digest_objek(objek):
    """Digest deterministik objek tuple/string/angka untuk
    kunci sort berukuran tetap: perbandingan kunci yang memuat
    tuple secondary/fitur/reward panjang sebanding panjangnya
    per perbandingan sort (kerja sort bocor faktor label);
    digest blake2b 16 byte membuat perbandingan O(1) dan
    urutannya tetap bebas permutasi input. Tabrakan digest
    secara kriptografis dapat diabaikan; urutan digest bukan
    urutan leksikografis isi (dinyatakan di references)."""
    return hashlib.blake2b(repr(objek).encode("utf-8"),
                           digest_size=16).digest()


def _digest_multiset_fraction(nilai):
    """Digest multiset Fraction lewat hitungan pasangan
    (pembilang, penyebut) int: mengurutkan 64 Fraction per
    cacat membayar perbandingan Fraction ~log per label di
    fase tanda/relasi; hitungan int O(label) dengan kunci
    tuple int murah, multiset yang sama -> digest sama."""
    hitung = {}
    for x in nilai:
        kunci = (x.numerator, x.denominator)
        hitung[kunci] = hitung.get(kunci, 0) + 1
    return _digest_objek(tuple(sorted(hitung.items())))

def _panjang_terescape_json(teks):
    """Panjang isi string sesudah escape JSON ensure_ascii.

    Batas atas panjang ter-encode tanpa kutip pembungkus:
    kutip/backslash +1, non-ASCII BMP jadi \\uXXXX (+5),
    astral pasangan surrogate (+11), karakter kontrol
    dihitung 6 per karakter (sebagian sebenarnya 2).
    String > 4096 karakter pasti ditolak cap string 512 di
    validasi; estimasi cukup panjangnya, tanpa memindai
    string raksasa berulang kali (EGM11 B1, dipakai ulang
    estimasi label/total laporan EGM15)."""
    if len(teks) > 4096:
        return len(teks)
    panjang = len(teks) + teks.count('"') + teks.count("\\")
    if not teks.isascii():
        panjang += sum(11 if ord(c) > 0xFFFF else 5
                       for c in teks if ord(c) > 127)
    if not teks.isprintable():
        panjang = max(panjang, 6 * len(teks))
    return panjang


def _potong_teks(teks, maks=80):
    """Potong teks pesan error: jumlah + awalnya saja.

    EGM11 B2: pesan error yang mencetak nilai input utuh
    adalah amplifikasi keluaran yang melewati cap laporan
    (4 juta kunci asing = stderr 46,9 MB/10,6 detik;
    satu kunci 60 juta karakter = stderr 60 MB). Semua
    nilai input di pesan error lewat ringkasan ini.
    """
    if len(teks) <= maks:
        return teks
    return f"{teks[:maks]}...<total {len(teks)} karakter>"


def _ringkas_nilai(x, _dalam=0):
    """Ringkasan nilai input untuk pesan error, berukuran
    tetap berapa pun besar nilainya: string dipotong
    panjangnya, daftar/himpunan/dict hanya jumlah item +
    contoh pertama yang ikut dipotong, int raksasa hanya
    bit-length-nya (repr-nya sendiri bisa meledak)."""
    if isinstance(x, str):
        if len(x) <= 80:
            return repr(x)
        return f"{x[:80]!r}...<total {len(x)} karakter>"
    if type(x) is int:
        if x.bit_length() > 128:
            return f"<int {x.bit_length()} bit>"
        return repr(x)
    if isinstance(x, (list, tuple, set, frozenset)):
        if _dalam >= 2:
            return f"<{type(x).__name__} {len(x)} item>"
        contoh = []
        for item in x:
            if len(contoh) >= 5:
                break
            contoh.append(_ringkas_nilai(item, _dalam + 1))
        return (f"<{len(x)} item: [{', '.join(contoh)}"
                f"{', ...' if len(x) > 5 else ''}]>" )
    if isinstance(x, dict):
        contoh = []
        for kunci in x:
            if len(contoh) >= 5:
                break
            contoh.append(_ringkas_nilai(kunci, _dalam + 1))
        return (f"<dict {len(x)} kunci: [{', '.join(contoh)}"
                f"{', ...' if len(x) > 5 else ''}]>" )
    if x is None or type(x) in (bool, float):
        return repr(x)
    return f"<{type(x).__name__}>"


def _ringkas_duplikat(daftar):
    """Ringkasan duplikat untuk pesan error: jumlah nilai
    yang duplikat + contoh terpotong, bukan seluruh daftar
    (daftar id/code duplikat bisa ribuan entri x 512
    karakter — EGM11 B2)."""
    terlihat = set()
    duplikat = []
    duplikat_set = set()
    for x in daftar:
        if x in terlihat:
            if x not in duplikat_set:
                duplikat_set.add(x)
                duplikat.append(x)
        else:
            terlihat.add(x)
    contoh = ", ".join(_ringkas_nilai(x) for x in duplikat[:5])
    return (f"<{len(duplikat)} nilai duplikat dari "
            f"{len(daftar)} item: [{contoh}"
            f"{', ...' if len(duplikat) > 5 else ''}]>")


def _tambah_fraction_terbatas(a, b):
    """a + b sebagai Fraction berpenyebut terbatas bit.

    Eksak selama penyebut hasil <= 256 bit; di atasnya
    hasil diskalakan ulang ke grid 10^24 (galat <= 0,5e-24
    per skala ulang) agar penjumlahan berikutnya tidak
    membayar gcd int ribuan bit dari hasil kali penyebut
    prima hitungan code (EGM11 B3). Berlaku untuk semua
    jumlah Fraction manfaat/nilai slot/reward/tujuan DP.
    """
    hasil = a + b
    if hasil.denominator.bit_length() \
            > _FRACTION_MAX_DENOMINATOR_BITS:
        hasil = Fraction(round(hasil * _FRACTION_RESCALE),
                         _FRACTION_RESCALE)
    return hasil


def _jumlah_fraction_terbatas(nilai):
    # Urutan penjumlahan WAJIB deterministik dari pemanggil
    # (secondary/irisan/slot terurut): skala ulang grid 10^24
    # di _tambah_fraction_terbatas membuat hasil bergantung
    # urutan, dan iterasi set/frozenset string mengikuti
    # PYTHONHASHSEED — manfaat yang sama dulu berbeda antar
    # proses hanya karena hashseed (EGM12 M1).
    total = Fraction(0)
    for x in nilai:
        total = _tambah_fraction_terbatas(total, x)
    return total


_TOP_KEYS = {"bundles", "bundle_id", "gold", "predicted",
             "equivalence_classes", "specificity", "precedence",
             "precedence_pairs", "alpha", "iou_threshold"}
_BUNDLE_KEYS = {"bundle_id", "gold", "predicted"}
_DEFECT_KEYS = {"id", "criterion", "primary", "secondary",
                "file", "span", "blocker"}


class InputError(ValueError):
    """Input tidak sah — pemanggil CLI mengubahnya jadi exit 2."""


# ---------------------------------------------------------------- Hungarian

def hungarian(cost):
    """Assignment minimum-cost rectangular, biaya int >= 0.

    cost: n baris x m kolom dengan n <= m (tiap baris dipasang ke
    kolom berbeda; kolom berlebih tak terpasang). Algoritme
    Hungarian dengan potensial (bentuk e-maxx/Jonker) berjalan
    O(n^2 * m) — untuk matriks persegi O(n^3), untuk rectangular
    jauh lebih murah daripada mem-pad ke persegi max(n,m)^3
    (1000x1 dulu kubik 1000^3, kini ~1000 satuan). Kembalikan
    (assignment, total) dengan assignment[i] = kolom baris i.
    Bukan greedy (greedy gagal pada [[1,2],[2,100]]: 101 vs
    optimum 4) dan bukan brute-force (n! — hanya oracle
    self-test untuk n kecil). Baris > kolom: transpose dulu
    (lihat _optimal_matching).
    """
    n = len(cost)
    if n == 0:
        return [], 0
    m = len(cost[0])
    if m < n:
        raise ValueError("matriks biaya harus baris <= kolom "
                         "(transpose untuk rectangular tinggi)")
    for row in cost:
        if len(row) != m:
            raise ValueError("matriks biaya harus rectangular rapi")
        for c in row:
            if type(c) is not int or c < 0:
                raise ValueError("biaya Hungarian harus int >= 0")
    # inf harus melampaui reduced cost mana pun yang mungkin muncul
    # (potensial terakumulasi O(n * biaya maks)); konstanta tetap akan
    # pecah untuk biaya terskala besar (skala 10^12 + BIG ~10^18).
    maks_biaya = max(max(row) for row in cost)
    inf = (4 * n + 10) * (maks_biaya + 1) + 10 ** 18
    u = [0] * (n + 1)      # potensial baris
    v = [0] * (m + 1)      # potensial kolom
    p = [0] * (m + 1)      # p[j] = baris yang terpasang ke kolom j (1-based)
    way = [0] * (m + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [inf] * (m + 1)
        used = [False] * (m + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = inf
            j1 = 0
            row = cost[i0 - 1]
            for j in range(1, m + 1):
                if used[j]:
                    continue
                cur = row[j - 1] - u[i0] - v[j]
                if cur < minv[j]:
                    minv[j] = cur
                    way[j] = j0
                if minv[j] < delta:
                    delta = minv[j]
                    j1 = j
            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    assignment = [0] * n
    for j in range(1, m + 1):
        if p[j]:
            assignment[p[j] - 1] = j - 1
    total = sum(cost[i][assignment[i]] for i in range(n))
    return assignment, total


def _digit_seri(nilai_per_tepi, k_pasangan, kerja_komponen):
    """Kodekan satu digit seri sebagai penalti int per tepi.

    nilai_per_tepi: daftar nilai (int/Fraction, dimaksimalkan)
    sejajar tepi layak komponen. Kembalikan (penalti, basis):
    penalti tepi = nilai maks - nilai tepi, diskalakan EKSAK
    lewat KPK penyebut nilai yang hadir (manfaat sub-mikro
    0,9e-6 + 0,9e-6 mengalahkan 1e-6 + 0 — kuantisasi mikro
    floor lama salah urut, EGM7 M1), dan basis = k*rentang + 1
    dengan k = jumlah pasangan maksimum komponen, sehingga
    total penalti digit ini atas assignment mana pun
    < basis: digit tidak pernah meluber (carry) ke digit
    biaya/manfaat di atasnya, berapa pun pasangan yang
    menjumlah (digit lama basisnya hanya ~penalti maks satu
    pasangan, jadi dua pasangan berpenalti maks mengalahkan
    selisih biaya satu kuantum — tidak leksikografik).
    KPK raksasa (> 1024 bit) jatuh ke skala 10^24 (selisih
    total di bawah ~10^-21 bisa salah urut — kualifikasi
    dinyatakan di references). EGM8: batas ini berlaku selalu,
    bukan hanya komponen berkerja besar — KPK penyebut manfaat
    bisa tumbuh ribuan bit dari banyak penyebut prima walau
    komponennya kecil, dan perkalian int raksasanya sendiri
    adalah kerja tak terbebankan.
    """
    import math as _math
    penyebut = set()
    for nilai in nilai_per_tepi:
        if isinstance(nilai, Fraction):
            penyebut.add(nilai.denominator)
        elif type(nilai) is not int:
            raise ValueError("digit seri: nilai harus int/Fraction")
    kpk = 1
    for d in penyebut:
        kpk = kpk // _math.gcd(kpk, d) * d
        if kpk.bit_length() > 1024:
            skala = 10 ** 24
            terskala = [nilai * skala
                        if not isinstance(nilai, Fraction)
                        else (nilai.numerator * skala
                              // nilai.denominator)
                        for nilai in nilai_per_tepi]
            break
    else:
        terskala = [nilai * kpk if type(nilai) is int
                    else nilai.numerator * (kpk // nilai.denominator)
                    for nilai in nilai_per_tepi]
    maks = max(terskala) if terskala else 0
    rentang = maks - min(terskala) if terskala else 0
    penalti = [maks - nilai for nilai in terskala]
    return penalti, k_pasangan * rentang + 1


def _optimal_matching_sparse(n_rows, n_cols, tepi_biaya,
                             manfaat_seri=None,
                             peringkat_struktural=None,
                             komposisi_seri=None, anggaran=None):
    """Matching optimal atas tepi layak SPARSE {(i, j): biaya}.

    Urutan tujuan leksikografik sama dengan _optimal_matching:
    kardinalitas, biaya terkuantisasi, manfaat seri, komposisi
    seri, peringkat struktural. manfaat_seri/komposisi_seri/
    peringkat_struktural adalah dict {(i, j): nilai} sparse
    (tepi yang absen bernilai 0) — matriks padat n x m tidak
    pernah dibangun di jalur score_input (EGM8 B3: matriks
    biaya/manfaat/komposisi/peringkat 1000x1000 per bundle
    adalah kerja + memori kuadratik di luar pool, ber-reset
    per bundle). Kerja Hungarian total komponen dibebankan ke
    pool matching GLOBAL anggaran (EGM8 B4, bukan cap segar
    per bundle); pengkodean digit seri per tepi dibebankan ke
    pool konstruksi global sebelum dikodekan. Di atas sisa
    pool mana pun ditolak InputError fail-closed sebelum
    Hungarian jalan.
    """
    if anggaran is None:
        anggaran = _anggaran_global_baru()
    if n_rows == 0 or n_cols == 0 or not tepi_biaya:
        return []
    digit_seri = [("manfaat_seri", manfaat_seri, True)]
    if komposisi_seri:
        digit_seri += [(f"komposisi_seri[{k}]", d, True)
                       for k, d in enumerate(komposisi_seri)]
    digit_seri.append(("peringkat_struktural",
                       peringkat_struktural, False))
    tepi = list(tepi_biaya)
    sisa_matching = anggaran["matching"]
    # Jalan pintas: kerja submatriks layak utuh di bawah sisa
    # pool tidak perlu dekomposisi komponen (union-find atas
    # tepi padat sendiri mahal); dekomposisi hanya untuk
    # menyelamatkan matriks besar yang komponennya kecil.
    baris_layak = sorted({i for i, _j in tepi})
    kolom_layak = sorted({j for _i, j in tepi})
    kerja_utuh = min(len(baris_layak), len(kolom_layak)) ** 2 \
        * max(len(baris_layak), len(kolom_layak))
    if kerja_utuh <= sisa_matching:
        rencana = [(baris_layak, kolom_layak, tepi, kerja_utuh)]
        total_kerja = kerja_utuh
    else:
        induk_uf = list(range(n_rows + n_cols))

        def akar(x):
            while induk_uf[x] != x:
                induk_uf[x] = induk_uf[induk_uf[x]]
                x = induk_uf[x]
            return x

        # Hitungan baris/kolom per komponen untuk penolakan
        # dini: komponen hanya tumbuh, jadi kerja komponen
        # yang sudah melewati sisa pool global tidak akan
        # turun lagi — matriks padat ditolak tanpa memproses
        # semua tepi, dan bundle ke-n yang menghabiskan pool
        # global ditolak sebelum Hungarian-nya (EGM8 B4).
        hitung_baris = [1] * n_rows + [0] * n_cols
        hitung_kolom = [0] * n_rows + [1] * n_cols
        for i, j in tepi:
            a, b = akar(i), akar(n_rows + j)
            if a != b:
                induk_uf[a] = b
                hitung_baris[b] += hitung_baris[a]
                hitung_kolom[b] += hitung_kolom[a]
                kerja_komponen = min(hitung_baris[b],
                                     hitung_kolom[b]) ** 2 \
                    * max(hitung_baris[b], hitung_kolom[b])
                if kerja_komponen > sisa_matching:
                    raise InputError(
                        f"matching: kerja Hungarian komponen "
                        f"melebihi sisa pool matching global "
                        f"{sisa_matching} satuan (total seluruh "
                        f"input ber-cap {MAX_MATCHING_WORK} — "
                        f"matriks layak terlalu padat/besar, "
                        f"pecah bundle atau kurangi cacat per "
                        f"bundle)")
        komponen = {}
        for i, j in tepi:
            komponen.setdefault(akar(i), []).append((i, j))
        rencana = []
        total_kerja = 0
        for tepi_komponen in komponen.values():
            baris = sorted({i for i, _j in tepi_komponen})
            kolom = sorted({j for _i, j in tepi_komponen})
            kerja = min(len(baris), len(kolom)) ** 2 \
                * max(len(baris), len(kolom))
            total_kerja += kerja
            rencana.append((baris, kolom, tepi_komponen, kerja))
    if total_kerja > sisa_matching:
        raise InputError(
            f"matching: kerja Hungarian {total_kerja} satuan "
            f"melebihi sisa pool matching global "
            f"{sisa_matching} satuan (total seluruh input "
            f"ber-cap {MAX_MATCHING_WORK})")
    # Pengkodean digit seri: kerja per tepi x digit aktif,
    # ditambah faktor bit-length penyebut manfaat (pembagian
    # int raksasa per tepi tidak gratis), dibebankan ke pool
    # konstruksi SEBELUM pengkodean dibangun.
    digit_aktif = [d for _n, d, _m in digit_seri if d]
    maks_bit_penyesbut = 0
    if manfaat_seri:
        for nilai in manfaat_seri.values():
            if isinstance(nilai, Fraction):
                maks_bit_penyesbut = max(
                    maks_bit_penyesbut,
                    nilai.denominator.bit_length(),
                    nilai.numerator.bit_length())
    _bebankan_kerja(
        anggaran, "konstruksi",
        len(tepi) * (1 + len(digit_aktif))
        * (1 + maks_bit_penyesbut // 256),
        "matching digit seri")
    pairs = []
    kerja_efektif_total = 0
    for baris, kolom, tepi_komponen, kerja in rencana:
        indeks_baris = {i: k for k, i in enumerate(baris)}
        indeks_kolom = {j: k for k, j in enumerate(kolom)}
        k_pasangan = min(len(baris), len(kolom))
        # Biaya terkuantisasi digeser >= 0 (reward TP negatif).
        scaled = {}
        for i, j in tepi_komponen:
            biaya = tepi_biaya[(i, j)]
            if type(biaya) not in (int, float) \
                    or (type(biaya) is float
                        and not math.isfinite(biaya)):
                raise ValueError(
                    "costs: biaya layak harus angka berhingga")
            scaled[(i, j)] = int(round(biaya * _COST_SCALE))
        geser = -min(scaled.values())
        if geser > 0:
            scaled = {tepi_: nilai + geser
                      for tepi_, nilai in scaled.items()}
        # Digit seri di bawah biaya, urutan prioritas digit.
        terkode = dict(scaled)
        for _nama, peta, dimaksimalkan in digit_seri:
            if not peta:
                # Digit semua nol: penalti nol, basis 1 — tidak
                # mengubah terkode, lewati pengkodeannya.
                continue
            nilai = [peta.get((i, j), 0) if dimaksimalkan
                     else -peta.get((i, j), 0)
                     for i, j in tepi_komponen]
            if any(type(v) not in (int, Fraction) for v in nilai):
                raise ValueError(
                    f"{_nama}: nilai harus int/Fraction")
            penalti, basis = _digit_seri(nilai, k_pasangan, kerja)
            for (i, j), pen in zip(tepi_komponen, penalti):
                terkode[(i, j)] = terkode[(i, j)] * basis + pen
        maks_terkode = max(terkode.values())
        # Int terkode raksasa (digit seri berpenyebut KPK besar)
        # membuat tiap operasi Hungarian sebanding bit-length:
        # kerja efektif dibebankan ke pool matching global dan
        # di atas sisanya ditolak fail-closed.
        kerja_efektif = kerja * max(
            1, maks_terkode.bit_length() // 128)
        kerja_efektif_total += kerja_efektif
        if kerja_efektif_total > sisa_matching:
            raise InputError(
                "matching: digit seri terlalu besar untuk sisa "
                f"pool matching global {sisa_matching} satuan "
                "efektif")
        big = (k_pasangan + 1) * (maks_terkode + 1)
        if len(baris) <= len(kolom):
            matrix = [[big] * len(kolom) for _ in baris]
            for (i, j), nilai in terkode.items():
                matrix[indeks_baris[i]][indeks_kolom[j]] = nilai
            assignment, _total = hungarian(matrix)
            for k, i in enumerate(baris):
                j = kolom[assignment[k]]
                if (i, j) in terkode:
                    pairs.append((i, j, tepi_biaya[(i, j)]))
        else:
            matrix = [[big] * len(baris) for _ in kolom]
            for (i, j), nilai in terkode.items():
                matrix[indeks_kolom[j]][indeks_baris[i]] = nilai
            assignment, _total = hungarian(matrix)
            for k, j in enumerate(kolom):
                i = baris[assignment[k]]
                if (i, j) in terkode:
                    pairs.append((i, j, tepi_biaya[(i, j)]))
    anggaran["matching"] -= kerja_efektif_total
    return sorted(pairs)


def _optimal_matching(costs, manfaat_seri=None,
                      peringkat_struktural=None,
                      komposisi_seri=None, anggaran=None):
    """Pasangan optimal atas matriks persegi-panjang biaya float/None.

    Pembungkus matriks atas _optimal_matching_sparse (jalur
    score_input memakai bentuk sparse langsung dengan tepi
    kandidat terindeks; matriks padat di sini adalah masukan
    pemanggil langsung/self-test). Urutan tujuan leksikografik:
    (1) kardinalitas pasangan layak maksimum, (2) total biaya
    terkuantisasi minimum, (3) total manfaat_seri maksimum
    (Fraction eksak), (4) tiap matriks komposisi_seri maksimum
    berurutan (komposisi manfaat: false blocker terserap,
    jumlah terserap, TP secondary, -sampah secondary,
    duplikat secondary — EGM7 B1), (5) total
    peringkat_struktural minimum. Tiap digit dikodekan penalti
    int dengan basis melebihi total penalti maksimum digit itu
    atas k pasangan (_digit_seri), jadi urutannya leksikografik
    persis antar pasangan (EGM7 M1). Kerja Hungarian total
    komponen di atas sisa pool matching global ditolak
    InputError fail-closed (EGM7 M2 + EGM8 B4).
    costs[i][j] = biaya pasangan, None bila tak layak.
    Kembalikan [(i, j, biaya)] terurut.
    """
    n_rows = len(costs)
    n_cols = len(costs[0]) if n_rows else 0
    if n_rows == 0 or n_cols == 0:
        return []
    matriks_seri = [("manfaat_seri", manfaat_seri)]
    if komposisi_seri:
        matriks_seri += [(f"komposisi_seri[{k}]", m)
                         for k, m in enumerate(komposisi_seri)]
    matriks_seri.append(("peringkat_struktural",
                         peringkat_struktural))
    for nama, matriks in matriks_seri:
        if matriks is not None and (
                len(matriks) != n_rows
                or any(len(row) != n_cols for row in matriks)):
            raise ValueError(f"{nama}: bentuk harus sejajar costs")
    tepi_biaya = {(i, j): costs[i][j]
                  for i in range(n_rows) for j in range(n_cols)
                  if costs[i][j] is not None}
    if not tepi_biaya:
        return []

    def ke_sparse(matriks):
        if matriks is None:
            return None
        return {(i, j): matriks[i][j] for (i, j) in tepi_biaya
                if matriks[i][j]}

    return _optimal_matching_sparse(
        n_rows, n_cols, tepi_biaya, ke_sparse(manfaat_seri),
        ke_sparse(peringkat_struktural),
        [ke_sparse(m) for m in komposisi_seri]
        if komposisi_seri else None, anggaran)


# ---------------------------------------------------------------- validasi

def _is_num(x):
    # int selalu berhingga; math.isfinite(int raksasa) melempar
    # OverflowError saat konversi float (EGM7 B4) — rentang
    # nilai diperiksa pemanggil dengan perbandingan int eksak.
    if type(x) is int:
        return True
    return type(x) is float and math.isfinite(x)


def _str_nonempty(x, konteks):
    if isinstance(x, str) and len(x) > MAX_STRING_LENGTH:
        raise InputError(
            f"{konteks}: string {len(x)} karakter melebihi batas "
            f"{MAX_STRING_LENGTH} (label/berkas/id adalah kode "
            f"pendek; string raksasa membuat sort/hash sebanding "
            f"panjangnya — EGM8)")
    if not isinstance(x, str) or not x or x.isspace():
        raise InputError(f"{konteks}: harus string tak-kosong, "
                         f"dapat {type(x).__name__}")
    # Lone surrogate (mis. JSON "\\ud800") bukan teks UTF-8 sah:
    # lolos ke laporan ia meledak UnicodeEncodeError saat print
    # exit 1 (EGM7 B4) — tolak fail-closed di validasi. ASCII
    # selalu UTF-8 sah, lewati encode per label.
    if x.isascii():
        return x
    try:
        x.encode("utf-8")
    except UnicodeEncodeError:
        raise InputError(
            f"{konteks}: string memuat lone surrogate "
            f"(bukan UTF-8 sah)") from None
    return x


def _tolak_kunci_asing(obj, diizinkan, konteks):
    # Tanpa sorted(set(obj) - ...): 4 juta kunci asing dulu
    # diurutkan + dicetak utuh (stderr 46,9 MB, 10,6 detik —
    # EGM11 B2). Hitung + contoh terpotong saja; pemindaian
    # kunci linear sebanding input yang sudah ter-parse.
    jumlah_asing = 0
    contoh = []
    for kunci in obj:
        if kunci not in diizinkan:
            jumlah_asing += 1
            if len(contoh) < 5:
                contoh.append(_ringkas_nilai(kunci))
    if jumlah_asing:
        raise InputError(
            f"{konteks}: {jumlah_asing} kunci tak dikenal "
            f"[{', '.join(contoh)}"
            f"{', ...' if jumlah_asing > 5 else ''}] "
            f"(diizinkan: {sorted(diizinkan)})")


def _validasi_defect(raw, konteks, id_default):
    if not isinstance(raw, dict):
        raise InputError(f"{konteks}: cacat harus objek, "
                         f"dapat {type(raw).__name__}")
    _tolak_kunci_asing(raw, _DEFECT_KEYS, konteks)
    primary = raw.get("primary")
    criterion = raw.get("criterion")
    if primary is not None and criterion is not None and primary != criterion:
        raise InputError(
            f"{konteks}: primary {_ringkas_nilai(primary)} != "
            f"criterion {_ringkas_nilai(criterion)}")
    primary = _str_nonempty(primary if primary is not None else criterion,
                            f"{konteks}.primary/criterion")
    secondary = raw.get("secondary", [])
    if not isinstance(secondary, list):
        raise InputError(f"{konteks}.secondary: harus daftar")
    if len(secondary) + 1 > MAX_LABELS_PER_DEFECT:
        raise InputError(
            f"{konteks}: {len(secondary) + 1} label melebihi batas "
            f"{MAX_LABELS_PER_DEFECT} label per cacat "
            f"(primary + secondary)")
    # Urutan secondary dikanonisasi: permutasi secondary bukan
    # temuan berbeda (dedup eksak + tanda tangan struktural).
    secondary = sorted(_str_nonempty(s, f"{konteks}.secondary[{k}]")
                       for k, s in enumerate(secondary))
    if len(set(secondary)) != len(secondary):
        raise InputError(
            f"{konteks}.secondary: duplikat "
            f"{_ringkas_duplikat(secondary)}")
    if primary in secondary:
        raise InputError(
            f"{konteks}.secondary: memuat primary "
            f"{_ringkas_nilai(primary)}")
    file_ = _str_nonempty(raw.get("file"), f"{konteks}.file")
    span = raw.get("span")
    if (not isinstance(span, list) or len(span) != 2
            or any(type(s) is not int for s in span)):
        raise InputError(
            f"{konteks}.span: harus [awal, akhir] int, "
            f"dapat {_ringkas_nilai(span)}")
    if span[0] < 0 or span[1] < span[0]:
        raise InputError(
            f"{konteks}.span: harus 0 <= awal <= akhir, "
            f"dapat {_ringkas_nilai(span)}")
    if span[1].bit_length() > MAX_SPAN_BIT_LENGTH:
        raise InputError(
            f"{konteks}.span: akhir melebihi "
            f"{MAX_SPAN_BIT_LENGTH} bit (bukan lokasi nyata; "
            f"aritmetika IoU int raksasa kuadratik bit-length)")
    blocker = raw.get("blocker", True)
    if type(blocker) is not bool:
        raise InputError(f"{konteks}.blocker: harus boolean")
    defect_id = raw.get("id", id_default)
    if defect_id is not None:
        defect_id = _str_nonempty(defect_id, f"{konteks}.id")
    return {"id": defect_id, "primary": primary, "secondary": secondary,
            "file": file_, "span": (span[0], span[1]), "blocker": blocker}


def _validasi_sisi(raw, konteks, prefiks_id):
    if not isinstance(raw, list):
        raise InputError(f"{konteks}: harus daftar cacat")
    if len(raw) > MAX_DEFECTS_PER_SIDE:
        raise InputError(f"{konteks}: {len(raw)} cacat melebihi batas "
                         f"{MAX_DEFECTS_PER_SIDE} per sisi per bundle")
    defects = [_validasi_defect(d, f"{konteks}[{k}]", None)
               for k, d in enumerate(raw)]
    eksplisit = [d["id"] for d in defects if d["id"] is not None]
    if len(set(eksplisit)) != len(eksplisit):
        raise InputError(
            f"{konteks}: id duplikat "
            f"{_ringkas_duplikat(eksplisit)}")
    # Id otomatis menghindari tabrakan id eksplisit dan bebas
    # urutan input (EGM7 B3): dulu id posisional pred-{k+1}
    # bertabrakan dengan id eksplisit "pred-2" pada satu urutan
    # (ditolak) tetapi tidak pada permutasinya (diterima).
    # Kini cacat tanpa id diurutkan isi kanonisnya lalu diberi
    # nomor terkecil yang belum dipakai eksplisit/otomatis —
    # id yang sama melekat pada isi yang sama di permutasi
    # mana pun, dan campuran eksplisit/otomatis selalu diterima
    # bila id eksplisitnya sendiri unik.
    terpakai = set(eksplisit)
    # Kunci isi memakai digest secondary (EGM8): perbandingan
    # tuple secondary 63 label per perbandingan sort adalah
    # kerja faktor label tak terbebankan; digest membuat
    # perbandingan O(1), urutan tetap melekat isi bebas
    # permutasi (bukan urutan leksikografis secondary).
    tanpa_id = sorted(
        (d for d in defects if d["id"] is None),
        key=lambda d: (d["file"], d["span"], not d["blocker"],
                       d["primary"],
                       _digest_objek(tuple(d["secondary"]))))
    nomor = 1
    for d in tanpa_id:
        while f"{prefiks_id}-{nomor}" in terpakai:
            nomor += 1
        d["id"] = f"{prefiks_id}-{nomor}"
        terpakai.add(d["id"])
        nomor += 1
    return defects


def _digest_isi_defect(defect):
    """Digest isi cacat tanpa id (berkas, span, blocker,
    primary, secondary) — kunci bebas permutasi berukuran
    tetap untuk id otomatis + tanda bundle."""
    return _digest_objek((defect["file"], defect["span"],
                          defect["blocker"], defect["primary"],
                          tuple(defect["secondary"])))


def _digest_isi_bundle(bundle):
    """Digest isi bundle: digest cacat terurut kedua sisi.
    Multiset isi yang sama -> digest sama bebas urutan input;
    perbandingan digest O(1) berapa pun ukuran bundle.
    Id cacat ikut sebagai pemutus seri isi (EGM11 minor):
    dua bundle ber-isi persis sama tetapi id cacat
    eksplisitnya beda dulu seri digest, jadi bundle_id
    otomatisnya mengikuti urutan input dan pasangan
    (bundle_id, id cacat) berbalik mengikuti permutasi
    bundle. Id otomatis cacat sudah terpasang sebelum
    digest ini dihitung, jadi bundle yang benar-benar
    identik termasuk id tetap seri (tidak terbedakan).
    """
    return _digest_objek(tuple(
        _digest_objek(tuple(sorted(
            (_digest_isi_defect(d), d["id"])
            for d in bundle[sisi])))
        for sisi in ("gold", "predicted")))


def _repr_aman(x):
    """Ringkasan nilai untuk pesan error yang tidak ikut
    meledak: int raksasa (batas digit int->str), string/
    daftar/dict raksasa (amplifikasi stderr — EGM11 B2)."""
    return _ringkas_nilai(x)


def _validasi_alpha(x, konteks="alpha"):
    if not _is_num(x) or not (0 < x <= MAX_ALPHA):
        raise InputError(f"{konteks}: harus angka 0 < alpha <= "
                         f"{MAX_ALPHA:g}, dapat {_repr_aman(x)}")
    return float(x)


def _validasi_ambang(x, konteks="iou_threshold"):
    if not _is_num(x) or not (0 < x <= 1):
        raise InputError(f"{konteks}: harus angka 0 < ambang <= 1, "
                         f"dapat {_repr_aman(x)}")
    return float(x)


def _tarjan_scc(nodes, graf):
    """Komponen terhubung kuat (Tarjan) iteratif atas graf berarah.

    Iteratif eksplisit: rantai pasangan panjang (cap 8192) tidak
    boleh menabrak batas rekursi dan lolos sebagai crash.
    Kembalikan daftar komponen (daftar node); graf asiklik iff
    setiap komponen berukuran 1 dan tidak ada self-loop.
    """
    indeks = {}
    lowlink = {}
    di_tumpukan = set()
    tumpukan = []
    komponen = []
    penghitung = 0
    for akar in nodes:
        if akar in indeks:
            continue
        kerja = [(akar, iter(graf.get(akar, ())))]
        indeks[akar] = lowlink[akar] = penghitung
        penghitung += 1
        tumpukan.append(akar)
        di_tumpukan.add(akar)
        while kerja:
            node, iterator = kerja[-1]
            lanjut = False
            for tujuan in iterator:
                if tujuan not in indeks:
                    indeks[tujuan] = lowlink[tujuan] = penghitung
                    penghitung += 1
                    tumpukan.append(tujuan)
                    di_tumpukan.add(tujuan)
                    kerja.append((tujuan,
                                  iter(graf.get(tujuan, ()))))
                    lanjut = True
                    break
                if tujuan in di_tumpukan:
                    lowlink[node] = min(lowlink[node], indeks[tujuan])
            if lanjut:
                continue
            kerja.pop()
            if kerja:
                induk = kerja[-1][0]
                lowlink[induk] = min(lowlink[induk], lowlink[node])
            if lowlink[node] == indeks[node]:
                isi = []
                while True:
                    anggota = tumpukan.pop()
                    di_tumpukan.discard(anggota)
                    isi.append(anggota)
                    if anggota == node:
                        break
                komponen.append(isi)
    return komponen


def _precedence_depth(generik, spesifik, graf,
                      cap=PRECEDENCE_DEPTH_CAP):
    """Kedalaman jalur generik->...->spesifik terpendek, <= cap.

    BFS terbatas kedalaman cap (dmax=2): hanya memeriksa tetangga
    langsung dan tetangga dari tetangga, jadi biayanya sebanding
    derajat keluar, bukan ukuran graf. None bila tidak tercapai
    dalam cap (termasuk tercapai hanya lewat rantai lebih dalam).
    """
    if generik == spesifik:
        return 0
    tingkat1 = set(graf.get(generik, ()))
    if spesifik in tingkat1:
        return 1
    if cap >= 2:
        for tengah in tingkat1:
            if spesifik in graf.get(tengah, ()):
                return 2
    return None


def _audit_subsumption_sample(pairs, graf, ancestors,
                              sample=_SUBSUMPTION_AUDIT_SAMPLE):
    """Audit subsumption atas sampel DETERMINISTIK (EGM6).

    Sampel positif: pasangan closure terurut diambil stride
    merata (tanpa acak, tanpa hash() yang bergantung
    PYTHONHASHSEED) — tiap sampel wajib berkedalaman BFS 1..dmax
    dan generiknya ada di ancestors[spesifik] (tuple
    terurut; sampel <= 64 jadi pindai keanggotaannya
    terbatas, EGM13 M1).
    Sampel negatif: pasangan node dipilih aritmetika indeks
    deterministik yang tidak ada di ancestors — wajib tidak
    tercapai dalam dmax. Invariant kedalaman: kedalaman sampel
    terbesar <= dmax. Kegagalan audit adalah invariant internal
    yang rusak -> InputError fail-closed, bukan skor diam-diam.
    Kembalikan ringkasan audit untuk parameters/laporan.
    """
    closure_terurut = sorted(
        (generik, spesifik)
        for spesifik, generiks in ancestors.items()
        for generik in generiks)
    nodes = sorted({node for pasangan in pairs for node in pasangan})
    positif = []
    if closure_terurut:
        langkah = max(1, len(closure_terurut) // sample)
        positif = closure_terurut[::langkah][:sample]
    kedalaman_maks = 0
    for generik, spesifik in positif:
        kedalaman = _precedence_depth(generik, spesifik, graf)
        if kedalaman is None or kedalaman > PRECEDENCE_DEPTH_CAP \
                or generik not in ancestors.get(spesifik, ()):
            raise InputError(
                f"audit subsumption gagal: "
                f"{_ringkas_nilai(generik)} -> "
                f"{_ringkas_nilai(spesifik)} "
                f"kedalaman {kedalaman}")
        kedalaman_maks = max(kedalaman_maks, kedalaman)
    negatif = 0
    if len(nodes) >= 2:
        for k in range(sample):
            generik = nodes[(k * 37 + 11) % len(nodes)]
            spesifik = nodes[(k * 91 + 17) % len(nodes)]
            if generik == spesifik \
                    or generik in ancestors.get(spesifik, ()):
                continue
            if _precedence_depth(generik, spesifik, graf) is not None:
                raise InputError(
                    f"audit subsumption gagal (negatif): "
                    f"{_ringkas_nilai(generik)} -> "
                    f"{_ringkas_nilai(spesifik)} tercapai "
                    f"dalam dmax tetapi tidak di ancestors")
            negatif += 1
    return {"sample_positive": len(positif),
            "sample_negative": negatif,
            "max_depth_sampled": kedalaman_maks,
            "depth_cap": PRECEDENCE_DEPTH_CAP}


def _precedence_dag(pairs):
    """Bangun DAG precedence + ancestor ter-precompute (EGM6).

    pairs: daftar (generik, spesifik) terkanonisasi, terurut.
    Kembalikan (closure, ancestors, audit):
      - closure: {(generik, spesifik)} hanya kedalaman <= dmax=2;
      - ancestors: {spesifik: tuple(generik) terurut} —
        iterasi bebas PYTHONHASHSEED (EGM13 M1: frozenset
        membuat urutan kandidat kredit + jumlah Fraction
        manfaat berbeda antar proses);
      - audit: ringkasan _audit_subsumption_sample.
    Siklus (SCC Tarjan berukuran > 1 / self-loop), closure
    terwujud di atas cap, atau kerja konstruksi ancestor di atas
    cap -> InputError fail-closed. Tanpa cap ini closure
    kuadratik: rantai 2000 pasangan = 2.001.000 pasangan
    closure; hub 1000+1000 pasangan = 1.002.000 pasangan.
    Kerja konstruksi dihitung per elemen yang diiterasi saat
    menggabung ancestor induk, jadi hub/overlap adversarial
    berhenti di cap kerja, bukan sesudah ledakan selesai.
    """
    graf = {}
    induk = {}
    nodes = set()
    for generik, spesifik in pairs:
        graf.setdefault(generik, []).append(spesifik)
        induk.setdefault(spesifik, set()).add(generik)
        nodes.add(generik)
        nodes.add(spesifik)
    for node in nodes:
        graf.setdefault(node, [])
        induk.setdefault(node, set())
    for komponen in _tarjan_scc(sorted(nodes), graf):
        if len(komponen) > 1 or komponen[0] in graf[komponen[0]]:
            raise InputError(
                "precedence_pairs: siklus generik->spesifik "
                f"(SCC {_ringkas_nilai(komponen)})")
    # Ancestor kedalaman <= 2 via bitmask int: mask induk tiap
    # node di-OR per tepi (kerja C sebanding kata-mask, bukan
    # union set berulang yang menolak DAG overlap sah — 200
    # generik -> 20 mid -> 200 spesifik closure-nya hanya 48000
    # tetapi union naifnya 800 ribu elemen). Cap kerja dihitung
    # tepi x kata-mask; cap closure dari popcount sebelum
    # tuple ancestors dibangun.
    nodes_terurut = sorted(nodes)
    indeks_node = {node: k for k, node in enumerate(nodes_terurut)}
    kata_mask = max(1, (len(nodes_terurut) + 63) // 64)
    kerja_mask = len(pairs) * kata_mask
    if kerja_mask > MAX_PRECEDENCE_CLOSURE_WORK:
        raise InputError(
            "precedence_pairs: kerja konstruksi ancestor "
            f"melebihi cap {MAX_PRECEDENCE_CLOSURE_WORK} "
            "(closure kuadratik — EGM6)")
    mask_induk = {}
    for node in nodes_terurut:
        mask = 0
        for generik in induk[node]:
            mask |= 1 << indeks_node[generik]
        mask_induk[node] = mask
    ancestors = {}
    total_closure = 0
    for spesifik in nodes_terurut:
        mask = mask_induk[spesifik]
        for tengah in induk[spesifik]:
            mask |= mask_induk[tengah]
        jumlah = bin(mask).count("1")
        total_closure += jumlah
        if total_closure > MAX_PRECEDENCE_CLOSURE_PAIRS:
            raise InputError(
                "precedence_pairs: closure kedalaman <= "
                f"{PRECEDENCE_DEPTH_CAP} melebihi cap "
                f"{MAX_PRECEDENCE_CLOSURE_PAIRS} pasangan "
                "(closure kuadratik — EGM6)")
        if mask:
            # Bit menyala menaik atas nodes_terurut = generik
            # terurut leksikografis tanpa sort tambahan.
            generiks = []
            sisa = mask
            while sisa:
                bit_terendah = sisa & -sisa
                generiks.append(
                    nodes_terurut[bit_terendah.bit_length() - 1])
                sisa ^= bit_terendah
            ancestors[spesifik] = tuple(generiks)
    closure = {(generik, spesifik)
               for spesifik, generiks in ancestors.items()
               for generik in generiks}
    audit = _audit_subsumption_sample(pairs, graf, ancestors)
    return closure, ancestors, audit



def normalize_input(raw, alpha_override=None, iou_override=None):
    """Validasi + normalisasi input mentah (dict hasil JSON).

    Fail-closed: apa pun yang tak sesuai skema -> InputError.
    """
    if not isinstance(raw, dict):
        raise InputError(f"input: harus objek JSON, "
                         f"dapat {type(raw).__name__}")
    _tolak_kunci_asing(raw, _TOP_KEYS, "input")

    # Kelas ekuivalensi: wakil kanonis = anggota terkecil (sort).
    classes = raw.get("equivalence_classes", [])
    if not isinstance(classes, list):
        raise InputError("equivalence_classes: harus daftar kelas")
    if sum(len(kelas) for kelas in classes
           if isinstance(kelas, list)) > MAX_EQUIVALENCE_MEMBERS:
        raise InputError(
            f"equivalence_classes: total anggota melebihi batas "
            f"{MAX_EQUIVALENCE_MEMBERS}")
    canon = {}
    norm_classes = []
    for k, kelas in enumerate(classes):
        if not isinstance(kelas, list) or len(kelas) < 2:
            raise InputError(f"equivalence_classes[{k}]: harus daftar "
                             f">= 2 code")
        # Wakil kanonis = anggota terkecil sesudah sort, bukan
        # anggota pertama masukan: permutasi kelas/anggota tidak
        # mengubah code kanonis laporan per-code.
        kelas = sorted(_str_nonempty(c, f"equivalence_classes[{k}]")
                       for c in kelas)
        if len(set(kelas)) != len(kelas):
            raise InputError(
                f"equivalence_classes[{k}]: duplikat "
                f"{_ringkas_duplikat(kelas)}")
        for c in kelas:
            if c in canon:
                raise InputError(
                    f"equivalence_classes: code "
                    f"{_ringkas_nilai(c)} muncul di dua kelas")
            canon[c] = kelas[0]
        norm_classes.append(kelas)
    norm_classes.sort()

    # Specificity / precedence (salah satu saja).
    if "specificity" in raw and "precedence" in raw:
        raise InputError("specificity dan precedence tidak boleh "
                         "diberikan sekaligus")
    specificity = {}
    if "specificity" in raw:
        spec = raw["specificity"]
        if isinstance(spec, dict) \
                and len(spec) > MAX_SPECIFICITY_ENTRIES:
            raise InputError(
                f"specificity: {len(spec)} entri melebihi batas "
                f"{MAX_SPECIFICITY_ENTRIES}")
        if not isinstance(spec, dict):
            raise InputError("specificity: harus objek code -> angka")
        for code, nilai in spec.items():
            _str_nonempty(code, "specificity (kunci)")
            if not _is_num(nilai) or nilai < 0 \
                    or nilai > MAX_SPECIFICITY:
                raise InputError(
                    f"specificity[{_ringkas_nilai(code)}]: "
                    f"harus angka "
                    f"0 <= specificity <= {MAX_SPECIFICITY:g}, "
                    f"dapat {_repr_aman(nilai)}")
            specificity[code] = float(nilai)
    elif "precedence" in raw:
        prec = raw["precedence"]
        if not isinstance(prec, list):
            raise InputError("precedence: harus daftar code")
        if len(prec) > MAX_SPECIFICITY_ENTRIES:
            raise InputError(
                f"precedence: {len(prec)} entri melebihi batas "
                f"{MAX_SPECIFICITY_ENTRIES}")
        prec = [_str_nonempty(c, "precedence") for c in prec]
        if len(set(prec)) != len(prec):
            raise InputError(
                f"precedence: duplikat "
                f"{_ringkas_duplikat(prec)}")
        specificity = {code: float(len(prec) - k)
                       for k, code in enumerate(prec)}
    # Kanonisasi specificity lewat equivalence_classes: anggota kelas
    # mewarisi specificity wakilnya (dan sebaliknya). Nilai berbeda
    # untuk code yang ekuivalen adalah kontradiksi -> ditolak.
    specificity_kanonis = {}
    for code, nilai in specificity.items():
        wakil = canon.get(code, code)
        if (wakil in specificity_kanonis
                and specificity_kanonis[wakil] != nilai):
            raise InputError(
                f"specificity: code ekuivalen "
                f"{_ringkas_nilai(code)} (wakil "
                f"{_ringkas_nilai(wakil)}) bernilai "
                f"{nilai:g} != "
                f"{specificity_kanonis[wakil]:g}")
        specificity_kanonis[wakil] = nilai
    specificity = dict(sorted(specificity_kanonis.items()))

    # Pasangan precedence eksplisit [generik, spesifik] — satu-satunya
    # relasi yang memicu supresi non-ekuivalen. Ujung dikanonisasi
    # (anggota kelas mewarisi pasangan wakilnya).
    pairs_raw = raw.get("precedence_pairs", [])
    if isinstance(pairs_raw, list) \
            and len(pairs_raw) > MAX_PRECEDENCE_PAIRS:
        raise InputError(
            f"precedence_pairs: {len(pairs_raw)} pasangan melebihi "
            f"batas {MAX_PRECEDENCE_PAIRS} (closure tanpa cap "
            f"kuadratik — EGM6)")
    if not isinstance(pairs_raw, list):
        raise InputError("precedence_pairs: harus daftar pasangan "
                         "[generik, spesifik]")
    precedence_pairs = []
    pair_set = set()
    for k, pasangan in enumerate(pairs_raw):
        if not isinstance(pasangan, list) or len(pasangan) != 2:
            raise InputError(f"precedence_pairs[{k}]: harus "
                             f"[generik, spesifik]")
        generik, spesifik = (_str_nonempty(pasangan[0],
                                           f"precedence_pairs[{k}][0]"),
                             _str_nonempty(pasangan[1],
                                           f"precedence_pairs[{k}][1]"))
        generik = canon.get(generik, generik)
        spesifik = canon.get(spesifik, spesifik)
        if generik == spesifik:
            raise InputError(
                f"precedence_pairs[{k}]: generik dan spesifik "
                f"ekuivalen/identik {_ringkas_nilai(generik)}")
        if (generik, spesifik) in pair_set:
            raise InputError(
                f"precedence_pairs: pasangan duplikat "
                f"{_ringkas_nilai([generik, spesifik])}")
        if (spesifik, generik) in pair_set:
            raise InputError(
                f"precedence_pairs: pasangan terbalik "
                f"bertentangan "
                f"{_ringkas_nilai([generik, spesifik])}")
        pair_set.add((generik, spesifik))
        precedence_pairs.append((generik, spesifik))
    # Urutan pasangan dikanonisasi: permutasi precedence_pairs
    # tidak mengubah DAG, audit, maupun parameters laporan.
    precedence_pairs.sort()
    # DAG precedence: asiklik dibuktikan Tarjan SCC iteratif,
    # ancestor (generik) tiap spesifik di-precompute hanya
    # sampai kedalaman dmax=2 dengan cap closure/kerja, lalu
    # audit subsumption sampel deterministik memverifikasi
    # tuple ancestors terhadap BFS kedalaman <= 2 (EGM6).
    (precedence_closure, precedence_ancestors,
     precedence_audit) = _precedence_dag(precedence_pairs)
    # EGM15: komponen parameters estimasi total laporan
    # (batas atas serialisasi, untuk memilih encode dumps
    # vs streaming ber-cap di CLI — bukan penolakan):
    # anggota kelas + kunci specificity wakil + ujung
    # pasangan precedence wakil ter-escape, masing-masing
    # + kutip/koma dan overhead nilai/kurung longgar.
    # Wakil panjang terulang di specificity/pasangan adalah
    # amplifikasi serialisasi yang sama kelasnya dengan
    # label per cacat, hanya jumlahnya ber-cap entri.
    _cache_panjang = {}

    def _panjang_cache(teks):
        panjang = _cache_panjang.get(teks)
        if panjang is None:
            panjang = _panjang_terescape_json(teks)
            _cache_panjang[teks] = panjang
        return panjang

    estimasi_parameters = 1024
    for kelas in norm_classes:
        estimasi_parameters += 2 + sum(
            _panjang_cache(c) + 3 for c in kelas)
    estimasi_parameters += sum(
        _panjang_cache(c) + 32 for c in specificity)
    estimasi_parameters += sum(
        _panjang_cache(g) + _panjang_cache(s) + 8
        for g, s in precedence_pairs)

    alpha = _validasi_alpha(raw.get("alpha", DEFAULT_ALPHA))
    if alpha_override is not None:
        alpha = _validasi_alpha(alpha_override, "--alpha")
    ambang = _validasi_ambang(raw.get("iou_threshold",
                                      DEFAULT_IOU_THRESHOLD))
    if iou_override is not None:
        ambang = _validasi_ambang(iou_override, "--iou-threshold")

    if "bundles" in raw:
        if any(k in raw for k in ("gold", "predicted", "bundle_id")):
            raise InputError("input: 'bundles' tidak boleh dicampur "
                             "gold/predicted/bundle_id tingkat atas")
        bundles_raw = raw["bundles"]
        if isinstance(bundles_raw, list) \
                and len(bundles_raw) > MAX_BUNDLES:
            raise InputError(
                f"bundles: {len(bundles_raw)} bundle melebihi "
                f"batas {MAX_BUNDLES}")
        if not isinstance(bundles_raw, list) or not bundles_raw:
            raise InputError("bundles: harus daftar tak-kosong")
    else:
        if "gold" not in raw or "predicted" not in raw:
            raise InputError("input: wajib ada 'bundles', atau "
                             "'gold' + 'predicted'")
        bundles_raw = [{"gold": raw["gold"],
                        "predicted": raw["predicted"]}]
        if "bundle_id" in raw:
            bundles_raw[0]["bundle_id"] = raw["bundle_id"]

    # Total cacat dicek dari panjang daftar mentah sebelum
    # validasi per cacat: 2048 bundle x 1000 cacat tidak
    # divalidasi satu-satu hanya untuk ditolak cap total.
    total_mentah = 0
    for b in bundles_raw:
        if isinstance(b, dict):
            for sisi in ("gold", "predicted"):
                if isinstance(b.get(sisi), list):
                    total_mentah += len(b[sisi])
    if total_mentah > MAX_TOTAL_DEFECTS:
        raise InputError(
            f"input: {total_mentah} cacat total melebihi batas "
            f"{MAX_TOTAL_DEFECTS} (kerja matching total ber-cap)")
    # Total label + karakter string juga dicek pra-validasi
    # dengan berhenti dini (EGM8): fase linear per label
    # berjalan beberapa kali, jadi 6,4 juta label yang sah per
    # cap per cacat/total cacat tetap puluhan detik.
    total_label = 0
    total_karakter = 0
    # EGM11 B1: estimasi ukuran per_code dari code kanonis
    # distinct, dihitung di pra-pindai yang sama dan
    # ditolak SEGERA saat estimasi melewati cap — sebelum
    # validasi bundle, scoring, dan per_code_out dibangun.
    # Dulu 15625 prediksi ber-63 secondary distinct (label
    # 1 juta) membangun dict laporan ~1 juta entri per_code
    # (12,6 detik, RSS 658 MB) baru ditolak cap keluaran.
    # EGM15: pra-pindai yang sama juga menghitung estimasi
    # label kanonis per kemunculan distinct per cacat
    # (ditolak di atas cap keluaran — wakil panjang
    # terulang per cacat dulu membangun string ~470 MB
    # baru ditolak) dan komponen mentah estimasi total
    # laporan (id/file/primary ter-escape berbobot
    # repetisinya di laporan + id prediksi terpanjang
    # untuk kept_id terulang), batas atas serialisasi
    # untuk memilih encode CLI.
    code_distinct = {}
    estimasi_per_code = 0
    estimasi_per_code_total = 0
    estimasi_label = 0
    estimasi_mentah = 0
    total_pred_pindai = 0
    total_cacat_pindai = 0
    maks_id_pred = 16

    def catat_code_distinct(nilai):
        nonlocal estimasi_per_code, estimasi_per_code_total
        code = canon.get(nilai, nilai)
        panjang = code_distinct.get(code)
        if panjang is not None:
            return code, panjang
        panjang = _panjang_terescape_json(code)
        code_distinct[code] = panjang
        estimasi_per_code += _PER_CODE_ENTRY_OVERHEAD + panjang
        # Overhead batas atas total laporan: entri
        # per_code terpanjang (digit hitungan 7 + tiga
        # float repr penuh + koma) 173 + code ter-escape.
        estimasi_per_code_total += 176 + panjang
        if estimasi_per_code > MAX_PER_CODE_ESTIMATE_CHARS:
            raise InputError(
                f"input: estimasi laporan per_code "
                f"{estimasi_per_code} karakter dari "
                f"{len(code_distinct)} code kanonis distinct "
                f"melebihi cap estimasi "
                f"{MAX_PER_CODE_ESTIMATE_CHARS} karakter "
                f"(dict per_code/laporan terlalu besar untuk "
                f"dibangun — pecah bundle atau kurangi code "
                f"distinct per input)")
        return code, panjang

    def tambah_estimasi_label(panjang):
        nonlocal estimasi_label
        estimasi_label += panjang + 3
        if estimasi_label > MAX_LABEL_REPORT_ESTIMATE_CHARS:
            raise InputError(
                f"input: estimasi laporan label kanonis "
                f"{estimasi_label} karakter melebihi cap "
                f"estimasi {MAX_LABEL_REPORT_ESTIMATE_CHARS} "
                f"karakter (wakil kelas ekuivalensi panjang "
                f"terulang per cacat di laporan — pecah "
                f"bundle atau kurangi cacat/label)")

    for b in bundles_raw:
        if not isinstance(b, dict):
            continue
        for sisi in ("gold", "predicted"):
            daftar = b.get(sisi)
            if not isinstance(daftar, list):
                continue
            for d in daftar:
                if not isinstance(d, dict):
                    continue
                secondary = d.get("secondary")
                total_label += 1 + (len(secondary)
                                    if isinstance(secondary, list)
                                    else 0)
                if total_label > MAX_TOTAL_LABELS:
                    raise InputError(
                        f"input: total label melebihi batas "
                        f"{MAX_TOTAL_LABELS} kemunculan label "
                        f"(kerja per label global ber-cap — EGM8)")
                for kunci in ("primary", "criterion", "file", "id"):
                    nilai = d.get(kunci)
                    if isinstance(nilai, str):
                        total_karakter += len(nilai)
                primary_mentah = d.get("primary")
                if not isinstance(primary_mentah, str):
                    primary_mentah = d.get("criterion")
                # Komponen mentah estimasi total laporan:
                # id prediksi muncul maks 2x (unmatched+
                # false_blockers atau deduped+merged_from),
                # id gold 1x, file/primary mentah 1x
                # (unmatched/deduped); id otomatis <= 16
                # karakter ter-escape + kutip/koma.
                total_cacat_pindai += 1
                bobot_id = 2 if sisi == "predicted" else 1
                if sisi == "predicted":
                    total_pred_pindai += 1
                id_mentah = d.get("id")
                if isinstance(id_mentah, str):
                    panjang_id = _panjang_cache(id_mentah) + 3
                    estimasi_mentah += bobot_id * panjang_id
                    if sisi == "predicted" \
                            and panjang_id > maks_id_pred:
                        maks_id_pred = panjang_id
                else:
                    estimasi_mentah += bobot_id * 16
                file_mentah = d.get("file")
                if isinstance(file_mentah, str):
                    estimasi_mentah += \
                        _panjang_cache(file_mentah) + 3
                if isinstance(primary_mentah, str):
                    estimasi_mentah += \
                        _panjang_cache(primary_mentah) + 3
                # Label kanonis distinct per cacat: himpunan
                # yang sama dengan `labels` laporan unmatched
                # (secondary sekelas menyatu ke satu wakil,
                # tidak dihitung per anggota) dan batas atas
                # matched_labels irisan.
                label_cacat = set()
                if isinstance(primary_mentah, str):
                    code, panjang = catat_code_distinct(
                        primary_mentah)
                    label_cacat.add(code)
                    tambah_estimasi_label(panjang)
                if isinstance(secondary, list):
                    for x in secondary:
                        if isinstance(x, str):
                            total_karakter += len(x)
                            code, panjang = \
                                catat_code_distinct(x)
                            if code not in label_cacat:
                                label_cacat.add(code)
                                tambah_estimasi_label(panjang)
                if total_karakter > MAX_TOTAL_STRING_CHARS:
                    raise InputError(
                        f"input: total karakter string cacat "
                        f"melebihi batas {MAX_TOTAL_STRING_CHARS} "
                        f"(kerja per karakter global ber-cap)")
    bundles = []
    for k, b in enumerate(bundles_raw):
        konteks = f"bundles[{k}]"
        if not isinstance(b, dict):
            raise InputError(f"{konteks}: harus objek")
        _tolak_kunci_asing(b, _BUNDLE_KEYS, konteks)
        if "gold" not in b or "predicted" not in b:
            raise InputError(f"{konteks}: wajib ada gold + predicted")
        bundle_id = b.get("bundle_id")
        if bundle_id is not None:
            bundle_id = _str_nonempty(bundle_id,
                                      f"{konteks}.bundle_id")
        bundle_baru = {
            "bundle_id": bundle_id,
            "gold": _validasi_sisi(b["gold"], f"{konteks}.gold", "gold"),
            "predicted": _validasi_sisi(b["predicted"],
                                        f"{konteks}.predicted", "pred"),
        }
        bundle_baru["digest_isi"] = _digest_isi_bundle(bundle_baru)
        bundles.append(bundle_baru)
    eksplisit = [b["bundle_id"] for b in bundles
                 if b["bundle_id"] is not None]
    if len(set(eksplisit)) != len(eksplisit):
        raise InputError(
            f"bundles: bundle_id duplikat "
            f"{_ringkas_duplikat(eksplisit)}")
    # Bundle_id otomatis sama seperti id cacat (EGM7 B3):
    # menghindari tabrakan eksplisit "bundle-2" dan bebas urutan
    # input — bundle tanpa id diurutkan digest isi kanonisnya
    # (multiset cacat kedua sisi tanpa id; EGM8: digest, bukan
    # tuple isi panjang yang perbandingannya sebanding ukuran
    # bundle per perbandingan sort) lalu diberi nomor terkecil
    # yang belum dipakai.
    terpakai = set(eksplisit)
    nomor = 1
    for bundle in sorted(
            (b for b in bundles if b["bundle_id"] is None),
            key=lambda b: b["digest_isi"]):
        while f"bundle-{nomor}" in terpakai:
            nomor += 1
        bundle["bundle_id"] = f"bundle-{nomor}"
        terpakai.add(bundle["bundle_id"])
        nomor += 1
    total_cacat = sum(len(b["gold"]) + len(b["predicted"])
                      for b in bundles)
    if total_cacat > MAX_TOTAL_DEFECTS:
        raise InputError(
            f"input: {total_cacat} cacat total melebihi batas "
            f"{MAX_TOTAL_DEFECTS} (kerja matching total ber-cap)")
    # EGM15: estimasi total laporan = batas atas panjang
    # serialisasi JSON compact laporan (label kanonis +
    # per_code + parameters + string mentah berbobot
    # repetisi + kept_id terpanjang x jumlah prediksi +
    # overhead struktural/span/float longgar per cacat dan
    # per bundle). CLI memakainya memilih encode: <= cap
    # keluaran dumps C sekali jalan terbukti <= cap, di
    # atasnya streaming ber-cap berhenti di cap. Estimasi
    # ini sendiri tidak menolak apa pun (penolakan label/
    # per_code di pra-pindai di atas); kelebihan estimasi
    # hanya memilih jalur streaming yang lebih lambat.
    total_pred = sum(len(b["predicted"]) for b in bundles)
    estimasi_laporan = (
        estimasi_parameters + estimasi_label
        + estimasi_per_code_total + estimasi_mentah
        + maks_id_pred * total_pred
        + 168 * total_cacat + 384 * len(bundles)
        + sum(_panjang_cache(b["bundle_id"]) + 3
              for b in bundles))

    return {"bundles": bundles, "canon": canon,
            "estimasi_laporan": estimasi_laporan,
            "equivalence_classes": norm_classes,
            "specificity": specificity,
            "precedence_pairs": precedence_pairs,
            "precedence_closure": precedence_closure,
            "precedence_ancestors": precedence_ancestors,
            "precedence_audit": precedence_audit,
            "alpha": alpha, "iou_threshold": ambang,
            # Ambang sebagai Fraction desimal yang dimaksud pemanggil
            # (0,1 = 1/10, bukan float binernya) untuk perbandingan
            # IoU eksak atas span raksasa.
            "iou_threshold_fraction": Fraction(str(ambang))}


def _pindai_token_json(data, cap=MAX_JSON_STRUCTURAL_TOKENS,
                       cap_entri=MAX_JSON_OBJECT_ENTRIES):
    """Hitung token struktural + entri objek JSON pra-parse.

    EGM13 B2 + EGM14 B1: dipanggil atas byte mentah SEBELUM
    json.loads agar amplifikasi memori parse (10 juta []
    30 MB -> RSS 814 MB; objek 2,2 juta entri k:v yang
    token strukturalnya pas di bawah cap -> dict raksasa
    RSS 729 MB) ditolak fail-closed exit 2 sebelum satu
    objek pun dibangun. Token struktural ({ [ ,) ber-cap
    `cap`, kolon di luar string (= entri objek k:v)
    ber-cap tersendiri `cap_entri` terkalibrasi kebutuhan
    sah maksimum. Jalur cepat: hitungan mentah bytes.count
    (C) atas seluruh data — bila keduanya <= cap masing-
    masing, hitungan di luar string pasti <= cap juga
    (nilai kembali jalur cepat adalah batas atas mentah
    token struktural, bukan hitungan persis; pemanggil
    hanya memakai keputusan cap-nya). Hanya bila salah
    satu hitungan mentah melewati cap-nya (kurung/koma/
    kolon di dalam string ikut terhitung) segmen di luar
    string dihitung persis:
    lompat antar tanda kutip dengan bytes.find + paritas
    backslash sebelum kutip penutup (kutip ter-escape tidak
    menutup string), segmen luar dihitung bytes.count
    ber-batas awal/akhir tanpa menyalin, dan berhenti
    begitu total melewati cap. String tak tertutup: sisa
    data dianggap di dalam string (JSON-nya sendiri akan
    ditolak parser exit 2). Memori tambahan O(1) di luar
    byte input yang sudah ber-cap. EGM15 minor: segmen
    luar pendek (<= 16 byte, bentuk umum antar string
    kecil) dihitung langsung per byte tanpa empat panggilan
    bytes.count, dan run backslash panjang sebelum kutip
    dihitung jendela membesar + rstrip C — loop Python per
    byte lama atas run 20 juta backslash 1,7 detik, kini
    ~0,1 detik; run 1 (kutip ter-escape umum) tetap jalur
    cepat dua cek byte.
    """
    mentah = (data.count(b"{") + data.count(b"[")
              + data.count(b","))
    if mentah <= cap and data.count(b":") <= cap_entri:
        return mentah
    total = 0
    total_entri = 0
    pos = 0
    n = len(data)
    find = data.find
    count = data.count
    while pos < n:
        kutip = find(b'"', pos)
        akhir_segmen = n if kutip < 0 else kutip
        if akhir_segmen > pos:
            if akhir_segmen - pos <= 16:
                for c in data[pos:akhir_segmen]:
                    if c == 123 or c == 91 or c == 44:
                        total += 1
                    elif c == 58:
                        total_entri += 1
            else:
                total += (count(b"{", pos, akhir_segmen)
                          + count(b"[", pos, akhir_segmen)
                          + count(b",", pos, akhir_segmen))
                total_entri += count(
                    b":", pos, akhir_segmen)
            if total > cap:
                raise InputError(
                    f"JSON: token struktural (kurung/koma di "
                    f"luar string) melebihi batas {cap} "
                    f"(elemen/kunci JSON terlalu banyak untuk "
                    f"di-parse dalam memori terbatas — pecah "
                    f"bundle atau kurangi cacat/label)")
            if total_entri > cap_entri:
                raise InputError(
                    f"JSON: entri objek (kolon di luar "
                    f"string) melebihi batas {cap_entri} "
                    f"(entri k:v JSON terlalu banyak untuk "
                    f"di-parse dalam memori terbatas — pecah "
                    f"bundle atau kurangi cacat/specificity)")
        if kutip < 0:
            break
        # Cari kutip penutup: kutip yang didahului backslash
        # berjumlah ganjil ter-escape, bukan penutup.
        j = kutip + 1
        pos = n
        while True:
            tutup = find(b'"', j)
            if tutup < 0:
                break
            if data[tutup - 1] != 92:
                pos = tutup + 1
                break
            if tutup - 2 <= kutip or data[tutup - 2] != 92:
                # Run tepat 1 backslash: kutip ter-escape.
                j = tutup + 1
                continue
            # Run >= 2: hitung paritasnya dengan jendela
            # membesar ke belakang + rstrip C (EGM15 minor;
            # loop per byte lama sebanding panjang run).
            # Jendela yang seluruhnya backslash diperluas;
            # jendela berisi byte lain menutup run di dalam
            # jendela itu, jadi total salinan O(panjang run)
            # kerja C dan run antar kutip saling lepas.
            backslash = 0
            akhir_run = tutup
            ukuran = 64
            while akhir_run > kutip + 1:
                awal = akhir_run - ukuran
                if awal < kutip + 1:
                    awal = kutip + 1
                potong = data[awal:akhir_run]
                sisa = potong.rstrip(b"\\")
                backslash += len(potong) - len(sisa)
                if sisa:
                    break
                akhir_run = awal
                ukuran *= 8
            if backslash % 2 == 0:
                pos = tutup + 1
                break
            j = tutup + 1
    return total


def load_json_file(path, batas_waktu=None):
    """Baca berkas JSON; kunci duplikat di level mana pun ditolak.

    json.loads bawaan diam-diam mengambil nilai terakhir untuk kunci
    duplikat — di sini itu input rusak (fail-closed), bukan ditolerir.
    NaN/Infinity (bukan JSON sah) juga ditolak.

    EGM12 B2: cap byte ditegakkan pada BACA biner terbatas
    (total paling banyak MAX_INPUT_BYTES + 1 byte), bukan
    st_size — berkas khusus ber-st_size 0 melewati cek ukuran
    lama: symlink ke /dev/zero dibaca read_text tanpa batas
    sampai MemoryError exit 1, FIFO tanpa penulis menggantung
    di open/read. Kini os.open O_NONBLOCK (FIFO tanpa penulis
    yang sudah membuka langsung EOF exit 2, bukan hang —
    penulis yang baru datang belakangan tidak ditunggu,
    fail-closed; FIFO yang penulisnya sudah membuka tetap
    dibaca sampai EOF lewat select saat datanya belum tiba,
    ber-timeout baca total MAX_INPUT_READ_TIMEOUT_SECONDS
    EGM15 — penulis yang membuka lalu diam/menetes tanpa
    EOF dulu menggantung selamanya di select tanpa timeout,
    kini InputError exit 2 lewat batas itu; `batas_waktu`
    hanya untuk self-test) dan
    akumulasi berhenti begitu total melewati cap -> InputError
    exit 2 dengan memori terbatas cap + 1 byte. EGM13 B2 +
    EGM14 B1: sesudah byte terbaca, token struktural DAN
    entri objek (kolon) dipra-pindai (_pindai_token_json)
    sebelum decode/parse — amplifikasi elemen maupun
    entri k:v JSON ditolak sebelum objeknya dibangun.
    """
    try:
        fd = os.open(path, os.O_RDONLY
                     | getattr(os, "O_NONBLOCK", 0)
                     | getattr(os, "O_BINARY", 0))
    except OSError as exc:
        raise InputError(
            f"berkas tidak bisa dibaca: "
            f"{_potong_teks(str(exc))}") from exc
    potongan = []
    total = 0
    if batas_waktu is None:
        batas_waktu = MAX_INPUT_READ_TIMEOUT_SECONDS
    tenggat = time.monotonic() + batas_waktu
    try:
        while total <= MAX_INPUT_BYTES:
            try:
                chunk = os.read(
                    fd, min(1024 * 1024,
                            MAX_INPUT_BYTES + 1 - total))
            except BlockingIOError:
                # FIFO/pipe berpenulis yang datanya belum tiba:
                # tunggu data/EOF (semantik aliran), bukan
                # potong jadi JSON rusak, tetapi hanya sampai
                # tenggat baca total (EGM15 minor: select
                # tanpa timeout dulu menggantung selamanya
                # pada penulis yang membuka lalu diam).
                # FIFO TANPA penulis tidak sampai sini —
                # read-nya EOF b"" di atas.
                sisa = tenggat - time.monotonic()
                if sisa <= 0 or not select.select(
                        [fd], [], [], sisa)[0]:
                    raise InputError(
                        f"berkas tidak selesai dibaca dalam "
                        f"{batas_waktu:g} detik (FIFO/pipe "
                        f"berpenulis tanpa data/EOF — timeout "
                        f"baca fail-closed, bukan hang)")
                continue
            if not chunk:
                break
            potongan.append(chunk)
            total += len(chunk)
    except OSError as exc:
        raise InputError(
            f"berkas tidak bisa dibaca: "
            f"{_potong_teks(str(exc))}") from exc
    finally:
        os.close(fd)
    if total > MAX_INPUT_BYTES:
        raise InputError(
            f"berkas melebihi batas {MAX_INPUT_BYTES} byte "
            f"(dibaca terbatas {MAX_INPUT_BYTES + 1} byte; "
            f"ukuran st_size tidak dipercaya)")
    data = b"".join(potongan)
    del potongan  # bebaskan salinan chunk sebelum pra-pindai
    _pindai_token_json(data)
    try:
        teks = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise InputError(
            f"berkas bukan UTF-8 sah: "
            f"{_potong_teks(str(exc))}") from exc

    def _tanpa_duplikat(pairs):
        obj = {}
        for kunci, nilai in pairs:
            if kunci in obj:
                raise InputError(
                    f"kunci JSON duplikat: "
                    f"{_ringkas_nilai(kunci)}")
            obj[kunci] = nilai
        return obj

    def _konstanta_terlarang(nama):
        raise InputError(
            f"konstanta JSON tak sah: {_ringkas_nilai(nama)}")

    try:
        return json.loads(teks, object_pairs_hook=_tanpa_duplikat,
                          parse_constant=_konstanta_terlarang)
    except InputError:
        raise
    except RecursionError:
        # Nesting JSON ekstrem (mis. 100 ribu '[') menabrak
        # batas rekursi decoder — input rusak fail-closed
        # exit 2, bukan crash exit 1 (EGM7 B4).
        raise InputError(
            "JSON rusak: nesting terlalu dalam") from None
    except ValueError as exc:
        raise InputError(
            f"JSON rusak: {_potong_teks(str(exc))}") from exc


# ---------------------------------------------------------------- pencocokan

def iou(span_a, span_b):
    """IoU dua span inklusif [awal, akhir] sebagai Fraction eksak.

    Float akan membulatkan IoU span raksasa yang tepat di bawah
    ambang menjadi tepat ambang (mis. big/(2*big+2) terbaca 0,5);
    Fraction mempertahankan urutan eksaknya untuk perbandingan
    >= ambang. Konversi float hanya untuk biaya/laporan.
    """
    if span_a == span_b:
        return Fraction(1)
    inter = max(0, min(span_a[1], span_b[1]) - max(span_a[0], span_b[0]) + 1)
    union = (span_a[1] - span_a[0] + 1) + (span_b[1] - span_b[0] + 1) - inter
    return Fraction(inter, union) if union else Fraction(0)


def _label_kanonis(defect, canon):
    """(primary kanonis, himpunan label kanonis) — secondary yang
    ekuivalen dengan primary menyatu jadi satu code."""
    if not canon:
        labels = set(defect["secondary"])
        labels.add(defect["primary"])
        return defect["primary"], labels
    primary = canon.get(defect["primary"], defect["primary"])
    labels = {primary}
    for s in defect["secondary"]:
        labels.add(canon.get(s, s))
    return primary, labels


def _bobot_label_global(bundles, canon):
    """Bobot akuntansi global per code kanonis.

    Kembalikan {code: (reward_tp, penalti_fp)} sebagai Fraction eksak
    dari total kemunculan mentah code di semua prediksi/gold semua
    bundle: reward = 0,4/(P_c+G_c) (marginal macro-F1 code itu,
    diskalakan), penalti FP slot supresi = 0,2/(P_c+G_c). Code yang
    hanya muncul di satu sisi tetap berbobot (penalti sampah baru
    P_c+G_c=1 adalah yang terbesar).
    """
    total = {}
    for bundle in bundles:
        for sisi in ("predicted", "gold"):
            for defect in bundle[sisi]:
                for code in _label_kanonis(defect, canon)[1]:
                    total[code] = total.get(code, 0) + 1
    # Bobot hanya bergantung penyebut P_c+G_c: cache per
    # penyebut agar 640 ribu code berbeda tidak membangun
    # 1,28 juta Fraction pembagian (EGM8 fase label).
    cache_penyesbut = {}
    bobot = {}
    for code, penyebut in total.items():
        nilai = cache_penyesbut.get(penyebut)
        if nilai is None:
            nilai = (Fraction(2, 5) / penyebut,
                     Fraction(1, 5) / penyebut)
            cache_penyesbut[penyebut] = nilai
        bobot[code] = nilai
    return bobot


def _biaya_label(pred, gold, canon, bobot, info_pred=None,
                 info_gold=None):
    """Biaya label pasangan, atau None bila tak ada label ekuivalen.

    Tingkat primary (0 / 0,25 / 0,5) DIKURANGI reward TP label
    irisan berbobot global. Bukan penalti symmetric-difference:
    |XOR| menyamakan kurang-secondary (FN) dengan lengkap+sampah
    (FP), padahal akuntansi globalnya beda — sampah FP di kedua
    pilihan, label lengkap yang kalah jadi FP+FN. Yang dibayar
    matching adalah TP yang diraih; nama label sampah tidak masuk
    biaya sama sekali.
    """
    p_primary, p_labels = info_pred or _label_kanonis(pred, canon)
    g_primary, g_labels = info_gold or _label_kanonis(gold, canon)
    irisan = p_labels & g_labels
    if not irisan:
        return None
    if p_primary == g_primary:
        tingkat = 0.0
    elif p_primary in g_labels or g_primary in p_labels:
        tingkat = 0.25
    else:
        tingkat = 0.5
    # Jumlah reward berpenyebut terbatas bit (EGM11 B3):
    # irisan 64 code berhitungan prima dulu berpenyebut
    # ~850 bit per cache-miss, dibebankan hanya 3x label.
    reward = _jumlah_fraction_terbatas(
        bobot[code][0] for code in sorted(irisan))
    return tingkat - float(reward)


def _kunci_kanonis(defect, canon=None):
    """Urutan kanonis cacat: permutasi input tidak mengubah matching,
    supresi, maupun urutan laporan. Sengaja TANPA nama
    primary/secondary: nama label (termasuk label sampah) tidak
    boleh memutus seri. Jumlah label adalah fitur struktural
    invarian renaming, jadi ia mendahului id — id (apalagi id
    otomatis posisional untuk cacat tanpa id) hanya pemutus seri
    terakhir antara cacat yang strukturnya pun identik."""
    jumlah_label = len(_label_kanonis(defect, canon or {})[1])
    return (defect["file"], defect["span"], not defect["blocker"],
            jumlah_label, defect["id"])


def _ukuran_kelas(canon):
    """Ukuran kelas ekuivalensi per wakil, eksak.

    canon memetakan SETIAP anggota (termasuk wakil) ke wakil,
    jadi hitungan nilai canon adalah ukuran kelasnya persis —
    menambah 1 lagi untuk wakil adalah off-by-one (EGM7 M3:
    kelas 2 anggota terbaca 3, kelas tunggal default 1).
    """
    ukuran = {}
    for wakil in canon.values():
        ukuran[wakil] = ukuran.get(wakil, 0) + 1
    return ukuran


def _turunan_precedence(ancestors):
    """Descendant (kedalaman <= dmax) per generik, terurut."""
    turunan = {}
    for spesifik, generiks in ancestors.items():
        for generik in generiks:
            turunan.setdefault(generik, []).append(spesifik)
    return {generik: tuple(sorted(spesifiks))
            for generik, spesifiks in turunan.items()}


def _fitur_kode(code, specificity, bobot):
    """Fitur renaming-invarian satu code: specificity
    tertransformasi + reward kemunculan globalnya."""
    spec = specificity.get(code, 0.0)
    return (Fraction(spec / (1.0 + spec)) if spec > 0
            else Fraction(0),
            (bobot or {}).get(code, _BOBOT_DEFAULT)[0])


def _tanda_struktural(defect, canon, specificity, ancestors,
                      keturunan, bobot, ukuran_kelas,
                      turunan=None, anggota_kelas=None,
                      cache_fitur=None, cache_tanda=None):
    """Tanda tangan struktural cacat TANPA id dan TANPA nama label.

    Fitur invarian renaming label konsisten + permutasi input:
    berkas, span, blocker, jumlah label, specificity primary,
    jumlah + fitur (specificity/reward) ancestor/descendant
    precedence kedalaman <= dmax, ukuran + fitur anggota kelas
    ekuivalensi primary, dan multiset reward label (penyebut
    kemunculan globalnya). Hitungan ancestor/descendant saja
    tidak cukup (EGM7 B2: relasi internal berbeda dengan
    hitungan sama membalik skor saat pool jenuh) — fitur
    relasinya ikut. Seri yang tersisa sesudah manfaat +
    komposisi manfaat diputus isi label (primary/secondary)
    sebagai pemutus bebas-urutan terakhir di sort kanonis,
    bukan id posisional. Multiset fitur/reward masuk tanda
    sebagai digest berukuran tetap (EGM8): tuple fitur
    ancestor/kelas bisa ribuan elemen dan tuple reward 64
    Fraction — perbandingan sort atas tuple itu sebanding
    panjangnya per perbandingan, kerja faktor label/relasi
    tak terbebankan. Digest tetap invarian renaming/permutasi;
    urutan digest bukan urutan leksikografis multisetnya.
    """
    if cache_tanda is not None and id(defect) in cache_tanda:
        return cache_tanda[id(defect)]
    primary, labels = _label_kanonis(defect, canon)
    spec = specificity.get(primary, 0.0)
    reward = _digest_multiset_fraction(
        bobot.get(code, _BOBOT_DEFAULT)[0] for code in labels)
    # Fitur relasi per primary di-cache pemanggil: primary yang
    # sama berulang di banyak cacat/bundle, ancestor-nya bisa
    # ribuan — membangun tuple terurutnya per cacat kuadratik.
    # Total konstruksi fitur atas primary berbeda terikat
    # closure precedence + anggota kelas (ber-cap).
    if cache_fitur is not None and primary in cache_fitur:
        fitur_ancestor, fitur_turunan, fitur_kelas = \
            cache_fitur[primary]
    else:
        fitur_ancestor = _digest_objek(tuple(sorted(
            _fitur_kode(code, specificity, bobot)
            for code in ancestors.get(primary, ()))))
        fitur_turunan = _digest_objek(tuple(sorted(
            _fitur_kode(code, specificity, bobot)
            for code in (turunan or {}).get(primary, ()))))
        fitur_kelas = _digest_objek(tuple(sorted(
            _fitur_kode(code, specificity, bobot)
            for code in (anggota_kelas or {}).get(primary, ()))))
        if cache_fitur is not None:
            cache_fitur[primary] = (fitur_ancestor, fitur_turunan,
                                    fitur_kelas)
    tanda = (defect["file"], defect["span"], not defect["blocker"],
             len(labels), -Fraction(spec / (1.0 + spec))
             if spec > 0 else Fraction(0),
             -len(ancestors.get(primary, ())), fitur_ancestor,
             -keturunan.get(primary, 0), fitur_turunan,
             -ukuran_kelas.get(primary, 1), fitur_kelas, reward)
    if cache_tanda is not None:
        cache_tanda[id(defect)] = tanda
    return tanda


def _keturunan_precedence(ancestors):
    """Jumlah descendant (kedalaman <= dmax) per generik, sekali.

    Dihitung sekali per input oleh score_input: membangunnya per
    bundle membuat kerja closure x jumlah bundle (65536 x 2048
    adversarial) padahal ancestors tidak berubah antar bundle.
    """
    keturunan = {}
    for generiks in ancestors.values():
        for generik in generiks:
            keturunan[generik] = keturunan.get(generik, 0) + 1
    return keturunan


def _canonical_sort_dedup_findings(predicted, gold, canon,
                                   specificity, ancestors, bobot,
                                   keturunan=None, turunan=None,
                                   anggota_kelas=None,
                                   ukuran_kelas=None,
                                   cache_fitur=None,
                                   cache_tanda=None):
    """Sort kanonis + dedup temuan eksak sebelum scoring (EGM6).

    Kembalikan (predicted, gold, layak_pred, layak_gold,
    kunci_pred, kunci_gold, peringkat_pred, peringkat_gold): kedua sisi terurut tanda tangan
    struktural lalu isi label (primary, secondary — pemutus
    bebas-urutan; id hanya sesudah isi identik, yang berarti
    temuan eksak sama), layak_* = indeks wakil tiap kelompok
    temuan EKSAK identik (berkas, span, blocker, primary,
    himpunan secondary sama persis), kunci_* = (tanda
    struktural, primary, digest secondary) sejajar daftar
    terurut, dan peringkat_* = peringkat kunci terkompresi
    (kunci identik berbagi peringkat) untuk digit seri
    matching — dihitung dari daftar terurut, bukan
    sorted(set(kunci)) yang perbandingannya mengulang kerja
    sort. Id posisional/eksplisit
    tidak lagi memutus seri antar isi berbeda (EGM7 B1):
    permutasi input tidak mengubah urutan kanonis.
    Dedup ini BUKAN dedup buta pra-matching ronde 1: hanya
    temuan yang identik persis yang berbagi satu slot matching
    (kapasitas unit per temuan ground-truth dan per prediksi —
    duplikat eksak tidak bisa mencocokkan dua gold identik
    menjadi dua TP, dan satu prediksi tidak mencocokkan dua
    gold). Duplikat non-wakil tetap ada di daftar: ia tetap
    bisa ter-suppress pasca-matching, dan bila tidak, tetap FP
    (prediksi) / FN (gold) penuh — akuntansi tidak dimakan
    dedup, hanya kapasitas matchingnya yang unit. Cacat berbeda
    ber-span sama (kode/secondary/blocker beda) tidak pernah
    ter-dedup.
    """
    if keturunan is None:
        keturunan = _keturunan_precedence(ancestors)
    if ukuran_kelas is None:
        ukuran_kelas = _ukuran_kelas(canon)
    if turunan is None:
        turunan = _turunan_precedence(ancestors)
    if anggota_kelas is None:
        anggota_kelas = {}
        for code, wakil in canon.items():
            anggota_kelas.setdefault(wakil, []).append(code)
    if cache_fitur is None:
        cache_fitur = {}

    def siapkan(defects):
        berpasangan = [
            ((_tanda_struktural(d, canon, specificity, ancestors,
                                keturunan, bobot, ukuran_kelas,
                                turunan, anggota_kelas,
                                cache_fitur, cache_tanda),
              d["primary"],
              _digest_objek(tuple(d["secondary"]))), d)
            for d in defects]
        berpasangan.sort(key=lambda pasangan: (pasangan[0],
                                               pasangan[1]["id"]))
        terurut = [d for _kunci, d in berpasangan]
        kunci = [k for k, _d in berpasangan]
        layak = set()
        terlihat = set()
        peringkat = []
        for i, d in enumerate(terurut):
            # Tanda eksak MENTAH: primary ekuivalen tetapi
            # berbeda (K-DOC-01 vs K-DOC-02) bisa dua cacat
            # berbeda ber-span sama (P1) — bukan duplikat eksak.
            # Digest secondary kunci[i][2] menggantikan tuple
            # secondary (hash tuple 63 string per cacat).
            tanda_eksak = (d["file"], d["span"], d["blocker"],
                           d["primary"], kunci[i][2])
            if tanda_eksak not in terlihat:
                terlihat.add(tanda_eksak)
                layak.add(i)
            if i == 0 or kunci[i] != kunci[i - 1]:
                peringkat.append(
                    peringkat[-1] + 1 if peringkat else 0)
            else:
                peringkat.append(peringkat[-1])
        return terurut, layak, kunci, peringkat

    (pred_terurut, layak_pred, kunci_pred,
     peringkat_pred) = siapkan(predicted)
    (gold_terurut, layak_gold, kunci_gold,
     peringkat_gold) = siapkan(gold)
    return (pred_terurut, gold_terurut, layak_pred, layak_gold,
            kunci_pred, kunci_gold, peringkat_pred, peringkat_gold)


def _relasi_internal_bundle(bundle, canon, ancestors, bobot,
                            ambang_fraction, turunan=None,
                            anggaran=None):
    """Multiset relasi internal bundle, renaming-invarian.

    Relasi yang menentukan hasil di dalam bundle: pasangan
    prediksi-gold yang layak cocok (tingkat primary, IoU,
    digest reward irisan, blocker, jumlah label) dan pasangan
    generik->induk yang layak supresi (alasan ekuivalensi/
    precedence, IoU, blocker, jumlah label, digest reward
    secondary generik, secondary duplikat/calon TP). Tanda
    bundle lama hanya menghitung ancestor/descendant per
    cacat: dua bundle berhitungan sama tetapi relasi
    internalnya beda (generik blocker menempel kandidat A di
    satu bundle, kandidat B di bundle lain) seri, dan saturasi
    pool anggaran global membalik skor mengikuti permutasi
    bundle tanpa bundle_id (EGM7 B2).

    EGM8: estimasi kerja relasi (posting indeks label +
    iterasi turunan primary berbeda + pasangan kandidat
    supresi + entri relasi + irisan label per pasangan tanda
    tangan berbeda + sort entri) dibebankan ke pool relasi
    GLOBAL seluruh input SEBELUM relasi dibangun — cap
    potensial 100 ribu per bundle lama ber-reset mengikuti
    jumlah bundle dan faktor label irisan/reward-nya tak
    dibebankan. Di atas sisa pool ringkasannya penanda ukuran
    saja (deterministik bebas urutan; alokasi pool oleh
    pemanggil dalam urutan digest isi bundle agar permutasi
    tidak mengubah bundle mana yang terdegradasi) dan digest
    isi bundle di _tanda_bundle yang memutus urutan proses.
    Reward irisan/secondary masuk sebagai digest (tuple reward
    64 Fraction per entri membuat sort relasi sebanding faktor
    label per perbandingan) dan di-cache per pasangan tanda
    tangan label; reward secondary dihitung sekali per
    prediksi, bukan per relasi.

    EGM9 B1: daftar kandidat supresi per primary dulu dibangun
    SEBELUM estimasi dicek ke pool dan degradasi tidak
    mengonsumsi pool — precedence [A{i}, B] (i<500) dengan
    500 prediksi A{i} + 500 B per bundle membangun 250.500
    tuple kandidat per bundle, lalu terdegradasi penanda
    ukuran dengan pool utuh, berulang 99 bundle = 8,4 detik.
    Kini pasangan_supresi diestimasi dari agregat hitungan
    primary (Σ jumlah x Σ hitungan primary+turunannya, tanpa
    daftar kandidat), degradasi membebankan/menghabiskan sisa
    pool relasi (alokasi urutan digest isi pemanggil, jadi
    permutasi bundle tidak mengubah bundle mana yang
    terdegradasi), pool habis langsung penanda ukuran tanpa
    konstruksi apa pun, dan daftar kandidat hanya dibangun
    sesudah estimasi lolos + dibebankan (entri konstruksinya
    <= pasangan_supresi yang sudah dibebankan).

    EGM10 B1 (audit konsistensi pola matching): irisan label
    relasi dulu dibebankan pasangan_sig x rata_label —
    rata-rata yang sama yang ditarik turun filler 1-label,
    padahal digest Fraction irisan aktual sebanding label
    pasangan tanda tangannya sendiri. Kini estimasi dasar
    (posting/pasangan/entri/sort) dicek + dibebankan sebelum
    tanda tangan dibangun, lalu tiap cache-miss irisan
    prediksi-gold, irisan secondary-induk, dan digest
    reward secondary dibebankan 3 x min(label kedua sisi)
    (digest secondary: 3 x jumlah secondary-nya) SEBELUM
    irisan/digest itu dibangun; melewati sisa pool =
    degradasi penanda ukuran + pool habis (kerja yang sudah
    terlanjur dibangun sebanding pool yang terbebankan).
    Rata-rata label tidak dipakai lagi di jalur ini.
    """
    if anggaran is None:
        anggaran = _anggaran_global_baru()
    predicted = bundle["predicted"]
    gold = bundle["gold"]
    if not predicted:
        return (0, ())
    if anggaran["relasi"] <= 0:
        return (1, len(predicted), len(gold))
    info_pred = [_label_kanonis(d, canon) for d in predicted]
    info_gold = [_label_kanonis(d, canon) for d in gold]
    gold_per_label = {}
    for j, (_primary, labels) in enumerate(info_gold):
        for code in labels:
            gold_per_label.setdefault(code, []).append(j)
    pred_per_kanonis = {}
    for i, (primary, _labels) in enumerate(info_pred):
        pred_per_kanonis.setdefault(primary, []).append(i)
    if turunan is None:
        turunan = _turunan_precedence(ancestors)
    # --- Estimasi kerja sebelum enumerasi relasi dibangun.
    posting_total = 0
    for _primary, labels in info_pred:
        posting_total += sum(len(gold_per_label.get(code, ()))
                             for code in labels)
    hitung_primary = {}
    for primary, _labels in info_pred:
        hitung_primary[primary] = hitung_primary.get(primary, 0) + 1
    # Iterasi turunan per primary berbeda sendiri adalah kerja:
    # primary dengan 8000 descendant di 2048 bundle dulu
    # membangun set kandidatnya per prediksi per bundle.
    kerja_turunan = sum(len(turunan.get(primary, ()))
                        for primary in hitung_primary)
    if kerja_turunan > anggaran["relasi"]:
        # Degradasi dibebankan ke pool (EGM9 B1): sisa pool
        # habis, bundle berikutnya langsung penanda ukuran
        # tanpa mengulang konstruksi/estimasi yang sama.
        anggaran["relasi"] = 0
        return (1, len(predicted), len(gold))
    # Pasangan supresi dari agregat hitungan saja (EGM9 B1):
    # len(kandidat[primary]) persis hitungan primary itu
    # sendiri + hitungan tiap turunannya — daftar kandidatnya
    # TIDAK dibangun sebelum estimasi lolos pool di bawah.
    pasangan_supresi = 0
    for primary, jumlah in hitung_primary.items():
        len_kandidat = jumlah + sum(
            hitung_primary.get(code, 0)
            for code in turunan.get(primary, ()))
        pasangan_supresi += jumlah * len_kandidat
    # Batas bawah estimasi (posting + kerja_turunan +
    # pasangan + 4x entri_atas >= pasangan): bila itu saja di
    # atas sisa pool, degradasi tanpa konstruksi tanda tangan.
    if posting_total + kerja_turunan \
            + 5 * pasangan_supresi > anggaran["relasi"]:
        anggaran["relasi"] = 0
        return (1, len(predicted), len(gold))
    entri_pg = min(len(predicted) * len(gold), posting_total)
    entri_atas = entri_pg + pasangan_supresi
    # Estimasi dasar tanpa irisan (EGM10 B1): dicek +
    # dibebankan SEBELUM tanda tangan label dibangun.
    # Irisan/digest per pasangan tanda tangan aktual
    # dibebankan per unit di bawah (3 x min label kedua
    # sisi) — bukan pasangan_sig x rata-rata label bundle,
    # yang ditarik turun filler 1-label padahal pasangan
    # ber-64 label membayar digest Fraction 63 label.
    estimasi_dasar = (posting_total + pasangan_supresi
                      + kerja_turunan + entri_atas * 4
                      + entri_atas
                      * max(1, entri_atas.bit_length()))
    if estimasi_dasar > anggaran["relasi"]:
        anggaran["relasi"] = 0
        return (1, len(predicted), len(gold))
    anggaran["relasi"] -= estimasi_dasar

    def bebankan_irisan_relasi(jumlah):
        # True = lolos + terbebankan; False = degradasi
        # penanda ukuran + pool habis (EGM9/EGM10), irisan/
        # digest unit ini TIDAK dibangun.
        if jumlah > anggaran["relasi"]:
            anggaran["relasi"] = 0
            return False
        anggaran["relasi"] -= jumlah
        return True

    sig_pred = {}
    sig_id_pred = []
    for _primary, labels in info_pred:
        kunci_sig = frozenset(labels)
        sig_id_pred.append(sig_pred.setdefault(kunci_sig,
                                               len(sig_pred)))
    sig_gold = {}
    sig_id_gold = []
    for _primary, labels in info_gold:
        kunci_sig = frozenset(labels)
        sig_id_gold.append(sig_gold.setdefault(kunci_sig,
                                               len(sig_gold)))
    sec_kanonis = [frozenset(canon.get(x, x)
                             for x in d["secondary"])
                   for d in predicted]
    sig_sec = {}
    sig_id_sec = [sig_sec.setdefault(sec, len(sig_sec))
                  for sec in sec_kanonis]
    # Daftar kandidat baru dibangun di sini (EGM9 B1): total
    # entrinya <= pasangan_supresi yang sudah dibebankan.
    kandidat_per_primary = {}
    for primary in hitung_primary:
        kandidat = []
        for code in (primary,) + tuple(turunan.get(primary, ())):
            kandidat.extend((j, code)
                            for j in pred_per_kanonis.get(code, ()))
        kandidat_per_primary[primary] = kandidat

    def reward_digest(codes):
        return _digest_multiset_fraction(
            (bobot or {}).get(code, _BOBOT_DEFAULT)[0]
            for code in codes)

    cache_reward_irisan = {}
    cache_sec = {}
    cache_iou = {}

    def iou_cache(span_a, span_b):
        kunci = (span_a, span_b)
        hasil = cache_iou.get(kunci)
        if hasil is None:
            hasil = iou(span_a, span_b)
            cache_iou[kunci] = hasil
        return hasil
    # Digest reward secondary malas: hanya prediksi yang
    # benar-benar membentuk relasi supresi yang membayarnya
    # (dulu semua prediksi x 63 label walau relasinya kosong).
    reward_secondary = [None] * len(predicted)
    relasi = []
    pasangan_pg = set()
    for i, (_primary, labels) in enumerate(info_pred):
        for code in labels:
            for j in gold_per_label.get(code, ()):
                pasangan_pg.add((i, j))
    for i, j in pasangan_pg:
        pred, g = predicted[i], gold[j]
        if pred["file"] != g["file"]:
            continue
        tumpang = iou_cache(pred["span"], g["span"])
        if tumpang < ambang_fraction:
            continue
        p_primary, p_labels = info_pred[i]
        g_primary, g_labels = info_gold[j]
        if p_primary == g_primary:
            tingkat = 0
        elif p_primary in g_labels or g_primary in p_labels:
            tingkat = 1
        else:
            tingkat = 2
        kunci_cache = (sig_id_pred[i], sig_id_gold[j])
        digest_irisan = cache_reward_irisan.get(kunci_cache)
        if digest_irisan is None:
            if not bebankan_irisan_relasi(
                    3 * min(len(p_labels), len(g_labels))):
                return (1, len(predicted), len(gold))
            digest_irisan = reward_digest(p_labels & g_labels)
            cache_reward_irisan[kunci_cache] = digest_irisan
        relasi.append((0, tingkat, tumpang, digest_irisan,
                       int(pred["blocker"]), int(g["blocker"]),
                       len(p_labels), len(g_labels)))
    for i, pred in enumerate(predicted):
        p_primary, _p_labels = info_pred[i]
        secondary = sec_kanonis[i]
        for j, code in kandidat_per_primary[p_primary]:
            if j == i:
                continue
            induk = predicted[j]
            if induk["file"] != pred["file"] \
                    or induk["primary"] == pred["primary"]:
                continue
            tumpang = iou_cache(pred["span"], induk["span"])
            if tumpang < ambang_fraction:
                continue
            _j_primary, j_labels = info_pred[j]
            kunci_cache = (sig_id_sec[i], sig_id_pred[j])
            hitung_sec = cache_sec.get(kunci_cache)
            if hitung_sec is None:
                if not bebankan_irisan_relasi(
                        3 * min(len(secondary), len(j_labels))):
                    return (1, len(predicted), len(gold))
                duplikat = len(secondary & j_labels)
                hitung_sec = (duplikat, len(secondary) - duplikat)
                cache_sec[kunci_cache] = hitung_sec
            if reward_secondary[i] is None:
                if not bebankan_irisan_relasi(3 * len(secondary)):
                    return (1, len(predicted), len(gold))
                reward_secondary[i] = reward_digest(secondary)
            relasi.append((
                1, 0 if code == p_primary else 1, tumpang,
                int(pred["blocker"]), int(induk["blocker"]),
                len(info_pred[i][1]), len(j_labels),
                reward_secondary[i],
                hitung_sec[0], hitung_sec[1]))
    return (0, tuple(sorted(relasi)))


def _tanda_bundle(bundle, canon, specificity, ancestors,
                  keturunan=None, bobot=None,
                  ambang_fraction=Fraction(1, 2), turunan=None,
                  anggota_kelas=None, ukuran_kelas=None,
                  cache_fitur=None, anggaran=None,
                  cache_tanda=None):
    """Tanda tangan bundle untuk urutan proses kanonis.

    Pool anggaran global dibagi semua bundle: bundle yang
    diproses lebih dulu mendapat pool lebih besar, jadi urutan
    proses TIDAK boleh mengikuti urutan input — saturasi pool
    akan membalik skor mengikuti permutasi bundle (EGM6/B2).
    Urutan proses diurutkan: (1) tanda struktural penuh per
    cacat (digest fitur relasi ancestor/descendant/kelas,
    ukuran kelas eksak), (2) multiset relasi internal bundle
    (pasangan layak cocok + layak supresi, kerja relasinya
    dibebankan pool relasi global — pemanggil mengalokasikan
    pool itu dalam urutan digest isi bundle), (3) digest isi
    bundle persis (multiset cacat kedua sisi tanpa id) sebagai
    pemutus bebas-urutan terakhir — dua bundle yang tandanya
    sama sampai digest isi adalah bundle yang sama (tabrakan
    digest diabaikan), urutan proses di antaranya tidak
    mengubah skor agregat. Laporan tetap urutan input.
    Kualifikasi: digest isi memakai nama label, jadi renaming
    label bisa mengubah urutan proses bundle yang struktural+
    relasinya seri persis saat pool jenuh (dinyatakan di
    references; permutasi tidak pernah mengubahnya).
    """
    if keturunan is None:
        keturunan = _keturunan_precedence(ancestors)
    if ukuran_kelas is None:
        ukuran_kelas = _ukuran_kelas(canon)
    if turunan is None:
        turunan = _turunan_precedence(ancestors)
    if anggota_kelas is None:
        anggota_kelas = {}
        for code, wakil in canon.items():
            anggota_kelas.setdefault(wakil, []).append(code)
    if cache_fitur is None:
        cache_fitur = {}

    def tanda_sisi(defects):
        return tuple(sorted(
            _tanda_struktural(d, canon, specificity, ancestors,
                              keturunan, bobot or {},
                              ukuran_kelas, turunan, anggota_kelas,
                              cache_fitur, cache_tanda)
            for d in defects))

    return (tanda_sisi(bundle["gold"]),
            tanda_sisi(bundle["predicted"]),
            _relasi_internal_bundle(bundle, canon, ancestors,
                                    bobot, ambang_fraction,
                                    turunan, anggaran),
            bundle.get("digest_isi")
            or _digest_isi_bundle(bundle))


def _kredit_supresi_seri(predicted, gold, canon, precedence_closure,
                         ambang_fraction, bobot, anggaran=None,
                         kembalikan_manfaat=False, ancestors=None,
                         pasangan_tepi=None):
    """Kredit epsilon konsekuensi supresi per pasangan (pred, gold).

    Bila prediksi i cocok ke gold j, prediksi lain k yang tak
    cocok bisa ter-suppress oleh i (syarat yang sama dengan
    suppress_duplicates: berkas sama, primary berbeda, IoU >=
    ambang ke i DAN ke gold j, relasi ekuivalensi/
    precedence_pairs). Manfaat akuntansi penyerapan k: FP
    primary k hilang (penalti FP berbobot global), secondary k
    yang sudah ada di label i tidak lagi FP duplikat, secondary
    k yang milik gold j menjadi TP (reward TP), dan false
    blocker terhindari bila k blocker. Tanpa kredit ini, seri
    biaya matching diputus urutan baris/id otomatis posisional
    — pemenang DATA vs CODE+[TEST] (seri persis) berbalik
    mengikuti permutasi input tanpa id, dan false_blockers ikut
    berbalik karena yang kalah terserap hanya bila CODE yang
    menang (EGM4). Kredit dibatasi _SUPPRESSION_TIE_EPSILON
    lewat B/(B+0,01) agar tetap di bawah epsilon blocker dan
    hanya memutus seri (selisih biaya nyata di atas ~4e-10
    tidak diganggu).

    Dihitung per grup tanda-tangan (berkas, span, blocker,
    primary, himpunan label) agar kasus identik massal tidak
    kuadratik-kubik; bobot label dari kemunculan globalnya,
    jadi renaming label konsisten tidak mengubah kredit.
    EGM8 B1: grup kandidat terserap diindeks per primary
    kanonis (kandidat induk A hanya grup berprimary kanonis A
    atau ancestor precedence-nya) dan SELURUH kerja loop
    dibebankan ke pool kredit global SEBELUM loop dibangun,
    termasuk faktor labelnya: estimasi kandidat =
    Σ_induk Σ_grup kandidat (1 + |secondary kandidat|) dari
    agregat indeks per kode, estimasi gate gold =
    grup_pred x grup_gold + grup_gold x Σ_entri terserap
    (1 + |calon TP|). Dulu hanya pasangan grup yang dibebankan
    dan loop secondary 63 per pasangan grup bocor di luar pool
    (kelas ekuivalensi 400 + 400 prediksi ber-63 secondary +
    400 gold = 46,5 detik, cap 1000 ~290 detik). Estimasi
    kandidat di atas sisa pool -> kredit/manfaat/komposisi nol
    untuk bundle ini; hanya gate gold yang di atas sisa pool
    -> potensi supresi tanpa gate gold/TP secondary (tetap
    invarian permutasi; dinyatakan di references).
    EGM9 M1: daftar kandidat per kanonis dulu dibangun
    SEBELUM cek estimasi itu (pola EGM9 B1 relasi) —
    precedence [A, B{i}] dengan 500 grup A + 500 B{i} per
    bundle membangun 250.500 entri kandidat per bundle
    sebelum kredit nol diputus, berulang 99 bundle = 5,9
    detik. Kini kerja_label diestimasi dari agregat indeks
    per kode saja (tanpa daftar kandidat; iterasi ancestor-nya
    sudah dibebankan kerja_indeks ke pool kredit, termasuk
    saat terdegradasi), dan daftar kandidat hanya dibangun
    sesudah estimasi lolos + dibebankan (entri konstruksinya
    <= Σ kerja_label yang sudah dibebankan berfaktor 3).

    EGM16 B1: pasangan_tepi (daftar (indeks prediksi, indeks
    gold) tepi kandidat matching dari pemanggil) membatasi
    manfaat hanya ke pasangan grup induk x gold yang benar-
    benar dipakai matching — induk di luar tepi tidak dibangun
    daftar terserapnya dan gold di luar tepi tidak dihitung
    manfaat/gate-nya (dulu seluruh induk x gold: 660 ribu
    entri tak terpakai, 11,97 detik/RSS 576 MB dari input
    0,17 MB). Tanpa pasangan_tepi (pemanggil langsung) semua
    pasangan tetap dihitung, tetapi bebangan manfaat kini
    berfaktor puluhan per entri (24 + 8/entri terserap +
    4/label calon TP, terukur ~13 mikrodetik/entri) dan
    jumlah entri ber-cap _SUPPRESSION_CREDIT_MAX_ENTRIES:
    di atas sisa pool/cap degradasi potensi tanpa gate gold.
    Dict gate grup-k x grup-gold penuh dihapus; gate berkas+
    IoU dihitung on-the-fly per entri terserap pada gold
    tepinya saja (cache IoU per pasangan span yang diminta).

    EGM6 saturasi: kredit epsilon B/(B+0,01) jenuh — manfaat
    besar yang berbeda (50 vs 40 laporan terserap) sama-sama
    membulat ke kredit terskala yang sama dan pemenang seri
    berbalik mengikuti permutasi input. Karena itu manfaat
    dihitung EKSAK sebagai Fraction (didiskon
    SUPPRESSION_DISCOUNT/EXACT_MATCH_WEIGHT = 0,5 < 1).
    EGM7 B1 komposisi: total manfaat bisa seri persis dengan
    komposisi berbeda — kandidat A menyerap satu false blocker
    (manfaat 1/5), kandidat B menyerap penalti label senilai
    sama — dan seri itu dulu jatuh ke id posisional sehingga
    false_blockers berbalik 1 vs 2 mengikuti permutasi tanpa
    id. Karena itu komposisi manfaat dikembalikan juga sebagai
    tuple digit seri leksikografik sesudah total manfaat:
    (false blocker terserap, jumlah terserap, TP secondary
    tergabung, -secondary sampah tergabung, secondary duplikat
    terserap), dimaksimalkan berurutan.

    Bentuk hasil: kembalikan_manfaat=True -> (kredit_grup,
    manfaat_grup, komposisi_grup, grup_pred_of, grup_gold_of)
    dengan dict sparse berkunci (grup_pred, grup_gold) — kunci
    (grup_pred, -1) berarti potensi tanpa gate, sama untuk
    semua gold — agar matriks padat pred x gold tidak dibangun
    (EGM8 B3). Tanpa kembalikan_manfaat -> matriks kredit
    float sejajar predicted x gold (pemanggil langsung).
    """
    if anggaran is None:
        anggaran = _anggaran_global_baru()
    kredit_grup = {}
    manfaat_grup = {}
    komposisi_grup = {}

    def hasil(grup_pred_of, grup_gold_of):
        if kembalikan_manfaat:
            return (kredit_grup, manfaat_grup, komposisi_grup,
                    grup_pred_of, grup_gold_of)
        kredit = [[0.0] * len(gold) for _ in predicted]
        for i, a in enumerate(grup_pred_of):
            nilai = kredit_grup.get((a, -1))
            if nilai is not None:
                kredit[i] = [nilai] * len(gold)
            for j, g in enumerate(grup_gold_of):
                nilai = kredit_grup.get((a, g))
                if nilai is not None:
                    kredit[i][j] = nilai
        return kredit

    if not predicted or not gold \
            or (not precedence_closure and not canon):
        return hasil([0] * len(predicted), [0] * len(gold))
    if ancestors is None:
        ancestors = {}
        for generik, spesifik in precedence_closure:
            ancestors.setdefault(spesifik, set()).add(generik)

    def tanda_pred(d):
        primary, labels = _label_kanonis(d, canon)
        # Secondary tuple TERURUT, bukan frozenset (EGM12 M1):
        # loop manfaat/calon-TP mengiterasinya dan jumlah
        # Fraction berskala ulang bergantung urutan — urutan
        # frozenset string mengikuti PYTHONHASHSEED sehingga
        # manfaat kredit berbeda antar proses. Tuple terurut
        # sama untuk himpunan yang sama (kunci grup tetap sah).
        return (d["file"], d["span"], d["blocker"], d["primary"],
                primary, frozenset(labels),
                tuple(sorted({canon.get(s, s)
                              for s in d["secondary"]})))

    grup_pred = {}
    grup_pred_of = []
    for i, d in enumerate(predicted):
        tanda = tanda_pred(d)
        if tanda not in grup_pred:
            grup_pred[tanda] = len(grup_pred)
        grup_pred_of.append(grup_pred[tanda])
    grup_gold = {}
    grup_gold_of = []
    for j, d in enumerate(gold):
        _primary, labels = _label_kanonis(d, canon)
        tanda = (d["file"], d["span"], frozenset(labels))
        if tanda not in grup_gold:
            grup_gold[tanda] = len(grup_gold)
        grup_gold_of.append(grup_gold[tanda])
    tanda_preds = [None] * len(grup_pred)
    for tanda, idx in grup_pred.items():
        tanda_preds[idx] = tanda
    tanda_golds = [None] * len(grup_gold)
    for tanda, idx in grup_gold.items():
        tanda_golds[idx] = tanda
    jumlah_per_grup_pred = [0] * len(tanda_preds)
    for a in grup_pred_of:
        jumlah_per_grup_pred[a] += 1
    # Pasangan grup yang manfaatnya benar-benar diminta
    # (EGM16 B1): tepi kandidat matching saja, terurut unik
    # agar urutan hitung/alokasi pool bebas permutasi tepi.
    if pasangan_tepi is None:
        pasangan_diminta = None
        induk_diminta = None
    else:
        pasangan_diminta = sorted({
            (grup_pred_of[i], grup_gold_of[j])
            for i, j in pasangan_tepi})
        induk_diminta = {a for a, _g in pasangan_diminta}
        if not pasangan_diminta:
            return hasil(grup_pred_of, grup_gold_of)
    # Indeks grup kandidat per primary kanonis + agregat kerja
    # labelnya: Σ_grup (1 + |secondary|) per kode, agar
    # estimasi faktor label kandidat dihitung dari agregat
    # tanpa mengiterasi pasangan grupnya (EGM8 B1).
    indeks_kanonis = {}
    for idx, tanda in enumerate(tanda_preds):
        entri = indeks_kanonis.setdefault(tanda[4], [0, []])
        entri[0] += 1 + len(tanda[6])
        entri[1].append(idx)
    hitung_induk_per_kanonis = {}
    for idx, tanda in enumerate(tanda_preds):
        if induk_diminta is not None \
                and idx not in induk_diminta:
            continue
        hitung_induk_per_kanonis[tanda[4]] = \
            hitung_induk_per_kanonis.get(tanda[4], 0) + 1
    # Estimasi iterasi ancestor per primary kanonis berbeda
    # dulu (len() O(1) per kode): di atas sisa pool kredit
    # nol sebelum ancestor mana pun diiterasi.
    kerja_indeks = sum(1 + len(ancestors.get(kanonis, ()))
                       for kanonis in hitung_induk_per_kanonis)
    if kerja_indeks > anggaran["kredit"]:
        return hasil(grup_pred_of, grup_gold_of)
    anggaran["kredit"] -= kerja_indeks
    # Kerja label dari agregat indeks saja (EGM9 M1): daftar
    # kandidat per kanonis TIDAK dibangun sebelum estimasi
    # lolos pool di bawah — konstruksinya sendiri dulu bocor
    # berulang per bundle saat kredit terdegradasi nol.
    estimasi_kandidat = 0
    for kanonis, jumlah_induk in hitung_induk_per_kanonis.items():
        grup_kandidat = 0
        sec_kandidat = 0
        for code in (kanonis,) + tuple(
                sorted(ancestors.get(kanonis, ()))):
            entri = indeks_kanonis.get(code)
            if entri is not None:
                grup_kandidat += len(entri[1])
                sec_kandidat += entri[0] - len(entri[1])
        # Kalibrasi EGM16: konstruksi entri terserap terukur
        # ~4,2 mikrodetik/grup kandidat ber-secondary 0
        # (cek berkas/primary/IoU + tuple entri) dan loop
        # secondary-nya ~0,8 mikrodetik/label terburuk
        # (keanggotaan + jumlah Fraction duplikat); satuan
        # pool kredit ~0,4 mikrodetik, jadi 12/grup + 2/label.
        # Faktor lama 3 x (1 + secondary) membebankan grup
        # secondary-0 hanya 3 satuan (~1,2 mikrodetik).
        estimasi_kandidat += jumlah_induk * (
            12 * grup_kandidat + 2 * sec_kandidat)
    if estimasi_kandidat > anggaran["kredit"]:
        return hasil(grup_pred_of, grup_gold_of)
    anggaran["kredit"] -= estimasi_kandidat
    kandidat_per_kanonis = {}
    for kanonis in hitung_induk_per_kanonis:
        kandidat = []
        # Ancestor TERURUT (EGM13 M1): urutan kandidat
        # terserap menentukan urutan jumlah Fraction
        # manfaat_total antar entri; frozenset/set dari
        # pemanggil langsung diurutkan di sini juga.
        for code in (kanonis,) + tuple(
                sorted(ancestors.get(kanonis, ()))):
            entri = indeks_kanonis.get(code)
            if entri is not None:
                kandidat.extend(entri[1])
        kandidat_per_kanonis[kanonis] = kandidat

    def penalti(code):
        return bobot.get(code, _BOBOT_DEFAULT)[1]

    def reward(code):
        return bobot.get(code, _BOBOT_DEFAULT)[0]

    diskon = _SUPPRESSION_DISCOUNT_FRACTION

    def kredit_dari_manfaat(manfaat_total):
        # manfaat_total Fraction eksak ter-diskon; kredit epsilon
        # jenuhnya hanya seri lunak, peringkat manfaat eksak di
        # _optimal_matching yang mencegah flip permutasi (EGM6).
        ter_diskon = manfaat_total * diskon
        return float(_SUPPRESSION_TIE_EPSILON * ter_diskon
                     / (ter_diskon + Fraction(1, 100))), ter_diskon

    # Manfaat dasar per grup k (penalti primary + false blocker)
    # dihitung sekali per grup, bukan per pasangan induk-k.
    manfaat_dasar = [
        penalti(tanda[4]) + (_FALSE_BLOCKER_FRACTION
                             if tanda[2] else Fraction(0))
        for tanda in tanda_preds]
    ambang_num = ambang_fraction.numerator
    ambang_den = ambang_fraction.denominator
    id_span = {}
    for tanda in tanda_preds + tanda_golds:
        if tanda[1] not in id_span:
            id_span[tanda[1]] = len(id_span)
    cache_iou_lolos = {}

    def iou_lolos(span_a, span_b):
        kunci = (id_span[span_a], id_span[span_b])
        hasil = cache_iou_lolos.get(kunci)
        if hasil is None:
            inter = min(span_a[1], span_b[1]) \
                - max(span_a[0], span_b[0]) + 1
            if inter <= 0:
                hasil = False
            else:
                union = (span_a[1] - span_a[0] + 1) \
                    + (span_b[1] - span_b[0] + 1) - inter
                hasil = inter * ambang_den >= union * ambang_num
            cache_iou_lolos[kunci] = hasil
        return hasil

    # Per grup induk A: daftar grup k yang bisa diserap A, dengan
    # manfaat konstan (tanpa gold) + secondary calon TP. Hanya
    # grup kandidat dari indeks primary kanonis yang diiterasi.
    terserap_per_induk = {}
    for a, tanda_a in enumerate(tanda_preds):
        if induk_diminta is not None \
                and a not in induk_diminta:
            continue
        file_a, span_a, _blk_a, primary_a, kanonis_a, labels_a, \
            _sec_a = tanda_a
        terserap = []
        for idx_k in kandidat_per_kanonis[kanonis_a]:
            tanda_k = tanda_preds[idx_k]
            file_k, span_k, blocker_k, primary_k, _kanonis_k, \
                _lab_k, sec_k = tanda_k
            if file_k != file_a or primary_k == primary_a:
                continue
            if not iou_lolos(span_k, span_a):
                continue
            manfaat = manfaat_dasar[idx_k]
            calon_tp = None
            duplikat = 0
            for code in sec_k:
                if code in labels_a:
                    manfaat = _tambah_fraction_terbatas(
                        manfaat, penalti(code))
                    duplikat += 1
                else:
                    if calon_tp is None:
                        calon_tp = []
                    calon_tp.append(code)
            terserap.append((idx_k, jumlah_per_grup_pred[idx_k],
                             manfaat, calon_tp or (), duplikat))
        terserap_per_induk[a] = terserap
    # Estimasi manfaat entri yang benar-benar dihitung
    # (EGM16 B1): per pasangan induk x gold 24 satuan tetap
    # (jumlah Fraction + kredit float + 3 dict, terukur ~13
    # mikrodetik/entri 1 entri terserap) + 8/entri terserap
    # (gate on-the-fly + jumlah Fraction, terukur ~2,8
    # mikrodetik/entri tambahan) + 4/label calon TP (cek
    # keanggotaan + reward Fraction terburuk). Bebangan lama
    # (grup_pred x grup_gold + 2 x grup_gold x entri) hanya
    # ~3 satuan/entri sehingga 660 ribu entri tak terpakai
    # lolos pool 2 juta dan berjalan 11,97 detik/RSS 576 MB.
    kerja_per_induk = {
        a: (len(terserap),
            sum(len(calon_tp)
                for _k, _j, _m, calon_tp, _d in terserap))
        for a, terserap in terserap_per_induk.items() if terserap}
    if pasangan_diminta is None:
        jumlah_entri = len(kerja_per_induk) * len(tanda_golds)
        estimasi_manfaat = len(tanda_golds) * sum(
            24 + 8 * entri + 4 * calon
            for entri, calon in kerja_per_induk.values())
        gold_per_induk = None
    else:
        gold_per_induk = {}
        for a, idx_g in pasangan_diminta:
            if a in kerja_per_induk:
                gold_per_induk.setdefault(a, []).append(idx_g)
        jumlah_entri = sum(len(golds)
                           for golds in gold_per_induk.values())
        estimasi_manfaat = sum(
            24 + 8 * kerja_per_induk[a][0]
            + 4 * kerja_per_induk[a][1]
            for a, golds in gold_per_induk.items()
            for _g in golds)
    pakai_gate_gold = (
        jumlah_entri <= _SUPPRESSION_CREDIT_MAX_ENTRIES
        and estimasi_manfaat <= anggaran["kredit"])
    if pakai_gate_gold:
        anggaran["kredit"] -= estimasi_manfaat
    else:
        # Degradasi potensi tanpa gate: loop per induk saja,
        # dibebankan sisa pool (habis untuk bundle berikut).
        anggaran["kredit"] = max(0, anggaran["kredit"] - sum(
            24 + 8 * entri
            for entri, _calon in kerja_per_induk.values()))
    for a in sorted(terserap_per_induk):
        terserap = terserap_per_induk[a]
        if not terserap:
            continue
        if not pakai_gate_gold:
            # Potensi tanpa gate: manfaat sama untuk semua gold;
            # komposisi TP/sampah memakai calon secondary apa
            # adanya (gate gold tidak diketahui).
            manfaat_total = Fraction(0)
            fb = jumlah_terserap = tp_sec = dup_sec = 0
            manfaat_run = None
            jumlah_run = 0
            for idx_k, jumlah, manfaat, calon_tp, duplikat \
                    in terserap:
                # Agregat run manfaat sama: perkalian+penjumlahan
                # Fraction per entri sejuta kali adalah kerja
                # nyata di luar satuan estimasi.
                if manfaat == manfaat_run:
                    jumlah_run += jumlah
                else:
                    if manfaat_run is not None:
                        manfaat_total = \
                            _tambah_fraction_terbatas(
                                manfaat_total,
                                jumlah_run * manfaat_run)
                    manfaat_run = manfaat
                    jumlah_run = jumlah
                if tanda_preds[idx_k][2]:
                    fb += jumlah
                jumlah_terserap += jumlah
                tp_sec += jumlah * len(calon_tp)
                dup_sec += jumlah * duplikat
            if manfaat_run is not None:
                manfaat_total = _tambah_fraction_terbatas(
                    manfaat_total, jumlah_run * manfaat_run)
            if manfaat_total <= 0:
                continue
            nilai_kredit, ter_diskon = kredit_dari_manfaat(
                manfaat_total)
            kredit_grup[(a, -1)] = nilai_kredit
            manfaat_grup[(a, -1)] = ter_diskon
            komposisi_grup[(a, -1)] = (fb, jumlah_terserap,
                                       tp_sec, 0, dup_sec)
            continue
        gold_diminta = range(len(tanda_golds)) \
            if gold_per_induk is None \
            else gold_per_induk.get(a, ())
        for idx_g in gold_diminta:
            tanda_g = tanda_golds[idx_g]
            labels_gold = tanda_g[2]
            manfaat_total = Fraction(0)
            fb = jumlah_terserap = tp_sec = sampah = dup_sec = 0
            for idx_k, jumlah, manfaat, calon_tp, duplikat \
                    in terserap:
                # Gate on-the-fly (EGM16 B1): dict gate penuh
                # grup-k x grup-gold tidak dibangun lagi.
                tanda_k = tanda_preds[idx_k]
                if tanda_k[0] != tanda_g[0] or not iou_lolos(
                        tanda_k[1], tanda_g[1]):
                    continue
                nilai = manfaat
                tp_k = 0
                for code in calon_tp:
                    if code in labels_gold:
                        nilai = _tambah_fraction_terbatas(
                            nilai, reward(code))
                        tp_k += 1
                manfaat_total = _tambah_fraction_terbatas(
                    manfaat_total, jumlah * nilai)
                if tanda_preds[idx_k][2]:
                    fb += jumlah
                jumlah_terserap += jumlah
                tp_sec += jumlah * tp_k
                sampah += jumlah * (len(calon_tp) - tp_k)
                dup_sec += jumlah * duplikat
            if manfaat_total <= 0:
                continue
            nilai_kredit, ter_diskon = kredit_dari_manfaat(
                manfaat_total)
            kredit_grup[(a, idx_g)] = nilai_kredit
            manfaat_grup[(a, idx_g)] = ter_diskon
            komposisi_grup[(a, idx_g)] = (
                fb, jumlah_terserap, tp_sec, -sampah, dup_sec)
    return hasil(grup_pred_of, grup_gold_of)


def _specificity_of(primary, canon, specificity):
    """Specificity primary, mewarisi wakil kelas ekuivalensinya."""
    return specificity.get(canon.get(primary, primary), 0.0)


def _tp_fp_slot(slot, bobot_slot):
    """(jumlah slot TP, jumlah slot FP) satu himpunan slot.

    Slot berbobot positif adalah label secondary tergabung yang
    milik gold induk (TP per-code); berbobot negatif adalah
    label tergabung yang bukan milik gold induk (FP per-code).
    Bobot slot tidak pernah nol pada konstruksi nyata
    (reward/penalti > 0); nol dihitung bukan keduanya.
    """
    tp = fp = 0
    for s in slot:
        if bobot_slot[s] > 0:
            tp += 1
        elif bobot_slot[s] < 0:
            fp += 1
    return tp, fp


def _nilai_assignment_supresi(pilihan, opsi_per_item, bobot_slot):
    """Nilai tujuan bersama satu assignment supresi.

    pilihan: daftar indeks opsi per item. Kembalikan tuple tujuan
    (nilai slot teraktifkan, jumlah IoU ke gold, jumlah IoU ke
    induk, jumlah specificity tertransformasi, jumlah slot TP
    teraktifkan, -jumlah slot FP teraktifkan) — dimaksimalkan
    leksikografis, baru tuple kept_id terkecil. Slot yang
    diaktifkan beberapa item dihitung sekali (nilai DAN TP/FP).
    TP terbanyak/FP tersedikit adalah tie-break struktural
    sebelum kept_id (EGM5): nilai berbobot bisa seri antara
    2 TP + 1 FP dan 1 TP + 2 FP, dan kept_id posisional
    membalik pilihan + skor mengikuti permutasi input.
    """
    aktif = set()
    iou_gold = Fraction(0)
    iou_induk = Fraction(0)
    spec = Fraction(0)
    for item, idx_opsi in enumerate(pilihan):
        opsi = opsi_per_item[item][idx_opsi]
        aktif |= opsi["slot"]
        iou_gold = _tambah_fraction_terbatas(
            iou_gold, opsi["iou_gold"])
        iou_induk = _tambah_fraction_terbatas(
            iou_induk, opsi["iou_induk"])
        spec = _tambah_fraction_terbatas(spec, opsi["spec"])
    nilai = _jumlah_fraction_terbatas(
        bobot_slot[s] for s in sorted(aktif))
    tp, fp = _tp_fp_slot(aktif, bobot_slot)
    return (nilai, iou_gold, iou_induk, spec, tp, -fp)


def _opsi_lokal(items, opsi_per_item, bobot_slot, buat_mask=False):
    """Petakan slot komponen ini ke indeks lokal 0..m-1.

    Indeks slot global bisa mencapai ratusan ribu (ter-suppress x
    induk x label); mask bit atas indeks global adalah int raksasa.
    Di dalam satu komponen konflik slot yang relevan jauh lebih
    sedikit, jadi DP/pencarian lokal bekerja atas indeks lokal.
    Kembalikan (opsi lokal per item sejajar items, bobot lokal).
    Mask hanya dibuat bila diminta (DP) — pencarian lokal memakai
    tuple slot + hitungan aktivasi, tanpa int raksasa per opsi.
    """
    peta = {}
    bobot_lokal = []
    opsi_lokal = []
    for item in items:
        daftar = []
        for opsi in opsi_per_item[item]:
            slot_lokal = []
            # Slot terurut (EGM13 M1 sapuan frozenset):
            # indeks lokal menentukan urutan jumlah
            # Fraction tambahan DP.
            for s in sorted(opsi["slot"]):
                if s not in peta:
                    peta[s] = len(bobot_lokal)
                    bobot_lokal.append(bobot_slot[s])
                slot_lokal.append(peta[s])
            salinan = dict(opsi)
            salinan["slot"] = frozenset(slot_lokal)
            salinan["slot_tuple"] = tuple(slot_lokal)
            daftar.append(salinan)
        opsi_lokal.append(daftar)
    if buat_mask:
        # Mask dibangun lewat bytearray + int.from_bytes:
        # sum(1 << s) membuat int sebesar s bit per slot
        # (kuadratik bit-length mask); bytearray linear ukuran
        # mask. Ukuran mask sendiri dibebankan ke anggaran DP
        # sebelum fungsi ini dipanggil dengan buat_mask.
        n_byte = (len(bobot_lokal) + 7) // 8
        for daftar in opsi_lokal:
            for salinan in daftar:
                bit = bytearray(n_byte)
                for s in salinan["slot_tuple"]:
                    bit[s // 8] |= 1 << (s % 8)
                salinan["mask"] = int.from_bytes(bit, "little")
    return opsi_lokal, bobot_lokal


def _kunci_opsi(opsi):
    """Kunci tie-break induk supresi: peringkat isi induk
    (berkas, span, blocker, primary, digest secondary, id
    terakhir — peringkat int-nya dihitung sekali per induk di
    suppress_duplicates agar perbandingan kunci O(1), EGM8),
    bukan kept_id saja — id posisional/eksplisit adversarial
    tidak membalik seri supresi mengikuti permutasi/renaming
    id (EGM7 B1). Opsi manual self-test tanpa peringkat/kunci
    induk jatuh ke kept_id.
    """
    if "peringkat_induk" in opsi:
        return opsi["peringkat_induk"]
    return opsi.get("kunci_induk", opsi["kept_id"])


def _tp_fp_nilai_opsi(opsi, bobot_slot):
    """(TP, FP, nilai slot standalone) opsi: dari nilai
    tersimpan saat konstruksi opsi (dihitung sekali di loop
    slot yang sudah dibebankan estimasi konstruksi — EGM8 B2:
    pangkas/tabel lokal/DP satu item dulu menghitung ulang
    TP/FP/nilai per opsi atas 63 slot di luar pool), atau
    dihitung dari slot untuk opsi manual self-test."""
    if "tp" in opsi:
        return opsi["tp"], opsi["fp"], opsi["nilai_slot"]
    tp, fp = _tp_fp_slot(opsi["slot"], bobot_slot)
    nilai = _jumlah_fraction_terbatas(
        bobot_slot[x] for x in sorted(opsi["slot"]))
    return tp, fp, nilai


def _mendominasi_opsi(a, b, bobot_slot):
    """True bila opsi a tidak pernah lebih buruk dari b, konteks
    assignment item lain apa pun: slot ekstra a semuanya bernilai
    >= 0 dan slot ekstra b semuanya <= 0 (nilai teraktifkan a >= b
    walau slot ekstra sudah teraktifkan item lain), tie-break
    IoU/specificity a >= b, dan seri penuh dimenangkan a (kept_id
    lebih kecil atau tie-break pertama yang berbeda lebih besar).
    Syarat slot ekstra yang sama membuktikan tie-break TP/FP
    a tidak pernah lebih buruk di konteks mana pun: ekstra a
    tidak memuat slot FP dan ekstra b tidak memuat slot TP, jadi
    TP teraktifkan a >= b dan FP teraktifkan a <= b walau slot
    ekstra sudah diaktifkan item lain — pemangkasan konsisten
    dengan urutan tujuan DP/lokal (TP/FP sebelum kept_id)."""
    if a["iou_gold"] < b["iou_gold"] \
            or a["iou_induk"] < b["iou_induk"] \
            or a["spec"] < b["spec"]:
        return False
    for s in a["slot"] - b["slot"]:
        if bobot_slot[s] < 0:
            return False
    for s in b["slot"] - a["slot"]:
        if bobot_slot[s] > 0:
            return False
    if _kunci_opsi(a) <= _kunci_opsi(b):
        return True
    return a["iou_gold"] > b["iou_gold"] \
        or (a["iou_gold"] == b["iou_gold"]
            and a["iou_induk"] > b["iou_induk"]) \
        or (a["iou_gold"] == b["iou_gold"]
            and a["iou_induk"] == b["iou_induk"]
            and a["spec"] > b["spec"])


def _pangkas_opsi_dominasi(opsi_per_item, bobot_slot,
                           anggaran=None):
    """Buang opsi induk yang terdominasi di semua konteks.

    Opsi terurut kept_id (indeks opsi = urutan kept_id, dipakai DP
    untuk seri leksikografis). Dua tahap: (1) slot-set identik —
    hanya tie-break terbaik (seri: kept_id terkecil) yang bisa
    optimal, linear (slot-set identik = TP/FP identik, jadi
    tie-break TP/FP tidak membedakannya); (2) dominasi
    berpasangan _mendominasi_opsi, berbatas pool anggaran kerja
    GLOBAL agar pemangkasan sendiri tidak menjadi ledakan
    kuadratik pada komponen 500x500 (di atas anggaran, opsi
    sisanya dipertahankan apa adanya). Opsi yang dibuang tidak
    pernah bagian dari assignment optimum: menggantinya dengan
    pendominasinya tidak menurunkan tujuan bersama, termasuk
    TP/FP-nya.
    """
    if anggaran is None:
        anggaran = _anggaran_global_baru()
    sisa_anggaran = anggaran["pangkas"]
    hasil = []
    for opsi_list in opsi_per_item:
        opsi_list = sorted(opsi_list, key=_kunci_opsi)
        per_slot = {}
        for opsi in opsi_list:
            lama = per_slot.get(opsi["slot"])
            tp, fp, _nilai = _tp_fp_nilai_opsi(opsi, bobot_slot)
            kunci = (opsi["iou_gold"], opsi["iou_induk"],
                     opsi["spec"], tp, -fp)
            if lama is None or kunci > lama[0]:
                per_slot[opsi["slot"]] = (kunci, opsi)
        opsi_list = sorted((opsi for _k, opsi in per_slot.values()),
                           key=_kunci_opsi)
        if 1 < len(opsi_list) <= _SUPPRESSION_PRUNE_MAX_OPTIONS \
                and sisa_anggaran > 0:
            pendominasi = [[] for _ in opsi_list]
            for b in range(len(opsi_list)):
                for a in range(len(opsi_list)):
                    if a == b:
                        continue
                    # Bebankan batas atas kerja pasangan SEBELUM
                    # symdiff slot dibangun (EGM8).
                    sisa_anggaran -= 5 + len(
                        opsi_list[a]["slot"]) + len(
                        opsi_list[b]["slot"])
                    if sisa_anggaran < 0:
                        break
                    if _mendominasi_opsi(opsi_list[a], opsi_list[b],
                                         bobot_slot):
                        pendominasi[b].append(a)
                if sisa_anggaran < 0:
                    break
            if sisa_anggaran >= 0:
                # Hanya buang bila ada pendominasi yang sendiri
                # tidak terdominasi (rantai dominasi berakhir di
                # opsi yang dipertahankan).
                terdominasi = [bool(p) for p in pendominasi]
                opsi_list = [
                    opsi for b, opsi in enumerate(opsi_list)
                    if not terdominasi[b]
                    or not any(not terdominasi[a]
                               for a in pendominasi[b])]
        hasil.append(opsi_list)
    anggaran["pangkas"] = max(0, sisa_anggaran)
    return hasil


def _assignment_supresi_eksak(items, opsi_per_item, bobot_slot,
                              anggaran=None):
    """Assignment bersama optimum eksak via DP mask slot, atau None
    bila sisa pool anggaran GLOBAL terlampaui (pemanggil jatuh ke
    pencarian lokal). items: indeks item komponen ini ke
    opsi_per_item (opsi per item terurut kept_id).

    Anggaran dihitung dari kerja sebenarnya sebelum DP jalan dan
    dikurangkan dari pool global seluruh input (komponen/bundle
    berikutnya memakai sisanya — bukan anggaran segar per
    komponen): transisi = batas atas keadaan lapisan x jumlah
    opsi item itu (anggaran lama keadaan x item melewatkan
    faktor opsi — n=25 beropsi 16 lolos tetapi berjalan puluhan
    detik); kerja slot = transisi x slot opsi DITAMBAH kerja
    mask transisi x kata-mask (bit-length mask slot terlihat
    dibagi 30 bit per digit int Python — OR/AND/hash mask int
    raksasa per transisi berbiaya sebanding bit-length-nya,
    mask kuadratik bila slot sangat banyak), konstruksi mask
    per opsi, dan pengurutan peringkat keadaan per lapisan;
    keadaan kumulatif = memori semua lapisan parent-pointer
    termasuk ukuran mask kuncinya. Batas keadaan per lapisan
    tetap per komponen (memori satu lapisan). DP menyimpan
    parent-pointer (mask sebelumnya + indeks opsi) per keadaan,
    bukan tuple pilihan yang disalin O(n) per transisi; tujuan
    memuat TP/FP slot teraktifkan (fungsi mask, jadi keadaan
    semask TP/FP-nya identik) sebelum seri kept_id; seri tujuan
    penuh diputus peringkat leksikografis urutan indeks opsi
    (= tuple kept_id terkecil, karena opsi terurut kept_id):
    peringkat lapisan diurutkan dari (peringkat induk, indeks
    opsi), yang persis urutan leksikografis pilihan lapisan itu.
    """
    if anggaran is None:
        anggaran = _anggaran_global_baru()
    if len(items) == 1:
        # Satu item: opsi terbaik langsung, tanpa DP/mask.
        opsi_list = opsi_per_item[items[0]]

        def kunci_satu(k):
            opsi = opsi_list[k]
            tp, fp, nilai = _tp_fp_nilai_opsi(opsi, bobot_slot)
            return (-nilai,
                    -opsi["iou_gold"], -opsi["iou_induk"],
                    -opsi["spec"], -tp, fp, _kunci_opsi(opsi))

        return [min(range(len(opsi_list)), key=kunci_satu)]
    # Pra-cek murah: kerja slot DP >= total entri slot semua
    # opsi (batas keadaan lapisan >= 1), jadi total itu di atas
    # pool dp_slot menolak DP sebelum union slot terlihat
    # dibangun per opsi (EGM8).
    if sum(len(o["slot"]) for item in items
           for o in opsi_per_item[item]) > anggaran["dp_slot"]:
        return None
    # Perkiraan kerja nyata per lapisan (batas atas keadaan:
    # min(2^slot terlihat, hasil kali opsi sejauh ini)).
    slot_terlihat = set()
    batas_keadaan = 1
    transisi = 0
    kerja_slot = 0
    keadaan_kumulatif = 1
    total_opsi = 0
    for item in items:
        opsi_list = opsi_per_item[item]
        total_opsi += len(opsi_list)
        transisi_lapis = batas_keadaan * len(opsi_list)
        transisi += transisi_lapis
        kerja_slot += batas_keadaan * sum(len(o["slot"])
                                          for o in opsi_list)
        for opsi in opsi_list:
            slot_terlihat |= opsi["slot"]
        # Kata-mask: bit-length mask lapisan ini / 30 bit per
        # digit int Python. Tiap transisi meng-OR/meng-AND/
        # meng-hash mask sebesar itu — bukan O(1).
        kata_mask = (len(slot_terlihat) + 29) // 30
        kerja_slot += transisi_lapis * kata_mask
        batas_keadaan = min(
            _SUPPRESSION_DP_STATE_BUDGET + 1,
            (1 << len(slot_terlihat))
            if len(slot_terlihat) <= 30
            else _SUPPRESSION_DP_STATE_BUDGET + 1,
            batas_keadaan * len(opsi_list))
        # Pengurutan peringkat keadaan lapisan ini.
        kerja_slot += batas_keadaan * max(
            1, batas_keadaan.bit_length())
        keadaan_kumulatif += batas_keadaan * (1 + kata_mask)
        if batas_keadaan > _SUPPRESSION_DP_STATE_BUDGET \
                or transisi > anggaran["dp_transisi"] \
                or kerja_slot > anggaran["dp_slot"] \
                or keadaan_kumulatif > anggaran["dp_keadaan"]:
            return None
    # Konstruksi mask semua opsi (bytearray sebesar mask per opsi).
    kata_mask_total = (len(slot_terlihat) + 29) // 30
    kerja_slot += total_opsi * kata_mask_total
    if kerja_slot > anggaran["dp_slot"]:
        return None
    anggaran["dp_transisi"] -= transisi
    anggaran["dp_slot"] -= kerja_slot
    anggaran["dp_keadaan"] -= keadaan_kumulatif
    opsi_lokal, bobot_lokal = _opsi_lokal(items, opsi_per_item,
                                          bobot_slot, buat_mask=True)
    # dp[mask] = [tujuan, mask_induk, indeks_opsi, peringkat]
    dp = {0: [(Fraction(0), Fraction(0), Fraction(0), Fraction(0),
               0, 0), None, -1, 0]}
    lapisan = []
    for opsi_list in opsi_lokal:
        dp_baru = {}
        for mask, (tujuan, _induk, _idx, peringkat_induk) \
                in dp.items():
            nilai_mask = tujuan[0]
            for idx_opsi, opsi in enumerate(opsi_list):
                mask_baru = mask | opsi["mask"]
                # Slot yang baru teraktifkan = bit opsi di luar
                # mask; iterasi bit menyala saja (bukan geser
                # mask raksasa per slot: mask >> s kuadratik).
                baru = opsi["mask"] & ~mask
                tambahan = Fraction(0)
                tp_baru = fp_baru = 0
                while baru:
                    bit = baru & -baru
                    s = bit.bit_length() - 1
                    bobot_s = bobot_lokal[s]
                    tambahan = _tambah_fraction_terbatas(
                        tambahan, bobot_s)
                    if bobot_s > 0:
                        tp_baru += 1
                    elif bobot_s < 0:
                        fp_baru += 1
                    baru ^= bit
                nilai_baru = _tambah_fraction_terbatas(
                    nilai_mask, tambahan)
                lama = dp_baru.get(mask_baru)
                if lama is not None and nilai_baru < lama[0][0]:
                    continue
                tujuan_baru = (nilai_baru,
                               _tambah_fraction_terbatas(
                                   tujuan[1], opsi["iou_gold"]),
                               _tambah_fraction_terbatas(
                                   tujuan[2], opsi["iou_induk"]),
                               _tambah_fraction_terbatas(
                                   tujuan[3], opsi["spec"]),
                               tujuan[4] + tp_baru,
                               tujuan[5] - fp_baru)
                kunci_seri = (peringkat_induk, idx_opsi)
                if lama is None or tujuan_baru > lama[0] or (
                        tujuan_baru == lama[0]
                        and kunci_seri < lama[3]):
                    dp_baru[mask_baru] = [tujuan_baru, mask, idx_opsi,
                                          kunci_seri]
        if len(dp_baru) > _SUPPRESSION_DP_STATE_BUDGET:
            return None
        # Peringkat leksikografis urutan pilihan lapisan ini.
        for peringkat, (_mask, entri) in enumerate(sorted(
                dp_baru.items(), key=lambda kv: kv[1][3])):
            entri[3] = peringkat
        lapisan.append(dp_baru)
        dp = dp_baru
    mask_terbaik = max(dp, key=lambda m: (dp[m][0], -dp[m][3]))
    pilihan = [None] * len(items)
    mask = mask_terbaik
    for lapis in range(len(items) - 1, -1, -1):
        entri = lapisan[lapis][mask]
        pilihan[lapis] = entri[2]
        mask = entri[1]
    return pilihan


def _assignment_supresi_lokal(items, opsi_per_item, bobot_slot,
                              anggaran=None):
    """Cadangan komponen di luar anggaran DP: pencarian lokal
    bersama berbatas kerja.

    Mulai dari assignment awal deterministik (greedy sekuensial
    urutan kanonis, terbaik pairwise per item, IoU gold terbaik —
    sejauh anggaran kerja memungkinkan; komponen raksasa hanya
    memakai awal terbaik yang terjangkau), lalu gerak satu item
    ke induk lain selama tujuan bersama naik (optimum lokal).
    Total evaluasi gerak dibatasi sisa pool anggaran GLOBAL
    seluruh input (satuan opsi x (1 + slot), termasuk konstruksi
    tabel opsi komponen ini): komponen 500x500 selesai tepat
    waktu dengan hasil terbaik sejauh anggaran dipakai, bukan
    berjam-jam mengejar optimum lokal, dan komponen/bundle
    berikutnya memakai sisa pool yang sama. Pool habis sebelum
    komponen ini: pilihan struktural terbaik per item (nilai
    standalone, IoU, specificity, TP terbanyak/FP tersedikit,
    kept_id) — urutan tujuan yang sama dengan DP, termasuk
    tie-break TP/FP sebelum kept_id di kunci awal greedy/
    pairwise/IoU, kandidat gerak, dan delta gerak. Delta gerak
    dihitung float
    (jalur cadangan memang tidak dijamin optimum global);
    perbandingan akhir antar assignment awal memakai tujuan
    Fraction eksak. Bila opsi per item sangat banyak dan satu
    lintasan penuh melampaui anggaran, kandidat gerak per item
    dibatasi ke opsi standalone/IoU terbaik + jendela bergilir
    urutan kept_id (menjaga keragaman slot induk identik).
    """
    if anggaran is None:
        anggaran = _anggaran_global_baru()
    opsi_global = [opsi_per_item[item] for item in items]
    # Estimasi konstruksi tabel lokal SEBELUM tabel dibangun
    # (EGM8 B2: tabel dulu dibangun penuh — opsi x 63 slot —
    # baru biayanya dikurangkan dari pool). Di atas sisa pool
    # lokal: struktural terbaik per item dari nilai TP/FP/nilai
    # tersimpan opsi, O(opsi) tanpa loop slot.
    biaya_lintasan = sum(1 + len(opsi["slot"])
                         for opsi_list in opsi_global
                         for opsi in opsi_list)
    if biaya_lintasan > anggaran["lokal"]:
        hasil = []
        for opsi_list in opsi_global:
            def kunci_struktural(k, opsi_list=opsi_list):
                opsi = opsi_list[k]
                tp, fp, nilai = _tp_fp_nilai_opsi(opsi, bobot_slot)
                return (-nilai,
                        -opsi["iou_gold"], -opsi["iou_induk"],
                        -opsi["spec"], -tp, fp, _kunci_opsi(opsi))

            hasil.append(min(range(len(opsi_list)),
                             key=kunci_struktural))
        return hasil
    # Tabel float per opsi untuk loop panas tanpa dict/Fraction,
    # slot diremap ke indeks lokal komponen ini: hitungan
    # aktivasi + bobot float sebesar slot komponen, bukan slot
    # global bundle yang dibangun ulang per komponen (EGM8).
    # Entri tabel: (slot_tuple lokal, nilai standalone, IoU
    # gold, IoU induk, spec, slot frozenset lokal, TP, -FP).
    n_item = len(items)
    peta_slot = {}
    bobot_float = []
    tabel = []
    kunci_pairwise = []
    kunci_iou = []
    for opsi_list in opsi_global:
        baris = []
        for opsi in opsi_list:
            slot_lokal = []
            for x in sorted(opsi["slot"]):
                if x not in peta_slot:
                    peta_slot[x] = len(bobot_float)
                    bobot_float.append(float(bobot_slot[x]))
                slot_lokal.append(peta_slot[x])
            tp, fp, nilai = _tp_fp_nilai_opsi(opsi, bobot_slot)
            baris.append((
                tuple(slot_lokal), float(nilai),
                float(opsi["iou_gold"]), float(opsi["iou_induk"]),
                float(opsi["spec"]), frozenset(slot_lokal),
                tp, -fp))
        tabel.append(baris)
        kunci_pairwise.append([(o[1], o[2], o[3], o[4], o[6], o[7])
                               for o in baris])
        kunci_iou.append([(o[2], o[3], o[4], o[6], o[7])
                          for o in baris])
    anggaran_awal = anggaran["lokal"]
    # Konstruksi tabel sendiri dibebankan ke pool global.
    sisa_kerja = anggaran_awal - biaya_lintasan

    def greedy_sekuensial():
        nonlocal sisa_kerja
        hitung = [0] * len(bobot_float)
        pilihan = [0] * n_item
        for item in range(n_item):
            terbaik = None
            for idx_opsi, opsi in enumerate(tabel[item]):
                sisa_kerja -= 1 + len(opsi[0])
                if sisa_kerja < 0:
                    return None
                tambahan = 0.0
                tp_marginal = fp_marginal = 0
                for s in opsi[0]:
                    if hitung[s] == 0:
                        tambahan += bobot_float[s]
                        if bobot_float[s] > 0:
                            tp_marginal += 1
                        elif bobot_float[s] < 0:
                            fp_marginal += 1
                kunci = (tambahan, opsi[2], opsi[3], opsi[4],
                         tp_marginal, -fp_marginal)
                if terbaik is None or kunci > terbaik[0]:
                    terbaik = (kunci, idx_opsi)
            pilihan[item] = terbaik[1]
            for s in tabel[item][terbaik[1]][0]:
                hitung[s] += 1
        return pilihan

    def terbaik_per_item(kunci_per_item):
        # max pertama = kept_id terkecil pada seri (opsi terurut).
        nonlocal sisa_kerja
        pilihan = [0] * n_item
        for item in range(n_item):
            sisa_kerja -= len(tabel[item])
            kunci = kunci_per_item[item]
            pilihan[item] = max(range(len(kunci)),
                                key=kunci.__getitem__)
        return pilihan

    awal = []
    # Greedy hanya bila biayanya tidak menghabiskan anggaran gerak.
    if biaya_lintasan <= anggaran_awal // 2:
        hasil_greedy = greedy_sekuensial()
        if hasil_greedy is not None:
            awal.append(hasil_greedy)
    awal.append(terbaik_per_item(kunci_pairwise))
    if biaya_lintasan * 6 <= anggaran_awal:
        awal.append(terbaik_per_item(kunci_iou))
    # Kandidat gerak per item: semua opsi (biaya tabel sudah
    # terbukti <= pool di atas; gerak dibatasi sisa pool).
    kandidat = [list(range(len(baris))) for baris in tabel]

    def lebih_baik(a, b):
        for x, y in zip(a, b):
            if x > y + 1e-12:
                return True
            if x < y - 1e-12:
                return False
        return False

    terbaik_global = None
    for pilihan in awal:
        hitung = [0] * len(bobot_float)
        for item in range(n_item):
            for s in tabel[item][pilihan[item]][0]:
                hitung[s] += 1
        aktif = [s for s, c in enumerate(hitung) if c > 0]
        tp_aktif = sum(1 for s in aktif if bobot_float[s] > 0)
        fp_aktif = sum(1 for s in aktif if bobot_float[s] < 0)
        tujuan = (sum(bobot_float[s] for s in aktif),
                  sum(tabel[item][pilihan[item]][2]
                      for item in range(n_item)),
                  sum(tabel[item][pilihan[item]][3]
                      for item in range(n_item)),
                  sum(tabel[item][pilihan[item]][4]
                      for item in range(n_item)),
                  float(tp_aktif), float(-fp_aktif))
        for _lintasan in range(50):
            if sisa_kerja <= 0:
                break
            bergerak = False
            for item in range(n_item):
                kini = tabel[item][pilihan[item]]
                for idx_opsi in kandidat[item]:
                    if idx_opsi == pilihan[item]:
                        continue
                    opsi = tabel[item][idx_opsi]
                    sisa_kerja -= 1 + len(opsi[0]) + len(kini[0])
                    if sisa_kerja < 0:
                        break
                    delta_nilai = 0.0
                    delta_tp = delta_fp = 0
                    for s in kini[0]:
                        if s not in opsi[5] and hitung[s] == 1:
                            delta_nilai -= bobot_float[s]
                            if bobot_float[s] > 0:
                                delta_tp -= 1
                            elif bobot_float[s] < 0:
                                delta_fp -= 1
                    for s in opsi[0]:
                        if s not in kini[5] and hitung[s] == 0:
                            delta_nilai += bobot_float[s]
                            if bobot_float[s] > 0:
                                delta_tp += 1
                            elif bobot_float[s] < 0:
                                delta_fp += 1
                    tujuan_baru = (
                        tujuan[0] + delta_nilai,
                        tujuan[1] + opsi[2] - kini[2],
                        tujuan[2] + opsi[3] - kini[3],
                        tujuan[3] + opsi[4] - kini[4],
                        tujuan[4] + delta_tp,
                        tujuan[5] - delta_fp)
                    if lebih_baik(tujuan_baru, tujuan):
                        for s in kini[0]:
                            hitung[s] -= 1
                        for s in opsi[0]:
                            hitung[s] += 1
                        pilihan[item] = idx_opsi
                        tujuan = tujuan_baru
                        bergerak = True
                        break  # gerak pertama yang membaik
                if sisa_kerja < 0:
                    break
            if not bergerak:
                break
        # Evaluasi tujuan eksak per awal dibebankan ke sisa
        # pool (entri slot terpilih + slot aktif, batas atas
        # item x label per cacat) agar tidak bocor per komponen.
        sisa_kerja -= n_item * (1 + MAX_LABELS_PER_DEFECT)
        tujuan_eksak = _nilai_assignment_supresi(
            pilihan, opsi_global, bobot_slot)
        kunci_id = tuple(
            _kunci_opsi(opsi_global[item][pilihan[item]])
            for item in range(n_item))
        if terbaik_global is None \
                or tujuan_eksak > terbaik_global[0] \
                or (tujuan_eksak == terbaik_global[0]
                    and kunci_id < terbaik_global[1]):
            terbaik_global = (tujuan_eksak, kunci_id, list(pilihan))
        if sisa_kerja <= 0:
            break
    anggaran["lokal"] = max(0, sisa_kerja)
    return terbaik_global[2]


def suppress_duplicates(predicted, gold, induk_ke_gold, canon,
                        specificity, precedence_closure, ambang,
                        bobot=None, anggaran=None, turunan=None):
    """Supresi pasca-matching; kembalikan (ter_suppress, deduped).

    induk_ke_gold: {indeks prediksi cocok: indeks gold pasangannya};
    ambang: Fraction eksak; bobot: bobot label global dari
    _bobot_label_global (None = hitung lokal dari predicted+gold
    bundle ini saja). ter_suppress: {indeks prediksi tak cocok:
    (indeks prediksi cocok induknya, alasan)}. Hanya prediksi TAK
    cocok yang bisa ter-suppress, dan hanya oleh relasi LANGSUNG ke
    prediksi yang COCOK (tidak transitif lewat prediksi ter-suppress
    lain, tidak pernah membuang prediksi yang cocok ke gold mana
    pun):
      - "equivalence": primary berbeda tetapi ekuivalen;
      - "precedence_pair": (primary kanonisnya, primary kanonis
        induk) ada di closure transitif pasangan eksplisit
        [generik, spesifik].
    Syarat lokasi (N3): berkas sama + IoU span >= ambang terhadap
    induk DAN terhadap gold induk (drift berantai ke span yang hanya
    0,25 ke gold bukan duplikat). Primary identik tidak pernah
    ter-suppress (duplikat berkode sama kena FP).

    Assignment ter-suppress -> induk dipilih BERSAMA atas semua
    prediksi ter-suppress (bukan greedy sekuensial yang bisa
    menghabiskan slot label yang dibutuhkan prediksi lain):
    memaksimalkan nilai slot label tergabung — slot (induk, label
    secondary baru di luar label induk sendiri) bernilai reward TP
    berbobot global bila labelnya milik gold induk, penalti FP
    berbobot global bila bukan, dihitung sekali per slot walau
    beberapa prediksi mengaktifkannya — lalu jumlah IoU ke gold
    induk, jumlah IoU ke induk, jumlah specificity induk
    tertransformasi, slot TP teraktifkan terbanyak, slot FP
    teraktifkan tersedikit, baru tuple id induk terkecil
    (tie-break TP/FP struktural sebelum kept_id — kept_id
    posisional tidak lagi membalik seri nilai + skor mengikuti
    permutasi). Opsi terdominasi di semua konteks dipangkas
    lebih dulu (konsisten TP/FP: pendominasi tidak pernah lebih
    buruk TP/FP-nya). Eksak via DP mask parent-pointer per
    komponen konflik selama sisa pool anggaran kerja GLOBAL
    seluruh input (transisi keadaan x opsi + kerja slot/mask
    bit-length + keadaan kumulatif; pool yang sama untuk semua
    komponen/bundle) cukup; komponen di luar anggaran memakai
    pencarian lokal bersama berbatas pool global yang sama
    (optimum lokal sejauh anggaran, tidak dijamin global).
    EGM8 B2: induk kandidat diindeks per primary kanonis
    (induk layak untuk generik p hanya berprimary kanonis p
    atau descendant precedence-nya) dan estimasi konstruksi
    opsi + pangkas slot-identik + komponen konflik + tabel
    lokal — Σ_item kandidat_induk x (1 + |secondary item|)
    berfaktor tahap-tahap itu — dibebankan ke pool konstruksi
    global SEBELUM opsi dibangun; di atas sisa pool ditolak
    fail-closed (200 induk + 200 generik ber-63 secondary dulu
    14,6 detik konstruksi/pangkas/tabel di luar pool mana
    pun). TP/FP/nilai slot opsi dihitung sekali saat
    konstruksi dan disimpan di opsi. EGM17: cap memori opsi
    Sigma kandidat x (1 + secondary) <= 262144 unit per
    bundle dicek dari agregat hitungan sebelum konstruksi
    (210 ribu opsi ber-1 secondary dulu RSS ~342 MB dari
    input ~0,08 MB), faktor per label secondary dinaikkan
    2 -> 6 (hash slot + komponen + tabel lokal per label
    dulu tak terbebankan: 28 ribu opsi ber-63 secondary
    ~6-8 detik/RSS ~204-216 MB), dan TP/FP/nilai slot
    diagregat per (item, secondary terserap induk, label
    TP gold) — loop Fraction per opsi x label dihilangkan,
    yang tersisa per opsi hanya indeks slot labelnya.
    """
    if anggaran is None:
        anggaran = _anggaran_global_baru()
    if bobot is None:
        bobot = _bobot_label_global(
            [{"predicted": predicted, "gold": gold}], canon)
    # Info induk dihitung sekali (bukan per pasangan ter-suppress x
    # induk — komponen 500x500 adalah 250 ribu pasangan), beserta
    # peringkat isi induknya (kunci digest secondary, perbandingan
    # O(1)) dan indeks induk per primary kanonis.
    info_induk = []
    for j in sorted(induk_ke_gold):
        induk = predicted[j]
        gold_induk = gold[induk_ke_gold[j]]
        spec = _specificity_of(induk["primary"], canon, specificity)
        info_induk.append({
            "j": j, "induk": induk, "gold_induk": gold_induk,
            "kanonis": canon.get(induk["primary"],
                                 induk["primary"]),
            "label_induk": _label_kanonis(induk, canon)[1],
            "label_gold": _label_kanonis(gold_induk, canon)[1],
            "spec": Fraction(spec / (1.0 + spec))
            if spec > 0 else Fraction(0),
            "kunci": (induk["file"], induk["span"],
                      not induk["blocker"], induk["primary"],
                      _digest_objek(tuple(induk["secondary"])),
                      induk["id"])})
    for peringkat, info in enumerate(sorted(
            info_induk, key=lambda info: info["kunci"])):
        info["peringkat"] = peringkat
    induk_per_kanonis = {}
    for info in info_induk:
        induk_per_kanonis.setdefault(info["kanonis"],
                                     []).append(info)
    if turunan is None:
        # Terurut (EGM13 M1): precedence_closure set, urutan
        # iterasinya mengikuti hashseed dan urutan kandidat
        # induk/opsi supresi tidak boleh ikut berbalik.
        turunan_mentah = {}
        for generik, spesifik in precedence_closure:
            turunan_mentah.setdefault(generik, []).append(spesifik)
        turunan = {generik: tuple(sorted(spesifiks))
                   for generik, spesifiks
                   in turunan_mentah.items()}
    tak_cocok = []
    for i, pred in enumerate(predicted):
        if i in induk_ke_gold:
            continue
        tak_cocok.append((
            i, pred, canon.get(pred["primary"], pred["primary"]),
            sorted({canon.get(x, x) for x in pred["secondary"]})))
    # --- Estimasi konstruksi sebelum opsi dibangun (EGM8 B2).
    primary_berbeda = {p_kanonis
                       for _i, _pred, p_kanonis, _sec in tak_cocok}
    _bebankan_kerja(
        anggaran, "konstruksi",
        sum(len(turunan.get(p_kanonis, ()))
            for p_kanonis in primary_berbeda),
        "supresi indeks turunan")
    # Panjang kandidat dari agregat hitungan induk saja
    # (sapuan pola EGM9 B1/M1): daftar kandidat per primary
    # tidak dibangun sebelum estimasi opsi lolos pool
    # konstruksi — konstruksinya sendiri dulu mendahului cek.
    len_kandidat_per_primary = {}
    for p_kanonis in primary_berbeda:
        len_kandidat_per_primary[p_kanonis] = len(
            induk_per_kanonis.get(p_kanonis, ())) + sum(
                len(induk_per_kanonis.get(code, ()))
                for code in turunan.get(p_kanonis, ()))
    # Cap memori opsi EGM17 B2: unit opsi x (1 + slot)
    # batas atas dari hitungan kandidat, sebelum daftar
    # kandidat/opsi dibangun. 210 ribu opsi ber-1 secondary
    # (300 induk x 700 generik, input ~0,08 MB) dulu RSS
    # ~342 MB — dict opsi + frozenset slot + salinan tabel
    # lokal hidup bersamaan — padahal estimasi kerja pool
    # konstruksinya lolos; pool membebankan kerja, bukan
    # memori. Di atas cap ditolak fail-closed di sini.
    unit_memori_opsi = sum(
        len_kandidat_per_primary[p_kanonis]
        * (1 + len(secondary_terurut))
        for _i, _pred, p_kanonis, secondary_terurut in tak_cocok)
    if unit_memori_opsi > _SUPPRESSION_OPTION_MEMORY_BUDGET:
        raise InputError(
            f"supresi cap memori opsi: estimasi "
            f"{unit_memori_opsi} unit opsi x (1 + slot) "
            f"melebihi cap memori opsi per bundle "
            f"{_SUPPRESSION_OPTION_MEMORY_BUDGET} unit "
            f"(opsi supresi terlalu banyak/padat untuk "
            f"dibangun dalam anggaran memori — pecah bundle "
            f"atau kurangi cacat/label per bundle)")
    # Kalibrasi EGM16: opsi terukur ~5-8 mikrodetik/opsi
    # secondary-0 (dict opsi + frozenset slot + pangkas
    # slot-identik + komponen) dan loop slotnya ~1
    # mikrodetik/label terburuk (dict slot + jumlah Fraction
    # nilai); sort opsi per item di pangkas dominasi
    # ~kandidat x log2(kandidat) perbandingan kunci int yang
    # dulu tidak dibebankan sama sekali. Faktor lama
    # 4 x (1 + secondary) membebankan opsi secondary-0 hanya
    # 4 satuan: 224.400 opsi (340 GEN x 660 induk SPEC,
    # kasus EGM16 B1) lolos 0,9 juta dari pool konstruksi
    # 4 juta padahal konstruksi+assignment-nya 1,72 detik.
    # EGM16 menaikkannya ke 12/opsi + 2/label, tetapi faktor
    # label 2 itu melewatkan kerja per label di tahap
    # berikutnya — hash tuple slot + frozenset slot, hash
    # frozenset di pangkas slot-identik, loop pemilik slot
    # komponen konflik, sorted + tuple/frozenset salinan
    # tabel lokal, dan jumlah Fraction nilai per opsi x
    # label (EGM17 B1: 28 ribu opsi ber-63 secondary dari
    # input ~0,1 MB lolos estimasi ~3,98 juta dari pool
    # 4 juta tetapi berjalan ~6-8 detik/RSS ~204-216 MB).
    # Kini loop Fraction itu diagregat per (item, tanda
    # induk/gold) di bawah dan faktor label dibebankan 6:
    # sisa kerja nyata per label (indeks slot + hash +
    # komponen + tabel) terukur orde 3 mikrodetik/label
    # pada bentuk batas cap, satuan konstruksi ~0,5
    # mikrodetik. Bentuk EGM17 B1 kini ditolak cap memori
    # opsi di atas sebelum konstruksi; faktor 6 membatasi
    # total label-opsi antar bundle lewat pool global.
    estimasi_opsi = sum(
        len_kandidat_per_primary[p_kanonis]
        * (12 + 6 * len(secondary_terurut))
        + len_kandidat_per_primary[p_kanonis]
        * len_kandidat_per_primary[p_kanonis].bit_length() // 2
        for _i, _pred, p_kanonis, secondary_terurut in tak_cocok)
    estimasi_opsi += 4 * len(info_induk) * max(
        1, len(info_induk).bit_length())
    _bebankan_kerja(anggaran, "konstruksi", estimasi_opsi,
                    "supresi konstruksi opsi")
    kandidat_per_primary = {}
    for p_kanonis in primary_berbeda:
        kandidat = []
        for code in (p_kanonis,) + tuple(
                turunan.get(p_kanonis, ())):
            kandidat.extend(
                (info, code)
                for info in induk_per_kanonis.get(code, ()))
        kandidat_per_primary[p_kanonis] = kandidat
    opsi_per_pred = {}
    slot_index = {}
    bobot_slot = []
    cache_iou = {}

    def iou_cache(span_a, span_b):
        kunci = (span_a, span_b)
        hasil = cache_iou.get(kunci)
        if hasil is None:
            hasil = iou(span_a, span_b)
            cache_iou[kunci] = hasil
        return hasil
    diskon_slot = _SUPPRESSION_DISCOUNT_FRACTION
    for i, pred, p_kanonis, secondary_terurut in tak_cocok:
        opsi = []
        # Agregat EGM17 B1: TP/FP/nilai slot opsi hanya
        # bergantung pada (secondary item ini, label
        # secondary yang sudah dimiliki induk, label
        # secondary milik gold induk) — bukan pada induknya
        # sendiri. Induk-induk bertanda sama (kasus padat:
        # induk/gold berlabel disjoint dari secondary item)
        # berbagi satu agregat, jadi jumlah Fraction nilai
        # berjalan sekali per tanda berbeda, bukan per opsi
        # x label (28 ribu opsi x 63 label dulu 1,76 juta
        # tambah Fraction + banding tanda). Irisan tanda
        # adalah operasi set C atas <= 63 label; urutan
        # jumlah Fraction agregat sama persis dengan loop
        # lama (secondary terurut, label induk dilewati),
        # jadi nilai/tp/fp identik bit demi bit. Yang
        # tersisa per opsi hanya indeks slot per label
        # (slot memang per induk), dibebankan faktor label
        # estimasi + cap unit memori di atas.
        himpunan_secondary = set(secondary_terurut)
        cache_agregat = {}
        for info, code in kandidat_per_primary[p_kanonis]:
            induk = info["induk"]
            gold_induk = info["gold_induk"]
            if induk["file"] != pred["file"] \
                    or pred["primary"] == induk["primary"]:
                continue
            alasan = "equivalence" if code == p_kanonis \
                else "precedence_pair"
            tumpang = iou_cache(pred["span"], induk["span"])
            if tumpang < ambang:
                continue
            # N3: wajib juga >= ambang ke gold induk, bukan hanya ke
            # prediksi cocok yang mungkin sudah bergeser dari gold.
            if pred["file"] != gold_induk["file"]:
                continue
            tumpang_gold = iou_cache(pred["span"],
                                     gold_induk["span"])
            if tumpang_gold < ambang:
                continue
            terserap_induk = frozenset(
                himpunan_secondary & info["label_induk"])
            label_tp = frozenset(
                (himpunan_secondary & info["label_gold"])
                - terserap_induk)
            kunci_agregat = (terserap_induk, label_tp)
            agregat = cache_agregat.get(kunci_agregat)
            if agregat is None:
                label_slot = tuple(
                    label for label in secondary_terurut
                    if label not in terserap_induk)
                tp = fp = 0
                nilai_slot = Fraction(0)
                for label in label_slot:
                    reward, penalti = bobot.get(
                        label, _BOBOT_DEFAULT)
                    # Nilai slot supresi didiskon 0,5 < exact
                    # 1,0 (EGM6), seragam TP/FP agar urutan
                    # optimum assignment tidak berubah.
                    # Bobot tidak pernah nol (reward/penalti
                    # > 0), jadi tanda = keanggotaan gold.
                    if label in label_tp:
                        nilai_slot = _tambah_fraction_terbatas(
                            nilai_slot, reward * diskon_slot)
                        tp += 1
                    else:
                        nilai_slot = _tambah_fraction_terbatas(
                            nilai_slot, -penalti * diskon_slot)
                        fp += 1
                agregat = (label_slot, tp, fp, nilai_slot)
                cache_agregat[kunci_agregat] = agregat
            label_slot, tp, fp, nilai_slot = agregat
            slot = []
            for label in label_slot:
                kunci_slot = (info["j"], label)
                idx_slot = slot_index.get(kunci_slot)
                if idx_slot is None:
                    idx_slot = len(bobot_slot)
                    slot_index[kunci_slot] = idx_slot
                    reward, penalti = bobot.get(
                        label, _BOBOT_DEFAULT)
                    bobot_slot.append(
                        (reward if label in label_tp
                         else -penalti) * diskon_slot)
                slot.append(idx_slot)
            opsi.append({
                "induk": info["j"], "alasan": alasan,
                "kept_id": induk["id"],
                "peringkat_induk": info["peringkat"],
                "slot": frozenset(slot), "tp": tp, "fp": fp,
                "nilai_slot": nilai_slot,
                "iou_gold": tumpang_gold, "iou_induk": tumpang,
                "spec": info["spec"]})
        if opsi:
            opsi_per_pred[i] = opsi
    if not opsi_per_pred:
        return {}, []

    items = sorted(opsi_per_pred)
    # Pangkas opsi terdominasi di semua konteks + urutkan kept_id
    # sebelum komponen/DP/lokal (opsi yang dibuang tidak pernah
    # bagian assignment optimum).
    opsi_per_item = _pangkas_opsi_dominasi(
        [opsi_per_pred[i] for i in items], bobot_slot, anggaran)
    # Komponen konflik: item yang berbagi slot harus diputuskan
    # bersama; komponen terpisah independen persis.
    induk_komponen = list(range(len(items)))

    def akar(x):
        while induk_komponen[x] != x:
            induk_komponen[x] = induk_komponen[induk_komponen[x]]
            x = induk_komponen[x]
        return x

    pemilik_slot = {}
    for item, opsi_list in enumerate(opsi_per_item):
        for opsi in opsi_list:
            for s in opsi["slot"]:
                if s in pemilik_slot:
                    a, b = akar(item), akar(pemilik_slot[s])
                    if a != b:
                        induk_komponen[a] = b
                else:
                    pemilik_slot[s] = item
    komponen = {}
    for item in range(len(items)):
        komponen.setdefault(akar(item), []).append(item)

    pilihan = [None] * len(items)
    # Urutan komponen deterministik (item kanonis terkecil dulu)
    # agar pembagian pool global tidak bergantung urutan dict.
    for anggota in sorted(komponen.values(), key=lambda a: a[0]):
        hasil = _assignment_supresi_eksak(anggota, opsi_per_item,
                                         bobot_slot, anggaran)
        if hasil is None:
            hasil = _assignment_supresi_lokal(anggota, opsi_per_item,
                                              bobot_slot, anggaran)
        for item, idx_opsi in zip(anggota, hasil):
            pilihan[item] = idx_opsi

    ter_suppress = {}
    deduped = []
    for item, i in enumerate(items):
        opsi = opsi_per_item[item][pilihan[item]]
        j = opsi["induk"]
        ter_suppress[i] = (j, opsi["alasan"])
        pred = predicted[i]
        deduped.append({"id": pred["id"],
                        "kept_id": predicted[j]["id"],
                        "primary": pred["primary"],
                        "file": pred["file"],
                        "span": list(pred["span"]),
                        "reason": opsi["alasan"]})
    return ter_suppress, deduped


def _ringkas_defect(defect, canon):
    _primary, labels = _label_kanonis(defect, canon)
    return {"id": defect["id"], "primary": defect["primary"],
            "labels": sorted(labels), "file": defect["file"],
            "span": list(defect["span"]), "blocker": defect["blocker"]}


def score_input(raw, alpha_override=None, iou_override=None):
    """Nilai input mentah (dict) -> laporan dict. InputError bila rusak."""
    return _score_data(normalize_input(
        raw, alpha_override, iou_override))


def _score_data(data):
    """Nilai input ternormalisasi -> laporan dict.

    Dipisah dari score_input agar CLI memegang
    data["estimasi_laporan"] (batas atas serialisasi
    pra-scoring, EGM15) untuk memilih encode laporan
    tanpa menormalisasi dua kali."""
    canon = data["canon"]
    alpha = data["alpha"]
    ambang = data["iou_threshold"]
    ambang_fraction = data["iou_threshold_fraction"]
    # Bobot TP/FP akuntansi global: total kemunculan code di semua
    # bundle, sebelum matching/supresi bundle mana pun.
    bobot = _bobot_label_global(data["bundles"], canon)
    # Satu pool anggaran kerja global untuk kredit seri + supresi
    # semua bundle (bukan anggaran segar per bundle/komponen).
    anggaran = _anggaran_global_baru()

    per_code = {}

    def catat_banyak(codes, indeks):
        # indeks 0=tp, 1=fp, 2=fn; satu panggilan per kelompok
        # label, bukan per code (640 ribu panggilan fungsi +
        # setdefault dict per code di fase label — EGM8).
        for code in codes:
            entri = per_code.get(code)
            if entri is None:
                entri = per_code[code] = [0, 0, 0]
            entri[indeks] += 1

    laporan_per_indeks = {}
    total_false_blocker = 0
    jumlah_exact = 0
    # Urutan PROSES bundle kanonis (EGM6): pool anggaran global
    # dibagi semua bundle, jadi saturasi pool tidak boleh
    # bergantung urutan input bundle. Laporan tetap urutan input.
    keturunan = _keturunan_precedence(data["precedence_ancestors"])
    turunan = _turunan_precedence(data["precedence_ancestors"])
    ukuran_kelas = _ukuran_kelas(canon)
    anggota_kelas = {}
    for code, wakil in canon.items():
        anggota_kelas.setdefault(wakil, []).append(code)
    cache_fitur = {}
    cache_tanda = {}
    # Tanda bundle dihitung dalam urutan (digest isi,
    # bundle_id): alokasi pool relasi global di dalam tanda
    # tidak boleh bergantung urutan input bundle (permutasi
    # tidak mengubah bundle mana yang relasinya terdegradasi
    # penanda). Bundle_id WAJIB ikut memutus seri digest
    # (EGM12 B1): bundle ber-isi persis sama ber-bundle_id
    # eksplisit beda dulu seri digest sehingga alokasi relasi
    # mengikuti urutan input (sort stabil), tanda penuh vs
    # penanda degradasi lalu menentukan urutan proses +
    # alokasi kredit, dan skor per-bundle_id berbalik
    # mengikuti permutasi saat pool relasi+kredit jenuh.
    tanda_per_bundle = {}
    for k in sorted(
            range(len(data["bundles"])),
            key=lambda k: (data["bundles"][k]["digest_isi"],
                           data["bundles"][k]["bundle_id"])):
        tanda_per_bundle[k] = _tanda_bundle(
            data["bundles"][k], canon, data["specificity"],
            data["precedence_ancestors"], keturunan, bobot,
            ambang_fraction, turunan, anggota_kelas, ukuran_kelas,
            cache_fitur, anggaran, cache_tanda)
    urutan_bundle = sorted(
        range(len(data["bundles"])),
        key=lambda k: (tanda_per_bundle[k],
                       data["bundles"][k]["digest_isi"],
                       data["bundles"][k]["bundle_id"]))
    for indeks_bundle in urutan_bundle:
        bundle = data["bundles"][indeks_bundle]
        # Sort kanonis + dedup temuan eksak sebelum scoring
        # (EGM6): kapasitas matching unit per temuan eksak,
        # duplikat non-wakil tetap dinilai FP/FN/supresi.
        (predicted, gold, layak_pred, layak_gold,
         kunci_pred, kunci_gold, peringkat_pred,
         peringkat_gold) = _canonical_sort_dedup_findings(
            bundle["predicted"], bundle["gold"], canon,
            data["specificity"], data["precedence_ancestors"],
            bobot, keturunan, turunan, anggota_kelas,
            ukuran_kelas, cache_fitur, cache_tanda)
        # Tepi kandidat matching lewat indeks, bukan matriks
        # padat (EGM8 B3): gold diindeks per label dan per
        # berkas; strategi enumerasi yang lebih murah yang
        # dipakai — posting label (label disjoint = nol tepi
        # kandidat, dulu irisan label 1000x1000x64 = 25 detik
        # sebelum IoU/cap sempat memeriksa) atau pasangan
        # seberkas dengan cek IoU integer SEBELUM irisan label.
        # Estimasi kerja enumerasi dibebankan pool konstruksi
        # global sebelum enumerasi; kerja tepi/digit + irisan
        # per pasangan tanda tangan label berbeda dibebankan
        # per unit SEBELUM tepi/irisan itu dibangun (batas atas
        # kandidat sebelum filter berkas/IoU terlalu kasar:
        # diagonal 1000x1000 label sama span disjoint kandidat
        # postingnya sejuta tetapi tepinya hanya 1000). Irisan
        # dibebankan 3 x min(jumlah label prediksi, gold)
        # pasangan tanda tangan AKTUAL itu (EGM10 B1) — bukan
        # rata-rata label bundle, yang ditarik turun filler
        # 1-label: 34 bundle 80x80 ber-64 label + 920 filler
        # dulu lolos pool padahal jumlah Fraction irisan
        # 63 label per pasangan berjalan 23,3 detik. Di atas
        # sisa pool ditolak fail-closed.
        info_pred = [_label_kanonis(d, canon) for d in predicted]
        info_gold = [_label_kanonis(d, canon) for d in gold]
        gold_per_label = {}
        gold_per_berkas = {}
        for j_gold, g in enumerate(gold):
            if j_gold not in layak_gold:
                continue
            gold_per_berkas.setdefault(g["file"],
                                       []).append(j_gold)
            for code in info_gold[j_gold][1]:
                gold_per_label.setdefault(code, []).append(j_gold)
        sig_pred = {}
        sig_id_pred = []
        for _primary, labels in info_pred:
            sig_id_pred.append(sig_pred.setdefault(
                frozenset(labels), len(sig_pred)))
        sig_gold = {}
        sig_id_gold = []
        for _primary, labels in info_gold:
            sig_id_gold.append(sig_gold.setdefault(
                frozenset(labels), len(sig_gold)))
        posting_total = 0
        kandidat_atas = 0
        berkas_total = 0
        for i_pred, pred in enumerate(predicted):
            if i_pred not in layak_pred:
                continue
            posting_i = sum(len(gold_per_label.get(code, ()))
                            for code in info_pred[i_pred][1])
            posting_total += posting_i
            kandidat_atas += min(len(layak_gold), posting_i)
            berkas_total += len(gold_per_berkas.get(
                pred["file"], ()))
        pakai_indeks_label = posting_total <= berkas_total
        enumerasi_total = posting_total if pakai_indeks_label \
            else berkas_total
        if not pakai_indeks_label:
            kandidat_atas = berkas_total
        _bebankan_kerja(
            anggaran, "konstruksi", enumerasi_total * 2,
            "matching enumerasi tepi kandidat")
        # Sisa pool konstruksi untuk tepi + irisan tanda tangan
        # yang benar-benar dibangun; dibebankan per unit di
        # bawah sebelum unitnya dibangun, lalu dikurangkan
        # totalnya sesudah enumerasi bundle ini.
        kerja_tepi_sig = [0]

        def bebankan_tepi_sig(jumlah, konteks):
            kerja_tepi_sig[0] += jumlah
            if kerja_tepi_sig[0] > anggaran["konstruksi"]:
                raise InputError(
                    f"{konteks}: kerja tepi/irisan kandidat "
                    f"melebihi sisa pool konstruksi global "
                    f"{anggaran['konstruksi']} satuan (input "
                    f"terlalu padat/besar — pecah bundle atau "
                    f"kurangi cacat/label per bundle)")

        cache_reward = {}

        def reward_irisan(i_pred, j_gold):
            kunci_cache = (sig_id_pred[i_pred], sig_id_gold[j_gold])
            hasil = cache_reward.get(kunci_cache)
            if hasil is None:
                p_labels = info_pred[i_pred][1]
                g_labels = info_gold[j_gold][1]
                # 3 x min label aktual (EGM10 B1): iterasi
                # sisi kecil + lookup bobot + jumlah Fraction
                # atas irisan (<= sisi kecil) — dibebankan
                # SEBELUM irisan dibangun, filler 1-label di
                # bundle yang sama tidak menurunkannya.
                bebankan_tepi_sig(
                    3 * min(len(p_labels), len(g_labels)),
                    "matching irisan label kandidat")
                kecil, besar = (p_labels, g_labels) \
                    if len(p_labels) <= len(g_labels) \
                    else (g_labels, p_labels)
                irisan = sorted(code for code in kecil
                                if code in besar)
                hasil = (float(_jumlah_fraction_terbatas(
                    bobot[code][0] for code in irisan)),
                    bool(irisan))
                cache_reward[kunci_cache] = hasil
            return hasil

        # Komponen layak dilacak sambil tepi dibangun: kerja
        # Hungarian komponen yang melewati sisa pool matching
        # global ditolak dini (fail-closed) tanpa membangun
        # seluruh tepi padat (EGM8 B4).
        induk_uf = list(range(len(predicted) + len(gold)))
        hitung_baris = [1] * len(predicted) + [0] * len(gold)
        hitung_kolom = [0] * len(predicted) + [1] * len(gold)

        def akar_uf(x):
            while induk_uf[x] != x:
                induk_uf[x] = induk_uf[induk_uf[x]]
                x = induk_uf[x]
            return x

        ambang_num = ambang_fraction.numerator
        ambang_den = ambang_fraction.denominator
        tepi_biaya = {}
        manfaat_tepi = {}
        komposisi_tepi = [{} for _ in range(5)]
        peringkat_tepi = {}
        lebar_gold = (max(peringkat_gold) + 1) if peringkat_gold \
            else 1

        tepi_kandidat = []

        def catat_tepi(i_pred, j_gold, inter, union, reward):
            # Tepi dicatat dulu, biaya/manfaat dibangun sesudah
            # kredit seri dihitung hanya untuk tepi ini
            # (EGM16 B1: manfaat induk x gold di luar tepi
            # kandidat matching tidak pernah dipakai).
            bebankan_tepi_sig(8, "matching konstruksi tepi")
            a_uf = akar_uf(i_pred)
            b_uf = akar_uf(len(predicted) + j_gold)
            if a_uf != b_uf:
                induk_uf[a_uf] = b_uf
                hitung_baris[b_uf] += hitung_baris[a_uf]
                hitung_kolom[b_uf] += hitung_kolom[a_uf]
                if min(hitung_baris[b_uf],
                       hitung_kolom[b_uf]) ** 2 \
                        * max(hitung_baris[b_uf],
                              hitung_kolom[b_uf]) \
                        > anggaran["matching"]:
                    raise InputError(
                        f"matching: kerja Hungarian komponen "
                        f"melebihi sisa pool matching global "
                        f"{anggaran['matching']} satuan (total "
                        f"seluruh input ber-cap "
                        f"{MAX_MATCHING_WORK} — matriks layak "
                        f"terlalu padat/besar, pecah bundle atau "
                        f"kurangi cacat per bundle)")
            tepi_kandidat.append(
                (i_pred, j_gold, inter, union, reward))

        for i_pred, pred in enumerate(predicted):
            if i_pred not in layak_pred:
                continue
            awal_p, akhir_p = pred["span"]
            panjang_p = akhir_p - awal_p + 1
            if pakai_indeks_label:
                kandidat_gold = []
                terlihat = set()
                for code in info_pred[i_pred][1]:
                    for j_gold in gold_per_label.get(code, ()):
                        if j_gold not in terlihat:
                            terlihat.add(j_gold)
                            kandidat_gold.append(j_gold)
            else:
                kandidat_gold = gold_per_berkas.get(
                    pred["file"], ())
            for j_gold in kandidat_gold:
                g = gold[j_gold]
                if g["file"] != pred["file"]:
                    continue
                awal_g, akhir_g = g["span"]
                inter = min(akhir_p, akhir_g) \
                    - max(awal_p, awal_g) + 1
                if inter <= 0:
                    continue
                union = panjang_p + (akhir_g - awal_g + 1) - inter
                if inter * ambang_den < union * ambang_num:
                    continue
                reward, ada_irisan = reward_irisan(i_pred, j_gold)
                if not ada_irisan:
                    continue
                catat_tepi(i_pred, j_gold, inter, union, reward)
        anggaran["konstruksi"] -= kerja_tepi_sig[0]
        # Kredit seri konsekuensi supresi (EGM4) + manfaat eksak
        # anti-saturasi (EGM6): pemenang seri yang menyerap yang
        # kalah didahulukan atas id/urutan input. Hasil sparse
        # per grup (EGM8 B1/B3) dan hanya pasangan tepi
        # kandidat matching di atas (EGM16 B1), bukan seluruh
        # induk x gold.
        (kredit_grup, manfaat_grup, komposisi_grup,
         grup_pred_of, grup_gold_of) = _kredit_supresi_seri(
            predicted, gold, canon, data["precedence_closure"],
            ambang_fraction, bobot, anggaran,
            kembalikan_manfaat=True,
            ancestors=data["precedence_ancestors"],
            pasangan_tepi=[(i_pred, j_gold)
                           for i_pred, j_gold, _inter, _union,
                           _reward in tepi_kandidat])
        for i_pred, j_gold, inter, union, reward in tepi_kandidat:
            pred = predicted[i_pred]
            g = gold[j_gold]
            p_primary, p_labels = info_pred[i_pred]
            g_primary, g_labels = info_gold[j_gold]
            if p_primary == g_primary:
                tingkat = 0.0
            elif p_primary in g_labels or g_primary in p_labels:
                tingkat = 0.25
            else:
                tingkat = 0.5
            grup_a = grup_pred_of[i_pred]
            grup_g = grup_gold_of[j_gold]
            kredit = kredit_grup.get(
                (grup_a, grup_g),
                kredit_grup.get((grup_a, -1), 0.0))
            # Hierarki epsilon seri (keputusan eksplisit):
            # blocker dulu (1e-9/sisi), lalu kredit konsekuensi
            # supresi (maks 4e-10), lalu jumlah label
            # prediksi+gold yang lebih sedikit (5e-12/label).
            tepi_biaya[(i_pred, j_gold)] = (
                tingkat - reward
                + alpha * (1.0 - inter / union)
                - _BLOCKER_TIE_EPSILON
                * (bool(pred["blocker"]) + bool(g["blocker"]))
                - kredit
                + _LABEL_COUNT_TIE_EPSILON
                * (min(len(p_labels), 10)
                   + min(len(g_labels), 10)))
            manfaat = manfaat_grup.get(
                (grup_a, grup_g), manfaat_grup.get((grup_a, -1)))
            if manfaat:
                manfaat_tepi[(i_pred, j_gold)] = manfaat
            komposisi = komposisi_grup.get(
                (grup_a, grup_g), komposisi_grup.get((grup_a, -1)))
            if komposisi and any(komposisi):
                for k in range(5):
                    if komposisi[k]:
                        komposisi_tepi[k][(i_pred, j_gold)] = \
                            komposisi[k]
            # Peringkat kunci pasangan (tanda struktural + isi
            # label, tanpa id) digit seri terakhir sesudah
            # manfaat + komposisi (EGM7 B1).
            peringkat_tepi[(i_pred, j_gold)] = (
                peringkat_pred[i_pred] * lebar_gold
                + peringkat_gold[j_gold])
        pairs = _optimal_matching_sparse(
            len(predicted), len(gold), tepi_biaya,
            manfaat_tepi or None, peringkat_tepi,
            komposisi_tepi, anggaran)
        pred_cocok = {i for i, _j, _c in pairs}
        gold_cocok = {j for _i, j, _c in pairs}
        ter_suppress, deduped = suppress_duplicates(
            predicted, gold, {i: j for i, j, _c in pairs}, canon,
            data["specificity"], data["precedence_closure"],
            ambang_fraction, bobot, anggaran, turunan=turunan)
        # Secondary ter-suppress digabung ke induk cocoknya untuk
        # akuntansi label (sesudah matching; biaya tak berubah).
        secondary_gabungan = {}
        merged_from = {}
        for i, (j, _alasan) in sorted(ter_suppress.items()):
            secondary_gabungan.setdefault(j, []).extend(
                predicted[i]["secondary"])
            merged_from.setdefault(j, []).append(predicted[i]["id"])

        matched = []
        label_exact = True
        for i, j, biaya in pairs:
            efektif = dict(predicted[i])
            efektif["secondary"] = (list(predicted[i]["secondary"])
                                    + secondary_gabungan.get(i, []))
            p_primary, p_labels = _label_kanonis(efektif, canon)
            g_primary, g_labels = _label_kanonis(gold[j], canon)
            catat_banyak(p_labels & g_labels, 0)
            catat_banyak(p_labels - g_labels, 1)
            catat_banyak(g_labels - p_labels, 2)
            # label_exact TIDAK komposit: dinilai atas label prediksi
            # cocok itu sendiri, bukan label efektif hasil gabungan
            # supresi (kredit TP per-code tetap komposit di atas).
            # Primary tertukar dengan secondary juga bukan label-exact
            # walau himpunan labelnya identik.
            sendiri_primary, sendiri_labels = _label_kanonis(
                predicted[i], canon)
            if sendiri_labels != g_labels \
                    or sendiri_primary != g_primary:
                label_exact = False
            matched.append({
                "predicted_id": predicted[i]["id"],
                "gold_id": gold[j]["id"],
                "iou": round(float(iou(predicted[i]["span"],
                                       gold[j]["span"])), 6),
                "cost": round(biaya, 6),
                "matched_labels": sorted(p_labels & g_labels),
                "merged_from": merged_from.get(i, [])})
        unmatched_pred = [predicted[i] for i in range(len(predicted))
                          if i not in pred_cocok
                          and i not in ter_suppress]
        unmatched_gold = [gold[j] for j in range(len(gold))
                          if j not in gold_cocok]
        for pred in unmatched_pred:
            catat_banyak(_label_kanonis(pred, canon)[1], 1)
        for g in unmatched_gold:
            catat_banyak(_label_kanonis(g, canon)[1], 2)
        false_blockers = [d["id"] for d in unmatched_pred if d["blocker"]]
        total_false_blocker += len(false_blockers)
        strict = not unmatched_pred and not unmatched_gold
        jumlah_exact += 1 if strict else 0
        laporan_per_indeks[indeks_bundle] = {
            "bundle_id": bundle["bundle_id"],
            "matched": matched,
            "unmatched_predicted": [_ringkas_defect(d, canon)
                                    for d in unmatched_pred],
            "unmatched_gold": [_ringkas_defect(d, canon)
                               for d in unmatched_gold],
            "deduped_predicted": deduped,
            "false_blockers": false_blockers,
            "strict_exact_match": strict,
            # Nol ter-suppress juga wajib: laporan ekstra yang
            # terserap bukan atribusi label yang persis.
            "label_exact_match": bool(strict and label_exact
                                      and not deduped),
            "counts": {"gold": len(gold),
                       "predicted_raw": len(bundle["predicted"]),
                       "predicted_kept": len(predicted) - len(deduped),
                       "matched": len(pairs),
                       "unmatched_predicted": len(unmatched_pred),
                       "unmatched_gold": len(unmatched_gold),
                       "deduped": len(deduped),
                       "false_blockers": len(false_blockers)},
        }

    def metrik(tp, fp, fn):
        precision = tp / (tp + fp) if tp + fp else None
        recall = tp / (tp + fn) if tp + fn else None
        f1 = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None
        return precision, recall, f1

    # Gerbang eksak sebelum per_code_out dibangun (EGM11
    # B1, pertahanan lapis kedua sesudah estimasi pra-
    # pindai): ukuran entri per_code aktual tidak boleh
    # melewati cap estimasi yang sama.
    estimasi_aktual = sum(
        _PER_CODE_ENTRY_OVERHEAD + len(code)
        for code in per_code)
    if estimasi_aktual > MAX_PER_CODE_ESTIMATE_CHARS:
        raise InputError(
            f"input: estimasi laporan per_code "
            f"{estimasi_aktual} karakter dari "
            f"{len(per_code)} code melebihi cap estimasi "
            f"{MAX_PER_CODE_ESTIMATE_CHARS} karakter "
            f"(pecah bundle atau kurangi code distinct)")
    per_code_out = {}
    micro_tp = micro_fp = micro_fn = 0
    jumlah_macro = [0.0, 0.0, 0.0]
    hitung_macro = [0, 0, 0]
    for code in sorted(per_code):
        tp, fp, fn = per_code[code]
        precision, recall, f1 = metrik(tp, fp, fn)
        per_code_out[code] = {
            "tp": tp, "fp": fp, "fn": fn,
            "precision": precision, "recall": recall, "f1": f1,
            "support_gold": tp + fn, "predicted": tp + fp}
        micro_tp += tp
        micro_fp += fp
        micro_fn += fn
        for k, nilai in enumerate((precision, recall, f1)):
            if nilai is not None:
                jumlah_macro[k] += nilai
                hitung_macro[k] += 1
    m_precision, m_recall, m_f1 = metrik(micro_tp, micro_fp, micro_fn)

    def macro(k):
        return jumlah_macro[k] / hitung_macro[k] \
            if hitung_macro[k] else None

    total_bundle = len(data["bundles"])
    return {
        "bundles": [laporan_per_indeks[k]
                    for k in range(len(data["bundles"]))],
        "per_code": per_code_out,
        "macro_precision": macro(0),
        "macro_recall": macro(1),
        "macro_f1": macro(2),
        "micro": {"tp": micro_tp, "fp": micro_fp, "fn": micro_fn,
                  "precision": m_precision, "recall": m_recall,
                  "f1": m_f1},
        "strict_bundle_exact_match": {
            "exact": jumlah_exact, "total": total_bundle,
            "rate": jumlah_exact / total_bundle if total_bundle else None},
        "false_blockers_total": total_false_blocker,
        "parameters": {"iou_threshold": ambang, "alpha": alpha,
                       "equivalence_classes": data["equivalence_classes"],
                       "specificity": data["specificity"],
                       "precedence_pairs": [list(pasangan) for pasangan
                                            in data["precedence_pairs"]],
                       "precedence_depth_cap": PRECEDENCE_DEPTH_CAP,
                       "precedence_closure_pairs":
                           len(data["precedence_closure"]),
                       "precedence_audit": data["precedence_audit"],
                       "exact_match_weight": EXACT_MATCH_WEIGHT,
                       "suppression_discount": SUPPRESSION_DISCOUNT}
    }


# ---------------------------------------------------------------- self-test

def self_test():
    import contextlib
    import io
    import itertools
    import random
    import tempfile

    checks = []
    # Jam cek durasi: 19 cek komputasi in-process memakai
    # time.process_time() (detik CPU, ambang sama) agar load
    # eksternal mesin bersama tidak membuat merah palsu;
    # regresi kompleksitas tetap menaikkan CPU. Tiga cek
    # hang/I/O (symlink /dev/zero yang dibaca sampai cap,
    # FIFO tanpa penulis, FIFO berpenulis timeout) tetap
    # monotonic wall-clock: semantiknya tidak menggantung.

    def check(name, cond):
        assert cond, name
        checks.append(name)

    def approx(a, b, eps=1e-9):
        return a is not None and abs(a - b) <= eps

    # --- Hungarian vs brute-force: matriks persegi acak seed tetap.
    rng = random.Random(20261212)
    for n in range(1, 8):
        for _trial in range(60):
            matriks = [[rng.randint(0, 30) for _ in range(n)]
                       for _ in range(n)]
            assignment, total = hungarian(matriks)
            optimum = min(
                sum(matriks[i][perm[i]] for i in range(n))
                for perm in itertools.permutations(range(n)))
            assert sorted(assignment) == list(range(n)), "permutasi"
            assert total == optimum, f"Hungarian n={n}: {total} != {optimum}"
        checks.append(f"Hungarian == brute-force persegi n={n} (60 acak)")
    # Kasus greedy gagal: greedy baris-pertama = 101, optimum = 4.
    _a, total_greedy_case = hungarian([[1, 2], [2, 100]])
    check("Hungarian mengalahkan greedy [[1,2],[2,100]] -> 4",
          total_greedy_case == 4)
    # n besar: bukan brute-force — selesai cepat, permutasi sah, dan
    # total <= total greedy baris-demi-baris.
    besar = [[rng.randint(0, 1000) for _ in range(70)] for _ in range(70)]
    assignment_besar, total_besar = hungarian(besar)
    sisa = set(range(70))
    total_greedy = 0
    for i in range(70):
        j = min(sisa, key=lambda c: besar[i][c])
        sisa.remove(j)
        total_greedy += besar[i][j]
    check("Hungarian n=70 permutasi sah + total <= greedy",
          sorted(assignment_besar) == list(range(70))
          and total_besar <= total_greedy)
    # P7 skala biaya: selisih 10^-7 (di bawah resolusi skala lama
    # 10^6) harus terbedakan skala 10^12 — diagonal menang.
    pairs_halus = _optimal_matching([[0.5, 0.5000001],
                                     [0.5000001, 0.5]])
    check("P7 selisih biaya 1e-7 terbedakan (skala 1e12)",
          [(i, j) for i, j, _c in pairs_halus] == [(0, 0), (1, 1)])
    # P7 inf dinamis: biaya int jauh di atas 10^18 tetap optimum
    # (inf konstanta lama akan pecah di sini).
    _a, total_raksasa = hungarian([[10 ** 19, 3 * 10 ** 19],
                                   [3 * 10 ** 19, 10 ** 19]])
    check("P7 Hungarian biaya > 1e18: inf dinamis, optimum 2e19",
          total_raksasa == 2 * 10 ** 19)

    # --- _optimal_matching vs brute-force matching (persegi-panjang,
    # tepi tak-layak): kardinalitas maksimum lalu biaya minimum.
    def brute_matching(costs):
        n_rows = len(costs)
        n_cols = len(costs[0]) if n_rows else 0
        terbaik = (0, 0.0)  # (kardinalitas, -biaya) dimaksimalkan
        for pilihan in itertools.product(range(-1, n_cols),
                                         repeat=n_rows):
            kolom = [j for j in pilihan if j >= 0]
            if len(set(kolom)) != len(kolom):
                continue
            if any(costs[i][j] is None
                   for i, j in enumerate(pilihan) if j >= 0):
                continue
            biaya = sum(costs[i][j] for i, j in enumerate(pilihan)
                        if j >= 0)
            terbaik = max(terbaik, (len(kolom), -biaya))
        return terbaik[0], -terbaik[1]

    for (n_rows, n_cols) in [(1, 3), (3, 1), (3, 4), (4, 3), (4, 4)]:
        for _trial in range(40):
            costs = [[None if rng.random() < 0.4
                      else round(rng.random(), 3)
                      for _ in range(n_cols)] for _ in range(n_rows)]
            pairs = _optimal_matching(costs)
            kard_brute, biaya_brute = brute_matching(costs)
            assert len(pairs) == kard_brute, (costs, pairs)
            assert approx(sum(c for _i, _j, c in pairs), biaya_brute,
                          1e-6), (costs, pairs)
        checks.append(f"matching optimal == brute-force {n_rows}x{n_cols} "
                      f"(40 acak, tepi tak-layak)")

    # --- EGM5 Hungarian rectangular efisien: baris <= kolom tanpa
    # pad persegi (pad max^3 membuat 500x2 kubik), transpose untuk
    # matriks tinggi. Brute-force permutasi kolom untuk bentuk lebar.
    for (n_rows, n_cols) in [(1, 5), (2, 5), (3, 4)]:
        for _trial in range(40):
            matriks = [[rng.randint(0, 30) for _ in range(n_cols)]
                       for _ in range(n_rows)]
            assignment, total = hungarian(matriks)
            optimum = min(
                sum(matriks[i][perm[i]] for i in range(n_rows))
                for perm in itertools.permutations(range(n_cols),
                                                   n_rows))
            assert len(set(assignment)) == n_rows, "kolom berbeda"
            assert total == optimum, (matriks, total, optimum)
        checks.append(f"EGM5 Hungarian rectangular {n_rows}x{n_cols} "
                      f"== brute-force (40 acak)")
    import time as _time_rect
    mulai_rect = _time_rect.process_time()
    pairs_tinggi = _optimal_matching(
        [[0.0 if i == j else 10.0 for j in range(2)]
         for i in range(500)])
    pairs_lebar = _optimal_matching(
        [[0.0 if i == j else 10.0 for j in range(500)]
         for i in range(2)])
    durasi_rect = _time_rect.process_time() - mulai_rect
    check("EGM5 matching rectangular 500x2 + 2x500 optimum, "
          "tanpa pad persegi kubik",
          [(i, j) for i, j, _c in pairs_tinggi] == [(0, 0), (1, 1)]
          and [(i, j) for i, j, _c in pairs_lebar] == [(0, 0), (1, 1)]
          and durasi_rect < 5)
    check("EGM5 matching rectangular tak-layak semua -> kosong",
          _optimal_matching([[None], [None], [None]]) == []
          and _optimal_matching([[None, None]]) == [])

    # --- Greedy urutan-input gagal, Hungarian tidak: prediksi A cocok
    # ke dua gold, B hanya ke gold-1; A duluan tidak boleh merebut.
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [1, 10]},
                 {"id": "g2", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [5, 14]}],
        "predicted": [{"id": "pA", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [3, 12]},
                      {"id": "pB", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [1, 10]}]})
    pasangan = {(m["predicted_id"], m["gold_id"])
                for m in rep["bundles"][0]["matched"]}
    check("assignment global: pA->g2, pB->g1 (greedy gagal)",
          pasangan == {("pA", "g2"), ("pB", "g1")}
          and rep["bundles"][0]["strict_exact_match"] is True)

    # --- Graft 2-4 cacat + distractor.
    katalog = [("K-CODE-01", "a.py", [10, 20]),
               ("K-DATA-02", "b.py", [30, 40]),
               ("K-TEST-03", "c.py", [50, 60]),
               ("K-SEC-02", "d.py", [70, 80])]
    for k in (2, 3, 4):
        gold = [{"id": f"g{t + 1}", "criterion": c, "file": f,
                 "span": list(s)} for t, (c, f, s) in enumerate(katalog[:k])]
        pred_bersih = [{"id": f"p{t + 1}", "criterion": c, "file": f,
                        "span": list(s)}
                       for t, (c, f, s) in enumerate(katalog[:k])]
        pred_acak = list(reversed(pred_bersih))  # urutan bukan posisi
        rep_bersih = score_input({"gold": gold, "predicted": pred_acak})
        b = rep_bersih["bundles"][0]
        check(f"graft {k} cacat tanpa distractor -> strict exact",
              b["counts"]["matched"] == k
              and b["strict_exact_match"] is True
              and rep_bersih["macro_f1"] == 1.0
              and rep_bersih["false_blockers_total"] == 0)
        distractor = {"id": "pX", "criterion": "K-DOC-01",
                      "file": katalog[0][1], "span": list(katalog[0][2])}
        rep_dist = score_input({"gold": gold,
                                "predicted": pred_acak + [distractor]})
        b = rep_dist["bundles"][0]
        check(f"graft {k} cacat + distractor -> semua ketemu, "
              f"distractor unmatched + false blocker",
              b["counts"]["matched"] == k
              and [d["id"] for d in b["unmatched_predicted"]] == ["pX"]
              and b["false_blockers"] == ["pX"]
              and b["strict_exact_match"] is False
              and rep_dist["per_code"]["K-DOC-01"]["fp"] == 1)
    # Distractor non-blocker: tetap FP + merusak strict, bukan false blocker.
    rep_nb = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [1, 5]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE-01", "file": "a.py",
                       "span": [1, 5]},
                      {"id": "p2", "criterion": "K-DOC-01", "file": "a.py",
                       "span": [1, 5], "blocker": False}]})
    check("distractor non-blocker: FP tapi bukan false blocker",
          rep_nb["false_blockers_total"] == 0
          and rep_nb["bundles"][0]["strict_exact_match"] is False
          and rep_nb["per_code"]["K-DOC-01"]["fp"] == 1)

    # --- Syarat cocok: berkas beda / kriteria beda tidak cocok.
    for nama, pred in [
            ("berkas beda", {"id": "p1", "criterion": "K-CODE-01",
                             "file": "lain.py", "span": [1, 10]}),
            ("kriteria beda", {"id": "p1", "criterion": "K-DATA-01",
                               "file": "a.py", "span": [1, 10]})]:
        rep = score_input({
            "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                      "span": [1, 10]}],
            "predicted": [pred]})
        check(f"tidak cocok: {nama} -> unmatched dua sisi",
              rep["bundles"][0]["counts"]["matched"] == 0
              and len(rep["bundles"][0]["unmatched_gold"]) == 1
              and len(rep["bundles"][0]["unmatched_predicted"]) == 1)

    # --- IoU batas: tepat 0,5 lolos, di bawah gagal.
    check("IoU [1,3]/[2,4] == 0,5 persis", iou((1, 3), (2, 4)) == 0.5)
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [1, 3]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [2, 4]}]})
    check("IoU tepat ambang 0,5 -> cocok (>=)",
          rep["bundles"][0]["counts"]["matched"] == 1)
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [1, 100]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [35, 134]}]})
    check("IoU 66/134 = 0,4925 < 0,5 -> tidak cocok",
          rep["bundles"][0]["counts"]["matched"] == 0)
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [1, 100]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [34, 133]}]})
    check("IoU 67/133 = 0,5038 > 0,5 -> cocok",
          rep["bundles"][0]["counts"]["matched"] == 1)

    # --- Equivalence classes.
    rep = score_input({
        "equivalence_classes": [["K-DOC-01", "K-DOC-02"]],
        "gold": [{"id": "g1", "criterion": "K-DOC-01", "file": "a.md",
                  "span": [1, 5]}],
        "predicted": [{"id": "p1", "criterion": "K-DOC-02",
                       "file": "a.md", "span": [1, 5]}]})
    check("equivalence: K-DOC-02 cocok K-DOC-01, TP di code kanonis",
          rep["bundles"][0]["counts"]["matched"] == 1
          and rep["per_code"]["K-DOC-01"]["tp"] == 1
          and "K-DOC-02" not in rep["per_code"])
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-DOC-01", "file": "a.md",
                  "span": [1, 5]}],
        "predicted": [{"id": "p1", "criterion": "K-DOC-02",
                       "file": "a.md", "span": [1, 5]}]})
    check("tanpa equivalence class: K-DOC-02 tidak cocok K-DOC-01",
          rep["bundles"][0]["counts"]["matched"] == 0)

    # --- Multi-label primary/secondary.
    rep = score_input({
        "gold": [{"id": "g1", "primary": "K-CODE-01",
                  "secondary": ["K-TEST-03"], "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "p1", "primary": "K-TEST-03",
                       "secondary": ["K-DOC-01"], "file": "a.py",
                       "span": [1, 10]}]})
    b = rep["bundles"][0]
    # Biaya: tingkat 0,25 - reward TP TEST 0,4/(1+1) = 0,05.
    # DOC sampah tidak masuk biaya (FP di pilihan mana pun).
    check("multi-label: primary pred = secondary gold -> cocok",
          b["counts"]["matched"] == 1
          and b["matched"][0]["matched_labels"] == ["K-TEST-03"]
          and approx(b["matched"][0]["cost"], 0.05))
    check("multi-label per-code: TEST TP, CODE FN, DOC FP",
          rep["per_code"]["K-TEST-03"]["tp"] == 1
          and rep["per_code"]["K-CODE-01"]["fn"] == 1
          and rep["per_code"]["K-DOC-01"]["fp"] == 1
          and b["strict_exact_match"] is True
          and b["label_exact_match"] is False)
    rep = score_input({
        "gold": [{"id": "g1", "primary": "K-CODE-01",
                  "secondary": ["K-TEST-03"], "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "p1", "primary": "K-CODE-01",
                       "secondary": ["K-TEST-03"], "file": "a.py",
                       "span": [1, 10]}]})
    check("multi-label identik -> label_exact_match",
          rep["bundles"][0]["label_exact_match"] is True
          and rep["macro_f1"] == 1.0)
    # P8: primary/secondary tertukar — himpunan label identik dan
    # per-code TP penuh, tetapi BUKAN label_exact sempurna.
    rep = score_input({
        "gold": [{"id": "g1", "primary": "K-CODE-01",
                  "secondary": ["K-TEST-03"], "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "p1", "primary": "K-TEST-03",
                       "secondary": ["K-CODE-01"], "file": "a.py",
                       "span": [1, 10]}]})
    b = rep["bundles"][0]
    check("P8 primary tertukar: cocok + strict, bukan label_exact",
          b["counts"]["matched"] == 1
          and b["strict_exact_match"] is True
          and b["label_exact_match"] is False
          and rep["macro_f1"] == 1.0)

    # --- Alpha mengubah pemenang: primary cocok IoU 0,5 vs secondary
    # cocok IoU 1,0 atas satu gold.
    dasar_alpha = {
        "gold": [{"id": "g1", "primary": "K-CODE-01",
                  "secondary": ["K-TEST-03"], "file": "a.py",
                  "span": [1, 3]}],
        "predicted": [{"id": "pPrimer", "primary": "K-CODE-01",
                       "file": "a.py", "span": [2, 4]},
                      {"id": "pSekunder", "primary": "K-TEST-03",
                       "file": "a.py", "span": [1, 3]}]}
    # Keduanya meraih satu TP langka (reward 0,2 sama), jadi alpha
    # tetap yang membalik pemenang: pPrimer tingkat 0 - 0,2 +
    # alpha*0,5; pSekunder tingkat 0,25 - 0,2 + alpha*0 = 0,05.
    rep = score_input({**dasar_alpha, "alpha": 1.0})
    check("alpha=1: secondary IoU penuh (0,05) mengalahkan "
          "primary IoU 0,5 (0,3)",
          rep["bundles"][0]["matched"][0]["predicted_id"] == "pSekunder")
    rep = score_input({**dasar_alpha, "alpha": 0.1})
    check("alpha=0,1: primary IoU 0,5 (-0,15) mengalahkan secondary",
          rep["bundles"][0]["matched"][0]["predicted_id"] == "pPrimer")

    # --- Supresi pasca-matching: pasangan eksplisit generik->spesifik.
    rep = score_input({
        "specificity": {"K-CODE-01": 10, "K-GEN-01": 1},
        "precedence_pairs": [["K-GEN-01", "K-CODE-01"]],
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "pUmum", "criterion": "K-GEN-01",
                       "secondary": ["K-DOC-01"], "file": "a.py",
                       "span": [1, 10]},
                      {"id": "pSpesifik", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [1, 10]}]})
    b = rep["bundles"][0]
    check("pasangan eksplisit: generik ter-suppress oleh spesifik cocok",
          b["counts"]["predicted_kept"] == 1
          and b["deduped_predicted"][0]["id"] == "pUmum"
          and b["deduped_predicted"][0]["kept_id"] == "pSpesifik"
          and b["deduped_predicted"][0]["reason"] == "precedence_pair"
          and b["matched"][0]["merged_from"] == ["pUmum"]
          and b["counts"]["matched"] == 1
          and b["strict_exact_match"] is True)
    check("pasangan eksplisit: secondary ter-suppress tergabung "
          "(DOC jadi FP, GEN tidak dihitung)",
          rep["per_code"]["K-DOC-01"]["fp"] == 1
          and "K-GEN-01" not in rep["per_code"])
    # Specificity/precedence SAJA (tanpa pasangan eksplisit) bukan
    # relasi generik->spesifik: tidak ada supresi.
    for nama, ekstra in [
            ("specificity", {"specificity": {"K-CODE-01": 10,
                                              "K-GEN-01": 1}}),
            ("precedence daftar", {"precedence": ["K-CODE-01",
                                                   "K-GEN-01"]})]:
        rep = score_input({
            **ekstra,
            "gold": [{"id": "g1", "criterion": "K-CODE-01",
                      "file": "a.py", "span": [1, 10]}],
            "predicted": [{"id": "pUmum", "criterion": "K-GEN-01",
                           "file": "a.py", "span": [1, 10]},
                          {"id": "pSpesifik", "criterion": "K-CODE-01",
                           "file": "a.py", "span": [1, 10]}]})
        check(f"{nama} saja tanpa pasangan eksplisit: tidak di-suppress, "
              f"generik FP",
              rep["bundles"][0]["counts"]["deduped"] == 0
              and rep["per_code"]["K-GEN-01"]["fp"] == 1)

    # --- P1 (B1): dua cacat span SAMA kode berbeda, keduanya terdaftar
    # specificity, prediksi persis keduanya -> nilai penuh, bukan
    # separuh. Bahkan pasangan eksplisit tidak boleh membuang prediksi
    # yang cocok ke gold berbeda (sadar-gold).
    for nama, ekstra in [
            ("specificity terdaftar",
             {"specificity": {"K-CODE-01": 10, "K-DATA-01": 5}}),
            ("pasangan eksplisit",
             {"precedence_pairs": [["K-DATA-01", "K-CODE-01"]]})]:
        rep = score_input({
            **ekstra,
            "gold": [{"id": "g1", "criterion": "K-CODE-01",
                      "file": "a.py", "span": [1, 10]},
                     {"id": "g2", "criterion": "K-DATA-01",
                      "file": "a.py", "span": [1, 10]}],
            "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                           "file": "a.py", "span": [1, 10]},
                          {"id": "p2", "criterion": "K-DATA-01",
                           "file": "a.py", "span": [1, 10]}]})
        b = rep["bundles"][0]
        check(f"P1 dua cacat span sama ({nama}): keduanya cocok, "
              f"strict + macro-F1 penuh",
              b["counts"]["matched"] == 2
              and b["counts"]["deduped"] == 0
              and b["strict_exact_match"] is True
              and rep["macro_f1"] == 1.0)
    # P1 varian ekuivalensi: dua gold ber-span sama berkode ekuivalen,
    # dua prediksi persis -> keduanya cocok, tidak ter-suppress.
    rep = score_input({
        "equivalence_classes": [["K-DOC-01", "K-DOC-02"]],
        "gold": [{"id": "g1", "criterion": "K-DOC-01", "file": "a.py",
                  "span": [1, 10]},
                 {"id": "g2", "criterion": "K-DOC-02", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "p1", "criterion": "K-DOC-01",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "p2", "criterion": "K-DOC-02",
                       "file": "a.py", "span": [1, 10]}]})
    check("P1 ekuivalensi dua gold span sama: keduanya cocok",
          rep["bundles"][0]["counts"]["matched"] == 2
          and rep["bundles"][0]["counts"]["deduped"] == 0
          and rep["bundles"][0]["strict_exact_match"] is True)

    # --- P2 (B1): rantai transitif A-B-C (A~B, B~C, A tidak ~C) tidak
    # menelan C. Tiga cacat bergeser, prediksi persis -> semua cocok.
    rep = score_input({
        "specificity": {"K-A": 3, "K-B": 2, "K-C": 1},
        "precedence_pairs": [["K-B", "K-A"], ["K-C", "K-B"]],
        "gold": [{"id": "gA", "criterion": "K-A", "file": "a.py",
                  "span": [1, 10]},
                 {"id": "gB", "criterion": "K-B", "file": "a.py",
                  "span": [4, 13]},
                 {"id": "gC", "criterion": "K-C", "file": "a.py",
                  "span": [7, 16]}],
        "predicted": [{"id": "pA", "criterion": "K-A", "file": "a.py",
                       "span": [1, 10]},
                      {"id": "pB", "criterion": "K-B", "file": "a.py",
                       "span": [4, 13]},
                      {"id": "pC", "criterion": "K-C", "file": "a.py",
                       "span": [7, 16]}]})
    b = rep["bundles"][0]
    check("P2 rantai A-B-C tiga gold: C tidak tertelan, semua cocok",
          b["counts"]["matched"] == 3 and b["counts"]["deduped"] == 0
          and b["strict_exact_match"] is True and rep["macro_f1"] == 1.0)
    # P2 varian supresi: hanya A cocok; B ter-suppress langsung oleh A,
    # tetapi C TIDAK ikut ter-suppress lewat B -> FP. Closure pasangan
    # memang memberi relasi C->A, tetapi IoU C ke A/gold A hanya
    # 4/16 < ambang (gate lokasi N3), jadi tetap FP.
    rep = score_input({
        "precedence_pairs": [["K-B", "K-A"], ["K-C", "K-B"]],
        "gold": [{"id": "gA", "criterion": "K-A", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "pA", "criterion": "K-A", "file": "a.py",
                       "span": [1, 10]},
                      {"id": "pB", "criterion": "K-B", "file": "a.py",
                       "span": [4, 13]},
                      {"id": "pC", "criterion": "K-C", "file": "a.py",
                       "span": [7, 16]}]})
    b = rep["bundles"][0]
    check("P2 supresi tidak transitif: B ter-suppress, C tetap FP",
          [d["id"] for d in b["deduped_predicted"]] == ["pB"]
          and [d["id"] for d in b["unmatched_predicted"]] == ["pC"]
          and rep["per_code"]["K-C"]["fp"] == 1)

    # --- P3: pemenang precedence tidak membuang kecocokan lokasi.
    # Gold generik; prediksi generik persis lokasi, prediksi spesifik
    # bergeser (IoU thd generik >= ambang tetapi label tak cocok gold).
    # Matching mempertahankan generik persis; spesifik tak cocok tetap
    # FP (arah asimetris), bukan sebaliknya.
    rep = score_input({
        "specificity": {"K-CODE-01": 10, "K-GEN-01": 1},
        "precedence_pairs": [["K-GEN-01", "K-CODE-01"]],
        "gold": [{"id": "g1", "criterion": "K-GEN-01", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "pUmumPersis", "criterion": "K-GEN-01",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "pSpesifikGeser", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [4, 13]}]})
    b = rep["bundles"][0]
    check("P3 lokasi persis generik dipertahankan, spesifik FP",
          b["matched"][0]["predicted_id"] == "pUmumPersis"
          and b["counts"]["deduped"] == 0
          and [d["id"] for d in b["unmatched_predicted"]]
          == ["pSpesifikGeser"]
          and b["false_blockers"] == ["pSpesifikGeser"])
    # P3 ekuivalensi: yang lokasi persis menang matching, yang bergeser
    # ter-suppress sebagai ekuivalen (bukan span tersempit yang menang).
    rep = score_input({
        "equivalence_classes": [["K-DOC-01", "K-DOC-02"]],
        "gold": [{"id": "g1", "criterion": "K-DOC-01", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "pPersis", "criterion": "K-DOC-02",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "pGeser", "criterion": "K-DOC-01",
                       "file": "a.py", "span": [3, 8]}]})
    b = rep["bundles"][0]
    check("P3 ekuivalen: lokasi persis cocok, bergeser ter-suppress",
          b["matched"][0]["predicted_id"] == "pPersis"
          and [d["id"] for d in b["deduped_predicted"]] == ["pGeser"]
          and b["deduped_predicted"][0]["reason"] == "equivalence"
          and b["strict_exact_match"] is True)

    # --- P4: equivalence mewarisi specificity + pasangan wakilnya.
    # Specificity dan pasangan didaftarkan atas wakil K-DOC-01;
    # prediksi memakai anggota K-DOC-02 -> tetap induk supresi generik.
    rep = score_input({
        "equivalence_classes": [["K-DOC-01", "K-DOC-02"]],
        "specificity": {"K-DOC-01": 10, "K-GEN-01": 1},
        "precedence_pairs": [["K-GEN-01", "K-DOC-01"]],
        "gold": [{"id": "g1", "criterion": "K-DOC-01", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "pUmum", "criterion": "K-GEN-01",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "pAnggota", "criterion": "K-DOC-02",
                       "file": "a.py", "span": [1, 10]}]})
    b = rep["bundles"][0]
    check("P4 anggota kelas mewarisi pasangan wakil: generik "
          "ter-suppress oleh K-DOC-02",
          b["matched"][0]["predicted_id"] == "pAnggota"
          and [d["id"] for d in b["deduped_predicted"]] == ["pUmum"]
          and b["deduped_predicted"][0]["kept_id"] == "pAnggota"
          and _specificity_of("K-DOC-02", {"K-DOC-02": "K-DOC-01"},
                              {"K-DOC-01": 10.0}) == 10.0)
    # Primary identik tumpang tindih: TIDAK di-suppress (bisa dua cacat
    # berkode sama; duplikat murni kena FP).
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "p2", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [2, 9]}]})
    check("primary identik tumpang tindih: tidak di-suppress, satu FP",
          rep["bundles"][0]["counts"]["deduped"] == 0
          and rep["per_code"]["K-CODE-01"]["fp"] == 1)
    # Tumpang tindih tak ekuivalen + tanpa pasangan: TIDAK di-suppress,
    # termasuk bila yang kalah tidak punya induk cocok sama sekali.
    rep = score_input({
        "precedence_pairs": [["K-DATA-01", "K-CODE-01"]],
        "gold": [{"id": "g1", "criterion": "K-TEST-03", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "p2", "criterion": "K-DATA-01",
                       "file": "a.py", "span": [1, 10]}]})
    check("keduanya tak cocok gold: tidak ada supresi, dua FP",
          rep["bundles"][0]["counts"]["deduped"] == 0
          and rep["bundles"][0]["counts"]["unmatched_predicted"] == 2)

    # --- N1: matching sadar-secondary. Prediksi bersih vs sampah
    # primary+lokasi sama: reward TP membuat yang bersih (irisan
    # CODE+TEST) menang atas sampah (irisan CODE saja) di SEMUA
    # permutasi prediksi+gold.
    gold_n1 = [{"id": "g1", "primary": "K-CODE-01",
                "secondary": ["K-TEST-03"], "file": "a.py",
                "span": [1, 10]},
               {"id": "g2", "criterion": "K-DATA-01", "file": "b.py",
                "span": [1, 10]}]
    pred_n1 = [{"id": "pBersih", "primary": "K-CODE-01",
                "secondary": ["K-TEST-03"], "file": "a.py",
                "span": [1, 10]},
               {"id": "pSampah", "primary": "K-CODE-01",
                "secondary": ["K-DOC-01", "K-SEC-01"], "file": "a.py",
                "span": [1, 10]},
               {"id": "pData", "criterion": "K-DATA-01", "file": "b.py",
                "span": [1, 10]}]
    tanda_n1 = set()
    for perm_pred in itertools.permutations(pred_n1):
        for perm_gold in itertools.permutations(gold_n1):
            rep = score_input({"gold": list(perm_gold),
                               "predicted": list(perm_pred)})
            b = rep["bundles"][0]
            tanda_n1.add((
                tuple(sorted((m["predicted_id"], m["gold_id"])
                             for m in b["matched"])),
                tuple(d["id"] for d in b["unmatched_predicted"]),
                rep["macro_f1"],
                tuple(sorted((c, e["tp"], e["fp"], e["fn"])
                             for c, e in rep["per_code"].items()))))
    check("N1 bersih mengalahkan sampah secondary di 12 permutasi",
          len(tanda_n1) == 1
          and next(iter(tanda_n1))[0] == (("pBersih", "g1"),
                                          ("pData", "g2"))
          and next(iter(tanda_n1))[1] == ("pSampah",))
    # N1 varian kurang: secondary hilang juga kena penalti.
    for perm_pred in itertools.permutations([
            {"id": "pKurang", "primary": "K-CODE-01",
             "secondary": ["K-TEST-03"], "file": "a.py", "span": [1, 10]},
            {"id": "pLengkap", "primary": "K-CODE-01",
             "secondary": ["K-TEST-03", "K-DOC-01"], "file": "a.py",
             "span": [1, 10]}]):
        rep = score_input({
            "gold": [{"id": "g1", "primary": "K-CODE-01",
                      "secondary": ["K-TEST-03", "K-DOC-01"],
                      "file": "a.py", "span": [1, 10]}],
            "predicted": list(perm_pred)})
        assert rep["bundles"][0]["matched"][0]["predicted_id"] \
            == "pLengkap", perm_pred
    checks.append("N1 lengkap mengalahkan kurang secondary, "
                  "kedua urutan")

    # --- N2: induk supresi dipilih kecocokan secondary vs gold
    # induk, bukan IoU/specificity/urutan. Secondary pUmum (TEST)
    # milik gold CODE; specificity DATA sengaja jauh lebih tinggi
    # dan urutan dipermutasi — induk tetap pCode, TEST jadi TP
    # (bukan FP+FN karena tergabung ke gold DATA).
    gold_n2 = [{"id": "gCode", "primary": "K-CODE-01",
                "secondary": ["K-TEST-03"], "file": "a.py",
                "span": [1, 10]},
               {"id": "gData", "primary": "K-DATA-01",
                "secondary": ["K-DOC-01"], "file": "a.py",
                "span": [1, 10]}]
    pred_n2 = [{"id": "pCode", "criterion": "K-CODE-01",
                "file": "a.py", "span": [1, 10]},
               {"id": "pData", "criterion": "K-DATA-01",
                "file": "a.py", "span": [1, 10]},
               {"id": "pUmum", "criterion": "K-GEN-01",
                "secondary": ["K-TEST-03"], "file": "a.py",
                "span": [1, 10]}]
    tanda_n2 = set()
    for perm_pred in itertools.permutations(pred_n2):
        for perm_gold in itertools.permutations(gold_n2):
            rep = score_input({
                "specificity": {"K-DATA-01": 99, "K-CODE-01": 1},
                "precedence_pairs": [["K-GEN-01", "K-CODE-01"],
                                     ["K-GEN-01", "K-DATA-01"]],
                "gold": list(perm_gold),
                "predicted": list(perm_pred)})
            b = rep["bundles"][0]
            tanda_n2.add((
                tuple((d["id"], d["kept_id"])
                      for d in b["deduped_predicted"]),
                rep["per_code"]["K-TEST-03"]["tp"],
                rep["per_code"]["K-TEST-03"]["fp"],
                rep["macro_f1"]))
    check("N2 induk = gold pemilik secondary di 12 permutasi "
          "(specificity kalah)",
          len(tanda_n2) == 1
          and next(iter(tanda_n2))[:3] == ((("pUmum", "pCode"),), 1, 0))

    # --- N3: drift supresi. pCode bergeser dari gold (IoU 7/13),
    # pUmum bergeser lagi searah: IoU ke pCode 7/13 >= ambang tetapi
    # ke gold hanya 4/16 = 0,25 -> TIDAK ter-suppress, tetap FP.
    pred_n3 = [{"id": "pCode", "criterion": "K-CODE-01",
                "file": "a.py", "span": [4, 13]},
               {"id": "pUmum", "criterion": "K-GEN-01",
                "file": "a.py", "span": [7, 16]}]
    for perm_pred in itertools.permutations(pred_n3):
        rep = score_input({
            "precedence_pairs": [["K-GEN-01", "K-CODE-01"]],
            "gold": [{"id": "g1", "criterion": "K-CODE-01",
                      "file": "a.py", "span": [1, 10]}],
            "predicted": list(perm_pred)})
        b = rep["bundles"][0]
        assert b["counts"]["deduped"] == 0 \
            and [d["id"] for d in b["unmatched_predicted"]] == ["pUmum"] \
            and rep["per_code"]["K-GEN-01"]["fp"] == 1, perm_pred
    checks.append("N3 drift IoU 0,25 ke gold: tidak ter-suppress, "
                  "kedua urutan")
    # N3 kontrol: pUmum segeser pCode (IoU ke gold 7/13) lolos gate
    # gold dan ter-suppress seperti biasa.
    rep = score_input({
        "precedence_pairs": [["K-GEN-01", "K-CODE-01"]],
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "pUmum", "criterion": "K-GEN-01",
                       "file": "a.py", "span": [4, 13]},
                      {"id": "pCode", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [4, 13]}]})
    check("N3 kontrol IoU ke gold >= ambang: ter-suppress",
          [d["id"] for d in rep["bundles"][0]["deduped_predicted"]]
          == ["pUmum"])

    # --- Closure precedence_pairs transitif eksplisit: GEN->MID dan
    # MID->CODE berarti GEN generik dari CODE.
    pred_closure = [{"id": "pCode", "criterion": "K-CODE-01",
                     "file": "a.py", "span": [1, 10]},
                    {"id": "pUmum", "criterion": "K-GEN-01",
                     "secondary": ["K-DOC-01"], "file": "a.py",
                     "span": [1, 10]}]
    for perm_pred in itertools.permutations(pred_closure):
        rep = score_input({
            "precedence_pairs": [["K-GEN-01", "K-MID-01"],
                                 ["K-MID-01", "K-CODE-01"]],
            "gold": [{"id": "g1", "criterion": "K-CODE-01",
                      "file": "a.py", "span": [1, 10]}],
            "predicted": list(perm_pred)})
        b = rep["bundles"][0]
        assert [(d["id"], d["kept_id"], d["reason"])
                for d in b["deduped_predicted"]] \
            == [("pUmum", "pCode", "precedence_pair")], perm_pred
    checks.append("closure precedence_pairs: GEN ter-suppress oleh "
                  "CODE lewat MID, kedua urutan")

    # --- label_exact tidak komposit: secondary gold hanya lengkap
    # lewat gabungan supresi -> TP per-code ya, label_exact tidak.
    pred_komposit = [{"id": "pCode", "criterion": "K-CODE-01",
                      "file": "a.py", "span": [1, 10]},
                     {"id": "pUmum", "criterion": "K-GEN-01",
                      "secondary": ["K-DOC-01"], "file": "a.py",
                      "span": [1, 10]}]
    for perm_pred in itertools.permutations(pred_komposit):
        rep = score_input({
            "precedence_pairs": [["K-GEN-01", "K-CODE-01"]],
            "gold": [{"id": "g1", "primary": "K-CODE-01",
                      "secondary": ["K-DOC-01"], "file": "a.py",
                      "span": [1, 10]}],
            "predicted": list(perm_pred)})
        b = rep["bundles"][0]
        assert b["strict_exact_match"] is True \
            and b["label_exact_match"] is False \
            and rep["per_code"]["K-DOC-01"]["tp"] == 1, perm_pred
    checks.append("label_exact komposit ditolak: gabungan supresi "
                  "TP per-code, bukan label-exact, kedua urutan")
    # Varian: label prediksi cocok sendiri persis, tetapi ada laporan
    # generik terserap -> tetap bukan label-exact.
    rep = score_input({
        "precedence_pairs": [["K-GEN-01", "K-CODE-01"]],
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "pCode", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "pUmum", "criterion": "K-GEN-01",
                       "file": "a.py", "span": [1, 10]}]})
    check("label_exact: laporan terserap merusak label-exact "
          "walau strict exact",
          rep["bundles"][0]["strict_exact_match"] is True
          and rep["bundles"][0]["label_exact_match"] is False)

    # --- A (EGM3): seri symmetric-difference buta komposisi.
    # pKurang kurang K-C (FN), pLengkap lengkap + sampah (FP):
    # |XOR| keduanya 1, penalti symdiff lama seri dan pemenangnya
    # berbalik mengikuti nama sampah (macro 0,333 vs 0,583).
    # Reward TP membedakannya: pLengkap meraih TP K-C, sampah FP di
    # kedua pilihan — pemenang + skor sama untuk nama sampah apa
    # pun, di semua permutasi.
    tanda_a = set()
    for sampah in ("K-A-SAMPAH", "K-Z-SAMPAH"):
        pred_a = [
            {"id": "pKurang", "primary": "K-CODE",
             "secondary": ["K-B"], "file": "a.py", "span": [1, 10]},
            {"id": "pLengkap", "primary": "K-CODE",
             "secondary": ["K-B", "K-C", sampah], "file": "a.py",
             "span": [1, 10]}]
        for perm_pred in itertools.permutations(pred_a):
            rep = score_input({
                "gold": [{"id": "g1", "primary": "K-CODE",
                          "secondary": ["K-B", "K-C"], "file": "a.py",
                          "span": [1, 10]}],
                "predicted": list(perm_pred)})
            b = rep["bundles"][0]
            tanda_a.add((
                b["matched"][0]["predicted_id"], rep["macro_f1"],
                rep["per_code"]["K-C"]["tp"],
                rep["per_code"][sampah]["fp"]))
    check("A renaming sampah: lengkap+FP mengalahkan kurang/FN, "
          "pemenang+macro sama (7/12)",
          len(tanda_a) == 1
          and next(iter(tanda_a))[0] == "pLengkap"
          and approx(next(iter(tanda_a))[1], 7 / 12)
          and next(iter(tanda_a))[2:] == (1, 1))
    # A varian seri akuntansi sejati: bersih vs sampah irisan TP
    # sama — per-code identik di kedua pilihan, seri diputus id,
    # bukan nama sampah (renaming tidak mengubah pemenang/skor).
    tanda_a2 = set()
    for sampah in ("K-A-SAMPAH", "K-Z-SAMPAH"):
        rep = score_input({
            "gold": [{"id": "g1", "primary": "K-CODE",
                      "secondary": ["K-TEST"], "file": "a.py",
                      "span": [1, 10]}],
            "predicted": [
                {"id": "pSampah", "primary": "K-CODE",
                 "secondary": ["K-TEST", sampah], "file": "a.py",
                 "span": [1, 10]},
                {"id": "pBersih", "primary": "K-CODE",
                 "secondary": ["K-TEST"], "file": "a.py",
                 "span": [1, 10]}]})
        tanda_a2.add((rep["bundles"][0]["matched"][0]["predicted_id"],
                      rep["macro_f1"]))
    check("A renaming seri TP sama: pemenang id + macro sama (4/9)",
          len(tanda_a2) == 1
          and next(iter(tanda_a2))[0] == "pBersih"
          and approx(next(iter(tanda_a2))[1], 4 / 9))
    # A bobot global: TP code langka vs code sering, tingkat+lokasi
    # sama. Code sering muncul 4x lagi di bundle lain (reward TP
    # 0,4/10=0,04), code langka hanya di sini (0,4/2=0,2) — yang
    # langka menang karena marginal macro-F1-nya lebih besar.
    # Menukar nama kedua code di semua tempat (renaming) tidak
    # mengubah id pemenang: yang menentukan kemunculan, bukan nama.
    def input_bobot_global(langka, sering):
        return {"bundles": [
            {"bundle_id": "utama",
             "gold": [{"id": "g1", "primary": "K-OTHER",
                       "secondary": [langka, sering], "file": "a.py",
                       "span": [1, 10]}],
             "predicted": [
                 {"id": "pSering", "criterion": sering,
                  "file": "a.py", "span": [1, 10]},
                 {"id": "pLangka", "criterion": langka,
                  "file": "a.py", "span": [1, 10]}]},
            {"bundle_id": "latar",
             "gold": [{"id": f"g{t}", "criterion": sering,
                       "file": f"f{t}.py", "span": [1, 10]}
                      for t in range(4)],
             "predicted": [{"id": f"p{t}", "criterion": sering,
                            "file": f"f{t}.py", "span": [1, 10]}
                           for t in range(4)]}]}

    pemenang_bobot = set()
    for langka, sering in (("K-RARE", "K-FREQ"), ("K-FREQ", "K-RARE")):
        rep = score_input(input_bobot_global(langka, sering))
        pemenang_bobot.add(
            rep["bundles"][0]["matched"][0]["predicted_id"])
    check("A bobot global: TP langka mengalahkan TP sering, "
          "renaming nama tidak mengubah pemenang",
          pemenang_bobot == {"pLangka"})

    # --- B (EGM3): assignment supresi bersama mengalahkan greedy
    # sekuensial. s1 bisa ke pCode (TP TEST, FP DOC) atau pData
    # (TP DOC, FP TEST) — seri; s2 hanya bisa ke pCode (TP TEST).
    # Greedy mengambil pCode untuk s1 (specificity/id) lalu slot
    # TEST habis untuk s2: DOC jadi FP+FN. Optimum bersama
    # s1->pData + s2->pCode: TEST+DOC TP. Renaming id induk +
    # menukar specificity tidak mengubah assignment per identitas
    # induk, di semua permutasi.
    tanda_b = set()
    for id_code, id_data, spec_code, spec_data in (
            ("pA", "pB", 99, 1), ("pZ", "pY", 1, 99)):
        gold_b = [
            {"id": "gCode", "primary": "K-CODE",
             "secondary": ["K-TEST"], "file": "a.py", "span": [1, 10]},
            {"id": "gData", "primary": "K-DATA",
             "secondary": ["K-DOC"], "file": "a.py", "span": [1, 10]}]
        pred_b = [
            {"id": id_code, "criterion": "K-CODE", "file": "a.py",
             "span": [1, 10]},
            {"id": id_data, "criterion": "K-DATA", "file": "a.py",
             "span": [1, 10]},
            {"id": "s1", "criterion": "K-GEN",
             "secondary": ["K-TEST", "K-DOC"], "file": "a.py",
             "span": [1, 10]},
            {"id": "s2", "criterion": "K-GEN2",
             "secondary": ["K-TEST"], "file": "a.py", "span": [1, 10]}]
        for perm_pred in itertools.permutations(pred_b):
            for perm_gold in itertools.permutations(gold_b):
                rep = score_input({
                    "specificity": {"K-CODE": spec_code,
                                    "K-DATA": spec_data},
                    "precedence_pairs": [["K-GEN", "K-CODE"],
                                         ["K-GEN", "K-DATA"],
                                         ["K-GEN2", "K-CODE"]],
                    "gold": list(perm_gold),
                    "predicted": list(perm_pred)})
                b = rep["bundles"][0]
                kept = {d["id"]: d["kept_id"]
                        for d in b["deduped_predicted"]}
                tanda_b.add((
                    kept.get("s1") == id_data,
                    kept.get("s2") == id_code,
                    rep["per_code"]["K-TEST"]["tp"],
                    rep["per_code"]["K-DOC"]["tp"],
                    rep["per_code"]["K-DOC"]["fn"],
                    rep["macro_f1"]))
    check("B assignment bersama: s1->DATA + s2->CODE optimum "
          "(renaming id/specificity + 96 permutasi)",
          len(tanda_b) == 1
          and next(iter(tanda_b))[:5] == (True, True, 1, 1, 0)
          and approx(next(iter(tanda_b))[5], 11 / 12))

    # --- EGM4 pemecah 1: seri biaya DATA vs CODE+[TEST] tanpa id.
    # Gold X+[DATA,CODE,TEST]; bundle latar membuat penyebut CODE
    # dan TEST 4 (reward 0,1+0,1) dan DATA 2 (reward 0,2), tingkat
    # keduanya 0,25 — biaya seri persis 0,05. Bila CODE menang,
    # DATA terserap pasangan precedence (nol false blocker); bila
    # DATA menang, CODE+[TEST] tak cocok jadi false blocker.
    # Tanpa id, id otomatis posisional dulu memutus seri mengikuti
    # urutan input. Kredit konsekuensi supresi (fitur struktural
    # invarian renaming/id) harus memenangkan CODE di semua
    # permutasi, renaming label konsisten, dan renaming id.
    def input_seri_egm4(data, code, test, x, id_data=None,
                        id_code=None):
        pred_data = {"primary": data, "file": "a.py", "span": [1, 10]}
        pred_code = {"primary": code, "secondary": [test],
                     "file": "a.py", "span": [1, 10]}
        if id_data is not None:
            pred_data["id"] = id_data
            pred_code["id"] = id_code
        return pred_data, pred_code, {
            "precedence_pairs": [[data, code]],
            "bundles": [
                {"bundle_id": "utama",
                 "gold": [{"primary": x,
                           "secondary": [data, code, test],
                           "file": "a.py", "span": [1, 10]}],
                 "predicted": None},
                {"bundle_id": "latar",
                 "gold": [{"primary": code, "secondary": [test],
                           "file": "b.py", "span": [1, 10]}],
                 "predicted": [{"primary": code,
                                "secondary": [test],
                                "file": "b.py", "span": [1, 10]}]}]}

    tanda_egm4 = set()
    for nama in (("K-DATA", "K-CODE", "K-TEST", "K-X"),
                 ("K-ZZZ", "K-AAA", "K-MMM", "K-QQQ")):
        pred_data, pred_code, masukan = input_seri_egm4(*nama)
        for perm_pred in itertools.permutations(
                [pred_data, pred_code]):
            masukan["bundles"][0]["predicted"] = list(perm_pred)
            rep = score_input(masukan)
            b = rep["bundles"][0]
            tanda_egm4.add((
                tuple(b["matched"][0]["matched_labels"])
                == tuple(sorted([nama[1], nama[2]])),
                [d["primary"] for d in b["deduped_predicted"]]
                == [nama[0]],
                b["false_blockers"] == [], rep["macro_f1"]))
    for id_data, id_code in (("pA", "pZ"), ("pZ", "pA")):
        pred_data, pred_code, masukan = input_seri_egm4(
            "K-DATA", "K-CODE", "K-TEST", "K-X", id_data, id_code)
        for perm_pred in itertools.permutations(
                [pred_data, pred_code]):
            masukan["bundles"][0]["predicted"] = list(perm_pred)
            rep = score_input(masukan)
            b = rep["bundles"][0]
            tanda_egm4.add((
                b["matched"][0]["predicted_id"] == id_code,
                [d["primary"] for d in b["deduped_predicted"]]
                == ["K-DATA"],
                b["false_blockers"] == [], rep["macro_f1"]))
    check("EGM4 seri DATA vs CODE+[TEST]: CODE menang, DATA "
          "terserap, nol false blocker (tanpa id + renaming "
          "label/id + permutasi)",
          len(tanda_egm4) == 1
          and next(iter(tanda_egm4))[:3] == (True, True, True)
          and approx(next(iter(tanda_egm4))[3], 0.5))
    # Seri akuntansi bersih vs sampah: epsilon jumlah label
    # memenangkan yang bersih walau id-nya kalah urutan.
    rep = score_input({
        "gold": [{"id": "g1", "primary": "K-CODE",
                  "secondary": ["K-TEST"], "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [
            {"id": "pA", "primary": "K-CODE",
             "secondary": ["K-TEST", "K-SAMPAH"], "file": "a.py",
             "span": [1, 10]},
            {"id": "pZ", "primary": "K-CODE",
             "secondary": ["K-TEST"], "file": "a.py",
             "span": [1, 10]}]})
    check("EGM4 seri bersih vs sampah: bersih menang walau id kalah",
          rep["bundles"][0]["matched"][0]["predicted_id"] == "pZ")

    # --- EGM4 pemecah 2: anggaran DP kerja nyata + parent-pointer
    # + pangkas dominasi + lokal berbatas kerja.
    # Pangkas: opsi slot ekstra negatif dan slot sama tie-break
    # kalah dibuang; slot positif berbeda dipertahankan.
    def opsi_manual(kept_id, slot, iou_gold=Fraction(1)):
        return {"induk": 0, "alasan": "precedence_pair",
                "kept_id": kept_id, "slot": frozenset(slot),
                "iou_gold": iou_gold, "iou_induk": Fraction(1),
                "spec": Fraction(0)}

    terpangkas = _pangkas_opsi_dominasi(
        [[opsi_manual("pB", {0, 1}), opsi_manual("pA", {0}),
          opsi_manual("pC", {2}),
          opsi_manual("pD", {0}, Fraction(1, 2))]],
        [Fraction(1, 10), Fraction(-1, 10), Fraction(1, 20)])
    check("EGM4 pangkas dominasi: ekstra negatif + slot sama "
          "kalah dibuang, positif berbeda dipertahankan",
          [o["kept_id"] for o in terpangkas[0]] == ["pA", "pC"])
    # DP parent-pointer == brute-force (tujuan + tuple kept_id
    # terkecil pada seri) atas opsi acak seed tetap.
    for _trial in range(40):
        bobot_acak = [Fraction(rng.randint(-3, 5), 10)
                      for _ in range(5)]
        opsi_acak = []
        for item in range(6):
            daftar = []
            for k in range(3):
                daftar.append({
                    "induk": k, "alasan": "precedence_pair",
                    "kept_id": f"p{k}",
                    "slot": frozenset(
                        s for s in range(5) if rng.random() < 0.4),
                    "iou_gold": Fraction(rng.randint(1, 4), 4),
                    "iou_induk": Fraction(rng.randint(1, 4), 4),
                    "spec": Fraction(rng.randint(0, 3), 4)})
            opsi_acak.append(daftar)
        hasil_dp = _assignment_supresi_eksak(
            list(range(6)), opsi_acak, bobot_acak)
        assert hasil_dp is not None
        tujuan_dp = _nilai_assignment_supresi(
            hasil_dp, opsi_acak, bobot_acak)
        kept_dp = tuple(opsi_acak[i][hasil_dp[i]]["kept_id"]
                        for i in range(6))
        terbaik_brute = None
        for pilihan in itertools.product(range(3), repeat=6):
            tujuan = _nilai_assignment_supresi(
                list(pilihan), opsi_acak, bobot_acak)
            kept = tuple(opsi_acak[i][pilihan[i]]["kept_id"]
                         for i in range(6))
            if terbaik_brute is None or tujuan > terbaik_brute[0] \
                    or (tujuan == terbaik_brute[0]
                        and kept < terbaik_brute[1]):
                terbaik_brute = (tujuan, kept)
        assert (tujuan_dp, kept_dp) == terbaik_brute, _trial
    checks.append("EGM4 DP parent-pointer == brute-force "
                  "(40 opsi acak, seri kept_id)")
    # n=25 beropsi 16 (kasus 7,7 detik EGM4): anggaran lama
    # keadaan x item meloloskannya; anggaran transisi nyata
    # menolak DP dan lokal menemukan optimum (16 slot aktif).
    opsi_25 = [[opsi_manual(f"p{k:02d}", {k}) for k in range(16)]
               for _ in range(25)]
    bobot_25 = [Fraction(1, 10)] * 16
    assert _assignment_supresi_eksak(
        list(range(25)), opsi_25, bobot_25) is None
    hasil_lokal_25 = _assignment_supresi_lokal(
        list(range(25)), opsi_25, bobot_25)
    check("EGM4 anggaran DP nyata: n=25 opsi 16 ditolak DP, "
          "lokal optimum 16 slot",
          _nilai_assignment_supresi(
              hasil_lokal_25, opsi_25, bobot_25)[0]
          == Fraction(16, 10))
    # Komponen lokal besar tepat waktu: 200 ter-suppress x 200
    # induk identik, semua terserap ke induk berbeda (slot TP
    # maksimum), jauh di bawah batas longgar 10 detik.
    import time as _time
    n_besar = 200
    gold_besar = [{"id": f"g{j}", "primary": "K-CODE",
                   "secondary": ["K-TEST"], "file": "a.py",
                   "span": (1, 10), "blocker": True}
                  for j in range(n_besar)]
    pred_besar = [{"id": f"p{j}", "primary": "K-CODE",
                   "secondary": [], "file": "a.py", "span": (1, 10),
                   "blocker": True} for j in range(n_besar)] + [
        {"id": f"s{i}", "primary": "K-GEN", "secondary": ["K-TEST"],
         "file": "a.py", "span": (1, 10), "blocker": True}
        for i in range(n_besar)]
    mulai = _time.process_time()
    _ter, dedup_besar = suppress_duplicates(
        pred_besar, gold_besar, {j: j for j in range(n_besar)},
        {}, {}, {("K-GEN", "K-CODE")}, Fraction(1, 2))
    durasi_besar = _time.process_time() - mulai
    check("EGM4 lokal 200x200 tepat waktu, induk berbeda semua",
          len(dedup_besar) == n_besar
          and len({d["kept_id"] for d in dedup_besar}) == n_besar
          and durasi_besar < 10)

    # --- EGM5 seri supresi: nilai slot seri 2 TP + 1 FP vs
    # 1 TP + 2 FP, kept_id posisional dulu membalik induk + skor
    # mengikuti permutasi. Gold CODE+[A,B] dan DATA+[C]; s GEN
    # +[A,B,C] ter-suppress ke CODE (slot A,B TP penyebut 4:
    # reward 0,1+0,1, C FP penyebut 2: penalti 0,1; nilai 0,1)
    # atau DATA (C TP reward 0,2, A,B FP penalti 0,05+0,05;
    # nilai 0,1) — IoU/specificity seri. Bundle latar A+[B]
    # membuat penyebut A,B = 4. Tie-break TP terbanyak/FP
    # tersedikit wajib memenangkan CODE di semua permutasi
    # tanpa id dan renaming id induk.
    def input_seri_supresi_egm5(urutan_induk, id_induk=None):
        induk = [{"primary": "K-CODE", "file": "a.py",
                  "span": [1, 10]},
                 {"primary": "K-DATA", "file": "a.py",
                  "span": [1, 10]}]
        if id_induk is not None:
            induk[0]["id"], induk[1]["id"] = id_induk
        terserap = {"primary": "K-GEN",
                    "secondary": ["K-A", "K-B", "K-C"],
                    "file": "a.py", "span": [1, 10]}
        return {
            "precedence_pairs": [["K-GEN", "K-CODE"],
                                 ["K-GEN", "K-DATA"]],
            "bundles": [
                {"bundle_id": "utama",
                 "gold": [
                     {"primary": "K-CODE",
                      "secondary": ["K-A", "K-B"],
                      "file": "a.py", "span": [1, 10]},
                     {"primary": "K-DATA", "secondary": ["K-C"],
                      "file": "a.py", "span": [1, 10]}],
                 "predicted": [induk[k] for k in urutan_induk]
                 + [terserap]},
                {"bundle_id": "latar",
                 "gold": [{"primary": "K-A", "secondary": ["K-B"],
                           "file": "b.py", "span": [1, 10]}],
                 "predicted": [{"primary": "K-A",
                                "secondary": ["K-B"],
                                "file": "b.py", "span": [1, 10]}]}]}

    tanda_egm5 = set()
    for urutan in [(0, 1), (1, 0)]:
        for id_induk in (None, ("pA", "pZ"), ("pZ", "pA")):
            rep = score_input(input_seri_supresi_egm5(urutan,
                                                      id_induk))
            b = rep["bundles"][0]
            kept_id = b["deduped_predicted"][0]["kept_id"]
            label_induk = [tuple(m["matched_labels"])
                           for m in b["matched"]
                           if m["predicted_id"] == kept_id]
            tanda_egm5.add((tuple(label_induk),
                            (rep["micro"]["tp"], rep["micro"]["fp"],
                             rep["micro"]["fn"]), rep["macro_f1"]))
    check("EGM5 seri supresi 2TP+1FP vs 1TP+2FP: induk CODE "
          "menang semua permutasi tanpa id + renaming id, "
          "micro 6/1/1",
          tanda_egm5 == {((("K-A", "K-B", "K-CODE"),), (6, 1, 1),
                          0.8)})
    # Konsistensi DP/lokal/pangkas atas opsi manual yang sama:
    # kaya TP (slot 0,1 TP + 2 FP, nilai 0,1) kept_id kalah
    # melawan miskin TP (slot 3 TP + 4,5 FP, nilai 0,1).
    bobot_seri = [Fraction(1, 10), Fraction(1, 10),
                  Fraction(-1, 10), Fraction(1, 5),
                  Fraction(-1, 20), Fraction(-1, 20)]
    for id_kaya, id_miskin in (("pZ", "pA"), ("pA", "pZ")):
        opsi_kaya = opsi_manual(id_kaya, {0, 1, 2})
        opsi_miskin = opsi_manual(id_miskin, {3, 4, 5})
        opsi_seri = [[opsi_miskin, opsi_kaya],
                     [opsi_manual("pM", set())]]
        terpangkas_seri = _pangkas_opsi_dominasi(
            [opsi_seri[0]], bobot_seri)
        hasil_dp_seri = _assignment_supresi_eksak(
            [0, 1], opsi_seri, bobot_seri)
        hasil_lokal_seri = _assignment_supresi_lokal(
            [0, 1], opsi_seri, bobot_seri)
        hasil_satu_seri = _assignment_supresi_eksak(
            [0], opsi_seri, bobot_seri)
        assert len(terpangkas_seri[0]) == 2, "pangkas membuang seri"
        assert opsi_seri[0][hasil_dp_seri[0]] is opsi_kaya
        assert opsi_seri[0][hasil_lokal_seri[0]] is opsi_kaya
        assert opsi_seri[0][hasil_satu_seri[0]] is opsi_kaya
        assert _nilai_assignment_supresi(
            hasil_dp_seri, opsi_seri, bobot_seri)[4:] == (2, -1)
    checks.append("EGM5 tie-break TP/FP konsisten DP + lokal + "
                  "pangkas + satu item (kept_id dua arah)")
    # Anggaran GLOBAL: pool DP yang cukup untuk satu komponen
    # tidak cukup untuk komponen kedua yang sama (dulu tiap
    # komponen anggaran segar, total tak terbatas).
    opsi_pool = [[opsi_manual(f"p{k}", {k}) for k in range(4)]
                 for _ in range(8)]
    bobot_pool = [Fraction(1, 10)] * 4
    anggaran_ukur = _anggaran_global_baru()
    assert _assignment_supresi_eksak(
        list(range(8)), opsi_pool, bobot_pool,
        anggaran_ukur) is not None
    pakai_pool = (_SUPPRESSION_DP_TRANSITION_BUDGET
                  - anggaran_ukur["dp_transisi"])
    anggaran_pool = _anggaran_global_baru()
    anggaran_pool["dp_transisi"] = pakai_pool + pakai_pool // 2
    check("EGM5 anggaran DP global: komponen kedua kehabisan "
          "pool yang sama",
          pakai_pool > 0
          and _assignment_supresi_eksak(
              list(range(8)), opsi_pool, bobot_pool,
              anggaran_pool) is not None
          and _assignment_supresi_eksak(
              list(range(8)), opsi_pool, bobot_pool,
              anggaran_pool) is None)
    # Pool lokal/pangkas/kredit global habis: fallback struktural
    # TP/FP, dominasi berpasangan tidak jalan, kredit nol.
    anggaran_habis = _anggaran_global_baru()
    anggaran_habis["lokal"] = 0
    hasil_habis = _assignment_supresi_lokal(
        [0], [[opsi_manual("pA", {3, 4, 5}),
               opsi_manual("pZ", {0, 1, 2})]], bobot_seri,
        anggaran_habis)
    anggaran_pangkas_habis = _anggaran_global_baru()
    anggaran_pangkas_habis["pangkas"] = 0
    terpangkas_habis = _pangkas_opsi_dominasi(
        [[opsi_manual("pB", {0, 1}), opsi_manual("pA", {0}),
          opsi_manual("pC", {2})]],
        [Fraction(1, 10), Fraction(-1, 10), Fraction(1, 20)],
        anggaran_pangkas_habis)
    anggaran_kredit_habis = _anggaran_global_baru()
    anggaran_kredit_habis["kredit"] = 0
    kredit_habis = _kredit_supresi_seri(
        [{"id": "p1", "primary": "K-CODE", "secondary": [],
          "file": "a.py", "span": (1, 10), "blocker": True}],
        [{"id": "g1", "primary": "K-CODE", "secondary": [],
          "file": "a.py", "span": (1, 10), "blocker": True}],
        {}, {("K-GEN", "K-CODE")}, Fraction(1, 2), {},
        anggaran_kredit_habis)
    check("EGM5 pool lokal/pangkas/kredit global habis: "
          "struktural TP/FP, tanpa pangkas berpasangan, kredit 0",
          hasil_habis == [1]
          and [o["kept_id"] for o in terpangkas_habis[0]]
          == ["pA", "pB", "pC"]
          and kredit_habis == [[0.0]])
    # Mask kuadratik: 2 item x 100 opsi x 63 slot berbeda
    # (mask 12600 bit) — transisi/kerja slot mentah lolos
    # anggaran lama, kerja mask bit-length menolak DP sebelum
    # mask raksasa dibangun, pool tidak berkurang.
    opsi_mask = [
        [{"induk": k, "alasan": "precedence_pair",
          "kept_id": f"p{k}",
          "slot": frozenset(range(k * 63, (k + 1) * 63)),
          "iou_gold": Fraction(1), "iou_induk": Fraction(1),
          "spec": Fraction(0)} for k in range(100)],
        [{"induk": k, "alasan": "precedence_pair",
          "kept_id": f"q{k}",
          "slot": frozenset(range(6300 + k * 63,
                                  6300 + (k + 1) * 63)),
          "iou_gold": Fraction(1), "iou_induk": Fraction(1),
          "spec": Fraction(0)} for k in range(100)]]
    anggaran_mask = _anggaran_global_baru()
    check("EGM5 mask 12600 bit: kerja bit-length menolak DP, "
          "pool utuh",
          _assignment_supresi_eksak(
              [0, 1], opsi_mask, [Fraction(1, 100)] * 12600,
              anggaran_mask) is None
          and anggaran_mask == _anggaran_global_baru())
    # Batas label per cacat: 64 label sah, 65 ditolak (di daftar
    # input rusak di bawah).
    label_63 = [f"K-S{k}" for k in range(63)]
    rep_label = score_input({
        "gold": [{"primary": "K-CODE", "secondary": label_63,
                  "file": "a.py", "span": [1, 10]}],
        "predicted": [{"primary": "K-CODE", "secondary": label_63,
                       "file": "a.py", "span": [1, 10]}]})
    check("EGM5 batas label: primary + 63 secondary sah, macro 1",
          rep_label["macro_f1"] == 1.0)

    # --- Catatan seri blocker, keputusan eksplisit: biaya seri ->
    # prediksi blocker yang cocok (sisa non-blocker, nol false
    # blocker) walau id-nya kalah urutan; gold blocker yang cocok
    # walau id-nya kalah urutan.
    pred_blocker = [
        {"id": "pA", "criterion": "K-CODE", "file": "a.py",
         "span": [1, 10], "blocker": False},
        {"id": "pZ", "criterion": "K-CODE", "file": "a.py",
         "span": [1, 10], "blocker": True}]
    for perm_pred in itertools.permutations(pred_blocker):
        rep = score_input({
            "gold": [{"id": "g1", "criterion": "K-CODE",
                      "file": "a.py", "span": [1, 10]}],
            "predicted": list(perm_pred)})
        b = rep["bundles"][0]
        assert b["matched"][0]["predicted_id"] == "pZ" \
            and b["false_blockers"] == [], perm_pred
    checks.append("seri blocker: prediksi blocker cocok, "
                  "nol false blocker, kedua urutan")
    gold_blocker = [
        {"id": "gA", "criterion": "K-CODE", "file": "a.py",
         "span": [1, 10], "blocker": False},
        {"id": "gZ", "criterion": "K-CODE", "file": "a.py",
         "span": [1, 10], "blocker": True}]
    for perm_gold in itertools.permutations(gold_blocker):
        rep = score_input({
            "gold": list(perm_gold),
            "predicted": [{"id": "p1", "criterion": "K-CODE",
                           "file": "a.py", "span": [1, 10]}]})
        b = rep["bundles"][0]
        assert b["matched"][0]["gold_id"] == "gZ" \
            and [d["id"] for d in b["unmatched_gold"]] == ["gA"], \
            perm_gold
    checks.append("seri blocker: gold blocker cocok, kedua urutan")
    # label_exact menilai label saja (keputusan eksplisit):
    # ketidakcocokan blocker pasangan cocok tidak merusak
    # strict/label_exact.
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE", "file": "a.py",
                  "span": [1, 10], "blocker": True}],
        "predicted": [{"id": "p1", "criterion": "K-CODE",
                       "file": "a.py", "span": [1, 10],
                       "blocker": False}]})
    check("label_exact blocker beda: tetap strict + label-exact",
          rep["bundles"][0]["strict_exact_match"] is True
          and rep["bundles"][0]["label_exact_match"] is True
          and rep["false_blockers_total"] == 0)

    # --- IoU Fraction eksak atas span raksasa: tepat di bawah 0,5
    # (float-nya membulat ke 0,5) tidak lolos; tepat 0,5 lolos.
    big = 10 ** 30
    check("IoU raksasa Fraction eksak di bawah 0,5",
          iou((0, 2 * big + 1), (big + 2, 2 * big + 2))
          == Fraction(big, 2 * big + 3)
          and float(Fraction(big, 2 * big + 3)) == 0.5)
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [0, 2 * big + 1]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [big + 2, 2 * big + 2]}]})
    check("IoU raksasa tepat di bawah ambang: tidak cocok",
          rep["bundles"][0]["counts"]["matched"] == 0)
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [0, 2 * big + 1]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [big + 1, 2 * big + 1]}]})
    check("IoU raksasa tepat 0,5: cocok, laporan iou float JSON",
          rep["bundles"][0]["counts"]["matched"] == 1
          and rep["bundles"][0]["matched"][0]["iou"] == 0.5
          and json.dumps(rep))

    # --- Metrik per-code + macro-F1 hitungan tangan, dua bundle.
    rep = score_input({"bundles": [
        {"bundle_id": "B1",
         "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                   "span": [1, 5]},
                  {"id": "g2", "criterion": "K-DATA-01", "file": "a.py",
                   "span": [10, 15]}],
         "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                        "file": "a.py", "span": [1, 5]},
                       {"id": "p2", "criterion": "K-CODE-01",
                        "file": "a.py", "span": [10, 15]}]},
        {"bundle_id": "B2",
         "gold": [{"id": "g1", "criterion": "K-DATA-01", "file": "b.py",
                   "span": [1, 5]}],
         "predicted": [{"id": "p1", "criterion": "K-DATA-01",
                        "file": "b.py", "span": [1, 5]}]}]})
    # K-CODE-01: TP1 FP1 FN0 -> P=1/2 R=1 F1=2/3.
    # K-DATA-01: TP1 FP0 FN1 -> P=1 R=1/2 F1=2/3. Macro-F1=2/3.
    check("per-code P/R/F1 hitungan tangan",
          approx(rep["per_code"]["K-CODE-01"]["precision"], 0.5)
          and approx(rep["per_code"]["K-CODE-01"]["recall"], 1.0)
          and approx(rep["per_code"]["K-DATA-01"]["precision"], 1.0)
          and approx(rep["per_code"]["K-DATA-01"]["recall"], 0.5))
    check("macro-F1 = 2/3, strict rate 1/2",
          approx(rep["macro_f1"], 2 / 3)
          and rep["strict_bundle_exact_match"]
          == {"exact": 1, "total": 2, "rate": 0.5})

    # --- Bundle bersih kosong: exact vakum, macro None (bukan 1 palsu).
    rep = score_input({"gold": [], "predicted": []})
    check("bundle kosong: strict exact, macro-F1 None",
          rep["bundles"][0]["strict_exact_match"] is True
          and rep["macro_f1"] is None and rep["per_code"] == {})

    # --- EGM6 (1) saturasi kredit supresi: manfaat 50 vs 40
    # laporan terserap sama-sama menjenuhkan kredit epsilon
    # B/(B+0,01) ke nilai terskala yang sama; tanpa peringkat
    # manfaat eksak pemenang seri biaya berbalik mengikuti
    # urutan input tanpa id (false_blockers 41 vs 51). Kini
    # kandidat penyerap 50 selalu menang di semua permutasi blok
    # + shuffle acak, skor identik.
    def kasus_saturasi(urutan_blok, n_a=50, n_b=40):
        blok = {
            "A": [{"criterion": "K-A", "file": "a.py",
                   "span": [1, 10]}],
            "B": [{"criterion": "K-B", "file": "a.py",
                   "span": [1, 10]}],
            "genA": [{"criterion": "K-GENA", "file": "a.py",
                      "span": [1, 10]} for _ in range(n_a)],
            "genB": [{"criterion": "K-GENB", "file": "a.py",
                      "span": [1, 10]} for _ in range(n_b)],
        }
        predicted = [d for nama in urutan_blok for d in blok[nama]]
        return {"precedence_pairs": [["K-GENA", "K-A"],
                                     ["K-GENB", "K-B"]],
                "gold": [{"criterion": "K-X",
                          "secondary": ["K-A", "K-B"],
                          "file": "a.py", "span": [1, 10]}],
                "predicted": predicted}

    def tanda_hasil(rep):
        return (rep["macro_f1"], rep["micro"]["tp"],
                rep["micro"]["fp"], rep["micro"]["fn"],
                rep["false_blockers_total"],
                tuple(sorted(
                    (tuple(m["matched_labels"]),
                     len(m["merged_from"]))
                    for b in rep["bundles"] for m in b["matched"])),
                tuple(sorted(
                    (d["primary"], d["kept_id"] is not None)
                    for b in rep["bundles"]
                    for d in b["deduped_predicted"])),
                tuple(sorted(
                    d["primary"] for b in rep["bundles"]
                    for d in b["unmatched_predicted"])),
                tuple(sorted(
                    d["primary"] for b in rep["bundles"]
                    for d in b["unmatched_gold"])))

    tanda_saturasi = None
    for urutan_blok in itertools.permutations(
            ["A", "B", "genA", "genB"]):
        rep = score_input(kasus_saturasi(list(urutan_blok)))
        b = rep["bundles"][0]
        assert b["matched"][0]["matched_labels"] == ["K-A"] \
            and len(b["deduped_predicted"]) == 50 \
            and len(b["unmatched_predicted"]) == 41 \
            and rep["false_blockers_total"] == 41, urutan_blok
        if tanda_saturasi is None:
            tanda_saturasi = tanda_hasil(rep)
        assert tanda_hasil(rep) == tanda_saturasi, urutan_blok
    rng_saturasi = random.Random(60606)
    for _trial in range(30):
        kasus = kasus_saturasi(["A", "B", "genA", "genB"])
        rng_saturasi.shuffle(kasus["predicted"])
        rep = score_input(kasus)
        assert tanda_hasil(rep) == tanda_saturasi
    checks.append(
        "EGM6 saturasi kredit 50 vs 40: penyerap terbesar menang, "
        "skor identik 24 permutasi blok + 30 shuffle tanpa id")
    # Manfaat eksak ter-diskon < exact dan berperingkat beda
    # walau kredit epsilonnya jenuh sama.
    rep = score_input(kasus_saturasi(["B", "A", "genB", "genA"],
                                     n_a=20, n_b=19))
    check("EGM6 saturasi 20 vs 19 + bobot exact 1,0 > diskon 0,5",
          rep["bundles"][0]["matched"][0]["matched_labels"]
          == ["K-A"]
          and len(rep["bundles"][0]["deduped_predicted"]) == 20
          and EXACT_MATCH_WEIGHT == 1.0
          and 0 < SUPPRESSION_DISCOUNT < EXACT_MATCH_WEIGHT
          and rep["parameters"]["suppression_discount"] == 0.5)

    # --- EGM6 permutasi eksplisit kasus kecil: SEMUA permutasi
    # prediksi (5! = 120) x gold (3! = 6) skor + assignment
    # identik (id eksplisit).
    gold_kecil = [
        {"id": "g1", "primary": "K-CODE", "secondary": ["K-TEST"],
         "file": "a.py", "span": [1, 10]},
        {"id": "g2", "criterion": "K-DATA", "file": "b.py",
         "span": [1, 10]},
        {"id": "g3", "criterion": "K-SEC", "file": "c.py",
         "span": [1, 10]}]
    pred_kecil = [
        {"id": "pCode", "primary": "K-CODE", "file": "a.py",
         "span": [1, 10]},
        {"id": "pGen", "primary": "K-GEN", "secondary": ["K-TEST"],
         "file": "a.py", "span": [1, 10]},
        {"id": "pData", "criterion": "K-DATA", "file": "b.py",
         "span": [2, 11]},
        {"id": "pDoc", "criterion": "K-DOC", "file": "c.py",
         "span": [1, 10], "blocker": False},
        {"id": "pSec", "criterion": "K-SEC", "file": "c.py",
         "span": [1, 10]}]
    tanda_kecil = None
    jumlah_perm = 0
    for perm_pred in itertools.permutations(pred_kecil):
        for perm_gold in itertools.permutations(gold_kecil):
            rep = score_input({
                "precedence_pairs": [["K-GEN", "K-CODE"]],
                "gold": list(perm_gold),
                "predicted": list(perm_pred)})
            b = rep["bundles"][0]
            tanda = (tanda_hasil(rep),
                     tuple(sorted(
                         (m["predicted_id"], m["gold_id"])
                         for m in b["matched"])),
                     tuple(sorted(
                         (d["id"], d["kept_id"])
                         for d in b["deduped_predicted"])))
            if tanda_kecil is None:
                tanda_kecil = tanda
            assert tanda == tanda_kecil, (perm_pred, perm_gold)
            jumlah_perm += 1
    check(f"EGM6 semua permutasi kasus kecil identik ({jumlah_perm})",
          jumlah_perm == 720
          and tanda_kecil[1] == (("pCode", "g1"), ("pData", "g2"),
                                 ("pSec", "g3"))
          and tanda_kecil[2] == (("pGen", "pCode"),))

    # --- EGM6 shuffle kasus besar multi-bundle: urutan bundle,
    # prediksi, dan gold diacak 50x (seed tetap), skor identik —
    # termasuk pembagian pool anggaran global (urutan proses
    # bundle kanonis, laporan tetap urutan input).
    bundles_besar = []
    for t in range(6):
        gold_b = [{"id": f"g{t}-{k}", "criterion": f"K-{k % 4}",
                   "file": f"f{k % 3}.py",
                   "span": [k * 20 + 1, k * 20 + 10]}
                  for k in range(8)]
        pred_b = [{"id": f"p{t}-{k}", "criterion": f"K-{k % 4}",
                   "file": f"f{k % 3}.py",
                   "span": [k * 20 + 1, k * 20 + 10]}
                  for k in range(8)]
        pred_b.append({"id": f"p{t}-gen", "criterion": "K-GEN",
                       "secondary": ["K-1"], "file": "f0.py",
                       "span": [1, 10]})
        pred_b.append({"id": f"p{t}-dist", "criterion": "K-DOC",
                       "file": "f1.py", "span": [21, 30],
                       "blocker": False})
        bundles_besar.append({"bundle_id": f"B{t}", "gold": gold_b,
                              "predicted": pred_b})
    dasar_besar = {"precedence_pairs": [["K-GEN", "K-0"]],
                   "bundles": bundles_besar}
    tanda_besar = tanda_hasil(score_input(dasar_besar))
    rng_besar = random.Random(20261212)
    for _trial in range(50):
        import copy as _copy
        kasus = _copy.deepcopy(dasar_besar)
        rng_besar.shuffle(kasus["bundles"])
        for bundle in kasus["bundles"]:
            rng_besar.shuffle(bundle["gold"])
            rng_besar.shuffle(bundle["predicted"])
        rep = score_input(kasus)
        assert tanda_hasil(rep) == tanda_besar
        # Laporan mengikuti urutan input bundle yang diacak.
        assert [b["bundle_id"] for b in rep["bundles"]] == [
            b["bundle_id"] for b in kasus["bundles"]]
    checks.append(
        "EGM6 shuffle besar 6 bundle x 50: skor identik, "
        "laporan urutan input")

    # --- EGM6 canonical sort/dedup + kapasitas unit: temuan
    # eksak identik berbagi satu slot matching (satu prediksi
    # tidak mencocokkan dua gold, duplikat eksak tidak menjadi
    # dua TP), tetapi duplikat non-wakil tetap FP/FN penuh.
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE", "file": "a.py",
                  "span": [1, 10]},
                 {"id": "g2", "criterion": "K-CODE", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "p2", "criterion": "K-CODE",
                       "file": "a.py", "span": [1, 10]}]})
    b = rep["bundles"][0]
    check("EGM6 dedup eksak kapasitas unit: 1 cocok, 1 FP, 1 FN",
          b["counts"]["matched"] == 1
          and b["counts"]["unmatched_predicted"] == 1
          and b["counts"]["unmatched_gold"] == 1
          and b["strict_exact_match"] is False
          and rep["false_blockers_total"] == 1)
    # Cacat berbeda ber-span sama TIDAK ter-dedup (dedup bukan
    # dedup buta): keduanya cocok ke gold masing-masing.
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE", "file": "a.py",
                  "span": [1, 10]},
                 {"id": "g2", "criterion": "K-DATA", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "p2", "criterion": "K-DATA",
                       "file": "a.py", "span": [1, 10]}]})
    check("EGM6 dedup hanya eksak: kode beda span sama tetap 2 cocok",
          rep["bundles"][0]["counts"]["matched"] == 2
          and rep["bundles"][0]["strict_exact_match"] is True)
    # Duplikat generik eksak: keduanya ter-suppress pasca-
    # matching (dedup kapasitas tidak memakan akuntansi supresi).
    rep = score_input({
        "precedence_pairs": [["K-GEN", "K-CODE"]],
        "gold": [{"id": "g1", "criterion": "K-CODE", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "pCode", "criterion": "K-CODE",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "pGen1", "criterion": "K-GEN",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "pGen2", "criterion": "K-GEN",
                       "file": "a.py", "span": [1, 10]}]})
    b = rep["bundles"][0]
    check("EGM6 duplikat generik eksak: keduanya ter-suppress",
          b["counts"]["matched"] == 1
          and b["counts"]["deduped"] == 2
          and b["strict_exact_match"] is True
          and b["label_exact_match"] is False)

    # --- EGM6 precedence DAG: Tarjan SCC, cap kedalaman dmax=2,
    # ancestor tuple terurut, audit subsumption deterministik,
    # invariant kedalaman, cap closure kuadratik.
    scc_siklus = _tarjan_scc(
        ["K-A", "K-B", "K-C"],
        {"K-A": ["K-B"], "K-B": ["K-C"], "K-C": ["K-A"]})
    scc_dag = _tarjan_scc(
        ["K-A", "K-B", "K-C"],
        {"K-A": ["K-B"], "K-B": ["K-C"], "K-C": []})
    check("EGM6 Tarjan SCC: siklus 1 komponen, DAG semua tunggal",
          len(scc_siklus) == 1 and len(scc_siklus[0]) == 3
          and sorted(len(c) for c in scc_dag) == [1, 1, 1])
    # Kedalaman 2 ter-suppress, kedalaman 3 tidak; pasangan
    # langsung memulihkannya.
    def kasus_rantai(pasangan):
        return score_input({
            "precedence_pairs": pasangan,
            "gold": [{"id": "g1", "criterion": "K-CODE",
                      "file": "a.py", "span": [1, 10]}],
            "predicted": [
                {"id": "pCode", "criterion": "K-CODE",
                 "file": "a.py", "span": [1, 10]},
                {"id": "pGen", "criterion": "K-GEN",
                 "file": "a.py", "span": [1, 10]}]})
    rep2 = kasus_rantai([["K-GEN", "K-MID"], ["K-MID", "K-CODE"]])
    rep3 = kasus_rantai([["K-GEN", "K-A"], ["K-A", "K-B"],
                         ["K-B", "K-CODE"]])
    rep3s = kasus_rantai([["K-GEN", "K-A"], ["K-A", "K-B"],
                          ["K-B", "K-CODE"], ["K-GEN", "K-CODE"]])
    check("EGM6 dmax=2: rantai 2 ter-suppress, rantai 3 tidak, "
          "pasangan langsung memulihkan",
          rep2["bundles"][0]["counts"]["deduped"] == 1
          and rep3["bundles"][0]["counts"]["deduped"] == 0
          and rep3["bundles"][0]["counts"]["unmatched_predicted"]
          == 1
          and rep3s["bundles"][0]["counts"]["deduped"] == 1
          and rep3["parameters"]["precedence_depth_cap"] == 2)
    # Ancestor precompute + audit deterministik + invariant.
    data_dag = normalize_input({
        "precedence_pairs": [["K-GEN", "K-MID"],
                             ["K-MID", "K-CODE"],
                             ["K-GEN2", "K-CODE"]],
        "gold": [], "predicted": []})
    audit1 = data_dag["precedence_audit"]
    data_dag2 = normalize_input({
        "precedence_pairs": [["K-GEN2", "K-CODE"],
                             ["K-MID", "K-CODE"],
                             ["K-GEN", "K-MID"]],
        "gold": [], "predicted": []})
    check("EGM6 ancestor tuple terurut + audit deterministik + "
          "invariant kedalaman <= dmax (EGM13 M1)",
          data_dag["precedence_ancestors"]["K-CODE"]
          == ("K-GEN", "K-GEN2", "K-MID")
          and "K-GEN" in data_dag["precedence_ancestors"]["K-CODE"]
          and audit1 == data_dag2["precedence_audit"]
          and audit1["max_depth_sampled"] <= PRECEDENCE_DEPTH_CAP
          and audit1["sample_positive"] > 0
          and data_dag["precedence_pairs"]
          == data_dag2["precedence_pairs"])
    # Rantai panjang: closure kedalaman <= 2 linear, bukan
    # kuadratik (2000 pasangan -> 3999 pasangan closure).
    data_rantai = normalize_input({
        "precedence_pairs": [[f"K-{k}", f"K-{k + 1}"]
                             for k in range(2000)],
        "gold": [], "predicted": []})
    check("EGM6 rantai 2000 pasangan: closure dmax linear 3999",
          len(data_rantai["precedence_closure"]) == 3999)
    # Hub kuadratik ditolak fail-closed oleh cap closure, dan
    # pasangan di atas cap ditolak sebelum konstruksi.
    for nama_cap, pasangan_cap in [
            ("hub 500+500 closure > cap",
             [[f"K-G{k}", "K-MID"] for k in range(500)]
             + [["K-MID", f"K-S{k}"] for k in range(500)]),
            ("pasangan > cap",
             [[f"K-{k}", f"K-{k + 1}"]
              for k in range(MAX_PRECEDENCE_PAIRS + 1)])]:
        try:
            normalize_input({"precedence_pairs": pasangan_cap,
                             "gold": [], "predicted": []})
        except InputError:
            checks.append(f"EGM6 cap precedence ditolak: {nama_cap}")
        else:
            raise AssertionError(
                f"EGM6 cap precedence diterima: {nama_cap}")
    # Primary ekuivalen tetapi berbeda BUKAN duplikat eksak:
    # dua cacat ekuivalen ber-span sama tetap dua slot (P1).
    rep = score_input({
        "equivalence_classes": [["K-DOC-01", "K-DOC-02"]],
        "gold": [{"id": "g1", "criterion": "K-DOC-01",
                  "file": "a.py", "span": [1, 10]},
                 {"id": "g2", "criterion": "K-DOC-02",
                  "file": "a.py", "span": [1, 10]}],
        "predicted": [{"id": "p1", "criterion": "K-DOC-01",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "p2", "criterion": "K-DOC-02",
                       "file": "a.py", "span": [1, 10]}]})
    check("EGM6 ekuivalen beda primary: bukan dedup, 2 cocok",
          rep["bundles"][0]["counts"]["matched"] == 2)
    # Berkas input raksasa ditolak dari ukuran, tanpa dibaca.
    with tempfile.TemporaryDirectory() as d_raksasa:
        p_raksasa = Path(d_raksasa) / "raksasa.json"
        with p_raksasa.open("wb") as f_raksasa:
            f_raksasa.truncate(MAX_INPUT_BYTES + 1)
        try:
            load_json_file(str(p_raksasa))
        except InputError:
            checks.append("EGM6 berkas > cap byte ditolak")
        else:
            raise AssertionError("EGM6 berkas raksasa diterima")
    # Jumlah manfaat eksak antar pasangan mengalahkan jumlah
    # peringkat: 51+51 > 100+0 walau peringkatnya seri.
    pasangan_manfaat = _optimal_matching(
        [[0.0, 0.0], [0.0, 0.0]],
        manfaat_seri=[[Fraction(100), Fraction(51)],
                      [Fraction(51), Fraction(0)]])
    check("EGM6 manfaat multi-pasangan: 51+51 mengalahkan 100+0",
          [(i, j) for i, j, _c in pasangan_manfaat]
          == [(0, 1), (1, 0)])
    # DAG overlap sah tidak ditolak cap kerja: 200 generik ->
    # 20 mid -> 200 spesifik, closure 48000 < cap.
    data_overlap = normalize_input({
        "precedence_pairs":
            [[f"K-G{g}", f"K-M{m}"] for g in range(200)
             for m in range(20)]
            + [[f"K-M{m}", f"K-S{t}"] for m in range(20)
               for t in range(200)],
        "gold": [], "predicted": []})
    check("EGM6 DAG overlap sah diterima, closure 48000",
          len(data_overlap["precedence_closure"]) == 48000)
    # Bundle di atas cap ditolak fail-closed.
    try:
        score_input({"bundles": [
            {"bundle_id": f"B{k}", "gold": [], "predicted": []}
            for k in range(MAX_BUNDLES + 1)]})
    except InputError:
        checks.append("EGM6 bundle > cap ditolak fail-closed")
    else:
        raise AssertionError("EGM6 bundle > cap diterima")

    # --- EGM7 B1 komposisi manfaat seri: manfaat A = B = 1/5
    # persis, tetapi A menyerap false blocker (generik blocker)
    # dan B menyerap penalti label (generik non-blocker +
    # secondary TP). Seri dulu jatuh ke id posisional:
    # false_blockers berbalik 1 vs 2 mengikuti permutasi tanpa
    # id. Digit komposisi (false blocker terserap pertama)
    # memilih A di semua permutasi, juga dengan id eksplisit
    # adversarial (A ber-id terbesar).
    def kasus_komposisi(urutan, id_peta=None):
        blok = {
            "A": {"criterion": "K-A", "file": "a.py",
                  "span": [1, 10]},
            "B": {"criterion": "K-B", "file": "a.py",
                  "span": [1, 10]},
            "GA": {"criterion": "K-GA", "file": "a.py",
                   "span": [1, 10]},
            "GB": {"criterion": "K-GB", "secondary": ["K-S"],
                   "file": "a.py", "span": [1, 10],
                   "blocker": False},
        }
        if id_peta:
            for nama, id_eksplisit in id_peta.items():
                blok[nama]["id"] = id_eksplisit
        return {"precedence_pairs": [["K-GA", "K-A"],
                                     ["K-GB", "K-B"]],
                "gold": [{"criterion": "K-X",
                          "secondary": ["K-A", "K-B", "K-S"],
                          "file": "a.py", "span": [1, 10]}],
                "predicted": [dict(blok[nama]) for nama in urutan]}

    for id_peta in (None, {"A": "zzz", "B": "aaa",
                           "GA": "yyy", "GB": "bbb"}):
        tanda_komposisi = None
        for urutan in itertools.permutations(
                ["A", "B", "GA", "GB"]):
            rep = score_input(kasus_komposisi(list(urutan),
                                              id_peta))
            assert rep["false_blockers_total"] == 1 \
                and rep["bundles"][0]["matched"][0][
                    "matched_labels"] == ["K-A"], (urutan, id_peta)
            if tanda_komposisi is None:
                tanda_komposisi = tanda_hasil(rep)
            assert tanda_hasil(rep) == tanda_komposisi
    checks.append(
        "EGM7 B1 komposisi manfaat seri 1/5: penyerap false "
        "blocker menang, skor identik 24 permutasi tanpa id + "
        "id eksplisit adversarial")

    # --- EGM7 B2 saturasi pool + tanda bundle seri tanpa
    # bundle_id, diperbarui EGM8 lalu EGM16: kredit hanya
    # dihitung untuk tepi kandidat matching, jadi 75 grup
    # pengisi sekelas ekuivalensi ber-63 secondary yang bukan
    # tepi matching tidak lagi menjenuhkan pool kredit
    # (dulu estimasi kandidatnya ~1,08 juta/bundle walau
    # manfaatnya tidak pernah dipakai) — kedua bundle kini
    # kebagian kredit dan skor permutasinya tetap identik.
    # Saturasi kredit dari kerja terpakai nyata dicakup
    # EGM12 B1 di bawah. Tipe P (generik blocker menempel
    # A) vs Q (menempel B): dengan kredit pemenang menyerap
    # generik blocker (0 false blocker), tanpa kredit seri
    # jatuh peringkat isi A (Q menyisakan 1 false blocker),
    # jadi total bergantung bundle mana yang diproses dulu.
    # Tanda relasi internal + digest isi membuat urutan proses
    # bebas urutan input: permutasi bundle + balik prediksi
    # skor agregat identik.
    def bundle_saturasi(tipe):
        ga = {"criterion": "K-GA", "file": "a.py", "span": [1, 10]}
        gb = {"criterion": "K-GB", "file": "a.py", "span": [1, 10]}
        if tipe == "P":
            gb.update(secondary=["K-S"], blocker=False)
        else:
            ga.update(secondary=["K-S"], blocker=False)
        pred = [{"criterion": "K-A", "file": "a.py",
                 "span": [1, 10], "blocker": False},
                {"criterion": "K-B", "file": "a.py",
                 "span": [1, 10], "blocker": False}, ga, gb]
        pred += [{"criterion": f"K-C{k}",
                  "secondary": [f"K-J{k}-{x}" for x in range(63)],
                  "file": "a.py", "span": [1, 10],
                  "blocker": False}
                 for k in range(75)]
        return {"gold": [{"criterion": "K-X",
                          "secondary": ["K-A", "K-B", "K-S"],
                          "file": "a.py", "span": [1, 10]}],
                "predicted": pred}

    tanda_saturasi_pool = None
    for urutan_bundle in ("PQ", "QP"):
        for balik in (False, True):
            bundles_pool = [bundle_saturasi(t)
                            for t in urutan_bundle]
            if balik:
                for bundle_pool in bundles_pool:
                    bundle_pool["predicted"].reverse()
            rep = score_input({
                "equivalence_classes": [
                    [f"K-C{k}" for k in range(75)]],
                "precedence_pairs": [["K-GA", "K-A"],
                                     ["K-GB", "K-B"]],
                "bundles": bundles_pool})
            assert rep["false_blockers_total"] <= 1, urutan_bundle
            if tanda_saturasi_pool is None:
                tanda_saturasi_pool = tanda_hasil(rep)
            assert tanda_hasil(rep) == tanda_saturasi_pool, \
                urutan_bundle
    checks.append(
        "EGM7 B2/EGM16 pool kredit 2 bundle tanpa bundle_id "
        "(pengisi bukan tepi matching tidak menjenuhkan): "
        "permutasi bundle + balik prediksi skor identik")

    # --- EGM7 B3 id campuran eksplisit/otomatis: id eksplisit
    # "pred-2"/"bundle-2" dulu bertabrakan dengan id otomatis
    # posisional pada satu urutan (ditolak) tetapi tidak pada
    # permutasinya (diterima). Id otomatis kini menghindari
    # eksplisit dan melekat pada isi yang sama.
    for urutan_id in (0, 1):
        preds_campur = [
            {"id": "pred-2", "criterion": "K-A", "file": "a.py",
             "span": [1, 10]},
            {"criterion": "K-B", "file": "a.py", "span": [1, 10]}]
        gold_campur = [
            {"id": "gold-2", "criterion": "K-A", "file": "b.py",
             "span": [1, 10]},
            {"criterion": "K-B", "file": "b.py", "span": [1, 10]}]
        if urutan_id:
            preds_campur.reverse()
            gold_campur.reverse()
        rep = score_input({"gold": gold_campur,
                           "predicted": preds_campur})
        id_per_primary = {
            d["primary"]: d["id"]
            for d in rep["bundles"][0]["unmatched_predicted"]}
        assert id_per_primary == {"K-A": "pred-2",
                                  "K-B": "pred-1"}, urutan_id
        bundles_campur = [
            {"bundle_id": "bundle-2", "gold": [],
             "predicted": [{"criterion": "K-A", "file": "a.py",
                            "span": [1, 10]}]},
            {"gold": [],
             "predicted": [{"criterion": "K-B", "file": "a.py",
                            "span": [1, 10]}]}]
        if urutan_id:
            bundles_campur.reverse()
        rep = score_input({"bundles": bundles_campur})
        id_bundle_per_primary = {
            b["unmatched_predicted"][0]["primary"]: b["bundle_id"]
            for b in rep["bundles"]}
        assert id_bundle_per_primary == {"K-A": "bundle-2",
                                         "K-B": "bundle-1"}, \
            urutan_id
    checks.append(
        "EGM7 B3 id campuran eksplisit/otomatis pred-2/gold-2/"
        "bundle-2: diterima dua urutan, id otomatis stabil isi")

    # --- EGM7 M1 digit seri leksikografik antar pasangan +
    # manfaat sub-mikro eksak: selisih biaya satu kuantum
    # tidak boleh dikalahkan total manfaat dua pasangan, dan
    # 0,9e-6 + 0,9e-6 mengalahkan 1e-6 + 0 (kuantisasi mikro
    # floor lama salah urut keduanya).
    pasangan_leks = _optimal_matching(
        [[0.0, 1e-12], [0.0, 0.0]],
        manfaat_seri=[[Fraction(0), Fraction(100)],
                      [Fraction(100), Fraction(0)]])
    pasangan_submikro = _optimal_matching(
        [[0.0, 0.0], [0.0, 0.0]],
        manfaat_seri=[[Fraction(9, 10 ** 7),
                       Fraction(1, 10 ** 6)],
                      [Fraction(0), Fraction(9, 10 ** 7)]])
    pasangan_komposisi = _optimal_matching(
        [[0.0, 0.0]],
        manfaat_seri=[[Fraction(1, 5), Fraction(1, 5)]],
        komposisi_seri=[[[1, 0]], [[1, 1]], [[0, 1]],
                        [[0, 0]], [[0, 0]]])
    check("EGM7 M1 digit seri leksikografik + sub-mikro eksak "
          "+ komposisi false blocker",
          [(i, j) for i, j, _c in pasangan_leks]
          == [(0, 0), (1, 1)]
          and [(i, j) for i, j, _c in pasangan_submikro]
          == [(0, 0), (1, 1)]
          and [(i, j) for i, j, _c in pasangan_komposisi]
          == [(0, 0)])

    # --- EGM7 M2 Hungarian padat: submatriks layak dikecilkan
    # + komponen konflik dipecah (diagonal 800 = 800 komponen
    # 1x1 selesai), matriks layak padat 800x800 di atas cap
    # kerja ditolak fail-closed, bukan > 100 detik.
    diagonal_800 = [[0.0 if i == j else None for j in range(800)]
                    for i in range(800)]
    check("EGM7 M2 komponen diagonal 800x800 selesai, "
          "submatriks layak dikecilkan",
          len(_optimal_matching(diagonal_800)) == 800
          and _optimal_matching([[0.0]] + [[None]] * 999)
          == [(0, 0, 0.0)])
    try:
        _optimal_matching([[0.0] * 800 for _ in range(800)])
    except InputError:
        checks.append(
            "EGM7 M2 matriks layak padat 800x800 di atas cap "
            "kerja Hungarian ditolak fail-closed")
    else:
        raise AssertionError("EGM7 M2 matriks padat diterima")

    # --- EGM7 M3 ukuran kelas ekuivalensi eksak (bukan +1).
    check("EGM7 M3 ukuran kelas ekuivalensi eksak",
          _ukuran_kelas({"K-A": "K-A", "K-B": "K-A"})
          == {"K-A": 2}
          and _ukuran_kelas({}) == {})

    # --- EGM8 akuntansi kerja: kerja bocor luar pool/cap.
    # B1 kredit supresi loop secondary 63 tak dibebankan dulu
    # (kelas 400 + 400 pred ber-63 secondary + 400 gold =
    # 46,5 detik): estimasi kandidat faktor label kini di atas
    # pool kredit -> manfaat/komposisi nol cepat, bukan loop.
    pred_b1 = [{"id": f"p{i}", "primary": f"K{i}",
                "secondary": [f"S{i}-{k}" for k in range(63)],
                "file": "a.py", "span": (1, 10), "blocker": True}
               for i in range(400)]
    gold_b1 = [{"id": f"g{i}", "primary": f"K{i}",
                "secondary": [], "file": "a.py", "span": (1, 10),
                "blocker": True} for i in range(400)]
    canon_b1 = {f"K{i}": "K0" for i in range(400)}
    mulai = _time.process_time()
    (_kredit_b1, manfaat_b1, komposisi_b1, _gp_b1,
     _gg_b1) = _kredit_supresi_seri(
        pred_b1, gold_b1, canon_b1, set(), Fraction(1, 2), {},
        _anggaran_global_baru(), kembalikan_manfaat=True,
        ancestors={})
    check("EGM8 B1 kredit faktor label dibebankan: kelas 400 "
          "ber-63 secondary manfaat nol cepat (<10 detik CPU)",
          manfaat_b1 == {} and komposisi_b1 == {}
          and _time.process_time() - mulai < 10)
    # B2 konstruksi opsi supresi + pangkas slot + tabel lokal
    # sebelum pool dulu (200 induk + 200 GEN ber-63 secondary =
    # 14,6 detik): estimasi konstruksi di atas pool global
    # ditolak fail-closed sebelum opsi dibangun (sejak EGM17
    # cap memori opsi menolaknya lebih dulu — penolakan yang
    # sama, lebih awal).
    try:
        score_input({
            "precedence_pairs": [["GEN", f"SPEC{i}"]
                                 for i in range(200)],
            "bundles": [{
                "gold": [{"primary": f"SPEC{i}", "file": "a.py",
                          "span": [1, 10]} for i in range(200)],
                "predicted": (
                    [{"primary": f"SPEC{i}", "file": "a.py",
                      "span": [1, 10]} for i in range(200)]
                    + [{"primary": "GEN",
                        "secondary": [f"J{i}-{k}"
                                      for k in range(63)],
                        "file": "a.py", "span": [1, 10]}
                       for i in range(200)])}]})
    except InputError as exc_b2:
        assert "cap memori opsi" in str(exc_b2), exc_b2
        checks.append(
            "EGM8 B2 konstruksi opsi supresi 200+200 GEN63 "
            "ditolak cap memori opsi (EGM17) sebelum dibangun")
    else:
        raise AssertionError("EGM8 B2 konstruksi opsi diterima")
    # B3 matriks biaya irisan label sebelum IoU/cap dulu
    # (1000x1000 label disjoint ber-63 secondary = 25 detik):
    # indeks label membuat nol tepi kandidat, selesai orde
    # detik dengan skor benar (semua tak cocok).
    mulai = _time.process_time()
    rep_b3 = score_input({"bundles": [{
        "gold": [{"primary": f"G{i}",
                  "secondary": [f"GS{i}-{k}" for k in range(63)],
                  "file": "a.py", "span": [1, 10]}
                 for i in range(1000)],
        "predicted": [{"primary": f"P{i}",
                       "secondary": [f"PS{i}-{k}"
                                     for k in range(63)],
                       "file": "a.py", "span": [1, 10]}
                      for i in range(1000)]}]})
    check("EGM8 B3 indeks label: 1000x1000 disjoint 63 label "
          "nol cocok orde detik (<15 detik CPU)",
          rep_b3["false_blockers_total"] == 1000
          and rep_b3["bundles"][0]["counts"]["matched"] == 0
          and _time.process_time() - mulai < 15)
    # Konstruksi tepi kandidat padat berlabel banyak diestimasi
    # + ditolak pool konstruksi sebelum irisan dibangun.
    try:
        score_input({"bundles": [{
            "gold": [{"primary": f"G{i}", "secondary":
                      ["SHARED"] + [f"GS{i}-{k}"
                                    for k in range(62)],
                      "file": "a.py", "span": [1, 10]}
                     for i in range(400)],
            "predicted": [{"primary": f"P{i}", "secondary":
                           ["SHARED"] + [f"PS{i}-{k}"
                                         for k in range(62)],
                           "file": "a.py", "span": [1, 10]}
                          for i in range(400)]}]})
    except InputError as exc_b3:
        assert "konstruksi" in str(exc_b3), exc_b3
        checks.append(
            "EGM8 B3 konstruksi tepi kandidat padat 400x400 "
            "ber-63 label ditolak pool konstruksi")
    else:
        raise AssertionError("EGM8 B3 tepi kandidat diterima")
    # B4 cap Hungarian reset per bundle dulu (250 bundle
    # 200x200 padat ~270 detik): pool matching global seluruh
    # input — dua matching 200x200 (8 juta satuan) lolos,
    # ketiga ditolak sisa pool yang sama.
    tepi_padat = {(i, j): 0.0 for i in range(200)
                  for j in range(200)}
    anggaran_matching = _anggaran_global_baru()
    assert len(_optimal_matching_sparse(
        200, 200, tepi_padat, anggaran=anggaran_matching)) == 200
    assert len(_optimal_matching_sparse(
        200, 200, tepi_padat, anggaran=anggaran_matching)) == 200
    try:
        _optimal_matching_sparse(200, 200, tepi_padat,
                                 anggaran=anggaran_matching)
    except InputError:
        checks.append(
            "EGM8 B4 pool matching global: matching padat "
            "ketiga 200x200 ditolak sisa pool yang sama")
    else:
        raise AssertionError("EGM8 B4 pool matching reset")
    # Pool relasi global habis: relasi internal terdegradasi
    # penanda ukuran, bukan dibangun per bundle tanpa cap.
    anggaran_relasi = _anggaran_global_baru()
    anggaran_relasi["relasi"] = 0
    check("EGM8 pool relasi global habis: penanda ukuran",
          _relasi_internal_bundle(
              {"gold": [{"primary": "K-A", "secondary": [],
                         "file": "a.py", "span": (1, 10),
                         "blocker": True}],
               "predicted": [{"primary": "K-A", "secondary": [],
                              "file": "a.py", "span": (1, 10),
                              "blocker": True}]},
              {}, {}, {}, Fraction(1, 2), {},
              anggaran_relasi) == (1, 1, 1))
    # --- EGM9 B1 relasi internal: kandidat_per_primary dulu
    # dibangun sebelum estimasi + degradasi tak konsumsi pool
    # (precedence [A{i}, B] i<500, gold ZZZ, pred 500 A{i} +
    # 500 B = 250.500 tuple/bundle, 99 bundle 8,4 detik pool
    # utuh). Kini agregat hitungan dulu, degradasi
    # menghabiskan sisa pool, pool habis lewati konstruksi:
    # 99 pengulangan bundle yang sama orde milidetik.
    bundle_egm9_b1 = {
        "gold": [{"primary": "ZZZ", "secondary": [],
                  "file": "a.py", "span": (1, 10),
                  "blocker": True}],
        "predicted": (
            [{"primary": f"A{i}", "secondary": [],
              "file": "a.py", "span": (1, 10), "blocker": True}
             for i in range(500)]
            + [{"primary": "B", "secondary": [],
                "file": "a.py", "span": (1, 10),
                "blocker": True} for _ in range(500)])}
    anggaran_egm9_b1 = _anggaran_global_baru()
    mulai = _time.process_time()
    hasil_egm9_b1 = [
        _relasi_internal_bundle(
            bundle_egm9_b1, {},
            {"B": {f"A{i}" for i in range(500)}}, {},
            Fraction(1, 2), None, anggaran_egm9_b1)
        for _ in range(99)]
    check("EGM9 B1 relasi agregat sebelum kandidat: "
          "degradasi habiskan pool, 99x penanda cepat "
          "(<5 detik CPU)",
          hasil_egm9_b1 == [(1, 1000, 1)] * 99
          and anggaran_egm9_b1["relasi"] == 0
          and _time.process_time() - mulai < 5)
    # Permutasi aman pada pemecah yang sama lewat score_input:
    # urutan bundle ditukar + prediksi dibalik, skor identik
    # (alokasi degradasi urutan digest isi).
    def input_egm9_b1(balik):
        bundles_egm9 = []
        for _ in range(2):
            pred_egm9 = (
                [{"primary": f"A{i}", "file": "a.py",
                  "span": [1, 10]} for i in range(500)]
                + [{"primary": "B", "file": "a.py",
                    "span": [1, 10]} for _ in range(500)])
            if balik:
                pred_egm9.reverse()
            bundles_egm9.append({
                "gold": [{"primary": "ZZZ", "file": "a.py",
                          "span": [1, 10]}],
                "predicted": pred_egm9})
        return {"precedence_pairs": [[f"A{i}", "B"]
                                     for i in range(500)],
                "bundles": bundles_egm9}

    rep_egm9_b1 = score_input(input_egm9_b1(False))
    check("EGM9 B1 permutasi bundle+prediksi skor identik",
          rep_egm9_b1["false_blockers_total"] == 2000
          and tanda_hasil(score_input(input_egm9_b1(True)))
          == tanda_hasil(rep_egm9_b1))
    # --- EGM9 M1 kredit seri: kandidat_per_kanonis dulu
    # dibangun sebelum cek estimasi (precedence [A, B{i}],
    # 500 grup A ber-secondary beda + 500 B{i} = 250.500
    # entri/bundle, 99 bundle 5,9 detik). Kini kerja_label
    # agregat dulu; degradasi tetap membebankan kerja_indeks
    # ke pool kredit dan daftar kandidat tidak dibangun.
    pred_egm9_m1 = (
        [{"id": f"pa{i}", "primary": "A",
          "secondary": [f"S{i}"], "file": "a.py",
          "span": (1, 10), "blocker": True}
         for i in range(500)]
        + [{"id": f"pb{i}", "primary": f"B{i}",
            "secondary": [], "file": "a.py", "span": (1, 10),
            "blocker": True} for i in range(500)])
    gold_egm9_m1 = [{"id": "g0", "primary": "ZZZ",
                     "secondary": [], "file": "a.py",
                     "span": (1, 10), "blocker": True}]
    anggaran_egm9_m1 = _anggaran_global_baru()
    anggaran_egm9_m1["kredit"] = 2000
    mulai = _time.process_time()
    (_kredit_m1, manfaat_m1, komposisi_m1, _gp_m1,
     _gg_m1) = _kredit_supresi_seri(
        pred_egm9_m1, gold_egm9_m1, {},
        {("A", f"B{i}") for i in range(500)},
        Fraction(1, 2), {}, anggaran_egm9_m1,
        kembalikan_manfaat=True,
        ancestors={f"B{i}": {"A"} for i in range(500)})
    check("EGM9 M1 kredit agregat kerja_label sebelum "
          "kandidat: manfaat nol cepat (<5 detik CPU), "
          "kerja_indeks terbebankan",
          manfaat_m1 == {} and komposisi_m1 == {}
          and anggaran_egm9_m1["kredit"] == 2000 - 1001
          and _time.process_time() - mulai < 5)
    # --- EGM10 B1 irisan matching dibebankan rata-rata label
    # yang ditarik turun filler 1-label (34 bundle 80x80
    # ber-64 label + 920 filler diterima 23,3 detik: rata-rata
    # ~10/pasangan tanda tangan padahal jumlah Fraction
    # irisan aktual 63 label/pasangan). Kini 3 x min label
    # aktual per cache-miss: bentuk sama diskalakan 4 bundle
    # (bebanan irisan 4 x 6400 x 192 = 4,9 juta > pool
    # konstruksi 4 juta; bebangan rata-rata lama hanya
    # 4 x 6400 x 10) ditolak fail-closed orde detik.
    bersama_63 = [f"S{k}" for k in range(63)]

    def bundle_filler_egm10():
        return {
            "gold": [{"primary": f"G{i}", "secondary": bersama_63,
                      "file": "a.py", "span": [1, 10]}
                     for i in range(80)],
            "predicted": (
                [{"primary": f"P{i}", "secondary": bersama_63,
                  "file": "a.py", "span": [1, 10]}
                 for i in range(80)]
                + [{"primary": f"F{i}", "file": "filler.py",
                    "span": [1, 10]} for i in range(920)])}

    mulai = _time.process_time()
    try:
        score_input({"bundles": [bundle_filler_egm10()
                                 for _ in range(4)]})
    except InputError as exc_egm10:
        assert "matching irisan label" in str(exc_egm10), \
            exc_egm10
        checks.append(
            "EGM10 B1 filler 1-label tidak menarik bebangan "
            "irisan matching: 4x(80x80 label64 + 920 filler) "
            "ditolak pool konstruksi cepat (<10 detik CPU)")
        assert _time.process_time() - mulai < 10
    else:
        raise AssertionError(
            "EGM10 B1 filler penarik rata-rata diterima")
    # Audit konsistensi relasi internal: pola rata-rata yang
    # sama di sana. 20x20 ber-64 label + 180 filler 1-label,
    # pool relasi 150 ribu: estimasi rata-rata lama ~147 ribu
    # lolos + digest Fraction 400 pasangan x 63 label jalan;
    # kini estimasi dasar ~97 ribu lolos tetapi bebangan
    # irisan aktual 400 x 192 melewati sisa pool ->
    # degradasi penanda ukuran + pool habis.
    bundle_relasi_egm10 = {
        "gold": [{"primary": f"G{i}", "secondary": bersama_63,
                  "file": "a.py", "span": (1, 10), "blocker": True}
                 for i in range(20)],
        "predicted": (
            [{"primary": f"P{i}", "secondary": bersama_63,
              "file": "a.py", "span": (1, 10), "blocker": True}
             for i in range(20)]
            + [{"primary": f"F{i}", "secondary": [],
                "file": "filler.py", "span": (1, 10),
                "blocker": True} for i in range(180)])}
    anggaran_relasi_egm10 = _anggaran_global_baru()
    anggaran_relasi_egm10["relasi"] = 150000
    check("EGM10 B1 relasi internal: filler tidak menarik "
          "bebangan irisan, degradasi penanda + pool habis",
          _relasi_internal_bundle(
              bundle_relasi_egm10, {}, {}, {}, Fraction(1, 2),
              {}, anggaran_relasi_egm10) == (1, 200, 20)
          and anggaran_relasi_egm10["relasi"] == 0)
    # --- EGM10 M1 output JSON indent mengamplifikasi laporan
    # padat label (204 MB / RSS ~2 GB): kini compact satu
    # baris + cap keluaran fail-closed tanpa JSON parsial.
    buf_compact = io.StringIO()
    _tulis_laporan_json({"a": 1, "b": [1, 2]}, buf_compact)
    check("EGM10 M1 laporan JSON compact satu baris",
          buf_compact.getvalue() == '{"a":1,"b":[1,2]}\n')
    buf_cap = io.StringIO()
    try:
        _tulis_laporan_json({"label": ["K" * 100] * 100},
                            buf_cap, cap=1000)
    except InputError as exc_cap:
        assert "cap keluaran" in str(exc_cap), exc_cap
        checks.append(
            "EGM10 M1 laporan di atas cap keluaran ditolak "
            "tanpa JSON parsial di stdout")
        assert buf_cap.getvalue() == ""
    else:
        raise AssertionError("EGM10 M1 cap keluaran diterima")
    # --- EGM11 B1 output cap sesudah dict raksasa: 15625
    # prediksi ber-63 secondary distinct (label 1 juta)
    # dulu membangun per_code ~1 juta entri (12,6 detik,
    # RSS 658 MB) baru ditolak cap keluaran. Kini estimasi
    # per_code dari code distinct di pra-pindai menolak
    # sebelum scoring. Cap diturunkan sementara agar
    # kasusnya kecil; nilai cap aslinya dicek terpisah.
    check("EGM11 B1 cap estimasi per_code = separuh cap "
          "keluaran",
          MAX_PER_CODE_ESTIMATE_CHARS == MAX_OUTPUT_CHARS // 2)
    cap_asli_egm11 = globals()["MAX_PER_CODE_ESTIMATE_CHARS"]
    globals()["MAX_PER_CODE_ESTIMATE_CHARS"] = 100000
    try:
        mulai = _time.process_time()
        try:
            score_input({"bundles": [{
                "gold": [],
                "predicted": [
                    {"primary": f"P{i}",
                     "secondary": [f"S{i}-{j}"
                                   for j in range(63)],
                     "file": "f.py", "span": [1, 1],
                     "blocker": False}
                    for i in range(100)]}]})
        except InputError as exc_b1:
            assert "estimasi laporan per_code" in str(exc_b1), \
                exc_b1
            checks.append(
                "EGM11 B1 code distinct di atas estimasi "
                "per_code ditolak pra-scoring cepat")
            assert _time.process_time() - mulai < 5
        else:
            raise AssertionError(
                "EGM11 B1 estimasi per_code diterima")
    finally:
        globals()["MAX_PER_CODE_ESTIMATE_CHARS"] = cap_asli_egm11
    # --- EGM11 B2 error bypass cap keluaran: kunci asing /
    # duplikat / span / nilai raksasa dulu dicetak utuh ke
    # stderr (4 juta kunci = 46,9 MB; kunci 60 juta
    # karakter = 60 MB). Semua pesan kini jumlah + contoh
    # terpotong, berukuran tetap.
    kasus_error_egm11 = [
        ("kunci asing 400 ribu",
         {f"k{i}": 1 for i in range(400000)}),
        ("kunci asing 1 juta karakter",
         {"gold": [], "predicted": [], "x" * 1000000: 1}),
        ("alpha string 1 juta karakter",
         {"alpha": "x" * 1000000, "gold": [],
          "predicted": []}),
        ("span daftar 100 ribu",
         {"gold": [], "predicted": [
             {"primary": "K", "file": "f.py",
              "span": list(range(100000))}]}),
        ("primary != criterion raksasa",
         {"gold": [{"primary": "x" * 100000,
                    "criterion": "y" * 100000,
                    "file": "f.py", "span": [1, 1]}],
          "predicted": []}),
        ("id duplikat panjang",
         {"gold": [], "predicted": [
             {"id": "x" * 512, "primary": "K",
              "file": "f.py", "span": [1, 1]}] * 2}),
        ("secondary duplikat panjang",
         {"gold": [], "predicted": [
             {"primary": "K",
              "secondary": ["x" * 512] * 2,
              "file": "f.py", "span": [1, 1]}]}),
        ("kelas ekuivalensi duplikat besar",
         {"equivalence_classes": [
             [f"K{i}" for i in range(10000)] + ["K0"]],
          "gold": [], "predicted": []}),
        ("precedence duplikat besar",
         {"precedence": [f"K{i}" for i in range(10000)]
          + ["K0"], "gold": [], "predicted": []}),
        ("bundle_id duplikat panjang",
         {"bundles": [
             {"bundle_id": "x" * 512, "gold": [],
              "predicted": []}] * 2}),
    ]
    for nama_egm11, data_egm11 in kasus_error_egm11:
        mulai = _time.process_time()
        try:
            score_input(data_egm11)
        except InputError as exc_b2:
            assert len(str(exc_b2)) < 600, \
                (nama_egm11, len(str(exc_b2)))
            assert _time.process_time() - mulai < 5, nama_egm11
            checks.append(
                f"EGM11 B2 pesan error terpotong: {nama_egm11}")
        else:
            raise AssertionError(
                f"EGM11 B2 diterima: {nama_egm11}")
    # --- EGM11 B3 Fraction kredit supresi berpenyebut
    # prima: 540 code berhitungan prima membuat manfaat
    # berpenyebut ribuan bit (5523 bit terukur reviewer,
    # +3,19 detik) tanpa bebangan pool. Kini jumlah
    # Fraction diskalakan ulang di atas 256 bit: penyebut
    # manfaat terbatas, nilai tetap akurat ~1e-21.
    prima_egm11 = []
    calon_egm11 = 1000
    while len(prima_egm11) < 540:
        calon_egm11 += 1
        if all(calon_egm11 % d for d in range(
                2, int(calon_egm11 ** 0.5) + 1)):
            prima_egm11.append(calon_egm11)
    pred_egm11 = [{"id": "induk", "primary": "IND",
                   "secondary": [], "file": "f.py",
                   "span": (1, 10), "blocker": True}]
    bobot_egm11 = {"IND": (Fraction(1, 5), Fraction(1, 10))}
    closure_egm11 = set()
    for i_egm11, prima in enumerate(prima_egm11):
        pred_egm11.append({
            "id": f"g{i_egm11}", "primary": f"G{i_egm11}",
            "secondary": [], "file": "f.py", "span": (1, 10),
            "blocker": False})
        bobot_egm11[f"G{i_egm11}"] = (
            Fraction(2, 5) / prima, Fraction(1, 5) / prima)
        closure_egm11.add((f"G{i_egm11}", "IND"))
    mulai = _time.process_time()
    (_kredit_egm11, manfaat_egm11, _komp_egm11, _gp_egm11,
     _gg_egm11) = _kredit_supresi_seri(
        pred_egm11,
        [{"id": "gold", "primary": "IND", "secondary": [],
          "file": "f.py", "span": (1, 10), "blocker": True}],
        {}, closure_egm11, Fraction(1, 2), bobot_egm11,
        _anggaran_global_baru(), kembalikan_manfaat=True,
        ancestors={"IND": {f"G{i}" for i in range(540)}})
    manfaat_satu_egm11 = next(iter(manfaat_egm11.values()))
    harap_egm11 = sum(0.1 / prima for prima in prima_egm11)
    check("EGM11 B3 manfaat 540 prima penyebut terbatas "
          "bit + nilai akurat + cepat",
          manfaat_satu_egm11.denominator.bit_length() <= 256
          and abs(float(manfaat_satu_egm11) - harap_egm11)
          < 1e-12
          and _time.process_time() - mulai < 5)
    # Audit jalur Fraction lain: nilai slot assignment
    # (540 slot prima), DP supresi, reward irisan label.
    bobot_slot_egm11 = [Fraction(1, 5) / prima
                        for prima in prima_egm11]
    opsi_egm11 = [[{
        "kept_id": "k", "slot": frozenset(range(540)),
        "iou_gold": Fraction(1), "iou_induk": Fraction(1),
        "spec": Fraction(0)}]]
    nilai_egm11 = _nilai_assignment_supresi(
        [0], opsi_egm11, bobot_slot_egm11)[0]
    check("EGM11 B3 nilai slot 540 prima penyebut "
          "terbatas bit",
          nilai_egm11.denominator.bit_length() <= 256
          and abs(float(nilai_egm11)
                  - sum(0.2 / p for p in prima_egm11)) < 1e-12)
    opsi_dp_egm11 = []
    for i_egm11 in range(12):
        opsi_dp_egm11.append([
            {"kept_id": f"k{i_egm11}",
             "slot": frozenset(range(i_egm11 * 10,
                                     (i_egm11 + 1) * 10)),
             "iou_gold": Fraction(1),
             "iou_induk": Fraction(1), "spec": Fraction(0)},
            {"kept_id": f"z{i_egm11}", "slot": frozenset(),
             "iou_gold": Fraction(1),
             "iou_induk": Fraction(1), "spec": Fraction(0)}])
    check("EGM11 B3 DP nilai slot prima tetap optimum",
          _assignment_supresi_eksak(
              list(range(12)), opsi_dp_egm11,
              bobot_slot_egm11[:120],
              _anggaran_global_baru()) == [0] * 12)
    label_egm11 = [f"L{i}" for i in range(64)]
    bobot_irisan_egm11 = {
        label: (Fraction(2, 5) / prima_egm11[i],
                Fraction(1, 5) / prima_egm11[i])
        for i, label in enumerate(label_egm11)}
    biaya_egm11 = _biaya_label(
        {"primary": "L0", "secondary": label_egm11[1:]},
        {"primary": "L0", "secondary": label_egm11[1:]},
        {}, bobot_irisan_egm11)
    check("EGM11 B3 reward irisan 64 prima akurat",
          abs(biaya_egm11 - (-sum(
              0.4 / prima_egm11[i] for i in range(64))))
          < 1e-12)
    # --- EGM11 minor bundle_id otomatis tie isi: bundle
    # ber-isi sama ber-id cacat eksplisit beda dulu seri
    # digest isi (tanpa id cacat), bundle_id otomatis
    # mengikuti urutan input dan pasangan (bundle_id, id
    # cacat) berbalik mengikuti permutasi bundle.
    def bundle_tie_egm11(pid):
        return {"gold": [], "predicted": [
            {"id": pid, "primary": "K", "secondary": [],
             "file": "f.py", "span": [1, 1], "blocker": True}]}
    pasangan_egm11 = []
    for urutan_egm11 in ((bundle_tie_egm11("a"),
                          bundle_tie_egm11("z")),
                         (bundle_tie_egm11("z"),
                          bundle_tie_egm11("a"))):
        rep_egm11 = score_input(
            {"bundles": list(urutan_egm11)})
        pasangan_egm11.append(sorted(
            (b["bundle_id"],
             b["unmatched_predicted"][0]["id"])
            for b in rep_egm11["bundles"]))
    check("EGM11 minor bundle_id otomatis tie isi tidak "
          "berbalik permutasi bundle",
          pasangan_egm11[0] == pasangan_egm11[1])
    # --- EGM12 B1 bundle identik bundle_id eksplisit, pool
    # relasi+kredit jenuh: 40 bundle ber-isi persis sama
    # (150 generik ber-63 secondary precedence ke K-A dan
    # K-B; kerja kredit tepi matching nyata ~119.837
    # satuan/bundle — indeks 305 + kandidat 41.464 +
    # manfaat 78.068 — > pool kredit 2 juta untuk semua:
    # 16 bundle gate penuh, bundle ke-17 degradasi tanpa
    # gate, sisanya kredit nol) ber-id eksplisit B00..B39.
    # Dulu alokasi relasi urut digest
    # saja: seri digest mengikuti urutan input, bundle yang
    # kebagian relasi penuh diproses + kebagian kredit lebih
    # dulu, false_blockers per bundle_id berbalik mengikuti
    # permutasi (agregat sama 14). Kini alokasi relasi +
    # urutan proses memutus seri (digest_isi, bundle_id).
    def bundle_identik_egm12(bid):
        pred = [{"criterion": "K-A", "file": "a.py",
                 "span": [1, 10], "blocker": False},
                {"criterion": "K-B", "file": "a.py",
                 "span": [1, 10], "blocker": False},
                {"criterion": "K-GA", "file": "a.py",
                 "span": [1, 10], "secondary": ["K-S"],
                 "blocker": False},
                {"criterion": "K-GB", "file": "a.py",
                 "span": [1, 10]}]
        pred += [{"criterion": f"K-G{k}",
                  "secondary": [f"K-J{k}-{x}"
                                for x in range(63)],
                  "file": "a.py", "span": [1, 10],
                  "blocker": False}
                 for k in range(150)]
        return {"bundle_id": bid,
                "gold": [{"criterion": "K-X",
                          "secondary": ["K-A", "K-B", "K-S"],
                          "file": "a.py", "span": [1, 10]}],
                "predicted": pred}

    ids_egm12 = [f"B{k:02d}" for k in range(40)]
    fb_per_id_egm12 = []
    for urutan_egm12 in (ids_egm12, list(reversed(ids_egm12))):
        rep_egm12 = score_input({
            "precedence_pairs": (
                [["K-GA", "K-A"], ["K-GB", "K-B"]]
                + [[f"K-G{k}", "K-A"] for k in range(150)]
                + [[f"K-G{k}", "K-B"] for k in range(150)]),
            "bundles": [bundle_identik_egm12(bid)
                        for bid in urutan_egm12]})
        fb_per_id_egm12.append({
            b["bundle_id"]: b["counts"]["false_blockers"]
            for b in rep_egm12["bundles"]})
        assert rep_egm12["false_blockers_total"] == 23
    check("EGM12 B1 saturasi relasi+kredit bundle identik "
          "bundle_id eksplisit: false_blockers per bundle_id "
          "tidak berbalik permutasi (17x0 + 23x1, saturasi "
          "benar-benar menggigit)",
          fb_per_id_egm12[0] == fb_per_id_egm12[1]
          and [fb_per_id_egm12[0][bid] for bid in ids_egm12]
          == [0] * 17 + [1] * 23)
    # --- EGM12 M1 jumlah Fraction secondary terurut: 63
    # secondary berpenalti penyebut prima (penyebut hasil
    # > 256 bit -> skala ulang grid 10^24 yang bergantung
    # urutan). Dulu secondary tanda kredit frozenset: urutan
    # iterasi mengikuti PYTHONHASHSEED dan manfaat kredit
    # berbeda antar proses. Kini tuple terurut; manfaat +
    # biaya irisan harus persis sama dengan jumlah manual
    # urutan secondary terurut.
    sec_egm12 = [f"S{k}" for k in range(63)]
    bobot_egm12 = {
        sec: (Fraction(2, 5) / prima_egm11[k],
              Fraction(1, 5) / prima_egm11[k])
        for k, sec in enumerate(sec_egm12)}
    pred_egm12 = [
        {"id": "induk", "primary": "A", "secondary": sec_egm12,
         "file": "a.py", "span": (1, 10), "blocker": False},
        {"id": "terserap", "primary": "B",
         "secondary": sec_egm12, "file": "a.py",
         "span": (1, 10), "blocker": True}]
    (_k12, manfaat_egm12, _c12, _gp12,
     _gg12) = _kredit_supresi_seri(
        pred_egm12,
        [{"id": "g", "primary": "X", "secondary": ["A", "B"],
          "file": "a.py", "span": (1, 10), "blocker": True}],
        {}, {("B", "A")}, Fraction(1, 2), bobot_egm12,
        _anggaran_global_baru(), kembalikan_manfaat=True,
        ancestors={"A": {"B"}})
    # Manfaat dasar terserap: penalti primary default B
    # (1/10) + false blocker (1/5); lalu penalti secondary
    # duplikat label induk urutan terurut; ter-diskon 0,5.
    harap_manfaat_egm12 = Fraction(1, 10) + Fraction(1, 5)
    for sec in sorted(sec_egm12):
        harap_manfaat_egm12 = _tambah_fraction_terbatas(
            harap_manfaat_egm12, bobot_egm12[sec][1])
    harap_manfaat_egm12 *= Fraction(1, 2)
    check("EGM12 M1 manfaat kredit secondary prima = jumlah "
          "urutan secondary terurut (bebas hashseed)",
          list(manfaat_egm12.values())
          == [harap_manfaat_egm12])
    bobot_egm12["P"] = (Fraction(1, 10), Fraction(1, 20))
    biaya_egm12 = _biaya_label(
        {"primary": "P", "secondary": sec_egm12},
        {"primary": "P", "secondary": sec_egm12},
        {}, bobot_egm12)
    harap_reward_egm12 = _jumlah_fraction_terbatas(
        bobot_egm12[code][0]
        for code in sorted(sec_egm12 + ["P"]))
    check("EGM12 M1 reward irisan label = jumlah urutan "
          "label terurut (bebas hashseed)",
          biaya_egm12 == -float(harap_reward_egm12))
    nilai_slot_egm12 = _tp_fp_nilai_opsi(
        {"kept_id": "k", "slot": frozenset(range(63))},
        [Fraction(1, 5) / prima_egm11[k] for k in range(63)])
    harap_slot_egm12 = _jumlah_fraction_terbatas(
        Fraction(1, 5) / prima_egm11[k] for k in range(63))
    check("EGM12 M1 nilai slot frozenset = jumlah urutan "
          "indeks slot terurut",
          nilai_slot_egm12[2] == harap_slot_egm12)
    # --- EGM13 M1 manfaat ancestors frozenset hashseed:
    # 80 generik ancestor satu induk, penalti primary
    # berpenyebut prima -> manfaat_total jumlah antar entri
    # terserap melewati skala ulang grid yang bergantung
    # urutan. Dulu urutan kandidat mengikuti iterasi
    # frozenset ancestors (5 manfaat beda di 5 hashseed);
    # kini ancestors tuple terurut + iterasi kredit
    # terurut, manfaat = jumlah manual urutan code terurut
    # walau pemanggil langsung memberi set.
    generik_egm13 = [f"G{k}" for k in range(80)]
    bobot_egm13 = {
        code: (Fraction(2, 5) / prima_egm11[k],
               Fraction(1, 5) / prima_egm11[k])
        for k, code in enumerate(generik_egm13)}
    bobot_egm13["S"] = (Fraction(1, 5), Fraction(1, 10))
    pred_egm13 = [{"id": "induk", "primary": "S",
                   "secondary": [], "file": "a.py",
                   "span": (1, 10), "blocker": True}] + [
        {"id": f"k{k}", "primary": code, "secondary": [],
         "file": "a.py", "span": (1, 10), "blocker": False}
        for k, code in enumerate(generik_egm13)]
    (_k13, manfaat_egm13, _c13, _gp13,
     _gg13) = _kredit_supresi_seri(
        pred_egm13,
        [{"id": "g", "primary": "S", "secondary": [],
          "file": "a.py", "span": (1, 10), "blocker": True}],
        {}, {(code, "S") for code in generik_egm13},
        Fraction(1, 2), bobot_egm13,
        _anggaran_global_baru(), kembalikan_manfaat=True,
        ancestors={"S": frozenset(generik_egm13)})
    harap_egm13 = Fraction(0)
    for code in sorted(generik_egm13):
        harap_egm13 = _tambah_fraction_terbatas(
            harap_egm13, bobot_egm13[code][1])
    harap_egm13 *= Fraction(1, 2)
    check("EGM13 M1 manfaat kredit 80 ancestor prima = "
          "jumlah urutan ancestor terurut (bebas hashseed)",
          list(manfaat_egm13.values()) == [harap_egm13])
    # Cap total label global: fase linear per label ber-cap
    # total, ditolak pra-validasi (secondary bersama agar
    # konstruksi kasusnya sendiri murah).
    try:
        score_input({"bundles": [
            {"gold": [{"primary": "K-A",
                       "secondary": label_63,
                       "file": "a.py", "span": [1, 10]}
                      for _ in range(1000)],
             "predicted": []} for _ in range(16)]})
    except InputError as exc_label:
        assert "total label" in str(exc_label), exc_label
        checks.append(
            "EGM8 cap total label global ditolak pra-validasi")
    else:
        raise AssertionError("EGM8 cap total label diterima")

    # --- Input rusak fail-closed: score_input melempar, CLI exit 2.
    rusak = [
        ("bukan objek", []),
        ("kunci asing", {"gold": [], "predicted": [], "aneh": 1}),
        ("tanpa gold/predicted", {"alpha": 1.0}),
        ("bundles kosong", {"bundles": []}),
        ("bundles dicampur gold", {"bundles": [{"gold": [],
                                                "predicted": []}],
                                   "gold": []}),
        ("span terbalik", {"gold": [{"criterion": "K-CODE-01",
                                     "file": "a.py", "span": [10, 1]}],
                           "predicted": []}),
        ("span bukan int", {"gold": [{"criterion": "K-CODE-01",
                                      "file": "a.py", "span": [1.5, 3]}],
                            "predicted": []}),
        ("span hilang", {"gold": [{"criterion": "K-CODE-01",
                                   "file": "a.py"}], "predicted": []}),
        ("file kosong", {"gold": [{"criterion": "K-CODE-01", "file": " ",
                                   "span": [1, 2]}], "predicted": []}),
        ("primary != criterion",
         {"gold": [{"primary": "K-CODE-01", "criterion": "K-DATA-01",
                    "file": "a.py", "span": [1, 2]}], "predicted": []}),
        ("secondary memuat primary",
         {"gold": [{"primary": "K-CODE-01", "secondary": ["K-CODE-01"],
                    "file": "a.py", "span": [1, 2]}], "predicted": []}),
        ("id duplikat", {"gold": [{"id": "g1", "criterion": "K-CODE-01",
                                   "file": "a.py", "span": [1, 2]},
                                  {"id": "g1", "criterion": "K-DATA-01",
                                   "file": "a.py", "span": [3, 4]}],
                         "predicted": []}),
        ("kelas ekuivalensi tumpang tindih",
         {"equivalence_classes": [["K-A", "K-B"], ["K-B", "K-C"]],
          "gold": [], "predicted": []}),
        ("kelas ekuivalensi tunggal",
         {"equivalence_classes": [["K-A"]], "gold": [], "predicted": []}),
        ("specificity + precedence sekaligus",
         {"specificity": {"K-A": 1}, "precedence": ["K-A"],
          "gold": [], "predicted": []}),
        ("P4 specificity bertentangan dalam kelas ekuivalensi",
         {"equivalence_classes": [["K-A", "K-B"]],
          "specificity": {"K-A": 10, "K-B": 1},
          "gold": [], "predicted": []}),
        ("P4 precedence memuat dua anggota kelas yang sama",
         {"equivalence_classes": [["K-A", "K-B"]],
          "precedence": ["K-A", "K-B"], "gold": [], "predicted": []}),
        ("precedence_pairs bukan pasangan",
         {"precedence_pairs": [["K-A"]], "gold": [], "predicted": []}),
        ("precedence_pairs generik == spesifik",
         {"precedence_pairs": [["K-A", "K-A"]],
          "gold": [], "predicted": []}),
        ("precedence_pairs ekuivalen",
         {"equivalence_classes": [["K-A", "K-B"]],
          "precedence_pairs": [["K-A", "K-B"]],
          "gold": [], "predicted": []}),
        ("precedence_pairs duplikat sesudah kanonisasi",
         {"equivalence_classes": [["K-A", "K-B"]],
          "precedence_pairs": [["K-G", "K-A"], ["K-G", "K-B"]],
          "gold": [], "predicted": []}),
        ("precedence_pairs terbalik bertentangan",
         {"precedence_pairs": [["K-G", "K-S"], ["K-S", "K-G"]],
          "gold": [], "predicted": []}),
        ("precedence_pairs siklus",
         {"precedence_pairs": [["K-A", "K-B"], ["K-B", "K-C"],
                               ["K-C", "K-A"]],
          "gold": [], "predicted": []}),
        ("alpha nol", {"alpha": 0, "gold": [], "predicted": []}),
        ("alpha bukan angka", {"alpha": "1", "gold": [], "predicted": []}),
        ("ambang > 1", {"iou_threshold": 1.5, "gold": [],
                        "predicted": []}),
        ("blocker bukan boolean",
         {"gold": [], "predicted": [{"criterion": "K-CODE-01",
                                     "file": "a.py", "span": [1, 2],
                                     "blocker": "ya"}]}),
        ("EGM5 label per cacat > 64",
         {"gold": [{"primary": "K-CODE",
                    "secondary": [f"K-S{k}" for k in range(64)],
                    "file": "a.py", "span": [1, 2]}],
          "predicted": []}),
        ("EGM5 span melebihi 128 bit",
         {"gold": [{"criterion": "K-CODE-01", "file": "a.py",
                    "span": [0, 2 ** 128]}],
          "predicted": []}),
        ("EGM7 alpha int raksasa",
         {"alpha": 10 ** 400, "gold": [], "predicted": []}),
        ("EGM7 ambang int raksasa",
         {"iou_threshold": 10 ** 400, "gold": [],
          "predicted": []}),
        ("EGM7 specificity int raksasa",
         {"specificity": {"K-A": 10 ** 400},
          "gold": [], "predicted": []}),
        ("EGM7 lone surrogate primary",
         {"gold": [{"criterion": "\ud800", "file": "a.py",
                    "span": [1, 2]}], "predicted": []}),
        ("EGM8 string label > cap",
         {"gold": [{"primary": "K" * (MAX_STRING_LENGTH + 1),
                    "file": "a.py", "span": [1, 2]}],
          "predicted": []}),
        ("bundle_id duplikat",
         {"bundles": [{"bundle_id": "B", "gold": [], "predicted": []},
                      {"bundle_id": "B", "gold": [], "predicted": []}]}),
    ]
    for nama, data_rusak in rusak:
        try:
            score_input(data_rusak)
        except InputError:
            checks.append(f"input rusak ditolak: {nama}")
        else:
            raise AssertionError(f"input rusak diterima: {nama}")

    with tempfile.TemporaryDirectory() as d:
        def tulis(nama, teks):
            p = Path(d) / nama
            p.write_text(teks, encoding="utf-8")
            return str(p)

        # jalankan_cli in-process: main() + StringIO, bukan
        # subprocess — CPU-nya CPU proses ini.
        def jalankan_cli(argv):
            buf_out, buf_err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(buf_out), \
                    contextlib.redirect_stderr(buf_err):
                kode = main(argv)
            return kode, buf_out.getvalue(), buf_err.getvalue()

        sah = tulis("sah.json", json.dumps({
            "gold": [{"id": "g1", "criterion": "K-CODE-01",
                      "file": "a.py", "span": [1, 5]}],
            "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                           "file": "a.py", "span": [1, 5]}]}))
        kode, out, _err = jalankan_cli(["score", sah])
        check("CLI score berkas sah -> exit 0 + JSON laporan",
              kode == 0 and json.loads(out)["macro_f1"] == 1.0)
        check("EGM10 M1 CLI laporan compact satu baris "
              "(tanpa indent)",
              out.count("\n") == 1 and '": ' not in out
              and '", "' not in out)
        kode, _out, _err = jalankan_cli(["score", sah, "--alpha", "0"])
        check("CLI --alpha 0 -> exit 2", kode == 2)
        kode, _out, _err = jalankan_cli(["score", sah, "--alpha", "x"])
        check("CLI --alpha bukan angka -> exit 2", kode == 2)
        # P10: flag duplikat ditolak, bukan diam-diam nilai terakhir.
        kode, _out, err = jalankan_cli(
            ["score", sah, "--alpha", "1", "--alpha", "2"])
        check("P10 CLI --alpha duplikat -> exit 2",
              kode == 2 and "duplikat" in err)
        kode, _out, err = jalankan_cli(
            ["score", sah, "--iou-threshold", "0.5",
             "--iou-threshold", "0.6"])
        check("P10 CLI --iou-threshold duplikat -> exit 2",
              kode == 2 and "duplikat" in err)
        kode, _out, _err = jalankan_cli(
            ["score", sah, "--alpha", "1", "--iou-threshold", "0.5"])
        check("CLI --alpha + --iou-threshold masing-masing sekali -> 0",
              kode == 0)

        kasus_cli_rusak = [
            ("JSON rusak", "{bukan json"),
            ("kunci JSON duplikat tingkat atas",
             '{"gold": [], "gold": [], "predicted": []}'),
            ("kunci JSON duplikat bersarang",
             '{"gold": [{"criterion": "K-A", "criterion": "K-B",'
             ' "file": "a.py", "span": [1, 2]}], "predicted": []}'),
            ("NaN bukan JSON sah",
             '{"alpha": NaN, "gold": [], "predicted": []}'),
            ("skema rusak", '{"gold": [{"criterion": "K-A"}],'
                            ' "predicted": []}'),
            ("EGM7 nesting JSON 100 ribu",
             "[" * 100000 + "]" * 100000),
            ("EGM7 lone surrogate label",
             '{"gold":[{"criterion":"\\ud800","file":"a.py",'
             '"span":[1,2]}],"predicted":[{"criterion":'
             '"\\ud800","file":"a.py","span":[1,2]}]}'),
            ("EGM7 alpha int raksasa JSON",
             '{"alpha":1' + "0" * 400
             + ',"gold":[],"predicted":[]}'),
        ]
        for nama, teks in kasus_cli_rusak:
            kode, _out, err = jalankan_cli(
                ["score", tulis("rusak.json", teks)])
            check(f"CLI input rusak exit 2: {nama}",
                  kode == 2 and "error" in err)
        kode, _out, _err = jalankan_cli(
            ["score", str(Path(d) / "tidak-ada.json")])
        check("CLI berkas hilang -> exit 2", kode == 2)
        # Timing di blok ini + FIFO timeout di bawah SENGAJA
        # wall-clock (monotonic): yang diuji hang anak/I/O, dan
        # process_time induk tidak menghitung waktu menunggu.
        # --- EGM12 B2 berkas khusus ber-st_size 0: symlink
        # /dev/zero dulu dibaca read_text tanpa batas
        # (MemoryError exit 1), FIFO tanpa penulis hang di
        # open/read. Kini baca biner terbatas cap+1 byte
        # O_NONBLOCK -> exit 2 cepat, stderr kecil.
        if hasattr(os, "symlink") and Path("/dev/zero").exists():
            p_zero = Path(d) / "zero.json"
            os.symlink("/dev/zero", p_zero)
            mulai = _time.monotonic()
            kode, _out, err = jalankan_cli(
                ["score", str(p_zero)])
            check("EGM12 B2 symlink /dev/zero -> exit 2 "
                  "cepat, stderr kecil (baca terbatas cap)",
                  kode == 2 and len(err) < 600
                  and _time.monotonic() - mulai < 10)
        if hasattr(os, "mkfifo"):
            p_fifo = Path(d) / "fifo.json"
            os.mkfifo(p_fifo)
            mulai = _time.monotonic()
            kode, _out, err = jalankan_cli(
                ["score", str(p_fifo)])
            check("EGM12 B2 FIFO tanpa penulis -> exit 2 "
                  "cepat, tidak hang",
                  kode == 2 and len(err) < 600
                  and _time.monotonic() - mulai < 10)
        # --- EGM12 M2 OSError tulis laporan: stdout yang
        # write/flush-nya gagal (BrokenPipeError/ENOSPC)
        # dulu traceback exit 1 / flush shutdown exit 120.
        # Kini main exit 2 + pesan stderr kecil.
        class StdoutRusak(io.StringIO):
            def write(self, teks):
                raise BrokenPipeError(32, "Broken pipe")

        buf_err_m2 = io.StringIO()
        with contextlib.redirect_stdout(StdoutRusak()), \
                contextlib.redirect_stderr(buf_err_m2):
            kode_m2 = main(["score", sah])
        check("EGM12 M2 BrokenPipe tulis laporan -> exit 2 "
              "+ stderr kecil",
              kode_m2 == 2
              and "laporan tidak bisa ditulis"
              in buf_err_m2.getvalue()
              and len(buf_err_m2.getvalue()) < 600)
        class StderrRusak(io.StringIO):
            def write(self, teks):
                raise OSError(28, "No space left on device")

        with contextlib.redirect_stderr(StderrRusak()):
            kode_m2b = main(
                ["score", str(Path(d) / "tidak-ada.json")])
        check("EGM12 M2 stderr /dev/full pesan error -> "
              "tetap exit 2 tanpa traceback",
              kode_m2b == 2)
        # --- EGM13 B1 output non-ASCII encoding ascii:
        # label non-ASCII dulu UnicodeEncodeError di tengah
        # streaming (JSON parsial + traceback exit 1). Kini
        # laporan ensure_ascii murni ASCII, label pulih
        # persis sesudah json.loads, dan stream ascii nyata
        # menerima laporan utuh.
        nonascii = tulis("nonascii.json", json.dumps({
            "gold": [{"primary": "KODE-\u00e9-\u00fc",
                      "file": "a.py", "span": [1, 2]}],
            "predicted": [{"primary": "KODE-\u00e9-\u00fc",
                           "file": "a.py", "span": [1, 2]}]},
            ensure_ascii=False))
        kode, out, _err = jalankan_cli(["score", nonascii])
        check("EGM13 B1 laporan label non-ASCII murni ASCII "
              "+ label pulih persis",
              kode == 0 and out.isascii()
              and json.loads(out)["per_code"][
                  "KODE-\u00e9-\u00fc"]["tp"] == 1)
        buf_ascii = io.BytesIO()
        stream_ascii = io.TextIOWrapper(
            buf_ascii, encoding="ascii", write_through=True)
        buf_err_ascii = io.StringIO()
        with contextlib.redirect_stdout(stream_ascii), \
                contextlib.redirect_stderr(buf_err_ascii):
            kode_ascii = main(["score", nonascii])
        check("EGM13 B1 stdout encoding ascii -> exit 0, "
              "JSON utuh tanpa parsial",
              kode_ascii == 0
              and json.loads(
                  buf_ascii.getvalue().decode("ascii"))[
                      "macro_f1"] == 1.0)
        # Print aman: teks non-ASCII ke stream ascii ditulis
        # backslashreplace utuh, bukan UnicodeEncodeError.
        buf_print = io.BytesIO()
        stream_print = io.TextIOWrapper(
            buf_print, encoding="ascii", write_through=True)
        _print_aman("label \u00e9 \u2014 uji", stream_print)
        check("EGM13 B1 _print_aman stream ascii -> "
              "backslashreplace utuh",
              buf_print.getvalue()
              == b"label \\xe9 \\u2014 uji\n")
        # --- EGM13 B2 amplifikasi parse JSON: token
        # struktural di luar string ber-cap pra-pindai byte
        # sebelum json.loads (10 juta [] dulu RSS 814 MB).
        check("EGM13 B2 pra-pindai token: kurung/koma di "
              "dalam string tidak dihitung, kutip ter-escape "
              "tidak menutup string",
              _pindai_token_json(
                  b'{"a":"[[,,{{","b":"x\\"[[,,"}',
                  cap=5) == 2)
        try:
            _pindai_token_json(b"[[],[],[]]", cap=5)
        except InputError:
            checks.append(
                "EGM13 B2 pra-pindai token di atas cap ditolak")
        else:
            raise AssertionError(
                "EGM13 B2 token di atas cap diterima")
        banyak = tulis(
            "banyak.json",
            '{"bundles":[[]' + ",[]" * 1200000 + "]}")
        mulai = _time.process_time()
        kode, out, err = jalankan_cli(["score", banyak])
        check("EGM13 B2 1,2 juta [] -> exit 2 token cap "
              "cepat, stdout kosong, stderr kecil",
              kode == 2 and out == "" and len(err) < 600
              and "token struktural" in err
              and _time.process_time() - mulai < 10)
        kurung = tulis("kurung.json", json.dumps({
            "gold": [{"primary": "[[,,{{]]", "file": "a.py",
                      "span": [1, 2]}],
            "predicted": [{"primary": "[[,,{{]]",
                           "file": "a.py", "span": [1, 2]}]}))
        kode, _out, _err = jalankan_cli(["score", kurung])
        check("EGM13 B2 kontrol label kurung/koma string "
              "tetap diterima exit 0", kode == 0)
        # --- EGM14 B1 amplifikasi parse objek: kolon
        # (entri k:v) di luar string ber-cap tersendiri
        # terkalibrasi kebutuhan sah maksimum; objek 2,2
        # juta entri dulu lolos cap token struktural lalu
        # ter-parse jadi dict raksasa (RSS 729 MB).
        check("EGM14 B1 cap entri objek terkalibrasi sah "
              "maksimum 722535 <= cap < 2,2 juta",
              100000 * 7 + 2048 * 3 + 16384 + 7
              <= MAX_JSON_OBJECT_ENTRIES < 2200000)
        check("EGM14 B1 pra-pindai kolon: kolon di dalam "
              "string tidak dihitung, kutip ter-escape "
              "tidak menutup string",
              _pindai_token_json(
                  b'{"a":"::::","b":"x\\"::"}',
                  cap=5, cap_entri=2) == 2)
        try:
            _pindai_token_json(
                b'{"a":1,"b":2,"c":3}', cap_entri=2)
        except InputError as exc:
            check("EGM14 B1 entri objek di atas cap "
                  "ditolak pesan entri objek",
                  "entri objek" in str(exc))
        else:
            raise AssertionError(
                "EGM14 B1 entri objek di atas cap diterima")
        # Batas persis: cap entri lolos, cap+1 ditolak
        # (bentuk k:v berulang; kunci duplikat urusan
        # parser, pra-pindai hanya menghitung kolon).
        pas = (b'{"a":0'
               + b',"a":0' * (MAX_JSON_OBJECT_ENTRIES - 1)
               + b"}")
        _pindai_token_json(pas)
        try:
            _pindai_token_json(
                b'{"a":0'
                + b',"a":0' * MAX_JSON_OBJECT_ENTRIES
                + b"}")
        except InputError:
            checks.append(
                "EGM14 B1 entri objek = cap lolos, "
                "cap+1 ditolak pra-pindai")
        else:
            raise AssertionError(
                "EGM14 B1 entri objek cap+1 diterima")
        objek_besar = tulis(
            "objek-besar.json",
            "{" + ",".join(
                f'"k{i}":0' for i in range(800000)) + "}")
        mulai = _time.process_time()
        kode, out, err = jalankan_cli(
            ["score", objek_besar])
        check("EGM14 B1 objek 800 ribu entri k:v -> "
              "exit 2 entri objek cepat, stdout kosong, "
              "stderr kecil",
              kode == 2 and out == "" and len(err) < 600
              and "entri objek" in err
              and _time.process_time() - mulai < 10)
        # --- EGM14 M1 encode laporan sekali jalan:
        # hasil persis json.dumps compact ensure_ascii +
        # newline, di atas cap tidak menulis apa pun.
        laporan_uji = {"per_code": {
            "KODE-\u00e9": {"tp": 1, "f1": 0.5}},
            "macro_f1": 1.0}
        buf_laporan = io.StringIO()
        _tulis_laporan_json(laporan_uji, buf_laporan)
        check("EGM14 M1 laporan encode sekali jalan "
              "persis dumps compact ensure_ascii",
              buf_laporan.getvalue() == json.dumps(
                  laporan_uji, ensure_ascii=True,
                  separators=(",", ":")) + "\n")
        buf_cap = io.StringIO()
        try:
            _tulis_laporan_json(
                laporan_uji, buf_cap, cap=10)
        except InputError:
            check("EGM14 M1 laporan di atas cap ditolak "
                  "tanpa menulis apa pun",
                  buf_cap.getvalue() == "")
        else:
            raise AssertionError(
                "EGM14 M1 laporan di atas cap diterima")
        # --- EGM15 amplifikasi wakil kanonis: 9 kelas
        # wakil 512 beranggota pendek Z0..Z8 x 100 bundle x
        # 1000 prediksi secondary Z0..Z8 dulu scoring +
        # dumps string ~470 MB/RSS 613 MB/8,2 detik baru
        # ditolak cap keluaran (estimasi per_code hanya
        # melihat 9 code distinct). Kini estimasi label
        # kanonis per kemunculan distinct per cacat menolak
        # pra-scoring cepat. Bundle yang sama dipakai ulang
        # 100x agar konstruksi kasusnya sendiri murah;
        # pra-pindai tetap menghitung tiap kemunculan.
        check("EGM15 cap estimasi label = cap keluaran",
              MAX_LABEL_REPORT_ESTIMATE_CHARS
              == MAX_OUTPUT_CHARS)
        kelas_egm15 = [[chr(ord("A") + i) * 512, f"Z{i}"]
                       for i in range(9)]
        bundle_egm15 = {"gold": [], "predicted": [
            {"primary": "P",
             "secondary": [f"Z{i}" for i in range(9)],
             "file": "f.py", "span": [1, 1], "blocker": False}
            for _ in range(1000)]}
        mulai = _time.process_time()
        try:
            score_input({"equivalence_classes": kelas_egm15,
                         "bundles": [bundle_egm15] * 100})
        except InputError as exc_egm15:
            check("EGM15 wakil512 x 100 bundle x 1000 "
                  "prediksi ditolak estimasi label "
                  "pra-scoring cepat",
                  "estimasi laporan label kanonis"
                  in str(exc_egm15)
                  and _time.process_time() - mulai < 5)
        else:
            raise AssertionError(
                "EGM15 amplifikasi wakil diterima")
        rep_wakil = score_input({
            "equivalence_classes": kelas_egm15,
            "gold": [], "predicted": [
                {"primary": "P", "secondary": ["Z0"],
                 "file": "f.py", "span": [1, 1]}]})
        check("EGM15 kontrol wakil512 kecil diterima, "
              "labels memuat wakil kanonis",
              rep_wakil["bundles"][0]
              ["unmatched_predicted"][0]["labels"]
              == ["A" * 512, "P"])
        # Distinct per cacat, bukan per anggota: 63
        # secondary sekelas menyatu ke satu wakil di
        # labels, jadi estimasi tidak menghitungnya 63x
        # (cap diturunkan sementara agar kasusnya kecil).
        cap_asli_egm15 = globals()[
            "MAX_LABEL_REPORT_ESTIMATE_CHARS"]
        globals()["MAX_LABEL_REPORT_ESTIMATE_CHARS"] = 100000
        try:
            rep_sekelas = score_input({
                "equivalence_classes": [
                    ["A" * 512]
                    + [f"Z{i}" for i in range(63)]],
                "gold": [], "predicted": [
                    {"primary": "P",
                     "secondary": [f"Z{i}" for i in range(63)],
                     "file": "f.py", "span": [1, 1],
                     "blocker": False}
                    for _ in range(100)]})
        finally:
            globals()["MAX_LABEL_REPORT_ESTIMATE_CHARS"] = \
                cap_asli_egm15
        check("EGM15 63 secondary sekelas dihitung satu "
              "wakil per cacat, bukan 63x",
              len(rep_sekelas["bundles"][0]
                  ["unmatched_predicted"]) == 100)
        # Estimasi total laporan adalah batas atas
        # serialisasi aktual (dasar pilihan dumps vs
        # streaming ber-cap di CLI).
        data_egm15 = normalize_input({
            "equivalence_classes": kelas_egm15,
            "precedence_pairs": [["Z0", "Z1"], ["Z1", "Z2"]],
            "gold": [{"primary": "Z2", "file": "f.py",
                      "span": [1, 10], "id": "g" * 100}],
            "predicted": [
                {"primary": "P",
                 "secondary": [f"Z{i}" for i in range(9)],
                 "file": "f.py", "span": [1, 10],
                 "id": "p" * 100},
                {"primary": "Z2", "file": "f.py",
                 "span": [1, 10], "id": "q"}]})
        rep_egm15 = _score_data(data_egm15)
        check("EGM15 estimasi total laporan >= panjang "
              "serialisasi aktual",
              data_egm15["estimasi_laporan"] >= len(
                  json.dumps(rep_egm15, ensure_ascii=True,
                             separators=(",", ":"))))
        # Encode streaming ber-cap: estimasi di atas cap
        # tetapi laporan aktual di bawah cap tercetak
        # persis; laporan di atas cap berhenti di cap
        # tanpa menulis apa pun (tanpa string utuh).
        buf_stream = io.StringIO()
        _tulis_laporan_json(laporan_uji, buf_stream,
                            cap=100000, estimasi=200000)
        check("EGM15 streaming estimasi berlebih tetap "
              "mencetak persis dumps compact",
              buf_stream.getvalue() == json.dumps(
                  laporan_uji, ensure_ascii=True,
                  separators=(",", ":")) + "\n")
        buf_stream_cap = io.StringIO()
        mulai = _time.process_time()
        try:
            _tulis_laporan_json(
                {"label": ["K" * 512] * 200000},
                buf_stream_cap, cap=1000000,
                estimasi=2000000)
        except InputError:
            check("EGM15 streaming di atas cap berhenti "
                  "cepat tanpa menulis apa pun",
                  buf_stream_cap.getvalue() == ""
                  and _time.process_time() - mulai < 5)
        else:
            raise AssertionError(
                "EGM15 streaming di atas cap diterima")
        # --- EGM15 minor FIFO timeout: penulis membuka
        # FIFO lalu diam (fd O_RDWR penjaga = sisi penulis
        # hadir, tanpa data/EOF) dulu menggantung di
        # select tanpa timeout; kini timeout baca total.
        if hasattr(os, "mkfifo"):
            p_fifo_tahan = Path(d) / "fifo-tahan.json"
            os.mkfifo(p_fifo_tahan)
            fd_jaga = os.open(p_fifo_tahan, os.O_RDWR)
            try:
                mulai = _time.monotonic()
                try:
                    load_json_file(str(p_fifo_tahan),
                                   batas_waktu=0.2)
                except InputError as exc_fifo:
                    check("EGM15 FIFO berpenulis tanpa "
                          "data/EOF -> timeout exit 2 cepat, "
                          "tidak hang",
                          "timeout" in str(exc_fifo)
                          and _time.monotonic() - mulai < 5)
                else:
                    raise AssertionError(
                        "EGM15 FIFO diam diterima")
            finally:
                os.close(fd_jaga)
        # --- EGM15 minor pra-pindai kutip escape: run
        # backslash panjang + kutip ter-escape banyak
        # dihitung kerja C, paritas tetap persis.
        mulai = _time.process_time()
        check("EGM15 pra-pindai run 2 juta backslash + "
              "koma string: token luar persis, cepat",
              _pindai_token_json(
                  b'{"a":"' + b"\\" * 2000000
                  + b'","b":"' + b"," * 2300000 + b'"}') == 2
              and _time.process_time() - mulai < 5)
        check("EGM15 pra-pindai 500 ribu kutip ter-escape "
              "tidak menutup string",
              _pindai_token_json(
                  b'{"a":"' + b'\\"' * 500000
                  + b"," * 2300000 + b'"}') == 1)
        kode, _out, _err = jalankan_cli([])
        check("CLI tanpa argumen -> exit 2", kode == 2)
        # --- EGM16 B1 manfaat induk x gold tak terpakai:
        # 660 SPEC + 340 GEN identik, precedence GEN->SPECi,
        # gold 660 SPEC + 340 lain (input ~0,17 MB) dulu
        # menghitung 660 ribu entri manfaat + dict gate 661
        # ribu entri = 11,97 detik/RSS 576 MB padahal tepi
        # matching hanya 660 diagonal. Kini manfaat hanya
        # pasangan tepi, gate on-the-fly, bebangan faktor
        # puluhan + cap entri degradasi tanpa gate.
        def input_egm16(gold_disjoint=False):
            return {
                "precedence_pairs": [["GEN", f"SPEC{i}"]
                                     for i in range(660)],
                "bundles": [{
                    "predicted": (
                        [{"primary": f"SPEC{i}", "file": "f.py",
                          "span": [1, 10]} for i in range(660)]
                        + [{"primary": "GEN", "file": "f.py",
                            "span": [1, 10]}
                           for _ in range(340)]),
                    "gold": (
                        [{"primary": f"GOLD{j}", "file": "f.py",
                          "span": [1, 10]} for j in range(1000)]
                        if gold_disjoint else
                        [{"primary": f"SPEC{j}", "file": "f.py",
                          "span": [1, 10]} for j in range(660)]
                        + [{"primary": f"GOLD{j}", "file": "f.py",
                            "span": [1, 10]}
                           for j in range(340)])}]}
        mulai = _time.process_time()
        rep_egm16 = score_input(input_egm16())
        check("EGM16 B1 660 SPEC+340 GEN manfaat hanya tepi "
              "matching: 660 cocok + 340 ter-suppress cepat "
              "(<10 detik CPU, dulu 11,97)",
              rep_egm16["bundles"][0]["counts"]["matched"] == 660
              and rep_egm16["bundles"][0]["counts"]["deduped"]
              == 340
              and rep_egm16["false_blockers_total"] == 0
              and _time.process_time() - mulai < 10)
        mulai = _time.process_time()
        rep_egm16_disjoint = score_input(input_egm16(True))
        check("EGM16 B1 gold disjoint nol tepi: manfaat tidak "
              "dihitung, nol cocok cepat (<5 detik CPU)",
              rep_egm16_disjoint["bundles"][0]["counts"]
              ["matched"] == 0
              and _time.process_time() - mulai < 5)
        data_egm16 = normalize_input(input_egm16())
        bundle_egm16 = data_egm16["bundles"][0]
        bobot_egm16 = _bobot_label_global(
            data_egm16["bundles"], data_egm16["canon"])
        mulai = _time.process_time()
        (_k16, manfaat_egm16, _c16, _gp16, _gg16) = \
            _kredit_supresi_seri(
                bundle_egm16["predicted"], bundle_egm16["gold"],
                data_egm16["canon"],
                data_egm16["precedence_closure"],
                data_egm16["iou_threshold_fraction"], bobot_egm16,
                _anggaran_global_baru(), kembalikan_manfaat=True,
                ancestors=data_egm16["precedence_ancestors"])
        check("EGM16 B1 kredit langsung tanpa pasangan_tepi: "
              "660 ribu entri terdegradasi cap ke 660 potensi "
              "tanpa gate cepat (<5 detik CPU)",
              len(manfaat_egm16) == 660
              and all(g == -1 for _a, g in manfaat_egm16)
              and _time.process_time() - mulai < 5)
        (_k16b, manfaat_egm16b, _c16b, _gp16b, _gg16b) = \
            _kredit_supresi_seri(
                bundle_egm16["predicted"], bundle_egm16["gold"],
                data_egm16["canon"],
                data_egm16["precedence_closure"],
                data_egm16["iou_threshold_fraction"], bobot_egm16,
                _anggaran_global_baru(), kembalikan_manfaat=True,
                ancestors=data_egm16["precedence_ancestors"],
                pasangan_tepi=[(i, i) for i in range(660)])
        check("EGM16 B1 kredit pasangan_tepi diagonal: tepat "
              "660 entri gate gold (bukan 660 ribu)",
              len(manfaat_egm16b) == 660
              and all(g != -1 for _a, g in manfaat_egm16b))
        # Kalibrasi opsi supresi: 400 GEN x 660 induk SPEC
        # estimasi opsi terkalibrasi 400 x (660x12 + sort
        # 660x10/2) = 4,49 juta > pool konstruksi 4 juta,
        # ditolak sebelum opsi dibangun (faktor lama hanya
        # membebankan 1,06 juta; sejak EGM17 cap memori opsi
        # 264.000 > 262.144 unit menolaknya lebih dulu).
        try:
            suppress_duplicates(
                bundle_egm16["predicted"]
                + [{"id": f"gen-ekstra{i}", "primary": "GEN",
                    "secondary": [], "file": "f.py",
                    "span": (1, 10), "blocker": True}
                   for i in range(60)],
                bundle_egm16["gold"][:660],
                {i: i for i in range(660)}, {}, {},
                data_egm16["precedence_closure"],
                data_egm16["iou_threshold_fraction"], bobot_egm16,
                _anggaran_global_baru(),
                turunan=_turunan_precedence(
                    data_egm16["precedence_ancestors"]))
        except InputError as exc_egm16:
            assert "cap memori opsi" in str(exc_egm16), exc_egm16
            checks.append(
                "EGM16 kalibrasi opsi supresi 400 GEN x 660 "
                "induk ditolak cap memori opsi (EGM17) sebelum "
                "dibangun")
        else:
            raise AssertionError(
                "EGM16 kalibrasi opsi supresi diterima")
        # --- EGM17 B1/B2 opsi supresi: faktor per label
        # Fraction+hash+komponen+tabel tak terbebankan
        # (28 ribu opsi ber-63 secondary, input ~0,1 MB,
        # dulu ~6-8 detik/RSS ~204-216 MB) + memori opsi
        # tanpa cap (210 ribu opsi ber-1 secondary dulu RSS
        # ~342 MB). Kini TP/FP/nilai diagregat per (item,
        # tanda induk/gold), faktor label 2 -> 6, dan cap
        # memori Sigma kandidat x (1 + secondary) <= 262144
        # unit per bundle menolak kedua bentuk sebelum opsi
        # dibangun; kontrol di bawah cap tetap diterima.
        def input_egm17(n_induk, n_gen, secondary):
            return {
                "precedence_pairs": [["GEN", f"SPEC{i}"]
                                     for i in range(n_induk)],
                "bundles": [{
                    "predicted": (
                        [{"primary": f"SPEC{i}", "file": "f.py",
                          "span": [1, 10]}
                         for i in range(n_induk)]
                        + [{"primary": "GEN",
                            "secondary": secondary,
                            "file": "f.py", "span": [1, 10]}
                           for _ in range(n_gen)]),
                    "gold": [{"primary": f"SPEC{i}",
                              "file": "f.py", "span": [1, 10]}
                             for i in range(n_induk)]}]}
        for nama_egm17, masukan_egm17 in (
                ("B1 200 induk x 140 GEN ber-63 secondary "
                 "(28 ribu opsi)",
                 input_egm17(200, 140,
                             [f"L{k}" for k in range(63)])),
                ("B2 300 induk x 700 GEN ber-1 secondary "
                 "(210 ribu opsi)",
                 input_egm17(300, 700, ["L0"]))):
            mulai = _time.process_time()
            try:
                score_input(masukan_egm17)
            except InputError as exc_egm17:
                check(f"EGM17 {nama_egm17} ditolak cap memori "
                      f"opsi sebelum konstruksi cepat "
                      f"(<5 detik CPU)",
                      "cap memori opsi" in str(exc_egm17)
                      and _time.process_time() - mulai < 5)
            else:
                raise AssertionError(
                    f"EGM17 {nama_egm17} diterima")
        rep_egm17_kontrol = score_input(
            input_egm17(100, 100, ["L0"]))
        check("EGM17 kontrol di bawah cap memori opsi "
              "(100 induk x 100 GEN ber-1 secondary) diterima: "
              "100 cocok + 100 ter-suppress",
              rep_egm17_kontrol["bundles"][0]["counts"]
              ["matched"] == 100
              and rep_egm17_kontrol["bundles"][0]["counts"]
              ["deduped"] == 100)
        # Agregat tanda induk/gold: induk1 menyerap L0/L1
        # (sudah labelnya) dan gold-nya memuat L2, jadi slot
        # GEN ber-secondary L0..L3 terhadap induk1 adalah
        # L2 TP + L3 FP; terhadap induk2 keempatnya FP.
        # Nilai agregat harus memilih induk1 persis seperti
        # loop Fraction per opsi lama.
        rep_egm17_agregat = score_input({
            "precedence_pairs": [["GEN", "SPEC1"],
                                 ["GEN", "SPEC2"]],
            "bundles": [{
                "predicted": [
                    {"id": "induk1", "primary": "SPEC1",
                     "secondary": ["L0", "L1"], "file": "f.py",
                     "span": [1, 10]},
                    {"id": "induk2", "primary": "SPEC2",
                     "secondary": [], "file": "f.py",
                     "span": [1, 10]},
                    {"id": "gen", "primary": "GEN",
                     "secondary": ["L0", "L1", "L2", "L3"],
                     "file": "f.py", "span": [1, 10]}],
                "gold": [
                    {"primary": "SPEC1",
                     "secondary": ["L0", "L1", "L2"],
                     "file": "f.py", "span": [1, 10]},
                    {"primary": "SPEC2", "secondary": [],
                     "file": "f.py", "span": [1, 10]}]}]})
        check("EGM17 agregat TP/FP/nilai per tanda induk/gold "
              "memilih induk1 (L2 TP + L3 FP) atas induk2 "
              "(4 FP)",
              rep_egm17_agregat["bundles"][0]["counts"]
              ["deduped"] == 1
              and rep_egm17_agregat["bundles"][0]
              ["deduped_predicted"][0]["kept_id"] == "induk1")

    _print_aman(
        f"self-test: OK (attribution_score: {len(checks)} pemeriksaan — "
          f"Hungarian vs brute-force, graft 2-4 + distractor, equivalence, "
          f"multi-label, supresi pasca-matching P1-P4, skala biaya P7, "
          f"primary tertukar P8, flag duplikat P10, N1 reward TP + "
          f"N2 induk secondary + N3 gate gold (permutasi), A seri "
          f"komposisi/renaming sampah + bobot global, B assignment "
          f"supresi bersama (renaming), EGM4 seri DATA vs "
          f"CODE+[TEST] tanpa id + anggaran DP nyata/parent-pointer/"
          f"pangkas dominasi/lokal berbatas, EGM5 seri supresi "
          f"TP/FP sebelum kept_id (DP/lokal/pangkas) + anggaran "
          f"global + mask bit-length/batas label + Hungarian "
          f"rectangular, EGM6 saturasi kredit manfaat eksak + "
          f"semua permutasi kecil/shuffle besar + dedup eksak "
          f"kapasitas unit + DAG precedence Tarjan/dmax=2/"
          f"ancestor tuple terurut/audit deterministik/cap closure, "
          f"EGM7 komposisi manfaat seri 1/5 + saturasi pool "
          f"bundle tanpa id + id campuran eksplisit/otomatis + "
          f"digit leksikografik/sub-mikro + cap Hungarian padat "
          f"+ ukuran kelas eksak + crash fail-closed, "
          f"EGM8 akuntansi kerja pool global (kredit faktor "
          f"label, konstruksi opsi/tepi, indeks label, pool "
          f"matching/relasi global, cap total label/string), "
          f"EGM9 kandidat relasi/kredit agregat sebelum "
          f"konstruksi + degradasi relasi konsumsi pool, "
          f"EGM10 irisan matching/relasi 3x min label aktual "
          f"(filler penarik rata-rata ditolak/terdegradasi) + "
          f"output JSON compact ber-cap fail-closed, "
          f"EGM11 estimasi per_code pra-scoring + pesan "
          f"error terpotong + Fraction penyebut terbatas "
          f"bit + bundle_id tie isi, "
          f"EGM12 saturasi relasi+kredit bundle identik "
          f"bundle_id eksplisit + baca berkas khusus "
          f"terbatas + jumlah Fraction secondary terurut "
          f"+ OSError tulis laporan exit 2, "          f"EGM13 laporan ensure_ascii/print aman encoding "          f"ascii + cap token struktural JSON pra-pindai + "          f"ancestors terurut manfaat bebas hashseed, "
          f"EGM14 cap entri objek kolon pra-pindai "
          f"terkalibrasi sah maksimum + encode laporan C "
          f"sekali jalan cap tetap, "
          f"EGM15 estimasi label wakil kanonis pra-scoring "
          f"+ encode streaming ber-cap berhenti di cap + "
          f"timeout FIFO + pra-pindai run backslash C, "
          f"EGM16 manfaat kredit hanya tepi kandidat "
          f"matching + gate on-the-fly + faktor puluhan/cap "
          f"entri degradasi + kalibrasi opsi supresi, "
          f"EGM17 agregat Fraction opsi per tanda induk/gold "
          f"+ faktor label opsi 6 + cap memori opsi "
          f"262144 unit pra-konstruksi, "
          f"seri blocker, closure "
          f"precedence_pairs, label_exact non-komposit, IoU Fraction "
          f"span raksasa, IoU batas, "
          f"input rusak exit 2)", sys.stdout)
    return 0


# ---------------------------------------------------------------- CLI

def _tulis_laporan_json(laporan, out, cap=MAX_OUTPUT_CHARS,
                        estimasi=None):
    """Tulis laporan JSON compact satu baris, ber-cap.

    EGM10 M1: indent=2 mengamplifikasi laporan padat label
    menjadi 204 MB / RSS ~2 GB, jadi separators compact.
    EGM14 M1: encode C SEKALI jalan (json.dumps) lalu
    panjangnya dicek cap sebelum apa pun ditulis — di atas
    cap InputError fail-closed dan stdout tetap kosong
    (bukan JSON parsial). iterencode dua lintasan lama
    (hitung chunk demi chunk + tulis chunk demi chunk,
    loop Python per chunk) atas laporan 48 juta karakter
    terukur reviewer 14,9 detik/RSS 390 MB; dumps C sekali
    jalan jauh lebih cepat dan string hasilnya satu objek
    (bukan daftar chunk). EGM15: dumps hanya dipakai bila
    `estimasi` (batas atas serialisasi pra-scoring dari
    normalize_input) <= cap, jadi stringnya terbukti
    <= cap — harga lama "string di atas cap terlanjur
    dibangun sekali" (wakil kanonis terulang: ~470 MB)
    tidak lagi dibayar. Estimasi di atas cap (atau tidak
    diberikan) memakai encode streaming SATU lintasan
    ber-cap: chunk iterencode diakumulasi tergabung per
    ~1 juta karakter dan berhenti begitu total melewati
    cap, tanpa membangun string utuh dan tanpa menulis
    apa pun — memori serialisasi terbatas cap + satu
    chunk, laporan sah di bawah cap yang estimasinya
    berlebih tetap tercetak persis sama. Cap
    MAX_OUTPUT_CHARS tetap. EGM13 B1: ensure_ascii=True —
    laporan murni ASCII (\\uXXXX) sehingga stdout
    ber-encoding ascii tidak UnicodeEncodeError di tengah
    tulis; cap menghitung panjang ter-escape.
    """
    if estimasi is not None and estimasi <= cap:
        teks = json.dumps(laporan, ensure_ascii=True,
                          separators=(",", ":"))
        if len(teks) > cap:
            # Estimasi adalah batas atas; cabang ini hanya
            # pengaman bila komponen laporan baru lolos
            # estimasi — tetap fail-closed tanpa parsial.
            raise InputError(
                f"laporan JSON compact melebihi cap keluaran "
                f"{cap} karakter (laporan terlalu besar untuk "
                f"dicetak utuh — pecah bundle atau kurangi "
                f"cacat/label per bundle)")
        out.write(teks)
        out.write("\n")
        return
    encoder = json.JSONEncoder(ensure_ascii=True,
                               separators=(",", ":"))
    bagian = []
    buffer = []
    panjang_buffer = 0
    total = 0
    for chunk in encoder.iterencode(laporan):
        total += len(chunk)
        if total > cap:
            raise InputError(
                f"laporan JSON compact melebihi cap keluaran "
                f"{cap} karakter (laporan terlalu besar untuk "
                f"dicetak utuh — pecah bundle atau kurangi "
                f"cacat/label per bundle)")
        buffer.append(chunk)
        panjang_buffer += len(chunk)
        if panjang_buffer >= 1024 * 1024:
            bagian.append("".join(buffer))
            buffer = []
            panjang_buffer = 0
    if buffer:
        bagian.append("".join(buffer))
    for teks in bagian:
        out.write(teks)
    out.write("\n")


def _senyapkan_fd(stream):
    """Arahkan fd stream ke /dev/null sesudah tulisnya gagal
    (BrokenPipeError/ENOSPC): buffer TextIOWrapper yang masih
    berisi sisa tulisan akan di-flush interpreter saat
    shutdown dan mengubah exit 2 menjadi exit 120 +
    "Exception ignored" (EGM12 M2 — berlaku stdout laporan
    DAN stderr pesan error). Stream bukan fd nyata
    (StringIO self-test) dibiarkan."""
    try:
        fd_null = os.open(os.devnull, os.O_WRONLY)
        try:
            os.dup2(fd_null, stream.fileno())
        finally:
            os.close(fd_null)
    except (OSError, ValueError, AttributeError):
        pass


def _print_aman(teks, stream):
    """print satu baris yang tidak meledak di encoding sempit.

    EGM13 B1: teks non-ASCII (ringkasan self-test ber-em
    dash, pesan error memuat label pengguna) di stream
    ber-encoding ascii dulu UnicodeEncodeError traceback
    exit 1. Encoding stream dicek SEBELUM menulis apa pun;
    bila teks tidak muat, ditulis versi ASCII
    backslashreplace utuh — tidak ada tulisan parsial.
    """
    encoding = getattr(stream, "encoding", None) or "utf-8"
    try:
        teks.encode(encoding)
    except (UnicodeEncodeError, LookupError):
        teks = teks.encode(
            "ascii", "backslashreplace").decode("ascii")
    stream.write(teks + "\n")


def _tulis_stderr(teks):
    """Tulis pesan error kecil ke stderr; kegagalan tulisnya
    sendiri (stderr /dev/full, pipa tertutup) ditelan +
    fd-nya disenyapkan — exit code 2 yang bicara, bukan
    traceback OSError exit 1 / flush shutdown exit 120
    (EGM12 M2). Non-ASCII di stderr ascii ditulis
    backslashreplace (EGM13 B1)."""
    try:
        _print_aman(teks, sys.stderr)
        sys.stderr.flush()
    except (OSError, UnicodeError):
        _senyapkan_fd(sys.stderr)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv == ["--self-test"]:
        try:
            return self_test()
        except (OSError, UnicodeError) as exc:
            _senyapkan_fd(sys.stdout)
            _tulis_stderr(
                f"error: keluaran self-test tidak bisa "
                f"ditulis: {type(exc).__name__}: "
                f"{_potong_teks(str(exc))}")
            return 2
    if argv and argv[0] == "score":
        argv = argv[1:]
    elif not (argv and argv[0].endswith(".json")):
        _tulis_stderr(
            "penggunaan: attribution_score.py score berkas.json "
            "[--alpha X] [--iou-threshold Y] | --self-test")
        return 2
    if not argv:
        _tulis_stderr("error: berkas JSON wajib diberikan")
        return 2
    path, sisa = argv[0], argv[1:]
    alpha_override = None
    iou_override = None
    opsi_terlihat = set()
    k = 0
    while k < len(sisa):
        opsi = sisa[k]
        if opsi in ("--alpha", "--iou-threshold"):
            if opsi in opsi_terlihat:
                _tulis_stderr(
                    f"error: flag duplikat: "
                    f"{_ringkas_nilai(opsi)}")
                return 2
            opsi_terlihat.add(opsi)
        if opsi in ("--alpha", "--iou-threshold") and k + 1 < len(sisa):
            try:
                nilai = float(sisa[k + 1])
            except ValueError:
                _tulis_stderr(
                    f"error: {_ringkas_nilai(opsi)} harus "
                    f"angka, dapat "
                    f"{_ringkas_nilai(sisa[k + 1])}")
                return 2
            if opsi == "--alpha":
                alpha_override = nilai
            else:
                iou_override = nilai
            k += 2
        else:
            _tulis_stderr(
                f"error: argumen tak dikenal: "
                f"{_ringkas_nilai(opsi)}")
            return 2
    try:
        data = normalize_input(load_json_file(path),
                               alpha_override, iou_override)
        laporan = _score_data(data)
    except InputError as exc:
        _tulis_stderr(f"error: {exc}")
        return 2
    try:
        _tulis_laporan_json(
            laporan, sys.stdout,
            estimasi=data["estimasi_laporan"])
        # Flush eksplisit di dalam try: laporan kecil yang
        # masih di buffer ke /dev/full/pipa tertutup dulu baru
        # gagal saat flush shutdown interpreter (exit 120).
        sys.stdout.flush()
    except InputError as exc:
        _tulis_stderr(f"error: {exc}")
        return 2
    except (OSError, UnicodeError) as exc:
        # BrokenPipeError/ENOSPC tulis laporan (EGM12 M2) +
        # UnicodeEncodeError encoding sempit (EGM13 B1,
        # pertahanan kedua sesudah ensure_ascii=True):
        # dulu traceback exit 1 (laporan besar, gagal di
        # tengah streaming) atau exit 120 (laporan kecil,
        # gagal flush shutdown). Kini exit 2 + pesan stderr
        # kecil; JSON parsial yang sudah terlanjur tertulis
        # sebelum kegagalan tidak bisa ditarik kembali.
        _senyapkan_fd(sys.stdout)
        _tulis_stderr(
            f"error: laporan tidak bisa ditulis: "
            f"{type(exc).__name__}: {_potong_teks(str(exc))}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
