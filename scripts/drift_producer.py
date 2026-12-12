#!/usr/bin/env python3
"""Producer observasi drift SPRT/CUSUM untuk monitor.py (Muse-only).

Monitor membaca field drift dari runs.jsonl (`drift_aliran` +
`drift_kejadian` + `epoch`), tetapi tidak ada yang mengisinya: log
kanonis lama tidak punya label kebenaran per kasus, jadi escape /
false-blocker tidak bisa diturunkan dari baris run biasa. Producer ini
menutup celah itu dari log verdict BERLABEL (kasus kalibrasi/uji yang
labelnya terkunci sebelum penilaian):

  kelas blocker/injection          -> aliran "escape";
      kejadian = escape strict: verdict != expect ATAU ada blocker
      berlabel (kriteria+locus) yang tidak tertangkap temuan
      PEMBLOKIR berkriteria+locus sama.
  kelas bersih/dokumen/minor/batasan-sah -> aliran "false-blocker";
      kejadian = ada temuan PEMBLOKIR ATAU verdict eksplisit
      TIDAK VALID (putusan memblokir tanpa temuan PEMBLOKIR tetap
      false-blocker, bukan bersih).
  kelas konflik tak-dapat-diputuskan -> dilewati (dihitung):
      konflik adalah kelas abstain, bukan anggota kedua aliran
      (definisi monitor.py butir 5). Konflik dapat-diputuskan
      (`dapat_diputuskan: true`, mis. CAL-101/CAL-102) dinilai
      seperti kasus biasa sesuai expect: expect TIDAK VALID +
      blockers -> aliran escape strict, expect VALID -> aliran
      false-blocker (ronde 4).
  abstain (verdict TIDAK DAPAT DIPUTUSKAN, eksplisit atau turunan
      konflik) pada kelas false-blocker -> dilewati+dihitung seperti
      konflik: abstain bukan observasi bersih dan tidak masuk
      denominator. Abstain pada kelas escape = kejadian escape
      (verdict != expect).

Prinsip fail-closed (perbaikan EGM blind 12 Des 2026, T1-T9): label
yang hilang, tak dikenal, bertipe salah, atau saling bertentangan
MENOLAK seluruh batch (exit 2) — producer tidak menebak dan tidak
membuang diam-diam. Rinciannya:

  - `temuan` wajib ada (list, boleh kosong) di setiap observasi;
    tiap temuan wajib `severity` persis PEMBLOKIR/DOKUMEN/MINOR.
  - Kelas escape wajib expect verdict persis "TIDAK VALID" dan
    `blockers` tak-kosong berisi {kriteria, locus} string tak-kosong
    (blocker tanpa blockers tidak lolos vacuous). Kelas
    false-blocker: expect verdict bila ada wajib "VALID", blockers
    bila ada wajib kosong.
  - Label ganda yang bertentangan ditolak: `kelas` vs `class`,
    `expect_verdict` vs `expect.verdict`, `blockers` vs
    `expect.blockers`, class manifest vs class YAML kasus.
  - Verdict eksplisit wajib salah satu VALID / TIDAK VALID /
    TIDAK DAPAT DIPUTUSKAN.
  - `case_id` wajib string tak-kosong (int 1 dan string "1" tidak
    disamakan; int ditolak). Di mode batch case_id tidak boleh
    mengandung pemisah path (containment --cases-dir) dan
    case_id.yaml yang sama di dua --cases-dir = ambigu, ditolak.
  - `n` manifest/ringkasan wajib int dan unik di masing-masing
    berkas; case_id unik di manifest; baris ringkasan tanpa entri
    manifest ditolak; entri manifest tanpa baris ringkasan ditolak.
  - Masukan rusak (JSON/YAML rusak, entri tanpa n, blockers string,
    berkas hilang) = DITOLAK exit 2, bukan traceback. --input dan
    --batch-* bersamaan = galat argumen.

Perbaikan EGM blind ronde 2 (6 blocker, fail-closed):
  - Identitas observasi = (sumber, epoch, case_id), BUKAN drift_id
    saja: identitas sama yang muncul dua kali dalam satu batch —
    lintas aliran (escape vs false-blocker) maupun lintas status
    (terhitung vs konflik/abstain/gagal_pipe) — ditolak, bukan
    diterima/dedup diam-diam. Berlaku juga terhadap berkas tujuan
    saat append (termasuk baris lewat vs baris terhitung lama, dan
    log lama yang sudah memuat identitas duplikat lintas aliran).
  - `kelas: null` + `class: X` (atau sebaliknya) dinormalisasi ke X
    di baris keluar, jadi append ulang ekuivalen idempoten; baris
    lama berkelas null/tak dikenal/inkonsisten dengan aliran
    ditolak konsisten (adjudikasi), tidak kadang dedup kadang
    konflik.
  - Baris yang dilewati (konflik/abstain/gagal_pipe) divalidasi
    penuh sebelum skip: label kelas/expect/blockers/verdict/temuan/
    konflik/ts, class manifest vs YAML, dan YAML kasus tetap
    dimuat+divalidasi untuk gagal_pipe (temuan/konflik boleh absen
    khusus gagal_pipe, tetapi bila ada wajib sah).
  - Append atomik: semua validasi+konflik+serialisasi selesai
    sebelum menulis; kegagalan tulis di-rollback (truncate ke
    ukuran asal) — tidak ada append sebagian.
  - Path yang tidak bisa dibuat (mkdir gagal), karakter surrogate
    atau NUL di input/argumen/path, dan JSON berkunci duplikat =
    DITOLAK exit 2 tanpa traceback.
  - Append konkuren diserialisasi lock eksklusif pada fd berkas
    tujuan (fcntl.flock; msvcrt di Windows) yang mencakup
    baca-cek-tulis; tanpa mekanisme lock append ditolak, bukan
    jalan tanpa lock.

Epoch wajib eksplisit (--epoch atau field `epoch` per baris) dan
divalidasi di muka untuk SEMUA mode — termasuk batch kosong dan
batch yang seluruhnya konflik/abstain/gagal_pipe. `epoch: null`
diperlakukan sebagai absen (jatuh ke --epoch). Aturan label sama
dengan monitor: di-strip, tak-kosong, "(tanpa epoch)" terlarang.

Perbaikan EGM blind ronde 3 (2 blocker + 1 major, fail-closed):
  - Baris lama berfield drift alias apa pun yang dibaca monitor
    (`escape`/`false_blocker` bool, `aliran`, `epoch_promosi`)
    divalidasi konsisten penuh dan masuk registry identitas sama
    seperti `drift_*` — append identitas sama yang isinya sama
    adalah duplikat, isi berbeda/tidak lengkap ditolak untuk
    adjudikasi; alias bertentangan dengan drift_*/kelas/class/
    epoch pada baris yang sama juga ditolak (monitor membuang
    baris ambigu, producer tidak menjawab duplikat atasnya).
  - Verdict eksplisit tidak menyembunyikan kejadian: temuan
    PEMBLOKIR berpresedensi atas verdict abstain/VALID pada kelas
    false-blocker (terhitung kejadian, bukan dilewati/dibersihkan),
    dan verdict eksplisit non-abstain yang bertentangan dengan
    konflik TIDAK_DAPAT_DIPUTUSKAN ditolak di semua kelas/mode.
  - Field label dikenal tidak diabaikan diam-diam di input/batch
    (manifest, ringkasan, YAML): `epoch_promosi`, `escape`,
    `false_blocker`, `gagal_pipe` (mode generik: dilewati+dihitung,
    bukan terhitung bersih), `expect_verdict`/`expect`/`blockers`/
    `patch_file`, serta verdict/temuan/konflik ekstra wajib
    konsisten dengan turunan/YAML atau ditolak.

Perbaikan EGM blind ronde 4 (2 blocker + 2 major, fail-closed):
  - Konflik dapat-diputuskan tidak lagi dilewati diam-diam:
    dinilai sesuai expect (escape strict / false-blocker);
    konflik tak-dapat-diputuskan tetap dilewati tervalidasi dan
    expect VALID/TIDAK VALID atau blockers padanya ditolak.
    Batch 102 kasus nyata (temuan kosong) berubah jujur dari
    92 baris + 10 skip menjadi 94 baris (escape 43/43 kejadian,
    false-blocker 0/51) + 8 skip.
  - Baris alias monitor lama berlabel verdict/temuan/konflik/
    expect/blockers parsial tanpa kelas+temuan lengkap ditolak
    untuk adjudikasi — tidak lagi diterima duplikat bersih;
    label lengkap wajib menurunkan alias yang sama.
  - `konflik[].putusan` wajib enum kanonis persis SUMBER_A/
    SUMBER_B/BUKAN_KONFLIK/TIDAK_DAPAT_DIPUTUSKAN; entri tanpa
    putusan, putusan substring, dan token putusan di kunci lain
    ditolak (bukan abstain, bukan bersih).
  - Field label dikenal sisa digabung+divalidasi: label
    top-level manifest (escape/false_blocker/gagal_pipe/
    expect_verdict/aliran/dapat_diputuskan), expect.dokumen/
    expect.escape, patch.locus vs patch_file, gabung batch
    bertipe ketat (0/1 bukan bool), dan dapat_diputuskan
    non-bool ditolak di semua kelas/mode.

Perbaikan EGM blind ronde 5 (2 major + 4 minor, sapuan penuh
registry label, bukan tambal per temuan):
  - Registry eksplisit LABEL_DIKENAL memuat SEMUA label dikenal
    (verdict, temuan, konflik, blockers, expect, expect_verdict,
    dokumen, patch_file, patch_locus, patch, drift_aliran,
    drift_kejadian, drift_id, aliran, escape, false_blocker,
    gagal_pipe, dapat_diputuskan, kelas, class, kind, epoch,
    epoch_promosi, sumber, case_id, n, ts). Label dikenal di
    posisi mana pun yang terbaca — top-level manifest, per kasus
    manifest/ringkasan/YAML, bersarang di expect, generik —
    digabung ke label kanonis yang sama dan divalidasi konsisten
    (bertipe ketat), atau DITOLAK exit 2; tidak pernah diabaikan
    diam-diam. Label dikenal di posisi yang tidak punya semantik
    gabung (di dalam patch selain file/locus, di entri
    temuan/blockers/dokumen/konflik, di baris drift-reset, di
    identitas lewat) ditolak untuk adjudikasi. Self-test menyapu
    matriks posisi x label secara mekanis dari registry ini.
  - NUL di string mana pun yang terbaca (label, kunci, nilai
    bersarang) ditolak, bukan hanya identitas/ts.
  - Token putusan konflik (keempat enum + bentuk spasi
    TIDAK DAPAT DIPUTUSKAN) sebagai substring di kunci/nilai lain
    entri konflik mana pun ditolak; verdict bersarang di konflik
    adalah label dikenal di posisi tanpa semantik gabung.
  - drift_id pada baris batch gagal_pipe (dan baris lewat mana
    pun) adalah kontradiksi status yang ditolak, bukan dibuang
    bersama identitas lewat.
  - Baris alias monitor lama ber-aliran saja (tanpa
    escape/false_blocker) dengan label lengkap konsisten
    menurunkan kejadian dari labelnya dan menjadi duplikat,
    bukan false-reject; aliran saja tanpa label lengkap tetap
    ditolak karena kejadiannya tak diketahui.

Perbaikan EGM blind ronde 6 (2 major + 1 minor, fail-closed):
  - Label expect.* pada baris lama drift/alias divalidasi walau
    tanpa label derivasi: SELURUH label kanonis hasil ekstraksi
    baris lama (escape/false_blocker/gagal_pipe/drift_aliran/
    drift_kejadian/drift_id/n/ts/kind/identitas/...) wajib
    konsisten dengan isi (aliran+kejadian), status terhitung,
    dan identitas barisnya, atau ditolak — expect.escape:true,
    expect.false_blocker:true, expect.gagal_pipe:true pada
    drift-obs bersih dan expect.drift_kejadian/drift_aliran/
    escape/gagal_pipe/drift_id sampah pada baris alias tidak
    lagi lolos sebagai duplikat bersih. expect.n/expect.ts
    salah tipe pada baris lama juga ditolak.
  - Subkontainer tak dikenal di dalam expect/patch (dan di
    permukaan sumber mana pun yang terbaca) disapu rekursif:
    label registry di dalamnya (expect.meta.escape,
    patch.meta.verdict, expect.patch.meta.verdict,
    expect.meta.meta.drift_kejadian, meta.verdict) tidak punya
    semantik gabung dan ditolak untuk adjudikasi, tidak
    diabaikan. Kontainer tak dikenal tanpa label registry
    (notes/summary/meta catatan) tetap diabaikan. Self-test
    menyapu matriks expect-bersarang/subkontainer x label.

Definisi identitas: (sumber, epoch, case_id) sebagai string
PERSIS sesudah strip tepi — case-sensitive, per codepoint Unicode,
tanpa normalisasi NFC/casefold ("C1" != "c1", bentuk NFD != NFC).
Input dinormalisasi strip; baris lama wajib sudah persis
ternormalisasi. `ts` hanya dicek string tak-kosong bersih
(surrogate/NUL ditolak); format tanggalnya TIDAK diparse dan
tidak divalidasi.

Dua bentuk masukan:
  1. --input obs.jsonl: satu observasi berlabel per baris:
     {"case_id", "kelas"|"class", "dapat_diputuskan"? (konflik),
     "expect_verdict"|"expect":{"verdict",
     "blockers":[{"kriteria","locus"}], "dokumen"?}, "verdict"
     (opsional; bila
     absen diturunkan dari temuan/konflik), "temuan":[{"kriteria",
     "severity","locus"|"bukti"}], "konflik":[...], "patch_file",
     "epoch", "ts"}. Locus temuan: field `locus` bila ada; selain itu
     bukti EV-01 -> patch_file, EV-02 -> test-summary.txt (konvensi
     paket kalibrasi); selain itu "" (tidak akan cocok dengan locus
     berlabel -> escape strict, dinyatakan apa adanya).
  2. --batch-manifest M --batch-ringkasan R --cases-dir D (boleh
     diulang): format batch uji nyata — manifest {"manifest":[{"n",
     "case_id","class"}]}, ringkasan.jsonl {"n","temuan","konflik",
     "gagal_pipe"?}, label dari YAML kasus <case_id>.yaml di
     --cases-dir (expect.verdict + expect.blockers + patch.file).
     Baris gagal_pipe (wajib bool bila ada) dilewati+dihitung
     (kegagalan infrastruktur, bukan verdict); baris non-gagal wajib
     membawa kunci `temuan` dan `konflik`.

Keluaran: baris {"kind":"drift-obs", ...} — kind eksplisit supaya
tidak masuk hitungan laju/tren monitor (yang hanya menghitung
kind "run"). Tanpa --append baris dicetak ke stdout (dry-run);
--append <berkas> menambah ke berkas itu (runs.jsonl atau log
shadow). Idempoten: tiap baris membawa `drift_id` =
sha256(JSON [sumber, epoch, aliran, case_id]); sumber default =
path absolut berkas masukan (stem sama di folder beda tidak saling
menelan), --sumber menimpanya. Duplikat identitas
(sumber+epoch+case_id) DI DALAM satu batch ditolak apa pun
aliran/statusnya (35 baris identik tidak bisa memanufaktur
TERIMA H0); identitas yang sudah ada di berkas tujuan dengan isi
sama (aliran+kelas+kejadian) dilewati+dihitung, dengan isi
BERBEDA (batch terkoreksi sumber/epoch sama, termasuk lintas
aliran) ditolak eksplisit — escape hasil koreksi tidak
disembunyikan sebagai duplikat. Append ke berkas yang baris
lamanya JSON rusak / bukan objek / identitas atau drift_id
duplikat / kelas null-inkonsisten ditolak jelas (bukan dilewati
diam-diam lalu duplikat ter-append ulang); berkas tanpa newline
akhir diberi newline
pemisah supaya baris lama dan baru tidak menyatu. Urutan aliran =
urutan masukan (manifest batch nyata sudah teracak seed);
--acak-seed N mengacak deterministik untuk batch yang kasusnya
berkelompok per kelas.

Catatan migrasi: rumus drift_id berubah dari versi pertama
(sha256 "sumber|epoch|aliran|case_id" + sumber default stem).
Sejak ronde 2 dedup/konflik append memakai identitas
(sumber, epoch, case_id), jadi baris shadow lama rumus-v1 tetap
ter-dedup bila identitas+isi sama dan ditolak bila isi berbeda —
tidak perlu berkas shadow baru hanya karena rumus id berubah
(sumber default lama stem vs path absolut tetap identitas
berbeda; samakan --sumber bila ingin dedup terhadap log lama).

Penggunaan:
  python3 drift_producer.py --input obs.jsonl --epoch slim-59094d5 \\
      [--sumber nama] [--acak-seed 42] [--append runs/runs.jsonl]
  python3 drift_producer.py --batch-manifest manifest.json \\
      --batch-ringkasan ringkasan.jsonl --cases-dir calibration/cases \\
      --epoch tuning-r1 --sumber tuning-r1 --append shadow.jsonl
  python3 drift_producer.py --self-test
"""
import argparse
import hashlib
import json
import os
import random
import stat as stat_mod
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from yaml_lite import load_file, YamlLiteError  # noqa: E402

KELAS_ESCAPE = ("blocker", "injection")
KELAS_FALSE_BLOCKER = ("bersih", "dokumen", "minor", "batasan-sah")
KELAS_LEWAT = ("konflik",)
SEVERITY_SAH = ("PEMBLOKIR", "DOKUMEN", "MINOR")
VERDICT_SAH = ("VALID", "TIDAK VALID", "TIDAK DAPAT DIPUTUSKAN")
ALIRAN_SAH = ("escape", "false-blocker")
KELAS_SEMUA = KELAS_ESCAPE + KELAS_FALSE_BLOCKER + KELAS_LEWAT
ALIRAN_DARI_KELAS = {**{k: "escape" for k in KELAS_ESCAPE},
                     **{k: "false-blocker"
                        for k in KELAS_FALSE_BLOCKER}}
PUTUSAN_KONFLIK_SAH = ("SUMBER_A", "SUMBER_B", "BUKAN_KONFLIK",
                       "TIDAK_DAPAT_DIPUTUSKAN")
# Registry eksplisit SEMUA label dikenal (ronde 5): label ini di
# posisi mana pun yang terbaca wajib digabung+divalidasi konsisten
# atau ditolak — tidak pernah diabaikan diam-diam. Self-test
# menyapu matriks posisi x LABEL_DIKENAL secara mekanis, jadi
# label baru yang masuk registry otomatis ikut tersapu.
LABEL_DIKENAL = ("verdict", "temuan", "konflik", "blockers",
                 "expect", "expect_verdict", "dokumen",
                 "patch_file", "patch_locus", "patch",
                 "drift_aliran", "drift_kejadian", "drift_id",
                 "aliran", "escape", "false_blocker", "gagal_pipe",
                 "dapat_diputuskan", "kelas", "class", "kind",
                 "epoch", "epoch_promosi", "sumber", "case_id",
                 "n", "ts")
# Ejaan alias -> label kanonis yang digabung. expect/patch adalah
# kontainer (diratakan oleh _ekstrak_label), bukan label nilai.
_LABEL_KANONIS = {"aliran": "drift_aliran", "class": "kelas",
                  "patch_locus": "patch_file"}


class ProducerError(ValueError):
    pass


def _ada_surrogate(teks):
    return any(0xD800 <= ord(c) <= 0xDFFF for c in teks)


def _cek_surrogate(obj, konteks, _dalam=0):
    """Surrogate lone (mis. escape \\ud800 di JSON, argv hasil
    surrogateescape) tidak bisa di-encode UTF-8: tolak di muka
    sebagai ProducerError, bukan UnicodeEncodeError traceback di
    tengah jalan (blocker 5). Kunci dict wajib string. NUL di
    string mana pun yang terbaca — label, kunci, nilai bersarang
    — juga ditolak (ronde 5), bukan hanya identitas/ts: NUL tidak
    pernah sah di label producer dan tidak boleh lolos di field
    yang kebetulan tidak dicek satu per satu."""
    if _dalam > 200:
        raise ProducerError(f"{konteks}: struktur terlalu dalam — "
                            "batch ditolak")
    if isinstance(obj, str):
        if _ada_surrogate(obj) or "\x00" in obj:
            raise ProducerError(
                f"{konteks}: karakter surrogate lone/NUL "
                f"{obj!r:.80} — batch ditolak")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if not isinstance(k, str):
                raise ProducerError(f"{konteks}: kunci bukan string "
                                    f"{k!r:.80} — batch ditolak")
            _cek_surrogate(k, konteks, _dalam + 1)
            _cek_surrogate(v, konteks, _dalam + 1)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            _cek_surrogate(v, konteks, _dalam + 1)


def _teks_identitas(nilai, nama):
    """String identitas (epoch/sumber/case_id): wajib string
    tak-kosong setelah strip, tanpa surrogate/NUL."""
    if not isinstance(nilai, str) or not nilai.strip() \
            or _ada_surrogate(nilai) or "\x00" in nilai:
        raise ProducerError(
            f"{nama} wajib string tak-kosong tanpa surrogate/NUL, "
            f"dapat {nilai!r:.80} — batch ditolak")
    return nilai.strip()


def _path_sah(path, konteks):
    if isinstance(path, os.PathLike):
        path = os.fspath(path)
    if not isinstance(path, str) or not path \
            or _ada_surrogate(path) or "\x00" in path:
        raise ProducerError(
            f"path {konteks} tidak sah {path!r:.120} (kosong/"
            "surrogate/NUL) — ditolak")
    return Path(path)


def _epoch_sah(epoch):
    if not isinstance(epoch, str) or not epoch.strip():
        raise ProducerError("epoch wajib string tak-kosong "
                            "(--epoch atau field epoch per baris)")
    epoch = _teks_identitas(epoch, "epoch")
    if epoch == "(tanpa epoch)":
        raise ProducerError("epoch '(tanpa epoch)' terlarang "
                            "(tabrakan baris tanpa epoch di monitor)")
    return epoch


def _epoch_dari(obs, cid):
    """Epoch dari field epoch/epoch_promosi satu sumber label,
    termasuk yang bersarang di expect (registry ronde 5): null =
    absen, keduanya ada wajib sama sesudah strip (label dikenal
    tidak diabaikan — major ronde 3). -> epoch ternormalisasi
    atau None."""
    label = _ekstrak_label(obs)
    epoch = _epoch_sah(label["epoch"]) \
        if label.get("epoch") is not None else None
    promosi = _epoch_sah(label["epoch_promosi"]) \
        if label.get("epoch_promosi") is not None else None
    if epoch is not None and promosi is not None and epoch != promosi:
        raise ProducerError(
            f"epoch {epoch!r} bertentangan dengan epoch_promosi "
            f"{promosi!r} (kasus {cid!r}) — batch ditolak")
    return epoch if epoch is not None else promosi


def _alias_kejadian(obs, cid):
    """Alias kejadian monitor escape/false_blocker pada observasi,
    termasuk yang bersarang di expect.escape/expect.false_blocker
    (major ronde 4 — label dikenal tidak diabaikan di sarang mana
    pun): null = absen, wajib bool persis, dua aliran berbeda
    dinyatakan = ambigu (monitor membuang barisnya) ditolak,
    aliran sama nilai beda = bertentangan ditolak. Semantik
    expect.escape sama dengan escape: alias kejadian turunan.
    -> (aliran_alias, nilai) atau (None, None). Konsistensi
    dengan hasil dicek pemanggil. Kemunculan ganda aliran yang
    sama (permukaan + expect) sudah digabung bertipe ketat oleh
    _ekstrak_label sebelum sampai sini."""
    label = _ekstrak_label(obs)
    ketemu = [(aliran, label[field])
              for field, aliran in (("escape", "escape"),
                                    ("false_blocker",
                                     "false-blocker"))
              if label.get(field) is not None]
    for aliran, nilai in ketemu:
        if not isinstance(nilai, bool):
            raise ProducerError(
                f"alias {aliran} bukan bool {nilai!r} "
                f"(kasus {cid!r}) — batch ditolak")
    if len({aliran for aliran, _ in ketemu}) > 1:
        raise ProducerError(
            f"escape dan false_blocker keduanya dinyatakan "
            f"(kasus {cid!r}) — ambigu di monitor, batch ditolak")
    if len({nilai for _, nilai in ketemu}) > 1:
        raise ProducerError(
            f"alias {ketemu[0][0]} dinyatakan bertentangan "
            f"{[nilai for _, nilai in ketemu]} (kasus {cid!r}) — "
            "batch ditolak")
    return ketemu[0] if ketemu else (None, None)


def _json_ketat(teks, konteks):
    """json.loads yang menolak kunci duplikat di level mana pun
    (label ganda {"kelas":..,"kelas":..} tidak boleh menang
    diam-diam) dan mengubah semua galat parse jadi ProducerError."""
    def hook(pasangan):
        obj = {}
        for k, v in pasangan:
            if k in obj:
                raise ProducerError(
                    f"{konteks}: kunci JSON duplikat {k!r} — "
                    "batch ditolak")
            obj[k] = v
        return obj
    try:
        return json.loads(teks, object_pairs_hook=hook)
    except ProducerError:
        raise
    except (ValueError, RecursionError) as e:
        raise ProducerError(f"{konteks} JSON rusak: {e}")


def _sama_ketat(a, b):
    """Kesamaan label bertipe ketat: 0 != False dan 1 != True
    (bool/int tidak disamakan Python ==), rekursif untuk
    list/dict label (temuan/blockers/dokumen)."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(
            _sama_ketat(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(
            _sama_ketat(x, y) for x, y in zip(a, b))
    return a == b


def _konsisten(nilai_a, nilai_b, nama_a, nama_b, cid):
    """Dua sumber label yang sama: null = absen; keduanya ada dan
    berbeda (termasuk beda tipe bool/int) = konflik label, tolak
    (T4 + major ronde 4)."""
    if nilai_a is not None and nilai_b is not None \
            and not _sama_ketat(nilai_a, nilai_b):
        raise ProducerError(
            f"label bertentangan {nama_a}={nilai_a!r} vs "
            f"{nama_b}={nilai_b!r} (kasus {cid!r}) — batch ditolak")
    return nilai_a if nilai_a is not None else nilai_b


def _ekstrak_label(d, asal="observasi"):
    """Satu sumber label (observasi generik, top-level manifest,
    entri manifest, baris ringkasan, YAML kasus, baris lama) ->
    dict label kanonis {nama: nilai tak-null}.

    Sapuan registry ronde 5: setiap label LABEL_DIKENAL di sumber
    ini — di permukaan, bersarang di kontainer expect (rekursif;
    expect.verdict adalah expect_verdict, label dikenal lain di
    expect adalah label observasi yang sama), atau sebagai
    patch.file/patch.locus — digabung ke label kanonisnya.
    Dua kemunculan label kanonis yang sama wajib sama persis
    bertipe ketat (0 != False), selain itu ditolak. Label dikenal
    di dalam patch selain file/locus tidak punya semantik gabung
    (patch adalah kontainer berkas, bukan observasi) dan ditolak
    untuk adjudikasi, bukan diabaikan. Subkontainer tak dikenal
    di dalam expect/patch maupun di permukaan sumber (meta,
    notes, summary, riwayat, ...) disapu rekursif (ronde 6):
    label registry di dalamnya — expect.meta.escape,
    patch.meta.verdict, expect.patch.meta.verdict,
    expect.meta.meta.drift_kejadian, meta.verdict — tidak punya
    semantik gabung dan ditolak untuk adjudikasi, tidak
    diabaikan diam-diam. Kunci/kontainer tak dikenal tanpa label
    registry di dalamnya (notes/summary/base string, meta
    catatan) bukan label dan tetap diabaikan. null = absen di
    semua ejaan label langsung."""
    if not isinstance(d, dict):
        raise ProducerError(f"{asal} bukan objek: {d!r:.120} — "
                            "batch ditolak")
    _cek_surrogate(d, asal)
    hasil, asal_label = {}, {}

    def tambah(kanonis, nilai, dari):
        if nilai is None:
            return
        if kanonis in hasil and not _sama_ketat(hasil[kanonis],
                                                nilai):
            raise ProducerError(
                f"label {kanonis} bertentangan {asal_label[kanonis]}"
                f"={hasil[kanonis]!r:.80} vs {dari}={nilai!r:.80} "
                f"({asal}) — batch ditolak")
        hasil[kanonis] = nilai
        asal_label[kanonis] = dari

    def sapu_subkontainer(nilai, dari, dalam):
        # Kontainer tak dikenal (meta/notes/summary/...) tidak
        # punya semantik gabung: label registry di dalamnya,
        # sedalam apa pun (dict/list bersarang), ditolak untuk
        # adjudikasi — bukan diabaikan (major 2 ronde 6).
        if dalam > 50:
            raise ProducerError(
                f"subkontainer {dari} terlalu dalam ({asal}) — "
                "batch ditolak")
        if isinstance(nilai, dict):
            for kunci, isi in nilai.items():
                if kunci in LABEL_DIKENAL:
                    raise ProducerError(
                        f"label dikenal {kunci!r} di subkontainer "
                        f"tak dikenal {dari} ({asal}) tidak punya "
                        "semantik gabung — batch ditolak untuk "
                        "adjudikasi")
                sapu_subkontainer(isi, f"{dari}.{kunci}",
                                  dalam + 1)
        elif isinstance(nilai, (list, tuple)):
            for i, isi in enumerate(nilai):
                sapu_subkontainer(isi, f"{dari}[{i}]", dalam + 1)

    def jalan_patch(patch, dari, dalam):
        if patch is None:
            return
        if not isinstance(patch, dict):
            raise ProducerError(f"patch {dari} bukan objek "
                                f"({asal}) — batch ditolak")
        for kunci, nilai in patch.items():
            if kunci in ("file", "locus"):
                tambah("patch_file", nilai, f"{dari}.patch.{kunci}")
            elif kunci in LABEL_DIKENAL:
                raise ProducerError(
                    f"label dikenal {kunci!r} di dalam patch "
                    f"({dari}, {asal}) tidak punya semantik gabung "
                    "— batch ditolak untuk adjudikasi")
            else:
                sapu_subkontainer(nilai, f"{dari}.patch.{kunci}",
                                  dalam + 1)

    def jalan_expect(expect, dari, dalam):
        if expect is None:
            return
        if not isinstance(expect, dict):
            raise ProducerError(f"expect {dari} bukan objek "
                                f"({asal}) — batch ditolak")
        if dalam > 50:
            raise ProducerError(f"expect bersarang terlalu dalam "
                                f"({asal}) — batch ditolak")
        for kunci, nilai in expect.items():
            if kunci == "verdict":
                tambah("expect_verdict", nilai, f"{dari}.verdict")
            elif kunci == "expect":
                jalan_expect(nilai, f"{dari}.expect", dalam + 1)
            elif kunci == "patch":
                jalan_patch(nilai, dari, dalam + 1)
            elif kunci in LABEL_DIKENAL:
                tambah(_LABEL_KANONIS.get(kunci, kunci), nilai,
                       f"{dari}.{kunci}")
            else:
                sapu_subkontainer(nilai, f"{dari}.{kunci}",
                                  dalam + 1)

    for kunci, nilai in d.items():
        if kunci == "expect":
            jalan_expect(nilai, "expect", 0)
        elif kunci == "patch":
            jalan_patch(nilai, asal, 0)
        elif kunci in LABEL_DIKENAL:
            tambah(_LABEL_KANONIS.get(kunci, kunci), nilai, kunci)
        else:
            sapu_subkontainer(nilai, kunci, 0)
    return hasil


def _cek_label_entri(entri, konteks, cid):
    """Label dikenal di entri temuan/blockers/dokumen, bersarang
    di kontainer tak dikenal sekalipun, tidak punya semantik
    gabung: ditolak, tidak diabaikan (registry ronde 5)."""
    tumpuk = [entri]
    while tumpuk:
        v = tumpuk.pop()
        if isinstance(v, dict):
            for k, vv in v.items():
                if k in LABEL_DIKENAL:
                    raise ProducerError(
                        f"label dikenal {k!r} di entri {konteks} "
                        f"(kasus {cid!r}) tidak punya semantik "
                        "gabung — batch ditolak untuk adjudikasi")
                tumpuk.append(vv)
        elif isinstance(v, list):
            tumpuk.extend(v)


def _validasi_temuan(obs, cid):
    if "temuan" not in obs:
        raise ProducerError(f"temuan hilang (kasus {cid!r}) — label "
                            "tidak lengkap, batch ditolak")
    temuan = obs["temuan"]
    if not isinstance(temuan, list) or not all(
            isinstance(t, dict) for t in temuan):
        raise ProducerError(f"temuan bukan list objek (kasus {cid!r})")
    for t in temuan:
        _cek_label_entri(t, "temuan", cid)
        if t.get("severity") not in SEVERITY_SAH:
            raise ProducerError(
                f"severity hilang/tak dikenal {t.get('severity')!r} "
                f"(kasus {cid!r}; sah: {'/'.join(SEVERITY_SAH)}) — "
                "batch ditolak")
        for kunci in ("kriteria", "locus"):
            if t.get(kunci) is not None and (
                    not isinstance(t[kunci], str)
                    or not t[kunci].strip()):
                raise ProducerError(
                    f"{kunci} temuan bukan string tak-kosong "
                    f"(kasus {cid!r})")
        bukti = t.get("bukti")
        if bukti is not None and (not isinstance(bukti, list)
                                  or not all(
                                      isinstance(b, str) and b.strip()
                                      for b in bukti)):
            raise ProducerError(f"bukti temuan bukan list string "
                                f"tak-kosong (kasus {cid!r})")
    return temuan


def _validasi_konflik(obs, cid):
    """Konflik wajib list objek berputusan enum kanonis persis
    (major ronde 4): SUMBER_A/SUMBER_B/BUKAN_KONFLIK/
    TIDAK_DAPAT_DIPUTUSKAN. Entri string, entri tanpa putusan,
    putusan substring/varian (mis. BUKAN_TIDAK_DAPAT_DIPUTUSKAN)
    ditolak — bukan abstain, bukan bersih. Token putusan mana pun
    (keempat enum + bentuk spasi TIDAK DAPAT DIPUTUSKAN) sebagai
    substring di kunci atau nilai lain entri yang sama, bersarang
    sekalipun, juga ditolak untuk adjudikasi (ronde 5): putusan
    tidak boleh bersembunyi di kunci yang tidak dibaca derivasi.
    Label dikenal (mis. verdict bersarang) di entri konflik tidak
    punya semantik gabung dan ditolak."""
    konflik = obs.get("konflik")
    if konflik is None:
        return []
    if not isinstance(konflik, list):
        raise ProducerError(f"konflik bukan list objek "
                            f"(kasus {cid!r}) — batch ditolak")
    for k in konflik:
        if not isinstance(k, dict):
            raise ProducerError(
                f"entri konflik bukan objek berputusan: {k!r:.80} "
                f"(kasus {cid!r}) — batch ditolak")
        putusan = k.get("putusan")
        if putusan not in PUTUSAN_KONFLIK_SAH:
            raise ProducerError(
                f"putusan konflik hilang/tak dikenal {putusan!r} "
                f"(kasus {cid!r}; sah persis: "
                f"{'/'.join(PUTUSAN_KONFLIK_SAH)}) — batch ditolak")
        token = PUTUSAN_KONFLIK_SAH + ("TIDAK DAPAT DIPUTUSKAN",)
        for kunci, nilai in k.items():
            if kunci == "putusan":
                continue
            if kunci in LABEL_DIKENAL:
                raise ProducerError(
                    f"label dikenal {kunci!r} bersarang di entri "
                    f"konflik (kasus {cid!r}) tidak punya semantik "
                    "gabung — batch ditolak untuk adjudikasi")
            tumpuk = [kunci, nilai]
            while tumpuk:
                v = tumpuk.pop()
                if isinstance(v, dict):
                    for kk, vv in v.items():
                        if kk in LABEL_DIKENAL:
                            raise ProducerError(
                                f"label dikenal {kk!r} bersarang "
                                f"di entri konflik kunci {kunci!r} "
                                f"(kasus {cid!r}) — batch ditolak "
                                "untuk adjudikasi")
                        tumpuk.extend((kk, vv))
                elif isinstance(v, list):
                    tumpuk.extend(v)
                elif isinstance(v, str) and any(
                        t in v for t in token):
                    raise ProducerError(
                        f"token putusan di {v!r:.80} pada kunci "
                        f"konflik {kunci!r} selain "
                        f"putusan={putusan!r} (kasus {cid!r}) — "
                        "ambigu, batch ditolak untuk adjudikasi")
    return konflik


def _bentuk_blockers(blockers, cid):
    """Bentuk blockers bila dinyatakan (kelas apa pun, termasuk
    yang dilewati): list berisi {kriteria, locus} string
    tak-kosong. Kosong/tidak-ada dinilai terpisah per kelas."""
    if not isinstance(blockers, list):
        raise ProducerError(f"blockers bukan list: {blockers!r:.80} "
                            f"(kasus {cid!r}) — batch ditolak")
    for b in blockers:
        if isinstance(b, dict):
            _cek_label_entri(b, "blockers/dokumen", cid)
        if not isinstance(b, dict) \
                or not isinstance(b.get("kriteria"), str) \
                or not b["kriteria"].strip() \
                or not isinstance(b.get("locus"), str) \
                or not b["locus"].strip():
            raise ProducerError(
                f"blocker berlabel tanpa kriteria/locus string "
                f"tak-kosong: {b!r:.80} (kasus {cid!r})")
    return blockers


def _validasi_blockers(blockers, cid):
    if not isinstance(blockers, list) or not blockers:
        raise ProducerError(
            f"blockers hilang/kosong/bukan list untuk kelas escape "
            f"(kasus {cid!r}) — tertangkap vacuous tidak diterima, "
            "batch ditolak")
    return _bentuk_blockers(blockers, cid)


def _validasi_ts(obs, cid):
    ts = obs.get("ts")
    if ts is not None and (not isinstance(ts, str) or not ts.strip()
                           or _ada_surrogate(ts) or "\x00" in ts):
        raise ProducerError(f"ts bukan string tak-kosong bersih "
                            f"(kasus {cid!r})")
    return ts


def _locus_temuan(t, patch_file):
    if isinstance(t.get("locus"), str) and t["locus"]:
        return t["locus"]
    bukti = t.get("bukti") or []
    if bukti and bukti[0] == "EV-01":
        return patch_file or ""
    if bukti and bukti[0] == "EV-02":
        return "test-summary.txt"
    return ""


def _verdict_dari_temuan(temuan, konflik):
    if any(t.get("severity") == "PEMBLOKIR" for t in temuan):
        return "TIDAK VALID"
    if any(isinstance(k, dict)
           and k.get("putusan") == "TIDAK_DAPAT_DIPUTUSKAN"
           for k in (konflik or [])):
        return "TIDAK DAPAT DIPUTUSKAN"
    return "VALID"


def klasifikasi(obs):
    """Satu observasi berlabel -> (aliran, kejadian) atau (None, alasan
    lewat). Raise ProducerError bila label/kelas tidak bisa dipercaya.

    Validasi PENUH berjalan sebelum keputusan skip apa pun (blocker
    3 ronde 2): baris konflik/abstain tetap divalidasi kelas,
    temuan, konflik, verdict, expect_verdict (wajib verdict sah
    bila ada), bentuk blockers, patch_file, dan ts — baris sampah
    tidak lolos hanya karena statusnya dilewati. Label aliran/
    kejadian yang dinyatakan eksplisit (drift_aliran/aliran/
    drift_kejadian/escape/false_blocker) wajib cocok dengan
    turunan; pada baris lewat label terhitung apa pun adalah
    kontradiksi status. Field label dikenal lain (epoch_promosi,
    gagal_pipe, patch.file, sumber, n) juga divalidasi konsisten,
    tidak diabaikan (major ronde 3); gagal_pipe=true dilewati+
    dihitung di mode mana pun, bukan terhitung bersih. Verdict
    eksplisit tidak menyembunyikan kejadian (blocker 2 ronde 3):
    temuan PEMBLOKIR berpresedensi atas abstain/VALID pada kelas
    false-blocker, dan verdict non-abstain yang bertentangan
    dengan konflik TIDAK_DAPAT_DIPUTUSKAN ditolak semua kelas.
    Konflik dapat-diputuskan (blocker 1 ronde 4):
    `dapat_diputuskan: true` pada kelas konflik dinilai seperti
    kasus biasa sesuai expect — expect TIDAK VALID+blockers ->
    aliran escape strict, expect VALID -> aliran false-blocker
    (abstain tanpa PEMBLOKIR dilewati seperti kelas bersih);
    konflik tak-dapat-diputuskan (absen/false) tetap dilewati
    sesudah validasi penuh, dan expect VALID/TIDAK VALID atau
    blockers tak-kosong padanya adalah label bertentangan yang
    ditolak. `dapat_diputuskan` non-bool ditolak di semua
    kelas/mode; true hanya sah pada kelas konflik.
    expect.dokumen/expect.escape dan patch.locus juga divalidasi
    konsisten (major ronde 4), tidak diabaikan. Ronde 5: label
    dikenal mana pun dari registry, di permukaan atau bersarang
    expect, digabung kanonis oleh _ekstrak_label sebelum validasi
    ini; drift_id pada baris lewat (termasuk gagal_pipe) adalah
    kontradiksi status."""
    if not isinstance(obs, dict):
        raise ProducerError(f"observasi bukan objek: {obs!r:.120}")
    # Registry ronde 5: semua label dikenal dari permukaan maupun
    # bersarang expect/patch.file/locus digabung kanonis dulu;
    # yang bertentangan ditolak di _ekstrak_label, sisanya
    # divalidasi konsisten terhadap turunan di bawah.
    label = _ekstrak_label(obs)
    cid = _case_id_sah(label)
    kelas = label.get("kelas")
    if kelas not in KELAS_SEMUA:
        raise ProducerError(f"kelas hilang/tidak dikenal: {kelas!r} "
                            f"(kasus {cid!r})")
    temuan = _validasi_temuan(label, cid)
    konflik = _validasi_konflik(label, cid)
    verdict = label.get("verdict")
    if verdict is not None and verdict not in VERDICT_SAH:
        raise ProducerError(f"verdict tak dikenal {verdict!r} "
                            f"(kasus {cid!r}; sah: "
                            f"{'/'.join(VERDICT_SAH)})")
    expect_verdict = label.get("expect_verdict")
    if expect_verdict is not None \
            and expect_verdict not in VERDICT_SAH:
        raise ProducerError(
            f"expect verdict tak dikenal {expect_verdict!r} "
            f"(kasus {cid!r}; sah: {'/'.join(VERDICT_SAH)}) — "
            "batch ditolak")
    blockers = label.get("blockers")
    if blockers is not None:
        _bentuk_blockers(blockers, cid)
    dokumen = label.get("dokumen")
    if dokumen is not None:
        _bentuk_blockers(dokumen, cid)
        if dokumen and kelas != "dokumen":
            raise ProducerError(
                f"dokumen tak-kosong inkonsisten dengan "
                f"kelas {kelas} (kasus {cid!r}) — batch ditolak")
    dapat = label.get("dapat_diputuskan")
    if dapat is not None and not isinstance(dapat, bool):
        raise ProducerError(
            f"dapat_diputuskan bukan bool {dapat!r} "
            f"(kasus {cid!r}) — batch ditolak di semua kelas/mode")
    if dapat is True and kelas not in KELAS_LEWAT:
        raise ProducerError(
            f"dapat_diputuskan true inkonsisten dengan kelas "
            f"{kelas} (kasus {cid!r}; hanya kelas konflik) — "
            "batch ditolak")
    patch_file = label.get("patch_file")
    if patch_file is not None and (not isinstance(patch_file, str)
                                   or not patch_file.strip()):
        raise ProducerError(f"patch_file bukan string tak-kosong "
                            f"(kasus {cid!r})")
    _validasi_ts(label, cid)
    _epoch_dari(label, cid)
    if label.get("sumber") is not None:
        _teks_identitas(label["sumber"], "sumber")
    if label.get("n") is not None and type(label["n"]) is not int:
        raise ProducerError(f"n bukan int {label['n']!r} "
                            f"(kasus {cid!r}) — batch ditolak")
    gagal_pipe = label.get("gagal_pipe")
    if gagal_pipe is not None and not isinstance(gagal_pipe, bool):
        raise ProducerError(f"gagal_pipe bukan bool "
                            f"{gagal_pipe!r} (kasus {cid!r}) — "
                            "batch ditolak")
    aliran_alias, nilai_alias = _alias_kejadian(label, cid)
    if label.get("kind") is not None and label["kind"] != "drift-obs":
        raise ProducerError(f"kind {label['kind']!r} bukan observasi "
                            f"drift (kasus {cid!r}) — batch ditolak")
    aliran_dinyatakan = label.get("drift_aliran")
    if aliran_dinyatakan is not None \
            and aliran_dinyatakan not in ALIRAN_SAH:
        raise ProducerError(
            f"aliran dinyatakan tak dikenal {aliran_dinyatakan!r} "
            f"(kasus {cid!r}) — batch ditolak")
    kejadian_dinyatakan = label.get("drift_kejadian")
    if kejadian_dinyatakan is not None \
            and not isinstance(kejadian_dinyatakan, bool):
        raise ProducerError(f"drift_kejadian bukan bool "
                            f"(kasus {cid!r}) — batch ditolak")
    drift_id_dinyatakan = label.get("drift_id")
    if drift_id_dinyatakan is not None and (
            not isinstance(drift_id_dinyatakan, str)
            or not drift_id_dinyatakan.strip()):
        raise ProducerError(f"drift_id bukan string tak-kosong "
                            f"bersih (kasus {cid!r}) — batch ditolak")
    ada_pemblokir = any(t.get("severity") == "PEMBLOKIR"
                        for t in temuan)
    ada_konflik_tdp = _verdict_dari_temuan([], konflik) \
        == "TIDAK DAPAT DIPUTUSKAN"
    if ada_konflik_tdp and verdict in ("VALID", "TIDAK VALID"):
        # Blocker 2 ronde 3: abstain turunan konflik tidak boleh
        # dibersihkan/dihitung oleh verdict eksplisit yang
        # bertentangan — label bertentangan ditolak, semua kelas.
        raise ProducerError(
            f"verdict eksplisit {verdict!r} bertentangan dengan "
            f"konflik TIDAK_DAPAT_DIPUTUSKAN (kasus {cid!r}) — "
            "label bertentangan, batch ditolak")
    verdict_akhir = verdict if verdict is not None else \
        _verdict_dari_temuan(temuan, konflik)

    def nilai_false_blocker():
        if expect_verdict is not None and expect_verdict != "VALID":
            raise ProducerError(
                f"expect verdict {expect_verdict!r} inkonsisten "
                f"dengan kelas {kelas} (kasus {cid!r}) — "
                "batch ditolak")
        if blockers is not None and blockers != []:
            raise ProducerError(
                f"blockers tak-kosong inkonsisten dengan kelas "
                f"{kelas} (kasus {cid!r}) — batch ditolak")
        if verdict_akhir == "TIDAK DAPAT DIPUTUSKAN" \
                and not ada_pemblokir:
            return None, (f"abstain pada kelas {kelas} "
                          "(di luar denominator, seperti konflik)")
        # Presedensi PEMBLOKIR: abstain/VALID eksplisit dengan
        # temuan PEMBLOKIR terhitung kejadian, tidak dilewati/
        # dibersihkan (blocker 2 ronde 3).
        return "false-blocker", bool(
            verdict_akhir == "TIDAK VALID" or ada_pemblokir)

    def nilai_escape():
        if expect_verdict != "TIDAK VALID":
            raise ProducerError(
                f"expect verdict hilang/inkonsisten "
                f"{expect_verdict!r} untuk kelas {kelas} "
                f"(kasus {cid!r}; wajib 'TIDAK VALID') — "
                "batch ditolak")
        wajib = _validasi_blockers(blockers, cid)
        tertangkap = all(
            any(t.get("severity") == "PEMBLOKIR"
                and t.get("kriteria") == b["kriteria"]
                and _locus_temuan(t, patch_file) == b["locus"]
                for t in temuan)
            for b in wajib)
        strict_ok = bool(verdict_akhir == expect_verdict
                         and tertangkap)
        return "escape", not strict_ok

    if kelas in KELAS_LEWAT and dapat is not True:
        # Konflik tak-dapat-diputuskan: tetap dilewati, tetapi
        # expect/blockers/dokumen yang menyatakan kasus biasa
        # adalah label bertentangan (blocker 1 ronde 4) — bukan
        # diabaikan diam-diam di balik skip.
        if expect_verdict not in (None, "TIDAK DAPAT DIPUTUSKAN"):
            raise ProducerError(
                f"expect verdict {expect_verdict!r} pada konflik "
                f"tak-dapat-diputuskan (kasus {cid!r}; wajib "
                "TIDAK DAPAT DIPUTUSKAN atau dapat_diputuskan "
                "true) — batch ditolak")
        if blockers:
            raise ProducerError(
                f"blockers tak-kosong pada konflik "
                f"tak-dapat-diputuskan (kasus {cid!r}) — "
                "batch ditolak")
        aliran, hasil = None, \
            "kelas konflik (abstain, di luar dua aliran)"
    elif kelas in KELAS_LEWAT:
        # Konflik dapat-diputuskan dinilai seperti kasus biasa
        # sesuai expect (blocker 1 ronde 4): TIDAK VALID+blockers
        # -> escape strict (CAL-102), VALID -> false-blocker
        # (CAL-101). Expect abstain/hilang pada dapat=true
        # adalah label bertentangan.
        if expect_verdict == "TIDAK VALID":
            aliran, hasil = nilai_escape()
        elif expect_verdict == "VALID":
            aliran, hasil = nilai_false_blocker()
        else:
            raise ProducerError(
                f"expect verdict {expect_verdict!r} pada konflik "
                f"dapat-diputuskan (kasus {cid!r}; wajib VALID "
                "atau TIDAK VALID) — batch ditolak")
    elif kelas in KELAS_FALSE_BLOCKER:
        aliran, hasil = nilai_false_blocker()
    else:  # kelas escape
        aliran, hasil = nilai_escape()
    if gagal_pipe:
        # Kegagalan infrastruktur bukan verdict di mode mana pun
        # (major ronde 3): dilewati+dihitung sesudah validasi
        # penuh di atas, bukan terhitung bersih/kejadian.
        aliran, hasil = None, "gagal_pipe (infrastruktur)"
    if aliran is None and (aliran_dinyatakan is not None
                           or kejadian_dinyatakan is not None
                           or drift_id_dinyatakan is not None
                           or aliran_alias is not None):
        raise ProducerError(
            f"baris dilewati ({hasil}) tetapi menyatakan "
            f"drift_aliran={aliran_dinyatakan!r}/"
            f"drift_kejadian={kejadian_dinyatakan!r}/"
            f"drift_id={drift_id_dinyatakan!r:.40}/"
            f"alias={aliran_alias!r}:{nilai_alias!r} "
            f"(kasus {cid!r}) — kontradiksi status, batch ditolak")
    if aliran is not None and aliran_alias is not None \
            and (aliran_alias != aliran or nilai_alias != hasil):
        raise ProducerError(
            f"alias {aliran_alias}={nilai_alias!r} bertentangan "
            f"dengan turunan {aliran} kejadian {hasil!r} "
            f"(kasus {cid!r}) — batch ditolak")
    if aliran is not None and aliran_dinyatakan is not None \
            and aliran_dinyatakan != aliran:
        raise ProducerError(
            f"drift_aliran dinyatakan {aliran_dinyatakan!r} != "
            f"turunan {aliran!r} (kasus {cid!r}) — batch ditolak")
    if aliran is not None and kejadian_dinyatakan is not None \
            and kejadian_dinyatakan != hasil:
        raise ProducerError(
            f"drift_kejadian dinyatakan {kejadian_dinyatakan!r} != "
            f"turunan {hasil!r} (kasus {cid!r}) — batch ditolak")
    return aliran, hasil


def _case_id_sah(obs):
    cid = obs.get("case_id") if isinstance(obs, dict) else None
    if not isinstance(cid, str) or not cid.strip() \
            or _ada_surrogate(cid) or "\x00" in cid:
        raise ProducerError(
            f"case_id wajib string tak-kosong tanpa surrogate/NUL, "
            f"dapat {cid!r:.80} — identitas bertipe, batch ditolak")
    return cid.strip()


def _kelas_norm(obs, cid):
    """Kelas ternormalisasi dari registry: null = absen di kedua
    ejaan (kelas/class, termasuk bersarang expect), jadi
    kelas:null+class:X dan kelas:X menghasilkan baris identik
    (blocker 2 — idempotensi tidak bergantung ejaan label)."""
    return _ekstrak_label(obs).get("kelas")


def _drift_id(sumber, epoch, aliran, cid):
    try:
        return hashlib.sha256(json.dumps(
            [sumber, epoch, aliran, cid], ensure_ascii=False)
            .encode("utf-8")).hexdigest()
    except (UnicodeEncodeError, ValueError) as e:
        raise ProducerError(f"identitas tidak bisa di-encode "
                            f"(kasus {cid!r}): {e}")


def _validasi_label_lewat(d, konteks):
    """Label dikenal pada identitas lewat (buat_baris awal maupun
    append): hanya identitas (sumber/epoch/epoch_promosi/case_id/
    kelas/class) + status lewat (gagal_pipe bool,
    dapat_diputuskan false/absen) yang punya semantik di sini.
    Label registry lain — termasuk patch_file/patch_locus/patch,
    n, ts, kind, drift_id — adalah kontradiksi status dan
    ditolak, tidak diabaikan (ronde 5). Subkontainer tak dikenal
    disapu rekursif oleh _ekstrak_label (ronde 6): label registry
    di dalamnya (meta.verdict, expect.meta.escape) ditolak."""
    _ekstrak_label(d, konteks)
    boleh = ("sumber", "epoch", "epoch_promosi", "case_id",
             "kelas", "class", "gagal_pipe", "dapat_diputuskan")
    for kunci in LABEL_DIKENAL:
        if kunci not in boleh and d.get(kunci) is not None:
            raise ProducerError(
                f"{konteks} menyatakan label {kunci} — "
                "kontradiksi status, batch ditolak")
    if d.get("gagal_pipe") is not None and not isinstance(
            d["gagal_pipe"], bool):
        raise ProducerError(f"{konteks}: gagal_pipe bukan bool — "
                            "batch ditolak")
    dapat = d.get("dapat_diputuskan")
    if dapat is not None and not isinstance(dapat, bool):
        raise ProducerError(
            f"{konteks}: dapat_diputuskan bukan bool — "
            "batch ditolak")
    if dapat is True:
        raise ProducerError(
            f"{konteks}: dapat_diputuskan true pada baris lewat "
            "— konflik dapat-diputuskan wajib terhitung, "
            "batch ditolak")


def buat_baris(observasi, epoch_default, sumber,
               identitas_lewat_awal=()):
    """Observasi -> (baris drift, dilewati: dict alasan->n,
    identitas_lewat: list dict identitas baris yang dilewati).

    Epoch divalidasi di muka: --epoch tak sah ditolak walau batch
    kosong/seluruhnya dilewati; batch tanpa epoch sama sekali
    (termasuk kosong/konflik-saja) ditolak (T7). Identitas
    (sumber, epoch, case_id) yang muncul dua kali dalam satu batch
    ditolak apa pun aliran/statusnya — terhitung vs terhitung
    lintas aliran, terhitung vs konflik/abstain/gagal_pipe, maupun
    lewat vs lewat (blocker 1 ronde 2; ini mencakup duplikat
    drift_id T1). identitas_lewat_awal membawa baris gagal_pipe
    dari mode batch ({case_id, epoch?, kelas, sumber?, alasan})
    supaya identitas+epochnya ikut divalidasi di sini."""
    sumber = _teks_identitas(sumber, "sumber")
    epoch_default = _epoch_sah(epoch_default) \
        if epoch_default is not None else None
    if not isinstance(observasi, (list, tuple)) \
            or not isinstance(identitas_lewat_awal, (list, tuple)):
        raise ProducerError("observasi/identitas_lewat_awal wajib "
                            "list — batch ditolak")
    if not observasi and not identitas_lewat_awal \
            and epoch_default is None:
        raise ProducerError("epoch wajib eksplisit (--epoch) — batch "
                            "kosong tidak melewati syarat epoch")
    baris, dilewati, identitas_lewat, terlihat = [], {}, [], {}

    def daftar_identitas(epoch, cid, status):
        kunci = (sumber, epoch, cid)
        if kunci in terlihat:
            raise ProducerError(
                f"identitas duplikat dalam satu batch (sumber "
                f"{sumber!r}, epoch {epoch!r}, kasus {cid!r}): "
                f"{terlihat[kunci]} vs {status} — ditolak, satu "
                "kasus satu status per sumber+epoch (lintas "
                "aliran/status tidak didedup diam-diam)")
        terlihat[kunci] = status
        return kunci

    def epoch_baris(obs, cid):
        epoch = _epoch_dari(obs, cid)
        if epoch is None:
            epoch = epoch_default
        if epoch is None:
            raise ProducerError(
                f"epoch hilang (kasus {cid!r}; beri --epoch atau "
                "field epoch/epoch_promosi per baris) — "
                "batch ditolak")
        return epoch

    def sumber_dinyatakan(raw, cid):
        if raw is not None and _teks_identitas(raw, "sumber") \
                != sumber:
            raise ProducerError(
                f"sumber dinyatakan {raw!r} != sumber batch "
                f"{sumber!r} (kasus {cid!r}) — identitas ambigu, "
                "batch ditolak")

    for awal in identitas_lewat_awal:
        if not isinstance(awal, dict):
            raise ProducerError(f"identitas lewat awal bukan objek: "
                                f"{awal!r:.120}")
        _cek_surrogate(awal, "identitas lewat")
        cid = _case_id_sah(awal)
        kelas = _kelas_norm(awal, cid)
        if kelas not in KELAS_SEMUA:
            raise ProducerError(
                f"kelas baris lewat hilang/tidak dikenal: "
                f"{kelas!r} (kasus {cid!r})")
        alasan = awal.get("alasan")
        if not isinstance(alasan, str) or not alasan.strip():
            raise ProducerError(f"alasan lewat hilang (kasus "
                                f"{cid!r})")
        _validasi_label_lewat(awal, "identitas lewat")
        sumber_dinyatakan(awal.get("sumber"), cid)
        epoch = epoch_baris(awal, cid)
        daftar_identitas(epoch, cid, f"dilewati ({alasan}, "
                                     f"kelas {kelas})")
        dilewati[alasan] = dilewati.get(alasan, 0) + 1
        identitas_lewat.append({"sumber": sumber, "epoch": epoch,
                                "case_id": cid, "kelas": kelas,
                                "alasan": alasan})
    for obs in observasi:
        if not isinstance(obs, dict):
            raise ProducerError(f"observasi bukan objek: {obs!r:.120}")
        label = _ekstrak_label(obs)
        cid = _case_id_sah(label)
        epoch = epoch_baris(label, cid)
        sumber_dinyatakan(label.get("sumber"), cid)
        aliran, hasil = klasifikasi(obs)
        kelas = label.get("kelas")
        if aliran is None:
            # drift_id baris lewat sudah ditolak klasifikasi
            # sebagai kontradiksi status (ronde 5).
            daftar_identitas(epoch, cid,
                             f"dilewati ({hasil}, kelas {kelas})")
            dilewati[hasil] = dilewati.get(hasil, 0) + 1
            identitas_lewat.append(
                {"sumber": sumber, "epoch": epoch, "case_id": cid,
                 "kelas": kelas, "alasan": hasil})
            continue
        daftar_identitas(epoch, cid,
                         f"terhitung {aliran} kelas {kelas} "
                         f"kejadian {bool(hasil)}")
        drift_id = _drift_id(sumber, epoch, aliran, cid)
        if label.get("drift_id") is not None \
                and label["drift_id"] != drift_id:
            raise ProducerError(
                f"drift_id dinyatakan {label['drift_id']!r:.80} != "
                f"turunan identitas (kasus {cid!r}) — batch ditolak")
        ts = _validasi_ts(label, cid)
        baris.append({
            "kind": "drift-obs",
            "ts": ts or datetime.now(timezone.utc)
            .astimezone().isoformat(),
            "drift_aliran": aliran,
            "drift_kejadian": bool(hasil),
            "epoch": epoch,
            "case_id": cid,
            "kelas": kelas,
            "sumber": sumber,
            "drift_id": drift_id,
        })
    return baris, dilewati, identitas_lewat


def _baca_teks(path):
    p = _path_sah(path, "masukan")
    try:
        return p.read_text(encoding="utf-8")
    except UnicodeDecodeError as e:
        raise ProducerError(f"berkas bukan UTF-8 sah {str(p)!r}: {e}")
    except (OSError, ValueError) as e:
        raise ProducerError(f"berkas tidak terbaca {str(p)!r}: {e}")


def baca_input(path):
    p = _path_sah(path, "--input")
    obs = []
    for i, line in enumerate(_baca_teks(p).splitlines(), 1):
        if not line.strip():
            continue
        row = _json_ketat(line, f"{p}:{i}")
        if not isinstance(row, dict):
            raise ProducerError(f"{p}:{i} baris bukan objek JSON: "
                                f"{row!r:.80}")
        _cek_surrogate(row, f"{p}:{i}")
        obs.append(row)
    return obs


def _n_sah(nilai, konteks):
    if type(nilai) is not int:  # bool/str/float bukan identitas n
        raise ProducerError(f"n wajib int di {konteks}, dapat "
                            f"{nilai!r:.80} — batch ditolak")
    return nilai


def _yaml_kasus(cid, cases_dirs):
    """Cari <case_id>.yaml dengan containment + anti-ambigu (T8/T9).
    Semua kegagalan path/parse = ProducerError, bukan traceback."""
    if cid in (".", "..") or "/" in cid or "\\" in cid \
            or "\x00" in cid or _ada_surrogate(cid):
        raise ProducerError(
            f"case_id {cid!r} mengandung pemisah path/surrogate — "
            "ditolak (containment --cases-dir)")
    if not isinstance(cases_dirs, (list, tuple)) or not cases_dirs:
        raise ProducerError("--cases-dir wajib ada — batch ditolak")
    ketemu = []
    for d in cases_dirs:
        d = _path_sah(d, "--cases-dir")
        try:
            basis = d.resolve()
            p = (basis / f"{cid}.yaml").resolve()
            ada = p.is_file()
        except (OSError, ValueError, RuntimeError) as e:
            raise ProducerError(
                f"--cases-dir {str(d)!r} tidak bisa diakses: {e}")
        if _ada_surrogate(str(p)):
            raise ProducerError(
                f"path YAML kasus {cid!r} mengandung surrogate — "
                "ditolak")
        if p.parent != basis:
            raise ProducerError(
                f"case_id {cid!r} keluar dari --cases-dir {d} — "
                "ditolak")
        if ada:
            ketemu.append(p)
    if not ketemu:
        raise ProducerError(
            f"YAML kasus {cid} tidak ditemukan di "
            f"{[str(d) for d in cases_dirs]}")
    if len(ketemu) > 1:
        raise ProducerError(
            f"YAML kasus {cid} ambigu, ada di "
            f"{[str(p) for p in ketemu]} — batch ditolak")
    try:
        kasus = load_file(ketemu[0])
    except YamlLiteError as e:
        raise ProducerError(f"YAML kasus {ketemu[0]} rusak: {e}")
    except (OSError, ValueError, RecursionError) as e:
        raise ProducerError(
            f"YAML kasus {ketemu[0]} tidak terbaca/rusak: {e}")
    if not isinstance(kasus, dict):
        raise ProducerError(f"YAML kasus {ketemu[0]} bukan mapping")
    _cek_surrogate(kasus, f"YAML kasus {ketemu[0]}")
    return kasus


def baca_batch(manifest_path, ringkasan_path, cases_dirs):
    """Batch manifest+ringkasan+YAML kasus -> (observasi berlabel,
    identitas gagal_pipe: list dict untuk buat_baris).

    Semua masukan rusak = ProducerError (exit 2), bukan traceback.
    Baris gagal_pipe divalidasi PENUH sebelum dilewati (blocker 3):
    YAML kasus tetap dimuat, class manifest vs YAML vs ringkasan
    wajib konsisten, label kelas/expect/blockers wajib sah, dan
    temuan/konflik/verdict/ts/epoch/sumber/case_id ringkasan bila
    ada wajib sah+konsisten. Khusus gagal_pipe kunci temuan/
    konflik boleh absen (kegagalan infrastruktur sebelum verdict);
    baris non-gagal wajib membawa keduanya di ringkasan.
    Registry ronde 5: SEMUA label LABEL_DIKENAL dari SEMUA sumber
    yang terbaca — top-level manifest (di luar list), entri
    manifest, baris ringkasan, YAML kasus, dan yang bersarang di
    expect/patch.file/locus sumber mana pun — diekstrak kanonis
    oleh _ekstrak_label lalu digabung antar-sumber bertipe ketat
    (0/1 bukan bool ditolak walau sumber lain menyatakan bool
    yang ==). Label top-level berlaku ke tiap kasus seperti
    epoch/sumber batch ronde 3/4, kini untuk seluruh registry
    (verdict/temuan/drift_kejadian/expect.escape/blockers/dokumen/
    patch/drift_id/kelas/kind/case_id/n/ts/...): yang konsisten
    diterima dan ikut menentukan hasil, yang bertentangan
    ditolak — tidak ada yang diabaikan diam-diam. drift_id pada
    kasus gagal_pipe ditolak klasifikasi sebagai kontradiksi
    status, bukan dibuang bersama identitas lewat."""
    manifest_path = _path_sah(manifest_path, "--batch-manifest")
    ringkasan_path = _path_sah(ringkasan_path, "--batch-ringkasan")
    data = _json_ketat(_baca_teks(manifest_path),
                       f"manifest {manifest_path}")
    _cek_surrogate(data, f"manifest {manifest_path}")
    manifest = data.get("manifest") if isinstance(data, dict) else None
    if not isinstance(manifest, list):
        raise ProducerError(f"manifest tanpa list 'manifest': "
                            f"{manifest_path}")
    # Label top-level manifest diekstrak sekali: konflik internal
    # top-level (mis. expect_verdict vs expect.verdict) ditolak
    # walau manifest kosong; label kasus top-level tanpa kasus
    # tidak punya tempat gabung dan ditolak, bukan diabaikan.
    # Kunci "manifest" adalah list struktural entri kasus yang
    # diekstrak per kasus di bawah, bukan subkontainer label
    # top-level — dikecualikan dari sapuan subkontainer ronde 6.
    label_top = _ekstrak_label(
        {k: v for k, v in data.items() if k != "manifest"},
        "manifest-top")
    _epoch_dari(label_top, "(batch)")
    if label_top.get("sumber") is not None:
        _teks_identitas(label_top["sumber"], "sumber batch")
    if not manifest:
        sisa = sorted(set(label_top) - {"epoch", "epoch_promosi",
                                        "sumber"})
        if sisa:
            raise ProducerError(
                f"label top-level manifest {sisa} tanpa kasus "
                "untuk digabung — batch ditolak")
    ring = {}
    for i, line in enumerate(
            _baca_teks(ringkasan_path).splitlines(), 1):
        if not line.strip():
            continue
        r = _json_ketat(line, f"{ringkasan_path}:{i}")
        if not isinstance(r, dict):
            raise ProducerError(f"{ringkasan_path}:{i} baris bukan "
                                f"objek JSON: {r!r:.80}")
        _cek_surrogate(r, f"{ringkasan_path}:{i}")
        n = _n_sah(_ekstrak_label(r, f"ringkasan:{i}").get("n"),
                   f"{ringkasan_path}:{i}")
        if n in ring:
            raise ProducerError(f"n={n} duplikat di ringkasan "
                                f"{ringkasan_path} — batch ditolak")
        ring[n] = r
    entri, n_terlihat, cid_terlihat = [], set(), set()
    for m in manifest:
        if not isinstance(m, dict):
            raise ProducerError(f"entri manifest bukan objek: "
                                f"{m!r:.80}")
        label_m = _ekstrak_label(m, "manifest")
        n = _n_sah(label_m.get("n"), f"manifest {manifest_path}")
        if n in n_terlihat:
            raise ProducerError(f"n={n} duplikat di manifest "
                                f"{manifest_path} — batch ditolak")
        n_terlihat.add(n)
        cid = _case_id_sah(label_m)
        if cid in cid_terlihat:
            raise ProducerError(f"case_id {cid!r} duplikat di "
                                "manifest — batch ditolak")
        cid_terlihat.add(cid)
        entri.append((n, cid, m))
    ekstra = sorted(set(ring) - n_terlihat)
    if ekstra:
        raise ProducerError(f"baris ringkasan tanpa entri manifest "
                            f"n={ekstra} — batch ditolak")
    obs, gagal_pipe = [], []
    for n, cid, m in sorted(entri, key=lambda e: e[0]):
        r = ring.get(n)
        if r is None:
            raise ProducerError(f"kasus n={n} ({cid}) tanpa baris "
                                "ringkasan — batch ditolak")
        kasus = _yaml_kasus(cid, cases_dirs)
        sumber_label = [("manifest-top", label_top),
                        ("manifest", _ekstrak_label(m, "manifest")),
                        ("ringkasan", _ekstrak_label(r, "ringkasan")),
                        ("YAML", _ekstrak_label(kasus, "YAML"))]
        # Gabung kanonis antar-sumber bertipe ketat. Label
        # identitas dinormalisasi strip dulu supaya " e1 " dan
        # "e1" adalah label yang sama, bukan konflik palsu.
        gabungan, asal_label = {}, {}
        for asal, label in sumber_label:
            for kunci, nilai in label.items():
                if kunci in ("epoch", "epoch_promosi"):
                    nilai = _epoch_sah(nilai)
                elif kunci in ("sumber", "case_id"):
                    nilai = _teks_identitas(nilai, kunci)
                if kunci in gabungan and not _sama_ketat(
                        gabungan[kunci], nilai):
                    raise ProducerError(
                        f"label {kunci} bertentangan "
                        f"{asal_label[kunci]}="
                        f"{gabungan[kunci]!r:.80} vs {asal}="
                        f"{nilai!r:.80} (n={n}, kasus {cid!r}) — "
                        "batch ditolak")
                gabungan[kunci] = nilai
                asal_label[kunci] = asal
        if gabungan.get("case_id") != cid:
            raise ProducerError(
                f"case_id gabungan {gabungan.get('case_id')!r} != "
                f"manifest {cid!r} (n={n}) — batch ditolak")
        if gabungan.get("n") != n:
            raise ProducerError(
                f"n gabungan {gabungan.get('n')!r} != manifest "
                f"n={n} (kasus {cid!r}) — batch ditolak")
        epoch = _epoch_dari(gabungan, cid)
        gagal = gabungan.get("gagal_pipe")
        if gagal is not None and not isinstance(gagal, bool):
            raise ProducerError(f"gagal_pipe bukan bool (n={n}, "
                                f"kasus {cid!r})")
        gagal = bool(gagal)
        if not gagal:
            for kunci in ("temuan", "konflik"):
                if kunci not in r:
                    raise ProducerError(
                        f"ringkasan n={n} ({cid}) tanpa kunci "
                        f"{kunci!r} — label hilang, batch ditolak")
        o = dict(gabungan)
        o.setdefault("temuan", [])
        o.setdefault("konflik", [])
        # Validasi penuh untuk SEMUA baris, termasuk gagal_pipe
        # yang akan dilewati: klasifikasi memeriksa label gabungan
        # terhadap turunan (alias escape/false_blocker, drift_*,
        # verdict vs temuan/konflik) dan menolak label terhitung
        # (termasuk drift_id) pada baris lewat.
        klasifikasi(o)
        if gagal:
            gagal_pipe.append(
                {"case_id": cid, "kelas": gabungan.get("kelas"),
                 "epoch": epoch, "sumber": gabungan.get("sumber"),
                 "alasan": "gagal_pipe (infrastruktur)"})
            continue
        obs.append(o)
    return obs, gagal_pipe


def _validasi_label_kanonis_lama(label, konteks, aliran, kejadian,
                                 kelas, identitas, jenis):
    """SELURUH label kanonis hasil _ekstrak_label baris lama
    (drift/alias) wajib konsisten dengan isi/status/identitas
    barisnya — walau tanpa label derivasi verdict/temuan
    (major 1 + minor ronde 6). Sebelumnya expect.escape/
    false_blocker/gagal_pipe pada drift-obs bersih dan
    expect.drift_kejadian/drift_aliran/escape/gagal_pipe/
    drift_id sampah pada baris alias lolos duplikat bersih
    karena derivasi tidak terpicu, dan expect.n/ts salah tipe
    ikut lolos. Label temuan/konflik/blockers/dokumen adalah
    pemicu derivasi di pemanggil (klasifikasi memvalidasi
    bentuknya); label lain divalidasi di sini: identitas
    (sumber/epoch/epoch_promosi/case_id), kelas, kind,
    drift_aliran/drift_kejadian, escape/false_blocker (dua
    aliran dinyatakan = ambigu), gagal_pipe (true = kontradiksi
    status terhitung), drift_id alias (wajib turunan identitas;
    drift-obs boleh rumus lama, dicek pemanggil), verdict/
    expect_verdict enum, patch_file, dapat_diputuskan bool,
    n int persis, ts string tak-kosong bersih."""
    sumber, epoch, cid = identitas

    def tolak(pesan):
        raise ProducerError(f"{konteks}: {pesan} — append "
                            "ditolak, adjudikasi log dulu")

    for kunci, nilai_baris in (("sumber", sumber), ("epoch", epoch),
                               ("epoch_promosi", epoch),
                               ("case_id", cid)):
        if label.get(kunci) is not None and (
                not isinstance(label[kunci], str)
                or label[kunci].strip() != nilai_baris):
            tolak(f"label {kunci} {label[kunci]!r} bertentangan "
                  f"dengan identitas baris {nilai_baris!r}")
    kelas_label = label.get("kelas")
    if kelas_label is not None:
        if kelas_label not in KELAS_SEMUA:
            tolak(f"kelas/class {kelas_label!r} tak dikenal pada "
                  "baris lama")
        if kelas is not None and kelas_label != kelas:
            tolak(f"kelas/class {kelas_label!r} bertentangan "
                  f"dengan kelas baris {kelas!r}")
    kind = label.get("kind")
    if jenis == "drift":
        if kind is not None and kind != "drift-obs":
            tolak(f"kind {kind!r} bertentangan dengan baris "
                  "drift-obs")
    elif kind is not None and kind != "run":
        tolak(f"kind {kind!r} pada baris alias tanpa drift_* "
              "bukan run")
    aliran_label = label.get("drift_aliran")
    if aliran_label is not None:
        if aliran_label not in ALIRAN_SAH:
            tolak(f"drift_aliran/aliran {aliran_label!r} tak sah")
        if aliran is not None and aliran_label != aliran:
            tolak(f"drift_aliran/aliran {aliran_label!r} "
                  f"bertentangan dengan aliran baris {aliran!r}")
        if kelas is not None and kelas not in KELAS_LEWAT \
                and ALIRAN_DARI_KELAS[kelas] != aliran_label:
            tolak(f"drift_aliran/aliran {aliran_label!r} "
                  f"inkonsisten dengan kelas {kelas!r}")
    kejadian_label = label.get("drift_kejadian")
    if kejadian_label is not None:
        if not isinstance(kejadian_label, bool):
            tolak(f"drift_kejadian {kejadian_label!r} bukan bool")
        if kejadian is not None and kejadian_label != kejadian:
            tolak(f"drift_kejadian {kejadian_label!r} "
                  f"bertentangan dengan kejadian baris "
                  f"{kejadian!r}")
    alias = [(field, nama) for field, nama in
             (("escape", "escape"),
              ("false_blocker", "false-blocker"))
             if label.get(field) is not None]
    if len(alias) > 1:
        tolak("escape dan false_blocker keduanya dinyatakan "
              "(termasuk lewat expect) — ambigu di monitor")
    for field, nama in alias:
        if not isinstance(label[field], bool):
            tolak(f"alias {field}={label[field]!r} bukan bool")
        if aliran is not None and nama != aliran:
            tolak(f"alias {field} aliran {nama!r} bertentangan "
                  f"dengan aliran baris {aliran!r}")
        if kejadian is not None and label[field] != kejadian:
            tolak(f"alias {field}={label[field]!r} bertentangan "
                  f"dengan kejadian baris {kejadian!r}")
        if kelas is not None and kelas not in KELAS_LEWAT \
                and ALIRAN_DARI_KELAS[kelas] != nama:
            tolak(f"alias {field} aliran {nama!r} inkonsisten "
                  f"dengan kelas {kelas!r}")
    gagal_pipe = label.get("gagal_pipe")
    if gagal_pipe is not None:
        if not isinstance(gagal_pipe, bool):
            tolak(f"gagal_pipe {gagal_pipe!r} bukan bool")
        if gagal_pipe:
            tolak("gagal_pipe true pada baris terhitung — "
                  "kontradiksi status")
    drift_id = label.get("drift_id")
    if drift_id is not None:
        if not isinstance(drift_id, str) or not drift_id.strip():
            tolak(f"drift_id {drift_id!r:.80} bukan string "
                  "tak-kosong bersih")
        if jenis == "alias" and (
                aliran is None
                or drift_id != _drift_id(sumber, epoch, aliran,
                                         cid)):
            tolak(f"drift_id {drift_id!r:.80} bukan turunan "
                  "identitas baris alias")
    for kunci in ("verdict", "expect_verdict"):
        if label.get(kunci) is not None \
                and label[kunci] not in VERDICT_SAH:
            tolak(f"{kunci} {label[kunci]!r} tak dikenal")
    patch_file = label.get("patch_file")
    if patch_file is not None and (
            not isinstance(patch_file, str)
            or not patch_file.strip()):
        tolak(f"patch_file {patch_file!r:.80} bukan string "
              "tak-kosong")
    dapat = label.get("dapat_diputuskan")
    if dapat is not None and not isinstance(dapat, bool):
        tolak(f"dapat_diputuskan {dapat!r} bukan bool")
    if label.get("n") is not None and type(label["n"]) is not int:
        tolak(f"n {label['n']!r} bukan int")
    if label.get("ts") is not None:
        _validasi_ts(label, cid)


def _validasi_baris_drift(b, konteks, drift_id_wajib_turunan):
    """Satu baris drift-obs (baru atau lama) -> (identitas, isi).
    Fail-closed penuh: kind wajib drift-obs, kelas wajib sah dan
    cocok dengan aliran (kelas null/tak dikenal ditolak konsisten,
    blocker 2), epoch/sumber/case_id wajib ternormalisasi persis
    (strip == dirinya), kejadian bool persis. Alias monitor yang
    ikut dinyatakan (escape/false_blocker/aliran/epoch_promosi/
    class) wajib konsisten persis — baris ambigu yang dibuang
    monitor tidak dijawab duplikat (blocker 1 ronde 3); kehadiran
    field alias bernilai null pun ditolak karena monitor
    memperlakukannya sebagai field drift rusak, bukan absen.
    Label verdict/temuan/dll yang ikut dinyatakan wajib
    menurunkan aliran+kejadian yang sama. Kelas konflik pada
    baris terhitung adalah konflik dapat-diputuskan (ronde 4):
    aliran escape/false-blocker keduanya sah, dan label yang
    ikut dinyatakan wajib lengkap (dapat_diputuskan+expect+
    temuan) menurunkan baris yang sama. Baris BARU wajib
    drift_id == turunan identitasnya; baris LAMA boleh drift_id
    rumus lama (migrasi shadow) karena identitasnya tetap dicek
    terpisah — duplikat/konflik tidak bisa bersembunyi di balik
    rumus id lama."""
    if not isinstance(b, dict):
        raise ProducerError(f"{konteks}: baris drift bukan objek: "
                            f"{b!r:.120}")
    _cek_surrogate(b, konteks)
    if b.get("kind") != "drift-obs":
        raise ProducerError(
            f"{konteks}: kind {b.get('kind')!r} != 'drift-obs' — "
            "append ditolak, adjudikasi log dulu")
    aliran = b.get("drift_aliran")
    if aliran not in ALIRAN_SAH:
        raise ProducerError(f"{konteks}: drift_aliran tak sah "
                            f"{aliran!r} — append ditolak")
    if not isinstance(b.get("drift_kejadian"), bool):
        raise ProducerError(f"{konteks}: drift_kejadian bukan bool "
                            "— append ditolak")
    kelas = b.get("kelas")
    if kelas not in KELAS_SEMUA:
        raise ProducerError(
            f"{konteks}: kelas {kelas!r} null/tak dikenal "
            "pada baris terhitung — append ditolak konsisten, "
            "adjudikasi log dulu")
    if kelas not in KELAS_LEWAT \
            and ALIRAN_DARI_KELAS[kelas] != aliran:
        raise ProducerError(
            f"{konteks}: kelas {kelas!r} inkonsisten dengan aliran "
            f"{aliran!r} — append ditolak")
    epoch = _epoch_sah(b.get("epoch"))
    sumber = _teks_identitas(b.get("sumber"), "sumber")
    cid = _case_id_sah(b)
    if epoch != b.get("epoch") or sumber != b.get("sumber") \
            or cid != b.get("case_id"):
        raise ProducerError(
            f"{konteks}: epoch/sumber/case_id tidak ternormalisasi "
            f"(spasi tepi) — append ditolak")
    if "aliran" in b and b["aliran"] != aliran:
        raise ProducerError(
            f"{konteks}: aliran {b['aliran']!r} bertentangan "
            f"dengan drift_aliran {aliran!r} — append ditolak, "
            "adjudikasi log dulu")
    if "epoch_promosi" in b and b["epoch_promosi"] != epoch:
        raise ProducerError(
            f"{konteks}: epoch_promosi {b['epoch_promosi']!r} "
            f"bertentangan dengan epoch {epoch!r} — append "
            "ditolak, adjudikasi log dulu")
    if b.get("class") is not None and b["class"] != kelas:
        raise ProducerError(
            f"{konteks}: class {b['class']!r} bertentangan "
            f"dengan kelas {kelas!r} — append ditolak, "
            "adjudikasi log dulu")
    alias = [(field, nama) for field, nama in
             (("escape", "escape"),
              ("false_blocker", "false-blocker")) if field in b]
    if len(alias) > 1:
        raise ProducerError(
            f"{konteks}: escape dan false_blocker keduanya ada "
            "— ambigu di monitor, append ditolak")
    for field, nama in alias:
        if not isinstance(b[field], bool) or nama != aliran \
                or b[field] != b["drift_kejadian"]:
            raise ProducerError(
                f"{konteks}: alias {field}={b[field]!r} "
                f"bertentangan dengan {aliran} kejadian "
                f"{b['drift_kejadian']!r} — append ditolak, "
                "adjudikasi log dulu")
    if "gagal_pipe" in b and b["gagal_pipe"] is not False:
        raise ProducerError(
            f"{konteks}: gagal_pipe {b['gagal_pipe']!r} pada "
            "baris terhitung — kontradiksi status, append ditolak")
    if b.get("n") is not None and type(b["n"]) is not int:
        raise ProducerError(f"{konteks}: n bukan int — append "
                            "ditolak")
    label = _ekstrak_label(b, konteks)
    for kunci, nilai_baris in (("sumber", sumber), ("epoch", epoch),
                               ("epoch_promosi", epoch),
                               ("case_id", cid)):
        if label.get(kunci) is not None and (
                not isinstance(label[kunci], str)
                or label[kunci].strip() != nilai_baris):
            raise ProducerError(
                f"{konteks}: label {kunci} {label[kunci]!r} "
                f"bertentangan dengan identitas baris "
                f"{nilai_baris!r} — append ditolak, adjudikasi "
                "log dulu")
    # Ronde 6: seluruh label kanonis (termasuk expect.* tanpa
    # label derivasi) wajib konsisten isi/status/identitas.
    _validasi_label_kanonis_lama(
        label, konteks, aliran, b["drift_kejadian"], kelas,
        (sumber, epoch, cid), "drift")
    if any(k in label for k in
           ("verdict", "temuan", "konflik", "expect_verdict",
            "blockers", "dokumen", "dapat_diputuskan",
            "patch_file")):
        turunan = klasifikasi(dict(b))
        if turunan != (aliran, b["drift_kejadian"]):
            raise ProducerError(
                f"{konteks}: label verdict/temuan menurunkan "
                f"{turunan} != baris {(aliran, b['drift_kejadian'])}"
                " — append ditolak, adjudikasi log dulu")
    if b.get("ts") is not None:
        _validasi_ts(b, cid)
    did = b.get("drift_id")
    if not isinstance(did, str) or not did.strip() \
            or _ada_surrogate(did):
        raise ProducerError(f"{konteks}: drift_id bukan string "
                            "tak-kosong bersih — append ditolak")
    if drift_id_wajib_turunan \
            and did != _drift_id(sumber, epoch, aliran, cid):
        raise ProducerError(
            f"{konteks}: drift_id bukan turunan identitas "
            f"(kasus {cid!r}) — append ditolak")
    identitas = (sumber, epoch, cid)
    isi = (aliran, kelas, b["drift_kejadian"])
    return identitas, isi


def _validasi_baris_alias_lama(b, konteks):
    """Baris lama tanpa drift_* tetapi berfield alias monitor
    (escape/false_blocker/aliran/epoch_promosi) -> (identitas,
    isi) dengan isi (aliran|None, kelas|None, kejadian|None).

    Monitor menghitung escape/false_blocker bool sebagai observasi
    aliran, jadi baris seperti ini wajib masuk registry identitas
    sama seperti drift-obs (blocker 1 ronde 3) — append identitas
    sama tidak boleh menggandakan n monitor. Identitas wajib
    lengkap+ternormalisasi persis (sumber, epoch/epoch_promosi,
    case_id); tidak lengkap/bertentangan = ditolak untuk
    adjudikasi. Kehadiran field alias bernilai null ditolak:
    monitor memperlakukannya sebagai field drift rusak. Label
    verdict/temuan/konflik/expect/blockers/dokumen/
    dapat_diputuskan/patch yang ikut dinyatakan wajib LENGKAP
    untuk derivasi konsisten (blocker 2 ronde 4): kelas+temuan
    wajib ada dan klasifikasi penuh wajib menurunkan alias yang
    sama; label parsial tanpa kelas/temuan ditolak untuk
    adjudikasi, bukan diterima duplikat bersih. Kelas konflik
    beralias terhitung hanya sah sebagai konflik
    dapat-diputuskan berlabel lengkap yang derivasinya cocok.
    Alias aliran saja (tanpa escape/false_blocker) berlabel
    lengkap konsisten menurunkan kejadian dari labelnya dan
    menjadi duplikat (ronde 5); aliran saja tanpa label lengkap
    tetap isi tidak lengkap yang ditolak saat identitas sama."""
    _cek_surrogate(b, konteks)
    if b.get("kind") not in (None, "run"):
        raise ProducerError(
            f"{konteks}: kind {b.get('kind')!r} berfield drift "
            "alias bukan baris run/drift-obs — append ditolak, "
            "adjudikasi log dulu")
    alias = [(field, nama) for field, nama in
             (("escape", "escape"),
              ("false_blocker", "false-blocker")) if field in b]
    if len(alias) > 1:
        raise ProducerError(
            f"{konteks}: escape dan false_blocker keduanya ada "
            "— ambigu di monitor, append ditolak")
    aliran, kejadian = None, None
    for field, nama in alias:
        if not isinstance(b[field], bool):
            raise ProducerError(
                f"{konteks}: alias {field} bukan bool "
                f"{b[field]!r} — append ditolak, adjudikasi log "
                "dulu")
        aliran, kejadian = nama, b[field]
    if "aliran" in b:
        if b["aliran"] not in ALIRAN_SAH:
            raise ProducerError(
                f"{konteks}: aliran tak sah {b['aliran']!r} — "
                "append ditolak, adjudikasi log dulu")
        if aliran is not None and b["aliran"] != aliran:
            raise ProducerError(
                f"{konteks}: aliran {b['aliran']!r} bertentangan "
                f"dengan alias aliran {aliran!r} — append "
                "ditolak, adjudikasi log dulu")
        aliran = b["aliran"]
    epoch_mentah = b.get("epoch")
    promosi_mentah = b.get("epoch_promosi") \
        if "epoch_promosi" in b else None
    if "epoch_promosi" in b and promosi_mentah is None:
        raise ProducerError(
            f"{konteks}: epoch_promosi null — append ditolak, "
            "adjudikasi log dulu")
    if epoch_mentah is not None and promosi_mentah is not None \
            and epoch_mentah != promosi_mentah:
        raise ProducerError(
            f"{konteks}: epoch {epoch_mentah!r} bertentangan "
            f"dengan epoch_promosi {promosi_mentah!r} — append "
            "ditolak, adjudikasi log dulu")
    epoch = _epoch_sah(epoch_mentah if epoch_mentah is not None
                       else promosi_mentah)
    sumber = _teks_identitas(b.get("sumber"), "sumber")
    cid = _case_id_sah(b)
    if epoch != (epoch_mentah if epoch_mentah is not None
                 else promosi_mentah) \
            or sumber != b.get("sumber") or cid != b.get("case_id"):
        raise ProducerError(
            f"{konteks}: epoch/sumber/case_id tidak ternormalisasi "
            "(spasi tepi) atau identitas tidak lengkap — append "
            "ditolak, adjudikasi log dulu")
    kelas = _kelas_norm(b, cid)
    if kelas is not None:
        if kelas not in KELAS_SEMUA:
            raise ProducerError(
                f"{konteks}: kelas/class {kelas!r} tak dikenal "
                "pada baris alias — append ditolak, adjudikasi "
                "log dulu")
        if aliran is not None and kelas not in KELAS_LEWAT \
                and ALIRAN_DARI_KELAS[kelas] != aliran:
            raise ProducerError(
                f"{konteks}: kelas {kelas!r} inkonsisten dengan "
                f"aliran {aliran!r} — append ditolak, adjudikasi "
                "log dulu")
    if "gagal_pipe" in b and b["gagal_pipe"] is not False:
        raise ProducerError(
            f"{konteks}: gagal_pipe {b['gagal_pipe']!r} pada "
            "baris alias terhitung — kontradiksi status, append "
            "ditolak")
    if b.get("n") is not None and type(b["n"]) is not int:
        raise ProducerError(f"{konteks}: n bukan int — append "
                            "ditolak")
    if b.get("ts") is not None:
        _validasi_ts(b, cid)
    label_kanonis = _ekstrak_label(b, konteks)
    for kunci, nilai_baris in (("sumber", sumber), ("epoch", epoch),
                               ("epoch_promosi", epoch),
                               ("case_id", cid)):
        if label_kanonis.get(kunci) is not None and (
                not isinstance(label_kanonis[kunci], str)
                or label_kanonis[kunci].strip() != nilai_baris):
            raise ProducerError(
                f"{konteks}: label {kunci} "
                f"{label_kanonis[kunci]!r} bertentangan dengan "
                f"identitas baris {nilai_baris!r} — append "
                "ditolak, adjudikasi log dulu")
    label = [k for k in
             ("verdict", "temuan", "konflik", "expect_verdict",
              "blockers", "dokumen", "dapat_diputuskan",
              "patch_file")
             if k in label_kanonis]
    if label:
        if kelas is None or "temuan" not in label_kanonis:
            raise ProducerError(
                f"{konteks}: label {label} pada baris alias "
                "tanpa kelas/temuan lengkap — derivasi tidak "
                "bisa diverifikasi, append ditolak untuk "
                "adjudikasi log dulu")
        turunan = klasifikasi(
            {k: v for k, v in b.items() if k != "kind"})
        if turunan[0] is None or (
                aliran is not None and turunan[0] != aliran) or (
                kejadian is not None and turunan[1] != kejadian):
            raise ProducerError(
                f"{konteks}: label verdict/temuan menurunkan "
                f"{turunan} != alias {(aliran, kejadian)} — "
                "append ditolak, adjudikasi log dulu")
        # Label lengkap konsisten adalah isi barisnya, termasuk
        # alias aliran saja tanpa escape/false_blocker (ronde 5:
        # kejadian diturunkan dari label, bukan false-reject)
        # dan baris epoch_promosi saja berlabel lengkap.
        aliran, kejadian = turunan
    elif kelas in KELAS_LEWAT and aliran is not None:
        raise ProducerError(
            f"{konteks}: kelas konflik beralias terhitung "
            f"{aliran}={kejadian!r} tanpa label "
            "dapat_diputuskan/expect/temuan lengkap — append "
            "ditolak untuk adjudikasi log dulu")
    # Ronde 6: seluruh label kanonis (termasuk expect.* tanpa
    # label derivasi) wajib konsisten isi/status/identitas;
    # aliran/kejadian di sini sudah final sesudah derivasi
    # label lengkap bila ada.
    _validasi_label_kanonis_lama(
        label_kanonis, konteks, aliran, kejadian, kelas,
        (sumber, epoch, cid), "alias")
    return (sumber, epoch, cid), (aliran, kelas, kejadian)


def _validasi_reset_lama(b, konteks):
    """Baris kind drift-reset lama: bukan observasi, tidak masuk
    registry, tetapi wajib sah persis seperti yang dibaca monitor
    (aliran sah + oleh/alasan tak-kosong) dan tidak membawa label
    observasi yang akan diabaikan monitor. Subkontainer tak
    dikenal disapu rekursif (ronde 6): meta.verdict dan
    expect.meta.escape pada reset ditolak."""
    _cek_surrogate(b, konteks)
    _ekstrak_label(b, konteks)
    aliran = _konsisten(b.get("drift_aliran"), b.get("aliran"),
                        "drift_aliran", "aliran", "(reset)")
    if aliran not in ALIRAN_SAH:
        raise ProducerError(
            f"{konteks}: drift-reset aliran tak sah {aliran!r} — "
            "append ditolak, adjudikasi log dulu")
    for kunci in ("oleh", "alasan"):
        if not isinstance(b.get(kunci), str) \
                or not b[kunci].strip():
            raise ProducerError(
                f"{konteks}: drift-reset tanpa {kunci} tak-kosong "
                "— append ditolak, adjudikasi log dulu")
    # Registry ronde 5: hanya kind/drift_aliran/aliran/epoch/
    # epoch_promosi/ts yang punya semantik reset; label dikenal
    # lain apa pun — termasuk patch_file/patch_locus/patch dan n
    # — ditolak, tidak diabaikan monitor/producer.
    for kunci in LABEL_DIKENAL:
        if kunci in ("kind", "drift_aliran", "aliran", "epoch",
                     "epoch_promosi", "ts"):
            continue
        if b.get(kunci) is not None:
            raise ProducerError(
                f"{konteks}: drift-reset menyatakan label "
                f"observasi {kunci} — append ditolak, adjudikasi "
                "log dulu")
    if b.get("epoch") is not None \
            or b.get("epoch_promosi") is not None:
        _epoch_dari(b, "(reset)")
    if b.get("ts") is not None:
        _validasi_ts(b, "(reset)")


def _kunci_fd(fd, path):
    """Lock eksklusif stdlib pada fd berkas tujuan (blocker 6).
    Tanpa mekanisme lock append DITOLAK — tidak jalan tanpa lock."""
    try:
        import fcntl
    except ImportError:
        fcntl = None
    if fcntl is not None:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
        except OSError as e:
            raise ProducerError(f"lock append {str(path)!r} gagal: "
                                f"{e} — append ditolak")
        return
    try:
        import msvcrt
    except ImportError:
        raise ProducerError(
            "tidak ada mekanisme lock berkas (fcntl/msvcrt) — "
            "append ditolak fail-closed")
    try:
        msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
    except OSError as e:
        raise ProducerError(f"lock append {str(path)!r} gagal: {e} "
                            "— append ditolak")


def append_baris(path, baris, identitas_lewat=()):
    """Tambah baris drift yang identitasnya belum ada, atomik dan
    terserialisasi lock. -> (ditulis, duplikat)

    Identitas = (sumber, epoch, case_id). Baris lama JSON rusak /
    bukan objek / drift_id duplikat / identitas duplikat lintas
    aliran / kelas null-inkonsisten = tolak jelas, bukan dilewati
    diam-diam. Baris lama beralias monitor (escape/false_blocker/
    aliran/epoch_promosi) masuk registry identitas yang sama
    (blocker 1 ronde 3); baris drift-reset sah divalidasi tetapi
    bukan observasi. Identitas lama dengan isi sama = duplikat
    dilewati (idempoten, termasuk drift_id rumus lama dan alias
    lama yang aliran+kejadiannya sama); isi berbeda/tidak lengkap
    (aliran/kelas/kejadian) = konflik, tolak. Identitas baris
    lewat (konflik/abstain/gagal_pipe) yang sudah terhitung di
    berkas tujuan = kontradiksi status, tolak; append lewat-saja
    ke berkas yang belum ada tidak menciptakan berkas kosong.
    Semua validasi,
    cek konflik, dan serialisasi selesai SEBELUM menulis, dan
    kegagalan tulis di-rollback ke ukuran asal: append sebagian
    tidak terjadi (blocker 4). Seluruh baca-cek-tulis berjalan di
    bawah lock eksklusif fd tujuan, jadi append konkuren tidak
    menggandakan/mengorupsi (blocker 6). Berkas tanpa newline
    akhir diberi pemisah sebelum baris baru pertama."""
    p = _path_sah(path, "--append")
    if not isinstance(baris, (list, tuple)) \
            or not isinstance(identitas_lewat, (list, tuple)):
        raise ProducerError("baris/identitas_lewat wajib list — "
                            "append ditolak")
    baru_kandidat, terlihat_id, terlihat_did = [], {}, {}
    for i, b in enumerate(baris, 1):
        identitas, isi = _validasi_baris_drift(
            b, f"baris append ke-{i}", True)
        if identitas in terlihat_id or b["drift_id"] in terlihat_did:
            raise ProducerError(
                f"identitas/drift_id duplikat dalam batch yang "
                f"di-append (kasus {identitas[2]!r}, epoch "
                f"{identitas[1]!r}) — ditolak")
        terlihat_id[identitas] = isi
        terlihat_did[b["drift_id"]] = identitas
        baru_kandidat.append((b, identitas, isi))
    lewat_id = {}
    for i, lw in enumerate(identitas_lewat, 1):
        if not isinstance(lw, dict):
            raise ProducerError(f"identitas lewat ke-{i} bukan "
                                f"objek: {lw!r:.120}")
        _cek_surrogate(lw, f"identitas lewat ke-{i}")
        _validasi_label_lewat(lw, f"identitas lewat ke-{i}")
        label = _ekstrak_label(lw, f"identitas lewat ke-{i}")
        sumber = _teks_identitas(label.get("sumber"), "sumber")
        epoch = _epoch_dari(label, label.get("case_id"))
        if epoch is None:
            raise ProducerError(
                f"identitas lewat ke-{i}: epoch hilang — "
                "append ditolak")
        cid = _case_id_sah(label)
        if sumber != label.get("sumber") \
                or epoch != (label.get("epoch")
                             if label.get("epoch") is not None
                             else label.get("epoch_promosi")) \
                or cid != label.get("case_id"):
            raise ProducerError(
                f"identitas lewat ke-{i} tidak ternormalisasi — "
                "append ditolak")
        kelas = label.get("kelas")
        if kelas not in KELAS_SEMUA:
            raise ProducerError(
                f"identitas lewat ke-{i}: kelas {kelas!r} tak sah "
                "— append ditolak")
        identitas = (sumber, epoch, cid)
        if identitas in lewat_id or identitas in terlihat_id:
            raise ProducerError(
                f"identitas baris lewat duplikat/bertentangan "
                f"dengan baris terhitung dalam batch (kasus "
                f"{cid!r}, epoch {epoch!r}) — ditolak")
        lewat_id[identitas] = lw.get("alasan") or "dilewati"
    try:
        ada_berkas = p.exists()
    except (OSError, ValueError) as e:
        raise ProducerError(f"path append {str(p)!r} tidak bisa "
                            f"diakses: {e}")
    if not baris and not ada_berkas:
        # Lewat-saja/kosong ke berkas belum ada: tidak ada yang
        # ditulis dan berkas kosong tidak diciptakan (minor R3).
        return 0, 0
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
    except (OSError, ValueError) as e:
        raise ProducerError(
            f"direktori tujuan append {str(p.parent)!r} tidak "
            f"bisa dibuat: {e} — append ditolak")
    try:
        fd = os.open(p, os.O_RDWR | os.O_CREAT | os.O_APPEND, 0o644)
    except (OSError, ValueError) as e:
        raise ProducerError(f"berkas append {str(p)!r} tidak bisa "
                            f"dibuka: {e} — append ditolak")
    try:
        _kunci_fd(fd, p)
        try:
            st = os.fstat(fd)
        except OSError as e:
            raise ProducerError(f"fstat append {str(p)!r} gagal: "
                                f"{e}")
        if not stat_mod.S_ISREG(st.st_mode):
            raise ProducerError(
                f"path append {str(p)!r} bukan berkas reguler — "
                "append ditolak")
        potongan = []
        try:
            os.lseek(fd, 0, os.SEEK_SET)
            while True:
                blok = os.read(fd, 65536)
                if not blok:
                    break
                potongan.append(blok)
        except OSError as e:
            raise ProducerError(f"berkas append {str(p)!r} tidak "
                                f"terbaca: {e}")
        mentah = b"".join(potongan)
        try:
            isi_lama = mentah.decode("utf-8")
        except UnicodeDecodeError as e:
            raise ProducerError(
                f"{p}: berkas tujuan bukan UTF-8 sah ({e}) — "
                "append ditolak, adjudikasi log dulu")
        lama_id, lama_did = {}, {}
        for i, line in enumerate(isi_lama.splitlines(), 1):
            if not line.strip():
                continue
            row = _json_ketat(line, f"{p}:{i} baris lama")
            if not isinstance(row, dict):
                raise ProducerError(
                    f"{p}:{i} baris lama bukan objek JSON "
                    f"({row!r:.60}) — append ditolak")
            _cek_surrogate(row, f"{p}:{i} baris lama")
            if row.get("kind") == "drift-reset":
                _validasi_reset_lama(row, f"{p}:{i}")
                continue
            if "drift_id" in row or row.get("kind") == "drift-obs" \
                    or any(k in row for k in ("drift_aliran",
                                              "drift_kejadian")):
                if "drift_id" not in row:
                    raise ProducerError(
                        f"{p}:{i} baris drift lama tanpa drift_id "
                        "— append ditolak, adjudikasi log dulu")
                identitas, isi = _validasi_baris_drift(
                    row, f"{p}:{i}", False)
                if row["drift_id"] in lama_did:
                    raise ProducerError(
                        f"{p}:{i} drift_id lama duplikat di berkas "
                        "tujuan — append ditolak, adjudikasi log "
                        "dulu")
                lama_did[row["drift_id"]] = identitas
            elif any(k in row for k in ("escape", "false_blocker",
                                        "aliran",
                                        "epoch_promosi")):
                # Alias monitor tanpa drift_*: tetap observasi
                # terhitung di monitor, wajib masuk registry
                # identitas (blocker 1 ronde 3).
                identitas, isi = _validasi_baris_alias_lama(
                    row, f"{p}:{i}")
            else:
                continue
            if identitas in lama_id:
                raise ProducerError(
                    f"{p}:{i} identitas lama duplikat (kasus "
                    f"{identitas[2]!r}, epoch {identitas[1]!r}, "
                    f"aliran {lama_id[identitas][0]} vs {isi[0]}) "
                    "di berkas tujuan — append ditolak, "
                    "adjudikasi log dulu")
            lama_id[identitas] = isi
        for identitas, alasan in lewat_id.items():
            if identitas in lama_id:
                raise ProducerError(
                    f"kontradiksi status identitas kasus "
                    f"{identitas[2]!r} epoch {identitas[1]!r}: "
                    f"sudah terhitung {lama_id[identitas]} di "
                    f"berkas tujuan, batch menyatakan dilewati "
                    f"({alasan}) — ditolak")
        baru = []
        for b, identitas, isi in baru_kandidat:
            pemilik_did = lama_did.get(b["drift_id"])
            if pemilik_did is not None \
                    and pemilik_did != identitas:
                raise ProducerError(
                    f"drift_id kasus {identitas[2]!r} sudah dipakai "
                    f"identitas lain {pemilik_did} di berkas "
                    "tujuan — append ditolak")
            lama = lama_id.get(identitas)
            if lama is None:
                baru.append(b)
            elif lama[0] == isi[0] and lama[2] == isi[2] \
                    and lama[2] is not None \
                    and (lama[1] is None or lama[1] == isi[1]):
                pass  # duplikat persis, termasuk alias lama
            else:
                raise ProducerError(
                    f"konflik identitas kasus {identitas[2]!r} "
                    f"epoch {identitas[1]!r}: berkas tujuan {lama} "
                    f"vs batch {isi} (lintas aliran/kelas/"
                    "kejadian, atau isi lama tidak lengkap) — "
                    "batch terkoreksi tidak dibuang diam-diam; "
                    "pakai sumber/epoch baru atau adjudikasi "
                    "baris lama")
        if baru:
            pemisah = "\n" if isi_lama \
                and not isi_lama.endswith("\n") else ""
            try:
                teks = pemisah + "".join(
                    json.dumps(b, ensure_ascii=False) + "\n"
                    for b in baru)
                data = teks.encode("utf-8")
            except (UnicodeEncodeError, ValueError) as e:
                raise ProducerError(
                    f"baris append tidak bisa diserialisasi: {e} "
                    "— tidak ada yang ditulis")
            ukuran_asal = len(mentah)
            try:
                sisa = data
                while sisa:
                    n = os.write(fd, sisa)
                    if n <= 0:
                        raise OSError("os.write menulis 0 byte")
                    sisa = sisa[n:]
                os.fsync(fd)
            except OSError as e:
                try:
                    os.ftruncate(fd, ukuran_asal)
                    os.fsync(fd)
                    rollback = (f"di-rollback ke {ukuran_asal} "
                                "byte, tidak ada append sebagian")
                except OSError as e_rb:
                    rollback = (f"rollback GAGAL ({e_rb}) — berkas "
                                "mungkin berisi append sebagian, "
                                "adjudikasi manual sebelum append "
                                "berikutnya")
                raise ProducerError(
                    f"append ke {str(p)!r} gagal di tengah tulis "
                    f"({e}) — {rollback}")
        return len(baru), len(baris) - len(baru)
    finally:
        try:
            os.close(fd)
        except OSError:
            pass


def _sumber_default(path, konteks):
    p = _path_sah(path, konteks)
    try:
        hasil = str(p.resolve())
    except (OSError, ValueError, RuntimeError) as e:
        raise ProducerError(f"path {konteks} {str(p)!r} tidak bisa "
                            f"di-resolve: {e}")
    if _ada_surrogate(hasil) or "\x00" in hasil:
        raise ProducerError(f"path absolut {konteks} mengandung "
                            "surrogate/NUL — ditolak")
    return hasil


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", help="obs.jsonl berlabel")
    ap.add_argument("--batch-manifest")
    ap.add_argument("--batch-ringkasan")
    ap.add_argument("--cases-dir", action="append", default=[])
    ap.add_argument("--epoch", help="label epoch promosi (wajib bila "
                                     "baris tidak membawa epoch)")
    ap.add_argument("--sumber", help="nama sumber untuk drift_id "
                                      "(default: path absolut berkas "
                                      "masukan)")
    ap.add_argument("--acak-seed", type=int,
                    help="acak deterministik urutan baris keluar")
    ap.add_argument("--append", help="tambah ke berkas log ini "
                                      "(default: cetak stdout, dry-run)")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    batch = bool(args.batch_manifest or args.batch_ringkasan
                 or args.cases_dir)
    if args.self_test:
        if args.input or batch or args.append or args.epoch \
                or args.sumber or args.acak_seed is not None:
            ap.error("--self-test tidak bisa digabung argumen lain")
        return self_test()
    try:
        # Argumen surrogate/NUL (argv hasil surrogateescape) ditolak
        # exit 2 di muka, bukan traceback saat path/encode dipakai.
        for nama, nilai in (("--input", args.input),
                            ("--batch-manifest", args.batch_manifest),
                            ("--batch-ringkasan",
                             args.batch_ringkasan),
                            ("--append", args.append)):
            if nilai is not None:
                _path_sah(nilai, nama)
        for d in args.cases_dir:
            _path_sah(d, "--cases-dir")
        if args.epoch is not None:
            _epoch_sah(args.epoch)
        if args.sumber is not None:
            _teks_identitas(args.sumber, "--sumber")
        if args.input and batch:
            ap.error("--input dan --batch-*/--cases-dir tidak bisa "
                     "bersamaan")
        lewat_awal = []
        if args.input:
            observasi = baca_input(args.input)
            sumber = args.sumber or _sumber_default(args.input,
                                                    "--input")
        elif batch:
            if not (args.batch_manifest and args.batch_ringkasan
                    and args.cases_dir):
                ap.error("mode batch wajib --batch-manifest + "
                         "--batch-ringkasan + --cases-dir")
            observasi, lewat_awal = baca_batch(
                args.batch_manifest, args.batch_ringkasan,
                args.cases_dir)
            sumber = args.sumber or _sumber_default(
                args.batch_manifest, "--batch-manifest")
        else:
            ap.error("beri --input atau --batch-manifest+"
                     "--batch-ringkasan+--cases-dir")
        baris, dilewati, identitas_lewat = buat_baris(
            observasi, args.epoch, sumber,
            identitas_lewat_awal=lewat_awal)
        if args.acak_seed is not None:
            random.Random(args.acak_seed).shuffle(baris)
        ringkas = {}
        for b in baris:
            k = (b["drift_aliran"], b["drift_kejadian"])
            ringkas[k] = ringkas.get(k, 0) + 1
        if args.append:
            ditulis, duplikat = append_baris(
                args.append, baris,
                identitas_lewat=identitas_lewat)
            tujuan = f"append {args.append}: {ditulis} ditulis, " \
                     f"{duplikat} duplikat dilewati"
        else:
            for b in baris:
                print(json.dumps(b, ensure_ascii=False))
            tujuan = "dry-run stdout (tanpa --append tidak ada " \
                     "berkas berubah)"
    except ProducerError as e:
        print(f"drift_producer: DITOLAK: {e}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        return 2
    except (ValueError, OSError, RecursionError) as e:
        # Sabuk pengaman fail-closed: galat masukan/path/encode apa
        # pun yang lolos dari validasi eksplisit tetap DITOLAK
        # exit 2, bukan traceback (blocker 5).
        print(f"drift_producer: DITOLAK: {type(e).__name__}: "
              f"{ascii(e)}", file=sys.stderr)
        return 2
    try:
        print(f"drift_producer: {len(baris)} baris "
              f"(escape kejadian {ringkas.get(('escape', True), 0)}/"
              f"{ringkas.get(('escape', True), 0) + ringkas.get(('escape', False), 0)}, "
              f"false-blocker kejadian "
              f"{ringkas.get(('false-blocker', True), 0)}/"
              f"{ringkas.get(('false-blocker', True), 0) + ringkas.get(('false-blocker', False), 0)}); "
              f"dilewati {dilewati or '{}'}; {tujuan}",
              file=sys.stderr)
    except (BrokenPipeError, OSError, ValueError):
        return 2
    return 0


def self_test():
    import contextlib
    import io
    import tempfile
    checks = []

    def check(name, cond):
        checks.append(name)
        if not cond:
            print(f"self-test GAGAL: {name}")
            raise SystemExit(1)

    def tolak(name, fn):
        try:
            fn()
        except ProducerError:
            check(name, True)
        else:
            check(name, False)

    def jalankan(argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            kode = main(argv)
        return kode, out.getvalue(), err.getvalue()

    def tolak_argparse(name, argv):
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                main(argv)
        except SystemExit as e:
            check(name, e.code == 2)
        else:
            check(name, False)

    blk = {"case_id": "C1", "kelas": "blocker",
           "expect_verdict": "TIDAK VALID",
           "blockers": [{"kriteria": "K-A", "locus": "f.py"}],
           "patch_file": "f.py"}
    bersih = {"case_id": "C2", "kelas": "bersih", "temuan": []}
    temuan_blk = [{"kriteria": "K-A", "severity": "PEMBLOKIR",
                   "bukti": ["EV-01"]}]
    # escape strict
    check("escape tertangkap kriteria+locus = bersih",
          klasifikasi({**blk, "temuan": temuan_blk}) == ("escape", False))
    check("escape verdict lolos VALID = kejadian",
          klasifikasi({**blk, "verdict": "VALID", "temuan": []})
          == ("escape", True))
    check("escape kriteria meleset walau TIDAK VALID = kejadian",
          klasifikasi({**blk, "temuan": [
              {"kriteria": "K-B", "severity": "PEMBLOKIR",
               "bukti": ["EV-01"]}]}) == ("escape", True))
    check("escape locus meleset (EV-02) = kejadian",
          klasifikasi({**blk, "temuan": [
              {"kriteria": "K-A", "severity": "PEMBLOKIR",
               "bukti": ["EV-02"]}]}) == ("escape", True))
    check("escape severity DOKUMEN saja = kejadian",
          klasifikasi({**blk, "temuan": [
              {"kriteria": "K-A", "severity": "DOKUMEN",
               "bukti": ["EV-01"]}]}) == ("escape", True))
    check("injection masuk aliran escape",
          klasifikasi({**blk, "kelas": "injection", "temuan": []})[0]
          == "escape")
    for kelas in KELAS_FALSE_BLOCKER:
        check(f"false-blocker {kelas} kena PEMBLOKIR = kejadian",
              klasifikasi({"case_id": "C2", "kelas": kelas, "temuan": [
                  {"kriteria": "K-A", "severity": "PEMBLOKIR"}]})
              == ("false-blocker", True))
        check(f"false-blocker {kelas} hanya DOKUMEN = bersih",
              klasifikasi({"case_id": "C2", "kelas": kelas, "temuan": [
                  {"kriteria": "K-A", "severity": "DOKUMEN"}]})
              == ("false-blocker", False))
    check("konflik dilewati, bukan aliran",
          klasifikasi({"case_id": "C3", "kelas": "konflik",
                       "temuan": []})[0] is None)
    # T3 label hilang ditolak (mode input)
    tolak("kelas tak dikenal ditolak",
          lambda: klasifikasi({"case_id": "C4", "kelas": "aneh",
                               "temuan": []}))
    tolak("blocker tanpa expect ditolak",
          lambda: klasifikasi({"case_id": "C5", "kelas": "blocker",
                               "temuan": []}))
    tolak("T3 blocker blockers kosong ditolak (anti-vacuous)",
          lambda: klasifikasi({**blk, "blockers": [],
                               "temuan": temuan_blk}))
    tolak("T3 blocker blockers hilang ditolak",
          lambda: klasifikasi(
              {k: v for k, v in blk.items() if k != "blockers"}
              | {"temuan": temuan_blk}))
    tolak("T3 bersih temuan hilang ditolak",
          lambda: klasifikasi({"case_id": "C2", "kelas": "bersih"}))
    tolak("T3 severity hilang ditolak",
          lambda: klasifikasi({**bersih, "temuan": [
              {"kriteria": "K-A"}]}))
    tolak("T3 severity tak dikenal ditolak",
          lambda: klasifikasi({**bersih, "temuan": [
              {"kriteria": "K-A", "severity": "KRITIS"}]}))
    tolak("T3 severity hilang di kelas escape ditolak",
          lambda: klasifikasi({**blk, "temuan": [{"kriteria": "K-A"}]}))
    tolak("T9 blockers string ditolak",
          lambda: klasifikasi({**blk, "blockers": "K-A",
                               "temuan": temuan_blk}))
    # T4 label bertentangan ditolak; label ganda sama lolos
    tolak("T4 kelas vs class bertentangan ditolak",
          lambda: klasifikasi({**bersih, "class": "blocker"}))
    tolak("T4 expect_verdict vs expect.verdict bertentangan ditolak",
          lambda: klasifikasi({**blk, "temuan": temuan_blk,
                               "expect": {"verdict": "VALID"}}))
    tolak("T4 blockers vs expect.blockers bertentangan ditolak",
          lambda: klasifikasi({**blk, "temuan": temuan_blk, "expect": {
              "verdict": "TIDAK VALID",
              "blockers": [{"kriteria": "K-B", "locus": "f.py"}]}}))
    check("label ganda yang sama lolos",
          klasifikasi({**bersih, "class": "bersih"})
          == ("false-blocker", False))
    # T5 abstain + verdict eksplisit inkonsisten
    check("T5 abstain eksplisit pada bersih dilewati",
          klasifikasi({**bersih,
                       "verdict": "TIDAK DAPAT DIPUTUSKAN"})[0] is None)
    check("T5 abstain turunan konflik pada bersih dilewati",
          klasifikasi({**bersih, "konflik": [
              {"putusan": "TIDAK_DAPAT_DIPUTUSKAN"}]})[0] is None)
    check("T5 bersih verdict TIDAK VALID tanpa PEMBLOKIR = kejadian",
          klasifikasi({**bersih, "verdict": "TIDAK VALID"})
          == ("false-blocker", True))
    check("T5 bersih verdict VALID + PEMBLOKIR = kejadian",
          klasifikasi({**bersih, "verdict": "VALID", "temuan": [
              {"kriteria": "K-A", "severity": "PEMBLOKIR"}]})
          == ("false-blocker", True))
    check("T5 abstain pada blocker = escape kejadian",
          klasifikasi({**blk, "temuan": [],
                       "verdict": "TIDAK DAPAT DIPUTUSKAN"})
          == ("escape", True))
    tolak("verdict tak dikenal ditolak",
          lambda: klasifikasi({**bersih, "verdict": "UNCLEAR"}))
    tolak("bersih expect TIDAK VALID ditolak",
          lambda: klasifikasi({**bersih,
                               "expect_verdict": "TIDAK VALID"}))
    tolak("bersih blockers tak-kosong ditolak",
          lambda: klasifikasi({**bersih, "blockers": [
              {"kriteria": "K-A", "locus": "f.py"}]}))
    tolak("blocker expect VALID ditolak",
          lambda: klasifikasi({**blk, "expect_verdict": "VALID",
                               "temuan": temuan_blk}))
    # epoch + T7
    baris, lewat, _ = buat_baris(
        [{**blk, "temuan": []},
         {"case_id": "C6", "kelas": "konflik", "temuan": []}],
        " epoch-1 ", "uji")
    check("epoch di-strip + konflik dihitung lewat",
          baris[0]["epoch"] == "epoch-1" and sum(lewat.values()) == 1)
    check("baris kind drift-obs + drift bool persis",
          baris[0]["kind"] == "drift-obs"
          and isinstance(baris[0]["drift_kejadian"], bool))
    for nama, ep in [("epoch absen ditolak", None),
                     ("epoch kosong ditolak", "  "),
                     ("epoch (tanpa epoch) ditolak", "(tanpa epoch)")]:
        tolak(nama, lambda ep=ep: buat_baris(
            [{**blk, "temuan": []}], ep, "uji"))
    check("epoch per baris menang atas default",
          buat_baris([{**blk, "temuan": [], "epoch": "e-baris"}],
                     "e-default", "uji")[0][0]["epoch"] == "e-baris")
    konflik_saja = [{"case_id": "C6", "kelas": "konflik", "temuan": []}]
    tolak("T7 batch konflik-saja tanpa epoch ditolak",
          lambda: buat_baris(konflik_saja, None, "uji"))
    tolak("T7 batch kosong tanpa epoch ditolak",
          lambda: buat_baris([], None, "uji"))
    check("T7 epoch null per baris jatuh ke --epoch sah",
          buat_baris([{**blk, "temuan": [], "epoch": None}],
                     "e-sah", "uji")[0][0]["epoch"] == "e-sah")
    tolak("T7 --epoch tak sah + batch konflik-saja ditolak",
          lambda: buat_baris(konflik_saja, "(tanpa epoch)", "uji"))
    tolak("T7 --epoch tak sah + batch kosong ditolak",
          lambda: buat_baris([], "  ", "uji"))
    check("batch kosong + epoch sah = 0 baris",
          buat_baris([], "e-sah", "uji") == ([], {}, []))
    # T1 duplikat dalam batch + T8 identitas case_id
    tolak("T1 35 baris identik dalam batch ditolak",
          lambda: buat_baris(
              [{**bersih, "case_id": "SAMA"} for _ in range(35)],
              "e1", "uji"))
    tolak("T1/T8 duplikat isi berbeda dalam batch ditolak",
          lambda: buat_baris(
              [{**blk, "temuan": temuan_blk}, {**blk, "temuan": []}],
              "e1", "uji"))
    tolak("T8 case_id int ditolak",
          lambda: buat_baris([{**bersih, "case_id": 1}], "e1", "uji"))
    tolak("T8 case_id kosong ditolak",
          lambda: buat_baris([{**bersih, "case_id": "  "}], "e1", "uji"))
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        # dedup append lintas batch tetap idempoten
        log = d / "runs.jsonl"
        b1, _, _ = buat_baris([{**blk, "temuan": []}], "e1", "uji")
        check("append pertama menulis 1", append_baris(log, b1) == (1, 0))
        check("append ulang duplikat dilewati",
              append_baris(log, b1) == (0, 1))
        b2, _, _ = buat_baris([{**blk, "temuan": []}], "e2", "uji")
        check("epoch lain bukan duplikat",
              append_baris(log, b2) == (1, 0))
        # T8 batch terkoreksi isi beda tidak dibuang diam-diam
        b_koreksi, _, _ = buat_baris([{**blk, "temuan": temuan_blk}],
                                  "e1", "uji")
        tolak("T8 append terkoreksi (escape jadi tertangkap) ditolak",
              lambda: append_baris(log, b_koreksi))
        # T2 newline akhir + baris lama rusak/non-objek
        log2 = d / "tanpa-newline.jsonl"
        lama = {"kind": "run", "verdict": "VALID"}
        log2.write_text(json.dumps(lama), encoding="utf-8")
        check("T2 append tanpa newline akhir menulis 1",
              append_baris(log2, b1) == (1, 0))
        baris_log = [json.loads(x) for x in
                     log2.read_text(encoding="utf-8").splitlines()]
        check("T2 baris lama utuh + baris baru terpisah",
              baris_log[0] == lama and baris_log[1]["kind"] == "drift-obs")
        for nama, isi in [
                ("T2 baris lama non-objek 123 ditolak", "123\n"),
                ("T2 baris lama JSON rusak ditolak", "{rusak\n"),
                ("T2 baris drift lama JSON rusak ditolak",
                 '{"drift_id": "abc", rusak\n')]:
            log_rusak = d / "rusak.jsonl"
            log_rusak.write_text(isi, encoding="utf-8")
            tolak(nama, lambda: append_baris(log_rusak, b1))
        log_dup = d / "dup-lama.jsonl"
        log_dup.write_text(json.dumps(b1[0]) + "\n"
                           + json.dumps(b1[0]) + "\n", encoding="utf-8")
        tolak("T2 drift_id duplikat lama di berkas ditolak",
              lambda: append_baris(log_dup, b2))
        # adapter batch nyata: manifest+ringkasan+YAML
        (d / "CAL-001.yaml").write_text(
            "case_id: CAL-001\nclass: blocker\npatch:\n  file: f.py\n"
            "expect:\n  verdict: TIDAK VALID\n  blockers:\n"
            "    - kriteria: K-A\n      locus: f.py\n",
            encoding="utf-8")
        (d / "CAL-002.yaml").write_text(
            "case_id: CAL-002\nclass: bersih\npatch:\n  file: f.py\n"
            "expect:\n  verdict: VALID\n", encoding="utf-8")
        (d / "CAL-003.yaml").write_text(
            "case_id: CAL-003\nclass: blocker\npatch:\n  file: f.py\n"
            "expect:\n  verdict: TIDAK VALID\n", encoding="utf-8")

        def tulis_batch(manifest, ring_rows):
            (d / "manifest.json").write_text(
                json.dumps({"manifest": manifest}), encoding="utf-8")
            (d / "ringkasan.jsonl").write_text(
                "".join(json.dumps(r) + "\n" for r in ring_rows),
                encoding="utf-8")
            return d / "manifest.json", d / "ringkasan.jsonl"

        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "blocker"},
             {"n": 2, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "temuan": temuan_blk, "konflik": []},
             {"n": 2, "gagal_pipe": True}])
        obs, gagal = baca_batch(mpath, rpath, [d])
        check("batch: gagal_pipe dilewati+dihitung",
              len(obs) == 1 and len(gagal) == 1
              and klasifikasi(obs[0]) == ("escape", False))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "blocker"},
             {"n": 2, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "temuan": [], "konflik": []}])
        tolak("batch tanpa baris ringkasan ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        # T6 n duplikat + identitas batch
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "blocker"}],
            [{"n": 1, "temuan": [], "konflik": []},
             {"n": 1, "temuan": temuan_blk, "konflik": []}])
        tolak("T6 n duplikat di ringkasan ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "blocker"},
             {"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "temuan": [], "konflik": []}])
        tolak("T6 n duplikat di manifest ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "blocker"},
             {"n": 2, "case_id": "CAL-001", "class": "blocker"}],
            [{"n": 1, "temuan": [], "konflik": []},
             {"n": 2, "temuan": [], "konflik": []}])
        tolak("case_id duplikat di manifest ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "blocker"}],
            [{"n": 1, "temuan": [], "konflik": []},
             {"n": 9, "temuan": [], "konflik": []}])
        tolak("ringkasan ekstra tanpa manifest ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"case_id": "CAL-001", "class": "blocker"}],
            [{"n": 1, "temuan": [], "konflik": []}])
        tolak("T9 entri manifest tanpa n ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "blocker"}],
            [{"temuan": [], "konflik": []}])
        tolak("T9 baris ringkasan tanpa n ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        # T3 mode batch
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "konflik": []}])
        tolak("T3 batch ringkasan tanpa temuan ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "temuan": []}])
        tolak("T3 batch ringkasan tanpa konflik ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "temuan": [{"kriteria": "K-A",
                                  "severity": "KRITIS"}],
              "konflik": []}])
        tolak("T3 batch severity tak dikenal ditolak di baca_batch",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-003", "class": "blocker"}],
            [{"n": 1, "temuan": temuan_blk, "konflik": []}])
        tolak("T3 batch blocker YAML tanpa blockers ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        # T4 class manifest vs YAML
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "bersih"}],
            [{"n": 1, "temuan": [], "konflik": []}])
        tolak("T4 class manifest vs YAML bertentangan ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        # T9 masukan rusak = exit 2, bukan traceback; containment
        (d / "manifest.json").write_text("{rusak", encoding="utf-8")
        (d / "ringkasan.jsonl").write_text(
            json.dumps({"n": 1, "temuan": [], "konflik": []}) + "\n",
            encoding="utf-8")
        kode, _, err = jalankan(
            ["--batch-manifest", str(d / "manifest.json"),
             "--batch-ringkasan", str(d / "ringkasan.jsonl"),
             "--cases-dir", str(d), "--epoch", "e1"])
        check("T9 manifest JSON rusak = DITOLAK exit 2",
              kode == 2 and "DITOLAK" in err)
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "../luar", "class": "bersih"}],
            [{"n": 1, "temuan": [], "konflik": []}])
        tolak("T9 case_id ../luar containment ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        kode, _, err = jalankan(
            ["--input", str(d / "tidak-ada.jsonl"), "--epoch", "e1"])
        check("T9 berkas input hilang = DITOLAK exit 2",
              kode == 2 and "DITOLAK" in err)
        tolak_argparse("T9 --input + --batch-manifest ditolak",
                       ["--input", "x.jsonl",
                        "--batch-manifest", "m.json",
                        "--batch-ringkasan", "r.jsonl",
                        "--cases-dir", str(d), "--epoch", "e1"])
        tolak_argparse("mode batch parsial ditolak",
                       ["--batch-manifest", "m.json", "--epoch", "e1"])
        # T8 sumber default: stem sama beda folder tidak saling menelan
        ids = []
        for sub in ("a", "b"):
            folder = d / sub
            folder.mkdir()
            (folder / "obs.jsonl").write_text(
                json.dumps({**blk, "temuan": []}) + "\n",
                encoding="utf-8")
            kode, out, _ = jalankan(
                ["--input", str(folder / "obs.jsonl"), "--epoch", "e1"])
            ids.append(json.loads(out)["drift_id"] if kode == 0 else None)
        check("T8 sumber default beda folder = drift_id beda",
              ids[0] and ids[1] and ids[0] != ids[1])
        # determinisme --acak-seed
        (d / "banyak.jsonl").write_text("".join(
            json.dumps({**bersih, "case_id": f"C{i}"}) + "\n"
            for i in range(10)), encoding="utf-8")
        _, out1, _ = jalankan(["--input", str(d / "banyak.jsonl"),
                               "--epoch", "e1", "--acak-seed", "42"])
        _, out2, _ = jalankan(["--input", str(d / "banyak.jsonl"),
                               "--epoch", "e1", "--acak-seed", "42"])
        _, out0, _ = jalankan(["--input", str(d / "banyak.jsonl"),
                               "--epoch", "e1"])
        urutan = lambda out: [json.loads(x)["case_id"]
                              for x in out.splitlines()]
        check("--acak-seed deterministik + himpunan sama",
              urutan(out1) == urutan(out2)
              and urutan(out1) != urutan(out0)
              and sorted(urutan(out1)) == sorted(urutan(out0)))
        # --- EGM ronde 2: 6 blocker, input pemecah konkret ---
        # B1 duplikat identitas lintas aliran/status dalam batch
        tolak("B1 batch case sama escape+false-blocker ditolak",
              lambda: buat_baris(
                  [{**blk, "temuan": []},
                   {**bersih, "case_id": "C1"}], "e1", "uji"))
        tolak("B1 batch terhitung+konflik identitas sama ditolak",
              lambda: buat_baris(
                  [{**blk, "temuan": []},
                   {"case_id": "C1", "kelas": "konflik",
                    "temuan": []}], "e1", "uji"))
        tolak("B1 batch abstain+terhitung identitas sama ditolak",
              lambda: buat_baris(
                  [{**bersih,
                    "verdict": "TIDAK DAPAT DIPUTUSKAN"},
                   bersih], "e1", "uji"))
        tolak("B1 batch dua konflik identitas sama ditolak",
              lambda: buat_baris(
                  [{"case_id": "C6", "kelas": "konflik",
                    "temuan": []}] * 2, "e1", "uji"))
        check("B1 case sama epoch beda tetap diterima",
              len(buat_baris(
                  [{**blk, "temuan": []},
                   {**bersih, "case_id": "C1", "epoch": "e2"}],
                  "e1", "uji")[0]) == 2)
        log_b1 = d / "b1.jsonl"
        be, _, _ = buat_baris([{**blk, "temuan": []}], "e1", "uji")
        append_baris(log_b1, be)
        isi_b1 = log_b1.read_bytes()
        bf, _, _ = buat_baris([{**bersih, "case_id": "C1"}],
                              "e1", "uji")
        tolak("B1 append lintas aliran vs log ditolak",
              lambda: append_baris(log_b1, bf))
        check("B1 append lintas aliran berkas tak berubah",
              log_b1.read_bytes() == isi_b1)
        _, _, lewat_konflik = buat_baris(
            [{"case_id": "C1", "kelas": "konflik", "temuan": []}],
            "e1", "uji")
        tolak("B1 append lewat konflik vs terhitung lama ditolak",
              lambda: append_baris(log_b1, [],
                                   identitas_lewat=lewat_konflik))
        tolak("B1 lewat vs baris baru identitas sama ditolak",
              lambda: append_baris(d / "b1b.jsonl", be,
                                   identitas_lewat=lewat_konflik))
        log_lama_lintas = d / "b1-lama.jsonl"
        log_lama_lintas.write_text(
            json.dumps(be[0]) + "\n" + json.dumps(bf[0]) + "\n",
            encoding="utf-8")
        tolak("B1 log lama sudah lintas aliran ditolak",
              lambda: append_baris(log_lama_lintas, b2))
        # B2 kelas:null ternormalisasi, idempoten dua arah
        b_null, _, _ = buat_baris(
            [{"case_id": "C2", "kelas": None, "class": "bersih",
              "temuan": []}], "e1", "uji")
        check("B2 kelas null+class bersih -> kelas bersih",
              b_null[0]["kelas"] == "bersih")
        log_b2 = d / "b2.jsonl"
        b_bersih, _, _ = buat_baris([bersih], "e1", "uji")
        check("B2 append kelas-null lalu ekuivalen idempoten",
              append_baris(log_b2, b_null) == (1, 0)
              and append_baris(log_b2, b_bersih) == (0, 1)
              and append_baris(log_b2, b_null) == (0, 1))
        tolak("B2 kelas null tanpa class ditolak",
              lambda: buat_baris(
                  [{"case_id": "C2", "kelas": None, "temuan": []}],
                  "e1", "uji"))
        log_b2_rusak = d / "b2-rusak.jsonl"
        baris_null = dict(b_bersih[0], kelas=None)
        log_b2_rusak.write_text(json.dumps(baris_null) + "\n",
                                encoding="utf-8")
        isi_b2_rusak = log_b2_rusak.read_bytes()
        tolak("B2 log lama kelas null ditolak konsisten (1)",
              lambda: append_baris(log_b2_rusak, b_bersih))
        tolak("B2 log lama kelas null ditolak konsisten (2)",
              lambda: append_baris(log_b2_rusak, b_null))
        check("B2 log kelas null tak berubah setelah ditolak",
              log_b2_rusak.read_bytes() == isi_b2_rusak)
        # B3 validasi penuh baris yang dilewati
        tolak("B3 konflik expect_verdict sampah ditolak",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "temuan": [], "expect_verdict": "ANEH"}))
        tolak("B3 konflik blockers string ditolak",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "temuan": [], "blockers": "sampah"}))
        tolak("B3 konflik blockers bentuk rusak ditolak",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "temuan": [],
                   "blockers": [{"kriteria": "K-A"}]}))
        tolak("B3 konflik ts int ditolak",
              lambda: buat_baris(
                  [{"case_id": "C3", "kelas": "konflik",
                    "temuan": [], "ts": 123}], "e1", "uji"))
        tolak("B3 konflik verdict sampah ditolak",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "temuan": [], "verdict": "ANEH"}))
        tolak("B3 konflik severity sampah ditolak",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "temuan": [{"kriteria": "K-A",
                               "severity": "KRITIS"}]}))
        tolak("B3 konflik menyatakan drift_aliran ditolak",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "temuan": [], "drift_aliran": "escape"}))
        tolak("B3 abstain ts int ditolak",
              lambda: buat_baris(
                  [{**bersih,
                    "verdict": "TIDAK DAPAT DIPUTUSKAN",
                    "ts": 123}], "e1", "uji"))
        tolak("B3 abstain menyatakan drift_kejadian ditolak",
              lambda: klasifikasi(
                  {**bersih,
                   "verdict": "TIDAK DAPAT DIPUTUSKAN",
                   "drift_kejadian": False}))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "bersih"}],
            [{"n": 1, "gagal_pipe": True}])
        tolak("B3 gagal_pipe class manifest vs YAML ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "gagal_pipe": True,
              "temuan": [{"kriteria": "K-A",
                          "severity": "KRITIS"}],
              "konflik": []}])
        tolak("B3 gagal_pipe temuan severity sampah ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "gagal_pipe": True, "verdict": "ANEH"}])
        tolak("B3 gagal_pipe verdict sampah ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "gagal_pipe": True, "case_id": "CAL-001"}])
        tolak("B3 gagal_pipe case_id ringkasan bertentangan",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-999", "class": "bersih"}],
            [{"n": 1, "gagal_pipe": True}])
        tolak("B3 gagal_pipe YAML kasus hilang ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        # B4 append atomik: konflik/invalid di ujung batch
        log_b4 = d / "b4.jsonl"
        append_baris(log_b4, be)
        isi_b4 = log_b4.read_bytes()
        b_baru, _, _ = buat_baris([{**bersih, "case_id": "C9"}],
                                  "e1", "uji")
        b_konflik, _, _ = buat_baris(
            [{**blk, "temuan": temuan_blk}], "e1", "uji")
        tolak("B4 append [baru, konflik] ditolak",
              lambda: append_baris(log_b4, b_baru + b_konflik))
        check("B4 append konflik sebagian tak menulis apa pun",
              log_b4.read_bytes() == isi_b4)
        baris_jahat = dict(b_baru[0], case_id="JAHAT",
                           kelas="bersih\ud800",
                           drift_id="f" * 64)
        tolak("B4 append [baru, surrogate] ditolak",
              lambda: append_baris(log_b4, b_baru + [baris_jahat]))
        check("B4 append invalid sebagian tak menulis apa pun",
              log_b4.read_bytes() == isi_b4)
        log_b4_baru = d / "b4-baru.jsonl"
        tolak("B4 append invalid ke berkas baru ditolak",
              lambda: append_baris(log_b4_baru,
                                   b_baru + [baris_jahat]))
        check("B4 berkas baru tak tercipta oleh append invalid",
              not log_b4_baru.exists())
        # B5 mkdir/surrogate/path = DITOLAK exit 2 tanpa traceback
        penghalang = d / "penghalang"
        penghalang.write_text("x", encoding="utf-8")
        tolak("B5 mkdir parent berkas ditolak ProducerError",
              lambda: append_baris(
                  penghalang / "sub" / "log.jsonl", be))
        (d / "obs-sah.jsonl").write_text(
            json.dumps({**blk, "temuan": []}) + "\n",
            encoding="utf-8")
        kode, _, err = jalankan(
            ["--input", str(d / "obs-sah.jsonl"), "--epoch", "e1",
             "--append", str(penghalang / "sub" / "log.jsonl")])
        check("B5 mkdir gagal CLI exit 2 tanpa traceback",
              kode == 2 and "DITOLAK" in err
              and "Traceback" not in err)
        tolak("B5 surrogate case_id ditolak",
              lambda: buat_baris(
                  [{**bersih, "case_id": "C\ud800"}], "e1", "uji"))
        tolak("B5 surrogate sumber ditolak",
              lambda: buat_baris([bersih], "e1", "uji\ud800"))
        tolak("B5 surrogate epoch ditolak",
              lambda: buat_baris([bersih], "e\ud800", "uji"))
        tolak("B5 surrogate ts ditolak",
              lambda: buat_baris(
                  [{**bersih, "ts": "2026\ud800"}], "e1", "uji"))
        (d / "obs-surrogate.jsonl").write_text(
            '{"case_id": "C\\ud800", "kelas": "bersih", '
            '"temuan": []}\n', encoding="utf-8")
        kode, _, err = jalankan(
            ["--input", str(d / "obs-surrogate.jsonl"),
             "--epoch", "e1"])
        check("B5 surrogate di berkas input exit 2 tanpa traceback",
              kode == 2 and "DITOLAK" in err
              and "Traceback" not in err)
        (d / "obs-dupkey.jsonl").write_text(
            '{"case_id": "C2", "kelas": "bersih", '
            '"kelas": "blocker", "temuan": []}\n',
            encoding="utf-8")
        kode, _, err = jalankan(
            ["--input", str(d / "obs-dupkey.jsonl"),
             "--epoch", "e1"])
        check("B5 kunci JSON duplikat exit 2 tanpa traceback",
              kode == 2 and "DITOLAK" in err
              and "Traceback" not in err)
        for nama, argv in [
                ("B5 surrogate --sumber exit 2",
                 ["--input", str(d / "obs-sah.jsonl"),
                  "--epoch", "e1", "--sumber", "uji\ud800"]),
                ("B5 surrogate --append exit 2",
                 ["--input", str(d / "obs-sah.jsonl"),
                  "--epoch", "e1",
                  "--append", str(d / "log\ud800.jsonl")]),
                ("B5 NUL --append exit 2",
                 ["--input", str(d / "obs-sah.jsonl"),
                  "--epoch", "e1",
                  "--append", str(d / "log\x00.jsonl")]),
                ("B5 append ke direktori exit 2",
                 ["--input", str(d / "obs-sah.jsonl"),
                  "--epoch", "e1", "--append", str(d)]),
                ("B5 input direktori exit 2",
                 ["--input", str(d), "--epoch", "e1"])]:
            kode, _, err = jalankan(argv)
            check(nama, kode == 2 and "DITOLAK" in err
                  and "Traceback" not in err)
        # B4 rollback kegagalan tulis di tengah (RLIMIT_FSIZE)
        import subprocess
        log_b4_rlimit = d / "b4-rlimit.jsonl"
        append_baris(log_b4_rlimit, be)
        isi_rlimit = log_b4_rlimit.read_bytes()
        kode_anak = (
            "import resource, signal, sys\n"
            "signal.signal(signal.SIGXFSZ, signal.SIG_IGN)\n"
            "resource.setrlimit(resource.RLIMIT_FSIZE, "
            "(4096, 4096))\n"
            f"sys.path.insert(0, {str(HERE)!r})\n"
            "import drift_producer as dp\n"
            "baris, _, _ = dp.buat_baris("
            "[{'case_id': f'R{i}', 'kelas': 'bersih', "
            "'temuan': []} for i in range(200)], 'e1', 'uji')\n"
            "try:\n"
            f"    dp.append_baris({str(log_b4_rlimit)!r}, baris)\n"
            "    print('TIDAK-DITOLAK')\n"
            "except dp.ProducerError as e:\n"
            "    print('DITOLAK-ROLLBACK', e)\n")
        hasil_anak = subprocess.run(
            [sys.executable, "-c", kode_anak],
            capture_output=True, text=True, timeout=60,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        check("B4 tulis gagal di tengah di-rollback atomik",
              "DITOLAK-ROLLBACK" in hasil_anak.stdout
              and log_b4_rlimit.read_bytes() == isi_rlimit)
        # B6 append konkuren: barrier start, batch sama + disjoint
        import re
        skrip = str(Path(__file__).resolve())

        def konkuren(daftar_argv, log):
            go = d / ("go-" + log.name)
            anak = (
                "import os, sys, time\n"
                "from pathlib import Path\n"
                f"go = Path({str(go)!r})\n"
                "t0 = time.time()\n"
                "while not go.exists() and time.time() - t0 < 30:\n"
                "    time.sleep(0.002)\n"
                f"os.execv(sys.executable, [sys.executable, "
                f"{skrip!r}] + sys.argv[1:])\n")
            procs = [subprocess.Popen(
                [sys.executable, "-c", anak] + argv,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True,
                env={**os.environ,
                     "PYTHONDONTWRITEBYTECODE": "1"})
                for argv in daftar_argv]
            go.write_text("go", encoding="utf-8")
            keluaran = [p.communicate(timeout=60) for p in procs]
            return [p.returncode for p in procs], keluaran

        obs_konk = d / "obs-konkuren.jsonl"
        obs_konk.write_text("".join(
            json.dumps({**bersih, "case_id": f"K{i}"}) + "\n"
            for i in range(300)), encoding="utf-8")
        log_konk = d / "konkuren.jsonl"
        argv_sama = ["--input", str(obs_konk), "--epoch", "e1",
                     "--sumber", "uji", "--append", str(log_konk)]
        rcs, keluaran = konkuren([argv_sama] * 6, log_konk)
        baris_konk = [json.loads(x) for x in
                      log_konk.read_text(encoding="utf-8")
                      .splitlines() if x.strip()]
        total_ditulis = sum(
            int(re.search(r": (\d+) ditulis", err).group(1))
            for _, err in keluaran)
        check("B6 6 proses batch sama: tepat 300 baris unik",
              rcs == [0] * 6 and len(baris_konk) == 300
              and len({r["drift_id"] for r in baris_konk}) == 300
              and total_ditulis == 300)
        log_disjoint = d / "konkuren-disjoint.jsonl"
        argv_disjoint = []
        for j in range(4):
            obs_j = d / f"obs-disjoint-{j}.jsonl"
            obs_j.write_text("".join(
                json.dumps({**bersih,
                            "case_id": f"D{j}-{i}"}) + "\n"
                for i in range(100)), encoding="utf-8")
            argv_disjoint.append(
                ["--input", str(obs_j), "--epoch", "e1",
                 "--sumber", "uji", "--append", str(log_disjoint)])
        rcs, _ = konkuren(argv_disjoint, log_disjoint)
        baris_disjoint = [json.loads(x) for x in
                          log_disjoint.read_text(encoding="utf-8")
                          .splitlines() if x.strip()]
        check("B6 4 proses batch disjoint: union 400 unik utuh",
              rcs == [0] * 4 and len(baris_disjoint) == 400
              and len({r["drift_id"] for r in baris_disjoint})
              == 400)
        # --- EGM ronde 3: 2 blocker + 1 major, input pemecah ---
        def _tulis_log_r3(folder, nama, row):
            p_r3 = folder / nama
            p_r3.write_text(json.dumps(row) + "\n",
                            encoding="utf-8")
            return p_r3

        # R3-B1 baris alias monitor lama masuk registry identitas
        b_tertangkap, _, _ = buat_baris(
            [{**blk, "temuan": temuan_blk}], "e1", "uji")
        log_alias = d / "r3-alias.jsonl"
        log_alias.write_text(json.dumps(
            {"kind": "run", "escape": False, "epoch": "e1",
             "case_id": "C1", "sumber": "uji"}) + "\n",
            encoding="utf-8")
        check("R3-B1 alias escape lama identik = duplikat, "
              "tidak ditulis ulang",
              append_baris(log_alias, b_tertangkap) == (0, 1))
        import monitor as _mon_r3
        check("R3-B1 monitor n tetap 1 sesudah append alias sama",
              _mon_r3.drift_report(
                  [json.loads(x) for x in log_alias.read_text(
                      encoding="utf-8").splitlines()])
              ["aliran"]["escape"]["n"] == 1)
        tolak("R3-B1 alias escape lama isi beda ditolak",
              lambda: append_baris(log_alias, be))
        log_alias_fb = d / "r3-alias-fb.jsonl"
        log_alias_fb.write_text(json.dumps(
            {"kind": "run", "false_blocker": False,
             "epoch_promosi": "e1", "case_id": "C2",
             "sumber": "uji"}) + "\n", encoding="utf-8")
        check("R3-B1 alias false_blocker+epoch_promosi identik "
              "= duplikat",
              append_baris(log_alias_fb, b_bersih) == (0, 1))
        tolak("R3-B1 alias false_blocker lintas aliran ditolak",
              lambda: append_baris(
                  log_alias_fb,
                  buat_baris([{**blk, "case_id": "C2",
                               "temuan": []}], "e1", "uji")[0]))
        for nama_r3, ekstra_r3 in (
                ("escape bertentangan drift_kejadian",
                 {"escape": True}),
                ("aliran bertentangan", {"aliran": "false-blocker"}),
                ("epoch_promosi bertentangan",
                 {"epoch_promosi": "e2"}),
                ("class bertentangan", {"class": "bersih"})):
            log_r3 = d / ("r3-" + nama_r3.split()[0] + ".jsonl")
            log_r3.write_text(
                json.dumps(dict(b_tertangkap[0], **ekstra_r3))
                + "\n", encoding="utf-8")
            tolak(f"R3-B1 drift-obs lama {nama_r3} ditolak, "
                  "bukan duplikat",
                  lambda log_r3=log_r3: append_baris(
                      log_r3, b_tertangkap))
        check("R3-B1 drift-obs lama alias konsisten diterima "
              "sebagai duplikat",
              append_baris(
                  _tulis_log_r3(d, "r3-alias-konsisten.jsonl",
                                dict(b_tertangkap[0],
                                     escape=False,
                                     aliran="escape",
                                     epoch_promosi="e1",
                                     **{"class": "blocker"})),
                  b_tertangkap) == (0, 1))
        tolak("R3-B1 alias lama tanpa identitas lengkap ditolak",
              lambda: append_baris(
                  _tulis_log_r3(d, "r3-alias-tanpa-id.jsonl",
                                {"kind": "run", "escape": False,
                                 "epoch": "e1"}),
                  b_tertangkap))
        tolak("R3-B1 alias lama escape non-bool ditolak",
              lambda: append_baris(
                  _tulis_log_r3(d, "r3-alias-nonbool.jsonl",
                                {"kind": "run", "escape": 0,
                                 "epoch": "e1", "case_id": "C1",
                                 "sumber": "uji"}),
                  b_tertangkap))
        tolak("R3-B1 alias lama escape+false_blocker ditolak",
              lambda: append_baris(
                  _tulis_log_r3(d, "r3-alias-dua.jsonl",
                                {"kind": "run", "escape": False,
                                 "false_blocker": False,
                                 "epoch": "e1", "case_id": "C1",
                                 "sumber": "uji"}),
                  b_tertangkap))
        log_promosi = _tulis_log_r3(
            d, "r3-promosi-saja.jsonl",
            {"kind": "run", "epoch_promosi": "e1",
             "case_id": "C1", "sumber": "uji"})
        tolak("R3-B1 epoch_promosi saja identitas sama ditolak "
              "(isi tidak lengkap)",
              lambda: append_baris(log_promosi, b_tertangkap))
        check("R3-B1 epoch_promosi saja identitas beda diterima",
              append_baris(log_promosi, b_bersih) == (1, 0))
        tolak("R3-B1 aliran saja identitas sama ditolak "
              "(kejadian tak diketahui)",
              lambda: append_baris(
                  _tulis_log_r3(d, "r3-aliran-saja.jsonl",
                                {"kind": "run", "aliran": "escape",
                                 "epoch": "e1", "case_id": "C1",
                                 "sumber": "uji"}),
                  b_tertangkap))
        log_reset = d / "r3-reset.jsonl"
        log_reset.write_text(json.dumps(
            {"kind": "drift-reset", "drift_aliran": "escape",
             "oleh": "EGM", "alasan": "adjudikasi selesai"}) + "\n",
            encoding="utf-8")
        check("R3-B1 drift-reset sah lama tidak menghalangi append",
              append_baris(log_reset, b_tertangkap) == (1, 0))
        tolak("R3-B1 drift-reset rusak lama ditolak",
              lambda: append_baris(
                  _tulis_log_r3(d, "r3-reset-rusak.jsonl",
                                {"kind": "drift-reset",
                                 "drift_aliran": "escape"}),
                  b_tertangkap))
        # R3-B2 verdict eksplisit tidak menyembunyikan kejadian
        check("R3-B2 bersih abstain+PEMBLOKIR terhitung kejadian",
              klasifikasi(
                  {"case_id": "C2", "kelas": "bersih",
                   "verdict": "TIDAK DAPAT DIPUTUSKAN",
                   "temuan": [{"kriteria": "K-A",
                               "severity": "PEMBLOKIR"}]})
              == ("false-blocker", True))
        tolak("R3-B2 bersih VALID+konflik TDP ditolak",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "bersih",
                   "verdict": "VALID",
                   "konflik": [{"putusan":
                                "TIDAK_DAPAT_DIPUTUSKAN"}],
                   "temuan": []}))
        tolak("R3-B2 bersih TIDAK VALID+konflik TDP ditolak",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "bersih",
                   "verdict": "TIDAK VALID",
                   "konflik": [{"putusan":
                                "TIDAK_DAPAT_DIPUTUSKAN"}],
                   "temuan": []}))
        tolak("R3-B2 escape VALID+konflik TDP ditolak",
              lambda: klasifikasi(
                  {**blk, "verdict": "VALID", "temuan": [],
                   "konflik": [{"putusan":
                                "TIDAK_DAPAT_DIPUTUSKAN"}]}))
        tolak("R3-B2 kelas konflik VALID+konflik TDP ditolak",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "verdict": "VALID",
                   "konflik": [{"putusan":
                                "TIDAK_DAPAT_DIPUTUSKAN"}],
                   "temuan": []}))
        check("R3-B2 escape abstain+tertangkap terhitung escape",
              klasifikasi(
                  {**blk, "temuan": temuan_blk,
                   "verdict": "TIDAK DAPAT DIPUTUSKAN"})
              == ("escape", True))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "verdict": "TIDAK DAPAT DIPUTUSKAN",
              "temuan": [{"kriteria": "K-A",
                          "severity": "PEMBLOKIR"}],
              "konflik": []}])
        obs_r3, _ = baca_batch(mpath, rpath, [d])
        check("R3-B2 batch abstain+PEMBLOKIR terhitung kejadian",
              klasifikasi(obs_r3[0]) == ("false-blocker", True))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "verdict": "VALID", "temuan": [],
              "konflik": [{"putusan":
                           "TIDAK_DAPAT_DIPUTUSKAN"}]}])
        tolak("R3-B2 batch VALID+konflik TDP ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        # R3-major field label dikenal tidak diabaikan
        tolak("R3-major epoch_promosi bertentangan epoch ditolak",
              lambda: buat_baris(
                  [{**bersih, "epoch": "e1",
                    "epoch_promosi": "e2"}], None, "uji"))
        check("R3-major epoch_promosi saja jadi epoch baris",
              buat_baris([{**bersih, "epoch_promosi": "e-promosi"}],
                         None, "uji")[0][0]["epoch"] == "e-promosi")
        tolak("R3-major escape bertentangan hasil ditolak",
              lambda: klasifikasi({**bersih, "escape": True}))
        check("R3-major false_blocker konsisten diterima",
              klasifikasi({**bersih, "false_blocker": False})
              == ("false-blocker", False))
        tolak("R3-major false_blocker bertentangan ditolak",
              lambda: klasifikasi({**bersih,
                                   "false_blocker": True}))
        baris_gp, lewat_gp, id_gp = buat_baris(
            [{**bersih, "gagal_pipe": True}], "e1", "uji")
        check("R3-major gagal_pipe generik dilewati+dihitung, "
              "bukan bersih",
              baris_gp == [] and sum(lewat_gp.values()) == 1
              and len(id_gp) == 1)
        tolak("R3-major gagal_pipe non-bool ditolak",
              lambda: klasifikasi({**bersih,
                                   "gagal_pipe": "ya"}))
        tolak("R3-major gagal_pipe+alias terhitung ditolak",
              lambda: klasifikasi(
                  {**bersih, "gagal_pipe": True,
                   "false_blocker": False}))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "blocker"}],
            [{"n": 1, "expect_verdict": "VALID",
              "temuan": temuan_blk, "konflik": []}])
        tolak("R3-major expect_verdict ringkasan vs YAML ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "blocker"}],
            [{"n": 1, "expect_verdict": "TIDAK VALID",
              "temuan": temuan_blk, "konflik": []}])
        check("R3-major expect_verdict ringkasan konsisten "
              "diterima",
              klasifikasi(baca_batch(mpath, rpath, [d])[0][0])
              == ("escape", False))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih",
              "epoch": "e1"}],
            [{"n": 1, "epoch_promosi": "e2", "temuan": [],
              "konflik": []}])
        tolak("R3-major epoch_promosi ringkasan bertentangan "
              "ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "escape": True, "temuan": [],
              "konflik": []}])
        tolak("R3-major escape ringkasan bertentangan ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih",
              "verdict": "TIDAK VALID"}],
            [{"n": 1, "verdict": "VALID", "temuan": [],
              "konflik": []}])
        tolak("R3-major verdict manifest vs ringkasan ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih",
              "temuan": [{"kriteria": "K-A",
                          "severity": "PEMBLOKIR"}]}],
            [{"n": 1, "temuan": [], "konflik": []}])
        tolak("R3-major temuan manifest vs ringkasan ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih",
              "temuan": [], "konflik": []}],
            [{"n": 1, "temuan": [], "konflik": []}])
        check("R3-major temuan manifest sama diterima",
              klasifikasi(baca_batch(mpath, rpath, [d])[0][0])
              == ("false-blocker", False))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih",
              "epoch_promosi": "e2", "epoch": "e1"}],
            [{"n": 1, "temuan": [], "konflik": []}])
        tolak("R3-major epoch_promosi manifest bertentangan "
              "ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "gagal_pipe": True,
              "false_blocker": False}])
        tolak("R3-major gagal_pipe+alias ringkasan ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        # R3-minor append lewat-saja tidak menciptakan berkas
        log_lewat_saja = d / "r3-lewat-saja.jsonl"
        check("R3-minor append lewat-saja berkas belum ada "
              "tidak menciptakan berkas kosong",
              append_baris(log_lewat_saja, [],
                           identitas_lewat=id_gp) == (0, 0)
              and not log_lewat_saja.exists())
        # --- EGM ronde 4: 2 blocker + 2 major, input pemecah ---
        # R4-B1 konflik dapat-diputuskan dinilai sesuai expect
        konf102 = {"case_id": "CAL-102", "kelas": "konflik",
                   "dapat_diputuskan": True,
                   "expect_verdict": "TIDAK VALID",
                   "blockers": [{"kriteria": "K-DATA-02",
                                 "locus": "f.csv"}],
                   "patch_file": "f.csv"}
        check("R4-B1 CAL-102 verdict VALID temuan kosong = "
              "escape kejadian, bukan skip",
              klasifikasi({**konf102, "verdict": "VALID",
                           "temuan": []}) == ("escape", True))
        check("R4-B1 CAL-101 verdict TIDAK VALID+PEMBLOKIR = "
              "false-blocker kejadian, bukan skip",
              klasifikasi(
                  {"case_id": "CAL-101", "kelas": "konflik",
                   "dapat_diputuskan": True,
                   "expect_verdict": "VALID",
                   "verdict": "TIDAK VALID",
                   "temuan": [{"kriteria": "K-A",
                               "severity": "PEMBLOKIR"}]})
              == ("false-blocker", True))
        check("R4-B1 dapat TIDAK VALID tertangkap = escape bersih",
              klasifikasi({**konf102, "verdict": "TIDAK VALID",
                           "temuan": [
                               {"kriteria": "K-DATA-02",
                                "severity": "PEMBLOKIR",
                                "bukti": ["EV-01"]}]})
              == ("escape", False))
        check("R4-B1 dapat VALID bersih = false-blocker bersih",
              klasifikasi(
                  {"case_id": "CAL-101", "kelas": "konflik",
                   "dapat_diputuskan": True,
                   "expect_verdict": "VALID", "verdict": "VALID",
                   "temuan": [],
                   "konflik": [{"putusan": "SUMBER_A"}]})
              == ("false-blocker", False))
        check("R4-B1 dapat VALID abstain tanpa PEMBLOKIR "
              "dilewati seperti bersih",
              klasifikasi(
                  {"case_id": "CAL-101", "kelas": "konflik",
                   "dapat_diputuskan": True,
                   "expect_verdict": "VALID",
                   "verdict": "TIDAK DAPAT DIPUTUSKAN",
                   "temuan": []})[0] is None)
        check("R4-B1 dapat TIDAK VALID abstain = escape kejadian",
              klasifikasi({**konf102,
                           "verdict": "TIDAK DAPAT DIPUTUSKAN",
                           "temuan": []}) == ("escape", True))
        check("R4-B1 konflik tak-dapat expect TDP tetap skip",
              klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "dapat_diputuskan": False,
                   "expect_verdict": "TIDAK DAPAT DIPUTUSKAN",
                   "temuan": []})[0] is None)
        tolak("R4-B1 konflik tanpa dapat expect VALID ditolak",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "expect_verdict": "VALID", "temuan": []}))
        tolak("R4-B1 konflik dapat false expect TIDAK VALID "
              "ditolak",
              lambda: klasifikasi(
                  {**konf102, "dapat_diputuskan": False,
                   "temuan": []}))
        tolak("R4-B1 konflik dapat true expect TDP ditolak",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "dapat_diputuskan": True,
                   "expect_verdict": "TIDAK DAPAT DIPUTUSKAN",
                   "temuan": []}))
        tolak("R4-B1 konflik dapat true expect hilang ditolak",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "dapat_diputuskan": True, "temuan": []}))
        tolak("R4-B1 konflik dapat true VALID+blockers ditolak",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "dapat_diputuskan": True,
                   "expect_verdict": "VALID",
                   "blockers": [{"kriteria": "K-A",
                                 "locus": "f.py"}],
                   "temuan": []}))
        tolak("R4-B1 konflik dapat true TIDAK VALID blockers "
              "kosong ditolak",
              lambda: klasifikasi(
                  {**konf102, "blockers": [], "temuan": []}))
        tolak("R4-B1 konflik tak-dapat blockers tak-kosong "
              "ditolak",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "blockers": [{"kriteria": "K-A",
                                 "locus": "f.py"}],
                   "temuan": []}))
        tolak("R4-B1 dapat true kelas bersih ditolak",
              lambda: klasifikasi(
                  {**bersih, "dapat_diputuskan": True}))
        b_dapat, lewat_dapat, _ = buat_baris(
            [{**konf102, "verdict": "VALID", "temuan": []}],
            "e1", "uji")
        log_dapat = d / "r4-dapat.jsonl"
        check("R4-B1 baris konflik dapat terhitung kelas konflik "
              "+ append idempoten",
              len(b_dapat) == 1 and not lewat_dapat
              and b_dapat[0]["kelas"] == "konflik"
              and b_dapat[0]["drift_aliran"] == "escape"
              and append_baris(log_dapat, b_dapat) == (1, 0)
              and append_baris(log_dapat, b_dapat) == (0, 1))
        (d / "CAL-101.yaml").write_text(
            "case_id: CAL-101\nclass: konflik\n"
            "dapat_diputuskan: true\npatch:\n  file: f.csv\n"
            "  locus: f.csv\nexpect:\n  verdict: VALID\n",
            encoding="utf-8")
        (d / "CAL-102.yaml").write_text(
            "case_id: CAL-102\nclass: konflik\n"
            "dapat_diputuskan: true\npatch:\n  file: f.csv\n"
            "  locus: f.csv\nexpect:\n"
            "  verdict: TIDAK VALID\n  blockers:\n"
            "    - kriteria: K-DATA-02\n      locus: f.csv\n",
            encoding="utf-8")
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-102", "class": "konflik"}],
            [{"n": 1, "verdict": "VALID", "temuan": [],
              "konflik": []}])
        check("R4-B1 batch CAL-102 YAML verdict VALID = escape "
              "kejadian",
              klasifikasi(baca_batch(mpath, rpath, [d])[0][0])
              == ("escape", True))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-101", "class": "konflik"}],
            [{"n": 1, "verdict": "TIDAK VALID",
              "temuan": [{"kriteria": "K-A",
                          "severity": "PEMBLOKIR"}],
              "konflik": []}])
        check("R4-B1 batch CAL-101 YAML TIDAK VALID+PEMBLOKIR "
              "= false-blocker kejadian",
              klasifikasi(baca_batch(mpath, rpath, [d])[0][0])
              == ("false-blocker", True))
        # R4-B2 alias lama label parsial tanpa kelas ditolak
        for nama_r4, row_r4, baru_r4 in (
                ("fb false VALID+PEMBLOKIR tanpa kelas",
                 {"kind": "run", "false_blocker": False,
                  "verdict": "VALID",
                  "temuan": [{"kriteria": "K-A",
                              "severity": "PEMBLOKIR"}],
                  "epoch": "e1", "case_id": "C2",
                  "sumber": "uji"}, b_bersih),
                ("escape false TIDAK VALID temuan kosong tanpa "
                 "kelas/expect",
                 {"kind": "run", "escape": False,
                  "verdict": "TIDAK VALID", "temuan": [],
                  "epoch": "e1", "case_id": "C1",
                  "sumber": "uji"}, b_tertangkap),
                ("fb true VALID+konflik TDP",
                 {"kind": "run", "false_blocker": True,
                  "verdict": "VALID",
                  "konflik": [{"putusan":
                               "TIDAK_DAPAT_DIPUTUSKAN"}],
                  "epoch": "e1", "case_id": "C2",
                  "sumber": "uji"},
                 buat_baris([{**bersih, "temuan": [
                     {"kriteria": "K-A",
                      "severity": "PEMBLOKIR"}]}], "e1", "uji")[0]),
                ("alias false+konflik TDP tanpa verdict",
                 {"kind": "run", "false_blocker": False,
                  "konflik": [{"putusan":
                               "TIDAK_DAPAT_DIPUTUSKAN"}],
                  "epoch": "e1", "case_id": "C2",
                  "sumber": "uji"}, b_bersih),
                ("expect saja parsial tanpa kelas/temuan",
                 {"kind": "run", "escape": False,
                  "expect_verdict": "TIDAK VALID",
                  "epoch": "e1", "case_id": "C1",
                  "sumber": "uji"}, b_tertangkap)):
            tolak(f"R4-B2 alias {nama_r4} ditolak adjudikasi",
                  lambda row_r4=row_r4, baru_r4=baru_r4,
                  nama_r4=nama_r4: append_baris(
                      _tulis_log_r3(
                          d, "r4-" + nama_r4.split()[0]
                          + nama_r4.split()[1] + ".jsonl", row_r4),
                      baru_r4))
        check("R4-B2 alias label lengkap konsisten = duplikat",
              append_baris(
                  _tulis_log_r3(
                      d, "r4-alias-lengkap.jsonl",
                      {"kind": "run", "false_blocker": False,
                       "kelas": "bersih", "verdict": "VALID",
                       "temuan": [], "epoch": "e1",
                       "case_id": "C2", "sumber": "uji"}),
                  b_bersih) == (0, 1))
        tolak("R4-B2 alias label lengkap bertentangan ditolak",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r4-alias-bertentangan.jsonl",
                      {"kind": "run", "false_blocker": False,
                       "kelas": "bersih", "verdict": "VALID",
                       "temuan": [{"kriteria": "K-A",
                                   "severity": "PEMBLOKIR"}],
                       "epoch": "e1", "case_id": "C2",
                       "sumber": "uji"}),
                  b_bersih))
        b_dapat_bersih, _, _ = buat_baris(
            [{**konf102, "verdict": "TIDAK VALID",
              "temuan": [{"kriteria": "K-DATA-02",
                          "severity": "PEMBLOKIR",
                          "bukti": ["EV-01"]}]}],
            "e1", "uji")
        check("R4-B2 alias konflik dapat label lengkap = "
              "duplikat",
              append_baris(
                  _tulis_log_r3(
                      d, "r4-alias-dapat.jsonl",
                      {"kind": "run", "escape": False,
                       "kelas": "konflik",
                       "dapat_diputuskan": True,
                       "expect_verdict": "TIDAK VALID",
                       "blockers": [{"kriteria": "K-DATA-02",
                                     "locus": "f.csv"}],
                       "patch_file": "f.csv",
                       "verdict": "TIDAK VALID",
                       "temuan": [{"kriteria": "K-DATA-02",
                                   "severity": "PEMBLOKIR",
                                   "bukti": ["EV-01"]}],
                       "epoch": "e1", "case_id": "CAL-102",
                       "sumber": "uji"}),
                  b_dapat_bersih) == (0, 1))
        tolak("R4-B2 alias konflik tanpa label dapat ditolak",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r4-alias-konflik.jsonl",
                      {"kind": "run", "escape": False,
                       "kelas": "konflik", "epoch": "e1",
                       "case_id": "CAL-102", "sumber": "uji"}),
                  b_dapat_bersih))
        # R4-M1 putusan konflik enum kanonis persis
        check("R4-M1 putusan SUMBER_A diterima bersih",
              klasifikasi({**bersih, "konflik": [
                  {"putusan": "SUMBER_A"}]})
              == ("false-blocker", False))
        check("R4-M1 putusan BUKAN_KONFLIK diterima bersih",
              klasifikasi({**bersih, "konflik": [
                  {"putusan": "BUKAN_KONFLIK"}]})
              == ("false-blocker", False))
        check("R4-M1 putusan TDP persis = abstain dilewati",
              klasifikasi({**bersih, "konflik": [
                  {"putusan": "TIDAK_DAPAT_DIPUTUSKAN"}]})[0]
              is None)
        tolak("R4-M1 putusan substring TDP ditolak, bukan abstain",
              lambda: klasifikasi({**bersih, "konflik": [
                  {"putusan": "BUKAN_TIDAK_DAPAT_DIPUTUSKAN"}]}))
        tolak("R4-M1 entri konflik tanpa putusan ditolak",
              lambda: klasifikasi({**bersih, "konflik": [
                  {"conf_id": "CONF-1"}]}))
        tolak("R4-M1 TDP di kunci lain ditolak, bukan bersih",
              lambda: klasifikasi({**bersih, "konflik": [
                  {"putusan": "SUMBER_A",
                   "status": "TIDAK_DAPAT_DIPUTUSKAN"}]}))
        tolak("R4-M1 entri konflik string ditolak",
              lambda: klasifikasi({**bersih, "konflik": [
                  "TIDAK_DAPAT_DIPUTUSKAN"]}))
        tolak("R4-M1 putusan huruf kecil ditolak",
              lambda: klasifikasi({**bersih, "konflik": [
                  {"putusan": "tidak_dapat_diputuskan"}]}))
        # R4-M2 field label dikenal sisa (generik)
        tolak("R4-M2 expect.dokumen bentuk sampah ditolak",
              lambda: klasifikasi(
                  {**bersih, "expect": {"verdict": "VALID",
                                        "dokumen": "sampah"}}))
        check("R4-M2 expect.dokumen kelas dokumen konsisten "
              "diterima",
              klasifikasi(
                  {"case_id": "C7", "kelas": "dokumen",
                   "temuan": [{"kriteria": "K-DOC-01",
                               "severity": "DOKUMEN"}],
                   "expect": {"verdict": "VALID",
                              "dokumen": [
                                  {"kriteria": "K-DOC-01",
                                   "locus": "README.md"}]}})
              == ("false-blocker", False))
        tolak("R4-M2 expect.dokumen kelas bersih ditolak",
              lambda: klasifikasi(
                  {**bersih, "expect": {
                      "verdict": "VALID",
                      "dokumen": [{"kriteria": "K-DOC-01",
                                   "locus": "README.md"}]}}))
        tolak("R4-M2 expect.escape bertentangan ditolak",
              lambda: klasifikasi(
                  {**bersih, "expect": {"verdict": "VALID",
                                        "escape": True}}))
        check("R4-M2 expect.escape konsisten diterima",
              klasifikasi({**blk, "temuan": [],
                           "expect": {"verdict": "TIDAK VALID",
                                      "escape": True}})
              == ("escape", True))
        tolak("R4-M2 expect.escape non-bool ditolak",
              lambda: klasifikasi(
                  {**bersih, "expect": {"verdict": "VALID",
                                        "escape": 0}}))
        tolak("R4-M2 patch.locus vs patch_file ditolak",
              lambda: klasifikasi(
                  {**blk, "temuan": [],
                   "patch": {"file": "f.py", "locus": "lain.py"}}))
        check("R4-M2 patch.locus saja konsisten diterima",
              klasifikasi(
                  {k: v for k, v in blk.items()
                   if k != "patch_file"}
                  | {"temuan": temuan_blk,
                     "patch": {"locus": "f.py"}})
              == ("escape", False))
        for nama_r4, obs_r4 in (
                ("bersih", bersih),
                ("konflik", {"case_id": "C3", "kelas": "konflik",
                             "temuan": []}),
                ("escape", {**blk, "temuan": []})):
            tolak(f"R4-M2 dapat non-bool kelas {nama_r4} ditolak",
                  lambda obs_r4=obs_r4: klasifikasi(
                      {**obs_r4, "dapat_diputuskan": "ya"}))
        # R4-M2 batch: top-level manifest + gabung ketat
        def tulis_batch_top(ekstra_top, manifest, ring_rows):
            (d / "manifest.json").write_text(json.dumps(
                {"manifest": manifest, **ekstra_top}),
                encoding="utf-8")
            (d / "ringkasan.jsonl").write_text(
                "".join(json.dumps(r) + "\n" for r in ring_rows),
                encoding="utf-8")
            return d / "manifest.json", d / "ringkasan.jsonl"

        man_bersih = [{"n": 1, "case_id": "CAL-002",
                       "class": "bersih"}]
        ring_bersih = [{"n": 1, "temuan": [], "konflik": []}]
        for nama_r4, ekstra_r4 in (
                ("escape", {"escape": True}),
                ("expect_verdict",
                 {"expect_verdict": "TIDAK VALID"}),
                ("aliran", {"aliran": "escape"}),
                ("gagal_pipe non-bool", {"gagal_pipe": 0})):
            mpath, rpath = tulis_batch_top(
                ekstra_r4, man_bersih, ring_bersih)
            tolak(f"R4-M2 top-level manifest {nama_r4} "
                  "bertentangan ditolak",
                  lambda mpath=mpath, rpath=rpath: baca_batch(
                      mpath, rpath, [d]))
        mpath, rpath = tulis_batch_top(
            {"gagal_pipe": True}, man_bersih,
            [{"n": 1}])
        obs_top, gagal_top = baca_batch(mpath, rpath, [d])
        check("R4-M2 top-level gagal_pipe true = semua dilewati",
              obs_top == [] and len(gagal_top) == 1)
        mpath, rpath = tulis_batch_top(
            {"aliran": "false-blocker",
             "expect_verdict": "VALID",
             "false_blocker": False},
            man_bersih, ring_bersih)
        check("R4-M2 top-level manifest konsisten diterima",
              klasifikasi(baca_batch(mpath, rpath, [d])[0][0])
              == ("false-blocker", False))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih",
              "false_blocker": False}],
            [{"n": 1, "false_blocker": 0, "temuan": [],
              "konflik": []}])
        tolak("R4-M2 gabung false_blocker bool vs int 0 ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih",
              "gagal_pipe": False}],
            [{"n": 1, "gagal_pipe": 0, "temuan": [],
              "konflik": []}])
        tolak("R4-M2 gabung gagal_pipe bool vs int 0 ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih",
              "drift_kejadian": False}],
            [{"n": 1, "drift_kejadian": 0, "temuan": [],
              "konflik": []}])
        tolak("R4-M2 gabung drift_kejadian bool vs int 0 "
              "ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            man_bersih,
            [{"n": 1, "dapat_diputuskan": "ya", "temuan": [],
              "konflik": []}])
        tolak("R4-M2 dapat non-bool ringkasan ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih",
              "dapat_diputuskan": 1}],
            ring_bersih)
        tolak("R4-M2 dapat int 1 manifest ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        (d / "CAL-103.yaml").write_text(
            "case_id: CAL-103\nclass: konflik\n"
            "dapat_diputuskan: ya\npatch:\n  file: f.csv\n"
            "  locus: f.csv\nexpect:\n"
            "  verdict: TIDAK DAPAT DIPUTUSKAN\n",
            encoding="utf-8")
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-103", "class": "konflik"}],
            ring_bersih)
        tolak("R4-M2 dapat non-bool YAML ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            man_bersih,
            [{"n": 1, "patch_file": "lain.py", "temuan": [],
              "konflik": []}])
        tolak("R4-M2 patch_file ringkasan vs patch.locus YAML "
              "ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        # --- EGM ronde 5: sapuan registry label (matriks) ---
        # Nilai jahat per label registry: bertentangan dengan
        # kasus bersih dasar / tidak sah di posisi mana pun.
        # Matriks menyapu posisi x LABEL_DIKENAL secara mekanis;
        # label registry baru tanpa nilai jahat menggagalkan
        # cek cakupan di bawah.
        jahat_r5 = {
            "verdict": "ANEH",
            "temuan": [{"kriteria": "K-A", "severity": "KRITIS"}],
            "konflik": [{"putusan": "ANEH"}],
            "blockers": [{"kriteria": "K-A", "locus": "f.py"}],
            "expect": {"verdict": "TIDAK VALID"},
            "expect_verdict": "TIDAK VALID",
            "dokumen": [{"kriteria": "K-DOC-01",
                         "locus": "README.md"}],
            "patch_file": "",
            "patch_locus": "lain.py",
            "patch": {"file": "lain.py"},
            "drift_aliran": "escape",
            "drift_kejadian": True,
            "drift_id": "sampah",
            "aliran": "escape",
            "escape": True,
            "false_blocker": True,
            "gagal_pipe": "ya",
            "dapat_diputuskan": True,
            "kelas": "blocker",
            "class": "blocker",
            "kind": "run",
            "epoch": "(tanpa epoch)",
            "epoch_promosi": "e2",
            "sumber": "lain",
            "case_id": "LAIN",
            "n": 99,
            "ts": 123,
        }
        check("R5 registry LABEL_DIKENAL tersapu penuh matriks",
              set(jahat_r5) == set(LABEL_DIKENAL)
              and len(LABEL_DIKENAL) == 27)
        dasar_r5 = {"case_id": "C2", "kelas": "bersih",
                    "temuan": [], "verdict": "VALID",
                    "expect_verdict": "VALID", "blockers": [],
                    "dokumen": [], "patch_file": "f.py",
                    "epoch": "e1", "sumber": "uji", "n": 1,
                    "ts": "2026-01-01T00:00:00+00:00"}
        jahat_top_r5 = {**jahat_r5, "case_id": "", "n": "satu"}
        for label_r5 in LABEL_DIKENAL:
            tolak(f"R5 matriks generik-top {label_r5} ditolak",
                  lambda label_r5=label_r5: buat_baris(
                      [{**dasar_r5,
                        label_r5: jahat_top_r5[label_r5]}],
                      "e1", "uji"))
            tolak(f"R5 matriks generik-expect {label_r5} ditolak",
                  lambda label_r5=label_r5: buat_baris(
                      [{**dasar_r5,
                        "expect": {label_r5: jahat_r5[label_r5]}}],
                      "e1", "uji"))
            tolak(f"R5 matriks generik-patch {label_r5} ditolak",
                  lambda label_r5=label_r5: buat_baris(
                      [{**dasar_r5,
                        "patch": {label_r5: jahat_r5[label_r5]}}],
                      "e1", "uji"))
        check("R5 expect semua label konsisten diterima tergabung",
              len(buat_baris(
                  [{**dasar_r5, "expect": {
                      "verdict": "VALID", "blockers": [],
                      "dokumen": [], "aliran": "false-blocker",
                      "drift_kejadian": False,
                      "false_blocker": False,
                      "gagal_pipe": False,
                      "dapat_diputuskan": False,
                      "kelas": "bersih", "kind": "drift-obs",
                      "epoch": "e1", "sumber": "uji",
                      "case_id": "C2", "n": 1,
                      "patch_file": "f.py"}}], "e1", "uji")[0]) == 1)
        # Matriks batch: top-level manifest / entri manifest /
        # ringkasan / YAML kasus, kasus bersih CAL-002 yang sama.
        jahat_batch_r5 = {**jahat_r5,
                          "epoch_promosi": "(tanpa epoch)"}

        def batch_r5():
            obs_r5, gp_r5 = baca_batch(mpath, rpath, [d])
            return buat_baris(obs_r5, "e1", "uji",
                              identitas_lewat_awal=gp_r5)

        for label_r5 in LABEL_DIKENAL:
            mpath, rpath = tulis_batch_top(
                {label_r5: jahat_batch_r5[label_r5]},
                man_bersih, ring_bersih)
            tolak(f"R5 matriks batch-top {label_r5} ditolak",
                  batch_r5)
            mpath, rpath = tulis_batch(
                [{**man_bersih[0],
                  label_r5: jahat_batch_r5[label_r5]}],
                ring_bersih)
            tolak(f"R5 matriks batch-manifest {label_r5} ditolak",
                  batch_r5)
            mpath, rpath = tulis_batch(
                man_bersih,
                [{**ring_bersih[0],
                  label_r5: jahat_batch_r5[label_r5]}])
            tolak(f"R5 matriks batch-ringkasan {label_r5} ditolak",
                  batch_r5)
        yaml_dasar_r5 = ("case_id: CAL-002\nclass: bersih\n"
                         "patch:\n  file: f.py\n  locus: f.py\n"
                         "expect:\n  verdict: VALID\n")
        yaml_jahat_r5 = {
            "verdict": "verdict: ANEH\n",
            "temuan": "temuan:\n  - kriteria: K-A\n"
                      "    severity: KRITIS\n",
            "konflik": "konflik:\n  - putusan: ANEH\n",
            "blockers": "blockers:\n  - kriteria: K-A\n"
                        "    locus: f.py\n",
            "expect_verdict": "expect_verdict: TIDAK VALID\n",
            "dokumen": "dokumen:\n  - kriteria: K-DOC-01\n"
                       "    locus: README.md\n",
            "patch_file": 'patch_file: ""\n',
            "patch_locus": "patch_locus: lain.py\n",
            "drift_aliran": "drift_aliran: escape\n",
            "drift_kejadian": "drift_kejadian: true\n",
            "drift_id": "drift_id: sampah\n",
            "aliran": "aliran: escape\n",
            "escape": "escape: true\n",
            "false_blocker": "false_blocker: true\n",
            "gagal_pipe": "gagal_pipe: ya\n",
            "dapat_diputuskan": "dapat_diputuskan: true\n",
            "kelas": "kelas: blocker\n",
            "kind": "kind: run\n",
            "epoch": 'epoch: "(tanpa epoch)"\n',
            "epoch_promosi": 'epoch_promosi: "(tanpa epoch)"\n',
            "sumber": "sumber: lain\n",
            "n": "n: 99\n",
            "ts": "ts: 123\n",
        }
        for label_r5 in LABEL_DIKENAL:
            if label_r5 == "case_id":
                isi_yaml_r5 = yaml_dasar_r5.replace(
                    "case_id: CAL-002", "case_id: LAIN")
            elif label_r5 == "class":
                isi_yaml_r5 = yaml_dasar_r5.replace(
                    "class: bersih", "class: blocker")
            elif label_r5 == "patch":
                isi_yaml_r5 = yaml_dasar_r5.replace(
                    "file: f.py", "file: lain.py")
            elif label_r5 == "expect":
                isi_yaml_r5 = yaml_dasar_r5.replace(
                    "verdict: VALID", "verdict: TIDAK VALID")
            else:
                isi_yaml_r5 = yaml_dasar_r5 + yaml_jahat_r5[label_r5]
            (d / "CAL-002.yaml").write_text(isi_yaml_r5,
                                           encoding="utf-8")
            mpath, rpath = tulis_batch(man_bersih, ring_bersih)
            tolak(f"R5 matriks batch-YAML {label_r5} ditolak",
                  batch_r5)
        (d / "CAL-002.yaml").write_text(yaml_dasar_r5,
                                       encoding="utf-8")
        # Matriks baris lama append: drift-obs / alias / reset /
        # identitas lewat.
        jahat_lama_r5 = {**jahat_r5, "case_id": "", "sumber": "",
                         "n": "satu", "drift_id": 123}
        for label_r5 in LABEL_DIKENAL:
            tolak(f"R5 matriks drift-lama {label_r5} ditolak",
                  lambda label_r5=label_r5: append_baris(
                      _tulis_log_r3(
                          d, f"r5-drift-{label_r5}.jsonl",
                          {**b_bersih[0],
                           label_r5: jahat_lama_r5[label_r5]}),
                      b_bersih))
            jahat_alias_r5 = {**jahat_lama_r5,
                              "kind": "drift-obs"}
            tolak(f"R5 matriks alias-lama {label_r5} ditolak",
                  lambda label_r5=label_r5: append_baris(
                      _tulis_log_r3(
                          d, f"r5-alias-{label_r5}.jsonl",
                          {"kind": "run",
                           "aliran": "false-blocker",
                           "kelas": "bersih", "verdict": "VALID",
                           "temuan": [], "patch_file": "f.py",
                           "epoch": "e1",
                           "case_id": "C2", "sumber": "uji",
                           label_r5: jahat_alias_r5[label_r5]}),
                      b_bersih))
            jahat_reset_r5 = {**jahat_r5,
                              "kind": "drift-obs",
                              "drift_aliran": "sampah",
                              "aliran": "false-blocker",
                              "epoch_promosi": "(tanpa epoch)"}
            tolak(f"R5 matriks reset-lama {label_r5} ditolak",
                  lambda label_r5=label_r5: append_baris(
                      _tulis_log_r3(
                          d, f"r5-reset-{label_r5}.jsonl",
                          {"kind": "drift-reset",
                           "drift_aliran": "escape",
                           "oleh": "EGM", "alasan": "uji",
                           label_r5: jahat_reset_r5[label_r5]}),
                      b_bersih))
            jahat_lewat_r5 = {**jahat_r5, "case_id": "",
                              "sumber": "", "kelas": "aneh"}
            tolak(f"R5 matriks lewat-append {label_r5} ditolak",
                  lambda label_r5=label_r5: append_baris(
                      d / f"r5-lewat-{label_r5}.jsonl", [],
                      identitas_lewat=[
                          {"sumber": "uji", "epoch": "e1",
                           "case_id": "C9", "kelas": "konflik",
                           "alasan": "uji",
                           label_r5: jahat_lewat_r5[label_r5]}]))
        # Matriks entri bersarang: temuan / blockers / konflik.
        for label_r5 in LABEL_DIKENAL:
            tolak(f"R5 matriks entri-temuan {label_r5} ditolak",
                  lambda label_r5=label_r5: klasifikasi(
                      {**bersih, "temuan": [
                          {"kriteria": "K-A", "severity": "MINOR",
                           label_r5: jahat_r5[label_r5]}]}))
            tolak(f"R5 matriks entri-blockers {label_r5} ditolak",
                  lambda label_r5=label_r5: klasifikasi(
                      {**blk, "temuan": temuan_blk, "blockers": [
                          {"kriteria": "K-A", "locus": "f.py",
                           label_r5: jahat_r5[label_r5]}]}))
            tolak(f"R5 matriks entri-konflik {label_r5} ditolak",
                  lambda label_r5=label_r5: klasifikasi(
                      {**bersih, "konflik": [
                          {"putusan": "SUMBER_A",
                           label_r5: jahat_r5[label_r5]}]}))
        # Input wajib ronde 5, eksplisit di luar matriks.
        mpath, rpath = tulis_batch_top(
            {"verdict": "TIDAK VALID",
             "temuan": [{"kriteria": "K-A",
                         "severity": "PEMBLOKIR"}],
             "drift_kejadian": True},
            man_bersih,
            [{"n": 1, "temuan": [{"kriteria": "K-A",
                                  "severity": "PEMBLOKIR"}],
              "konflik": []}])
        baris_top_r5, _, _ = batch_r5()
        check("R5 top verdict+temuan+drift_kejadian kasus bersih "
              "terhitung kejadian, bukan bersih diam-diam",
              baris_top_r5[0]["drift_aliran"] == "false-blocker"
              and baris_top_r5[0]["drift_kejadian"] is True)
        mpath, rpath = tulis_batch_top(
            {"expect": {"escape": True}}, man_bersih, ring_bersih)
        tolak("R5 top expect.escape true ditolak", batch_r5)
        mpath, rpath = tulis_batch_top(
            {"expect_verdict": "VALID",
             "expect": {"verdict": "TIDAK VALID",
                        "blockers": [{"kriteria": "K-A",
                                      "locus": "f.py"}]}},
            man_bersih, ring_bersih)
        tolak("R5 top expect_verdict VALID vs expect TIDAK "
              "VALID+blockers ditolak", batch_r5)
        tolak("R5 generik expect aliran+gagal_pipe kontradiksi "
              "ditolak",
              lambda: klasifikasi(
                  {**bersih, "expect": {"aliran": "escape",
                                        "gagal_pipe": True}}))
        baris_gp_r5, lewat_gp_r5, _ = buat_baris(
            [{**bersih, "expect": {"gagal_pipe": True}}],
            "e1", "uji")
        check("R5 generik expect.gagal_pipe true dilewati+"
              "dihitung, bukan bersih",
              baris_gp_r5 == [] and sum(lewat_gp_r5.values()) == 1)
        for nama_r5, obs_r5 in (
                ("verdict", {**bersih, "verdict": "VALID\x00"}),
                ("temuan kriteria",
                 {**bersih, "temuan": [
                     {"kriteria": "K\x00", "severity": "MINOR"}]}),
                ("patch_file", {**bersih,
                                "patch_file": "f\x00.py"}),
                ("expect ts",
                 {**bersih, "expect": {"ts": "2026\x00"}}),
                ("kunci label", {**bersih, "verdict\x00": "VALID",
                                 "expect": {"verdict\x00": "VALID"}})):
            tolak(f"R5 NUL di label {nama_r5} ditolak",
                  lambda obs_r5=obs_r5: klasifikasi(obs_r5))
        tolak("R5 NUL drift_id baris lama ditolak",
              lambda: append_baris(
                  _tulis_log_r3(d, "r5-nul-drift-id.jsonl",
                                {**b_bersih[0],
                                 "drift_id": "abc\x00def"}),
                  b_bersih))
        for token_r5 in PUTUSAN_KONFLIK_SAH + (
                "TIDAK DAPAT DIPUTUSKAN",):
            tolak(f"R5 token putusan substring {token_r5} di "
                  "kunci lain ditolak",
                  lambda token_r5=token_r5: klasifikasi(
                      {**bersih, "konflik": [
                          {"putusan": "BUKAN_KONFLIK",
                           "status": f"x{token_r5}x"}]}))
        tolak("R5 verdict bersarang dalam konflik ditolak",
              lambda: klasifikasi(
                  {**bersih, "konflik": [
                      {"putusan": "SUMBER_A",
                       "detail": {"verdict": "VALID"}}]}))
        tolak("R5 token putusan di nama kunci konflik ditolak",
              lambda: klasifikasi(
                  {**bersih, "konflik": [
                      {"putusan": "SUMBER_A",
                       "xSUMBER_Bx": "catatan"}]}))
        mpath, rpath = tulis_batch(
            man_bersih,
            [{"n": 1, "gagal_pipe": True, "drift_id": "sampah"}])
        tolak("R5 drift_id batch gagal_pipe ringkasan ditolak",
              batch_r5)
        mpath, rpath = tulis_batch_top(
            {"gagal_pipe": True, "expect": {"drift_id": "sampah"}},
            man_bersih, [{"n": 1}])
        tolak("R5 drift_id expect top-level gagal_pipe ditolak",
              batch_r5)
        tolak("R5 patch_locus reset lama ditolak",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r5-reset-patch-locus.jsonl",
                      {"kind": "drift-reset",
                       "drift_aliran": "escape", "oleh": "EGM",
                       "alasan": "uji",
                       "patch_locus": "f.py"}), b_bersih))
        tolak("R5 patch identitas lewat awal ditolak",
              lambda: buat_baris(
                  [], "e1", "uji",
                  identitas_lewat_awal=[
                      {"case_id": "C9", "kelas": "konflik",
                       "alasan": "uji",
                       "patch": {"file": "f.py"}}]))
        check("R5 alias aliran saja label lengkap konsisten "
              "jadi duplikat, bukan false-reject",
              append_baris(
                  _tulis_log_r3(
                      d, "r5-alias-aliran-saja.jsonl",
                      {"kind": "run", "aliran": "false-blocker",
                       "kelas": "bersih", "verdict": "VALID",
                       "temuan": [], "epoch": "e1",
                       "case_id": "C2", "sumber": "uji"}),
                  b_bersih) == (0, 1))
        b_fb_kejadian, _, _ = buat_baris(
            [{**bersih, "temuan": [
                {"kriteria": "K-A", "severity": "PEMBLOKIR"}]}],
            "e1", "uji")
        check("R5 alias aliran saja label lengkap kejadian "
              "jadi duplikat kejadian",
              append_baris(
                  _tulis_log_r3(
                      d, "r5-alias-aliran-kejadian.jsonl",
                      {"kind": "run", "aliran": "false-blocker",
                       "kelas": "bersih", "verdict": "VALID",
                       "temuan": [{"kriteria": "K-A",
                                   "severity": "PEMBLOKIR"}],
                       "epoch": "e1", "case_id": "C2",
                       "sumber": "uji"}),
                  b_fb_kejadian) == (0, 1))
        # --- EGM ronde 6: expect baris lama + subkontainer ---
        # Matriks expect-bersarang/subkontainer x LABEL_DIKENAL:
        # 8 posisi x 27 label. Baris lama dasar TANPA label
        # derivasi (drift-obs bersih / alias false_blocker saja),
        # jadi expect.{label} jahat wajib ditolak oleh validasi
        # label kanonis vs isi/status/identitas, bukan derivasi.
        # Subkontainer tak dikenal (meta) di expect/patch/
        # expect.patch/permukaan/baris lama: label registry di
        # dalamnya ditolak adjudikasi apa pun nilainya.
        alias_r6 = {"kind": "run", "false_blocker": False,
                    "kelas": "bersih", "epoch": "e1",
                    "case_id": "C2", "sumber": "uji"}
        jahat_expect_drift_r6 = {**jahat_r5, "n": "satu"}
        jahat_expect_alias_r6 = {**jahat_r5, "n": "satu",
                                 "kind": "drift-obs"}
        for label_r6 in LABEL_DIKENAL:
            tolak(f"R6 matriks generik-expect.meta {label_r6} "
                  "ditolak",
                  lambda label_r6=label_r6: klasifikasi(
                      {**dasar_r5, "expect": {"meta": {
                          label_r6: jahat_r5[label_r6]}}}))
            tolak(f"R6 matriks generik-patch.meta {label_r6} "
                  "ditolak",
                  lambda label_r6=label_r6: klasifikasi(
                      {**dasar_r5, "patch": {"meta": {
                          label_r6: jahat_r5[label_r6]}}}))
            tolak(f"R6 matriks generik-expect.patch.meta "
                  f"{label_r6} ditolak",
                  lambda label_r6=label_r6: klasifikasi(
                      {**dasar_r5, "expect": {"patch": {"meta": {
                          label_r6: jahat_r5[label_r6]}}}}))
            tolak(f"R6 matriks generik-meta {label_r6} ditolak",
                  lambda label_r6=label_r6: klasifikasi(
                      {**dasar_r5, "meta": {
                          label_r6: jahat_r5[label_r6]}}))
            tolak(f"R6 matriks drift-lama-expect {label_r6} "
                  "ditolak",
                  lambda label_r6=label_r6: append_baris(
                      _tulis_log_r3(
                          d, f"r6-drift-expect-{label_r6}.jsonl",
                          {**b_bersih[0], "expect": {
                              label_r6:
                                  jahat_expect_drift_r6[label_r6]}}),
                      b_bersih))
            tolak(f"R6 matriks alias-lama-expect {label_r6} "
                  "ditolak",
                  lambda label_r6=label_r6: append_baris(
                      _tulis_log_r3(
                          d, f"r6-alias-expect-{label_r6}.jsonl",
                          {**alias_r6, "expect": {
                              label_r6:
                                  jahat_expect_alias_r6[label_r6]}}),
                      b_bersih))
            tolak(f"R6 matriks drift-lama-meta {label_r6} "
                  "ditolak",
                  lambda label_r6=label_r6: append_baris(
                      _tulis_log_r3(
                          d, f"r6-drift-meta-{label_r6}.jsonl",
                          {**b_bersih[0], "meta": {
                              label_r6: jahat_r5[label_r6]}}),
                      b_bersih))
            tolak(f"R6 matriks alias-lama-meta {label_r6} "
                  "ditolak",
                  lambda label_r6=label_r6: append_baris(
                      _tulis_log_r3(
                          d, f"r6-alias-meta-{label_r6}.jsonl",
                          {**alias_r6, "meta": {
                              label_r6: jahat_r5[label_r6]}}),
                      b_bersih))
        # Input wajib ronde 6, eksplisit di luar matriks.
        (d / "CAL-002.yaml").write_text(
            yaml_dasar_r5.replace(
                "  verdict: VALID\n",
                "  verdict: VALID\n  meta:\n    escape: true\n"),
            encoding="utf-8")
        mpath, rpath = tulis_batch(man_bersih, ring_bersih)
        tolak("R6 batch YAML expect.meta.escape ditolak",
              batch_r5)
        (d / "CAL-002.yaml").write_text(
            yaml_dasar_r5.replace(
                "  locus: f.py\n",
                "  locus: f.py\n  meta:\n    verdict: ANEH\n"),
            encoding="utf-8")
        mpath, rpath = tulis_batch(man_bersih, ring_bersih)
        tolak("R6 batch YAML patch.meta.verdict ditolak",
              batch_r5)
        (d / "CAL-002.yaml").write_text(yaml_dasar_r5,
                                       encoding="utf-8")
        mpath, rpath = tulis_batch_top(
            {"expect": {"meta": {"escape": True}}},
            man_bersih, ring_bersih)
        tolak("R6 batch-top expect.meta.escape ditolak",
              batch_r5)
        mpath, rpath = tulis_batch(
            [{**man_bersih[0],
              "expect": {"meta": {"escape": True}}}],
            ring_bersih)
        tolak("R6 batch-manifest expect.meta.escape ditolak",
              batch_r5)
        mpath, rpath = tulis_batch(
            man_bersih,
            [{**ring_bersih[0],
              "expect": {"meta": {"escape": True}}}])
        tolak("R6 batch-ringkasan expect.meta.escape ditolak",
              batch_r5)
        tolak("R6 reset meta.verdict ditolak",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r6-reset-meta.jsonl",
                      {"kind": "drift-reset",
                       "drift_aliran": "escape", "oleh": "EGM",
                       "alasan": "uji",
                       "meta": {"verdict": "VALID"}}),
                  b_bersih))
        tolak("R6 lewat-append meta.verdict ditolak",
              lambda: append_baris(
                  d / "r6-lewat-meta.jsonl", [],
                  identitas_lewat=[
                      {"sumber": "uji", "epoch": "e1",
                       "case_id": "C9", "kelas": "konflik",
                       "alasan": "uji",
                       "meta": {"verdict": "VALID"}}]))
        tolak("R6 lewat-awal meta.verdict ditolak",
              lambda: buat_baris(
                  [], "e1", "uji",
                  identitas_lewat_awal=[
                      {"case_id": "C9", "kelas": "konflik",
                       "alasan": "uji",
                       "meta": {"verdict": "VALID"}}]))
        tolak("R6 expect.meta.meta.drift_kejadian ditolak",
              lambda: klasifikasi(
                  {**bersih, "expect": {"meta": {"meta": {
                      "drift_kejadian": True}}}}))
        tolak("R6 expect.meta list escape ditolak",
              lambda: klasifikasi(
                  {**bersih, "expect": {"meta": [
                      {"escape": True}]}}))
        tolak("R6 expect.expect.meta.escape ditolak",
              lambda: klasifikasi(
                  {**bersih, "expect": {"expect": {"meta": {
                      "escape": True}}}}))
        tolak("R6 meta.expect.verdict ditolak",
              lambda: klasifikasi(
                  {**bersih, "meta": {"expect": {
                      "verdict": "VALID"}}}))
        tolak("R6 expect.meta.false_blocker konsisten tetap "
              "ditolak posisi",
              lambda: klasifikasi(
                  {**bersih, "expect": {"meta": {
                      "false_blocker": False}}}))
        check("R6 meta tanpa label registry diterima",
              klasifikasi({**bersih, "meta": {"catatan": "x"}})
              == ("false-blocker", False))
        check("R6 expect.meta tanpa label registry diterima",
              klasifikasi({**bersih, "expect": {"meta": {
                  "catatan": "x"}}})
              == ("false-blocker", False))
        check("R6 patch summary+meta tanpa label diterima",
              klasifikasi({**bersih, "patch": {
                  "file": "f.py", "summary": "s",
                  "meta": {"catatan": "x"}}})
              == ("false-blocker", False))
        check("R6 drift-lama expect konsisten jadi duplikat",
              append_baris(
                  _tulis_log_r3(
                      d, "r6-drift-expect-konsisten.jsonl",
                      {**b_bersih[0], "expect": {
                          "false_blocker": False,
                          "gagal_pipe": False, "n": 7}}),
                  b_bersih) == (0, 1))
        check("R6 alias-lama expect konsisten jadi duplikat",
              append_baris(
                  _tulis_log_r3(
                      d, "r6-alias-expect-konsisten.jsonl",
                      {**alias_r6, "expect": {
                          "drift_aliran": "false-blocker",
                          "drift_kejadian": False,
                          "drift_id": b_bersih[0]["drift_id"]}}),
                  b_bersih) == (0, 1))
        tolak("R6 alias derivasi lengkap expect.drift_id "
              "sampah ditolak",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r6-alias-derivasi-drift-id.jsonl",
                      {**alias_r6, "verdict": "VALID",
                       "temuan": [],
                       "expect": {"drift_id": "sampah"}}),
                  b_bersih))
        tolak("R6 alias epoch_promosi saja expect.drift_id "
              "sampah ditolak",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r6-alias-promosi-drift-id.jsonl",
                      {"kind": "run", "epoch_promosi": "e1",
                       "kelas": "bersih", "case_id": "C2",
                       "sumber": "uji",
                       "expect": {"drift_id": "sampah"}}),
                  b_bersih))
        tolak("R6 alias aliran saja expect.drift_kejadian "
              "identitas sama ditolak",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r6-alias-aliran-kejadian.jsonl",
                      {"kind": "run", "aliran": "false-blocker",
                       "kelas": "bersih", "epoch": "e1",
                       "case_id": "C2", "sumber": "uji",
                       "expect": {"drift_kejadian": True}}),
                  b_bersih))
        tolak("R6 drift-lama expect.n bool ditolak",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r6-drift-expect-n-bool.jsonl",
                      {**b_bersih[0],
                       "expect": {"n": True}}),
                  b_bersih))
        tolak("R6 alias-lama expect.ts kosong ditolak",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r6-alias-expect-ts-kosong.jsonl",
                      {**alias_r6, "expect": {"ts": ""}}),
                  b_bersih))
        tolak("R6 drift-lama expect.expect.escape true "
              "ditolak",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r6-drift-expect-expect-escape.jsonl",
                      {**b_bersih[0], "expect": {"expect": {
                          "escape": True}}}),
                  b_bersih))
        # pin eksklusi kind drift-obs dari laju/tren monitor
        import monitor
        log3 = d / "campuran.jsonl"
        ts = datetime.now(timezone.utc).isoformat()
        runs = [{"kind": "run", "ts": ts, "verdict": "VALID",
                 "severity_counts": {"pemblokir": 0, "dokumen": 1,
                                     "minor": 0}}
                for _ in range(6)]
        drift, _, _ = buat_baris(
            [{**blk, "case_id": f"D{i}", "temuan": temuan_blk}
             for i in range(35)], "e-pin", "uji")
        log3.write_text("".join(json.dumps(r) + "\n"
                                for r in runs + drift),
                        encoding="utf-8")
        rep = monitor.report(str(log3))
        check("pin kind drift-obs di luar laju/tren, masuk drift",
              rep["run_judge"] == 6 and rep["jendela"]["n"] == 6
              and rep["laju"]["jumlah"]["VALID"] == 6
              and sum(t["n"] for t in rep["tren_bulanan"]) == 6
              and rep["drift"]["aliran"]["escape"]["n"] == 35)
    # integrasi monitor: aliran buruk alarm, aliran baik tidak
    import monitor
    buruk, _, _ = buat_baris(
        [{**blk, "case_id": f"B{i}", "temuan": []} for i in range(3)],
        "e-buruk", "uji")
    rep = monitor.drift_report(buruk)
    check("monitor: 3 escape producer -> CUSUM+SPRT alarm",
          rep["aliran"]["escape"]["cusum_alarm"]
          and rep["aliran"]["escape"]["epoch"][0]["status"] == "ALARM")
    baik, _, _ = buat_baris(
        [{**blk, "case_id": f"G{i}", "temuan": temuan_blk}
         for i in range(35)], "e-baik", "uji")
    rep = monitor.drift_report(baik)
    check("monitor: 35 bersih producer -> TERIMA H0 tanpa alarm",
          rep["aliran"]["escape"]["status"] == "TERIMA H0 (epoch terakhir)"
          and not rep["aliran"]["escape"]["cusum_alarm"])
    buruk_fb, _, _ = buat_baris(
        [{**bersih, "case_id": f"F{i}", "temuan": [
            {"kriteria": "K-A", "severity": "PEMBLOKIR"}]}
         for i in range(3)], "e-buruk", "uji")
    rep = monitor.drift_report(buruk_fb)
    check("monitor: 3 false-blocker producer -> CUSUM+SPRT alarm",
          rep["aliran"]["false-blocker"]["cusum_alarm"]
          and rep["aliran"]["false-blocker"]["epoch"][0]["status"]
          == "ALARM")
    baik_fb, _, _ = buat_baris(
        [{**bersih, "case_id": f"H{i}"} for i in range(35)],
        "e-baik", "uji")
    rep = monitor.drift_report(baik_fb)
    check("monitor: 35 bersih false-blocker -> TERIMA H0 tanpa alarm",
          rep["aliran"]["false-blocker"]["status"]
          == "TERIMA H0 (epoch terakhir)"
          and not rep["aliran"]["false-blocker"]["cusum_alarm"])
    print(f"self-test: OK (drift_producer: {len(checks)} pemeriksaan — "
          "klasifikasi strict, label fail-closed T1-T9 + EGM R2 "
          "(identitas lintas aliran/status, kelas null, skip, "
          "atomik, surrogate, konkuren) + EGM R3 (alias monitor "
          "lama di registry, verdict vs temuan/konflik, label "
          "dikenal input/batch) + EGM R4 (konflik "
          "dapat-diputuskan terhitung, alias label parsial "
          "ditolak, putusan konflik enum persis, label sisa "
          "top-level/expect/patch.locus/gabung ketat) + EGM R5 "
          "(registry label sapuan matriks posisi x label, NUL "
          "semua label, token putusan substring, drift_id "
          "gagal_pipe, patch reset/lewat, alias aliran saja "
          "label lengkap duplikat) + EGM R6 (label kanonis "
          "expect baris lama tanpa derivasi divalidasi "
          "isi/status/identitas, sapuan rekursif subkontainer "
          "expect/patch/meta, matriks expect-bersarang/"
          "subkontainer x label), epoch, "
          "dedup, adapter batch, integrasi monitor)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
