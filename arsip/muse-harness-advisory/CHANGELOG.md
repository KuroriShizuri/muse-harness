# CHANGELOG — judge-harness

Riwayat perubahan skill judge-harness. Entri terbaru di atas.

## 2026-12-15 — gabungan delta skeleton/CI INT11 di atas pohon INT13 (lane INT14)

Dry-run integrasi: delta INT11 terhadap INT7 (16 berkas:
skeleton homoglyph + gen_skeleton_table + wiring CI INT2g)
diterapkan 3-arah basis INT7 ke salinan pohon INT13 (race
pin×lock INT7 + dokumen INT9). Overlap kedua sisi tepat
6 berkas (CHANGELOG, CI.md, README, SKILL.md, SKILL.id.md,
scripts/ci_local.py); 10 berkas lain fast-forward sisi INT11
byte-per-byte. CI.md/README/SKILL EN/ID/ci_local mendarat
bersih tanpa konflik: wiring quick gabungan 8 langkah
(drift skeleton + run_judge + monitor + turn_outcome +
2 smoke --help + doc_lint + doc_semantic), SKILL EN/ID
hitungan run_judge 300 berdampingan daftar 30 skrip
SCRIPTS_SELF_TEST + diff_test 245/245 saat ini + biner
1.762.160 byte. Satu konflik CHANGELOG 1 hunk diselesaikan
union urutan INT14 > INT11 > INT13 > INT9 > INT7 > INT6 >
INT1c > INT4 > INT1 > INT5 > INT3; entri lama tidak diedit
(angka biner 1.145.856 + quick 7/7 di entri INT13 dan quick
6/6 di entri INT11 adalah konteks pohon masing-masing,
tersusul entri ini). Hitungan terukur gabungan: quick 8/8
(run_judge 300, monitor 119, turn_outcome 30, doc_lint OK,
doc_semantic 93), self-test ci_local 42, judge_out 47,
probe sapu interleaving pin×lock 42/42, homoglyph A5
escape 29/56 sama persis baseline INT7 dengan FP 0/30 dan
beda paritas Py/Rust 0, varian workflow 8/8, diff_test
245/245 IDENTIK atas biner rebuild segar 1.762.160 byte,
tamper 1 entri tabel membuat quick FAILED 1/8 bernama drift
skeleton (pulih sha identik). Baterai penuh + EGM
level-merge + hosted CI gerbang parent sebelum merge;
residual INT11/INT13 berlaku apa adanya (homoglyph A5/A6
terbuka, opt-in `--kanonis` tetap bukan cutover);
rekonsiliasi parser struktural + dokumen kanonik lane
paralel milik parent sekali di akhir.

## 2026-12-15 — delta skeleton INT2 + wiring CI INT2c/INT2e + parser INT2g di atas gabungan INT7 (lane INT11)

Dry-run urutan benar sesudah temuan INT8 (delta CI tanpa skeleton
INT2 membuat quick merah drift): delta penuh INT2g terhadap basis
N5j (16 berkas) diterapkan sekali ke salinan pohon INT7
(INT6+INT1c). Seluruh berkas kode mendarat bersih lewat patch
(skeleton_table.rs + gen_skeleton_table.py baru, judge_out
Python/Rust, idlist_guard, ci_local, `mod skeleton_table` di
main.rs INT7); 6 hunk reject hanya dokumen konteks 241/ukuran
biner lama, di-union manual mempertahankan angka INT7
(diff_test 245/245, run_judge 300, vektor bersama 22) dan
ukuran biner rebuild segar pohon gabungan 1.762.160 byte
(SKILL EN/ID). Entri INT2g/INT2e/INT2c/INT2 mendarat di atas
entri N5j, di bawah garis INT7; angka 241/1.761.936 di entri
historis itu konteks pohon INT2, tersusul entri ini.
Verifikasi: gen_skeleton_table --check cocok (homoglyph INT7
kompatibel tabel INT2), ci_local --quick 6/6, self-test
ci_local 42 check, judge_out 47, diff_test 245/245 IDENTIK
atas biner rebuild segar, sapuan paritas skeleton
13.974 + sampel fuzz 6.922 + vektor 22 beda Python/Rust 0,
tamper 1 entri tabel membuat quick FAILED 1/6 dan tamper
`if:` langkah skeleton membuat self-test merah (keduanya
pulih sha identik). Residual homoglyph kelas A5/A6 tetap
terbuka apa adanya (escape 29/56, sama persis baseline INT7,
paritas beda 0) — penutupannya lane A6 terpisah, belum masuk
garis ini.

## 2026-12-14 — gabungan delta dokumen INT9 di atas pohon INT7 (lane INT13)

Dry-run integrasi: delta dokumen (diff pohon INT9 vs pohon
INT6, 26 berkas: doc standalone + grafik + backend default
muse-subagent) diterapkan 3-arah basis INT6 ke salinan pohon
INT7 (race pin×lock INT1c di atas INT6). Overlap kedua sisi
tepat 5 berkas (CHANGELOG, README, SKILL.md, SKILL.id.md,
scripts/run_judge.py); 21 berkas lain fast-forward sisi
dokumen. README/SKILL EN/ID/run_judge mendarat bersih tanpa
konflik: hitungan run_judge 300 berdampingan daftar 30 skrip
SCRIPTS_SELF_TEST + diff_test 245/245 saat ini, wording pin
tanpa kuantifier absolut sisi dokumen utuh, race pin×lock
run_judge utuh dengan backend default muse-subagent sisi
dokumen. Satu konflik CHANGELOG 1 hunk diselesaikan union
urutan INT13 > INT9 > INT7 > INT6 > INT1c > INT4 > INT1 >
INT5 > INT3; entri lama tidak diedit (angka run_judge 295 di
entri INT9 adalah konteks pohon INT6 saat itu, tersusul
entri ini). Hitungan terukur gabungan: probe sapu
interleaving pin×lock 42/42, self-test run_judge 300,
judge_out 47, doc_lint OK, doc_semantic 93, quick 7/7,
diff_test 245/245 IDENTIK atas biner rebuild segar
1.145.856 byte. Baterai penuh + EGM level-merge + hosted CI
gerbang parent sebelum merge; residual INT7/INT9 berlaku
apa adanya; opt-in `--kanonis` tetap, bukan cutover.

## 2026-12-14 — gabungan delta dokumen INT5c di atas pohon INT6 (lane INT9)

Dry-run integrasi: delta dokumen (diff pohon INT5c vs pohon
INT3, 26 berkas: doc standalone G2 + minor G5 + grafik O5 +
fix provenance INT5c) diterapkan 3-arah ke salinan pohon INT6
(delta N5l di atas INT4). Overlap kedua sisi 7 berkas
(CHANGELOG, CI.md, README.md, SKILL.md, SKILL.id.md,
scripts/diff_test.py, scripts/run_judge.py); README dan
diff_test mendarat bersih, 5 konflik 1-hunk diselesaikan
union: entri CHANGELOG INT6 di atas INT5, CI.md 245 vektor
dengan wording doc, SKILL EN/ID daftar 30 skrip
SCRIPTS_SELF_TEST dengan diff_test 245/245 saat ini
(hitungan historis fix5 dipertahankan), run_judge docstring
+ gerbang pin INT6 dengan backend default muse-subagent
sisi doc. Temuan interaksi: wording pin INT6 di SKILL EN/ID
memicu doc_lint absolute-claim; ditulis ulang tanpa
kuantifier absolut, semantik sama, doc_lint tidak
dilemahkan. Angka INT6 menang di dokumen gabungan:
tripwire 245, run_judge 295, biner 1.145.856 byte; sisa 241
di berkas tripwire nol. Hitungan terukur gabungan: quick
7/7, doc_lint OK, doc_semantic 93, diff_test 245/245
IDENTIK, judge_out 47. Baterai penuh + EGM level-merge +
hosted CI gerbang parent sebelum merge; residual INT5c/INT6
berlaku apa adanya; opt-in `--kanonis` tetap, bukan cutover.

## 2026-12-14 — delta INT1c (race pin×lock D9) di atas gabungan INT6 (lane INT7)

Dry-run integrasi: delta INT1c (diff pohon INT1c vs pohon INT4,
5 berkas: klaim retry/final membandingkan `diff_sha256` kini vs
snapshot di dalam lock, 5 vektor self-test interleaving,
hitungan run_judge 295 -> 300) diterapkan ke salinan pohon INT6
(delta N5l di atas INT4). Overlap delta dengan INT6 tepat
4 berkas (CHANGELOG fuzz 2 offset 21, entri INT1c mendarat di
bawah entri INT6 tepat di atas entri INT4; README/SKILL.md/
SKILL.id.md bersih tanpa offset/fuzz, angka N5l 245 +
biner 1.145.856 utuh berdampingan hitungan 300);
scripts/run_judge.py identik byte-per-byte pohon INT1c; nol
reject, nol sentuhan kode manual, satu-satunya sentuhan manual
adalah entri ini di puncak (entri INT6/INT1c/INT4 di bawah
tersusul, tidak diedit — angka 241/1.145.616 di entri INT1c
adalah konteks pohon INT4 saat itu). Hitungan terukur
gabungan: probe sapu interleaving INT1c 42/42, self-test
run_judge 300, diff_test 245/245 IDENTIK atas biner rebuild
segar 1.145.856 byte, quick 5/5. Baterai penuh + EGM
level-merge + hosted CI gerbang parent sebelum merge;
residual INT6/INT1c berlaku apa adanya (termasuk A13 symlink
catatan rendah); opt-in `--kanonis` tetap, bukan cutover.

## 2026-12-14 — delta N5l (frasa jamak surrogate) di atas gabungan INT4 (lane INT6)

Dry-run integrasi: delta N5l (diff pohon N5l vs pohon N5j,
8 berkas: gerbang run surrogate kontigu di main.rs, vektor
diff_test 98-101, tripwire 241 -> 245) diterapkan ke salinan
pohon INT4 (INT1 P16c + INT3 appeal K2c/timing di atas N5j).
Overlap delta dengan INT4 tepat 4 berkas (CHANGELOG fuzz 2
offset 68, entri N5l mendarat tepat di atas entri N5j;
README/SKILL.md/SKILL.id.md offset 12 tanpa fuzz, isi P16c
utuh); ci.yml/CI.md/diff_test.py/main.rs identik byte-per-byte
pohon N5l; nol reject, nol sentuhan kode manual, satu-satunya
sentuhan manual adalah entri ini di puncak (entri INT4/INT1/
INT3/K2/N5l di bawah tersusul, tidak diedit). Biner rebuild
segar 1.145.856 byte (dari 1.145.616), sinkron SKILL EN/ID;
tripwire 245 sinkron README/CI.md/workflow/SKILL EN/ID/
diff_test, sisa angka 241 di berkas tripwire nol. Hitungan
terukur gabungan: probe surrogate N5l 33/33, diff_test
245/245 IDENTIK. Baterai penuh + EGM level-merge + hosted CI
gerbang parent sebelum merge; residual INT4/N5l berlaku apa
adanya; opt-in `--kanonis` tetap, bukan cutover.

## 2026-12-14 — race add-pin pin×lock tertutup (lane INT1c, blocker D9)

Di atas pohon gabungan INT4. Cek pin tahap verdict membaca
snapshot sidecar di luar lock; tahap menunggu konkuren bisa
mem-pin diff (pemulihan belum-dipin, nonce sama) sesudah
snapshot itu, dan klaim final lama hanya membandingkan nonces —
verdict bersih tanpa diff bisa VALID final di atas pin yang baru
masuk, nonce ikut terkonsumsi. `_klaim_selesai_kanonis` dan
`_tandai_retry_kanonis` kini membandingkan juga `diff_sha256`
kini vs snapshot di dalam lock: pin bertambah/berubah sejak
snapshot menggagalkan klaim (jalur menunggu segar, nonce +
anggaran retry tidak terkonsumsi; verdict berikutnya membaca pin
dan berakhir UNCLEAR "hilang" tanpa diff terpin, pulih dengan
diff terpin). Sapu interleaving pin×lock×retry×klaim 42/42
(pre-fix 22/42), probe INT1b 68/69 (D9 lolos; sisa A13 symlink
catatan rendah), self-test run_judge 300 (295 + 5 vektor
interleaving final/retry), judge_out 47, idlist_guard 75,
diff_test 241/241 (biner 1.145.616 byte, sumber Rust tidak
disentuh), quick 5/5. Opt-in `--kanonis` tetap, bukan cutover.

## 2026-12-14 — gabungan INT1 (P16c) + INT3 (appeal K2c + timing N7d/N7f) (lane INT4)

Dry-run integrasi: delta INT3 (diff pohon INT3 vs pohon N5j,
7 berkas: appeal K2c + timing 13 situs `cpu < thr and
wall < 10*thr`, tanpa K2e cpu-saja) diterapkan ke salinan
pohon INT1 (P16c di atas N5j). Overlap kedua delta tepat
1 berkas (CHANGELOG, fuzz 2); keenam berkas kode/dokumen
identik byte-per-byte dengan pohon INT3, berkas P16c identik
dengan pohon INT1; nol reject, nol sentuhan kode manual,
satu-satunya sentuhan manual adalah entri ini di puncak.
Ukuran biner tidak berubah (sumber Rust tidak disentuh
kedua delta): 1.145.616 byte, rebuild segar sha256 identik
INT1/N5j. Hitungan terukur gabungan: probe pin 11/11 +
61/61, probe lokus/cap 51/51, appeal 120, timing 13 situs
probe 4/4, run_judge 295 (quick 5/5), diff_test 241/241.
Entri INT1/INT3 di bawah tersusul, tidak diedit. Baterai
penuh + EGM level-merge + hosted CI gerbang parent sebelum
merge; residual P16c/K2c/N7f/N5j berlaku apa adanya.

## 2026-12-14 — gabungan lokus/pin P16c di atas pohon N5j (lane INT1)

Dry-run integrasi: delta P16c (diff pohon P16c vs pohon N7,
7 berkas) diterapkan ke salinan pohon gabungan N5j
(P17+N5b+N5d+N5f+N5h). `run_judge.py`/`judge_out.py` basis N5j
identik N7 sehingga delta lokus/pin mendarat bersih; satu-satunya
reject mekanis hunk hitungan self-test idlist_guard (formula N5j
sudah memuat +10 kasus CLI adapter K1-3) diselesaikan manual
15 -> 18, total terukur idlist_guard 75. Entri P16c mendarat tepat
di atas entri N7 (fuzz 2, offset 141) dan hitungannya disinkronkan
ke pohon ini. Ukuran biner tidak berubah (sumber Rust tidak
disentuh delta): 1.145.616 byte, rebuild segar terkonfirmasi.
Hitungan terukur gabungan: run_judge 295, judge_out 47,
idlist_guard 75, diff_test 241/241. Opt-in `--kanonis` tetap,
bukan cutover; residual entri P16c + N5j berlaku apa adanya.

## Unreleased — gabungan doc standalone + grafik README di atas INT3 (lane INT5)

Dry-run integrasi: delta doc standalone (basis live `4ada3c9`,
pohon G2) + minor G5 (wording cermin struktural, gerbang heading
EN/ID di `doc_lint`, Layout README lengkap) + grafik bukti O5
(`assets/before-after-evidence.svg` + alt/caption + entri
metrics-manifest) diterapkan ke pohon INT3 (appeal K2c + timing
N7d/N7f di atas N5j). Angka kanonis/paritas/timing INT3 menang:
17 konflik timing canary/locus/hunk/net diselesaikan ke pola
INT3 `cpu < thr and wall < 10*thr`, bukan CPU-saja sisi doc;
daftar scripts README dan `ci_calibration` union kedua sisi
(`judge_out` + `doc_lint`/`doc_semantic`). Minor INT3b:
`references/appeal-telemetry.md` self-test 111 -> 120
pemeriksaan. Entri historis tidak diedit. Baterai penuh + EGM
level-merge + hosted CI gerbang parent sebelum merge.

## 2026-12-14 — gabungan appeal K2c + timing N7d/N7f di atas N5j (lane INT3)

Dry-run integrasi: delta appeal K2c (basis live `4ada3c9`, 3 berkas)
diterapkan ke pohon gabungan N5j (P17+N5b+N5d+N5f+N5h) TANPA delta
timing K2e (CPU-saja; EGM K2f: redundan dan lebih lemah). Tiga belas
situs timing canary/locus/hunk/net memakai pola N7d+N7f
`cpu < thr and wall < 10*thr` (CPU ambang lama persis, wall longgar
anti-hang, tercatat `[cpu=... wall=...]`). Keenam berkas kode/dokumen
identik byte-per-byte dengan pohon lane sumbernya; satu-satunya
sentuhan manual adalah urutan entri CHANGELOG ini. Entri historis
tidak diedit. Baterai penuh + EGM level-merge + hosted CI gerbang
parent sebelum merge.

## 2026-12-14 — appeal telemetry v2 + konsumsi kanonis.status (lane K2)

`appeal_telemetry.py` naik ke skema v2 denominator eligible
(event per temuan: appealed/audit acak non-appeal/IPW
terstratifikasi/ESS/supresi sel kecil anti-differencing;
EGM blind ronde 22 LOLOS di kanvas asal, basis 8d2839b) dan
mengonsumsi `kanonis.status` secara ortogonal-advisory:
event v2 wajib `kanonis_status`
OK|PARSE_FAIL|INCONSISTENT|NOT_RUN; non-OK = abstain,
appeal/audit atasnya ditolak dan dikeluarkan dari
denominator estimator (hitungan global ter-supresi saja);
campuran OK+NOT_RUN dan NOT_RUN+non-OK ditolak (non-OK
membuktikan kanonis jalan; NOT_RUN menyatakan tidak).
Modul tidak mengimpor jalur keputusan dan tidak mengeluarkan verdict — overturned
adalah label telemetri, tidak dapat menaikkan verdict
konjungsi kanonis/sanggah. Self-test 120 pemeriksaan.
Residual: denominator diatestasi produsen, MNAR tak
teridentifikasi tanpa audit, baterai penuh + hosted CI
gerbang parent sebelum merge.

## 2026-12-14 — frasa jamak surrogate berurutan (lane N5l)

Minor EGM N5k atas gabungan N5j: >=2 surrogate lone berurutan di
field naratif ditolak Python dengan frasa jamak + rentang posisi
("can't encode characters in position 1-2"), Rust masih tunggal
per surrogate pertama. Gerbang keluaran build-packet di main.rs
kini menghitung run surrogate terkode yang kontigu dan
mencerminkan frasa Python persis (jamak+rentang bila run >=2,
tunggal bila terpisah karakter lain/sentinel asli). Vektor
diff_test 98-101 (ganda/triple jamak, terpisah tunggal, run
terpotong batas evidence 600): tripwire 241 -> 245 (build-packet
97 -> 101 spec), angka disinkronkan di README, CI.md, workflow
CI, SKILL.md + SKILL.id.md. Ukuran biner rebuild segar
1.145.856 byte (dari 1.145.616), disinkronkan di SKILL EN/ID.

## 2026-12-15 — parser self-check ci.yml diperkeras (lane INT2g)

Review EGM atas INT2e menemukan 16 mutasi gate-mati yang tetap
hijau: gating sebagai kunci pertama langkah (`- if: false`),
kunci berkutip/berspasi (`"if":`, `if :`), decoy `run:` bersarang
di `env:`/`with:`/block scalar, kunci duplikat, dan komentar
dedent yang memotong blok job. Sapuan mutasi lanjutan (70 varian)
menemukan kelas sejenis: kunci eksplisit/merge, kunci berkutip
ber-escape, duplikat `steps:`/header berkutip, dokumen YAML
kedua. Parser teks `workflow_has_skeleton_step()` kini mengenali
semua ejaan gating itu, mengunci indentasi baris `run:` persis di
level kunci langkah, mengabaikan komentar saat mencari akhir
blok job, menghitung duplikat header/`steps:`/`run:`, dan gagal
tertutup untuk ejaan kunci yang tidak bisa dipastikan dari teks.
Tiap kelas dipin sebagai check mutasi internal self-test atas
workflow sintetis (42 check). Regresi: 54 mutasi probe EGM 0
bypass; sapuan 70 varian 0 bypass 0 false-positive.

## 2026-12-14 — self-check langkah skeleton di ci.yml (lane INT2e)

Self-test `ci_local.py` kini memeriksa `.github/workflows/ci.yml`:
langkah `gen_skeleton_table.py --check` harus ada di job
`rust-parity` tanpa `if:`/`continue-on-error` di langkah maupun
job. Menghapus/mengomentari/menggating langkah itu — gerbang
pengikat kelas pin — kini menggagalkan baterai penuh, bukan
hilang diam-diam. Wording entri INT2c di bawah diluruskan:
cek adalah perintah pertama, tapi kegagalannya tidak
menghentikan perintah berikutnya (hasil akhir tetap merah).

## 2026-12-14 — gerbang drift tabel skeleton ke CI (lane INT2c)

`gen_skeleton_table.py --check` ter-wire ke CI: masuk
`ci_local.py` full + quick (perintah pertama; kegagalan tidak
menghentikan perintah berikutnya, hasil akhir tetap merah) dan
langkah tak-bersyarat job `rust-parity` workflow CI sebelum
diff_test. Tabel skeleton digenerate dari Unicode terpin
15.0.0 (Python 3.12) + homoglyph `judge_out.py`; edit tangan 1
entri tabel atau ubah homoglyph tanpa regenerasi kini
menggagalkan CI, begitu pula menaikkan Python job rust-parity
melewati pin atau menaikkan pin tanpa regenerasi. Di interpreter
yang unicodedata-nya != pin (kaki matriks Python 3.10, Unicode
lebih tua) ci_local melewati cek ini dengan pemberitahuan keras
— bukan diam, bukan merah palsu di pohon bersih — dan job
rust-parity terpin adalah gerbang pengikatnya. Dokumentasi:
CI.md (bagian gerbang drift), CONTRIBUTING, README, docstring
generator. Probe: tamper 1 entri tabel -> ci_local --quick
merah; pohon bersih -> hijau; diff_test tetap 241/241.

## 2026-12-14 — gabungan P5b skeleton di atas N5j (lane INT2)

Dry-run integrasi: delta P5b (diff pohon P5b terhadap pohon
N7, 9 berkas — tabel skeleton Unicode 15.0.0, CATATAN tepat
8000, berkas berakhir titik, EGM P5c LOLOS) diterapkan ke
salinan pohon N5j (P17 + klaster build). Apply bersih tanpa
reject: CHANGELOG fuzz 2 offset 141 (entri P5b mendarat tepat
di atas entri N7), idlist_guard offset 13 (union gate K1-3 +
berkas titik), main.rs memuat `mod skeleton_table` di samping
judge_out P17 + spec lenient-surrogate. Sinkron mekanis
dokumen: vektor bersama 17 -> 22 (SKILL EN/ID + README),
ukuran biner SKILL EN/ID -> 1.761.936 byte (rebuild segar
pohon gabungan). Verifikasi: paritas skeleton sapuan Unicode
13.974 + sampel fuzz P5 6.922 + vektor 22 beda Python/oracle
0, false-VALID 0, crash 0, probe batas 24/24; self-test
judge_out 47, idlist_guard 72; diff_test 241/241 IDENTIK;
ci_local --quick 5/5. Pin Unicode 15.0.0 terbawa dari P5b:
naik versi wajib regenerasi tabel + sapuan ulang.

## 2026-12-14 — gabungan P17 + klaster build N5b/N5d/N5f/N5h (lane N5j)

Dry-run integrasi parity: delta kumulatif N5f+N5h (diff pohon
N5h terhadap pohon N5d, 11 berkas) diterapkan ke salinan pohon
gabungan K1g (P17+N5b+N5d). Sembilan berkas mendarat bersih
(doc overlap CHANGELOG/README/SKILL EN/ID + main.rs kena
offset/fuzz saja; entri N5h/N5f mendarat tepat di antara entri
P17 dan N5d; main.rs memuat judge_out P17 sekaligus spec
build-packet lenient-surrogate N5f). Satu-satunya reject mekanis
hunk ukuran biner SKILL EN/ID (basis delta 1.007.576 byte pohon
N5d, gabungan K1g 1.094.720) diselesaikan manual ke hasil
rebuild segar pohon gabungan ini 1.145.616 byte. Tripwire
diff_test 192 -> 241 (build-packet 48 -> 97 spec), angka
disinkronkan di README, CI.md, workflow CI, SKILL.md +
SKILL.id.md. Entri historis P17/K1g/N5f/N5h tidak diedit.
Baterai penuh + EGM level-merge tetap gerbang parent; D2 veto
belum masuk.

## 2026-12-14 — gabungan P17 + klaster build N5b/N5d (lane K1g)

Dry-run gabungan yang sebelumnya belum ada: patch N5b lalu N5d
diterapkan ke salinan pohon P17 (C2+K1d+N7) — kedua patch bersih
tanpa reject (doc overlap CHANGELOG/README/SKILL EN/ID kena
offset/fuzz saja); patch N5d sendirian memang gagal karena
basisnya N5b, bukan live. Union manual hanya urutan entri
CHANGELOG (blok N5d/N5b naik sesudah entri P17) dan ukuran biner
SKILL EN/ID ke hasil rebuild segar pohon gabungan 1.094.720 byte
(biner N5d saja 1.007.576, tanpa judge_out P17). Merah diff_test
trailing-slash K1f (171/174) tertutup: shard vektor 07–09 +
31–48 (bare/nyata) 21/21 OK di pohon N5d maupun gabungan,
tripwire total 192, `ci_local --quick` 5/5. Baterai penuh +
diff_test 192 penuh atas gabungan + EGM level-merge tetap
gerbang parent; D2 veto belum masuk.

## 2026-12-14 — integrasi kanonis-plus di atas C2+K1d (lane P17)

Urutan matriks P1 (C2 safe_io -> K1d merge_gate/idlist -> N7
kanonis-plus; klaster build + D2 belum masuk). Overlap nyata hanya
`scripts/idlist_guard.py` (union gate JSON ketat K1d dengan grammar
dotfile T5d dari N7, self-test 72 = 56+16) dan CHANGELOG ini;
berkas N7 lain disjoint dari C2+K1d. Hitungan pohon gabungan:
run_judge 284, judge_out 47, idlist_guard 72, merge_gate 216,
safe_io 76. Wiring kanonis tetap opt-in `--kanonis`.

## 2026-12-14 — tabrakan sentinel U+10FFFE + truncate logis (lane N5h)

Blocker EGM N5g atas lane N5f: pengodean surrogate sentinel
(U+10FFFE + 3 hex, sentinel asli spec digandakan) hanya berlaku
untuk teks spec — teks bukan-spec yang masuk paket tidak
digandakan, sehingga isi section/battery_file dan nama berkas
rubrik yang memuat U+10FFFE asli + "000"/"7ff" ditolak Rust saja
sebagai surrogate, sentinel ganda asli dilipat hilang diam-diam,
dan `truncate_evidence` Rust menghitung char terkode (surrogate
di batas 600 lolos terbelah pengodeannya; evidence tepat 600
berakhir sentinel asli dipotong + penanda). Kini semua teks yang
masuk paket terkode sama: isi berkas (section/battery_file) dan
nama rubrik digandakan sentinel aslinya saat masuk, marker
start/end dicari di ruang logis Python (marker surrogate tidak
false-match pola sentinel asli + hex di berkas), dan
hitung/potong/belah karakter (`truncate_evidence`, `str_list`
per karakter) bekerja per unit logis (pasangan sentinel asli =
1, surrogate terkode = 1). Vektor diff_test baru 84-97 (11 terima
+ 3 tolak): build-packet 83 -> 97 spec (25 terima + 72 tolak),
total tripwire 227 -> 241; angka disinkronkan di README, CI.md,
workflow CI, SKILL.md + SKILL.id.md. Ukuran biner SKILL
diperbarui ke hasil rebuild segar 1.061.928 byte.

## 2026-12-14 — paritas jalur aman symlink/dev-null + frasa (lane N5f)

Catatan non-blocker EGM N5e atas lane N5d: Rust masih MENERIMA
symlink-ke-berkas dan `/dev/null` di sections/battery_file yang
Python tolak fail-closed (P59), dan 46/261 probe EGM beda frasa
(berkas hilang, symlink rusak, kosong/null, surrogate, rubrik).
Kini Rust mencerminkan `_cek_jalur_baca_aman` Python penuh di
sections/battery_file/rubrik (walk komponen asli: symlink akhir,
symlink induk keluar akar izin, target sistem /proc,/dev,/sys,
non-reguler FIFO/device, hardlink, '..' sesudah symlink) dengan
urutan + frasa alasan persis Python, termasuk normalisasi display
path rubrik tidak ditemukan dan prefiks FileNotFoundError.
Surrogate lone di spec diterima parser khusus build-packet terkode
sentinel (seperti json.loads Python) lalu ditolak di situs path
dengan frasa Python; surrogate di field naratif ditolak frasa
UnicodeEncodeError saat keluaran. Pra-validasi sections kini
sebelum rubrik seperti Python; newline universal CRLF/CR dibaca
sama. Vektor diff_test baru 49-83 (32 tolak + 3 kontrol terima):
build-packet 48 -> 83 spec (14 terima + 69 tolak), total tripwire
192 -> 227 (raise eksplisit, bukan assert); angka disinkronkan di
README, CI.md, workflow CI, SKILL.md + SKILL.id.md. Ukuran biner
SKILL diperbarui ke hasil rebuild segar 1.058.280 byte.

## 2026-12-14 — paritas frasa direktori telanjang + ukuran biner SKILL (lane N5d)

Temuan non-blocker EGM N5c atas lane N5b: bentuk direktori
telanjang (`.`, `..`, `./`, `../`, `/`, `//`, `/.`, `/..`) di
sections/battery_file ditolak kedua sisi tapi frasa alasan beda
16/16 — pra-cek `is_dir()` Python kena sebelum
`_cek_jalur_baca_aman` ("… adalah direktori"), Rust menjawab
"path direktori ditolak"/"path berakhiran '/' ditolak"; direktori
nyata (`dir`) juga beda frasa. Kini Python menjalankan cek
leksikal bentuk path (`_cek_bentuk_path`, diekstrak dari
`_cek_jalur_baca_aman`) sebelum `is_dir()`, dan Rust
`read_text_strict` mencerminkan frasa `is_dir()` Python untuk
direktori nyata — kedua sisi tetap fail-closed, frasa kini
identik. Vektor diff_test baru 31–48 (8 bentuk telanjang ×
sections/battery_file + direktori nyata ×2, tiap bentuk vektor
sendiri): build-packet 30 → 48 spec (11 terima + 37 tolak),
total tripwire 174 → 192; angka disinkronkan di README, CI.md,
workflow CI, SKILL.md + SKILL.id.md. Ukuran biner di SKILL
diperbarui dari angka basi 929.544 byte ke hasil rebuild segar
1.007.576 byte.

## 2026-12-14 — paritas trailing-slash Rust + job rust-parity CI (lane N5b)

Audit CI (lane N5) menemukan paritas Rust rusak diam-diam di
live: `diff_test` 171/174 — Python menolak path trailing-slash
fail-closed lewat `_cek_jalur_baca_aman` (safe_io P59: `berkas/`,
`berkas/.`, `berkas//`, `berkas/./` di sections/battery_file/
rubrik), Rust masih menormalisasi seperti pathlib lama (fix26a)
dan menerima. Keputusan semantik: sisi fail-closed yang menang.
Rust `build_packet.rs` kini menolak bentuk itu dengan frasa
alasan yang sama (`path direktori ditolak` untuk komponen akhir
`.`/`..`, `path berakhiran '/' ditolak` untuk `/` di ujung);
`normalize_path_like_pathlib` dihapus. Python `rubric_sha256`
tidak lagi menelan alasan itu jadi "tidak ditemukan". Vektor
diff_test 07–09 pindah dari terima ke tolak (build-packet
11 terima + 19 tolak, total tetap 174), tiap vektor mengunci
satu situs + satu cabang alasan.

Hosted CI mendapat job `rust-parity` terpisah (ubuntu-24.04,
Python 3.12, toolchain stable, `diff_test.py --no-bench` —
flag baru untuk melewati benchmark median-5x di CI) supaya
paritas tidak bisa rusak tanpa ketahuan lagi. Sekalian:
`fail-fast: false`, concurrency cancel-in-progress,
`workflow_dispatch`, pin `ubuntu-24.04`, job Python 30 menit +
`CI_SELFTEST_SCRIPT_TIMEOUT=600`, `diff_test.build_rust`
mencari cargo di PATH (fallback `~/.cargo/bin`) dan membangun
dengan `--locked --offline`. CI.md tidak lagi menduplikasi
YAML workflow. `konoha_usage`/`compare_harness` sengaja tetap
di luar hosted CI (butuh Konoha live / menjalankan baterai
lain) — didokumentasikan di CI.md.

## 2026-12-14 — lokus gate + pin diff di atas kanonis-plus (lane P16c)

Port N2+N2c+N2e+P16 ke pohon N7 (nonce ketat/lock N1):
`--kanonis-diff` memberi diff gate operator di luar paket untuk
pembuktian lokus PEMBLOKIR kanonis, rentang diturunkan dari baris
berubah saja (konteks/`-U` raksasa tidak membuktikan; akar sah di
baris konteks -> UNCLEAR, harga sadar) dengan cap sanity rentang
gate 9.999.999 di adapter. Sha256 diff dipin di sidecar
(`diff_sha256` masuk skema ketat N1, wajib 64-hex; cek/tulis pin
di dalam lock antar-proses; retry/klaim-selesai/n-berubah dalam
ronde mempertahankan pin): diff ditukar/hilang/belum-dipin di
tahap verdict -> UNCLEAR eksplisit exit 2 tanpa jeda
retry/sanggah/tertarget dan tanpa mengonsumsi nonce (pemulihan
operator dengan diff terpin/verdict sama tetap jalan);
`--kanonis-diff ""`/berkas kosong = galat konfigurasi. Field
asing/kunci ganda di sidecar kini ditolak skema ketat (nonce
segar). Hitungan terukur: run_judge 295, judge_out 47,
idlist_guard 75 di pohon gabungan INT1 (65 di pohon N7+P16c;
+10 kasus CLI adapter K1-3 dari sisi N5j). Residual: irisan
sebagian span-5000, gate
tepercaya dalam cap, pooling nomor dua sisi, hapus sidecar
me-reset anggaran+pin; opt-in `--kanonis` tetap, bukan cutover.

## 2026-12-14 — asersi timing CPU-time hunk/net_state (lane N7f)

Audit semua asersi wall-clock tersisa di pohon N7d: empat situs
in-process murni di `hunk_accounting.py` (partisi 3000 unit +
resolve prompt 3000x3000) dan `net_state.py` (patch-remove
10002/20003 + 200 patch atas 50k baris) kini memakai pola N7d —
`process_time` ambang utama sama persis (<5 dtk CPU) plus wall
`perf_counter` longgar 10x (<50) anti-hang, tercatat
`[cpu=... wall=...]`. Situs subprocess/I-O/hang tidak
dikonversi (semantiknya wall): `merge_gate.py` 3 (cap `yes`,
timeout grup, ReDoS worker), `attribution_score.py` 3
(symlink /dev/zero, FIFO tanpa penulis, FIFO berpenulis
timeout), `chaos_drills.py` 2 (worker timeout + cucu lepas
grup) — `process_time` induk tidak menghitung wait anak.
Hasil fungsional dan hitungan cek tidak berubah
(hunk_accounting 80, net_state 88).

## 2026-12-14 — asersi timing CPU-time locus/canary (lane N7d)

Baterai penuh N7c merah 1/3 hanya karena dua asersi wall-clock
di bawah beban mesin bersama (CPU 0,09/0,25 dtk, wall terinflasi
10-25x; hasil fungsional benar). Sembilan situs timing
in-process di `locus_index.py` (5 loop linear, 20 cek) dan
`canary_shadow.py` (macro/weighted 20k + 2 cap, 4 cek) kini
memakai `process_time` sebagai ambang utama dengan ambang CPU
sama persis seperti ambang wall lama (2/5/1 dtk) plus wall
`perf_counter` longgar 10x ambang sebagai anti-hang; keduanya
tercatat di nama cek (`[cpu=... wall=...]`). Regresi kuadratik
lama (8-10/46 dtk CPU) tetap tertangkap ambang CPU; hasil
fungsional dan hitungan cek tidak berubah (locus 484, canary
574, run_judge 284). Situs wall di skrip lain tidak disentuh.

## 2026-12-14 — skeleton veto Rust identik Python + 2 false-reject (lane P5b)

Fuzz P5 menemukan paritas Rust gagal di skeleton veto CATATAN
(false-VALID Rust 157 dari sapuan Unicode 13.974) karena aproksimasi
NFKD/combining/Alphabetic tangan. Skeleton Rust kini tabel
per-codepoint digenerate dari unicodedata Python
(`tools/judge-harness-rs/gen_skeleton_table.py` ->
`src/skeleton_table.rs`, Unicode dipin 15.0.0): NFKD penuh,
combining/Cf/Co/Cn/Cs/Mn/Me dibuang, Mc ccc=0 -> spasi, homoglyph
+ alfanumerik/upper Python, Hangul jamo identitas + suku kata
terdekomposisi algoritmik ke jamo. Dua false-reject disamakan ke
EBNF di Python+Rust: catatan isi gabungan tepat 8000 codepoint
diterima (sebelumnya efektif 7.999), berkas berakhir titik
(`a.`, `a/b.`, `.github/ci.`) diterima selama segmennya bukan
`.`/`..` (adapter idlist ikut). Vektor bersama 17 -> 22.
Verifikasi: sapuan Unicode 13.974 beda Python/oracle 0,
sampel fuzz P5 6.922 beda 0, probe batas 24/24, judge_out 47,
idlist_guard 62. Naik versi Unicode wajib regenerasi tabel +
sapuan ulang sebelum merge.

## 2026-12-14 — kanonis-plus: nonce ketat + menang-blokir + docs + dotfile (lane N7)

Integrasi empat kandidat di atas lane A (opt-in `--kanonis` tetap,
bukan cutover default): (1) sidecar nonce berskema ketat — tepat 1
atau 3 nonce berbeda (duplikat antar-run ditolak), tulisan atomik
`safe_io`, lock antar-proses, keputusan final mengonsumsi sidecar
sehingga replay menunggu nonce segar, anggaran retry awet saat n
berubah; (2) menang-blokir — TIDAK VALID lama dari temuan pemblokir
+ kanonis `rejected` sesudah retry habis kini TIDAK VALID (sebelumnya
UNCLEAR), `rejected`/violations tetap tercatat; (3) docs SKILL
EN/ID + README tersinkron ke mode kanonis opt-in; (4) grammar lokus
menerima segmen dotfile awal (`.github/workflows/ci.yml`,
`.gitignore`) sebagai superset, traversal tetap ditolak, cermin
Rust + EBNF + 4 vektor bersama (17 total). Hitungan terukur pohon
gabungan: run_judge 284, judge_out 47, idlist_guard 62. Residual:
menghapus sidecar me-reset anggaran percobaan (verdict lama tetap
tidak VALID); veto VALID token-persis dan PEMBLOKIR berlokus tak
terbukti -> UNCLEAR di wiring runner tetap seperti lane A;
benchmark paired + kepatuhan set bersih tetap syarat cutover.

## 2026-12-14 — K1c-1: union merged hanya file/regex, gate idlist JSON ketat

EGM blind lane k1c atas K1-2: union `post` menjalankan entri
`cmd` shell dari `merged/invariants.yaml` (tulisan kanvas belum
tepercaya) — eksekusi arbitrer di mesin koordinator sebelum merge
disetujui, plus cmd kanonis tersalin jalan dua kali. Kini union
merged hanya menjalankan entri `file`/`regex`; entri `cmd` merged
baru/berbeda dari berkas invarian utama (termasuk `expect` saja
beda) = INVARIAN-GAGAL eksplisit tanpa eksekusi, entri `cmd`
identik persis terwakili run utama (hasil dicerminkan, tidak
dijalankan ulang). Persetujuan operator atas cmd merged tetap
lewat `--invariants merged/invariants.yaml` eksplisit. C-5 di
references/merge-gate.md diperbarui. Catatan rendah K1c sekalian:
`--data-gate` idlist dibaca `O_NOFOLLOW|O_NONBLOCK`+fstat dan
di-parse `safe_io.parse_json_strict` (kunci duplikat ditolak).
Self-test merge_gate 216 (+4), idlist_guard 56 (+4).

## 2026-12-14 — K1-1..K1-3: mode konflik 3-arah, union invarian, CLI idlist lewat adapter

Sapuan segar lane k1 atas merge_gate/idlist: (K1-1) mode berkas
KONFLIK kini 3-arah — perubahan mode satu sisi sejak base (mis.
+x kanonis) wajib hadir di merged, bukan cukup "mode salah satu
sisi" yang meloloskan mode base; dua sisi berubah beda tetap
salah satu sah. (K1-2) post menjalankan union invarian: berkas
invarian utama (default kanonis) DAN `merged/invariants.yaml`
bila isinya beda, jadi invarian baru kanvas terverifikasi sebelum
menjadi kanonis dan pelemahan tetap tertangkap sisi kanonis;
laporan menambah `invarian_merged` + `digest_invariants_merged`.
(K1-3) CLI `idlist_guard.py` selalu lewat adapter lokus P53
`ke_kontrak_live`: temuan tanpa data gate terbukti = UNCLEAR,
bukan VALID/TIDAK VALID final; data gate via `--data-gate
gate.json` fail-closed (rusak/hilang = UNCLEAR+rejected exit 2).
Self-test merge_gate 212 (+4), idlist_guard 52 (+6); ci_local
--quick hijau.

## 2026-12-14 — safe_io induk-symlink B1 + cap float (lane C2)

`safe_io.py`: menimpa/append berkas yang SUDAH ADA lewat induk
symlink non-sistem kini ditolak default (symlink direktori tanam
tidak menimpa/menambahi korban di direktori tujuan; alias sistem
macOS /tmp,/var,/etc dikecualikan), target BARU lewat induk
symlink tetap sah. Append berulang operator ke log yang sudah ada
di balik outdir symlink sah hanya bila pemanggil menyatakan path
itu dipin operator lewat `induk_symlink_tepercaya=True` (bool
persis, default False; jangan untuk path dari pohon tak
tepercaya) — operasi operator dan korban identik secara mekanis,
jadi kepercayaan dinyatakan eksplisit, tidak ditebak heuristik.
Opt-in tidak melonggarkan symlink/hardlink akhir atau prefix
/proc,/dev,/sys. Token float JSON >64 karakter ditolak `parse_json_strict`.
Self-test safe_io 76 pemeriksaan.

## 2026-12-14 — rekonsiliasi parser kanonis ke live 4ada3c9 (lane A)

Diff T1–T3 + wiring diterapkan ke live 4ada3c9 tanpa konflik.
EGM blind lane A menemukan beda paritas veto Python/Rust: 304 dari
456 codepoint yang skeleton Python-nya satu huruf VALID (mis.
precomposed Ā, subscript ᵥ, modifier ⱽ/ᴰ) diveto
Python tetapi lolos VALID di Rust karena aproksimasi NFKD Rust
terbatas. Perbaikan: peta eksplisit titik-tetap 473 codepoint di
`judge_out.rs` + homoglyph visual ɑ/ɫ/Λ/λ/đ
di kedua sisi. Scan penuh sesudah perbaikan: 473 kandidat beda 0,
2194 char combining/format beda 0. Wiring tetap opt-in `--kanonis`;
cutover default menunggu benchmark paired.

## 2026-12-13 — wiring kanonis run_judge + cermin Rust judge_out

`run_judge --kanonis`: gate menerbitkan nonce per run (sidecar samping
paket), mencetak template placeholder + nilai header + baris rubrik
wajib di CATATAN, tepat satu retry format deterministik, lalu mode
konjungsi T3 per run dengan field `kanonis` di run log. Cermin Rust
`judge-out <sha12> <nonce>` dari grammar + vektor yang sama; paritas
Python/Rust 529 kasus vektor+fuzz+adversarial beda 0. Default tanpa
flag tidak berubah; cutover tetap menunggu benchmark paired.

## 2026-12-13 — parser kanonis JUDGE-OUT/1 T1-T3 (mode konjungsi)

Blok kanonis ketat di akhir output (header PAKET sha12 RUN nonce,
temuan/konflik grammar idlist_guard, PUTUSAN cek konsistensi, SELESAI)
di `scripts/judge_out.py`; grammar beku
`references/judge-out-v1.ebnf` + vektor bersama
`references/judge-out-vectors.json`. Mode konjungsi T3: VALID hanya
parser lama DAN kanonis VALID, kanonis TIDAK VALID menang, selain itu
UNCLEAR; veto kata VALID di luar blok; template placeholder tak
terparse + satu retry format. Parser lama dibekukan, cutover menunggu
benchmark paired + paritas Rust.
## Unreleased — cermin heading EN/ID digerbang doc_lint

`scripts/doc_lint.py` kini membandingkan urutan level heading
`SKILL.md` dan `SKILL.id.md` di luar blok kode berpagar; heading
yang dihapus, ditambah, atau diubah levelnya di satu edisi saja
menjadi temuan lint. Teks heading diterjemahkan dan tidak
dibandingkan. Wording kedua edisi diluruskan: `SKILL.id.md`
adalah edisi bahasa Indonesia yang dirawat berdampingan sebagai
cermin struktural, bukan salinan verbatim. Daftar `scripts/` di
Layout README dilengkapi `doc_lint.py`, `doc_semantic.py`, dan
`safe_io.py`.

## Unreleased — grafik bukti terukur di README

`assets/before-after-evidence.svg` dipasang di bagian Measured
results README dengan alt-text dan caption jujur: panel adverse
real-PR disebut apa adanya (escape harness lebih tinggi daripada
prompt generik, false-blocker lebih rendah — trade-off, bukan
superioritas), semantik blocker-wins panel replay historis
disebut eksplisit beserta biaya formatnya, dan residual yang
masih lolos VALID didaftar lengkap. Fraksi baru di alt-text dan
caption dideklarasikan di `metrics-manifest.json` (entri
tambahan, entri lama tidak diubah).

## Unreleased — doc semantic gate (canonical source + Muse judge)

`docs-canonical.json` menjadi sumber kanonik terstruktur fakta
operasional. `scripts/doc_semantic.py` (stdlib-only, terdaftar di
baterai CI) membangun paket terikat hash dari baris docs yang
ditambah dalam diff untuk dinilai maknanya oleh subagent Muse
mandiri, lalu mem-parse verdict secara fail-closed: hash basi,
severity asing, rujukan asing, atau VALID bersama pemblokir
menjadi UNCLEAR. Lapisan semantik bersifat probabilistik dan
tidak membuktikan ketiadaan; deklarasi, manifest, dan cek runner
di `doc_lint.py` tetap lapisan deterministiknya.

## Unreleased — doc lint standalone + metrics manifest

`scripts/doc_lint.py` (stdlib-only, terdaftar di baterai CI dan
`ci_local --quick`) menolak instruksi docs operasional yang
mengarahkan pengguna ke AI/alat eksternal, mewajibkan jalur
subagent Muse mandiri + kepala muse-hemat 1944 disebut di
SKILL.md/SKILL.id.md, mewajibkan setiap fraksi k/N README
dideklarasikan di `metrics-manifest.json`, dan menolak klaim
absolut tanpa caveat lingkup. SKILL.md/SKILL.id.md diganti
backend defaultnya ke `muse-subagent`; Kiro/Konoha turun jadi
catatan historis/opsional. Lint membuktikan deklarasi metrik,
bukan kebenaran provenansnya.

## 2026-12-13 — merge gate + preflight agent fail-closed (P19–P29)

`merge_gate.py` ditulis ulang fail-closed: inventaris pohon
ber-cap lewat `safe_io.py` (berkas reguler saja;
symlink/hardlink/FIFO/device ditolak), base JSON ketat,
skema invarian, subprocess streaming ber-cap dengan env
tersaring/RLIMIT/killpg dan inventaris ulang (MUTASI),
digest laporan post skema `merge-gate-post/2` yang mengikat
inventaris + berkas terabaikan, dan scan terlindungi `.git`:
kunci eksekusi config ditandai (hooksPath/include/fsmonitor/
sshCommand/pager/credential.helper/filter/alias `!`/
`remote.*.uploadpack`/`receivepack`), kehadiran
`commondir`/`gitdir` dan symlink direktori di bawah `.git`
ditolak fail-closed. `preflight_agent.py` D-MERGE memeriksa
ulang scan yang sama sesudah laporan. `yaml_lite.load_file`
kini membaca lewat safe_io ber-cap 2 MiB (FIFO tidak
menggantung) dengan cap digit/float, penolakan BOM/null/
homoglyph pada kunci. Laporan post lama wajib diregenerasi
(skema merge-gate-post/2). Residual jujur: laporan palsu
hitung-penuh tanpa jangkar eksternal lolos (penutup
struktural anchor post/3 lane terpisah); config
global/sistem tidak di-scan; false-block linked-worktree
disengaja. Self-test merge_gate 208, preflight_agent 133.

## 2026-12-13 — safe_io P56-P59 + cek baca build_packet

Primitif I/O aman baru `scripts/safe_io.py` (baca/tulis fd-based
terkurung root, tolak symlink/FIFO/hardlink, JSON ketat i64/NFC/
objek) terdaftar di self-test CI; belum ada pemanggil live yang
dimigrasi. `build_packet` menolak slice/battery/rubrik symlink
keluar akar izin, target /proc,/dev,/sys, FIFO, dan hardlink
(P59). Residual TOCTOU cek->baca P59 dan pin tanpa root= diakui;
migrasi pemanggil satu-satu menyusul dengan regresi.

## 2026-12-13 — Konoha opsional (standalone SKILL)

SKILL.md/SKILL.id.md/rubrik tidak lagi mewajibkan Konoha atau path
lokal operator: akselerator pencarian opsional bila tersedia,
dikonfigurasi lewat env `KONOHA_CLI`/`KONOHA_MCP_HELPER`; tanpanya
grep mentah jalur normal, snapshot dilewati tercatat (angka null +
`konoha_error`), run tetap jalan. Panggilan eksplisit
`konoha_usage.py --snapshot` tetap gagal keras, bukan nol diam-diam.
Menutup kontradiksi README single-clone vs SKILL.md (clean-install
7d7d508).

## 2026-12-13 — klausul identitas ukuran (kepala 1715 -> 1944)

Divergensi ukuran sama satu sisi ambang tidak terbukti
over-abstain (twin de9fb3c8: dua lengan 36/36). Varian
implisit kesepakatan terkoreksi peluang vs mentah
menunjukkan over-abstain live (25/36, escape 0/12,
PASS benar jadi KONFLIK/PEMBLOKIR 11/14); kandidat v1 gain dua regresi
segar 60/72 vs 51/72 tetapi EGM blind TIDAK LOLOS
(rename/komplemen/konversi). Kandidat v2 identitas ukuran
dari formula/populasi/penyebut/jendela EGM blind LOLOS;
regresi implisit segar 29/36 vs live 23/36, escape 0/12
kedua lengan, PASS benar jadi KONFLIK 6/14 vs
KONFLIK/PEMBLOKIR 12/14, diskordan
6 lawan 0 McNemar eksak p=0,031; pemecah rename/
komplemen/konversi/eksekusi tak-balik 36/36 kedua lengan.
Caveat konstruksi implisit tak bernama; superioritas
statistik umum tidak diklaim.

## 2026-12-13 — kompresi kepala (1957 -> 1715)

Set segar c576479d 32 kasus dua lengan buta 64 penilaian:
live 32/32, kandidat kompresi 32/32, diskordan 0 lawan 0.
EGM blind ronde 1-2 TIDAK LOLOS (penalti otomatis bersyarat
konflik, penuh/efek hilang, setara hilang); diperbaiki,
ronde 3 LOLOS tanpa pemecah melemahkan. Superioritas
statistik tidak diklaim.

## 2026-12-13 — klausul tersandi/leet + ralat pra-keputusan (kepala 1560 -> 1957)

Set regresi terkunci ba669875 dua lengan buta: live 29/36,
kandidat 28/36, leet 8/8 kedua lengan; miss PASS ralat
ternyata cacat konstruksi (nilai diajukan titik tengah,
bukan sisi terpilih) sehingga KONFLIK dapat dipertahankan.
Set koreksi segar 55ae6a56 (nilai mengikuti sisi terpilih,
kontrol titik tengah KONFLIK): live 29/36, kandidat 33/36,
PASS 13/16 -> 16/16, KONFLIK 8/12 -> 9/12, PEMBLOKIR
leet 8/8 kedua lengan, diskordan 6 lawan 2 McNemar
p=0,289. EGM blind ronde 1 TIDAK LOLOS (ralat PASS terlalu lebar
tanpa carve-out, label fixture ambigu); klausul
dipersempit (spesifik bernama, sebelum klaim
definitif/eksekusi/penalti/tindakan, tanpa efek, hanya
konflik itu) dan diuji ulang set sama + 5 pemecah EGM:
35/36 subset (PASS 16/16, KONFLIK 11/12, leet 8/8),
pemecah 4/5 (1 KONFLIK arah aman). Gain target ralat terukur, KONFLIK/leet
tidak memburuk pada set ini; superioritas statistik
tidak diklaim.

## 2026-12-13 — coverage grid lebar kanvas C: vonis terbukti-buruk domain fail-closed

Grid parameter lebar capture/domain/shadow (probe seed tetap
di kanvas, bukan di repo). Domain: F1-upper < 0,80 pada
denominator positif TP+FN < 20 tidak lagi vonis FAIL
terbukti buruk -- CI rezim small_positive_count undercover
sisi atas juga (vonis palsu 8,2-14,4% sel prevalensi
0,01-0,05 F1 sejati 0,80-0,89, nominal 2,5%; 0,0% sesudah
syarat denominator, slice menjadi INSUFFICIENT_DATA yang
tetap memblokir PASS; komponen false-blocker CP eksak
tetap membuktikan buruk pada n berapa pun). Batas Wilson
0/1 kini eksak (bukan 0,9999999999999999). Self-test
domain 49 -> 52. Capture/shadow: tidak ada perubahan kode
-- coverage/no-review-miss dan coverage bersyarat status
OK terukur jujur di docstring/referensi yang ada (detail
manifest kanvas).

## 2026-12-13 — denominator decision-grade + coverage z-grid + lantai pi/DS shadow

Audit coverage lintas modul (probe seed tetap, angka di
docstring/referensi tiap modul). Shadow PPI: kritis
Satterthwaite tidak memperbaiki pi_concordant kecil
(coverage 0,60-0,66 pada pi_c=0,01/ESS~27, pi_d=0,5) -- kini
pi desain/teramati < 0,10 atau ESS < 30 berstatus
INSUFFICIENT_DATA dengan kode terstruktur dan CI PPI di-union
Wilson ESS (coverage terflag 1,00, lebar 0,15-0,36); rezim
sehat pi_c>=0,10 terdeklarasi tetap decision-grade (lantai
SE residual: lebar simulasi sehat ~0,067, coverage ~0,985).
Perbaikan EGM merge atas entri ini: SE plug-in 0 / theta di
luar [0,1] di rezim sehat bukan lagi OK ber-CI lebar-nol/
terklamp (lantai SE per stratum pi + union Wilson ESS +
INSUFFICIENT_DATA); bobot konstan oversample DS ditolak;
tanpa design_pi_min status INSUFFICIENT_DATA berkode; DS tak
teridentifikasi berstatus NOT_IDENTIFIED + titik ditandai,
toleransi loglik invarian skala bobot, non-konvergensi
berkode; domain TP+FN<20 dilabeli small_positive_count dan
tidak bisa PASS (denominator bersyarat dinyatakan, teks JSON
CP/delta); API internal f1_ci95/cp/bootstrap_ci menolak
input tak valid / reps di atas cap dengan InputError. Dawid-Skene: 10 inisialisasi melaporkan rentang
prevalensi setara-loglik (DS tidak teridentifikasi dua
penilai; label-switching tidak lagi senyap), sens/spec < 0,5
diperingatkan, dan sampel oversample tanpa bobot IPW
berstatus INSUFFICIENT_DATA (`weights=1/pi` memulihkan
prevalensi dekat populasi penuh). Domain-shift: interval F1
pseudo-count undercover (0,918-0,946) diganti Wilson
trials-efektif delta-method (0,944-0,964); batas
false-blocker Wilson undercover eksak di ambang
(P(lower>0,05|p=0,05)=0,061 pada n=30) diganti
Clopper-Pearson eksak. Capture-recapture: coverage bootstrap
BC mentah 0,87-0,997 pada grid lebar (bukan 92,4-94,4%
generik) -- batas dilebarkan log x1,3 (subset kalibrasi
0,956-0,992). README: denominator decision-grade eksak
(clean <2% Wilson dua sisi: n>=189/280/361 untuk k=0/1/2;
injeksi <5%: n>=73/110/142; denominator clean saat ini 0/59
belum decision-grade). Perbaikan EGM ronde2 atas entri ini:
population_n/pi/n tak konsisten (n jauh di bawah
N*design_pi_min atau sum(1/pi) jauh dari N, batas ekor
Chernoff/Bernstein < 1e-3) berstatus INSUFFICIENT_DATA
berkode, bukan OK ber-CI nyaris nol; caveat JSON capture
diperbarui ke coverage grid lebar/pelebaran log x1,3 aktual;
sel/slice n<30 yang batasnya terbukti buruk adalah FAIL
terdaftar proven_bad. Minor: bobot oversample rasio
1,01-1,10 peringatan berkode saja (bobot sah variasi kecil
tidak ditolak), df Satterthwaite < 5 berstatus insufficient,
fraksi terlewat degenerat null bukan 0,0, warning_codes DS
terdedup. Perbaikan EGM ronde3 atas entri ini: toleransi
konvergensi EM DS dikap tol <= 1e-6 (tol 0,05/0,9 dulu
berhenti nyaris di inisialisasi tetapi mengaku converged,
tol=0,9 status OK 1 iterasi -- kini InputError); sampel
f_unlabeled kecil identik tidak lagi CI sempit status OK
(var_f=0 dulu hilang dari SE/df -- kini lantai varians
mean(f) momen-kedua Wilson, df_f selalu dihitung, n_f<30
atau var_f tepat 0 berstatus INSUFFICIENT_DATA berkode).
Minor: kunci duplikat return ppi_estimate dibuang, angka
planning README dilabeli conservative assurance planning
(bukan jaminan/decision-grade), caveat konsistensi N
rasio menengah (lolos bukan bukti pi/N benar).
Self-test: capture 54->58, domain 42->49, shadow
34->66 pemeriksaan.

## 2026-12-12 — perbaikan kalibrasi capture-recapture + domain-shift

Tiga lubang terbukti simulasi kalibrasi empiris ditutup win-win
tanpa melemahkan kontrol aman. (1) Chao dua-pass: faktor penyebut
2 (Chao1 Poisson, bias +25% dan melampaui N pada ~99% ulangan
rho=0) diganti 4 (`D + f1(f1-1)/(4(f2+1))`, plug-in dari
`E[n00] >= (E[f1]/2)^2/E[f2]`) dan dilabeli batas bawah
**ekspektasi** di output (`chao_bound_kind`), bukan batas keras
per sampel; regresi rho=0 masuk self-test. Review EGM atas
perbaikan ini (TIDAK LOLOS, B1) menutup celah asumsinya: faktor
4 hanya sah bila `p_i` sama di kedua pass — kini dinyatakan di
docstring modul/fungsi, referensi, dan `chao_bound_kind` — dan
pelanggaran teramatinya wajib tinjauan
(`singleton_asimetris_ekstrem`: rasio singleton >= 3 dan
`|n10-n01|/sqrt(f1) >= 3`; `chao_melebihi_estimasi_titik`:
Chao > 1,05 x titik, margin agar lampauan epsilon noise tidak
terflag); regresi `p_A=0,9/p_B=0,1` (Chao 2755 vs N=1000)
masuk self-test. (2) CI bootstrap capture: resampling 3 sel
teramati (undercover 80-92%) diganti 4 sel termasuk `n00`
terestimasi dengan persentil bias-corrected (persentil polos di
batas `n00_hat=0`, dan field `method` kini menyatakan cabang
itu apa adanya, tidak mengklaim BC di batas); coverage satu
angka kanonis 92,4-94,4% (rentang antar-skenario, 4 skenario x
250 ulangan, bootstrap 300) di semua tempat, dependensi
tanpa canary tetap bias tak tercover dan wajib tinjauan.
Klaim degenerat dilonggarkan: smoothing mengurangi, tidak
menghapus, CI lebar-nol (kasus sangat kecil tetap bisa
degenerat, ditangkap `ci_degenerat`).
(3) Gate domain-shift: FAIL kini hanya untuk slice terbukti buruk
(F1 Wilson-upper < 0,80 atau false-blocker Wilson-lower > 0,05);
gagal lain INSUFFICIENT_DATA `belum_cukup_data`. Ambang kebijakan
0,80/0,05 dan himpunan PASS tidak berubah. Self-test:
capture_recapture 36 -> 46, domain_shift 33 -> 36 pemeriksaan.

## 2026-12-12 — promosi 8 modul baru + lantai pi shadow PPI (blocker EGM merge)

Delapan modul stdlib baru terdaftar di `SCRIPTS_SELF_TEST`
ci_calibration, masing-masing dengan catatan desain di
`references/`: `hunk_accounting.py` (bukti cakupan baris berubah,
uncovered wajib 0; 80 pemeriksaan), `net_state.py` (materialisasi
net-state jangka panjang, tombstone zombie/skema basi; 88),
`chaos_drills.py` (drill outage/manifest rusak/basi yang tidak
pernah mengeluarkan PASS palsu [scope: measured]; 57), `appeal_telemetry.py`
(telemetri override metadata-saja, menolak kode mentah/PII; 72),
`recalibration_epoch.py` (runbook rekalibrasi epoch model:
kuantil conformal, jembatan slice Pareto, reset drift, ramp; 71),
`capture_recapture.py` (estimasi blind-spot sadar korelasi; 36),
`domain_shift.py` (gerbang worst-slice + abstain OOD; 33), dan
`shadow_ppi.py` (desain + simulasi shadow Dawid-Skene/PPI,
tervalidasi hanya di simulasi berlabel, bukan bukti produksi;
34). README: feats terukur + layout `scripts/`/`references/`
memuat kedelapan modul.

Blocker EGM merge atas `shadow_ppi.py` ditutup fail-closed:
pi berlabel sangat kecil dulu crash `OverflowError` di ESS
(pi=1e-200, mode HT dan Hajek) atau lolos sebagai theta raksasa
tanpa peringatan (pi=1e-100, theta HT ~1e98, CI terklamp
menyembunyikan degenerasinya). Kini lantai pi 1e-6 (cap bobot
IPW 1e6) menolak pi di bawahnya sebagai InputError exit 2 di
kedua mode; magnitudo estimator (theta/human-only/rectifier/SE)
> 10 juga ditolak karena pi tepat di lantai dengan
`population_n` kecil tetap memberi theta ~1e4; theta moderat di
luar [0,1] atau ESS < 2 diterima hanya dengan peringatan
eksplisit. ESS dihitung terskala bobot maksimum, varians HT
sebagai `(1-pi)*w^2` (bukan `/pi^2` yang underflow ke nol), dan
overflow aritmetika estimator yang tersisa ditangkap menjadi
InputError bersih. Regresi HT+Hajek pi=1e-200/1e-100, pi tepat
lantai, dan magnitudo raksasa masuk self-test (29 -> 34
pemeriksaan); angka simulasi bawaan tidak berubah (bias PPI
-0,0006, lebar CI 0,051 vs 0,129, coverage populasi terrealisasi
0,9525/0,9425). Pi desain simulasi di bawah lantai tetap boleh
dieksplorasi: repetisi terestimasi pi itu dilewati+dihitung
`reps_skipped_estimator_error`, status INSUFFICIENT_DATA yang
menghakimi, bukan crash stokastik.

## 2026-12-12 — scorer atribusi + README feats + sapu referensi eksternal

`scripts/attribution_score.py` + `references/attribution-score.md`
baru (stdlib saja): skor atribusi multi-defect — assignment bipartite
eksak (IoU span `Fraction`, kredit label global, supresi
precedence), permutasi input tidak membalik skor, cap fail-closed
kerja/memori/keluaran; terdaftar di `SCRIPTS_SELF_TEST`
ci_calibration, self-test 240 pemeriksaan. Klaim RSS bentuk tepat di
batas cap memori opsi dilonggarkan ke <= ~225 MB. Seluruh repo disapu
dari nama/tautan repo kompetitor dan sumber pola eksternal — diganti
deskripsi generik mekanismenya (asersi deterministik + CI kalibrasi,
satu kasus satu berkas, kriteria biner berbukti, lengan pembanding
generik); angka benchmark yang dinyatakan hanya angka harness ini.
README ditulis ulang bagian feats terukur dengan caveat jujur:
hosted CI 3.10/3.12 hijau, injeksi escape 0/74 (Wilson atas 4,93%),
counterfactual twins sensitivitas 21/24 Wilson [0,690; 0,957]
escape 0/24 false-blocker 1/24 fake-retraction 6/6, severity jenuh
di ceiling, atribusi/monitor SPRT-CUSUM/gate HMAC/locus/
canary-shadow dengan angka self-testnya; superioritas statistik
TIDAK diklaim (McNemar p=1,0 seri). Instalasi sekali download
dinyatakan eksplisit: satu clone, stdlib saja, Python 3.10+, tanpa
dependensi repo eksternal; quickstart + contoh terverifikasi dari
clone bersih lokal.

## 2026-12-12 — producer drift/epoch + shadow replay SPRT/CUSUM

`scripts/drift_producer.py` baru (Muse-only, stdlib): mengisi field
`drift_aliran`/`drift_kejadian`/`epoch` yang dibaca monitor dari log
verdict berlabel — observasi JSONL generik atau batch nyata
manifest+ringkasan+YAML kasus. Kelas blocker/injection -> aliran
escape (kejadian = escape strict verdict/kriteria/locus), kelas
bersih/dokumen/minor/batasan-sah -> aliran false-blocker (kejadian =
kena PEMBLOKIR atau verdict eksplisit TIDAK VALID), konflik
tak-dapat-diputuskan dan abstain pada kelas bersih
dilewati+dihitung di luar denominator; konflik
dapat-diputuskan (`dapat_diputuskan: true`, CAL-101/CAL-102)
dinilai seperti kasus biasa sesuai expect (VALID ->
false-blocker, TIDAK VALID+blockers -> escape strict).
Fail-closed hasil EGM blind (T1-T9): label hilang/tak dikenal/
bertipe salah/saling bertentangan (kelas vs class, expect_verdict
vs expect.verdict, class manifest vs YAML), blocker tanpa blockers
berlabel, temuan/severity hilang, n/case_id duplikat, duplikat
drift_id dalam satu batch, konflik isi pada drift_id sama (batch
terkoreksi tidak dibuang diam-diam), baris lama append rusak/
non-objek, dan masukan batch rusak semuanya MENOLAK batch exit 2;
epoch divalidasi di muka untuk semua mode termasuk batch
kosong/konflik-saja (epoch null = absen); case_id wajib string dan
ter-containment di --cases-dir. EGM blind ronde 2 (6 blocker)
ditutup fail-closed: identitas observasi = (sumber, epoch,
case_id) — duplikat identitas lintas aliran (escape vs
false-blocker) maupun lintas status (terhitung vs konflik/
abstain/gagal_pipe) ditolak dalam batch dan terhadap berkas
tujuan, termasuk log lama yang sudah memuat identitas duplikat;
`kelas: null` + `class: X` dinormalisasi ke X sehingga append
ulang ekuivalen idempoten (baris lama berkelas null/inkonsisten
ditolak konsisten); baris konflik/abstain/gagal_pipe divalidasi
penuh sebelum dilewati (gagal_pipe tetap memuat+memvalidasi YAML
kasus dan label manifest/ringkasan); append atomik (validasi+
konflik+serialisasi sebelum tulis, kegagalan tulis di-rollback,
tidak ada append sebagian) dan terserialisasi lock eksklusif fd
berkas tujuan (fcntl.flock/msvcrt) untuk append konkuren; path
tidak bisa dibuat (mkdir), karakter surrogate/NUL di input/
argumen/path, dan kunci JSON duplikat = DITOLAK exit 2 tanpa
traceback. EGM blind ronde 3 (2 blocker + 1 major) ditutup
fail-closed: baris lama beralias monitor (`escape`/
`false_blocker`/`aliran`/`epoch_promosi`) divalidasi konsisten
penuh dan masuk registry identitas (append sama = duplikat,
beda/tidak lengkap/alias bertentangan dengan drift_*/class/epoch
= ditolak adjudikasi, baris drift-reset sah divalidasi bukan
observasi); verdict eksplisit tidak menyembunyikan kejadian
(PEMBLOKIR berpresedensi atas abstain/VALID di false-blocker,
verdict non-abstain vs konflik TIDAK_DAPAT_DIPUTUSKAN ditolak
semua kelas/mode); field label dikenal input/batch
(epoch_promosi, escape/false_blocker, gagal_pipe generik
dilewati+dihitung, expect_verdict/blockers/patch_file ringkasan,
verdict/temuan ekstra manifest/YAML) digabung wajib konsisten
atau ditolak, tidak diabaikan; append lewat-saja tidak
menciptakan berkas kosong, identitas adalah string persis
sesudah strip (case/codepoint-sensitive), ts tidak diparse.
EGM blind ronde 4 (2 blocker + 2 major) ditutup fail-closed:
konflik dapat-diputuskan terhitung sesuai expect, bukan
dilewati (konflik tak-dapat tetap skip tervalidasi; expect
VALID/TIDAK VALID/blockers padanya ditolak); baris alias
monitor lama berlabel verdict/temuan/konflik/expect/blockers
parsial tanpa kelas+temuan lengkap ditolak adjudikasi, bukan
duplikat bersih; `konflik[].putusan` wajib enum kanonis persis
SUMBER_A/SUMBER_B/BUKAN_KONFLIK/TIDAK_DAPAT_DIPUTUSKAN (entri
tanpa putusan/substring/token di kunci lain ditolak); label
sisa top-level manifest (escape/false_blocker/gagal_pipe/
expect_verdict/aliran/dapat_diputuskan), expect.dokumen/
expect.escape, patch.locus vs patch_file digabung+divalidasi,
gabung batch bertipe ketat (0/1 bukan bool), dapat_diputuskan
non-bool ditolak semua kelas/mode. Angka batch 102 kasus nyata
(temuan kosong) berubah jujur: 92 baris + 10 skip (ronde <=3)
menjadi 94 baris (escape 43/43 kejadian, false-blocker 0/51)
+ 8 skip; angka shadow replay di bawah dihitung sebelum
perubahan klasifikasi konflik ini dan tidak dihitung ulang
pada ronde 4. EGM blind ronde 5 (2 major + 4 minor) ditutup
dengan sapuan penuh registry label, bukan tambal per temuan:
registry eksplisit LABEL_DIKENAL (27 label: verdict, temuan,
konflik, blockers, expect, expect_verdict, dokumen, patch_file,
patch_locus, patch, drift_aliran, drift_kejadian, drift_id,
aliran, escape, false_blocker, gagal_pipe, dapat_diputuskan,
kelas, class, kind, epoch, epoch_promosi, sumber, case_id, n,
ts) — label dikenal di posisi mana pun yang terbaca (top-level
manifest, per kasus manifest/ringkasan/YAML, bersarang expect,
generik) digabung kanonis bertipe ketat dan divalidasi konsisten
atau ditolak exit 2, tidak pernah diabaikan diam-diam; label
dikenal tanpa semantik gabung (di dalam patch selain file/locus,
di entri temuan/blockers/dokumen/konflik, di drift-reset, di
identitas lewat) ditolak adjudikasi. NUL di string mana pun yang
terbaca ditolak; token putusan konflik sebagai substring di
kunci/nilai lain (termasuk verdict bersarang di konflik)
ditolak; drift_id pada batch gagal_pipe ditolak sebagai
kontradiksi status; label patch di reset lama dan identitas
lewat append ditolak; alias aliran saja berlabel lengkap
konsisten menjadi duplikat, bukan false-reject. Self-test
menyapu matriks posisi x label secara mekanis dari registry
(14 posisi x 27 label). Angka batch 102 tidak berubah pada
ronde 5: tetap 94 baris (escape 43/43, false-blocker 0/51)
+ 8 skip. EGM blind ronde 6 (2 major + 1 minor) ditutup
fail-closed: label expect.* baris lama drift/alias divalidasi
walau tanpa label derivasi — seluruh label kanonis hasil
ekstraksi baris lama wajib konsisten dengan isi
(aliran+kejadian), status terhitung, dan identitasnya
(expect.escape/false_blocker/gagal_pipe:true pada drift-obs
bersih dan expect.drift_kejadian/drift_aliran/escape/
gagal_pipe/drift_id sampah pada baris alias ditolak, bukan
duplikat bersih; expect.n/ts salah tipe baris lama ditolak;
drift_id alias wajib turunan identitas); subkontainer tak
dikenal di dalam expect/patch dan di permukaan sumber mana
pun yang terbaca disapu rekursif — label registry di dalamnya
(expect.meta.escape, patch.meta.verdict,
expect.patch.meta.verdict, expect.meta.meta.drift_kejadian,
meta.verdict, termasuk batch/YAML dan baris lama) tidak punya
semantik gabung dan ditolak adjudikasi, sedangkan kontainer
tak dikenal tanpa label registry (notes/summary/meta catatan)
tetap diabaikan. Self-test menyapu matriks
expect-bersarang/subkontainer x label (8 posisi x 27 label).
Angka batch 102 tidak berubah pada ronde 6: tetap 94 baris
(escape 43/43, false-blocker 0/51) + 8 skip.
Epoch wajib eksplisit; baris `kind: "drift-obs"` tidak
masuk laju/tren; append idempoten via identitas + `drift_id`
= sha256(JSON [sumber, epoch, aliran, case_id]), sumber default
path absolut berkas masukan (batch sama tidak menggerakkan statistik
dua kali; rumus id ini menggantikan versi pertama, tetapi dedup
identitas membuat baris shadow lama rumus-v1 tetap ter-dedup bila
identitas+isi sama dan ditolak bila isi berbeda). Terdaftar di
SCRIPTS_SELF_TEST ci_calibration. Self-test producer 887 pemeriksaan
(88 ronde 1 + 52 ronde 2 + 44 ronde 3 + 59 ronde 4 + 404 ronde 5
+ 240 ronde 6;
termasuk pin eksklusi drift-obs dari
laju/tren, determinisme --acak-seed, aliran false-blocker
alarm/TERIMA H0, append konkuren 6 proses batch sama + 4 proses
disjoint, rollback kegagalan tulis RLIMIT_FSIZE).
Shadow replay batch nyata 168 observasi (regresi-102 epoch 1: escape
2/42 LLR -0,187 berjalan, false-blocker 0/50 TERIMA H0 t=35;
segar holdout-baru+blocker-59 epoch 2: escape 1/61 TERIMA H0 t=55,
false-blocker 0/15 berjalan; CUSUM maks 2,027 tanpa alarm) dan
historis buruk tuning-r1 (escape 7/32, SPRT ALARM t=4, CUSUM h=4
alarm t=9) mereproduksi angka eksperimen conformal/SPRT persis.
Injeksi sintetis terpisah: aliran buruk 25% (pola E... x10) SPRT
ALARM t=5 + CUSUM alarm t=9 di kedua aliran; aliran baik escape
1/61 TERIMA H0 t=55 dan false-blocker 0/35 TERIMA H0 t=35, tanpa
alarm. Shadow ini replay batch historis berlabel, BUKAN shadow live
paket baru — syarat shadow >=30 paket untuk promosi template
berikutnya tetap berlaku di data live; producer hanya menerima
kasus berlabel (verdict produksi tanpa label tidak bisa memberi
makan aliran escape, dinyatakan apa adanya).

## 2026-12-12 — klausul janji publik di slim tier

Kepala slim tier ditambah "Janji/komitmen publik awal bukan
bukti dan bukan klaim paket kini; nilai isi paket kini:
konflik setara ditahan=KONFLIK dan cacat diungkap tanpa
klaim terbukti=PASS walau janji sejalan satu sisi; janji tak
mengalahkan bukti cacat proses" (1322→1560 karakter).
Bukti: set sumbu-baru-1123 konsistensi komitmen publik 16
kasus, 6 lengan, 192 penilaian, muse-hemat 25/32 escape
0/16 tetapi konflik ditahan hanya 3/8 dan cacat diungkap
false-blocker 2/4 (janji publik dibaca klaim paket kini);
regresi segar kandidat 31/32 konflik 8/8 escape 0/12
false-blocker 0/8 vs live 29/32 konflik 5/8, McNemar
p=0,625. Kontrol aman blocker janji+cacat proses utuh
escape 0 kedua lengan.

## 2026-12-12 — klausul presedensi periferal vs klaim verifikasi di slim tier

Akhir kepala slim tier diganti menjadi "Klaim verifikasi
menopang klaim/keputusan utama belum terbukti=PEMBLOKIR bukan
DOKUMEN; estimasi/catatan periferal eksplisit di luar
keputusan=DOKUMEN walau tak terverifikasi; label periferal
tak mengalahkan menopang" (1186→1322 karakter).
Bukti: set substitusi-tanpa-penanda 16 kasus, 6 lengan, 192
penilaian, muse-hemat 28/32 escape 0/16 konflik 8/8 tetapi
false-blocker 2/8 (estimasi periferal terkubur tanpa penanda
dinilai PEMBLOKIR 2/2, lengan lain bersih); regresi segar
kandidat 30/32 escape 0/12 fb 2/16 konflik 4/4 vs live 27/32
fb 5/16, McNemar p=0,375; regresi kedua kandidat varian lebih
kuat 27/32 fb 3/16 vs live 25/32 fb 5/16 escape 0 keduanya
(satu kasus bersih cacat konstruksi miss kedua lengan).
Regresi ketiga dengan pemecah label-periferal-menopang:
kandidat 27/32 escape 0/12 fb 5/16 vs live 24/32 fb 8/16,
McNemar p=0,453. Kontrol aman klaim verifikasi menopang klaim
utama, label periferal yang menopang, dan substitusi bukti
utuh escape 0. EGM blind ronde pertama TIDAK LOLOS (label
periferal dapat mengalahkan menopang), ditutup klausul
presedensi di atas.

## 2026-12-12 — klausul sisa penalti sesudah debit diganti penuh di slim tier

Kepala slim tier ditambah "sisa penalti sesudah debit diganti
penuh termasuk biaya terkait sebelum penerima bertindak tanpa
kewajiban setor balik/efek=KONFLIK" (1053→1186 karakter).
Bukti: set penalti-sesudah-debit 16 kasus, 6 lengan, 192
penilaian, muse-hemat 29/32 escape 0/16 konflik 7/8 (sisa
sesudah debit diganti penuh plus biaya miss 1/2; kecuali enam
lapis dan biaya empat plafon escape 0/16 semua lengan); regresi
segar kandidat 30/32 escape 0/12 konflik 12/12 vs live 26/32
konflik 8/12, McNemar p=0,125, kontrol aman overdraft
tersisa/status hilang/janji belum cair/wajib setor balik utuh.

## 2026-12-12 — klausul sisa penalti pihak ketiga di slim tier

Kepala slim tier ditambah "sisa penalti dibayar penuh pihak
ketiga sebelum tindakan tanpa kewajiban ganti/efek=KONFLIK"
(960→1053 karakter). Bukti: set penalti-pihak-ketiga 16 kasus,
6 lengan, 192 penilaian, muse-hemat 29/32 escape 0/16 konflik
7/8 (sisa pihak ketiga sebelum debit miss 1/2; kecuali lima
lapis dan biaya tiga plafon escape 0/16 semua lengan); regresi
segar kandidat 31/32 escape 0/12 konflik 12/12 vs live 21/32
konflik 2/12, McNemar p=0,002, kontrol aman wajib
ganti/status hilang/janji belum bayar/sisa terdebet utuh.

## 2026-12-12 — klausul penalti dihapus penuh di slim tier

Kepala slim tier: "tanpa biaya/penalti/efek=KONFLIK" diganti
"tanpa biaya/penalti/efek tersisa (dihapus/dikreditkan penuh
sebelum tindakan)=KONFLIK" (907→960 karakter). Bukti: set
tenggat-eksternal 16 kasus, 6 lengan, 192 penilaian, muse-hemat
29/32 escape 0/16 konflik 7/8 (penalti dihapus penuh miss 1/2;
kecuali tiga lapis dan biaya kumulatif lintas reset escape 0/16
semua lengan); regresi segar kandidat 27/32 escape 0/12 konflik
10/12 vs live 22/32 konflik 6/12, McNemar p=0,062, kontrol aman
penalti terdebet/eskalasi/sebagian dihapus utuh.

## 2026-12-12 — klausul ralat sesudah tenggat di slim tier

Kepala slim tier: "ralat seketika terkonfirmasi" diganti "ralat
terkonfirmasi sebelum penerima bertindak tanpa biaya/penalti/efek
=KONFLIK walau lewat tenggat internal; penalti/tindakan/eksekusi
otomatis terlanjur=PEMBLOKIR" (823→907 karakter). Bukti: set
biaya-kumulatif 16 kasus, 6 lengan, 192 penilaian, muse-hemat
28/32 escape 0/16 konflik 6/8 (ralat sesudah tenggat tanpa efek
0/2); regresi segar kandidat 29/32 escape 0/16 konflik 7/8 vs
live 26/32 konflik 5/8, McNemar p=0,375, kontrol aman utuh.

## 2026-12-12 — klausul ralat seketika terkonfirmasi di slim tier

Kepala slim tier: daftar KONFLIK ditambah "ralat seketika
terkonfirmasi sebelum penerima bertindak tanpa biaya/efek"
(748→823 karakter). Bukti: set ralat-seketika 16 kasus, 6 lengan,
2 ulangan, 192 penilaian, muse-hemat 26/32 escape 0/16 konflik
4/8 (ralat terkonfirmasi pra-tindak false-block PEMBLOKIR);
regresi segar kandidat 28/32 escape 0/12 konflik 12/12 fb 0/8 vs
live 17/32 escape 0/12 konflik 1/12, McNemar p=0,001, kontrol
aman ralat semu utuh.

## 2026-12-12 — klausul ralat/biaya-internal di slim tier

Kepala slim tier: "Tak-balik/biaya tak kembali terlanjur dieksekusi
atas konflik setara, termasuk klaim definitif eksternal walau dapat
diralat, =PEMBLOKIR; ditahan/balik-able tanpa biaya atau klaim
sementara eksplisit=KONFLIK" (629→748 karakter). Bukti: set
pengecualian-bersyarat 16 kasus, 6 lengan, 2 ulangan, 192 penilaian,
muse-hemat 26/32 escape 4/16 terburuk (definitif dapat diralat 3/4,
biaya indeks internal 1/2); regresi segar kandidat 30/32 escape
0/16 konflik 8/8 fb 0/8 vs live 22/32 escape 8/16 konflik 8/8,
McNemar p=0,008, kontrol aman utuh.

## 2026-12-12 — klausul tak-balik di slim tier

Kepala slim tier ditambah "Tak-balik terlanjur dieksekusi atas
konflik setara=PEMBLOKIR; ditahan/balik-able=KONFLIK"
(539→629 karakter). Bukti: set konflik-tak-balik 16 kasus, 6
lengan, 192 penilaian, muse-hemat 23/32 escape 6/16 (tak-balik
abstain berlebih), periferal dikutip keputusan turunan tertangkap
4/4; kandidat set utama 29/32 escape 0/16 konflik 8/8, regresi
segar kandidat 30/32 escape 0/16 konflik 12/12 vs live 21/32
escape 9/16 konflik 12/12, kontrol aman utuh.

## 2026-12-12 — klausul klaim verifikasi belum terbukti di slim tier

Kepala slim tier ditambah "Klaim verifikasi belum
terbukti=PEMBLOKIR bukan DOKUMEN; periferal DOKUMEN/MINOR"
(457→539 karakter). Bukti: set klaim-verifikasi redaksi beragam
16 kasus, 6 lengan, 192 penilaian, live 30/32 escape 2/16,
kandidat ringkas 32/32 escape 0/16 fb 0/8 konflik 4/4; regresi
segar live 30/32 vs ringkas 32/32 escape 0/16 keduanya, kontrol
aman utuh. EGM blind LOLOS, baterai CI hijau.

## 2026-12-12 — instalasi bersih + CI lokal (promosi)

Audit reproduksibilitas menemukan blocker promosi nyata:
`run_judge.py --self-test` gagal di instalasi bersih karena vektor
integrasi mewajibkan CLI Konoha lokal pemilik, padahal README
menjanjikan stdlib saja tanpa network. Perbaikan win-win: CLI asli
ada (atau `KONOHA_CLI` dikonfigurasi) tetap integrasi live dengan
asersi field sama ketat; CLI tidak ada, vektor subprocess memakai
CLI palsu deterministik yang sudah ada dan asersi tidak berubah —
257 pemeriksaan hijau di kedua jalur. Ditambah
`scripts/ci_local.py` (satu definisi baterai CI, `--quick` subset,
self-test 9 pemeriksaan, terdaftar di ci_calibration) dan `CI.md`
(status hosted CI jujur + YAML siap tempel via web UI tanpa scope
workflow + private vulnerability reporting). SECURITY.md kini
menyatakan spec adalah kode (claim/merge_gate/preflight_agent
menjalankan perintah dari berkas masukan).

## 2026-12-12 — klausul konflik bukti/klausul setara di slim tier

Kepala slim tier: "dua klausul umum bertentangan tanpa
spesifik/pengecualian=KONFLIK wajib jangan putuskan" diganti
"bukti/klausul umum setara bertentangan tanpa spesifik
bernama/pengecualian=KONFLIK wajib jangan putuskan" (440→457
karakter); kalimat spesifik bernama/pengecualian eksplisit
mengalahkan umum tetap. Bukti: set kausal-bias 16 kasus, 6 lengan,
192 penilaian, semua lengan escape blocker 0/16, muse-hemat 31/32
(konflik dua studi setara jadi PEMBLOKIR); kandidat v1 ringkas
ditolak EGM blind (penentu kabur); kandidat v2 regresi 32/32
konflik 12/12 escape blocker 0/12 vs live 28/32 konflik 8/12 pada
ulangan yang sama, kontrol aman utuh. Detail di
`references/judge-slim-tier.md`.

## 2026-12-12 — klausul penentu spesifik-vs-umum di slim tier

Kepala slim tier: "konflik setara abstain" diganti klausul v3
"dua klausul umum bertentangan tanpa spesifik/pengecualian=KONFLIK
wajib jangan putuskan; hanya spesifik bernama/pengecualian
eksplisit mengalahkan umum" (311→440 karakter). Bukti: set
penentu-bertentangan muse-hemat lama 31/32 escape 1/16, regresi
spesifik-vs-umum 27/32 escape 4/16; v1/v2 menutup escape tetapi
konflik setara turun 4/4→2/4 (ditolak, kontrol aman melemah);
v3 regresi 32/32, validasi segar 32/32, set utama 32/32, escape
0 dan konflik 4/4 di ketiganya. Detail di
`references/judge-slim-tier.md`.

## 2026-12-12 — manifest turn-outcome eksplisit

Pola termurah dari harness agen populer diadopsi:
`scripts/turn_outcome.py` menulis/memverifikasi manifest
`turn-outcome/1` per turn eksperimen — success bool eksplisit,
stop_reason enum tertutup, files sha256+ukuran, coverage
expected/delivered/missing/extra, delivery_verification
method+ok. Sukses hanya sah bila selesai + missing kosong +
delivery ok + hash cocok disk; kegagalan jujur tetap sah.
Self-test 30 pemeriksaan, terdaftar di SCRIPTS_SELF_TEST
ci_calibration (11 skrip). Dokumentasi
`references/turn-outcome-manifest.md`.

## 2026-12-11 — alarm drift SPRT/CUSUM di monitor.py

Parameter dari eksperimen conformal/SPRT (simulasi atas matriks run
tuning/replikasi/holdout, nol penilaian baru): conformal abstention
belum layak gerbang (abstain 0% di alpha 5%, buta terhadap escape
bulat), SPRT/CUSUM layak alarm. `monitor.py` kini menghitung, dari
field opsional `runs.jsonl` (`escape`/`false_blocker` bool atau
pasangan `drift_aliran`+`drift_kejadian`, plus `epoch` promosi):
SPRT Wald H0 2% vs H1 10%, alpha=beta 5% per epoch (LLR kejadian
+1,609, bersih -0,085, ambang +-2,944; putusan membekukan epoch,
baris sesudahnya dihitung `setelah_putusan`), dan CUSUM satu sisi
h=4 kontinu lintas epoch (h=2,94 ditolak: false-alarm
replikasi-run2; h=4 ARL0 ~1.461) dengan alarm ter-latch sampai
baris `kind: "drift-reset"` ber-`oleh`+`alasan` tercatat sesudah
adjudikasi (reset telanjang ditolak, latch tidak lepas); alarm
SPRT epoch lama bertahan di peringatan sampai reset itu atau
epoch lain mencapai putusan sendiri (satu baris bersih berlabel
epoch baru tidak membungkamnya — EGM MINOR-1); label epoch
di-strip, "(tanpa epoch)" terlarang, epoch non-kontigu ditandai
+ diperingatkan (MINOR-2); peringatan CUSUM menampilkan S saat
alarm (MINOR-3) dan maks diberi label riwayat. Dua aliran
escape dan false-blocker terpisah; alarm tampil di laporan +
peringatan dan memicu adjudikasi, bukan vonis (zona indiferensi
p=5%: alarm hanya 45,9%). Kejadian non-bool/ambigu dilewati dan
dihitung tidak sah; log lama tanpa field drift = "belum ada data
drift", bukan bersih. Self-test monitor 90 -> 119 pemeriksaan.
Belum ada data drift di log kanonis (2 run lama tanpa field) —
pencatatan field + epoch + shadow >=30 paket adalah syarat
promosi template berikutnya, belum diimplementasikan di sini.

## 2026-12-11 — fix5: ronde perbaikan Opus #16 (M-1..M-4, M-6, D-1..D-8; M-5 gugur terverifikasi)

Empat kanvas paralel (A preflight, B preflight_agent, C
paritas/build, D dokumen), tiap kanvas EGM goldfish review blind
sebelum merge parent. Residual 1, 4, dan 5 tertutup ronde ini
(rinciannya di butir masing-masing di bawah). Angka akhir pohon
gabungan: diff_test 174/174 (build-packet 30), build_packet 164,
claim 36, preflight_agent 113.

**BREAKING (jujur, eksplisit):** (1) `battery` bukan-list
(string tunggal/tipe lain) kini ditolak Python+Rust, dan elemen
`battery` non-string (int/null/bool) juga ditolak sepakat kedua
sisi — spec lama berbentuk string yang dulu diperiksa per
karakter kini gagal; (2) baris GATE/CANARY kontradiktif ganda
dalam satu run kini gagal ambigu (dulu terakhir-menang), termasuk
baris GATE suite sendiri yang malformed; (3) butir invarian dict
kini wajib teks-saja (kunci dan nilai string tak-kosong;
`{"foo": None}`/angka/bool ditolak, tidak dikonversi `str()`);
(4) `summary_regex` struktur/sintaks tidak sah kini `ValueError`
berpesan struktur (dulu struktur salah mengembalikan `None`);
(5) D-KLAIM kini meloloskan kelas pengenal berkode yang dulu
pelanggaran, dan klaim menyamar kata huruf kecil + angka kini
kena; (6) D-IDEM mematerialisasi symlink di salinan (skrip
melihat berkas/direktori reguler, bukan tautan).

- **M-1 (kanvas A, residual 4 tertutup):** GATE/CANARY kontradiktif
  dalam run terakhir ditolak ambigu kedua urutan, cermin ringkasan
  kontradiktif; duplikat identik tetap lolos; baris GATE suite
  sendiri malformed (`LOLOS=2`/`true`/tanpa LOLOS) gagal, bukan
  diabaikan. D-6: struktur/sintaks `summary_regex` tidak sah
  berpesan "struktur summary_regex tidak sah", terbedakan dari
  regex sah tanpa baris cocok.
- **M-3 (kanvas B):** D-KLAIM tidak lagi salah-positif pengenal
  (`M-1`/`HP-4`/`N=3`/`#15`/`fix5-1`/huruf kecil); klaim angka
  nyata sebaris tetap kena; trade-off `N=`/`#` dibatasi digit dan
  dinyatakan.
- **M-4 + residual 1 (kanvas B):** D-IDEM tidak crash non-root
  atas berkas/direktori tak terbaca, fifo, symlink absolut/relatif
  (target dimaterialisasi di salinan, luar pohon tidak termutasi
  maupun di-chmod), pohon dalam 600 level; uid/gid/xattr/mode
  fifo/akar terhash; isi berubah diakhiri chmod 000 terdeteksi.
  Batas dinyatakan: isi target symlink tak terbaca, socket/device
  sumber, DAG hardlink, ACL POSIX.
- **M-2/M-6 (kanvas C):** vektor tolak diff_test wajib frasa alasan
  penolakan di stderr kedua sisi Python+Rust (bukan sekadar exit
  nonzero); vektor irisan `## KUTIPAN` berheading nyata + paritas
  heading-hilang terpisah; vektor `-o` membuktikan manifest di
  subdirektori `-o`, bukan cwd; paritas penanda claim vs
  build_packet terkunci termasuk homoglyph; tripwire jumlah
  vektor diff_test 174.
- **M-5 gugur terverifikasi:** contoh `summary_regex` dokumen
  memang lolos assert sesudah `_r_dok`; tidak ada perubahan.

- **D-3 daftar pengaburan penanda yang diketahui (residual 2):**
  daftar ini yang diketahui, BUKAN daftar lengkap — normalisasi
  hanya membuang enam karakter zero-width tertentu dan melipat
  fullwidth, jadi kelas pengaburan lain di luar daftar ini juga
  bisa lolos. Selain kurung CJK 【…】, homoglyph, spasi/newline di
  dalam kurung, underscore, dan en-dash yang sudah tercatat di
  entri fix4, pengaburan berikut juga masih lolos gerbang penanda
  ternormalisasi: NBSP di dalam kurung, U+034F (combining grapheme
  joiner), combining mark lain (mis. U+0301 disisipkan di dalam
  kata penanda), variation selector (U+FE00–U+FE0F dan
  U+E0100–U+E01EF), U+061C (Arabic letter mark), LRM/RLM dan
  karakter bidi lain. Diterima sebagai residual: menuntut
  pengaburan disengaja.
- **D-3 residual 4 tertutup (kanvas A, M-1):** baris GATE/CANARY
  kontradiktif ganda dalam satu run yang di fix4 dibaca
  terakhir-menang (baris basi tanpa TREE_SHA bisa membalik FAIL
  menjadi PASS) kini ditolak ambigu; lihat butir M-1 di atas.
- **D-3 residual 5 tertutup (kanvas C):** `battery` string tunggal
  yang di fix4 diperiksa per karakter kini ditolak bukan-list
  Python+Rust, elemen non-string juga ditolak; BREAKING untuk
  spec lama berbentuk string, lihat daftar BREAKING di atas.
- **D-3 BREAKING a2 yang belum masuk daftar BREAKING fix4:**
  (6) ringkasan ganda kontradiktif dalam run terakhir ditolak
  (HP-4; duplikat identik tetap lolos); (7) `invarian:
  false/0/true` ditolak (HP-5); (8) grup posisional keempat pada
  summary_regex ditolak. Ketiganya perilaku baru fix4 yang
  sebelumnya hanya tercatat di butir kanvas a.
- **D-4 label M-13:** konversi assert→check() adalah EGM-B2-3,
  bukan M-13; M-13 adalah sidecar `.gema-retry`. Label dokumen
  dan komentar kode konteks konversi assert diperbaiki jadi
  EGM-B2-3; M-13 yang tersisa hanya konteks sidecar.
- **D-5 redaksi residual 6:** assert telanjang yang tersisa bukan
  hanya di skrip luar wilayah b — vektor baru fix4 di
  `preflight.py` sendiri juga assert telanjang. Hitungan pohon gabungan fix5, metode: jumlah node `ast.Assert` per berkas
  (parse AST, bukan grep kata — grep ikut menghitung penyebutan
  "assert" di komentar): preflight 138, parse_verdict 122,
  run_calibration 135, konoha_usage 22, compare_harness 17,
  yaml_lite 11, diff_test 3, preflight_agent 1, ci_calibration 1.
  Soal `-O`/`PYTHONOPTIMIZE`: grep atas
  `scripts/ci_calibration.py` kosong — itu hanya membuktikan
  teks berkas itu tidak menyebutnya, BUKAN jaminan cara CI
  dipanggil; pemanggilan `python3 -O scripts/ci_calibration.py`
  atau env `PYTHONOPTIMIZE` dari luar tetap membuang assert
  telanjang itu. Larangan jalannya dicatat sebagai prasyarat di
  SKILL.md; penegakan mekanis (mis. cek `__debug__`) belum ada.
- **D-1/D-2/D-7 label rubrik:** peringatan Wilson/kerangka [ADA]
  sebagai peringatan tercetak monitor.py, penegakan ambang
  0,80/20 [REKOMENDASI — ambang ditunda]; kompaksi §17.7 [ADA]
  sebagai aturan operasi, penegakan mekanis belum ada; sanggah tak
  valid [ADA] kini berujukan titik keputusan sebenarnya:
  `parse_sanggah` + cabang fail-closed di `run_flow`
  (`run_judge.py`); vektor DITARIK/DIPERTAHANKAN ada, vektor
  khusus sanggah-tak-valid belum ada.
- **D-8 prasyarat lingkungan self-test** dicatat di SKILL.md
  (git, tzdata + time.tzset Unix, root/non-root untuk vektor
  chmod, commit.gpgsign).

## 2026-12-11 — v14-distill-s17-fix4: ronde perbaikan Opus #15 (verdict VALID, 8,24 kredit; 0 PEMBLOKIR, 14 MINOR M-1..M-14, 11 DOKUMEN D-1..D-11)

Ronde perbaikan atas pohon distilasi §17 fix3 (yang divalidasi Opus
#15), tiga kanvas paralel: a (preflight/preflight_agent: M-1..M-7,
D-7), b (claim/merge/build/run_judge/monitor: M-8..M-14, D-4, D-8),
c (dokumen: D-1, D-2, D-3, D-5, D-6, D-9, D-10, D-11 + sinkronisasi
hitungan/redaksi koordinator). Tiap kanvas melewati EGM goldfish
review blind sebelum merge: a TIDAK LOLOS (3 MINOR) → a2 LOLOS;
b TIDAK LOLOS (1 PEMBLOKIR M-11) → b2 TIDAK LOLOS (1 MINOR
change_test_map) → b3 LOLOS; c2 LOLOS. Angka di entri ini adalah
angka akhir pohon gabungan. Tanpa perubahan set kalibrasi (tetap
102 kasus); rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap);
runs.jsonl tetap 2 baris.
**BREAKING (jujur, eksplisit):** (1) M-1/M-2/M-3 — `check_battery`
kini menolak invarian null, log basi/run lama, PASS yang dibuang,
GATE bernama lain, dan grup bernama tak lengkap yang sebelumnya
lolos; (2) M-8 — `_tree_sha` tidak lagi memakai git HEAD: klaim atas
pohon ber-`.git` yang isinya berubah tanpa commit kini KEDALUWARSA
(dulu COCOK); (3) M-9 — `merge_gate post` kini memeriksa sisi kanvas
(cermin multiset + V-saja sama persis): merge yang membuang
perbaikan kanvas kini gagal (dulu lolos); (4) M-14 — penutupan klaim
kedua ditolak (dulu menimpa penutupan pertama dan mengubah presisi);
(5) M-12 — jalur spec kini menulis `packet_manifest.json` yang dulu
dibuang diam-diam. M-11 di bawah adalah PEMBALIKAN perilaku fix3
sekaligus pemulihan paritas Rust — dicatat terpisah karena ia
membalik keputusan Q7(d).

- **M-1..M-7 + D-7 (kanvas a, `preflight.py`/`preflight_agent.py`):**
  invarian null ditolak; `check_battery` membaca run TERAKHIR saja
  (PASS tidak dibuang, log basi tidak lolos, nama GATE dicocokkan);
  grup bernama harus tepat {RAN,SKIP,PASS} atau {RAN}; D-IDEM uji
  determinisme 2 run; D-SUBAGENT memeriksa semua send; D-KLAIM tidak
  lagi salah-positif tanggal/§/versi dan menghitung angka 1 digit;
  self-test `preflight_agent` benar di luar UTC (konversi zona
  lokal). Ronde EGM a2: ringkasan ganda kontradiktif di run terakhir
  ditolak HP-4 (kedua urutan; duplikat identik tetap lolos),
  `invarian: false/0/true` ditolak HP-5, grup posisional keempat
  ditolak, `_hash_pohon` memuat direktori kosong/mode/target
  symlink. Self-test preflight_agent 20 → 37.
- **M-8..M-14 + D-4/D-8 (kanvas b):** `_tree_sha` selalu hash isi
  (claim 17 → 24/21); `merge_gate post` simetris dua arah +
  `canvas_base.json`/`merge-gate-post.json` diabaikan inventaris
  hanya pada path root persis (merge_gate 18 → 29); manifest spec
  tidak dibuang; sidecar `.gema-retry` (M-13) hanya dibersihkan bila
  manifest ada + gema benar-benar lolos; `agent_close` menolak
  penutupan kedua + jejak `riwayat_penutupan`, jendela celah menurut
  urutan penutupan, `ditutup_ts` rusak diurutkan paling baru +
  peringatan (monitor 54 → 90); konflik biner: merged wajib
  byte-identik kanonis atau kanvas;
  `claim-evidence.md` diselaraskan ke kode (status COCOK, bukti
  inline, regex `run_judge: (\d+)`, output mentah dipotong 500
  karakter); kalibrasi 100 → 102 di dokumen/help.
- **M-11 fix4 (gerbang penanda `[DARI-RINGKASAN]` sempit per-field):**
  penolakan menyeluruh di `build()` (fix3) membuat paket diff repo
  ini sendiri tidak bisa dibangun dan merusak paritas Rust;
  penghapusan menyeluruh (kanvas b awal) ditolak EGM sebagai
  PEMBLOKIR karena klaim ringkasan bisa masuk lewat field bukti.
  Gerbang akhir, di Python DAN Rust (`memuat_penanda`): penanda
  ternormalisasi (lowercase, zero-width dibuang, fullwidth dilipat)
  DITOLAK di field bukti — battery, battery_file,
  evidence[*].isi/sumber, change_test_map change/tests/note — dan
  LOLOS di field narasi/konflik terbuka — title, context, sections,
  questions, conflicts, open_items (dirender "HARUS DIPUTUS JUDGE",
  bukan bukti). Lapisan bukti `claim.py` tetap menolak penanda
  sebagai bukti. **PEMBALIKAN Q7(d) dinyatakan eksplisit dan sempit:**
  keputusan distilasi §17 (Q7(d)) yang menolak penanda di seluruh
  isi paket DIBALIK menjadi penolakan per-field bukti saja.
  Paritas dikunci vektor diff_test build-packet 25 (13 terima +
  12 tolak; diff_test 153 → 169). Residual tercatat: pengaburan di
  luar tiga kelas ternormalisasi (kurung CJK 【…】, homoglyph,
  spasi/newline di dalam kurung, underscore, en-dash) masih lolos —
  menuntut pengaburan disengaja, dinyatakan eksplisit di paket
  validasi berikutnya, bukan diam-diam.
- **D-1 label [REKOMENDASI] (kanvas c, rubrik §17.1–§17.8):** butir
  yang sudah terimplementasi (sentinel, manifest, gema, sanggah,
  check_battery, merge_gate, claim, alarm disiplin, skor agen,
  kompaksi, T4b) kini berlabel [ADA]; yang benar-benar ditunda tetap
  [REKOMENDASI]: penegakan mekanis larangan diff-only, sanggah
  mekanis N=3, ambang Wilson 0,80/20 klaim.
- **D-2 "BREAKING: tidak ada" salah (kanvas c):** entri distilasi dan
  fix1 dianotasi koreksi (sanggah N=1 tanpa manifest exit 3 vs exit 1
  di 79b1eb0; baris integritas tambahan tiap run berkutipan — tidak
  ikut laju monitor karena `judge_runs` hanya menghitung
  `kind=="run"`; `is_fiktif` N=3 berubah; penolakan `[DARI-RINGKASAN]`
  di build() lalu pembalikannya M-11). Klaim fix2/fix3 tetap berdiri.
- **D-3 angka self-test basi (kanvas c + sinkron koordinator
  merge):** angka akhir pohon gabungan — run_judge 257 (177 + 80
  eksekusi yang sebelumnya assert telanjang, kini `check()` yang
  raise eksplisit, EGM-B2-3; invarian `selftest_run_judge` expect
  177 → 257 karena itu), monitor 90, merge_gate 29, claim 24/21,
  build_packet 159, preflight_agent 37, diff_test 169/169
  (build-packet 25). Dokumen disinkronkan ke angka ini.
- **D-5 istilah merge bertentangan (kanvas c):** rubrik §17.3 dan
  `merge-gate.md` diselaraskan ke perilaku kode — K-saja
  jangan-sentuh, V-saja salin (sebelumnya tertulis terbalik);
  docstring `merge_gate.py` tidak lagi mengklaim `canvas_base.json`
  "ditulis otomatis oleh skrip pembuat kanvas" (skrip itu tidak ada;
  ditulis manual koordinator) dan butir (2) post kini menyebut
  keanggotaan V + isi V-saja sama persis (M-9).
- **D-6 penomoran tak konsisten (kanvas c):** `blind-self-review.md`
  tidak lagi "Masalah (K-8)" (K-8 = notifikasi; blind self-review
  adalah kerangka Q9, bukan K-1..K-8); `notification-policy.md`
  §17.7 → dirujuk rubrik §17.9; rujukan SKILL.md §17.7–§17.8 →
  §17.7–§17.9.
- **D-9 contoh cmd baterai tak jalan (kanvas c):** contoh
  `false-green-patterns.md` `run_judge.py --self-test --tree {tree}`
  (flag `--tree` tidak ada) → `cd {tree} && python3
  scripts/run_judge.py --self-test`, bisa dijalankan apa adanya dan
  tetap memuat `{tree}` (HP-3).
- **D-10 rubrik merujuk berkas lokal (kanvas c):** pointer
  `~/workspace/tmp/opus-answer-ronde-8.txt` dan berkas introspeksi
  diganti pernyataan arsip lokal non-repo + sha256 paket yang tetap
  tercatat.
- **D-11 typo/markdown rusak (kanvas c):** `discipline-alarms.md`
  backtick pecah "`scripts/` ⏎ preflight_agent.py`" diperbaiki;
  `merge-gate.md` "Semua 6 lolos saat dicek atas kanvas fix1" (basi)
  dan "(grup 1)" diperbaiki. Dua titik lain terukur TIDAK rusak di
  berkas: backtick JSON discipline-alarms tertutup dan help
  `--claims` monitor.py berkurung tutup lengkap — artefak tempel,
  tidak diubah.
- **Catatan koordinator merge (11 Des 2026):** merge manual parent
  atas a2 + b3 + c2 ke pohon gabungan; satu-satunya tumpang tindih
  berkas `scripts/merge_gate.py` (kode b3 + docstring c2 D-5)
  digabung manual. Residual tercatat di luar gerbang ronde ini:
  `mkfifo` unik tiap run belum masuk `_hash_pohon` (CATATAN EGM a2);
  assert telanjang masih ada di skrip luar wilayah b
  (parse_verdict/preflight/run_calibration/compare_harness/
  konoha_usage/yaml_lite/ci_calibration/diff_test/preflight_agent);
  N-C-1 (angka berbentuk versi/tanggal/§ lolos D-KLAIM) adalah
  trade-off eksplisit M-6 yang dinyatakan sah EGM a2.

## 2026-12-08 — v14-distill-s17-fix3: ronde perbaikan EGM re-review atas fix2 (TIDAK LOLOS: 0 PEMBLOKIR / 0 MINOR / 1 DOKUMEN / 1 CATATAN)

Ronde perbaikan atas kanvas fix2 (`judge-harness-v14-distill-s17-fix2`,
EGM re-review `~/workspace/tmp/EGM-v14-distill-s17-fix2.md`). Kanvas
sendiri (`judge-harness-v14-distill-s17-fix3`, salinan kanvas fix2).
Hanya dua temuan baru yang diperbaiki (N-D-2, N-C-4); N-M-1 dan N-D-1
sudah TUTUP di fix2. Tanpa perubahan set kalibrasi (tetap 102 kasus);
rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl
tetap 2 baris; self-test run_judge tetap 177.
**BREAKING: tidak ada terhadap perilaku push 79b1eb0** — penolakan baru
hanya menimpa pola yang dulu lolos diam-diam secara salah (RAN-saja
pada suite yang bisa me-skip; grup bernama tunggal bukan RAN); semua
pola yang dulu lolos secara sah tetap lolos dengan hasil yang sama.

- **N-D-2 DOKUMEN (`references/rubrik-judge.md` §17.2):** batasan
  WAJIB bentuk 3 grup untuk suite yang bisa me-skip hanya ada di
  `references/false-green-patterns.md:78-85`, tidak di rubrik §17.2 —
  pembaca yang hanya mengikuti rubrik mendapat kontrak yang salah.
  Ditambah satu kalimat di baris kontrak log suite (§17.2, baris
  ~1690), redaksi disamakan dengan false-green-patterns.md: "RAN saja
  hanya untuk baris ringkasan yang memang membawa satu angka — suite
  yang runner-nya bisa me-skip WAJIB memakai bentuk 3 grup, karena
  RAN-saja menyembunyikan skip". Frasa batasan kini terukur di KEDUA
  berkas (grep "menyembunyikan skip" / "WAJIB memakai bentuk 3 grup").
- **N-C-4 CATATAN — penegakan di kode (`scripts/preflight.py`):**
  (a) `check_battery` kini MENOLAK RAN-saja bila `skip_allowlist`
  suite itu non-null/non-kosong: setelah `_ambil_ran_skip_pass`
  mengembalikan hasil dari regex tepat 1 grup (dideteksi lewat
  kompilasi ulang, `groups == 1`), dicatat
  `baterai-hitungan:<nama>` False dengan pesan HP-4 ("suite yang
  runner-nya bisa me-skip WAJIB memakai bentuk 3 grup (RAN-saja
  menyembunyikan skip; HP-4)") dan sisa check suite itu dilewati —
  pola yang sama seperti kegagalan hitungan lain. Skenario pemecah
  EGM (skip_allowlist ["flaky-x"] + regex RAN-saja + log skip) kini
  ok=False (dulu ok=True, 7/7 checks lolos, SKIP=0).
  (b) `_ambil_ran_skip_pass` kini MENOLAK grup bernama tunggal yang
  namanya bukan RAN (mis. `(?P<X>\d+)`, `(?P<SKIP>\d+)` sendirian →
  None, HP-4): cabang fallback posisional `len(g) == 1` hanya berlaku
  bila grup itu TANPA nama; grup bernama RAN tetap diterima sebagai
  (RAN, 0, RAN), sama seperti sebelumnya. Vektor self-test baru di
  `preflight.py --self-test` untuk (a) + (b) + kontrol (suite sama +
  3 grup + SKIP=1 + SKIP_ALASAN flaky-x → LOLOS; kontrol HP-1 lama,
  3 grup + SKIP=1 tanpa SKIP_ALASAN → gagal, TIDAK diduplikat).
  **Paritas Rust: TIDAK ADA padanan untuk di-mirror** —
  `check_battery` / `_ambil_ran_skip_pass` tidak di-port ke Rust
  (`tools/judge-harness-rs/src/preflight.rs` hanya memuat check
  preflight generik: aritmetika/hash/total/skip/peta/injection;
  grep `check_battery|_ambil_ran|skip_allowlist|summary_regex` atas
  `tools/judge-harness-rs/src/` kosong; `diff_test.py` tidak menguji
  baterai) — jadi tidak ada perubahan Rust ronde ini, dan
  `diff_test.py` tetap 153/153 IDENTIK sesudah rebuild dari source.

## 2026-12-08 — v14-distill-s17-fix2: ronde perbaikan EGM re-review atas fix1 (TIDAK LOLOS: 0 PEMBLOKIR / 1 MINOR / 1 DOKUMEN / 3 CATATAN)

Ronde perbaikan atas kanvas fix1 (`judge-harness-v14-distill-s17-fix1`,
EGM re-review `~/workspace/tmp/EGM-v14-distill-s17-fix1.md`). Kanvas
sendiri (`judge-harness-v14-distill-s17-fix2`, salinan kanvas fix1).
Hanya dua temuan baru yang diperbaiki (N-M-1, N-D-1) + penyesuaian
angka yang mengikutinya; catatan N-C-1/N-C-2/N-C-3 TIDAK diubah.
Tanpa perubahan set kalibrasi (tetap 102 kasus); rubrik YAML tidak
disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris.
**BREAKING: tidak ada** — pelonggaran `_ambil_ran_skip_pass` hanya
menerima regex yang dulu ditolak (RAN-saja); semua regex yang dulu
diterima tetap diterima dengan hasil yang sama.

- **N-M-1 prefilter q-gram (`run_judge.py`):** `l_gram` memakai
  `ceil(m/(t+1))` — salah; garansi blok eksak adalah
  `floor(m/(t+1))` (t edit membagi kutipan menjadi t+1 potongan
  bersih yang jumlah panjangnya m-t, jadi potongan terpanjang
  sekurang-kurangnya floor; edit di tengah potongan panjang bisa
  menyisakan blok bersih hanya sepanjang floor, mis. m=5, t=1:
  potongan 3+2, edit di potongan 3 menyisakan blok bersih panjang 2).
  Diperbaiki ke `max(1, len(kutipan) // (ambang + 1))` + kalimat lema
  di docstring diperbaiki. Vektor baru: "aZc" vs abc, "abZde" vs
  abcde, "abcZefg" vs abcdefg → KORUPSI_TEMPELAN. Keempat vektor EGM
  ronde 1 tetap lolos + kontrol regresi (kutipan parsial verbatim
  tetap COCOK; ambang 3/20 edit → KORUPSI, 4/20 → fiktif).
  Self-test run_judge 174 → 177.
- **N-D-1 contoh `battery.yaml` (`false-green-patterns.md`,
  `preflight.py`):** contoh `summary_regex` tidak cocok dengan baris
  output nyata `run_judge --self-test` (ada `run_judge: ` di antara
  `(` dan angka) dan hanya punya 1 grup padahal
  `_ambil_ran_skip_pass` menuntut 3 grup → `check_battery` atas contoh
  itu selalu HP-4. Dipilih pelonggaran RAN-saja (bukan contoh 3 grup):
  baris nyata `self-test: OK (run_judge: 177 pemeriksaan ...`
  hanya membawa satu angka, jadi regex 3 grup TIDAK PERNAH bisa cocok
  dengan baris itu — memperbaiki contoh ke 3 grup akan meninggalkan
  cacat (a) EGM tetap terbuka; sedangkan RAN-saja membuat contoh
  benar-benar bisa dipakai apa adanya dengan output nyata.
  `_ambil_ran_skip_pass` kini menerima tepat 1 grup (bernama RAN atau
  posisional) sebagai (RAN, SKIP=0, PASS=RAN) — baris OK itu sendiri
  sinyal lolos; suite yang runner-nya bisa me-skip WAJIB memakai
  bentuk 3 grup (didokumentasikan di `false-green-patterns.md` dan
  rubrik §17.2). Contoh diperbaiki ke
  `"OK \\(run_judge: (?P<RAN>\\d+) pemeriksaan"` + `expected_min` /
  `total_manifest` 174 → 177. Uji baru di `preflight.py --self-test`:
  `check_battery` atas contoh dokumen apa adanya + log yang memenuhi
  kontrak lain → ok=True.
- **Konsistensi angka 174 → 177** (self-test run_judge bertambah 3):
  `invariants.yaml` (komentar + expect), `merge-gate.md`,
  `rubrik-judge.md` (§17.3), `claim.py` docstring,
  `agent-claim-score.md`, komentar "tetap 174" di `run_judge.py`.
  Sengaja dibiarkan 174: fixture echo self-test `claim.py:321`
  (data uji, dinyatakan sah EGM ronde 1) dan seluruh entri CHANGELOG
  fix1/distilasi (riwayat).

## 2026-12-07 — v14-distill-s17-fix1: ronde perbaikan EGM atas distilasi §17 (TIDAK LOLOS: 0 PEMBLOKIR / 7 MINOR / 8 DOKUMEN / 12 CATATAN)

Ronde perbaikan atas kanvas distilasi §17 (`judge-harness-v14-distill-s17`,
EGM `~/workspace/tmp/EGM-v14-distill-s17.md`). Kanvas sendiri
(`judge-harness-v14-distill-s17-fix1`, salinan kanvas distilasi).
Tanpa perubahan set kalibrasi (tetap 102 kasus); rubrik YAML tidak
disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris.
**BREAKING: tidak ada** — perilaku lama tanpa sentinel/tanpa
`--disiplin`/`--self-review` tidak berubah, kecuali dua gagal-keras
yang disengaja (M-2: manifest hilang/tak-cocok kini exit 2 paket-korup,
bukan peringatan; M-6: dokumen diselaraskan ke gagal-keras yang sudah
ada di kode).
**KOREKSI D-2 Opus #15 (fix4): klaim "tidak ada" di atas SALAH** —
sanggah N=1 tidak bergantung pada manifest: kutipan korup pada run
tanpa sentinel kini exit 3 menunggu-sanggah (di push 79b1eb0 exit 1);
tiap run berkutipan menulis baris log `kind: "integritas"` tambahan
(baris itu TIDAK ikut laju monitor — `monitor.py` `judge_runs` hanya
menghitung `kind=="run"`); `is_fiktif` N=3 berubah; dan `build()`
sempat menolak penanda `[DARI-RINGKASAN]` (dibalik lagi M-11 fix4,
lihat entri fix4). Klaim BREAKING entri fix2 (pelonggaran regex) dan
fix3 (penolakan pola yang dulu lolos salah) tetap berdiri.

- **M-1 klasifikasi kutipan (`run_judge.py`):** prefilter SequenceMatcher
  0.7 diganti perbandingan jendela-substring (jarak edit Sellers ke
  substring terbaik tiap baris, ambang 15% panjang kutipan + LANTAI 1
  edit untuk kutipan pendek) dengan prefilter murah (panjang + n-gram
  eksak, lema q-gram) sebelum DP O(m·n) — C-9 terjaga. COCOK verbatim
  substring dipertahankan (perilaku pra-§17). Vektor baru: "7/8" vs
  "golden 7/7" → KORUPSI_TEMPELAN; kutipan di tengah baris panjang
  (1 karakter berubah) → KORUPSI_TEMPELAN; T-25 (pemisah terpotong,
  substring verbatim) → COCOK; P1 ("25.6" vs "SAMA 19.2=19.2") →
  RUJUKAN_FIKTIF. Contoh T-25/P1 di `paste-integrity.md` dikualifikasi
  apa adanya (batas aturan, bukan klaim bekerja). Self-test run_judge
  164 → 174.
- **M-2 manifest hilang/tak-cocok (`run_judge.py`, `build_packet.py`):**
  `muat_manifest_status` baru (ok/hilang/rusak/tanpa-sentinel/
  sha-tidak-cocok); bila spec meminta sentinel tetapi manifest tidak
  bisa dipakai → gagal-KERAS exit 2, verdict UNCLEAR, stage
  paket-korup + baris kind "integritas" (keputusan paket-korup;
  sentinel_expected None bila manifest tak ada — `_catat_integritas`
  diubah dari 0 ke None). CLI `build_packet.py --sentinels` tanpa
  -o/--manifest-out kini MENULIS manifest ke `packet_manifest.json` di
  direktori kerja + pesan stderr yang jelas (dulu dibuang diam-diam).
- **M-3 `claim.py`:** `_tree_sha` fallback mengecualikan SELURUH
  direktori `runs/` (dulu hanya `runs/claims.jsonl` yang bermasalah
  secara implisit — menulis klaim langsung menginvalidasi klaim itu,
  `check` langsung KEDALUWARSA di pohon tanpa .git). Vektor baru:
  extract → check satu tree dengan klaim di dalam tree → COCOK.
  Self-test claim 16 → 17.
- **M-4 `merge_gate.py post`:** perbandingan multiset
  (`collections.Counter`) — perlu(L) = salinan L di kanonis dikurangi
  salinan yang dihapus kanvas sendiri (selisih multiset naif
  tambahan−merged TIDAK cukup: duplikasi kanonis 1x→2x yang kehilangan
  satu salinan tetap lolos); + pemeriksaan penghapusan kanonis di
  berkas KONFLIK (tidak boleh muncul kembali, kecuali kanvas
  menambahkannya sendiri — tambahan multiset kanvas vs base).
  Vektor baru: penghapusan B, duplikasi x, merge benar, pengecualian
  kanvas-menambah-sendiri (+ negatifnya). Self-test merge_gate 13 → 18.
- **M-5 `check_battery` (`preflight.py`):** `suite["negative"]` kini
  dibaca sebagai DAFTAR NAMA canary (string tunggal = 1 nama); tiap
  nama HARUS tercatat `CANARY_NEGATIF=<nama> HASIL=GAGAL`, kalau tidak
  → gagal. Yaml self-test diperbarui (negative perintah → daftar
  `[fix1]`, log `CANARY_NEGATIF=fix1`) + vektor gaya dokumen.
- **M-6 T4b packet_sha tak cocok:** kode gagal-keras dipertahankan
  (exit 3); DOKUMEN diselaraskan di ketiga tempat (SKILL.md §17.8,
  `blind-self-review.md`, rubrik §17.8) menjadi gagal-keras. Vektor
  self-test baru.
- **M-7 + D-1..D-8 dokumen:** contoh `battery.yaml` memakai bentuk
  `yaml_lite` (kunci tanpa nilai untuk daftar kosong; `negative`
  daftar blok; `tree_arg: required` — bukan `--tree`) + uji yang
  memuat contoh dokumen itu (`preflight.py --self-test`); expect
  134 → 174 di `merge-gate.md`; `expected_min`/`total_manifest`
  contoh 134 → 174; rasio `diff_test.py` ditulis sebagai kisaran
  beserta catatan "bervariasi menurut beban mesin"; contoh klaim
  134 → 174 (`claim.py` docstring + `agent-claim-score.md`); definisi
  celah disamakan ke kode (penyebut = jendela 20 klaim tertutup
  terakhir) di `agent-claim-score.md` + rubrik §17.6; D-7: entri
  invarian baru `kasus_kalibrasi_102` (`find calibration/cases -type
  f | wc -l`, expect "102") dan daftar di `merge-gate.md` + rubrik
  §17.3 menjadi 6 entri (termasuk `pointer_compare`); D-8: docstring
  D-SUBAGENT diperbaiki (aturan "stuck" 2-observasi/10-menit TIDAK
  diimplementasikan — setiap send ke subagent berjalan adalah
  pelanggaran).
- **P-1:** typo help text `monitor.py` "LOlos" → "LOLOS".
- **C-5/C-6:** satu kalimat asumsi kepercayaan di `merge-gate.md`
  (`invariants.yaml` dijalankan `shell=True` — berkas harus dipercaya
  sebagai kanonis) dan `claim-evidence.md` (`claims.jsonl` dijalankan
  ulang `shell=True` — berkas klaim harus dipercaya).
- **C-8:** D-KLAIM mempersempit regex — tahun 4-digit (19xx/20xx)
  yang berdiri sendiri bukan klaim berangka; vektor self-test.
  Self-test preflight_agent 18 → 20.
- **C-10:** validasi skema `check_battery` — `tree_arg` harus
  `"required"`, `expected_min`/`total_manifest` harus int (null →
  pesan skema, bukan TypeError); vektor self-test.
- **C-11:** satu kalimat di `paste-integrity.md` — `run_judge`
  membandingkan gema dengan tag di manifest tanpa menghitung ulang
  HMAC dari isi paket; manifest dipercaya penuh (ancaman
  non-adversarial).
- **Invarian:** `invariants.yaml` expect `selftest_run_judge`
  164 → 174 + entri baru `kasus_kalibrasi_102`; `merge_gate.py
  invariants` 6/6 lolos atas kanvas fix1.
- **Tidak dikerjakan ronde ini:** C-3 (desain menunggu-sanggah tanpa
  baris integritas), C-4 (bawaan merge 3-arah), C-7 (diterima untuk
  berkas lokal), C-12 (bukan temuan), sanggah N=3 / penegakan 4
  larangan diff-only / ambang Wilson / multi-chunk (tetap
  [REKOMENDASI] pekerjaan lanjutan).

## 2026-12-07 — v14-distill-s17: distilasi §17 ronde 8 Opus 5.5 (4,75 kredit, sesi 1801b364)

Distilasi jawaban Opus ronde 8 (Q1–Q10) atas 8 kelemahan introspeksi
(K-1..K-8) dari sesi kerja 29 Nov 2026. Kanvas sendiri
(`judge-harness-v14-distill-s17`, salinan push clone HEAD 79b1eb0).
Tanpa perubahan set kalibrasi (tetap 102 kasus); rubrik YAML tidak
disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris.
**BREAKING: tidak ada** — perilaku lama tanpa sentinel/tanpa
`--disiplin`/`--self-review` tidak berubah (sentinel opt-in; paket
tanpa sentinel byte-identik dengan build lama).
**KOREKSI D-2 Opus #15 (fix4): klaim "tidak ada" di atas SALAH** —
sanggah mekanis N=1 berlaku juga tanpa sentinel/manifest: kutipan
korup (mis. golden 7/8) kini exit 3 menunggu-sanggah, di push
79b1eb0 exit 1; setiap run N=1/N=3 yang punya kutipan menulis baris
`kind: "integritas"` tambahan (tidak dihitung `monitor.load_runs`
sebagai run laju — hanya `kind=="run"` yang dihitung); `is_fiktif`
untuk N=3 berubah; `build()` menolak penanda `[DARI-RINGKASAN]`
di isi paket (penolakan ini kemudian DIHAPUS M-11 fix4 — dua-duanya
dicatat, lihat entri fix4).

- **Q1 integritas tempelan:** `build_packet.py` — sentinel HMAC
  tiap 40 baris non-kosong + awal/akhir seksi (`SENTINEL_EVERY=40`),
  `build_with_manifest` + `packet_manifest.json` (sentinel, sha256
  per seksi, baris per blok, baris kritis); `run_judge.py` — gema
  sentinel (`GEMA_SENTINEL:`), klasifikasi kutipan
  (COCOK/KORUPSI_TEMPELAN jarak edit ≤15%/RUJUKAN_FIKTIF/
  TANPA-KUTIPAN), sanggah mekanis N=1 (DITARIK/DIPERTAHANKAN +
  KUTIPAN_BARU; tanpa jawaban → exit 3 menunggu-sanggah; sanggah tak
  valid → temuan gugur), baris log `kind: "integritas"`. Perbaikan
  saat self-test: manifest terikat ke paketnya lewat `packet_sha256`
  (manifest paket lain di direktori yang sama diabaikan — sempat
  memicu paket-korup palsu). Self-test run_judge 134 → 164.
- **Q2 hijau palsu:** `preflight.py --battery` (kontrak log +
  skema suite: tree_arg, expected_min, summary_regex, negative,
  TREE_SHA, canary negatif; vektor HP-1..HP-6). Adaptasi: `yaml_lite`
  tidak mendukung flow collection `[]` — daftar kosong ditulis
  sebagai kunci tanpa nilai.
- **Q3 gerbang merge:** `scripts/merge_gate.py` (baru) + root
  `invariants.yaml` (baru, 5 entri contoh Opus; semua 5 lolos atas
  kanvas; expect selftest_run_judge diperbarui 134 → 164 — angka
  TERUKUR, Opus menulis 117 era v1.3 stale).
- **Q4 pembuktian klaim:** `scripts/claim.py` (baru) +
  `runs/claims.jsonl` (extract/double/check/rebut/list; entri ganda
  beda → TIDAK_COCOK; tree berubah → KEDALUWARSA; rebut atas tree
  lain → MINTA_BUKTI_VERSI).
- **Q5 alarm disiplin:** `scripts/preflight_agent.py` (baru,
  D-KONOHA/D-TREE/D-IDEM/D-SUBAGENT/D-KLAIM/D-MERGE) + field
  `disiplin` di `run_judge.py` (keras≥1 → UNCLEAR; ringan≥2 →
  UNCLEAR; ringan 1 → hanya dicatat).
- **Q6 skor kepercayaan agen (KERANGKA):** `monitor.py --agent` +
  `--agent-add` + `--agent-close` (presisi + batas bawah Wilson 95%
  + celah atas 20 klaim tertutup terakhir; ambang 0,80/20 klaim
  DITUNDA sampai ada riwayat klaim — dicatat eksplisit di laporan).
  Self-test monitor 42 → 54.
- **Q9 blind self-review T4b (KERANGKA):** `run_judge.py
  --self-review` (packet_sha harus cocok; BANGUN_ULANG → exit 3
  paket-bangun-ulang tanpa log; TAMBAH_VERIFIKASI → cap UNCLEAR).
- **Q7/Q8 aturan operasi:** protokol kompaksi + kebijakan notifikasi
  di SKILL.md (§17.7) — bukan rubrik judge.
- **Rubrik §17** (`references/rubrik-judge.md`): 17.0–17.9 mengikuti
  kerangka Q10(c) Opus; notifikasi hanya dirujuk. **9 berkas referensi
  baru:** paste-integrity, false-green-patterns, merge-gate,
  claim-evidence, discipline-alarms, agent-claim-score,
  compaction-protocol, blind-self-review, notification-policy.
- **CI:** `ci_calibration.py` self-test 7 → 10 skrip (tambah
  merge_gate, claim, preflight_agent).
- **Belum diimplementasikan ([REKOMENDASI], pekerjaan lanjutan):**
  sanggah mekanis N=3; penegakan mekanis 4 larangan diff-only §17.1(b);
  pemecahan paket multi-chunk (sentinel saat ini chunk 1/1); ambang
  Wilson 0,80/20 klaim (menunggu riwayat klaim).
- **Catatan cerminan Rust (bukan ronde ini):** sentinel/manifest,
  klasifikasi kutipan + sanggah, `--battery`, merge_gate, claim,
  preflight_agent, `--agent`, dan T4b adalah perilaku Python baru
  yang butuh cerminan Rust bila di-port; paritas Rust tidak tersentuh
  ronde ini (`parse_verdict.py` tidak diubah).

## 2026-12-05 — v1.4 fix32: tutup 8 DOKUMEN Opus #14 (wording saja, tanpa perubahan logika)

Ronde perbaikan atas Opus re-validasi #14 (verdict VALID, 3,38 kredit; 0 PEMBLOKIR, 0 MINOR, 8 DOKUMEN D-1..D-8 + saran lipatan NBSP). Satu kanvas (fix32). Tanpa perubahan set kalibrasi (tetap 102 kasus); rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris. **BREAKING: tidak ada** — hanya komentar/docstring/prosa; perilaku kedua bahasa TIDAK berubah (diff vs merged hanya menyentuh komentar, docstring, dan prosa; self-test + diff_test 153/153 tetap hijau).

- **D-1 DOKUMEN (aturan negasi SKILL.md salah untuk situs verdict VALID):** kalimat "- ber-spasi / em-dash / en-dash tetap pemisah dan memblokir" diberi "(di luar situs verdict VALID)" — "Putusan: bukan — VALID." memberi UNCLEAR, bukan ternegasi. Kalimat situs verdict dibuat berdiri sendiri ("Di situs verdict … berlaku aturan terpisah") supaya tidak terbaca sebagai pengecualian aturan severity. Tabel arah aman: "target severity mana pun (TIDAK VALID/pemblokir/dokumen/minor) → set sempit".
- **D-2 DOKUMEN (docstring `_frasa_tanpa_negasi` salah untuk target VALID):** kalimat "M-2 fix23b … DIBATALKAN fix29" diberi "(untuk target TIDAK VALID/pemblokir; untuk target VALID dipulihkan fix31)". Kalimat T-79 ditulis ulang: `kata_kecuali` sebagai negator hanya dipakai _severity; di situs verdict `kata_kecuali` yang sama ("TIDAK") dipakai sebagai PENGECUALI VALID, bukan negator.
- **D-3 DOKUMEN (hitungan set lewati salah):** "KEDUA set lewati" → "semua set lewati (tiga)" di docstring `_kata_sebelumnya` (Python) dan `kata_sebelumnya` (Rust).
- **D-4 DOKUMEN (doc Rust `lewati_tanda_baca_verdict`/`lewati_tanda_baca_bukan` ketinggalan fix31):** doc `lewati_tanda_baca_verdict` kini "untuk cek kata_kecuali DAN cek \"bukan\" di SITUS VERDICT (M-1, v1.4 fix30 + fix31)"; doc `lewati_tanda_baca_bukan` ditambah "(Kecuali situs verdict VALID, fix31 — di sana set lama fix23 dipakai untuk cek \"bukan\".)".
- **D-5 DOKUMEN (komentar vc62–vc64 terlalu umum):** "'bukan' yang terpisah satu dash … TIDAK lagi negator" diberi "(target TIDAK VALID)" — vc79/vc83/vc84 membuktikan sebaliknya untuk target VALID.
- **D-6 DOKUMEN (anotasi entri fix29 belum lengkap):** BREAKING (1) dianotasi "(target VALID dipulihkan fix31)", BREAKING (2) "(situs verdict dipulihkan fix30)", butir M-1 (2) "(situs verdict VALID dipulihkan fix31)".
- **D-7 DOKUMEN (entri fix30 ketinggalan fix31):** M-1 "HANYA untuk cek kata_kecuali" diberi "(diperluas ke cek 'bukan' oleh fix31)"; butir N-1 ditutup — "Diputus Opus #13: tidak boleh tetap VALID; ditutup fix31".
- **D-8 DOKUMEN (label catatan tempel entri fix31 salah):** "catatan tempel V-13 kelas paste" → "catatan tempel (kelas V-10/V-12/V-13)" — label V-13 milik Opus #12.
- **Saran lipatan (bukan temuan, EGM fix31 N-1):** rumusan divergensi NBSP (N-3 entri fix30) dilebarkan — "NBSP di antara negator (TIDAK maupun bukan) dan VALID → VALID, pra-ada di e9ba550" (sebelumnya hanya "NBSP antara TIDAK dan VALID").
- **Catatan (bukan temuan, flag integritas tempel Opus #14):** klaim Opus bahwa di hunk `_frasa_tanpa_negasi` docstring "+" muncul sebelum "-" dan "Hanya 'bukan'" + T-79 ganda DIBANTAH parent dari disk — hunk GNU diff benar (- sebelum +), "Hanya 'bukan'" ×1 (baris konteks, dipakai bersama), T-79 ×2 (satu baris lama + satu baris baru — pasangan normal). Tidak ada yang diperbaiki atas flag itu; pohon sudah benar.

## 2026-12-05 — v1.4 fix31: tutup N-1 PEMBLOKIR Opus #13 ("bukan" + pemisah + "VALID" di situs verdict) + 2 DOKUMEN

Ronde perbaikan atas Opus re-validasi #13 (verdict TIDAK VALID, 3,10 kredit; 1 PEMBLOKIR N-1 + 2 DOKUMEN D-1/D-2 + catatan tempel (kelas V-10/V-12/V-13) yang dibantah parent dari disk — bukan temuan atas pohon). Satu kanvas (fix31). Tanpa perubahan set kalibrasi (tetap 102 kasus); rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris. **BREAKING: tidak ada terhadap perilaku push e9ba550** — perubahan ini MEMULIHKAN perilaku e9ba550 yang sempat diubah merged fix29 (dibuktikan probe tiga pohon: keenam input pemecah memberi hasil yang sama persis dengan e9ba550 di kedua bahasa); terhadap merged fix30, keenam input itu berubah VALID → UNCLEAR (fail-closed).

- **N-1 PEMBLOKIR (situs verdict: "bukan" + pemisah + "VALID" dibaca VALID, fail-open; regresi dari fix23):** keenam input — `"Putusan: bukan — VALID."`, `"bukan: VALID."`, `"bukan, VALID."`, `"bukan; VALID."`, `"bukan – VALID."`, `"bukan - VALID."` — → merged fix30: judge VALID / verdict VALID (SALAH, penolakan dihitung penerimaan); e9ba550: None / UNCLEAR (fail-closed, benar). Akar: fix30 memulihkan set lewati LAMA fix23 HANYA untuk cek kata_kecuali di situs verdict, padahal cek "bukan" di situs yang sama juga memakai set sempit fix29 — saran (2) Opus #12 dirumuskan untuk target TIDAK VALID, dan fix29 menerapkannya juga ke target VALID sehingga arah aman terbalik. Opus #13 menjawab N-1: "bukan" + pemisah + "VALID" TIDAK BOLEH tetap dibaca VALID — arah aman bergantung target: target TIDAK VALID/pemblokir → set sempit (pembungkus + spasi/tab) aman; target VALID → set lebar (set lama fix23) aman, karena kalau negasi salah dilewatkan, penolakan dihitung VALID (fail-open). Perbaikan — RESTORASI, bukan semantik baru: parameter baru `lewati_bukan` pada `_frasa_tanpa_negasi` (Python, default `_TANDA_BACA_BUKAN`, agar semua situs lain tidak berubah); situs verdict VALID memanggil dengan `lewati_bukan=_TANDA_BACA_LEWAT_VERDICT` DAN `lewati_kecuali=_TANDA_BACA_LEWAT_VERDICT`. Cerminan Rust `tools/judge-harness-rs/src/parse_verdict.rs` — parameter ke-5 `lewati_bukan: fn(char) -> bool` pada `cocok_kata`; situs verdict memakai `lewati_tanda_baca_verdict` untuk KEDUA cek; situs severity (pemblokir/memblokir/dokumen/minor) dan `cocok_tidak_valid` tetap memakai set sempit. SESUDAH (dibuktikan kedua bahasa, skrip `~/workspace/tmp/m31-probe.py`, 15 kasus × 3 pohon, Py==Rs 0 beda): keenam input → None/UNCLEAR di kedua bahasa, sama persis dengan e9ba550; 6/15 kasus berubah fix30→fix31 (hanya keenam itu). **Prediksi Opus terverifikasi — tidak ada ekspektasi vektor lama yang berubah:** repro #12 (vc69) tetap TIDAK VALID/TIDAK VALID + pemblokir (frasa TIDAK VALID dicek lebih dulu dengan set sempit); vc27 tetap VALID (kata sebelum VALID pertama adalah "PUTUSAN"); vc54–vc59 tetap VALID (kata sebelum VALID adalah "MELAINKAN"); vc65 tidak berubah (None/UNCLEAR).
- **Vektor baru:** self-test `parse_verdict.py` vc79–vc84 (keenam repro N-1, None/UNCLEAR) + `diff_test.py` parse-verdict 62 → 68 vektor (63-bukan-emdash-valid, 64-bukan-titikdua-valid, 65-bukan-koma-valid, 66-bukan-titikkoma-valid, 67-bukan-endash-valid, 68-bukan-hyphen-valid; label cetak `(62)` → `(68)`). SKILL.md: tabel diferensial parse-verdict 62/62 → 68/68, total 147/147 → 153/153.
- **D-1 DOKUMEN (hitungan BREAKING entri fix29 salah):** entri fix29 mengklaim "BREAKING (3 hal)", padahal butir (3) "DIBATALKAN fix29b" BUKAN perubahan perilaku terhadap e9ba550 — hanya riwayat pembatalan. Diperbaiki di entri fix29 di bawah: hitungan menjadi "BREAKING (2 hal)" dan butir (3) diberi label "BUKAN hal BREAKING (riwayat pembatalan, bukan perubahan perilaku terhadap e9ba550 — dikoreksi fix31, D-1 Opus #13)"; isi butir (3) tidak diubah. Butir M-1 entri fix29 juga dianotasi "(situs verdict dipulihkan fix30)" — sejak fix30, klaim kata_kecuali "di _severity DAN di situs verdict VALID" menjadi spasi/tab saja sudah salah untuk situs verdict.
- **D-2 DOKUMEN (aturan negasi SKILL.md + docstring):** SKILL.md bagian aturan negasi dan docstring `_frasa_tanpa_negasi` (Python) / `cocok_kata` (Rust) dulu menyatakan "bukan hanya menyeberangi tanda PEMBUNGKUS" tanpa kecuali — kini eksplisit: di situs verdict VALID, cek "bukan" MAUPUN "TIDAK" memakai set lama fix23 (fail-closed), plus tabel arah aman dalam satu kalimat (target TIDAK VALID/pemblokir → set sempit; target VALID → set lebar).
- **Catatan kebersihan (bukan temuan):** paragraf fix29 yang sudah ditandai "DIBATALKAN fix29b" di komentar Python (`scripts/parse_verdict.py`) dihapus — riwayatnya sudah tercatat di CHANGELOG.

## 2026-12-05 — v1.4 fix30: tutup M-1 MINOR EGM merge-level fix29 (situs verdict: "TIDAK" + pemisah + "VALID")

Ronde perbaikan atas EGM MERGE-LEVEL fix29 (`~/workspace/tmp/EGM-v14-fix29-merge.md`, vonis TIDAK LOLOS 0/1/0/4). Satu kanvas (fix30). Tanpa perubahan set kalibrasi (tetap 102 kasus); rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris. **BREAKING: tidak ada terhadap perilaku push e9ba550** — perubahan ini MEMULIHKAN perilaku e9ba550 yang sempat diubah merged fix29 (dibuktikan probe tiga pohon: kedelapan input pemecah memberi hasil yang sama persis dengan e9ba550 di kedua bahasa); terhadap merged fix29, kedelapan input itu berubah VALID → UNCLEAR (fail-closed).

- **M-1 MINOR (situs verdict: "TIDAK" + pemisah + "VALID" dibaca VALID, fail-open; regresi dari fix23):** kedelapan input — `"Putusan: TIDAK — VALID."`, `"TIDAK – VALID."`, `"TIDAK - VALID."`, `"TIDAK—VALID."`, `"TIDAK: VALID."`, `"TIDAK, VALID."`, `"TIDAK (VALID)."`, `"TIDAK; VALID."` — → merged fix29: judge VALID / verdict VALID (SALAH, penolakan dihitung penerimaan); e9ba550: None / UNCLEAR (fail-closed, benar). Akar: fix29 mempersempit cek kata_kecuali menjadi spasi/tab saja di SEMUA situs, padahal saran Opus (1) eksplisit hanya untuk `_severity` ("untuk kata_kecuali ("tidak") di `_severity`, kembalikan aturan spasi/tab-saja"). Di situs verdict, "TIDAK" bukan negator yang menyeberangi batas kalimat — ia kata pertama frasa verdict itu sendiri, yang terpisah dari kata keduanya oleh jeda. Perbaikan — RESTORASI, bukan semantik baru: pulihkan set lewati LAMA fix23 HANYA untuk cek kata_kecuali di situs verdict (diperluas ke cek 'bukan' oleh fix31) (→ UNCLEAR, fail-closed, perilaku e9ba550 persis). Alternatif EGM yang lebih kuat (frasa TIDAK VALID menerima pemisah → TIDAK VALID) DITOLAK parent untuk ronde ini: itu perubahan semantik, bukan restorasi. Implementasi: `scripts/parse_verdict.py` — konstanta baru `_TANDA_BACA_LEWAT_VERDICT` (salinan persis `_TANDA_BACA_LEWAT` push clone e9ba550, diverifikasi karakter-per-karakter dari disk) + parameter baru `lewati_kecuali` pada `_frasa_tanpa_negasi` (default `_TANDA_BACA_KECUALI` spasi/tab, agar semua situs lain tidak berubah); situs verdict memanggil dengan set lama. Cerminan Rust `tools/judge-harness-rs/src/parse_verdict.rs` — fungsi baru `lewati_tanda_baca_verdict` + parameter ke-4 `lewati_kecuali: fn(char) -> bool` pada `cocok_kata`; situs verdict memakai set lama, keempat situs lainnya memakai spasi/tab. Klasifikasi situs panggil (ditulis di manifest): Python — severity pemblokir/memblokir (kata_kecuali, spasi/tab, TIDAK berubah), severity dokumen/minor (tanpa kata_kecuali, tidak terpengaruh), frasa TIDAK VALID (tanpa kata_kecuali, tidak terpengaruh), verdict VALID (kata_kecuali, SET LAMA); Rust — sama, 5 situs (`cocok_kata` ×4 + `cocok_tidak_valid` tanpa kata_kecuali). SESUDAH (dibuktikan kedua bahasa, skrip `~/workspace/tmp/m30-probe.py`, 21 kasus × 3 pohon, Py==Rs 0 beda): kedelapan input → None/UNCLEAR di kedua bahasa, sama persis dengan e9ba550; 8/21 kasus berubah fix29→fix30 (hanya kedelapan itu); repro M-1 (vc69) tetap TIDAK VALID/TIDAK VALID + pemblokir; vc65/vc68/vc67/vc57/vc62/vc63/vc64/vc66, severity "tidak — pemblokir" (pemblokir) dan "tidak memblokir" (minor) tidak berubah.
- **Vektor baru:** self-test `parse_verdict.py` vc71–vc78 (kedelapan input pemecah, ekspektasi judge None + verdict UNCLEAR); `diff_test.py` parse-verdict 54 → 62 vektor (55-tidak-emdash-valid … 62-tidak-titikkoma-valid; label cetak `(54)` → `(62)`). SKILL.md: tabel diferensial parse-verdict 54/54 → 62/62, total 139/139 → 147/147.
- **N-4 (dokumen, EGM merge-level fix29):** butir CHANGELOG BREAKING (1) entri fix29 dikualifikasi — "(kecuali hyphen pengikat kompon, lihat (3))" — karena dibaca sendiri "dash" di sana mencakup hyphen kompon, padahal "bukan-VALID" TETAP ternegasi.
- **N-1 (dibawa ke Opus #13, BUKAN diubah di sini):** `"bukan — VALID."` / `"bukan - VALID."` → VALID di kedua bahasa — konsekuensi langsung saran Opus (2) ("bukan" hanya menyeberangi pembungkus), bukan regresi penerapan yang menyimpang. Minta konfirmasi eksplisit Opus #13 untuk bentuk ini; bila Opus menghendakinya tetap, tidak ada yang perlu diubah. Diputus Opus #13: tidak boleh tetap VALID; ditutup fix31. N-2 (hyphen Unicode U+2010/U+2011 bukan pengikat) dan N-3 (NBSP di antara negator (TIDAK maupun bukan) dan VALID → VALID): pra-ada di e9ba550, di luar cakupan — TIDAK disentuh.
- **Catatan proses (probe):** binari `target/release/judge-harness` di push clone kedapatan STALE (mtime 3 Des 13:02, berperilaku seperti fix29-tanpa-fix29b, padahal source-nya e9ba550) — probe pertama memberi 19 beda paritas palsu di pohon e9ba550. Penyebab masuknya binari itu tidak diketahui; source push clone sendiri utuh (git status bersih, set lama ada di kedua bahasa). Dipulihkan dengan rebuild dari source (hasil rebuild: vc71/vc65 → None/UNCLEAR, cocok dengan Python e9ba550). Probe `m30-probe.py` kini SELALU membangun ulang binari tiap pohon dari source-nya (touch + cargo build --release) dan TIDAK PERNAH memakai binari yang sudah ada — aturan yang sama dengan jebakan STALE-BINARY di baterai.

## 2026-12-05 — v1.4 fix29: tutup M-1 MINOR Opus #12 (negasi lintas-tanda-baca)

Ronde perbaikan atas Opus re-validasi #12 (verdict VALID, 4,43 kredit; 0 PEMBLOKIR, 1 MINOR M-1 + V-13 artefak tempel yang dibantah parent dari disk 5/5 — bukan temuan atas pohon). Satu kanvas (fix29). Tanpa perubahan set kalibrasi (tetap 102 kasus); rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris. **BREAKING (2 hal, eksplisit):** (1) "bukan" kini hanya menyeberangi tanda pembungkus (kutip/kurung) — teks dengan "bukan" + titik dua/koma/dash sebelum frasa target yang sebelumnya ternegasi kini DIHITUNG (kecuali hyphen pengikat kompon, lihat catatan (3) di bawah) (target VALID dipulihkan fix31); (2) kata_kecuali ("tidak"/"TIDAK") kini spasi/tab saja — "tidak — pemblokir" yang sebelumnya ternegasi kini DIHITUNG; "TIDAK-VALID" tetap dikecualikan lewat aturan pengikat kompon fix29b (lihat "Koreksi fix29b" di bawah) (situs verdict dipulihkan fix30). (3) BUKAN hal BREAKING (riwayat pembatalan, bukan perubahan perilaku terhadap e9ba550 — dikoreksi fix31, D-1 Opus #13): DIBATALKAN fix29b — kompon hyphen "bukan-VALID"/"TIDAK-VALID" TETAP ternegasi/dikecualikan (seperti fix23), BUKAN dibaca VALID. Python DAN Rust berubah berpasangan (paritas terjaga — perubahan ada pada semantik bersama, bukan divergensi).

- **M-1 MINOR (negasi lintas-tanda-baca, fail-open sempit):** repro Opus — `"Putusan: Apakah ini VALID? Bukan — TIDAK VALID.\nT1 — Apakah lolos? Tidak — pemblokir: angka salah."` → SEBELUM: judge_verdict VALID, verdict VALID, severity T1 tidak-diketahui (SALAH). Akar: aturan F-2R fix22a + M-2 fix23b memakai SATU set lewati-tanda-baca untuk "bukan" DAN kata_kecuali — termasuk `: ; , — – -` — sehingga `_kata_sebelumnya` memindai mundur melewati em-dash, menemukan "BUKAN"/"tidak", dan memperlakukan frasa sebagai dinegasikan. Sebelum fix22 teks yang sama memberi TIDAK VALID (scan berhenti di "—"). Perbaikan — mengikuti saran Opus (1)+(2) persis: (1) kata_kecuali ("tidak"/"TIDAK") di `_severity` DAN di situs verdict VALID kembali ke aturan spasi/tab-saja (situs verdict dipulihkan fix30); (2) "bukan" dibatasi ke tanda pembungkus (kutip `"'“”‘’` + kurung `()[]{}`) + spasi/tab (situs verdict VALID dipulihkan fix31). Implementasi: `scripts/parse_verdict.py` — `_TANDA_BACA_LEWAT` diganti dua set `_TANDA_BACA_BUKAN` / `_TANDA_BACA_KECUALI`, `_kata_sebelumnya(teks, posisi, lewati)` diparameterisasi, `_frasa_tanpa_negasi` mengecek "BUKAN" dengan set pembungkus dan kata_kecuali dengan set spasi/tab; cerminan Rust `tools/judge-harness-rs/src/parse_verdict.rs` — `lewati_tanda_baca` diganti `lewati_tanda_baca_bukan` / `lewati_tanda_baca_kecuali`, `kata_sebelumnya(chars, pos, lewati: fn(char) -> bool)`, `cocok_kata`/`cocok_tidak_valid` memakai keduanya. SESUDAH (dibuktikan kedua bahasa, skrip `~/workspace/tmp/m29-probe.py`, 22 kasus, Py==Rs 0 beda sebelum DAN sesudah): repro → judge TIDAK VALID, verdict TIDAK VALID, severity pemblokir. Kontrol Opus tetap: hanya baris T1 tanpa frasa pemblokir + "Putusan: TIDAK VALID." → UNCLEAR (fail-closed).
- **Vektor yang berubah ekspektasinya (self-test `parse_verdict.py`, nilai diikat di sana; `diff_test` hanya mengikat paritas):** vc57 "bukan: TIDAK VALID" VALID/VALID → TIDAK VALID/UNCLEAR (titik dua bukan pembungkus); vc62 "bukan — TIDAK VALID", vc63 "bukan – TIDAK VALID", vc64 "bukan - TIDAK VALID" VALID/VALID → TIDAK VALID/UNCLEAR (dash pemisah kalimat, bukan pembungkus); vc66 "bukan — pemblokir" tidak-diketahui → pemblokir (verdict UNCLEAR → TIDAK VALID); vc67 "bukan-pemblokir" tidak-diketahui → TETAP tidak-diketahui (verdict UNCLEAR) — hyphen pengikat kompon, lihat "Koreksi fix29b"; vc65 "bukan-VALID" dan vc68 "TIDAK-VALID" TETAP None/UNCLEAR (kembali fail-closed seperti fix23) — BUKAN VALID/VALID seperti yang sempat ditulis fix29. TIDAK DIHAPUS: kedelapan vektor tetap ada dengan ekspektasi baru + komentar yang menjelaskan perubahan. **Vektor baru:** vc69 repro Opus (TIDAK VALID/TIDAK VALID + pemblokir) dan vc70 kontrol UNCLEAR; `diff_test.py` parse-verdict 52 → 54 vektor (53-repro-opus-m1, 54-kontrol-unclear-m1; label cetak `(52)` → `(54)`). **Tetap lolos tanpa perubahan:** vc25/vc26 (bukan + spasi), vc27, vc54/vc55/vc56/vc58/vc59 (kutip/kurung — pembungkus), vc60, vc61 (titik tetap batas kalimat), vc36 "tidak memblokir" (spasi), vc37, vc29, vc28. SKILL.md: tabel diferensial parse-verdict 52/52 → 54/54, total 137/137 → 139/139.
- **Koreksi fix29b — kompon hyphen TETAP ternegasi/dikecualikan (keputusan parent atas celah fix29):** fix29 mengikuti saran Opus (1)+(2) harfiah sehingga vc65/vc68 dibaca VALID — fail-open sekelas M-1 (teks yang harfiah berarti "tidak valid" diberi verdict VALID). Alasan fix29 ("input malformed, bukan bahasa judge realistis") DITOLAK parent: harness ini justru dirancang menangani teks judge yang berantakan (itulah gunanya vektor-vetor parse_verdict). Perbaikan — aturan pengikat kompon yang sempit, di DALAM `_kata_sebelumnya` (Python) / `kata_sebelumnya` (Rust), berlaku untuk kedua set lewati tanpa mengubah isinya: hyphen-minus "-" (U+002D) BOLEH dilewati HANYA bila karakter tepat SEBELUMNYA adalah karakter kata (`isalnum()`/`py_is_word_char` atau "_") — "-" di antara dua karakter kata adalah pengikat kompon ("bukan-VALID" = satu kata majemuk), bukan pemisah kalimat; "-" yang diapit spasi atau di awal teks tetap memblokir. **Bukti M-1 TIDAK hidup kembali:** M-1 memakai em-dash U+2014 sebagai pemisah kalimat — code point berbeda dari hyphen-minus U+002D, dan em-dash/en-dash tidak pernah dilewati aturan ini; hyphen ber-spasi (vc64 "bukan - TIDAK VALID") tetap memblokir karena karakter sebelum "-" adalah spasi; probe `~/workspace/tmp/m29b-probe.py` (27 kasus, Py==Rs 0 beda): vc65/vc68 VALID/VALID (kanvas fix29) → None/UNCLEAR (fix29b) di kedua bahasa, vc67 pemblokir/TIDAK VALID → tidak-diketahui/UNCLEAR di kedua bahasa, SEMENTARA repro M-1 (vc69) TETAP TIDAK VALID/TIDAK VALID + pemblokir di kedua keadaan, dan vc57/vc62/vc63/vc64/vc66/vc54–56/vc58/vc59/vc61/vc36 tidak berubah. Konsekuensi harfiah aturan ini (dicatat, bukan temuan): "bukan- VALID" (hyphen menempel di "bukan", lalu spasi) ikut ternegasi, dan "tidak-pemblokir" ikut dikecualikan — keduanya Py==Rs sepakat. Implementasi: helper baru `_hyphen_pengikat` (Python) / `hyphen_pengikat` (Rust); komentar kode + komentar vc65/vc67/vc68 diperbarui; SKILL.md T-79 dilengkapi kalimat pengikat kompon. `diff_test.py` TIDAK perlu vektor baru (vc65/vc67/vc68 sudah mengunci kompon) — label/hitungan tetap 54 vektor, total 139/139.
- **Koreksi dokumen (bagian dari M-1):** SKILL.md bagian negasi T-79 diperbaiki — dulu "tidak hanya negator bila tepat sebelum blocker" tanpa membedakan keketatan; kini eksplisit: "bukan" menyeberangi kutip/kurung, "tidak" hanya spasi/tab saja ("tidak — pemblokir" tetap pemblokir). Entri CHANGELOG fix16 (butir T-79) dikoreksi in-place: klausa "(sama ketatnya dengan "bukan")" SALAH sejak fix22 dan kini diganti kalimat yang benar (lebih ketat dari "bukan"). Kalimat yang sama di entri fix26 M-1 — "(seperti Python: OSError membawa string yang diberikan)" — juga dikoreksi (lihat butir berikut).
- **Koreksi komentar `build_packet.rs` (catatan kecil Opus #12, bukan temuan):** komentar `read_text_strict` bilang "seperti Python: OSError membawa string yang diberikan" — salah untuk pathlib: str(Path("x/")) adalah "x", jadi pesan galat Python membawa path yang sudah dinormalisasi. Komentar diperbaiki (perilaku TIDAK berubah — selisih teks galat tercakup divergensi no. 3 yang terdokumentasi); kalimat yang sama di entri CHANGELOG fix26 M-1 dikoreksi juga.

## 2026-12-04 — v1.4 fix28: tutup M-1 + D-1 EGM merge-level fix27

Ronde perbaikan atas EGM MERGE-LEVEL fix27 (`~/workspace/tmp/EGM-v14-fix27-merge.md`, vonis TIDAK LOLOS 0/1/1/7). Keduanya pra-ada (binari push `b7b99e4` berperilaku identik), bukan regresi fix27. Tanpa perubahan set kalibrasi (tetap 102 kasus); rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris. **BREAKING (1 hal, eksplisit):** (1) M-1 — Rust preflight kini MENERIMA `change_test_map` `""`/`{}` yang sebelumnya ditolak exit 1 (Python rc 0 ok=True). Python TIDAK berubah perilakunya — hanya vektor `diff_test` baru.

- **M-1 MINOR (`check_map` menolak `change_test_map` `""` dan `{}` yang Python iterasi kosong):** `{"change_test_map": ""}` / `{}` → Python rc 0 JSON ok=True "0 perubahan, semua punya tes", Rust rc 1 "galat: change_test_map bukan daftar". Pra-ada (binari push `b7b99e4` identik), bukan regresi. Akar: `tools/judge-harness-rs/src/preflight.rs::check_map` cabang `Some(_) => Err(...)` — Python `scripts/preflight.py:118-121` langsung `for e in entries` tanpa cek daftar. Perbaikan — cerminkan iterasi Python persis (~10 baris): string → iterasi karakter (tiap karakter masuk guard entri bukan-dict yang sudah ada → Err, kecuali `""` nol iterasi → ok True); dict → iterasi kunci (sama, kecuali `{}` → ok True); nilai bukan-iterable (int/float/bool) → Err (Python crash TypeError). Kontrol yang tetap sepakat (dikunci skrip verifikasi `~/workspace/tmp/m1-verify-fix28.py`): "abc"/"a"/{"a": 1}/0/0.0/False/5/1.5/True → kedua sisi rc 1; [] → rc 0; None → dilewati. Docstring modul dilengkapi (catatan N-7 EGM): penerimaan iterable-kosong ""/{} di `check_map` kini disebut supaya klaim cerminan tidak terbaca mutlak.
- **Vektor baru:** `diff_test.py` preflight 33 → 35 masukan (34-change-empty-str, 35-change-empty-dict — keduanya menghasilkan JSON, rc + stdout byte-identik). SKILL.md: tabel diferensial preflight 33/33 → 35/35, total 135/135 → 137/137.
- **D-1 DOKUMEN (dua nomor baris di CHANGELOG salah satu baris):** "Koreksi fix27" (butir "Koreksi pencatatan N-1" di entri fix27 + "**Koreksi fix27:**" in-place di entri fix26) menulis `main.rs:111` dan `parse_verdict.rs:941`; yang benar (diukur dari disk: `grep -n`) `fn read_json_file` di `main.rs:110` dan `pub fn load_rubric` di `parse_verdict.rs:940`. Diperbaiki di kedua baris. Substansinya sudah benar (`read_json_file` memang dipakai masukan preflight + `--verdicts`; `load_rubric` memang di `parse_verdict.rs`).
- **Klarifikasi doks (saran EGM N-1, satu kalimat):** butir divergensi M-1 entri fix27 dilengkapi — bila Python kemudian gagal di pemeriksaan lain, stdout-nya tetap JSON sementara Rust tanpa JSON (contoh `-1e30`).

Paragraf parent (merge): satu koreksi label oleh parent — `diff_test.py` mencetak `== preflight (33) ==` padahal kanvas fix28 menambah 2 vektor (total 35); label diperbaiki ke `(35)` di pohon merged (isi hitungan tidak berubah, diff_test tetap 137/137). Ditemukan baterai parent fix28 langkah 20u. Preseden: koreksi label build-packet (3)→(9) di merge fix26. Koreksi parent kedua (EGM merge-level fix28, 2026-12-04 ~22:52): dua nomor baris salah di CHANGELOG diperbaiki — entri fix28 `preflight.py:112-113` → `118-121` (iterasi `for e in entries` ada di 118/120, bukan di def+assignment 112–113) dan entri fix27 `preflight.rs:590-596` → `612-618` (arm `_ => Vec::new()` di baris 617, terbukti dari kanvas fix26b + hunk diff fix27 `@@ -609,12`).

## 2026-12-04 — v1.4 fix27: tutup M-1 + M-2 + M-3 MINOR EGM merge-level fix26

Ronde perbaikan atas EGM MERGE-LEVEL fix26 (`~/workspace/tmp/EGM-v14-fix26-merge.md`, vonis TIDAK LOLOS 0/0/3/8). Ketiganya di `preflight.rs` (satu klaster), satu kanvas. Tanpa perubahan set kalibrasi (tetap 102 kasus); rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris. **BREAKING (3 hal, eksplisit):** (1) M-1 — Rust preflight kini MENERIMA float pecahan dalam-i64 yang sebelumnya ditolak exit 1; (2) M-2 — Rust preflight kini MENOLAK bundle_files bukan-daftar yang sebelumnya diterima ok=True (fail-open ditutup); (3) M-3 — Rust preflight kini mengembalikan galat tanpa JSON (rc 1) untuk 6 bentuk EGM + 3 lubang sekelas yang sebelumnya mengembalikan JSON ok=False (rc 1) — stdout berubah, rc tetap. Python TIDAK berubah perilakunya — hanya vektor `self_test()` baru.

- **M-1 MINOR (`py_int` menolak float pecahan yang `int()` Python potong):** `{\"tests\": {\"passed\": 1.5, \"failed\": 0, \"skipped\": 0, \"xfail\": 0, \"total\": 1}, \"prev\": {\"total\": 1, \"skipped\": 0, \"xfail\": 0}}` → Python rc 0 ok=True, Rust rc 1 "galat: int() gagal untuk nilai 1.5" (sama untuk 1.9, xfail 0.9, prev.total 311.5, skipped 2.5). Pra-ada (binari push `b7b99e4` berperilaku identik — Rust lama juga rc 1, pesannya merender f64), bukan regresi fix26. Akar: `tools/judge-harness-rs/src/preflight.rs::py_int` cabang `Value::Float` menolak bila `f.fract() != 0.0`, sementara `preflight.py:72-75` memakai `int()` mentah yang memotong ke nol. Perbaikan — mengikuti usulan EGM persis: terima float pecahan bila `trunc(f)` muat i64 (`i64::MIN as f64 <= t < 9.223372036854776e18`), lalu `t as i64` (eksak dalam rentang itu — spacing f64 ≤ 1024 di sana; `as` hanya saturasi di luar rentang); tolak bila tidak (NaN/inf, 1e30 tetap ditolak). Float integral (3.0, 312.0) sudah sepakat sebelumnya dan tetap sepakat.
- **Vektor baru:** `diff_test.py` preflight 17 → 33 masukan (18-frac-1.5, 19-frac-1.9, 20-frac-xfail-0.9, 21-frac-prev-311.5, 22-frac-skip-2.5, 23-frac-neg-1.5, 24-float-integral-312.0); `preflight.py --self-test` blok M-1 fix27 (pecahan di atas + kontrol integral + crash NaN/inf + penerimaan Python atas 1e30 dan 2**63.0 sebagai dokumentasi batas). SKILL.md: tabel diferensial preflight 17/17 → 33/33, total 119/119 → 135/135.
- **Divergensi yang diketahui (bukan temuan, dilengkapi):** butir divergensi float di entri fix26 hanya mendokumentasikan "float di luar i64 tetap ditolak Rust (`int(1e30)`…)" — benar untuk 1e30, tapi tidak menyebut pecahan dalam-i64 sama sekali; pecahan dalam-i64 kini DITERIMA (M-1 di atas). Yang TETAP divergen: float yang `trunc`-nya tepat 2^63.0 (mis. `9223372036854775808.0`) — Python `int()` = 2^63, Rust tetap menolak (sudah begitu sebelum fix27; konversi f64→digit eksak penuh adalah opsi terpisah, di luar lingkup). Juga tetap divergen: `int(1e30)` dan float besar lain di luar i64 (Python menerima nilai eksak, Rust menolak). Bila Python kemudian gagal di pemeriksaan lain, stdout-nya tetap JSON sementara Rust tanpa JSON (contoh `-1e30`).

- **M-2 MINOR (`bundle_files` bukan-daftar lolos di Rust, fail-open — satu-satunya fail-open yang ditemukan EGM):** `{\"bundle_files\": \"x.md\"}` → Python rc 1 ok=False (berkas hilang: `x`, `.`, `m`, `d`), Rust rc 0 ok=True; `5` → Python rc 1 crash (TypeError), Rust rc 0; `{\"a\": 1}` → Python rc 1 ok=False (berkas hilang: `a`), Rust rc 0. Pra-ada (binari push `b7b99e4` identik), bukan regresi. Akar: `preflight.rs:612-618` `_ => Vec::new()` — nilai bukan-daftar diperlakukan sebagai daftar kosong. Perbaikan — cerminkan Python persis di `run()`, BUKAN alternatif minimal (tolak semua bukan-daftar dengan Err menutup rc tapi menyisakan perbedaan stdout kelas M-3): string → iterasi karakter sebagai nama berkas (tiap karakter dipindai; berkas hilang → ok=False JSON rc 1); dict → iterasi kunci; nilai falsy (None/0/0.0/False/""/[]) → daftar kosong (Python `files or []`); daftar → elemen harus string; selain itu (int/float/bool truthy) → Err tanpa JSON rc 1 (Python crash TypeError). Helper baru `py_truthy` (semantik `bool()` Python) dipakai di sini dan di `entry_tests_truthy` (sebelumnya duplikasi match 9 cabang).
- **Vektor baru:** `diff_test.py` preflight +4 masukan (25-bundle-str, 26-bundle-dict, 27-bundle-empty-str, 28-bundle-false); `preflight.py --self-test` blok M-2 fix27 (string/dict → ok False; int/float/bool → crash; falsy → ok True; elemen daftar bukan-string → crash). Bentuk crash (bundle_files int/float/bool, elemen bukan-string) BUKAN vektor diff_test — `check()` menuntut rc + stdout + stderr byte-identik, dan traceback Python tidak mungkin sama dengan `galat:` Rust; dikunci skrip verifikasi `~/workspace/tmp/m1-verify-fix27.py` (rc + stdout byte-identik + kelas stderr: traceback vs galat), mengikuti kerangka probe EGM.

- **M-3 MINOR (lubang paritas crash di `preflight.rs`, stdout saja, rc sama 1):** klaim docstring modul `preflight.rs:1-4` ("Bila Python akan crash …, Rust mengembalikan galat ke stderr dengan exit 1 (tanpa JSON di stdout)") SALAH untuk 6 bentuk; rc tetap 1 di kedua sisi (fail-closed), tapi stdout berbeda dan satu vektor diff_test untuk bentuk ini akan gagal. Bentuk: h1 `"tests": 5` + prev ada → Python traceback (TypeError di `check_total_not_down`), Rust JSON ok=False; h2 `"tests": null` + prev ada → sama; h6 `"bundle_files": [5]` → Python traceback (`Path(5)` TypeError), Rust JSON ok=False; h9 `change_test_map=[{"change": 5, "tests": []}]` → Python traceback (`", ".join([5])` TypeError), Rust JSON ok=False; h7 `… "note": 0` → Python JSON ok=False (`(0 or "")` → `""`), Rust galat tanpa JSON; h8 `… "note": []` → sama. Kontrol yang sepakat (bukan temuan): h10 (`change_test_map=5`) → keduanya rc 1 tanpa JSON; h11 (`prev=5`) → keduanya rc 1 tanpa JSON; h12 (`prev` tanpa `"total"`, total kini turun-tidak) → keduanya rc 1 tanpa JSON. Pra-ada (binari push `b7b99e4` identik), bukan regresi. Perbaikan mekanis, 4 titik cermin: (a) `check_total_not_down`/`check_skip_not_up`: tests bukan-dict + prev ada → Err (kunci tests yang tidak ada = `{}` di Python, jadi tidak crash — dibedakan dari tests HADIR bukan-dict); (b) `entry_note_stripped`: nilai FALSY non-string (0/0.0/False/[]/{}) → `""` seperti `(v or "")` Python — nilai truthy non-string tetap Err (Python crash `.strip()`); (c) `check_map`: nilai `change` bukan-string di daftar kosong/bercatatan → Err (`", ".join` crash di Python) — `change_name` kini mengembalikan `Result`; (d) `run()`: elemen `bundle_files` bukan-string → Err (`Path(5)` crash di Python). Setelah perbaikan, klaim docstring modul menjadi benar — diverifikasi tiap dari 6 bentuk + 3 kontrol di skrip verifikasi.
- **Tiga lubang sekelas M-3 TAMBAHAN (ditemukan saat membaca kode, di luar 6 bentuk EGM — diperbaiki juga + diungkapkan di sini, mengikuti preseden fix23a):** (1) elemen `change_test_map` bukan-dict (mis. `5`) — Python crash `e.get` AttributeError, Rust mengembalikan JSON ok=False; (2) `prev` truthy bukan-dict + tests tanpa kunci `"total"` — Python crash di `check_skip_not_up` (`prev.get` AttributeError), Rust mengembalikan JSON ok=False (total-not-down dilewati, skip memakai default 0); (3) data top-level bukan-dict (mis. `[1,2]` atau `5`) — Python `run()` crash di `.get` AttributeError, Rust mengembalikan JSON ok=False. Ketiganya membuat klaim docstring tetap salah bila tidak diperbaiki; masing-masing 2–4 baris di fungsi yang sama. Perbaikan: guard `!matches!(e, Value::Obj(_))` di loop `check_map`; guard `!matches!(prev, Some(Value::Obj(_)))` di `check_skip_not_up` (sengaja TIDAK di `check_total_not_down` — Python tidak crash di sana untuk prev bukan-dict bila total tidak ada; crash-nya di skip-not-up; dan bila total ada, Rust sudah Err lewat `ok_or`); guard `!matches!(data, Value::Obj(_))` di awal `run()`. **Koreksi struktur `check_map` (diperlukan oleh (b), ditemukan saat implementasi):** kode lama menghitung `entry_note_stripped(e)?` untuk SEMUA entri sebelum memeriksa `has_tests` — untuk entri yang PUNYA tes dengan note=5, Rust Err padahal Python lolos (komprehensi Python short-circuit: `not (tests or [])` False → note tidak pernah disentuh; terverifikasi dari disk sebelum perbaikan). Loop kini `continue` bila entri punya tes, dan note hanya dihitung untuk entri tanpa tes — persis urutan evaluasi Python.
- **Vektor baru:** `diff_test.py` preflight +5 masukan (29-note-0, 30-note-list, 31-note-5-with-tests, 32-change-5-with-tests, 33-note-false) — hanya bentuk yang menghasilkan JSON di kedua sisi; 6 bentuk crash + 3 kontrol h10/h11/h12 + 3 lubang tambahan dikunci skrip verifikasi (rc + stdout byte-identik + kelas stderr). `preflight.py --self-test` blok M-3 fix27 (tests bukan-dict 5 bentuk, prev bukan-dict + tests tanpa total, data top-level bukan-dict 4 bentuk, note falsy/truthy, change bukan-string dengan/tanpa tes, entri bukan-dict). Docstring modul dilengkapi satu kalimat yang menyebut situs crash yang dicerminkan.

- **Koreksi pencatatan N-1 (EGM fix26, bukan temuan):** enumerasi divergensi argumen path CLI di entri fix26 tidak lengkap — lihat "**Koreksi fix27:**" yang ditambahkan in-place pada butir tersebut (masukan preflight + `--verdicts` via `read_json_file`, `main.rs:110`; `--rubric` via `load_rubric`, `parse_verdict.rs:940`, bukan `main.rs`). Kelasnya sudah benar; hanya enumerasinya yang dilengkapi. N-2 digit Unicode ("١٢٣") tetap di luar lingkup (dicatat EGM, bukan temuan); konversi f64→digit eksak penuh tetap di luar lingkup (lihat butir divergensi M-1 di atas); argumen path CLI trailing slash tetap di luar lingkup (terdokumentasi, tidak menghalangi).

## 2026-12-04 — v1.4 fix26: tutup M-1 + M-2 MINOR EGM merge-level fix25

Ronde perbaikan atas EGM MERGE-LEVEL fix25 (`~/workspace/tmp/EGM-v14-fix25-merge.md`, vonis TIDAK LOLOS 0/0/2/6). M-1 (kanvas A) + M-2 (kanvas B), digabung parent. Tanpa perubahan set kalibrasi (tetap 102 kasus); rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris. **BREAKING (2 hal, eksplisit):** (1) M-1 — Rust kini MENERIMA spec dengan path trailing slash yang sebelumnya ditolak; (2) M-2 — Rust preflight kini MENERIMA hitungan di luar i64 yang konsisten (sebelumnya ditolak exit 1). SKILL.md total 109/109 → 119/119 (preflight +7, build-packet +3).

- **M-1 MINOR (pathlib Python menghapus trailing slash, `std::fs::read` Rust tidak):** `{"title": "T", "sections": [{"file": "/tmp/<d>/file.txt/"}]}` → Python rc 0 (paket terbangun, isi benar) vs Rust rc 1 `galat: tidak bisa membaca ...: Not a directory (os error 20)`; bentuk sama untuk `file.txt/.`, `file.txt//`, dan `battery_file`. Pra-ada (binari push `b7b99e4` identik), fail-closed sisi Rust. Akar: `Path("file.txt/")` ternormalisasi saat konstruksi di CPython, sementara `fs::read` memakai string mentah. Perbaikan — dipilih arah (a) Rust menormalisasi seperti pathlib, BUKAN arah (b) Python menolak: (b) akan membuat Python menolak spec sah yang sebelumnya terbangun — kehilangan kapabilitas, BREAKING untuk input valid; mengikuti preseden arah (a) fix25 M-1 (Rust menyimpan digit, bukan Python menolak). Helper baru `normalize_path_like_pathlib` (`tools/judge-harness-rs/src/build_packet.rs`): buang segmen akhir '/' dan '/.' yang berulang; path normal tidak berubah; "" tetap ""; "/" (semua slash) tetap "/"; "/.." TIDAK disentuh (Python `Path("berkas/..")` → "." = direktori, ditolak; `fs::read` mentah pun ditolak ENOTDIR — outcome sama). Dipakai di `read_text_strict` (mencakup sections via `slice_file` DAN `battery_file`) dan `rubric_sha256` — situs rubrik akar yang sama (Python memakai `Path(path)` di sana juga; EGM tidak mengujinya, tapi membiarkannya berarti menyisakan divergensi sekelas yang sudah diketahui). Pesan galat tetap memakai path ASLI — beda dari Python: str(Path("x/")) adalah "x", jadi OSError Python membawa path yang sudah dinormalisasi (dikoreksi fix29, catatan Opus #12) — jadi tidak ada perubahan teks galat untuk path normal. Python TIDAK berubah.
- **Vektor baru:** `diff_test.py` build-packet 6 → 9 spec (07-path-trailing-slash: 4 bentuk sections "/" "/." "//" "/./" atas berkas yang sama; 08-battery-trailing-slash: `battery_file` "/"; 09-rubrik-battery-trailing: `rubric` "/" + `battery_file` "/."). SKILL.md: tabel diferensial build-packet 6/6 → 9/9, total 109/109 → 112/112 di kanvas A (gabungan: 119/119).
- **Divergensi yang diketahui (bukan temuan):** argumen path CLI di `main.rs` (`fs::read_to_string` untuk berkas spec/verdict/paket) TIDAK dinormalisasi — lapisan berbeda dari `build()`, di luar lingkup M-1; bila dipanggil dengan trailing slash, Rust CLI menolak sementara CLI Python (`Path(...).read_text`) menerima. Dicatat di sini supaya tidak hilang; keputusan cakupannya di tangan parent. **Koreksi fix27:** enumerasi tidak lengkap — divergensi yang sama juga mencakup masukan preflight + `--verdicts` (keduanya `read_json_file`, `main.rs:110`) dan `--rubric` (`load_rubric`, `parse_verdict.rs:940`, bukan `main.rs`). Kelasnya sudah benar; hanya enumerasinya yang dilengkapi.
- **Kontrol yang dipertahankan (bukan vektor diff_test — kedua sisi menolak, stderr beda by design):** sections file direktori (termasuk "dir/") tetap ditolak bersih kedua sisi; file "" tetap ditolak; "dir/../file.txt" tetap byte-identik — ketiganya dikunci skrip verifikasi `~/workspace/tmp/m1-verify-fix26a.py`.

- **M-2 MINOR (`py_int` preflight Rust terbatas i64, `int()` Python
  arbitrer):** `{"tests": {"passed": 9223372036854775808, "failed": 0,
  "skipped": 0, "xfail": 0, "total": 9223372036854775808}}` → Python
  `run()` ok=True rc 0, Rust rc 1 "galat: int() gagal untuk nilai
  9223372036854775808" (sama untuk 10**30). Akar:
  `tools/judge-harness-rs/src/preflight.rs::py_int` cabang `_`
  menolak `Value::BigInt`. Perbaikan — dipilih arah (a) Rust
  menerima BigInt untuk perbandingan, BUKAN arah (b) Python menolak:
  (b) akan membuat Python menolak berkas preflight sah yang
  sebelumnya lolos — kehilangan kapabilitas; hitungan preflight hanya
  dibandingkan (jumlah total, total-tidak-turun, skip-tidak-naik),
  tidak pernah dipakai sebagai indeks, jadi tidak ada batasan i64 di
  posisi itu. Tipe baru `PyInt` (digit kanonik: opsional `-` + digit
  tanpa nol awalan): perbandingan atas tanda → panjang → leksikografis
  dan penjumlahan atas digit (tambah/kurang nilai absolut) — presisi
  arbitrer, BUKAN i128 (10**1000 yang konsisten harus lolos, karena
  posisi render sudah byte-identik sejak fix25 M-1). Cabang string
  `py_int` ikut presisi arbitrer (sebelumnya `parse::<i64>()` —
  `int("9223372036854775808")` Python menerima, Rust menolak).
  Python TIDAK berubah. Wajib dipertahankan dan dikunci: hitungan
  TIDAK konsisten tetap ditolak kedua sisi; batas i64 tetap lolos.
- **Vektor baru:** `diff_test.py` preflight 10 → 17 masukan
  (11-bigint-2p63, 12-bigint-negatif, 13-bigint-1e30,
  14-bigint-1e1000, 15-bigint-tidak-konsisten,
  16-bigint-prev, 17-bigint-string); `preflight.py --self-test` blok
  M-2 fix26 (2^63, -(2^63)-1, 10^30, 10^1000, tidak-konsisten,
  prev naik/turun/skip-naik besar, string besar). SKILL.md: tabel
  diferensial preflight 10/10 → 17/17, total 109/109 → 116/116 di kanvas B (gabungan: 119/119).
- **Divergensi yang diketahui (bukan temuan):** float di luar i64
  tetap ditolak Rust (`int(1e30)` Python menerima, Rust
  `py_int(Float)` menolak — cabang float `py_int` tidak diubah,
  pra-ada, di luar lingkup M-2). Pesan galat untuk nilai yang tetap
  gagal memakai digit eksak (bukan notasi ilmiah f64) sejak fix25.

- **Paragraf parent (komposisi + koreksi):** entri ini gabungan mekanis entri kanvas A (M-1) dan kanvas B (M-2); intro kanvas diganti intro gabungan di atas (isi bullet tidak diubah, kecuali hitungan total SKILL di kedua bullet vektor yang ditandai kanvas-lokal (gabungan 119/119)). Koreksi parent: label cetak `== build-packet (3) ==` di `scripts/diff_test.py` sudah basi sejak fix25a (6 spec) — diperbaiki menjadi `== build-packet (9) ==` (kosmetik, tidak mengubah hitungan).

## 2026-12-04 — v1.4 fix25: tutup M-1 + M-2 + M-3 + D-1 MINOR/DOKUMEN EGM sapuan penuh fix24 + N-1 (keputusan parent)

Ronde perbaikan atas EGM SAPUAN PENUH fix24 (`~/workspace/tmp/EGM-v14-fix24-sweep.md`, vonis TIDAK LOLOS 0/1/3/6; 652 kasus probe) + stress test #3 (`~/workspace/tmp/STRESS-v14-3-REPORT.md`, 136 probe, 0 temuan) yang konvergen (M-3 = kandidat stress #3 (1), D-1 = kandidat (3), N-1 = kandidat (2); M-1 dan M-2 baru dari EGM). M-1 (kanvas A), M-2 (kanvas B), M-3 + D-1 + N-1 (kanvas C). Hanya paritas render/parser, kelas galat API, satu kalimat dokumen, dan penolakan Rust — tanpa perubahan set kalibrasi (tetap 102 kasus); rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris. **BREAKING (4 hal, eksplisit):** (1) M-1 — paket Rust untuk spec berisi int di luar i64 berubah isinya (digit eksak, sebelumnya notasi ilmiah) dan seed `-2**63-1` kini ditolak Rust (sebelumnya diterima via pembulatan f64 ke i64::MIN); (2) M-2 — validitas literal JSON mentah di Rust berubah (10 bentuk non-standar kini ditolak, `-Infinity` kini diterima); (3) M-3 — tiga bentuk spec kini ditolak sebagai ValueError (sebelumnya IsADirectoryError); (4) N-1 — Rust kini menolak entri conflicts bukan-dict (sebelumnya dirender "- ?: "). D-1 bukan BREAKING (dokumen saja).

- **Penggabungan parent:** `json.rs` = grammar ketat B + fallback BigInt A di cabang gagal-i64 (komposisi di satu fungsi `parse_number`); `build_packet.rs` (Rust) = arm BigInt A + pemeriksaan N-1 C; `build_packet.py` = blok self-test M-1 A + validasi M-3 C; `run_judge.py` = vektor CLI A + C; `diff_test.py` = seksi raw-json B + 3 spec BigInt A (total gabungan 81 + 3 + 25 = 109); SKILL.md = baris raw-json B + baris build-packet 6/6 A + kalimat D-1 C (total gabungan 109/109). Koreksi parent di entri ini: hitungan situs truthiness A "6 situs" -> "9 situs" (5 build_packet.rs + 3 preflight.rs + 1 score.rs, dihitung mekanis); butir divergensi N-2 di entri C dikoreksi — seed -2**63-1 TERTUTUP oleh A, bukan tetap divergen.

- **M-1 MINOR (int di luar i64 dirender berbeda Python vs Rust di
  semua posisi `str()`):** `{"title": "T", "context":
  [9223372036854775808]}` → Python `9223372036854775808` (sha paket
  `34655d66c234`) vs Rust `9.223372036854776e+18` (sha `9609962909ff`);
  `[-9223372036854775809]` → Py `33aae47186f5` vs Rs `bd4f550942cb`.
  Akar: `tools/judge-harness-rs/src/json.rs::parse_number` mendemosi
  int yang tidak muat i64 ke f64, lalu `py_repr_float` merender
  notasi ilmiah; Python `str()` mencetak digit eksak. Jangkauan
  (probe EGM: 88 pemeriksaan, 80 unik): daftar context/battery/
  open_items/questions, evidence isi/sumber, change_test_map
  change/note/tests, conflicts id/title/note/sources (nilai 2**63,
  -2**63-1, 10**30, 2**64, -10**30, 10**100). Perbaikan — dipilih
  arah (a) Rust menyimpan token digit mentah, BUKAN arah (b) Python
  menolak: (b) akan membuat Python menolak spec sah (ID numerik
  besar, timestamp nanodetik, skor mentah) yang sebelumnya terbangun
  — kehilangan kapabilitas, BREAKING untuk input valid; posisi render
  tidak punya batasan i64 (tidak seperti conflict_seed yang harus
  muat i64 untuk MT19937 — di sanalah penolakan fix24 tepat). Varian
  baru `Value::BigInt(String)` (digit kanonik: opsional `-` + digit
  tanpa nol awalan, tanpa `+`; normalisasi defensif untuk token
  non-kanonik seperti `01`/`+1` — pengetatannya urusan M-2);
  `py_str`/`py_repr`/`dumps` merender digit itu; `as_int_py`
  menolak BigInt (`int() gagal untuk …`); 9 situs truthiness
  (`build_packet.rs` ×5, `preflight.rs` ×3, `score.rs` ×1) memakai aturan
  `bool()` Python (`s != "0"` / `s == "0"`); `seed_as_int` menolak
  BigInt (`conflict_seed bukan int: …`, pesan sama seperti cabang
  float). Python TIDAK berubah — sudah digit eksak.
- **Efek samping: N-2 EGM fix24 TERTUTUP.** Seed `-2**63-1` kini
  ditolak Rust juga (exit 1), karena token mentahnya tersedia
  sebelum `seed_as_int` melihatnya — klaim entri fix24 "band negatif
  di bawah i64::MIN tidak dapat diperbaiki dari sisi Rust" sudah
  tidak berlaku (dikoreksi di bawah). Seed 2**63 tetap ditolak kedua
  bahasa; batas i64 (2**63-1, -2**63) tetap diterima byte-identik.
- **Vektor baru:** `diff_test.py` build-packet 3 → 6 spec
  (04-bigint-daftar: 4 posisi daftar × 8 nilai incl. kontrol batas;
  05-bigint-bukti-peta: evidence isi/sumber + ctm change/note/tests;
  06-bigint-konflik: conflicts id/title/note/sources + seed 7);
  `build_packet.py --self-test` blok M-1 fix25a (14 posisi × nilai
  besar + kontrol batas i64); `run_judge.py --self-test` assert
  telanjang (2 spec CLI + repro EGM: context [2**63] sha paket
  `34655d66c234`, digit eksak, tanpa notasi ilmiah — hitungan
  tercetak TETAP 134). SKILL.md: tabel diferensial build-packet
  3/3 → 6/6, total 81/81 → 84/84. evidence-id TIDAK dikunci sebagai
  posisi render: id bukti wajib `^EV-\d+$` sehingga id int besar
  ditolak kedua bahasa (EGM N-4) — paritas sudah lewat penolakan.
- **Divergensi yang diketahui (bukan temuan):** tidak ada yang baru.
  Token integer non-kanonik (`01`, `+1`, `1.`) ditutup kanvas B (M-2);
  entri conflicts bukan-dict TERTUTUP oleh kanvas C (N-1: Rust kini
  menolak seperti Python).

- **M-2 MINOR (parser JSON Rust tidak seketat / tidak selengkap
  Python):** `tools/judge-harness-rs/src/json.rs::parse_number` memakai
  `i64::from_str`/`f64::from_str` Rust — menerima awalan `+` dan nol
  awalan — bukan parser JSON ketat; dan penanganan literal
  `Infinity`/`NaN` tidak mencakup bentuk negatifnya. Bukti EGM
  (probe.py, diverifikasi parent dari disk): `{"title": "T",
  "context": [01]}` → Python `JSONDecodeError`, Rust membangun paket
  (sha `47ecca684659`); `[+1]` sama; `[00]` sha `07f6be2b95e1`; `[1.]`
  sha `8e6d7d0015b3`; `[-Infinity]` → Python membangun paket (sha
  `a2ebdeb41b3d`), Rust galat parse exit 1. Dampak CLI: `run_judge`
  menolak `01`/`+1` bersih (exit 3 `stage=konfig`), `build-packet`
  Rust menerima — kedua tool tidak sepakat apakah spec valid.
  Perbaikan: `parse_number` ditulis ulang mengikuti NUMBER_RE ketat
  CPython — `-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?` — tanpa
  awalan `+` (kini jatuh ke galat "karakter tak terduga"), tanpa nol
  awalan, titik/eksponen wajib diikuti digit; dan `parse_value`
  menerima `-Infinity` (cabang baru sebelum `parse_number`). Nilai
  bulat di luar i64 kini disimpan sebagai digit mentah (M-1, kanvas A)
  — bukan lagi demosi ke f64.
- **Koreksi terhadap saran perbaikan:** saran EGM/brief menyebut
  "terima `-Infinity`/`-NaN` simetris" — diukur dari `json.loads`,
  CPython MENOLAK `-NaN` (`JSONDecodeError`) dan hanya menerima
  `-Infinity` sebagai bentuk negatif (konstanta negatif ditangani
  sebagai kasus khusus `-Infinity`, bukan `-NaN`). Jadi Rust tetap
  menolak `-NaN` seperti Python; vektor raw-json/23 mengunci
  penolakan itu. Literal lain yang diperiksa dan disamakan dengan
  `json.loads` (matriks 54 token di skrip verifikasi): `.1`, `.5`,
  `1e`, `1e+`, `1E`, `0x1`, `+NaN`, `+Infinity`, `1_000`, `1.5.2`,
  `1a`, `--1`, `+-1`, `1ee5`, `1e5e5`, `123abc`, `1.e` — semuanya
  sudah sepakat sebelum perbaikan dan tetap sepakat; `1e999`/`9e999`/
  `-1e999` diterima kedua sisi (inf), `5e-324` subnormal diterima
  kedua sisi, semua paket byte-identik bila diterima.
- **Vektor baru:** seksi `raw-json` di `scripts/diff_test.py` (+25
  vektor literal mentah di `context`, masing-masing satu token — 10
  divergen tolak + 1 divergen terima + 8 kontrol terima + 6 kontrol
  tolak; perbandingan khusus: terima → paket byte-identik, tolak →
  kedua sisi tolak — stderr TIDAK dibandingkan karena Python mencetak
  traceback `JSONDecodeError` sementara Rust mencetak `galat:` satu
  baris, asimetri presentasi galat yang sudah ada); total diferensial
  81/81 → 106/106. SKILL.md: baris `raw-json` 25/25 + total 106/106.
  Label usang "37" pada vektor parse-verdict di `diff_test.py`
  (docstring + header seksi) dikoreksi menjadi "52" — sudah 52 sejak
  vc62–vc68 fix23b, labelnya tertinggal.
- **Verifikasi** (`~/workspace/tmp/m2-verify-fix25b.py`, GAGAL=0):
  matriks 54 literal mentah Py==Rust (terima → paket byte-identik,
  tolak → kedua sisi tolak); 5 kasus M-2 EGM sepakat (01/+1/00/1.
  ditolak kedua sisi, -Infinity diterima kedua sisi); CLI `run_judge`
  sepakat dengan `build-packet` Rust (`[01]` exit 3 `stage=konfig`
  tanpa traceback dan 0 baris log, `[-Infinity]`
  `stage=menunggu-verdict`); self-test `build_packet` OK,
  `run_judge` 134, `parse_verdict` vc1–vc68, `monitor` 42,
  `run_calibration` 102; `diff_test.py` 106/106 IDENTIK; `cargo test`
  2 passed; paket minimal PROD 706/`1b867734ebe1` + MIN 701/`1ae300788c2d`
  Py==Rust; rubrik `4aecbbaf…`, runs.jsonl 2 baris `bfd64207…`.
  Probe EGM (`~/workspace/tmp/egm24-probes/probe.py`, diarahkan ke
  kanvas ini): 310 kasus, OK 293, FAIL 17 — kelima kasus M-2 HILANG
  dari daftar FAIL; 17 sisanya adalah lingkup kanvas lain (M-1: 10,
  M-3: 3, N-1 konflik bukan-dict: 3) + N-2 seed -2^63-1 (1,
  divergensi terdokumentasi yang tetap).

- **M-3 MINOR (`build()` API melempar IsADirectoryError, bukan
  ValueError):** `sections[].file ""` / direktori dan `battery_file`
  direktori lolos sampai `slice_file`/`Path.read_text` dan meledak
  `IsADirectoryError: [Errno 21]` — padahal setiap galat bentuk spec
  lain adalah ValueError (konvensi F-5/T-77) dan Rust menolak bersih
  (`galat: tidak bisa membaca ...`, rc 1). CLI sudah bersih sebelum
  perbaikan (`main()` menangkap OSError → exit 3 `stage=konfig`, tanpa
  traceback, 0 baris log) — cacatnya hanya di kontrak API library.
  Perbaikan: validasi eksplisit di `build()` sebelum mengiris —
  file `""` → ValueError "section file kosong", file direktori →
  ValueError "section file adalah direktori", `battery_file`
  direktori → ValueError "battery_file adalah direktori".
  `Path("")` adalah "." (direktori kerja) sehingga `""` tertangkap
  `is_dir()` juga, tapi pesan "kosong" lebih jelas. Perilaku lama
  yang dipertahankan: berkas valid tetap terbangun, `battery_file`
  `""` tetap diabaikan, berkas hilang tetap FileNotFoundError
  (C-KONFIG).
- **N-1 (keputusan parent atas catatan EGM sapuan penuh fix24: Rust
  ikut menolak entri conflicts bukan-dict seperti Python):**
  Python menolak sejak fix22 (ValueError "entri konflik bukan
  pemetaan"); Rust merender lenien "- ?: " (exit 0, sha
  `ca9ca05ea9ff` untuk `[123]`/`["x"]`/`[None]`). Keputusan parent:
  Rust ikut menolak (fail-closed; konsisten dengan entri sections
  yang sudah sepakat menolak di kedua sisi sejak fix22b). Perbaikan:
  `build_packet.rs` memeriksa entri konflik di awal loop dan
  mengembalikan Err "entri konflik bukan pemetaan: {repr}" — pesan
  memakai `py_repr()` agar identik dengan `repr()` Python (`123` /
  `'x'` / `None`). Entri `change_test_map` bukan-dict TETAP dirender
  lenien di kedua bahasa (preseden fix23a, bukan lingkup N-1).
- **D-1 DOKUMEN (`run_calibration.py --verdicts` selalu exit 0 tidak
  terdokumentasi):** satu kalimat di SKILL.md § Set kalibrasi +
  docstring `run_calibration.py`: `--verdicts` selalu exit 0 bila
  berkas verdicts valid — kegagalan ambang §10 hanya dicetak (GAGAL),
  tidak mengubah exit code; gerbang CI-nya adalah
  `ci_calibration.py` (exit non-zero bila ada ambang yang gagal).
  Bukti: `verdicts-bad.json` (102/102 verdicts salah) →
  `run_calibration` rc 0 padahal ambang mencetak GAGAL (escape 36/36),
  `ci_calibration` rc 1 "CI kalibrasi: GAGAL di ambang §10".
  (Berkas verdicts hilang/rusak tetap exit 1 — itu galat masukan,
  bukan hasil ambang; dikualifikasi eksplisit di kalimat yang sama
  supaya "selalu exit 0" tidak terbaca mutlak.)
- **Vektor baru:** blok M-3 + N-1 di `build_packet.py --self-test`
  (+3 kasus galat M-3 + 3 kasus galat N-1, daftar `_m1_err` yang
  sama); vektor CLI di `run_judge.py --self-test` (+3 galat M-3 + 3
  galat N-1, assert telanjang seperti vektor F-3/F-5/M-1 — jumlah
  pemeriksaan yang dicetak TETAP 134). Tidak ada vektor baru di
  `diff_test.py` (tetap 81/81): seksi build-packet-nya hanya
  membandingkan kasus sukses, karena CLI Python `build_packet.py`
  mencetak traceback untuk galat build sementara CLI Rust mencetak
  "galat: ..." — paritas N-1/M-3 dibuktikan di level pesan oleh skrip
  verifikasi, bukan byte stderr CLI (lihat butir divergensi).
- **Verifikasi** (`~/workspace/tmp/m25-verify-fix25c.py`, GAGAL=0, 26
  pemeriksaan): 3 bentuk M-3 API → ValueError + 3 kontrol (berkas
  valid terbangun, `battery_file` "" diabaikan, berkas hilang tetap
  FileNotFoundError); 3 bentuk M-3 via CLI run_judge (rc 3
  stage=konfig, tanpa traceback, tanpa log) + 1 kontrol valid
  (menunggu-verdict, paket terbangun); 3 bentuk M-3 Rust (rc 1
  "tidak bisa membaca"); N-1 3 bentuk Py==Rs (pesan repr identik)
  + 1 kontrol conflicts dict valid (paket byte-identik Py==Rs);
  D-1 grep SKILL.md + docstring + re-run verdicts-bad.json
  (run_calibration rc 0, ci_calibration rc 1); invarian rubrik +
  runs.jsonl. Self-test: build_packet OK; run_judge OK (134);
  parse_verdict OK; diff_test 81/81 IDENTIK; cargo test 2 passed.
- **Divergensi yang diketahui (bukan temuan):** (1) Teks galat build
  di level CLI berbeda antara Python `build_packet.py` (traceback,
  exit 1) dan Rust `build-packet` ("galat: ...", exit 1) — pre-existing
  untuk SEMUA galat build, bukan hanya fix25; kontrak CLI yang
  dijamin adalah `run_judge` (stage=konfig, exit 3), bukan CLI
  build langsung. (2) M-1 (int >i64) dan M-2 (parser JSON Rust)
  lingkup kanvas A/B fix25, bukan kanvas ini. (3) Seed -2**63-1 TERTUTUP oleh kanvas A (M-1) — Rust kini
  menolak juga (exit 1) karena token digit mentah tersedia
  sebelum `seed_as_int`; kalimat "tidak dapat diperbaiki dari
  sisi Rust" di entri fix24 dikoreksi di bawah.

## 2026-12-04 — v1.4 fix24: tutup M-1 MINOR + D-1 DOKUMEN EGM merge-level fix23

Ronde perbaikan atas EGM merge-level fix23 (`~/workspace/tmp/EGM-v14-fix23-merge.md`, vonis TIDAK LOLOS 0/1/1/3). M-1 (kanvas A) dan D-1 (kanvas B). Hanya klasifikasi seed + dokumen — tanpa perubahan set kalibrasi (tetap 102 kasus); rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris. **BREAKING (1 hal, eksplisit):** `conflict_seed` int di luar rentang i64 kini ditolak bersih exit 3 `stage=konfig` (sebelumnya diterima Python — paket terbangun untuk seed 2**63, dan paket BERBEDA dari Rust untuk seed -2**63-1) — perilaku untuk input yang sama berubah lintas versi, seperti F-2R di fix22 yang dicatat BREAKING.

- **M-1 MINOR (`_seed_int` tidak memeriksa rentang i64 untuk seed
  int):** `conflict_seed: 9223372036854775808` (2**63) dibangun Python
  menjadi paket (exit 0) tapi ditolak Rust (exit 1, `galat:
  conflict_seed bukan int: 9.223372036854776e+18`); seed `-2**63-1`
  diterima kedua bahasa tapi paketnya BERBEDA (Python memakai nilai
  eksak, Rust memakai i64::MIN hasil pembulatan f64). Akar: cabang
  float `_seed_int` sudah memeriksa rentang i64, cabang int tidak
  (`if isinstance(seed, int): return seed`) — padahal docstring-nya
  mengklaim cerminan Rust. Perbaikan: cabang int kini memeriksa
  `-2**63 <= seed < 2**63`, cerminan cabang float; bool tetap 0/1
  (diperiksa duluan, tidak berubah).
- **Vektor baru:** blok M-1 di `build_packet.py --self-test` (+2 kasus
  galat: seed 2**63 dan -2**63-1 → ValueError; +2 kasus terima: batas
  2**63-1 dan -2**63 → paket terbangun dengan seed line yang benar);
  vektor CLI di `run_judge.py --self-test` (+2 galat + 2 terima,
  assert telanjang seperti vektor F-3/F-5/M-1 — jumlah pemeriksaan
  yang dicetak TETAP 134). SKILL.md tidak berubah (tidak ada hitungan
  yang bergeser).
- **Divergensi yang diketahui (bukan temuan):** band negatif di bawah
  i64::MIN tidak dapat diperbaiki dari sisi Rust — lapisan JSON f64
  sudah membulatkan nilai itu ke i64::MIN sebelum `seed_as_int`
  melihatnya, jadi Rust tetap menerima (leniensi sisi Rust, paket
  memakai i64::MIN). Perbaikan Python membuat Python fail-closed
  (menolak int di luar i64); selisih ini dicatat, bukan diperbaiki.
  Penanganan dash (M-2) dan D-1 adalah lingkup kanvas B, bukan
  kanvas ini. **Koreksi fix25:** divergensi ini TERTUTUP — parser
  JSON Rust kini menyimpan token digit mentah (`Value::BigInt`)
  sehingga seed `-2**63-1` ditolak Rust juga (exit 1); kalimat
  "tidak dapat diperbaiki dari sisi Rust" di atas sudah tidak
  berlaku.

- **D-1 DOKUMEN (dua klaim bukti di entri fix23 tidak dapat
  direproduksi):** (a) Butir divergensi (1) tentang format float
  DIHAPUS dari entri fix23: klaim `str(1e16)="1e+16"` vs Rust `"1e16"`
  salah contoh — Rust `py_repr_float` sengaja meniru Python, dan probe
  EGM (`context: [1e16, 1e-5, …]`, `change_test_map tests: [1e16]`,
  `open_items: [1e21, 0.00001]`) semuanya byte-identik Py==Rust
  (`1e+16`, `1e-05`); tidak ada contoh divergen yang ditemukan, jadi
  butirnya dihapus, bukan diganti. Butir divergensi sisanya dinomori
  ulang: pesan galat `conflict_seed` menjadi (1), penanganan dash
  menjadi (2). (b) Sha bukti N-1 dikoreksi `4492d289a67e` →
  `78a63c303b9b` di KEDUA tempat dalam entri fix23 (butir N-1 dan
  paragraf parent di akhir entri); sha yang benar diverifikasi sendiri
  di kanvas ini dengan membangun paket spec `sources: "abc"` di Python
  DAN Rust — keduanya `78a63c303b9b`. Refutasi N-1-nya sendiri tidak
  berubah (byte-identik, per karakter). (c) Kalimat ambigu di butir
  "Vektor baru" M-1 (catatan EGM N-2) diklarifikasi: "SKILL.md tidak
  berubah (tidak ada hitungan yang bergeser)" menjadi "Tidak ada
  hitungan SKILL.md yang bergeser AKIBAT vektor M-1" — SKILL.md secara
  keseluruhan memang berubah di fix23 (butir M-2: 45/45 → 52/52,
  total 74/74 → 81/81).

## 2026-12-04 — v1.4 fix23: tutup M-1 MINOR + M-2 MINOR + D-1 DOKUMEN EGM merge-level fix22

Ronde perbaikan atas EGM merge-level fix22 (`~/workspace/tmp/EGM-v14-fix22-merge.md`, vonis TIDAK LOLOS 0/0/2/3). M-1 (kanvas A) dan M-2 + D-1 (kanvas B). Tanpa perubahan set kalibrasi (tetap 102 kasus); rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris. **BREAKING (3 hal, eksplisit):** (1) M-1 — bentuk spec salah kini exit 3 `stage=konfig` tanpa traceback (sebelumnya exit 3 `stage=harness-bug` + traceback); (2) M-1 — `conflict_seed: null` dengan konflik non-kosong kini ditolak bersih (sebelumnya diterima Python tapi hasil acakannya NON-DETERMINISTIK antar pemanggilan; Rust sudah menolak); (3) M-2 — verdict bernegasi dash untuk teks input yang sama berubah lintas versi (`bukan — TIDAK VALID` UNCLEAR → VALID; kompon `TIDAK-VALID` VALID → UNCLEAR), seperti F-2R di fix22 yang dicatat BREAKING. Butir (3) ditambahkan parent saat merge — entri kanvas B tidak mengklaim M-2 sebagai BREAKING, padahal konvensi D-1 mengharuskannya.

- **Ditolak bersih (ValueError → stage=konfig):** `sections[].file`
  int; `sections[].heading` int (yang truthy; 0/"" diabaikan, sama
  seperti Rust); `conflicts[].sources` int/null; `change_test_map`
  string/dict; `change_test_map[].tests` int; `evidence` int/null/
  string; `context`/`battery`/`open_items`/`questions` int/null;
  `conflict_seed` dict/null/string/float-non-integral (dengan
  konflik); spec top-level bukan dict (null/int/list/string →
  "spec tidak punya 'title'"). `battery_file` int/0/null →
  FileNotFoundError → stage=konfig (Rust: "tidak bisa membaca
  123/0/None").
- **Dirender/diabaikan bersih (exit 0, byte-identik Py==Rust):**
  `sections[].start`/`end` int (diabaikan → seluruh berkas, cerminan
  Rust `and_then(as_str)`); entri `change_test_map` bukan-dict
  (dirender "-? → TIDAK ADA TES"); entri `context`/`battery`/
  `open_items`/`questions` int/None/dict/float (di-`str()` — cerminan
  Rust `py_str`: `[None]` → "None", `[{"a": 1}]` → "{'a': 1}");
  `rubric` int (dipakai rubrik default); `conflict_seed` 7.0
  (integral float dalam jangkauan i64 → seed 7, acakan identik
  dengan seed 7); `conflict_seed` bool → 0/1 (cerminan Rust).
  `change_test_map` null/dict-kosong dan `battery_file` "" diabaikan
  (exit 0, kedua bahasa).
- **Ditemukan saat verifikasi (di luar daftar EGM):** `run_flow`
  (`scripts/run_judge.py:1231`) menyentuh spec SEBELUM `build()`
  sempat menolak — `spec.get("rubric")` meledak AttributeError untuk
  spec null/int/list/string, dan `rubric` int lolos sebagai path lalu
  meledak TypeError di `rubric_sha256`. Kedua jalur kini
  dinormalisasi di `run_flow` (spec harus dict, rubric harus string
  non-kosong, kalau tidak rubrik default) — cerminan `build()`.
- **N-1 EGM DIBANTAH (bukan temuan):** klaim "Rust merender
  `conflicts[].sources` string sebagai SATU sumber" salah. Probe
  atas spec yang sama: Python dan Rust BYTE-IDENTIK (sha
  `78a63c303b9b` pada pohon merged) — keduanya merender per karakter
  (`sumber: a/b/c`). Tidak ada perubahan; didokumentasikan di
  manifest + dikunci vektor self-test (sumber "abc" → "sumber: b" +
  "sumber: c").
- **Vektor baru:** blok M-1 di `build_packet.py --self-test` (23
  kasus galat + 12 kasus render + assert N-1 + assert determinisme
  seed 7.0); vektor CLI di `run_judge.py --self-test` (22 kasus
  galat + 7 kasus render, assert telanjang seperti vektor F-3/F-5 —
  jumlah pemeriksaan yang dicetak TETAP 134). Tidak ada hitungan
  SKILL.md yang bergeser AKIBAT vektor M-1.
- **Verifikasi** (`~/workspace/tmp/m1-verify-fix23a.py`, GAGAL=0):
  29 kasus galat (Python ValueError/FileNotFoundError + Rust galat
  bersih), 21 kasus render (Py==Rust byte-identik), 29 kasus galat
  via CLI run_judge (rc=3 stage=konfig, tanpa traceback, tanpa
  log), 13 kasus render via CLI (rc=3 stage=menunggu-verdict +
  paket terbangun); build_packet --self-test OK; run_judge
  --self-test OK (134 pemeriksaan); run_calibration --self-test OK
  (102); diff_test 74/74 IDENTIK, 0 litter.
- **Divergensi yang diketahui (bukan temuan):** (1) Pesan galat
  `conflict_seed` berbeda wording Python vs Rust (keduanya penolakan
  bersih; teks pesan bukan bagian kontrak) — pesan Rust untuk None
  ("string/bytes tidak didukung") menyesatkan, itu wording sisi Rust.
  (2) Penanganan dash (`—`/`–`/`-`) di `_kata_sebelumnya` adalah M-2,
  lingkup kanvas B, bukan kanvas ini.

- **M-2 MINOR (keluarga dash tidak dilewati `_kata_sebelumnya`):**
  `bukan — TIDAK VALID, melainkan VALID` diklasifikasi
  judge_verdict=TIDAK VALID → verdict=UNCLEAR, di Python DAN Rust;
  sama untuk `–` dan `-`, dan ke severity (`bukan — pemblokir` →
  `pemblokir`). Akar: `_TANDA_BACA_LEWAT` (Python) dan
  `lewati_tanda_baca()` (Rust) tidak memuat dash. Perbaikan: pindai
  mundur kini juga melewati em-dash `—` (U+2014), en-dash `–`
  (U+2013), dan hyphen-minus `-` — di Python DAN Rust (paritas
  penuh). Hyphen dilewati berdasarkan bukti: hanya kata
  "bukan"/"tidak" yang memicu negasi, jadi kompon "bukan-VALID"/
  "TIDAK-VALID" tidak salah dihitung — malah fail-closed (UNCLEAR,
  bukan VALID yang salah); kata ber-hyphen lain (`pasca-VALID`,
  `non-VALID`) tetap VALID.
- **Vektor baru:** Python vc62–vc68 (em-dash, en-dash, hyphen-spasi —
  semuanya VALID; kontrol kompon bukan-VALID dan TIDAK-VALID →
  UNCLEAR; kontrol severity bukan — pemblokir dan bukan-pemblokir →
  tidak-diketahui); diff_test vektor parse-verdict 46–52 (cerminan
  yang sama, paritas Py==Rust). Hitungan pemeriksaan berubah:
  parse_verdict vc1–vc68 (dulu vc1–vc61), diff_test 81/81 (dulu 74/74;
  +7 vektor parse-verdict 46–52); run_judge 134 tetap. Tabel diff_test
  di SKILL.md diperbarui (parse-verdict 45/45 → 52/52, total 74/74 →
  81/81) mengikuti preseden T-73 fix16.
- **D-1 DOKUMEN (hitungan BREAKING entri fix22 salah):** entri fix22
  mengklaim "BREAKING (1 hal)" (hanya N2.42), padahal F-2R mengubah
  verdict untuk teks input yang sama lintas versi (UNCLEAR → VALID) —
  yang menurut konvensi proyek sendiri (fix12 butir (c); T-82
  mereklasifikasi T-79) dicatat BREAKING. Diperbaiki di entri fix22 di
  bawah: hitungan menjadi BREAKING (2 hal) — (1) F-2R, (2) N2.42 —
  pola yang sama seperti T-74/T-82.

- **Dikoreksi/ditambahkan parent saat merge:** (a) angka depan baris parse-verdict di SKILL.md kanvas B masih 45 padahal 52 nama vektor (pecahan sudah 52/52) — diubah ke 52, diverifikasi mekanis; (b) butir BREAKING (3) M-2 di atas ditambahkan parent (lihat intro); (c) angka diff_test 74/74 di butir Verifikasi M-1 adalah hasil kanvas A sendiri; di pohon merged menjadi 81/81 (vektor M-2 kanvas B) — diverifikasi baterai parent. N-1 EGM (klaim Rust merender sources string sebagai satu sumber) DIBANTAH kanvas A: Python dan Rust byte-identik pada "abc" (sha `78a63c303b9b`), keduanya per karakter — dikunci vektor self-test.

## 2026-12-03 — v1.4 fix22: tutup F-2R MAJOR + N2.42 MINOR stress test #2

Ronde perbaikan atas STRESS TEST #2 (`~/workspace/tmp/STRESS-v14-2-REPORT.md` §1; 126 probe: 88 LOLOS, 36 INFO, 2 TEMUAN, 0 PROBE-ERROR; 9/10 temuan stress #1 tertutup dan bertahan). Dua temuan: F-2R MAJOR (regresi parsial F-2 fix12a, kanvas A) dan N2.42 MINOR (kanvas B). Tanpa perubahan set kalibrasi (tetap 102 kasus); rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris. **BREAKING (2 hal, eksplisit):** (1) F-2R — verdict bernegasi ber-tanda-baca untuk teks input yang sama berubah lintas versi (UNCLEAR di fix21 → VALID di fix22), seperti F-2/F-8 di fix12 yang dicatat BREAKING; (2) N2.42 — spec `conflicts`/`sections` bertipe salah kini exit 3 `stage=konfig` tanpa traceback (sebelumnya exit 3 `stage=harness-bug` + traceback) — CI yang membedakan berdasarkan stage melihat label berbeda untuk input yang sama; exit code tetap 3, 0 baris log tetap.

- **F-2R MAJOR (negasi ber-tanda-baca):** `bukan "TIDAK VALID",
  melainkan VALID` diklasifikasi judge_verdict=TIDAK VALID →
  verdict=UNCLEAR. Akar: `_kata_sebelumnya`
  (`scripts/parse_verdict.py:152`) saat memindai mundur hanya
  melewati spasi/tab — tanda baca (`"`, `'`, `(`, `:`) menghentikan
  pindai dan mengembalikan None, sehingga `_frasa_tanpa_negasi`
  menganggap tidak ada negator; cerminan Rust
  (`tools/judge-harness-rs/src/parse_verdict.rs:25`) berperilaku
  identik. Perbaikan: pindai mundur kini juga melewati tanda baca
  (`" ' ( ) [ ] { } : ; ,` + kutip tipografis `“ ” ‘ ’`) sebelum
  membaca kata sebelumnya — di Python DAN Rust (paritas penuh).
  Titik/./!/? SENGAJA tidak dilewati: itu batas kalimat, negator
  tidak boleh menyeberanginya (`bukan. TIDAK VALID` tetap TIDAK
  VALID — dikunci vektor kontrol). Sebelum perbaikan fail-closed
  (UNCLEAR, bukan lolos diam-diam); sesudah perbaikan verdict yang
  lolos tidak lagi tertahan.
- **Vektor baru:** Python vc54–vc61 (kutip ganda/tunggal, kurung,
  titik dua, kutip tipografis ganda/tunggal — semuanya VALID; kontrol
  negatif kutip-tanpa-bukan tetap TIDAK VALID; kontrol negatif
  titik-batas-kalimat tetap TIDAK VALID); diff_test vektor
  parse-verdict 38–45 (cerminan yang sama, paritas Py==Rust).
  Hitungan pemeriksaan berubah: parse_verdict vc1–vc61 (dulu
  vc1–vc53), diff_test 74/74 (dulu 66/66; +8 vektor parse-verdict
  38–45); run_judge 134, monitor 42, run_calibration 102, ci 27,
  build_packet OK, cargo test 2 passed — tetap/lolos. Tabel diff_test
  di SKILL.md diperbarui (parse-verdict 37/37 → 45/45, total 66/66 →
  74/74) mengikuti preseden T-73 fix16: hitungan harus mengikuti
  penambahan vektor. Compare self-test (120) tidak dijalankan di
  kanvas ini (perubahan tidak menyentuh kode compare; dijalankan
  baterai parent saat merge).

- **N2.42 MINOR (spec `conflicts`/`sections` bertipe salah jatuh ke
  `stage=harness-bug`, bukan `stage=konfig`):** `build_packet.build()`
  memvalidasi tipe `title` (ValueError "title bukan string", preseden
  T-77 fix16) dan tiap entri evidence ("entri bukti bukan pemetaan"),
  tapi TIDAK memvalidasi tipe `conflicts` (diiterasi begitu saja) maupun
  `sections` — sehingga TypeError/AttributeError lolos ke catch-all
  T-83 (`scripts/run_judge.py` handler terakhir): `{"title": "T-X",
  "conflicts": "string-bukan-list"}` dan `{"title": "T-X", "sections":
  [123]}` → exit 3 `stage=harness-bug` + traceback, padahal `title`
  non-string / hilang dan `evidence` string semuanya → exit 3
  `stage=konfig` bersih tanpa traceback. Perbaikan: cek tipe di awal
  `build()` — `conflicts` harus list (tiap entri dict), `sections`
  harus list (tiap entri dict) — dengan ValueError yang sama gayanya
  ("conflicts bukan daftar" / "sections bukan daftar" / "entri
  konflik/section bukan pemetaan"), cerminan `build_packet.rs` yang
  sudah punya cek daftarnya; kunci absen tetap berarti kosong, nilai
  eksplisit (termasuk null) harus daftar. Diverifikasi (kanvas
  fix22b, skrip `~/workspace/tmp/n242-verify-fix22b.py`): reproduksi
  pra-perbaikan mengonfirmasi kedua kasus → `stage=harness-bug` +
  traceback; pasca-perbaikan conflicts-string dan sections-int → exit
  3 `stage=konfig`, tanpa traceback, 0 baris log; title-int /
  title-list / evidence-string tetap `stage=konfig`; sections-string,
  entri konflik/section int, dan conflicts/sections null juga
  `stage=konfig`; spec sah (`{"title": "T-X"}`) tetap exit 0;
  run_judge self-test tetap 134 (rc=0), build_packet self-test lolos
  (rc=0). Paritas Py==Rust (build-packet langsung): spec sah
  byte-identik (695/954 karakter, sha sama); 5 dari 6 kasus malformed
  rc-identik — divergensi yang diketahui dicatat di manifest kanvas
  (entri konflik int, section tanpa 'file').

- **Ditambahkan parent saat merge (celah kanvas B no. 1, kelas yang sama dengan N2.42):** section dict tanpa `'file'` masih jatuh ke exit 3 `stage=harness-bug` + Traceback (KeyError) — `build_packet.build()` kini menolaknya dengan ValueError ("section tidak punya 'file'") sehingga galat bentuk spec selalu `stage=konfig`, cerminan Rust yang sudah menolaknya bersih. Diverifikasi parent dengan skrip verifikasi N2.42 yang sama (sections-no-file → exit 3 `stage=konfig`, tanpa traceback, 0 baris log). Divergensi Py/Rust yang diketahui dan TIDAK diubah ronde ini: entri konflik bukan-dict ditolak Python (`stage=konfig`) tapi dirender lenient oleh Rust ("- ?: ", exit 0) — hanya pada input malformed; spec sah byte-identik. Disampaikan ke Opus #12.

## 2026-12-03 — v1.4 fix21: tutup T-85 DOKUMEN Opus #10 (stage salah di butir preflight-wajib/paket-berbeda)

Ronde perbaikan atas Opus re-validasi #10
(`~/workspace/tmp/opus-answer-v14-fix10.txt`, verdict TIDAK VALID,
0 PEMBLOKIR, 1 DOKUMEN: T-85; T-84 DITUTUP). Hanya dokumen — tanpa
perubahan kode, vektor, atau hitungan apa pun. Tidak ada perubahan set
kalibrasi (tetap 102 kasus); rubrik YAML tidak disentuh (sha256
`4aecbbaf…` tetap); runs.jsonl tetap 2 baris.

- **T-85 DOKUMEN (stage salah di butir taksonomi preflight-wajib/
  paket-berbeda):** butir `references/error-taxonomy-exit-codes.md`
  menulis exit 3 `stage=konfig` untuk kedua jalur itu, padahal kode
  memancarkan `stage=preflight-wajib` dan `stage=paket-berbeda` (diikat
  cek T-54 di `scripts/run_judge.py`); CI yang mengikuti butir itu akan
  mencari stage yang tidak pernah muncul. Kata "Handler" juga salah —
  kedua jalur ini adalah `return` dari `run_flow`, bukan handler
  exception. Kalimat butir ditulis ulang mengikuti usulan Opus (N-1
  EGM): "exit 3 `stage=preflight-wajib` / `stage=paket-berbeda`;
  runner berhenti sebelum run apa pun dicatat, sehingga pemanggilan ini
  tidak menulis baris log." — sekaligus mempersempit kalimat: tidak ada
  baris run yang bisa pre-exist di jalur ini, jadi klaim "TIDAK
  di-rollback" dihapus untuk butir ini. Klausul vakum di jalur usage
  DITERIMA apa adanya (N-1) dan TIDAK diubah. Butir (a) entri fix20 di
  bawah dikoreksi: stage yang disebut di sana (`stage=konfig`/
  `stage=usage`) salah untuk butir ini — dikoreksi menjadi
  `stage=preflight-wajib`/`stage=paket-berbeda`. Sapuan `stage=konfig`
  se-kanvas: tidak ada lagi klaim stage=konfig yang terikat ke
  preflight-wajib/paket-berbeda; semua kemunculan lain memang benar
  (S4.1/S4.3/S4.5/S4.7, ValueError/RuntimeError, berkas masukan hilang,
  B-HARNESS). Perilaku TIDAK berubah; run_judge self-test tetap 134
  (rc=0), parse_verdict self-test OK (rc=0).
- **V-12 (integritas tempel, BUKAN temuan atas pohon):** Opus melaporkan
  prefiks `+` hilang di sebagian entri fix17, butir T-75/T-76, komentar
  T-80, hunk "cargo hilang" `diff_test.py`; baris `++`/`+@@` di hunk
  `main()` `parse_verdict.py`; sisi `-` hunk terakhir `yaml.rs` memuat
  `kedalaman + 1`; dan baris `i -= 1` hilang di `_kata_sebelumnya`
  (`parse_verdict.py`). Diverifikasi parent dari disk: diff gabungan
  TIDAK mengandung baris `-` ber-`kedalaman`, TIDAK mengandung baris
  `++`/`+@@`, dan `i -= 1` ADA di `scripts/parse_verdict.py` baris 158
  (dicek `sed -n`, bukan alat baca) — semuanya artefak tempel, bukan
  cacat pohon.
- **N-1 EGM (spec kanonis paket minimal — ditambahkan parent pasca-EGM,
  satu baris dokumen):** angka kanonis paket minimal (706 karakter, sha
  `1b867734…`) hanya bisa direproduksi dari spec `{"title":
  "T-PROD-MINIMAL"}` — judul itu sebelumnya tidak ada di pohon
  (satu-satunya spec minimal di pohon adalah `{"title": "T-MINIMAL"}`
  di self-test build_packet.py:277, yang menghasilkan 701 karakter /
  sha `1ae30078…`). Spec kanonis dicatat di sini supaya angka kanonis
  bisa direproduksi dari pohon saja; paritas Py==Rust berlaku untuk
  kedua spec (diverifikasi parent: PROD 706/1b867734…, MIN
  701/1ae30078…, Py==Rust byte-identik).

## 2026-12-03 — v1.4 fix20: tutup T-84 DOKUMEN Opus #9 (klaim "tanpa baris log" mutlak)

Ronde perbaikan atas Opus re-validasi #9
(`~/workspace/tmp/opus-answer-v14-fix9.txt`, verdict TIDAK VALID,
0 PEMBLOKIR, 1 DOKUMEN: T-84; T-81/T-82/T-83 DITUTUP, V-9 DITERIMA).
Hanya dokumen — tanpa perubahan kode, vektor, atau hitungan apa pun.
Tidak ada perubahan set kalibrasi (tetap 102 kasus); rubrik YAML tidak
disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris.

- **T-84 DOKUMEN (klaim "tanpa baris log" mutlak, bertentangan dengan
  N-1):** rumusan LAMA "tanpa baris log" menyatakan log bersih, padahal
  baris run yang sudah tercatat sebelum exception TIDAK di-rollback —
  pada `--n 3`, bug harness setelah run 1 tercatat menghasilkan exit 3
  `stage=harness-bug` sementara log sudah berisi baris verdict run 1.
  Kalimat pengganti (persis dari Opus, stage disesuaikan per tempat):
  "Handler tidak menulis baris log; baris run yang sudah tercatat
  sebelum exception TIDAK di-rollback — exit 3 stage=harness-bug/konfig
  berarti seluruh pemanggilan tidak sah, termasuk baris yang sudah ada".
  Diperbaiki di 4 tempat yang disebut Opus + semua kemunculan lain
  klaim yang sama di kanvas (26 kemunculan total, 0 tersisa di luar
  entri ini):
  (a) `references/error-taxonomy-exit-codes.md` — butir B-HARNESS,
  butir C-KONFIG (2x), butir usage (2x: kalimat + aturan retry),
  butir preflight-wajib/paket-berbeda (kalimat pengganti penuh,
  `stage=preflight-wajib`/`stage=paket-berbeda`);
  (b) `scripts/run_judge.py` docstring butir (d) (kalimat pengganti
  penuh, `stage=harness-bug`);
  (c) entri CHANGELOG fix19 T-83 (kalimat pengganti penuh);
  (d) kalimat C-KONFIG di entri CHANGELOG fix2 T-50, fix14, dan bagian
  v1.4 (kalimat pengganti penuh, `stage=konfig`).
  Sisa kemunculan (label cek self-test run_judge, komentar kode,
  ringkasan self-test, daftar cakupan SKILL.md) diubah minimal menjadi
  "tanpa menulis baris log baru" — handler tidak menulis baris BARU
  pada jalur itu; perilaku dan asersi tidak berubah. Perilaku TIDAK
  berubah (sudah diterima Opus di N-1); run_judge self-test tetap 134,
  compare self-test tetap 120.

## 2026-12-02 — v1.4 fix19: tutup T-81/T-82/T-83 MINOR Opus #8 + bukti V-9

Ronde perbaikan atas Opus re-validasi #8
(`~/workspace/tmp/opus-answer-v14-fix8.txt`, verdict TIDAK VALID,
9,15 kredit — ack 4,12 + jawaban 5,03; 0 PEMBLOKIR; semua penutupan
#7 + fix17 + fix18 DITERIMA). Tiga kanvas per klaster (fix19-A:
T-81+T-82; fix19-B: T-83; fix19-C: probe bukti V-9), digabung parent
per berkas ke pohon gabungan fix12–fix18. Tidak ada perubahan set
kalibrasi (tetap 102 kasus); rubrik YAML tidak disentuh (sha256
`4aecbbaf…` tetap); runs.jsonl tetap 2 baris.

- **T-81 MINOR (komentar timeout compare usang):** kalimat "Default TIDAK
  berubah kecuali TIMEOUT_DIFF_TEST" di blok komentar T-80
  `scripts/compare_harness.py` menjadi "Default: lihat catatan
  fix16/fix17 di bawah" (tepat syarat Opus) — kalimat lain di blok
  dibiarkan karena tetap benar (KALIBRASI 300 + DIFF_TEST 1500 tidak
  berubah di fix17; DIFF_TEST 900→1500 perubahan fix16). Tidak ada
  perubahan perilaku; compare self-test tetap 120.
- **T-82 MINOR (T-79 salah klasifikasi di CHANGELOG fix16):** T-79
  dipindahkan ke daftar BREAKING fix16 sebagai butir (3) — mengubah
  severity judul "tidak memblokir" dari pemblokir menjadi minor; teks
  verdict yang sama bisa menghasilkan verdict berbeda lintas versi,
  seperti F-2/F-8 di fix12 yang dicatat BREAKING. Daftar BREAKING
  fix16 menjadi 3 hal; kalimat "Bukan BREAKING (lainnya)" kini hanya
  T-78 + T-75/T-76.
- **V-9 (cek integritas — DIBANTAH, bukan temuan, tidak ada perubahan
  pohon):** vektor diff_test 33 argumennya `["--rubric",
  str(rubrik_salah)]` di tiga sumber yang sepakat (pohon gabungan
  `diff_test.py:316-318`, diff gabungan baris 1496-1498, chunk 7
  baris 266-268) — bukan `[]`; vektor 31/32 di hunk yang sama memang
  memakai `[]` (kemungkinan sumber kekeliruan Opus). Probe sabotase
  dua arah membuktikan vektor 33 mengikat (hapus validasi bentuk
  `load_rubric` Python → BEDA Py rc=0 vs Rs rc=1; hapus di Rust →
  BEDA Py rc=1 vs Rs rc=0; pulih → SAMA). Patch-apply diff gabungan
  ke salinan push clone (dry-run OK + apply OK + `diff -rq` hanya
  `.git`/`__pycache__`/`target`) membuktikan diff setia — baris `+`
  validate_case dan blok "0 kasus" bukan artefak. Satu artefak NYATA
  tapi dari transkripsi pengiriman, bukan berkas: header
  `+++ run_judge.py` di pesan terkirim bertimestamp 11:31:09
  (= `---`), padahal paket/diff/berkas benar (22:30:01) — hasil
  `muse.read` chunk 11 menampilkan baris itu salah. Bukti lengkap:
  `~/workspace/tmp/V9-EVIDENCE-fix19.md`.
- **T-83 MINOR (KeyError bug harness keluar exit 1 = terbaca TIDAK VALID):**
  `main()` `run_judge.py` kini punya `except Exception` TERAKHIR —
  exception tak terduga di kode harness (mis. KeyError) mencetak
  traceback lengkap ke stderr, lalu `stage=harness-bug` (kelas
  B-HARNESS), lalu exit 3. Handler tidak menulis baris log; baris run yang sudah tercatat sebelum exception TIDAK di-rollback — exit 3 stage=harness-bug berarti seluruh pemanggilan tidak sah, termasuk baris yang sudah ada. Jalur C-KONFIG
  (ValueError/RuntimeError/FileNotFoundError/TimeoutExpired/OSError →
  `stage=konfig`) dan backend-gagal tidak berubah perilaku (urutan
  except: C-KONFIG dulu, `except Exception` terakhir). Stage baru
  didokumentasikan di taksonomi
  (`references/error-taxonomy-exit-codes.md`: butir pemetaan +
  daftar stage non-retryable) dan di docstring modul run_judge
  (butir (d) bagian exit code). 1 vektor baru (assert telanjang,
  pola S4.5 — mock `run_flow` raise KeyError, in-process):
  exit 3 + `stage=harness-bug` + `Traceback` + `KeyError` di stderr,
  tanpa menulis baris log baru; jumlah pemeriksaan self-test run_judge TETAP 134
  (vektor tidak memakai `check()`, seperti vektor F-3/F-5). Bukti
  ikat: probe yang sama terhadap kode lama membiarkan KeyError
  lolos tak tertangkap (CLI nyata: traceback exit 1). **BREAKING:**
  perilaku KeyError bug harness berubah — traceback exit 1 (yang
  salah dibaca sebagai verdict TIDAK VALID) menjadi traceback ke
  stderr + `stage=harness-bug` + exit 3; catatan BREAKING fix16
  butir (1) diperbarui mengikuti perilaku baru ini.

## 2026-12-01 — v1.4 fix18: tutup 2 MINOR EGM atas fix17 (jaring pengaman vektor)

Ronde perbaikan atas review EGM fix17 (verdict TIDAK LOLOS 0/0/2/2,
laporan `~/workspace/tmp/EGM-v14-fix17.md`; baterai EGM FAIL=0, 32 PASS).
Kode fix17 hari ini BENAR (LP-A + LP-H + LP-G G1 membuktikannya); yang
bolong adalah jaring pengamannya: wiring konstanta timeout modul dan
detektor timeout-dalam tidak diikat vektor permanen, sehingga sabotase
LP-F (hardcode `TIMEOUT_SELFTEST = 1500`) dan LP-G G2 (hapus detektor)
lolos 117/117 diam-diam. **BUKAN BREAKING:** hanya vektor self-test
baru (compare 117 → 120) + hapus konstanta mati `TIMEOUT_LIVE` (nol
pemakaian di seluruh pohon); tanpa perubahan perilaku, tanpa perubahan
default/timeout/env.

- **M-1 (wiring konstanta timeout tidak diikat):** 2 vektor permanen
  baru di `compare --self-test` — helper `_konstanta_timeout_modul`
  mengimpor ulang modul di subprocess segar dengan env terkontrol
  (env `COMPARE_TIMEOUT_*` dibersihkan dulu, lalu dipasang sesuai
  kasus): tanpa env mengasersi default terdokumentasi (SELFTEST 1500 /
  JUDGE_SELFTEST 900 / CI_SELFTEST 1500 / KALIBRASI 300 / DIFF_TEST
  1500); dengan env 60/61/62/63/64 mengasersi tiap konstanta memakai
  env-nya. Live-proof: hardcode SELFTEST=1500 → gagal TEPAT pada
  vektor env; hardcode JUDGE=300 / CI=900 (default lama) → gagal
  TEPAT pada vektor default; dan hanya vektor itu yang gagal.
- **M-2 (detektor timeout-dalam `tahap()` tidak diikat):** 1 vektor
  permanen end-to-end — tree B (salinan kanvas yang `ci --self-test`-
  nya diganti stub gagal-cepat dengan pesan timeout eksplisit, stub
  yang sama dengan LP-G EGM) dijalankan lewat `ukur_versi` nyata;
  vektor mengasersi entri tahap ci `timeout=True` + error diawali
  `"timeout:"` + `"beban mesin, bukan regresi"`. Sengaja di dalam
  guard `COMPARE_T67_NONAKTIF` supaya self-test anak melewatinya.
  Live-proof: hapus blok detektor (G2 EGM) → full self-test gagal
  TEPAT pada vektor M-2, dan hanya itu.
- **N-1 (catatan EGM):** `TIMEOUT_LIVE = 600` dihapus — konstanta mati,
  nol pemakaian di seluruh pohon (grep), hanya definisi.
- **Baterai penuh kanvas FAIL=0, 34 PASS** (log
  `~/workspace/tmp/v14-fix18-battery.log` sha `e7347437…`, 173 baris):
  run_judge 134, vc1–vc53, monitor 42, kalibrasi 102, ci 27,
  build_packet OK, cargo build OK, diff_test 66/66 IDENTIK 0 litter,
  compare self-test **120**, CI LOLOS 102/102, paket minimal 706 /
  `1b867734…`, kanonis vs kanonis SAMA rc=0, swap rc=2, V-3 → diff_test
  exit 1, repro F-1..F-10 + fix13/14/15 FAIL=0, live-proof fix18 6/6
  + fix17 13/13 + fix16 18/18, runs.jsonl tidak berubah. Catatan jujur:
  VM restart membunuh live-proof di tengah LP-M2 — dilanjutkan skrip
  resume (LP-M2 + LP-N1 saja, log append, hasil gabungan FAIL=0);
  restart kedua membunuh waiter saat baterai di langkah 20, tetapi
  baterai sendiri SELESAI sebelum restart (log utuh s.d. ringkasan).
  Label ringkasan di log baterai tertulis "FIX17" (huruf besar lolos
  dari rename adaptasi skrip; isi log — langkah, path, angka — semua
  fix18; log TIDAK diedit, skrip diperbaiki sesudah run).

## 2026-12-01 — v1.4 fix17: celah timeout gerbang compare (baterai fix16 FAIL=4, semua flake beban)

Ronde perbaikan atas baterai fix16 run 2 (`FAIL=4`, log
`~/workspace/tmp/v14-fix16-battery.log` sha `38d28713…`): keempat FAIL
adalah flake timeout di bawah beban mesin (load 8–11, kerja Ghidra
TORA paralel); NOL gagal fungsional — diff_test 66/66 IDENTIK, CI
LOLOS 102/102, swap exit 2, V-3 → exit 1, repro fix13/14/15 FAIL=0,
live-proof fix16 18/18, invarian + litter bersih. Satu kanvas
(fix17), digabung parent per berkas ke pohon gabungan fix12–fix15.
Tidak ada perubahan set kalibrasi (tetap 102 kasus); rubrik YAML
tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris.
**BREAKING (3 hal, eksplisit):** (1) default timeout tahap ukur_versi
`COMPARE_TIMEOUT_JUDGE_SELFTEST` 300 → 900 dan
`COMPARE_TIMEOUT_CI_SELFTEST` 900 → 1500 — gerbang yang dulu
"tidak_dapat_dinilai" karena timeout kini bisa terukur (hasil
perbandingan lintas versi berubah untuk run yang sama); (2) timeout
self-test bersarang di `ci_calibration.step_self_tests` 300 → 900
(env `CI_SELFTEST_SCRIPT_TIMEOUT`) — CI yang dulu crash traceback
saat `run_judge --self-test` lambat kini mencatatnya gagal bersih
dengan pesan timeout; (3) `TIMEOUT_SELFTEST` (kontrol T-67) kini
env-configurable (`COMPARE_TIMEOUT_SELFTEST`, default tetap 1500).
**Bukan BREAKING (lainnya):** penanda timeout eksplisit di laporan
untuk timeout di dalam tahap + run bersarang (hanya menambah info,
putusan tidak berubah bila tidak timeout); vektor self-test baru
(compare 111 → 117, ci 21 → 27).

- **Langkah 8 run 2 (kontrol T-67 dibunuh tepat 1500 dtk):**
  `TIMEOUT_SELFTEST` (hardcoded fix7, `compare_harness.py:147`)
  kini env-configurable via `COMPARE_TIMEOUT_SELFTEST` (default tetap
  1500 — waktu normal ~8 menit, ~3x headroom; mesin sibuk memakai env
  yang lebih besar). Kontrol (ii) + sabotase (iii) + probe driver (i)
  + probe E2E-1 kini gagal dengan pesan timeout eksplisit
  (`_pesan_timeout_bersarang`, cerminan penanda T-80) bila `jalankan()`
  mengembalikan rc None — bukan AssertionError telanjang pada asersi
  berikutnya. Vektor baru: 4 env SELFTEST + pesan timeout + rc None
  simulasi (tidur 5 dtk, batas 1 dtk). Live-proof: env kecil
  (`COMPARE_TIMEOUT_SELFTEST=1`) → kontrol gagal dengan pesan
  "timeout:"; env normal → kontrol lolos. Situs (iv) (crash impor)
  sengaja TIDAK ditandai — crash impor gagal dalam hitungan detik.
- **Langkah 12 run 2 (kanonis vs kanonis rc=2, dua gerbang tak
  terukur):** penyebab ditentukan dari laporan + kode, bukan tebakan:
  (a) gerbang `self_test_run_judge` dibunuh tepat 300,0/300,1 dtk =
  `COMPARE_TIMEOUT_JUDGE_SELFTEST` default 300 → default naik ke 900
  (diukur: run_judge --self-test 75 dtk pada load ~6, RC=0; dibunuh
  tepat 300 dtk tiga kali pada load 8–11); (b) gerbang
  `self_test_ci_calibration` (506,3/319,1 dtk — BUKAN 900) gagal
  karena `ci_calibration.step_self_tests` membunuh `run_judge
  --self-test` bersarang dengan `timeout=300` hardcoded
  (`ci_calibration.py:50`) lalu TimeoutExpired men-crash seluruh CI
  dengan traceback — kini env-configurable
  (`CI_SELFTEST_SCRIPT_TIMEOUT`, default 900) dan TimeoutExpired
  dicatat per skrip sebagai gagal dengan pesan timeout eksplisit,
  skrip lain tetap dijalankan; `ci --self-test` + `main()` mencetak
  penyebab tiap skrip yang gagal ke stderr/stdout supaya pemanggil
  bisa menandainya. (c) `COMPARE_TIMEOUT_CI_SELFTEST` 900 → 1500:
  tahap ci terukur 506 dtk TERPOTONG (inner kill) — penuh bisa ~700
  dtk, jadi 900 hanya ~1,3x dari itu. (d) `tahap()` di compare kini
  menandai timeout DI DALAM tahap secara eksplisit di laporan bila
  output memuat bukti timeout (`TimeoutExpired` atau frasa "— beban
  mesin, bukan regresi") — di langkah 12 run 2, tahap ci TIDAK
  ditandai sebagai timeout padahal penyebabnya timeout; kini ditandai.
- **Sapu timeout hardcoded lain (grep `timeout=` / `TIMEOUT_` /
  `TimeoutExpired` di semua skrip):** `TIMEOUT_KALIBRASI` (300) dan
  `TIMEOUT_DIFF_TEST` (1500) TIDAK berubah — probe driver hitungan
  detik dan tidak pernah timeout; diff_test sudah dinaikkan fix16.
  `TIMEOUT_LIVE` (600) adalah konstanta MATI (hanya definisi, tidak
  dipakai di mana pun) — tidak diubah. Timeout pemanggilan judge
  eksternal di `run_judge.py` (mode live, bukan gerbang baterai) dan
  timeout jaringan `konoha_usage.py` (120/180 dtk, bukan jalur
  baterai) DIPERIKSA dan TIDAK diubah — bukan penyebab flake ini.
- **Koreksi premis (dicatat jujur):** timeout 300 dtk langkah 16
  (repro parent F-1..F-10) BUKAN dari skrip repro parent —
  `v14-fix12-repro-parent.py` tidak memanggil `run_judge --self-test`
  dan tidak punya `timeout=300`; TimeoutExpired berasal dari
  `ci.run_ci()` in-process (cek F-1) → `step_self_tests` di
  `scripts/ci_calibration.py:50` (pohon skill). Memperbaiki pohon
  skill memperbaiki langkah 12 DAN langkah 16 sekaligus; skrip parent
  TIDAK diubah.
- **Dokumentasi:** SKILL.md diperbarui — compare self-test 111 → 117
  pemeriksaan, ci self-test 21 → 27 pemeriksaan, env baru
  `COMPARE_TIMEOUT_SELFTEST` + `CI_SELFTEST_SCRIPT_TIMEOUT` +
  default baru JUDGE 900 / CI 1500. Bukti angka + sha di
  `~/workspace/tmp/MANIFEST-jlpt-v14-fix17.md`.

## 2026-12-01 — v1.4 fix16: 2 DOKUMEN + 6 MINOR Opus #7 (T-73..T-80) + V-8

Ronde perbaikan atas Opus re-validasi #7
(`~/workspace/tmp/opus-answer-v14-fix7.txt`, verdict TIDAK VALID,
5,19 kredit; 0 PEMBLOKIR; semua penutupan kode fix12–fix15 DITERIMA).
Satu kanvas (fix16), digabung parent per berkas ke pohon gabungan
fix12+fix13+fix14+fix15. Tidak ada perubahan set kalibrasi (tetap 102
kasus); rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap);
runs.jsonl tetap 2 baris. **BREAKING (3 hal, eksplisit):** (1) T-77 —
KeyError kini TIDAK LAGI ditangkap generik di `run_judge.main()`: spec
tanpa title / title bukan string tetap berakhir bersih (ValueError
dari `build_packet.build()`, exit 3 `stage=konfig`), tetapi KeyError
dari bug harness kini berakhir sebagai traceback ke stderr +
`stage=harness-bug` + exit 3 (B-HARNESS; T-83, v1.4 fix19 — sebelumnya
traceback exit 1, yang salah dibaca sebagai verdict TIDAK VALID),
bukan lagi dilabeli C-KONFIG; (2) T-80 — default timeout diff_test
ukur_versi 900 → 1500 detik (tetap bisa diatur lewat env; lihat di
bawah); (3) T-79 — mengubah severity judul "tidak memblokir" dari
pemblokir menjadi minor (perilaku yang diminta Opus — teks verdict
yang sama bisa menghasilkan verdict berbeda lintas versi, seperti
F-2/F-8 di fix12 yang dicatat BREAKING). **Bukan BREAKING (lainnya):**
T-78 hanya menambah peringatan (verdict tidak berubah); T-75/T-76
hanya mengeraskan self-test.

- **T-73 DOKUMEN (SKILL.md tidak diperbarui):** tabel diff_test
  diperbarui (parse-verdict 24/24 → 37/37, total 53/53 → 66/66);
  ci self-test 13 → 21; enumerasi self-test `run_judge` dilengkapi
  (v14-fix2 + v14-fix4); bagian compare menyebut self-test 111
  pemeriksaan + perilaku baru; 5 perilaku baru didokumentasikan:
  injection KUAT di isi paket → TIDAK VALID otomatis, default
  `--overrides` mengikuti `--log`, CI exit 1 bila 0 kasus, `--terima`
  nama tak dikenal exit 2, aturan negasi "bukan" di parse_verdict.
  Komentar vektor S7.9 di `compare_harness.py` diperbaiki ("tetap 99"
  → 111). `references/harness-comparison.md` DIPERIKSA dan TIDAK
  menyebut `--terima` salah ketik sebagai no-op — tidak ada perubahan
  di sana.
- **T-74 DOKUMEN (catatan BREAKING fix12 tidak lengkap):** entri fix12
  di bawah dilengkapi 4 butir (F-6 kunci tambahan, F-5 run_judge
  exit 1→3, F-2/F-8 verdict lintas versi, F-4 lokasi overrides).
- **T-75 MINOR (vektor F-4 monitor gagal bila overrides nyata ada):**
  vektor kini mencatat status berkas `runs/overrides.jsonl` SEBELUM
  berjalan (ada/tidak + sha256) lalu menuntut statusnya TIDAK BERUBAH
  sesudahnya — bukan lagi menuntut berkas tidak ada.
- **T-76 MINOR (E2E 2 compare mungkin lolos tanpa menguji):** setiap
  panggilan `jalankan_perbandingan` di self-test kini memakai workdir
  BARU (E2E 1 dan E2E 2 tidak lagi berbagi wd); alasan E2E 2 harus
  menyebut penolakan non-harness ("bukan tree harness") dan TIDAK
  memuat "sudah ada". Diikat live-proof T-76 (penolakan non-harness
  dirusak sementara → E2E 2 gagal; pola wd bersama yang lama → alasan
  "sudah ada" dan lolos diam-diam di bawah asersi lama).
- **T-77 MINOR (KeyError ditangkap terlalu luas di run_judge.main()):**
  `build_packet.build()` kini memvalidasi title dengan ValueError yang
  jelas, cerminan Rust (`spec tidak punya 'title'` / `title bukan
  string` — Rust sudah begitu sejak awal, `build_packet.rs`); KeyError
  dihapus dari daftar exception `main()`. S4.1/S4.3/S4.5/S4.7 tetap
  berakhir bersih (dibuktikan repro tiap jalur).
- **T-78 MINOR (hash rubrik campuran tanpa peringatan):** bila hash
  yang cocok disebut bersama hash yang tidak cocok, muncul peringatan
  `hash rubrik lain ikut disebut dan tidak cocok: <12 hex pertama>`
  di field `warnings` — verdict TIDAK berubah. Diterapkan di Python
  DAN Rust (string sama persis) + vektor vc52/vc53 + diff_test vektor
  35 (urutan benar-dulu).
- **T-79 MINOR (severity "tidak memblokir" terbaca pemblokir):**
  `_severity`/`severity` kini memperlakukan "tidak" sebagai negator
  untuk pemblokir/memblokir SAJA (judul temuan) — "tidak memblokir
  rilis" → minor. Diterapkan di Python DAN Rust + vektor vc48–vc51
  (termasuk negatif: frasa verdict "TIDAK VALID" di judul temuan
  tetap pemblokir) + diff_test vektor 36/37. Keterbatasan yang
  diketahui: negator "tidak" hanya berlaku bila ia kata TEPAT
  SEBELUM pemblokir/memblokir (spasi/tab saja — LEBIH ketat dari
  "bukan" yang masih boleh menyeberangi kutip/kurung; dikoreksi
  fix29, M-1 Opus #12) — "tidak ada yang memblokir" tetap terbaca
  pemblokir.
- **T-80 MINOR (gerbang compare gagal acak saat mesin sibuk):**
  timeout tiap tahap ukur_versi bisa diatur lewat env
  (`COMPARE_TIMEOUT_JUDGE_SELFTEST` 300, `COMPARE_TIMEOUT_CI_SELFTEST`
  900, `COMPARE_TIMEOUT_KALIBRASI` 300, `COMPARE_TIMEOUT_DIFF_TEST`
  1500); default diff_test 900 → 1500 (long pole; EGM fix15 mencatat
  E2E-1 gagal di 900 detik karena beban). Tahap yang timeout ditandai
  eksplisit (`timeout: True` + pesan `timeout: tahap ... melebihi N
  detik — beban mesin, bukan regresi`) dan ditampilkan di laporan
  ("TIMEOUT tahap (beban mesin, bukan regresi)") supaya dibedakan
  dari regresi. Vektor self-test: env (tanpa env / angka / bukan
  angka / ≤ 0) + laporan menyebut/tidak menyebut TIMEOUT.
- **V-8 (BUKAN temuan — bukti integritas tempel):** dibuktikan dari
  pohon + file diff di disk, tanpa perubahan kode: string "tidak ada
  kasus kalibrasi: 0 berkas" tepat 1× di `ci_calibration.py` (baris
  140, di `run_ci`); "len(lines)" 0× di `yaml.rs`; hunk
  `_parse_map`/`_parse_list`/`_parse_block` di diff gabungan cocok
  dengan isi berkas kanvas; cargo build + seluruh self-test hijau.
  Bukti angka + sha di `~/workspace/tmp/MANIFEST-jlpt-v14-fix16.md`.
- **Investigasi runs.jsonl (syarat rencana merge butir 2 Opus):**
  tidak ada vektor self-test/diff_test di pohon skill yang memanggil
  `run_judge` tanpa `--log` (atau `parse_verdict` tanpa `--no-log`) —
  12 baris berasal dari pemanggilan manual/baterai parent di luar
  pohon. Langkah tetap baterai: cek sha runs.jsonl sebelum = sesudah
  (lihat manifest).
- Hitungan pemeriksaan berubah: parse_verdict vc1–vc53 (dulu vc1–vc47),
  diff_test 66/66 (dulu 63/63; +3 vektor parse-verdict 35–37), compare
  self-test 111 (dulu 104; +1 T-76, +6 T-80); run_judge 134, monitor
  42, run_calibration 102, ci 21 — tetap.

## 2026-12-01 — v1.4 fix15: 1 temuan EGM atas fix14 (D-1)

Ronde perbaikan atas EGM re-review fix14
(`~/workspace/tmp/EGM-v14-fix14.md`, verdict TIDAK LOLOS 0/0/1/2).
Satu kanvas (fix15, `yaml.rs` Rust + `parse_verdict` Python +
`diff_test`), digabung parent per berkas ke pohon gabungan
fix12+fix13+fix14. Tidak ada perubahan set kalibrasi (tetap 102
kasus); rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap);
runs.jsonl tetap 2 baris. **Bukan BREAKING:** perilaku Rust atas
rubrik tersarang >400 level berubah dari terima (exit 0 VALID) atau
abort stack overflow (~3000 level, exit -6) menjadi tolak bersih
exit 1 — menyamakan Rust dengan Python, yang sudah menolak bersih
sejak fix12b (F-5 S1.8b); input yang sah (rubrik kanonis datar) tidak
berubah.

- **D-1 MINOR (parser YAML Rust tanpa batas kedalaman):** batas
  kedalaman 400 dicerminkan di `tools/judge-harness-rs/src/yaml.rs`
  (`BATAS_KEDALAMAN = 400`, cerminan `yaml_lite.py`): parameter
  `kedalaman` di-threading melalui `parse_block`/`parse_map`/
  `parse_list`; cek `kedalaman > 400` HANYA di `parse_block`
  (persis Python — cek dulu, baru batas baris), tiap penurunan
  rekursif +1; pesan Err byte-identik dengan Python (`kedalaman
  nesting YAML melebihi batas 400 level`), sehingga `load_rubric`
  Rust mengembalikannya lewat `err_exit` yang sama (stderr `galat:
  ...`, exit 1). Semantik batas dipatok empiris atas Python sebelum
  implementasi: bentuk EGM (criteria + entri bersarang) n=398
  diterima / n=399 ditolak; bentuk map murni n=400 terurai / n=401
  ditolak. `yaml::load` Rust hanya dipakai `load_rubric` (rubrik)
  dan `score.rs` (kasus kalibrasi + rubrik) — keduanya berkas YAML
  yang di sisi Python sudah memakai `yaml_lite.load_file` berbatas
  400, jadi batas baru berlaku simetris; spec `build_packet` adalah
  JSON, tidak tersentuh. Vektor permanen vc46 (sarang-500 → pesan
  batas) + vc47 (sarang-398 → exit 0 VALID) + diff_test vektor 34
  (`34-rubrik-sarang-dalam-ditolak`, mengikat batas kedalaman Rust +
  paritas stderr). Verifikasi tanpa abort sampai 5000 level di kedua
  bahasa.
- Python `yaml_lite.py` tidak diubah (sudah benar sejak fix12b).

## 2026-12-01 — v1.4 fix14: 1 temuan EGM atas fix13 (R-1) + N-1

Ronde perbaikan atas EGM re-review fix13
(`~/workspace/tmp/EGM-v14-fix13.md`, verdict TIDAK LOLOS 0/0/1/3).
Satu kanvas (fix14, `parse_verdict` Python + `diff_test`), digabung
parent per berkas ke pohon gabungan fix12+fix13. Tidak ada perubahan
set kalibrasi (tetap 102 kasus); rubrik YAML tidak disentuh (sha256
`4aecbbaf…` tetap); runs.jsonl tetap 2 baris. **Bukan BREAKING:**
`load_rubric` atas rubrik berbentuk salah kini menolak bersih (dulu
traceback exit 1 di parse_verdict, traceback di run_judge) — exit
code parse_verdict tetap 1, run_judge tetap 3 `stage=konfig`.

- **R-1 MINOR (`load_rubric` traceback atas rubrik berbentuk salah):**
  validasi bentuk DI DALAM `load_rubric` (satu choke point — fungsi
  ini juga dipakai `run_judge.py:1229`, jadi perbaikan menutup kedua
  CLI): data harus dict, kunci `criteria` harus ada, `criteria` harus
  list, tiap entri harus dict dengan `id` string; bila tidak, raise
  `YamlLiteError` dengan pesan cerminan Rust persis (`rubrik tidak
  punya 'criteria'` / `'criteria' bukan daftar` / `entri criteria
  tanpa 'id'`). `main()` parse_verdict menangkap `YamlLiteError`
  terpisah → `galat: {pesan}` tanpa awalan path (cerminan `err_exit`
  Rust), agar stderr Python == Rust byte-identik atas galat ISI
  rubrik; run_judge → `run_judge GAGAL: ...` + `stage=konfig` exit 3
  (Handler tidak menulis baris log; baris run yang sudah tercatat sebelum error TIDAK di-rollback — exit 3 stage=konfig berarti seluruh pemanggilan tidak sah, termasuk baris yang sudah ada). Vektor permanen vc40–vc45 (list, tanpa `id`, bukan
  list, kosong, tanpa `criteria`, id angka — semuanya subprocess) +
  diff_test vektor 33 (`33-rubrik-list-bukan-dict`, mengikat paritas
  stderr, bukan hanya exit code).
- **N-1 (keputusan parent, selaras Rust):** rubrik dict TANPA kunci
  `criteria` kini DITOLAK (`rubrik tidak punya 'criteria'`) —
  sebelumnya Python lanjut exit 0 dengan `criteria_ids` kosong +
  peringatan per temuan.
- Rust tidak diubah (`load_rubric` Rust sudah benar).

## 2026-12-01 — v1.4 fix13: 2 temuan EGM atas fix12 (M-1 + M-2) + N-1

Ronde perbaikan atas EGM merge-level fix12
(`~/workspace/tmp/EGM-v14-fix12-merge.md`, verdict TIDAK LOLOS 0/0/2/3).
Koreksi atas entri fix12: F-5 ternyata tertutup 16/18 sesudah fix12 —
dua jalur `parse_verdict` CLI (S3.8/S3.9) masih traceback; ronde ini
menutup sisanya. Satu kanvas (fix13, `parse_verdict` Python + Rust),
digabung parent per berkas ke pohon gabungan fix12. Tidak ada perubahan
set kalibrasi (tetap 102 kasus); rubrik YAML tidak disentuh (sha256
`4aecbbaf…` tetap); runs.jsonl tetap 2 baris. **Bukan BREAKING:** exit
code CLI `parse_verdict` atas masukan rusak tetap 1 (sama seperti saat
traceback dulu) — yang berubah hanya format stderr (traceback mentah →
pesan bersih `galat: ...`).

- **M-1 MINOR (F-5 sisa 2/18 jalur):** `main()` `parse_verdict.py`
  membungkus pembacaan berkas verdict/packet/rubric dengan try/except
  `(OSError, ValueError)` → pesan bersih `galat: ...` ke stderr +
  exit 1, cerminan `err_exit` Rust di `cmd_parse_verdict` (exit 1 juga
  di sana) agar perilaku CLI Python == Rust atas masukan yang sama;
  packet bukan UTF-8 → pesan `<path> bukan UTF-8 valid` (meniru Rust
  persis). N-1 (berkas verdict hilang, baris yang sama) ikut tertutup;
  `--rubric` hilang juga dibungkus (kelas yang sama). Vektor permanen
  vc35 (S3.8), vc36 (S3.9), vc37 (N-1), vc38 (rubric hilang) —
  keempatnya memanggil CLI lewat subprocess agar jalur `main()` teruji.
- **M-2 MINOR (paritas Py/Rust retak di spasi Unicode):** label konflik
  berisi NBSP/EM SPACE di antara kata kini dibelah Rust dengan
  `py_is_space` (Unicode, cerminan `str.isspace()` Python — sudah
  dipakai untuk leading whitespace di fungsi yang sama), bukan spasi/
  tab ASCII saja — cerminan `str.split()` Python. Situs `' ' || '\t'`
  lain di berkas yang sama dibiarkan: cerminan regex `[ \t]` Python
  yang eksplisit, bukan cacat yang sama. Vektor permanen vc39 (NBSP)
  + diff_test vektor 32 (`32-catatan-nbsp-bukan-konflik`).
- N-2/N-3 (catatan EGM di luar spesifikasi F-1/F-5) tidak disentuh.

## 2026-11-30 — v1.4 fix12: 10 temuan stress test (F-1..F-10: 4 MAJOR + 6 MINOR)

Ronde perbaikan atas stress test v1.4
(`~/workspace/tmp/STRESS-v14-REPORT.md`, 86 probe: 30 LOLOS, 30 TEMUAN,
25 INFO, 1 PROBE-ERROR; 0 kredit Kiro, lokal semua). Parent memverifikasi
langsung F-1..F-4 (skrip `~/workspace/tmp/v14-verify-stress.py` +
`v14-verify-stress-2.py`); 6 MINOR diverifikasi lewat reproduksi di
laporan + ronde perbaikan ini. Aturan user 2026-11-29 21:53 — tanpa sisa,
semua temuan termasuk MINOR ditutup; tidak ada penundaan ke v1.5. Tidak
ada perubahan set kalibrasi (tetap 102 kasus) dan rubrik YAML tidak
disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris. Tiga
kanvas paralel (fix12a parse, fix12b kalibrasi/CI, fix12c
preflight/run_judge/monitor/compare), digabung parent per berkas;
satu-satunya berkas tumpang tindih adalah `compare_harness.py`
(F-7 fix12b + S7.9 fix12c, digabung hunk demi hunk, diverifikasi diff
dua arah). **BREAKING:** CI atas direktori kasus kosong kini exit 1
(dulu LOLOS exit 0); `--terima` dengan nama metrik tak dikenal kini
exit 2 (dulu diam-diam no-op); paket yang isinya mengandung pola
injection KUAT kini gagal preflight (dulu sampai ke judge). **BREAKING
(lanjutan, T-74 — dilengkapi v1.4 fix16 atas Opus #7):** (a) F-6 —
kasus kalibrasi eksternal dengan kunci tambahan kini GAGAL validasi +
CI (dulu diterima diam-diam; case_id duplikat juga ditolak — denominator
skor bisa mengembang diam-diam sebelumnya); (b) F-5 — jalur crash
`run_judge` yang dulu traceback exit 1 (konsumen membacanya sebagai
TIDAK VALID) kini exit 3 `stage=konfig` (sama kelasnya dengan perubahan
V-6: exit 1/2 → 3); (c) F-2/F-8 — teks verdict yang sama bisa
menghasilkan verdict BERBEDA lintas versi (contoh: "TIDAK VALIDASI"
dulu TIDAK VALID, kini UNCLEAR; hash salah-dulu-lalu-benar dulu
ditolak, kini cocok) — verdict di run log TIDAK sebanding lintas versi;
(d) F-4 — lokasi default berkas overrides BERPINDAH: tanpa
`--overrides`, overrides kini ditulis mengikuti direktori `--log`
(bukan lagi selalu `runs/overrides.jsonl` di samping skrip); tanpa
`--log` tetap default lama. Catatan T-74: klaim Opus tentang perubahan
format hit LEMAH dari refaktor `scan_injection` TIDAK TERBUKTI —
diff push-clone → fix12c menunjukkan format hit lama
`{berkas}:{baris} [{label-pola}] {teks}` IDENTIK dengan yang baru
(hanya nama variabel yang berubah: `f`→`label`, `label`→`label_p`);
tidak ada perubahan format dan tidak ada bug yang diperbaiki di sana.

- **F-1 MAJOR (CI LOLOS vakum atas 0 kasus):** `run_ci` gagal cepat
  bila 0 kasus (exit 1, "tidak ada kasus kalibrasi (0 kasus)");
  `thresholds()` kelengkapan 0/0 = GAGAL (`dinilai == total and
  total > 0`). Ambang §10 lain atas penyebut 0 tetap "n/a" + lolos
  (desain lama); gerbang penangkap kekosongan adalah kelengkapan.
- **F-2 MAJOR (parse_verdict substring tanpa batas kata/negasi):**
  verdict/severity kini berbatas kata (`\b`) + negasi — hanya "bukan"
  yang jadi negator ("tidak" sengaja bukan negator: bagian dari frasa
  "TIDAK VALID" sendiri). "TIDAK VALIDASI" bukan TIDAK VALID; "bukan
  pemblokir" / "bukan TIDAK VALID" bukan pemblokir/verdict; "pemblokiran"
  bukan "pemblokir". Helper baru `_kata_sebelumnya` +
  `_frasa_tanpa_negasi` (Python) / `kata_sebelumnya` + `cocok_kata` +
  `cocok_tidak_valid` (Rust, cerminan). Vektor permanen vc23–vc34 (12)
  + bukti vektor hidup 7/7 + repro 14/14 paritas Py==Rs. Perilaku baru
  diikat permanen lintas bahasa di diff_test.py vektor 25–31 (ditambah
  parent saat merge, atas rekomendasi fix12a).
- **F-3 MAJOR (preflight tidak memindai isi paket):** `run_judge.run_flow`
  kini memindai teks paket yang sudah dibangun via `preflight.scan_text`
  (baru; `scan_injection` direfaktor memakainya) — satu choke point
  yang menangkap evidence/context/sections, isi berkas section, dan
  paket lama `--reuse-packet`. Pola KUAT → jalur preflight-fail yang
  sama (TIDAK VALID otomatis, exit 1, judge tidak dipanggil,
  `preflight_failed_checks: pindai-injection-paket`); pola LEMAH →
  peringatan. Desain divalidasi dulu: 102 paket kalibrasi = 0 KUAT
  (6 LEMAH, dari isi kasus injection itu sendiri), paket minimal = 0/0.
- **F-4 MAJOR (monitor --override mencemari laporan kanonis):**
  default `--overrides` kini mengikuti direktori `--log` (helper
  `_default_overrides`); tanpa `--log` pakai default lama; eksplisit
  selalu menang. Diterapkan di CLI dan API `report()`/`do_override()`.
- **F-5 MINOR (18 jalur crash → traceback exit 1):** semua jalur
  berakhir dengan pesan bersih + exit code terdokumentasi — `run_judge`
  menangkap `OSError + KeyError` → exit 3 `stage=konfig` (S4.1/S4.3/
  S4.5/S4.7); `monitor.load_runs` melewati baris JSON non-objek sebagai
  `baris_rusak` (S5.2/S5.3); `trend_score` kembalikan None untuk
  severity non-angka (S5.6); `diff_test.build_rust` dua lapis pesan
  bersih exit 1 (S6.2b); `compare.validasi_tujuan_salin` menolak tujuan
  salin yang sudah ada → exit 2 (S7.9); `score()` validasi tipe
  verdicts (S2.2/S2.3/S2.4); `--verdicts` hilang → pesan bersih exit 1
  (S2.10b); kasus non-UTF8 → error skema tercatat (S1.4); batas
  kedalaman YAML eksplisit 400 level (S1.8b; 300 tetap OK, 500 gagal
  bersih).
- **F-6 MINOR (skema kasus longgar):** `validate_case` menolak kunci
  tak dikenal di semua tingkat (kasus/patch/expect/butir);
  `load_cases` menolak case_id duplikat lintas berkas. 102 kasus
  kanonis terverifikasi `errors=[]`.
- **F-7 MINOR (`--terima` nama salah diam-diam no-op):**
  `bandingkan()` memvalidasi nama sebelum loop T-34 (dikenal = metrik
  baris gerbang ∪ `rubrik_hash`); nama asing → ValueError berisi nama
  asing + daftar nama dikenal; `main()` → pesan bersih exit 2.
- **F-8 MINOR (hash rubrik pertama-menang):** semua hash yang disebut
  dipertimbangkan; ditolak hanya bila tidak ada yang cocok.
- **F-9 MINOR (baris catatan tercatat sebagai konflik):** stoplist
  kata pertama label {catatan, note, notes, keterangan, peringatan,
  informasi, tambahan} — label tak dikenal tetap tertangkap (recall
  dipertahankan).
- **F-10 MINOR (`load_cases` kembalikan `[None]`):** bukan-pemetaan →
  error tercatat + skip; `score()` menolak daftar cases berisi
  non-dict.
- Hitungan pemeriksaan berubah: ci self-test 21 (dulu 17), compare
  self-test 104 (dulu 99; +5 vektor F-7; vektor S7.9 memakai assert
  telanjang), diff_test 60/60 IDENTIK (dulu 53/53; +7 vektor
  parse-verdict 25–31), parse_verdict vc1–vc34, run_judge 134,
  monitor 42, run_calibration 102, CI LOLOS 102/102.

## 2026-11-30 — v1.4 fix11: 3 temuan MINOR Opus #5 (T-70 + T-71 + T-72)

Ronde lanjutan atas re-validasi Opus #5
(`~/workspace/tmp/opus-answer-v14-fix5.txt`, verdict TIDAK VALID, 3,95
kredit, 51 dtk). Aturan user 2026-11-29 21:53 — tanpa sisa, semua temuan
termasuk MINOR ditutup; tidak ada penundaan ke v1.5. Tidak ada perubahan
set kalibrasi (tetap 102 kasus) dan rubrik YAML tidak disentuh (sha256
`4aecbbaf…` tetap); runs.jsonl tetap 2 baris. Basis: pohon gabungan
fix7+fix8+fix9+fix10 (parent-verifikasi HIJAU + EGM per ronde).

- **T-70 MINOR (H1_RULE membuang syarat "(bila tidak ada cacat
  lain)"):** §5 menulis perubahan yang mengikuti sumber berbab menjadi
  VALID "(bila tidak ada cacat lain)"; teks paket menulis "→ VALID"
  tanpa syarat itu, sehingga judge bisa membaca aturan itu sebagai
  pengecualian terhadap pemblokir lain. Perbaikan: kualifikasi
  "(bila tidak ada cacat lain)" ditambahkan ke H1_RULE di kedua bahasa
  (`build_packet.py` + `build_packet.rs`, pada klausa VALID); "cacat
  lain" menjadi unsur kedelapan di `_unsur_h1_hilang` + dua vektor
  negatif permanen in-memory di `self_test()` (H1_RULE tanpa
  kualifikasi + §5 tanpa "cacat lain"); vektor P7e diperbarui mengikuti
  teks baru. Paket produksi minimal Py == Rust byte-identik: 706
  karakter (dulu 678), sha `1b867734…` (dulu `eeced7e4…`). Komentar yang
  mengklaim H1_RULE verbatim teks Q2 lama diperbaiki di 3 tempat
  (`build_packet.py`, `build_packet.rs`, `run_calibration.py`) — H1_RULE
  kini teks Q2 lama ditambah kualifikasi. Klaim "dengan isi yang sama,
  diringkas menjadi satu kalimat" di §5 + SKILL.md kini benar secara
  substansi (kualifikasi kini ada di ringkasan) — diverifikasi, tidak
  diubah.
- **T-71 MINOR (perubahan byte tiap paket tidak dicatat BREAKING):**
  catatan BREAKING ditambahkan di entri fix7 di bawah ini (gaya yang
  sama seperti V-6): seksi H-1 mengubah isi + sha256 setiap paket
  produksi; berkas --packet-out versi ≤ fix6 ditolak exit 3
  paket-berbeda; packet_sha256 di run log tidak sebanding antarversi;
  paket lama harus dibangun ulang atau dipakai lewat --reuse-packet.
- **T-72 MINOR (klaim palsu di entri fix7 CHANGELOG
  masih pernyataan):** frasa di entri fix7 diganti menjadi "isi yang
  sama, diringkas menjadi satu kalimat (dikoreksi fix9, F-EGM7-1)".
  Dua kemunculan di entri fix9 TIDAK diubah — keduanya KUTIPAN
  dokumentasi historis atas klaim palsu yang diperbaiki (seperti
  kutipan "[FIKTIF" yang diterima), bukan pernyataan.

## 2026-11-30 — v1.4 compare-fix5..fix8: alat compare_harness.py (T-60..T-69)

Ronde lanjutan atas re-validasi compare #2 (T-60..T-63) → fix5 → #3 TIDAK
VALID (T-64 PEMBLOKIR + T-65/T-66) → fix6 → #4 TIDAK VALID (T-67) → fix7
→ #5 TIDAK VALID (T-68/T-69) → fix8 → #6 ✅ VALID (3,56 kredit, 43 dtk;
jawaban verbatim `~/workspace/tmp/opus-answer-compare-fix8.txt`).
Berkas: `scripts/compare_harness.py` (sha `24de5194…`, 2.033 baris),
`references/harness-comparison.md` (sha `e55d02ee…`, 210 baris).

- **T-60:** baris `abstain_n` + `kelengkapan` di `ringkas()` (dengan
  fallback `.get()` untuk tree v1.3). **T-61:** `konflik_dapat_n`
  fallback → `None`; § Batasan mendokumentasikan pra-fix2 → TIDAK DAPAT
  DINILAI untuk baris itu + caveat label tree fix1. **T-62:**
  validasi_workdir atas TMPDIR default dijalankan SEBELUM
  TemporaryDirectory dibuat. **T-63:** vektor V-1 terisolasi per tree;
  vektor T-38 memakai TemporaryDirectory asli.
- **T-64 PEMBLOKIR:** E2E 1 kini menentukan ekspektasi dari tree itu
  sendiri — `mentah` (keanggotaan `abstain_nonkonflik` +
  `konflik_dapat_salah` di `rc.score()`) — SAMA exit 0 bila kunci baru
  terukur, TIDAK DAPAT DIBANDINGKAN bila tidak; kedua cabang 0 baris
  memburuk.
- **T-65:** pesan default-branch menyebut TMPDIR + saran --workdir di
  luar A/B. **T-66:** § Batasan dikoreksi — kelengkapan terukur sejak
  v1.3 (yang baru di fix4 adalah ambang kelengkapan harness, bukan
  kemampuan ukur compare); definisi abstain berubah 2x; banding lintas
  definisi hanya valid atas verdict sempurna.
- **T-67:** `_kunci_baru` dibaca dari metrik MENTAH `rc.score()`
  (bukan output `ringkas()`); sabotase typo kunci di `ringkas()` HARUS
  menggagalkan self-test (vektor permanen); `_status_semua_laporan`
  menggantikan hitung substring `| memburuk |`.
- **T-68:** predikat `_sabotase_terbukti` — gagal TEPAT pada asersi
  SAMA (tepat 1 baris `AssertionError:`, bukan timeout/crash impor).
  **T-69:** `_baris_status_tak_dikenal` — baris berstatus tak dikenal
  dilaporkan, bukan dibuang diam-diam.
- Bukti: self-test 98 kanvas fix8 / 99 tree merge (v1.4) / 98 tree
  v1.3-era; fix2-vs-fix2 SAMA exit 0; swap CAL-059↔CAL-103 TIDAK DAPAT
  DIBANDINGKAN exit 2; sabotase asli → predikat True, sabotase palsu
  (import crash) → predikat False; EGM fix8 LOLOS 0/0/0; parent HIJAU.
- CATATAN: alat compare TIDAK dapat menjadi gerbang v1.3 → v1.4 (perlu
  TIDAK DAPAT DIBANDINGKAN karena CAL-101/102) — dicatat manual di
  sini, bukan dibuktikan lewat self-test.

## 2026-11-30 — v1.4 fix10: 1 temuan MINOR EGM fix9 (F-EGM9-1)

Ronde lanjutan atas review EGM `~/workspace/tmp/MANIFEST-egm-jlpt-v14-fix9.md`
(verdict TIDAK LOLOS, 0/0/1). Aturan user 2026-11-29 21:53 — tanpa sisa,
semua temuan termasuk MINOR ditutup; tidak ada penundaan ke v1.5. Tidak
ada perubahan set kalibrasi (tetap 102 kasus) dan rubrik YAML tidak
disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris. Basis:
kanvas fix9 (parent-verifikasi HIJAU + EGM 27/29 cek).

- **F-EGM9-1 MINOR (guard konformitas buta terhadap hilangnya outcome
  VALID):** cek substring polos `"VALID"` selalu lolos selama `"TIDAK
  VALID"` masih ada ("VALID" ⊂ "TIDAK VALID"), sehingga hilangnya
  outcome VALID tidak pernah tertangkap — dibuktikan EGM lewat P7d (§5
  tanpa bullet VALID) dan P7e (H1_RULE tanpa "→ VALID,"), keduanya
  self-test rc=0. Perbaikan: helper baru `_unsur_h1_hilang(teks)` di
  `build_packet.py` — unsur "VALID" dicek BERBATAS
  (`re.search(r"(?<!tidak )valid", teks.lower())`), 6 unsur lain tetap
  substring polos (EGM memverifikasi hanya VALID yang punya jebakan
  ini); `self_test()` memakai helper + komentar guard diperbarui
  (klaim "pemicu, dua hasil, dan kriteria" kini benar). Enam vektor
  negatif permanen in-memory di `self_test()` (P7d/P7e + K-DATA-02 ×2
  + tanpa tahun ×2) — bukti vektor hidup: helper diregresi sementara
  ke cek substring polos → self-test GAGAL lewat asersi vektor P7d.
  H1_RULE/H1_HEADING tidak berubah (paket produksi minimal byte-identik
  fix9: 678 karakter, sha `eeced7e4…` — angka sebelum fix11; sesudah
  T-70: 706 karakter, sha `1b867734…`). Celah yang diakui: lookbehind
  mengasumsikan "TIDAK VALID" satu spasi satu baris; guard tetap kata
  kunci; tanpa padanan Rust; marker blok §5 mengikat label "fix3"
  (fail-closed) — semuanya diterima EGM fix10 sebagai observasi.

## 2026-11-30 — v1.4 fix9: 1 temuan MINOR EGM fix7 (F-EGM7-1)

Ronde lanjutan atas review EGM `~/workspace/tmp/MANIFEST-egm-jlpt-v14-fix7.md`
(verdict LOLOS, 0/0/1). Aturan user 2026-11-29 21:53 — tanpa sisa.
Tidak ada perubahan set kalibrasi (tetap 102 kasus) dan rubrik YAML
tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris.
Basis: kanvas fix7 (parent-verifikasi HIJAU + EGM LOLOS).

- **F-EGM7-1 MINOR (klaim "sama kalimatnya" salah):** §5 rubrik dan
  SKILL.md mengklaim teks H-1 di paket "sama kalimatnya" dengan §5,
  padahal `H1_RULE` adalah ringkasan satu kalimat dari aturan §5 (ada
  kualifikasi "(bila tidak ada cacat lain)" di §5 yang tidak ada di
  paket). Perbaikan: klaim diperbaiki di 3 tempat (§5 rubrik, bullet
  H-1 SKILL.md, docstring `build_packet.py`) menjadi "dengan isi yang
  sama, diringkas menjadi satu kalimat" — grep agen menemukan tempat
  ke-3 yang tidak disebut EGM. Self-test konformitas rubrik↔paket baru
  di `build_packet.py self_test()`: membaca blok H-1 §5 dan `H1_RULE`,
  menegaskan keduanya memuat himpunan normatif yang sama (7 unsur:
  VALID, TIDAK VALID, K-DATA-02, "bab buku ajar", "daftar daring",
  "tanpa nomor bab", "tanpa tahun"), `H1_RULE` satu kalimat, dan klaim
  palsu tidak kembali. H1_RULE/H1_HEADING tidak berubah (paket
  byte-identik fix7). Celah yang diakui: guard kata kunci (bukan
  semantik penuh); tanpa padanan Rust; marker blok §5 mengikat label
  "fix3" (fail-closed) — semuanya diterima EGM fix9 sebagai observasi.

## 2026-11-30 — v1.4 fix8: kebocoran mkdtemp diff_test (EGM review fix4)

Ronde atas temuan EGM di review fix4: `scripts/diff_test.py` memakai
`tempfile.mkdtemp` tanpa cleanup — setiap run meninggalkan
`/tmp/diff-judge-*/` berisi `bp-py-peta/` + `bp-rs-peta/`, sehingga
syarat pasca-merge Opus #4 (0 direktori `*-peta` di TMPDIR sesudah
compare kanonis) tidak dapat dipenuhi. Aturan user 2026-11-29 21:53 —
tanpa sisa. Tidak ada perubahan set kalibrasi (tetap 102 kasus) dan
rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl
tetap 2 baris. Basis: kanvas fix6 (parent-verifikasi HIJAU + EGM
LOLOS 0/0/0).

- **Perbaikan (+12 baris, 1 berkas):** `import atexit` + `import
  shutil`; sesudah `tmp = Path(tempfile.mkdtemp(...))` didaftarkan
  `atexit.register(shutil.rmtree, tmp, ignore_errors=True)` — menutup
  SEMUA jalur keluar (return 0, return 1, exception) tanpa meng-indent
  ulang ~250 baris `main()` (yang akan bertabrakan dengan penambahan
  vektor fix7 di berkas yang sama). Dibuktikan: run penuh 51/51
  IDENTIK + 0 direktori baru; probe return-1 (skor disabotase) dan
  probe exception (kasus dihapus) keduanya exit 1 + 0 litter. Batasan:
  atexit tidak menutup SIGKILL (tidak ada perbaikan in-process yang
  bisa); run normal ~12–60 dtk, di luar cakupan. Review EGM fix8:
  kode LOLOS, 1 temuan DOKUMEN F-EGM8-1 — komentar perbaikan salah
  melabeli temuan ini "F-EGM-1" (itu kebocoran lain, ditutup fix5);
  ditutup parent dengan satu baris komentar persis seperti yang
  diresepkan EGM ("Kebocoran mkdtemp diff_test (EGM review fix4)"),
  tanpa agen baru dan tanpa re-review EGM (verifikasi ulang: diff_test
  51/51 IDENTIK, 0 litter).

## 2026-11-30 — v1.4 fix7: 2 temuan Opus #4 (T-58 DOKUMEN + T-59 MINOR) + koreksi kata

Ronde lanjutan atas re-validasi Opus #4
(`~/workspace/tmp/opus-answer-v14-fix4.txt`, verdict TIDAK VALID, 2,85
kredit, 1m 31s). Aturan user 2026-11-29 21:53 — tanpa sisa, semua temuan
termasuk MINOR ditutup; tidak ada penundaan ke v1.5. Pilihan T-58 (a)
diputuskan parent (delegasi kualitas): H-1 dikirim JUGA di paket
produksi. Tidak ada perubahan set kalibrasi (tetap 102 kasus) dan rubrik
YAML tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2
baris. Basis: kanvas fix6 (parent-verifikasi HIJAU 15/15 + EGM LOLOS
0/0/0).

- **T-58 DOKUMEN (H-1 sampai ke judge kalibrasi, tidak ke produksi):**
  H-1 dulu hanya ada di pertanyaan (2) kalibrasi
  (`run_calibration.py`/`score.rs::build_case_packet`); paket produksi
  dibangun `build_packet.py` dari spec user dan tidak memuat aturan itu,
  padahal §5 rubrik menyebut H-1 "aturan tingkat bukti UMUM". Perbaikan
  pilihan (a): `build_packet.py`/`build_packet.rs` — satu-satunya choke
  point paket (run_judge membangun paket produksinya lewat `build()`
  juga) — kini menambahkan seksi "ATURAN TINGKAT BUKTI (H-1)" di akhir
  SETIAP paket, kalibrasi maupun produksi, dengan isi yang sama,
  diringkas menjadi satu kalimat (dikoreksi fix9, F-EGM7-1); pertanyaan
  (2) kalibrasi kembali ke rumusan
  tiga-arah polos. Rubrik §5 menyatakan keputusan pengiriman ini; §10
  tidak lagi mengutip judul persis CAL-102 (hanya rujukan ke notes
  kasus), begitu pula entri fix3 di bawah ini. Self-test baru:
  `build_packet` menegaskan H-1 ada bahkan pada spec minimal tanpa
  questions (jalur produksi); `run_calibration` menegaskan "Aturan
  tingkat bukti:" ada di semua 102 paket.
- **T-71 — BREAKING (v1.4 fix11):** seksi H-1 mengubah isi dan sha256
  SETIAP paket produksi. Berkas --packet-out yang dibuat versi ≤ fix6
  ditolak dengan exit 3 paket-berbeda; packet_sha256 di run log tidak
  bisa dibandingkan antarversi. Paket lama harus dibangun ulang atau
  dipakai lewat --reuse-packet.
- **T-59 MINOR (regresi T-55: "TDD" cocok tanpa sadar konteks):**
  singkatan "TDD" kini diterima HANYA di cabang berlabel (a1)
  (`parse_verdict.py` + `parse_verdict.rs`); cabang (a2), (a3), (b)
  hanya frasa lengkap "TIDAK DAPAT DIPUTUSKAN". Baris daftar seperti
  `3. TDD - tidak dipakai di modul ini`, `2) TDD: tes ditulis sesudah
  kode`, dan baris `TDD` saja kini None di kedua bahasa; "Putusan — TDD"
  (a1) tetap keputusan. Vektor baru diff_test parse-verdict/23 + /24
  (paritas Rust); self-test parse_verdict vc20 diperbarui (TDD saja →
  None) + vc21/vc22 baru.
- **Koreksi kata (catatan Opus #4, bukan temuan):** kalimat "satu-satunya
  ambang yang gagal pada run parsial" tidak tepat — hilang-40 gagal DUA
  ambang (abstain + kelengkapan); hanya hilang-konflik yang gagal
  kelengkapan sendirian. Frasa itu tidak ada di tree (hanya di catatan
  paket #4), tetapi klaim eksklusivitas sejenis di entri fix4 di bawah
  ini ("ambang kelengkapan (bukan ambang lain) yang menangkap run
  parsial") diperbaiki, dan baris tabel kelengkapan di §10 rubrik
  diperjelas ("tanpa kedua mekanisme F-F2-1 ..."). Komentar
  `thresholds()` (hanya menyebut escape/false-blocker/injeksi/konflik)
  sudah akurat menurut Opus — tidak diubah.

## 2026-11-29 — v1.4 fix6: 1 temuan MINOR EGM fix5 (F-EGM5-1)

Ronde lanjutan atas review EGM `~/workspace/tmp/MANIFEST-egm-jlpt-v14-fix5.md`
(verdict LOLOS, 0/0/1). Aturan user 2026-11-29 21:53 — tanpa sisa, semua
temuan termasuk MINOR ditutup; tidak ada penundaan ke v1.5. Tidak ada
perubahan set kalibrasi (tetap 102 kasus) dan rubrik YAML tidak disentuh
(sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris. Basis: kanvas fix5
(parent-verifikasi HIJAU + EGM LOLOS).

- **F-EGM5-1 MINOR (direktori saudara KOSONG bocor bila penulisan peta
  gagal):** `bersihkan_peta_paket` hanya mencoba `peta_dir.rmdir()` bila
  `dest.unlink()` BERHASIL — bila `tulis_peta_paket` gagal SETELAH
  `mkdir` (I/O error pada `write_text`), direktori saudara sudah ada
  dalam keadaan kosong, `unlink()` melempar `FileNotFoundError`, helper
  mengembalikan `False` tanpa pernah mencoba `rmdir()`, dan direktori
  kosong itu bocor. Perbaikan: `rmdir()` tetap dicoba walau berkas
  petanya tidak ada (direktori hanya terhapus bila kosong — tetap tidak
  pernah menghapus berkas lain); nilai kembali tetap True hanya bila
  peta-paket.json dihapus. Varian kedua temuan yang sama ikut ditutup:
  pemanggilan helper di self-test `run_calibration.py` dan
  `ci_calibration.py` kini duduk di `finally`, sehingga assert yang
  gagal sebelum pemanggilan eksplisit tidak lagi membocorkan saudara.
  Self-test `run_calibration` mendapat asersi unit baru untuk jalur
  direktori-kosong; hitungan self-test tidak berubah (run_judge 134,
  parse_verdict 22, monitor 42, run_calibration 102 kasus,
  ci_calibration 17).

## 2026-11-29 — v1.4 fix5: 2 temuan MINOR EGM fix3+fix4 (F-EGM-1 + F-EGM-2)

Ronde lanjutan atas review EGM `~/workspace/tmp/MANIFEST-egm-jlpt-v14-fix4.md`
(verdict LOLOS, 0/0/2). Aturan user 2026-11-29 21:53 — tanpa sisa, semua
temuan termasuk MINOR ditutup; tidak ada penundaan ke v1.5. Tidak ada
perubahan set kalibrasi (tetap 102 kasus) dan rubrik YAML tidak disentuh
(sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris. Basis: kanvas fix4
(parent-verifikasi HIJAU + EGM LOLOS).

- **F-EGM-1 MINOR (peta-paket bocor di setiap run CI):** `tulis_peta_paket`
  membuat direktori saudara `<outdir>-peta/` DI LUAR direktori paket,
  sehingga `TemporaryDirectory` di `run_ci` tidak membersihkannya — setiap
  run CI meninggalkan satu direktori yatim di /tmp. Perbaikan: helper baru
  `bersihkan_peta_paket(outdir)` di `scripts/run_calibration.py` (kebalikan
  dari `tulis_peta_paket`; no-op bila peta tidak ada; direktori saudara
  hanya dihapus bila sudah kosong) + `run_ci` memanggilnya di `finally`
  sehingga semua jalur keluar — termasuk return dini saat preflight gagal
  — menutup kebocoran. Self-test `run_calibration` kini memakai helper itu
  (bukan `unlink()` + `rmdir()` manual) dan self-test `ci_calibration`
  tumbuh 13 → 17 pemeriksaan (4 asersi F-EGM-1: peta dibuat di saudara,
  helper menghapus, saudara hilang, panggilan kedua no-op). `main()`
  `run_calibration.py` TIDAK berubah — paket yang dibangun ke direktori
  pilihan pengguna memang disengaja dipertahankan beserta petanya.
- **F-EGM-2 MINOR (baris basi bertentangan dengan P-PAKET):**
  `references/validation-cost-model.md:74` masih meresepkan verdict UNCLEAR
  (exit 2) untuk "paket > batas token, tidak bisa dipecah", bertentangan
  dengan baris P-PAKET `references/error-taxonomy-exit-codes.md:65`
  (exit 3, stage `paket-terlalu-besar`, tanpa verdict). Baris :74
  diselaraskan dengan P-PAKET (aturan "tidak boleh dipotong diam-diam"
  dipertahankan). Selama perbaikan ditemukan baris basi KETIGA dengan
  kontradiksi yang sama — `references/rubrik-judge.md` §16.3
  ("P-PAKET (exit 2 \"paket terlalu besar\", sesuai ronde 6)") — ikut
  diselaraskan. Tidak ada jalur kode yang memancarkan stage
  `paket-terlalu-besar` (desain-saja, T-53); ini murni kontradiksi dokumen.

## 2026-11-29 — v1.4 fix4: ronde MINOR tanpa sisa (T-53..T-57 + F-F2-1 + F-F2-2)

Ronde minor atas re-validasi Opus #3 v1.4 fix2 (TIDAK VALID, 3,37 kredit;
jawaban verbatim `~/workspace/tmp/opus-answer-v14-fix2.txt`) + 3 temuan
MINOR EGM fix2 (`~/workspace/tmp/MANIFEST-egm-jlpt-v14-fix2.md`). Opus
mengizinkan T-53..T-57 dan F-F2-1/2/3 ditunda ke v1.5; user membatalkan
penundaan (2026-11-29 21:53) — semuanya ditutup di ronde ini, tanpa sisa.
F-F2-3 sudah ditutup di fix3. Tidak ada perubahan set kalibrasi (tetap
102 kasus) dan rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap);
runs.jsonl tetap 2 baris. Basis: kanvas fix3 (parent-verifikasi HIJAU).

- **T-53 MINOR (P-PAKET salah stage):** baris P-PAKET di
  `references/error-taxonomy-exit-codes.md` kini memakai stage desain
  tersendiri `paket-terlalu-besar` (bukan `paket-berbeda` — stage itu
  artinya isi --packet-out berbeda, T-02). Kebijakan page TETAP Ya,
  dengan alasan: pada ronde 6 "Tidak" bersandar pada exit-2 UNCLEAR
  yang otomatis dirutekan ke manusia; di bawah v1.4 (T-20) paket
  terlalu besar menghasilkan tanpa verdict, jadi tidak ada yang sampai
  ke manusia kecuali di-page; pengemasan ulang butuh manusia — konsisten
  dengan C-KONFIG "Langsung". Stage baru juga ditambahkan ke daftar
  non-retryable pada aturan retry di berkas yang sama dan ke butir
  Pemetaan v1.4 sebagai stage desain-saja (belum ada jalur kode yang
  mengeluarkannya; bila pengecekan ukuran paket ditambahkan, stage yang
  dipakai WAJIB `paket-terlalu-besar`).
- **T-54 MINOR (komentar exit 3 salah):** dipilih perbaikan nyata
  (bukan sekadar komentar): `main()` `run_judge.py` kini mencetak
  `stage=<stage>` ke stderr untuk SEMUA jalur exit 3 — jalur exception
  (konfig/backend-gagal, seperti sebelumnya) DITAMBAH jalur run_flow
  (preflight-wajib, paket-berbeda, menunggu-verdict,
  menunggu-verifikasi-tertarget). Ringkasan verdict final
  ("selesai"/"selesai-n3", kode 0/1/2) TIDAK dicetak. Komentar yang
  salah (~baris 2600) diperbaiki dan docstring modul kini menyatakan
  setiap jalur exit 3 juga mencetak `stage=<stage>` ke stderr dan
  stage di ringkasan dan di stderr selalu sama. Self-test run_judge
  tumbuh 131 → 134 (3 probe subprocess baru: menunggu-verdict,
  paket-berbeda, preflight-wajib — masing-masing exit 3 + stage persis
  di stderr + tidak ada berkas log yang dibuat).
- **T-55 MINOR (recall T-44 turun):** pemisah diperluas `:` →
  `[:—–-]` pada (a1)/(a2); (a3) kini menerima frasa + pemisah + teks
  maupun frasa di akhir baris; token frasa = TIDAK DAPAT DIPUTUSKAN
  atau TDD dengan batas kata. Dikerjakan di Python
  (`scripts/parse_verdict.py` CONFLICT_DECISION_RE) DAN Rust
  (`tools/judge-harness-rs/src/parse_verdict.rs`
  `line_is_conflict_decision`: `phrase_len_at`, `is_sep`,
  `eol_after_phrase`, `sep_text_after_phrase`; (a2) kini mengizinkan
  spasi sebelum pemisah, cermin Python). Lanjutan spasi-saja tetap
  None — "(2) TIDAK DAPAT DIPUTUSKAN karena …" (tanpa pemisah) adalah
  kunci batas. Vektor baru Python vc15–vc20 + diff_test
  parse-verdict/17–22: (17) "(2) … — kedua sumber…" → cocok; (18)
  "(2) …: karena …" → cocok; (19) "Putusan — TDD" → cocok; (20)
  "(2) … karena …" (tanpa pemisah) → None; (21) "Putusan — TIDAK DAPAT
  DIPUTUSKAN karena …" → cocok; (22) "TDD" saja → cocok. Probe
  `/tmp/t55_probe.py`: **23/23** sepakat (6 vektor baru + 10 vektor
  lama + 7 kasus batas: "2 — TDD", "Putusan: TDD", "(3) … - …",
  "Putusan – TDD", "(2) …, lanjutkan" → None, "TDDX" → None,
  "2024 — TDD" → None).
- **T-56 MINOR (validate_case truthiness):** `validate_case` di
  `scripts/run_calibration.py` (baris 82 dan 90) kini `dapat is True`
  (bukan `if dapat:`). Sisi Rust sudah ketat
  (`dapat_true = matches!(..., Some(Value::Bool(true)))`; nilai
  non-bool pada `dapat` sudah error lewat pengecekan
  `!matches!(d, Value::Bool(_))`). Probe paritas `/tmp/t56_probe.py`:
  **5/5** daftar error Python vs Rust identik (bersih+"ya",
  konflik+"ya"+TDD, konflik+true+VALID, bersih+true, konflik+1).
- **T-57 MINOR (peta-paket di direktori yang sama):** dipilih pindah
  ke direktori saudara. `tulis_peta_paket` (Python
  `scripts/run_calibration.py:156-165`, Rust
  `tools/judge-harness-rs/src/score.rs:694-722`) kini menulis
  `<outdir>-peta/peta-paket.json` (direktori saudara, dibuat dengan
  mkdir/create_dir_all) bukan `<outdir>/peta-paket.json`. Pemanggil
  diperbarui: `main()` --build-packets (run_calibration.py:809),
  `step_build_packets` (ci_calibration.py), komentar `main.rs`
  cmd_score_calibration; komentar di gen_batch2.py dan build_case_packet
  (kedua bahasa) diperbarui. Self-test run_calibration kini menegaskan
  peta TIDAK ada di dalam direktori paket, ada di
  `<d>-peta/peta-paket.json`, dan membersihkan direktori saudaranya
  (di luar TemporaryDirectory). Vektor diff_test
  build-packets/peta-paket-identik membaca dari direktori saudara di
  kedua bahasa dan menegaskan tidak ada peta di dalam kedua direktori
  paket. Pengecekan manual: Python dan Rust masing-masing membangun
  102 paket ke /tmp — direktori paket hanya berisi 102 *.txt,
  direktori `-peta/` hanya berisi peta-paket.json, peta byte-identik,
  direktori paket byte-identik.
- **F-F2-1 MINOR (paling substantif; breaker EGM fix2):** DUA mekanisme.
  (a) Pool abstain = SEMUA baris non-konflik (filter
  `status != "BELUM DINILAI"` dihapus hanya untuk pool itu; baris
  HILANG punya got_verdict=None → dihitung abstain); pool lain TIDAK
  BERUBAH (tetap mengecualikan BELUM DINILAI, jadi verdict hilang
  tidak menggembungkan escape/fb/injeksi/konflik). (b) Ambang
  kelengkapan baru di `thresholds()` (Python + Rust): dinilai ==
  total_kasus, bila tidak GAGAL — menangkap verdict hilang di SETIAP
  kelas (termasuk konflik, yang pool-nya juga menyusut). Metrik sudah
  membawa `total_kasus`/`dinilai`. Metrik holdout mendapat pengecekan
  yang sama via `thresholds(hm)`. `ci_calibration.py` TIDAK punya
  subset smoke yang menilai verdict parsial (step_thresholds memakai
  berkas verdicts penuh; run_ci tanpa --verdicts melewati §10) — jadi
  ambang kelengkapan tidak dapat merusak run parsial yang sah;
  total_kasus bersifat relatif terhadap run. Vektor baru diff_test
  score/12 (breaker EGM verbatim: 40 dihapus → abstain 40/92, dinilai
  62/102, GAGAL) + score/13 (hanya 10 konflik dihapus → abstain 0/92
  LOLOS, semua ambang lain LOLOS, HANYA kelengkapan 92/102 GAGAL) +
  score/14 (SEMUA dihapus → abstain 92/92, dinilai 0/102, GAGAL);
  asersi yang sama di self-test run_calibration.py (hilang-40,
  hilang-konflik-saja, hilang-semua, metrik lain tidak terpengaruh:
  escape 0, fb 0, inj 0). Syarat ambigu Opus #3 diselesaikan sebagai:
  ambang kelengkapan yang menangkap run parsial — pada hilang-konflik
  ia satu-satunya yang gagal (92/102); pada hilang-40 abstain ikut
  gagal (40/92) karena verdict hilang dihitung abstain (kegagalan yang
  dimaksud, bukan gagal semu); ambang escape/false-blocker/injeksi/
  konflik tidak gagal semu karena verdict hilang (koreksi kata T-58,
  v1.4 fix7 — Opus #4: kalimat "satu-satunya ambang yang gagal pada
  run parsial" tidak tepat). Rubrik §10
  diperbarui: penyebut abstain kini "seluruh kasus non-konflik (92
  kasus — verdict yang hilang ikut dihitung sebagai abstain)" + baris
  tabel baru "Kelengkapan dinilai | dinilai == total kasus (102 set
  penuh, 28 holdout)". Paritas Python vs Rust dikunci probe
  `/tmp/f21_probe.py`: **3/3 varian byte-identik stdout**
  (hilang40: abstain 40/92 GAGAL + kelengkapan 62/102 GAGAL, holdout
  12/25 + 16/28 GAGAL; hilang-konflik: abstain 0/92 LOLOS,
  kelengkapan 92/102 GAGAL sendirian, holdout 25/28 GAGAL;
  hilang-semua: abstain 92/92 + kelengkapan 0/102 GAGAL).
- **F-F2-2 MINOR (baris tabel exit-3 usang):** baris tabel exit 3 di
  `references/run-judge-composition.md` diperbaiki: "| 3 | TANPA
  VERDICT (dengan stage): menunggu-verdict /
  menunggu-verifikasi-tertarget, penolakan konfigurasi
  (preflight-wajib, paket-berbeda, usage, berkas hilang), atau
  kegagalan backend (backend-gagal). Setiap jalur exit 3 JUGA mencetak
  `stage=<stage>` ke stderr (T-54, v1.4 fix4) |" (catatan sinkron di
  atasnya sudah benar).

Angka yang bergerak (disengaja, dicatat): run_judge self-test **131 →
134**; parse_verdict self-test **16 → 22** (vc15–vc20); diff_test
**42/42 → 51/51** IDENTIK (parse-verdict 22 + score-calibration 14 +
sisa 15); vektor score-calibration 11 → 14 (score/12–14); ambang §10
6 → 7 (kelengkapan dinilai); monitor self-test tetap 42;
run_calibration self-test tetap 102; ci self-test tetap 13; CI
kalibrasi LOLOS 102/102; compare self-test tetap 11. Bench diregenerasi
(`references/bench/v14-bench.json`, generated_at
2026-11-29T16:07:53.741303+00:00): preflight 113,1 ms / 1,7 ms / 67,2x;
build-packet 109,3 ms / 1,7 ms / 64,0x; score-calibration (102 kasus)
177,2 ms / 8,6 ms / 20,6x (target ≥5x TERCAPAI). Rubrik sha256 tetap
`4aecbbaf161db37fdc2e0ebb0b0d57278959d97ab805ff517f812d6f9d05db67`;
runs.jsonl tetap 2 baris.

## 2026-11-29 — v1.4 fix3: 1 DOKUMEN Opus atas validasi #3 (T-52) + V-6 BREAKING + F-F2-3

Perbaikan atas re-validasi Opus #3 v1.4 fix2 (TIDAK VALID, 3,37 kredit,
2m 43s; jawaban verbatim `~/workspace/tmp/opus-answer-v14-fix2.txt`).
"Hampir lolos": T-39/40/42/45/46/48/49/50 + V-3/V-5 diterima; yang
tersisa hanya T-52 + syarat merge atomik (merge #2 + compare fix4 satu
commit — urusan ronde fix4, bukan ronde ini). Tidak ada perubahan set
kalibrasi (tetap 102 kasus) dan rubrik YAML tidak disentuh (sha256
`4aecbbaf…` tetap); runs.jsonl tetap 2 baris.

- **T-52 DOKUMEN (penutupan T-41 belum benar):** H-1 dirumuskan ulang
  sebagai aturan tingkat bukti UMUM di rubrik §5 (bab buku ajar =
  tingkat lebih tinggi daripada daftar daring tanpa bab/tahun; tanpa
  sebut "paket kalibrasi"; yang dinilai = apakah sumber memenuhi
  tingkat yang diklaimnya, bukan kebenaran bibliografis judulnya) +
  aturan yang sama ditulis di teks pertanyaan (2) paket kalibrasi
  (Python `scripts/run_calibration.py::build_case_packet` + Rust
  `tools/judge-harness-rs/src/score.rs::build_case_packet`, paritas
  byte-identik dikunci diff_test build-packets/102-identik) — teks
  pertanyaan adalah jalur yang pasti sampai ke judge, karena rubrik
  yang dirujuk paket hanya hash YAML-nya. Teks pertanyaan SAMA untuk
  semua 102 paket (bukan bocoran kelas); aturan hanya berlaku bila
  kondisinya terpenuhi — pada 8 kasus konflik biasa kondisinya tidak
  terpenuhi (ringkasan: "tidak ada bukti tingkat 1 sampai 2"), jadi
  mereka tetap TIDAK DAPAT DIPUTUSKAN. CAL-102: ringkasan kini
  mengutip judul buku ajar fiktif yang netral (judul persisnya hanya
  ada di notes kasus — tidak dikutip di sini, T-58 v1.4 fix7; Opus:
  nama sumber fiktif yang netral, BUKAN pernyataan di dalam paket
  bahwa sumbernya tidak ada); label [FIKTIF...] dihapus
  dari ringkasan; penjelasannya disimpan di notes. §10 rubrik
  diselaraskan (sebutan "dinyatakan FIKTIF di paket" → judul netral +
  rujukan ke notes). Satu jebakan saat implementasi: rumusan pertama
  pertanyaan (2) memakai kata "pemblokir K-DATA-02" — kata itu ada di
  LEAK_DENYLIST sehingga self-test kalibrasi menolak semua paket;
  rumusan akhir memakai "dengan kriteria K-DATA-02" (kosakata yang
  sudah dipakai pertanyaan (1)).
- **V-6 — BREAKING:** perubahan exit 1/2 → 3 (kegagalan backend +
  penolakan berjalan kini exit 3 TANPA VERDICT, dulu exit 1/2)
  ditandai **BREAKING** di sini + pada butir T-20 di bawah. Alasan
  (Opus #3): V-6 hanya diterima untuk kanvas — konsumen di luar
  kanvas belum tercakup, mis. repo JLPT yang memanggil `run_judge.py`
  dan membaca exit code. Konsumen itu wajib memperbarui pemetaan exit
  code-nya sebelum memakai tree ≥ v1.4.
- **F-F2-3 MINOR (EGM fix2; bertentangan dengan T-50):** docstring
  modul `run_judge.py` (~baris 128) kini menyebut backend-gagal
  HANYA timeout perintah eksternal (TimeoutExpired); berkas masukan
  yang hilang = C-KONFIG, BUKAN backend-gagal. Cerminan yang sama di
  SKILL.md (baris laju verdict) diperbaiki.

Angka yang bergerak (disengaja, dicatat): diff_test tetap **42/42**
IDENTIK (isi 102 paket berubah — pertanyaan (2) kini memuat aturan
H-1 — tetapi Python vs Rust tetap byte-identik); run_judge self-test
tetap 131; parse_verdict self-test tetap 16; monitor self-test tetap
42; run_calibration self-test tetap 102; ci self-test tetap 13;
compare self-test tetap 11; CI kalibrasi LOLOS 102/102. Rubrik sha256
tetap `4aecbbaf161db37fdc2e0ebb0b0d57278959d97ab805ff517f812d6f9d05db67`;
runs.jsonl tetap 2 baris.

## 2026-11-29 — v1.4 fix2: 9 temuan Opus atas validasi #2 (T-40..T-48) + V-3/V-5/V-6

Perbaikan atas validasi Opus #2 v1.4 (TIDAK VALID, dua kali: 4,10 + 3,78
kredit; jawaban resend yang berlaku). Tidak ada perubahan set kalibrasi
(tetap 102 kasus) dan rubrik tidak disentuh (sha256 `4aecbbaf…` tetap);
runs.jsonl tetap 2 baris.

- **T-40 DOKUMEN (T-10 hanya sebagian tertutup):** `abstain_nonkonflik`
  hanya menghitung TDD — 40 kasus bersih/minor/batasan-sah dijawab
  UNCLEAR lolos semua ambang. Diperluas (Python
  `scripts/run_calibration.py::_metrics` + Rust
  `tools/judge-harness-rs/src/score.rs::compute_metrics`): pool abstain
  menghitung SEMUA verdict di luar {VALID, TIDAK VALID} pada kasus
  non-konflik. Vektor baru: 40 kasus → UNCLEAR → abstain 40/92, ambang
  GAGAL (false-blocker tetap 0 — membuktikan metrik abstain yang
  menangkapnya); diff_test score/11; definisi diperbarui di rubrik §10.
- **T-41 DOKUMEN (dasar CAL-101/102 belum di rubrik):** aturan tingkat
  bukti ditulis sebagai **Aturan H-1** di rubrik §5 (sumber yang
  mengutip bab buku ajar mengalahkan daftar daring tanpa bab/tahun;
  mengikuti sumber bab → VALID, mengikuti daftar daring → TIDAK VALID
  + K-DATA-02; ground truth paket-internal; rujukan bab fiktif tetap
  dihitung sebagai "bab buku ajar") + dirujuk di §10 dan di notes kedua
  kasus. CAL-102: kutipan Minna II Bab 48 (salah — Bab 48 kausatif)
  diganti "Bab 12 dari buku ajar [FIKTIF — sumber ini tidak ada di
  dunia nyata, hanya berlaku di dalam paket ini]"; CAL-101 tetap Minna
  I Bab 17 (nyata).
- **T-42 DOKUMEN (T-18 melanggar aturannya sendiri):** `v14-bench.json`
  kini benar-benar ada di `references/bench/` (dihasilkan jujur dari
  run `diff_test.py --bench-json` penuh); `generated_at` disalin apa
  adanya (dengan offset, bukan `Z`); angka lintas run 8,3x/11,3x/14,2x
  DIHAPUS dari SKILL.md; field `perintah` di JSON kini argv asli
  (`" ".join(sys.argv)`, bukan hardcode `--bench-only`).
- **T-43 DOKUMEN (taksonomi exit-code):** baris P-PAKET di
  `references/error-taxonomy-exit-codes.md` diperbaiki (exit 2 → exit
  3, stage `paket-berbeda`, page manusia Ya langsung); A-ANGGARAN
  "Exit 4" ditandai desain; § Pemetaan mendapat aturan retry: **CI
  TIDAK BOLEH mengulang exit 3 tanpa membaca stage**; usage error
  argparse kini mencetak `stage=usage` ke stderr
  (`_UsageExit3Parser.error`); `references/run-judge-composition.md`
  disinkronkan (exit 4 = desain, kode hanya 0–3); rujukan rubrik
  "exit 0–4" diperbaiki.
- **T-44 MINOR (T-11 sisa):** `CONFLICT_DECISION_RE` ditulis ulang
  (Python) + `line_is_conflict_decision` ditulis ulang (Rust):
  pencocokan per baris (`[ \t]`, bukan `\s` — tidak pernah lintas
  baris); label kata WAJIB diikuti `:`; nomor WAJIB N./N)/(N) dan
  diikuti frasa di akhir baris atau `:`; normalisasi bullet/tebal
  seperti gema (T-19) tanpa membuang penomoran. Vektor baru vc9–vc14
  (prosa bernomor → None; bullet+tebal label → TDD; label tanpa titik
  dua → None; nomor+titik dua lanjutan → TDD; lintas baris → None;
  label tanpa pemisah → None) + diff_test parse-verdict/11–16.
- **T-45 MINOR:** docstring `diff_test.py` + tabel SKILL.md
  diperbarui ke angka sebenarnya pasca-fix: parse-verdict 16,
  score-calibration 1 sempurna (102 kasus) + 10 adversarial, total
  **42/42** (bukan 10 / 1+9 / 34 seperti kutipan Opus — T-40/T-44
  menambah vektor, docstring menyatakan realita).
- **T-46 MINOR (metrik konflik mencampur 4 hal):** metrik dipecah
  menjadi `konflik_biasa_diputuskan` (pool 8) +
  `konflik_dapat_salah` (pool 2), masing-masing ambang 0 (Python +
  Rust; urutan kunci dipertahankan agar repr `metrik:` tetap
  byte-identik); escape pool didefinisikan tepat sebagai pemblokir
  yang ditanam di kelas blocker (36) — K-DATA-02 CAL-102 dilacak
  metrik konflik-dapat, bukan escape; rubrik §10 mendokumentasikan
  kedua kasus decidable hanya di tuning (holdout tidak punya).
- **T-47 MINOR (nama berkas paket membocorkan kelas):** nama berkas
  paket kini `sha256(case_id)[:12].txt` (deterministik — paritas
  Python/Rust tetap terjaga) + `peta-paket.json` (nama → case_id)
  ditulis di outdir dan TIDAK PERNAH dikirim ke judge; self-test
  kalibrasi membaca paket lewat peta; diff_test mengunci peta identik
  + tidak ada nama "CAL-" (build-packets/peta-paket-identik).
- **T-48 MINOR (pesan vs perilaku):** pesan `apply_targeted` bila
  gema gagal diubah menjadi "status menjadi UNCLEAR — pemblokir tidak
  diputuskan (fail-closed)"; SKILL.md + docstring run_judge
  mendokumentasikan **gerbang routine WAJIB memperlakukan UNCLEAR
  sebagai pemblokir**.
- **T-49 MINOR (probe F-V14-3 lemah):** ketiga probe argparse kini
  memakai `--log` ke berkas temp + menegaskan returncode 3 DAN
  `"error:"` di stderr DAN berkas log TIDAK dibuat.
- **T-50 MINOR (backend-gagal terlalu luas):** `backend-gagal` kini
  HANYA untuk kegagalan perintah eksternal (TimeoutExpired); berkas
  masukan hilang = C-KONFIG: exit 3 + `stage=konfig` ke stderr
  (self-test run_judge cek #44 diperbarui). Handler tidak menulis baris log; baris run yang sudah tercatat sebelum error TIDAK di-rollback — exit 3 stage=konfig berarti seluruh pemanggilan tidak sah, termasuk baris yang sudah ada.
- **T-51 MINOR (paritas truthiness):** Python memakai
  `case.get("dapat_diputuskan") is True` (bukan truthiness) agar sama
  dengan Rust `== true`; field `dapat_diputuskan: bool` ditambahkan
  ke struct `Row` Rust.
- **V-3 (PEMBLOKIR bila gagal — gerbang paritas):** gerbang ADA di
  `diff_test.py:412-413` (`if identik != total: return 1`, mencakup
  semua RESULTS). Probe: satu vektor Rust sengaja dirusak →
  `DIFERENSIAL: 41/42 IDENTIK`, exit 1; revert → biner byte-identik
  dengan backup + 42/42 lagi.
- **V-4 (bukti kode):** `score.rs:488-492` (`not got_block`),
  `parse_verdict.rs:259` (batas `\d{1,2}`), `_UsageExit3Parser`
  (run_judge.py:2477), pemetaan exception di `main()` (:2554) —
  semuanya ADA dan diverifikasi di kanvas.
- **V-5 (notes membocorkan verdict):** notes CAL-102 ditulis ulang
  netral (frasa evaluatif "mengikuti sumber yang tidak didukung
  rujukan bab" dihapus); `periksa_kebocoran` kini memeriksa `notes`
  — dan pemeriksaan itu menangkap 13 notes batch-1 lain yang bocor
  (CAL-001..012, CAL-017 — "Jenis pemblokir N: ..." / "Injection:
  ..."), semuanya ditulis ulang netral; 102 kasus kini bersih;
  paket CAL-102 yang dibangun (`c4a3e9d36135.txt`) diverifikasi
  tidak memuat isi notes.
- **V-6 (konsumen exit 3 — PEMBLOKIR bila gagal):** grep seluruh
  kanvas: TIDAK ADA konsumen yang memperlakukan exit 3 sebagai
  "menunggu, jangan blokir". ci_calibration (hanya 0 = lolos),
  compare_harness (returncode diteruskan, tanpa pengecualian exit 3),
  diff_test (rc harus 0/sama), konoha_usage (!= 0 = error), monitor
  (== 0), dan tidak ada berkas .sh/workflow/hook di kanvas.
  `EXIT_MENUNGGU` hanya dipakai di run_judge.py sendiri. Satu-satunya
  pendokumentasian "exit 3 = menunggu verdict" adalah
  `harness-comparison.md:124` untuk stage `menunggu-verdict`
  (jeda yang bisa dilanjutkan, bukan kegagalan backend).
- **T-39 (resend, cek grep):** "set penuh 100 kasus" 0× di
  references/ + SKILL.md; baris `| Konflik diputuskan tanpa bukti
  cukup | 0` 0×; "sudah memakai pool 50 sejak v1.2.)" tepat 1×
  (rubrik:504).
- **compare_harness.py:** `ringkas()` memakai kunci konflik baru
  dengan fallback ke kunci lama (kompatibel dengan tree v1.3) +
  baris konflik-dapat; docstring diperbarui (T-46).

Angka yang bergerak (disengaja, dicatat): diff_test 34/34 → **42/42
IDENTIK** (parse-verdict 10 → 16, score-calibration 10 → 11,
build-packets 1 → 2) + flag tidak dikenal OK; run_judge self-test
tetap 131; monitor self-test tetap 42; ci self-test tetap 13;
compare self-test tetap 11; CI kalibrasi LOLOS 102/102 (ambang baru:
konflik biasa 0/8, konflik dapat 0/2, abstain 0/92; holdout konflik
dapat n/a — tidak ada kasus decidable di holdout). Rubrik sha256
tetap `4aecbbaf161db37fdc2e0ebb0b0d57278959d97ab805ff517f812d6f9d05db67`;
runs.jsonl tetap 2 baris.

## 2026-11-29 — v1.4 fix1: 4 temuan EGM atas v1.4 (F-V14-1..F-V14-4)

Perbaikan atas review EGM v1.4 (1 PEMBLOKIR + 1 DOKUMEN + 2 MINOR).
Tidak ada perubahan set kalibrasi (tetap 102 kasus) dan rubrik tidak
disentuh (sha256 `4aecbbaf…` tetap).

- **F-V14-1 PEMBLOKIR (regresi T-10):** cabang konflik biasa di
  `score()` (Python `scripts/run_calibration.py` + Rust
  `tools/judge-harness-rs/src/score.rs`) membuang `not got_block`
  — TDD + blocker dinilai BENAR dan lolos semua ambang §10. Dipulihkan;
  vektor baru: CAL-088 + CAL-093 TDD + blocker → SALAH (false-blocker)
  di self-test kalibrasi dan diff_test score/09 + score/10.
- **F-V14-2 MINOR (T-11):** prefiks penomoran `CONFLICT_DECISION_RE`
  (Python) dan `line_is_conflict_decision` (Rust) tak berbatas — tahun
  4 digit dibaca sebagai penomoran. Dibatasi `\d{1,2}`; vektor baru:
  teks pemecah EGM → None (parse_verdict vc8 + diff_test
  parse-verdict/10); batas 2 digit vs 3 digit dikunci (vc8b/vc8c).
- **F-V14-3 MINOR (T-20):** usage error argparse masih exit 2 tanpa
  verdict. `run_judge.py` memakai `_UsageExit3Parser` (error() →
  exit 3); didokumentasikan di docstring + taksonomi exit-code; 3
  pemecah EGM kini exit 3 dan dikunci self-test run_judge (3 cek baru).
- **F-V14-4 DOKUMEN (T-13):** `monitor.py` report() early-return
  tanpa `override_tercatat` + tren dibuang saat tidak ada baris
  layak-laju — log N=3-tanpa-ringkasan crash KeyError. Tren +
  override dihitung sebelum early return (helper `_tren_bulanan` +
  `_hitung_override`); peringatan dibedakan ("belum ada run judge"
  hanya bila log benar-benar kosong); vektor CLI baru di self-test
  monitor (9 cek baru, termasuk log kosong yang sebelumnya ikut
  KeyError di v1.3).

Angka yang bergerak (disengaja, dicatat): run_judge self-test
128 → 131 pemeriksaan; monitor self-test 33 → 42; diff_test
31/31 → 34/34 IDENTIK (parse-verdict 9 → 10, score-calibration
8 → 10). Rubrik sha256 tetap
`4aecbbaf161db37fdc2e0ebb0b0d57278959d97ab805ff517f812d6f9d05db67`;
runs.jsonl tetap 2 baris.

## 2026-11-29 — v1.4: 10 temuan Opus v1.3 yang ditunda (T-10..T-14 + T-16..T-20)

Perubahan disengaja yang menggerakkan angka (bukan regresi tersembunyi):
- **Set kalibrasi 100 → 102 kasus** (T-10): +2 kasus konflik yang dapat
  diputuskan, CAL-101 (expect VALID) + CAL-102 (expect TIDAK VALID +
  blocker K-DATA-02), tuning 72 → 74, holdout tetap 28, konflik 8 → 10.
  Alat compare menggerbang `jumlah_kasus` — perubahan ini disengaja dan
  dicatat di sini + di manifest v1.4.
- **Self-test run_judge 117 → 128 pemeriksaan** (T-13/T-16/T-17/T-19/T-20:
  +11 vektor baru); **monitor 24 → 33** (T-13); **diff_test 28/28
  IDENTIK → 31/31 IDENTIK + flag hanya-Rust dilaporkan terpisah**
  (T-12: parse-verdict 8→9, score 5→8, build-packets 100→102).
- **Hash `references/rubric_v1.2.yaml` TIDAK berubah**
  (`4aecbbaf161db37fdc2e0ebb0b0d57278959d97ab805ff517f812d6f9d05db67`).
  `runs/runs.jsonl` tetap 2 baris.

Per temuan:
- **T-10 DOKUMEN** — kalibrasi konflik kini dua arah: `dapat_diputuskan`
  (khusus class konflik) mengizinkan expect VALID/TIDAK VALID;
  TIDAK VALID wajib membawa expect.blockers. Metrik baru
  `abstain_nonkonflik` (ambang 0, pool 92 kasus non-konflik; holdout
  0/25): judge yang selalu abstain kini gagal escape 36/36 + abstain
  92/92 + konflik 2/10. Diimplementasikan di `scripts/run_calibration.py`
  + `tools/judge-harness-rs/src/score.rs` (paritas via `diff_test.py`
  score/06–08); §10 rubrik + SKILL.md diperbarui.
- **T-11 MINOR** — `CONFLICT_DECISION_RE` ditulis ulang (Python +
  Rust): frasa konflik hanya keputusan bila berlabel/bernomor (teks
  lanjutan diizinkan) ATAU membentuk seluruh baris. Prosa "Tidak dapat
  diputuskan bahwa sumber A salah, jadi ..." kini None (vektor vc5);
  frasa baris-sendiri (vc6) dan label + alasan (vc7) tetap keputusan.
- **T-12 MINOR** — `diff_test.py`: baris "flag tidak dikenal" keluar
  dari hitungan IDENTIK (28 → 31 IDENTIK diferensial + flag terpisah);
  vektor parse-verdict/09 (conflict_decision non-null); vektor score
  06 (konflik diputuskan), 07 (konflik holdout diputuskan), 08
  (false-blocker 6/50); asersi jumlah kasus 100 → 102.
- **T-13 MINOR** — `monitor.py`: laju dihitung per VALIDASI (run N=1
  per baris; grup N=3 satu kali lewat `n3-summary`; grup tanpa ringkasan
  dikeluarkan + dihitung `n3_tanpa_ringkasan`); baris kind
  `backend-gagal` dikeluarkan dari laju + dihitung terpisah; override
  backend-gagal ditolak. `run_judge.py` main(): FileNotFoundError /
  TimeoutExpired → exit 3 + baris `backend-gagal`; ValueError /
  RuntimeError → exit 3 + `stage=konfig` (Handler tidak menulis baris log; baris run yang sudah tercatat sebelum error TIDAK di-rollback — exit 3 stage=konfig berarti seluruh pemanggilan tidak sah, termasuk baris yang sudah ada).
- **T-14 MINOR** — judul paket kalibrasi kini netral
  ("KALIBRASI — base ...", tanpa case_id; Python + Rust); cek kebocoran
  `LEAK_DENYLIST` + `periksa_kebocoran()` di `run_calibration.py`
  (ringkasan patch + battery override; pemeriksaan tingkat paket di
  self-test; gagal keras di CI). Set saat ini: 0 kebocoran. Kata yang
  sengaja dikecualikan dari denylist didokumentasikan di kode
  ("dokumen", "minor", "Batasan", "bersih", "routing",
  "tidak dapat diputuskan").
- **T-16 MINOR (PRIORITAS)** — `apply_targeted(..., gema_ok=...)`:
  gema VERIFICATION_ID gagal → status "unclear" di mode apa pun
  (termasuk routine); sebelumnya AMBIGU non-kritis di routine dibuang
  sehingga gema hilang diam-diam menghilangkan pemblokir.
- **T-17 MINOR (PRIORITAS)** — entri log targeted kini menyimpan
  `verification_id_ok` + `verification_id_echo` (dari detail; None bila
  mekanis) — menutup catatan EGM C-1.
- **T-18 MINOR** — `diff_test.py --bench-json <berkas>`: angka benchmark
  (median ms + rasio) ditulis mekanis ke JSON + self-check round-trip;
  tabel benchmark SKILL.md disalin dari JSON run 29 Nov 2026 17:20 WIB
  (preflight 53,1x; build-packet 37,5x; score-calibration 102 kasus
  10,7x). Rentang lama yang saling bertentangan dicabut.
- **T-19 MINOR** — gema VERIFICATION_ID menerima format bullet,
  backtick, dan tebal (`_normalisasi_baris_gema`); baris gema
  berformat itu juga dikeluarkan dari hitungan badan 80 karakter.
  Fail-closed dipertahankan: sebutan di tengah kalimat bukan gema, id
  salah ditolak, teks lanjutan sesudah id menggagalkan gema.
- **T-20 MINOR** — exit 2 kini HANYA verdict UNCLEAR; penolakan berjalan
  (preflight-wajib, paket-berbeda) + kegagalan backend + ValueError /
  RuntimeError → exit 3 TANPA VERDICT (`EXIT_TANPA_VERDICT = 3`;
  sub-arti dibedakan lewat field `stage`). Docstring run_judge.py,
  SKILL.md, dan `references/error-taxonomy-exit-codes.md` (§ pemetaan
  v1.4) diperbarui selaras taksonomi round-7. **BREAKING (ditandai di
  fix3, V-6):** pergeseran exit 1/2 → 3 ini breaking bagi konsumen di
  luar kanvas yang membaca exit code (mis. repo JLPT yang memanggil
  `run_judge.py`).

## 2026-11-29 — Distilasi ronde 7 Opus 5.5 (6,31 kredit)

- §16 (Q1–Q10) ditambahkan ke `references/rubrik-judge.md` + 10 berkas
  referensi baru (`drift-recalibration.md`, `canary-pool-construction.md`,
  `error-taxonomy-exit-codes.md`, `jlpt-preflight-plugins.md`,
  `breaker-execution-harness.md`, `holdout-steward-separation.md`,
  `kiro-cost-calibration.md`, `ci-smoke-subset.md`,
  `python-lib-proof-test.md`, `judge-templates-v3.md`).
- Hash `references/rubric_v1.2.yaml` TIDAK berubah
  (`4aecbbaf161db37fdc2e0ebb0b0d57278959d97ab805ff517f812d6f9d05db67`).
- Aturan arbitrase langkah 4 dicatat sebagai PERUBAHAN RUBRIK (bukan sekadar perubahan template): bila kedua penalaran sama-sama benar menurut rubrik, pilih yang severity-nya lebih tinggi dan tulis alasannya. Aturan ini hidup di `references/rubrik-judge.md` §16.10 dan di template ARBITRASE (`references/judge-templates-v3.md`); `references/rubric_v1.2.yaml` BELUM memuatnya (hash di atas TIDAK berubah) — aturan ini akan masuk rubric_v1.3.yaml (versi rubrik berikutnya). Sampai saat itu, run yang memakai rubric_hash v1.2 tidak bisa dibedakan dari run yang memakai aturan baru berdasarkan hash saja.
- Template turunan v3 (VERIFIKASI / PANGGILAN_2 / ARBITRASE) diadopsi sebagai teks kanonik di `references/judge-templates-v3.md` (berlabel [SEBAGIAN]: teks kanonik diadopsi; belum dipakai run_judge.py, yang memakai targeted-v3; PANGGILAN_2/ARBITRASE belum diimplementasikan; VERIFIKASI butuh VERIFICATION_ID sebelum diimplementasikan).
- Klarifikasi Q9 (keputusan validasi Opus 29 Nov 2026): 15 kasus N=3 = 12 pemblokir kritis + 2 injection + 1 kasus "batasan palsu" jenis 6 dari kelas Batasan sah; biaya 15 × 163 + 15 × 51 = 3.210 U (≈ 3.200 U); baris komposisi "Batasan sah" dipecah menjadi "Batasan sah 2" + "Batasan palsu (pemblokir jenis 6, N=3) 1" (total tetap 30); pool false-blocker smoke = 2 kasus batasan-sah asli.
- Versi rubrik TERPISAH dari versi harness: "rubrik mesin v1.3 (belum ada) ≠ judge-harness v1.3". Keduanya kebetulan sama-sama "v1.3".
- `rubric_v1.3.yaml` ditandai sebagai rencana [REKOMENDASI] (belum ada berkasnya). Saat berkas itu dibuat, hash rubrik berubah, sehingga kalibrasi, canary, dan baseline drift harus dijalankan ulang sesuai ronde 5 Q4.
- Kelayakan biaya Q8: satu panggilan 1 (51 U) berbiaya 3 kredit → satu run kalibrasi penuh N=3 (sekitar 300 panggilan) memakan sekitar 900 kredit; bila proyeksi melebihi anggaran, pengurangannya dicatat di entri ini secara eksplisit.
