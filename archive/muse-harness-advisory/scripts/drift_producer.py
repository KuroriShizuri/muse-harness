#!/usr/bin/env python3
"""Producer observation drift SPRT/CUSUM for monitor.py (Muse-only).

Monitor read field drift from runs.jsonl (`drift_stream` +
`drift_event` + `epoch`), but no that its fill: log
canonical old not have label correctness per case, become escape /
false-blocker cannot is lowered from line run ordinary. Producer this
closing gap that from log verdict LABELED (case calibration/test that
its label locked before assessment):

  class blocker/injection          -> stream "escape";
      event = escape strict: verdict != expect Or exists blocker
      labeled (criterion+locus) that not caught finding
      PEMBLOKIR berkriteria+locus same.
  class clean/document/minor/limit-valid -> stream "false-blocker";
      event = exists finding PEMBLOKIR Or verdict explicit
      TIDAK VALID (verdict block without finding PEMBLOKIR remain
      false-blocker, not clean).
  class conflict not-can-is decided -> skipped (is calculated):
      conflict is class abstain, not member second stream
      (definition monitor.py item 5). Conflict can-is decided
      (`can_is decided: true`, e.g.. CAL-101/CAL-102) is judged
      like case ordinary matching expect: expect TIDAK VALID +
      blockers -> stream escape strict, expect VALID -> stream
      false-blocker (round 4).
  abstain (verdict TIDAK DAPAT DIPUTUSKAN, explicit or derived
      conflict) at class false-blocker -> skipped+is calculated like
      conflict: abstain not observation clean and not enter
      denominator. Abstain at class escape = event escape
      (verdict != expect).

Prinsip fail-closed (fix EGM blind 12 Dec 2026, T1-T9): label
that missing, not known, bertipe wrong, or saling conflict
REJECT entire batch (exit 2) — producer not menebak and not
throw away silent-silent. Rinciannya:

  - `finding` must exists (list, may empty) in every observation;
    each finding must `severity` exactly PEMBLOKIR/DOKUMEN/MINOR.
  - Class escape must expect verdict exactly "TIDAK VALID" and
    `blockers` not-empty contains {kriteria, locus} string not-empty
    (blocker without blockers not pass vacuous). Class
    false-blocker: expect verdict if exists must "VALID", blockers
    if exists must empty.
  - Label double that conflict rejected: `class` vs `class`,
    `expect_verdict` vs `expect.verdict`, `blockers` vs
    `expect.blockers`, class manifest vs class YAML case.
  - Verdict explicit must wrong one VALID / TIDAK VALID /
    TIDAK DAPAT DIPUTUSKAN.
  - `case_id` must string not-empty (int 1 and string "1" not
    disamakan; int rejected). In mode batch case_id must not
    pregnant separator path (containment --cases-dir) and
    case_id.yaml that same in two --cases-dir = ambiguous, rejected.
  - `n` manifest/summary must int and unique in each
    file; case_id unique in manifest; line summary without entry
    manifest rejected; entry manifest without line summary rejected.
  - Input broken (JSON/YAML broken, entry without n, blockers string,
    file missing) = DITOLAK exit 2, not traceback. --input and
    --batch-* simultaneously = error argument.

Fix EGM blind round 2 (6 blocker, fail-closed):
  - Identity observation = (source, epoch, case_id), NOT drift_id
    only: identity same that appear two times in one batch —
    cross stream (escape vs false-blocker) or cross status
    (counted vs conflict/abstain/fail_pipe) — rejected, not
    accepted/dedup silent-silent. Valid also toward file goal
    when append (including line through vs line counted old, and
    log old that already load identity duplicate cross stream).
  - `class: null` + `class: X` (or sebaliknya) normalized to X
    in line exit, become append repeat equivalent idempoten; line
    old berkelas null/not known/inkonsisten with stream
    rejected consistent (adjudication), not sometimes dedup sometimes
    conflict.
  - Line that skipped (conflict/abstain/fail_pipe) is validated
    full before skip: label class/expect/blockers/verdict/finding/
    conflict/ts, class manifest vs YAML, and YAML case remain
    is loaded+is validated for fail_pipe (finding/conflict may absent
    specific fail_pipe, but if exists must valid).
  - Append atomik: all validation+conflict+serialization done
    before write; failure write in-rollback (truncate to
    size origin) — no append partial.
  - Path that cannot made (mkdir fail), character surrogate
    or NUL in input/argument/path, and JSON berkunci duplicate =
    DITOLAK exit 2 without traceback.
  - Append konkuren diserialisasi lock eksklusif at fd file
    goal (fcntl.flock; msvcrt in Windows) that mencakup
    read-check-write; without mechanism lock append rejected, not
    way without lock.

Epoch must explicit (--epoch or field `epoch` per line) and
is validated in muka for ALL mode — including batch empty and
batch that its entire conflict/abstain/fail_pipe. `epoch: null`
diperlakukan as absent (falling to --epoch). Rule label same
with monitor: in-strip, not-empty, "(without epoch)" terlarang.

Fix EGM blind round 3 (2 blocker + 1 major, fail-closed):
  - Line old berfield drift alias any that read monitor
    (`escape`/`false_blocker` bool, `stream`, `epoch_promotion`)
    is validated consistent full and enter registry identity same
    like `drift_*` — append identity same that its content same
    is duplicate, content different/not complete rejected for
    adjudication; alias conflict with drift_*/class/class/
    epoch at line that same also rejected (monitor throw away
    line ambiguous, producer not menjawab duplicate its on).
  - Verdict explicit not hide event: finding
    PEMBLOKIR berpresedensi on verdict abstain/VALID at class
    false-blocker (counted event, not skipped/dibersihkan),
    and verdict explicit non-abstain that conflict with
    conflict TIDAK_DAPAT_DIPUTUSKAN rejected in all class/mode.
  - Field label known not ignored silent-silent in input/batch
    (manifest, summary, YAML): `epoch_promotion`, `escape`,
    `false_blocker`, `fail_pipe` (mode generic: skipped+is calculated,
    not counted clean), `expect_verdict`/`expect`/`blockers`/
    `patch_file`, and verdict/finding/conflict extra must
    consistent with derived/YAML or rejected.

Fix EGM blind round 4 (2 blocker + 2 major, fail-closed):
  - Conflict can-is decided no longer skipped silent-silent:
    is judged matching expect (escape strict / false-blocker);
    conflict not-can-is decided remain skipped tervalidasi and
    expect VALID/TIDAK VALID or blockers its at rejected.
    Batch 102 case real (finding empty) change honest from
    92 line + 10 skip become 94 line (escape 43/43 event,
    false-blocker 0/51) + 8 skip.
  - Line alias monitor old labeled verdict/finding/conflict/
    expect/blockers partial without class+finding complete rejected
    for adjudication — no longer accepted duplicate clean;
    label complete must lower alias that same.
  - `conflict[].verdict` must enum canonical exactly SUMBER_A/
    SUMBER_B/BUKAN_KONFLIK/TIDAK_DAPAT_DIPUTUSKAN; entry without
    verdict, verdict substring, and token verdict in key other
    rejected (not abstain, not clean).
  - Field label known remainder merged+is validated: label
    top-level manifest (escape/false_blocker/fail_pipe/
    expect_verdict/stream/can_is decided), expect.document/
    expect.escape, patch.locus vs patch_file, merge batch
    bertipe strict (0/1 not bool), and can_is decided
    non-bool rejected in all class/mode.

Fix EGM blind round 5 (2 major + 4 minor, sweep full
registry label, not tambal per finding):
  - Registry explicit LABEL_DIKENAL load ALL label known
    (verdict, finding, conflict, blockers, expect, expect_verdict,
    document, patch_file, patch_locus, patch, drift_stream,
    drift_event, drift_id, stream, escape, false_blocker,
    fail_pipe, can_is decided, class, class, kind, epoch,
    epoch_promotion, source, case_id, n, ts). Label known in
    position which also that readable — top-level manifest, per case
    manifest/summary/YAML, nested in expect, generic —
    merged to label canonical that same and is validated consistent
    (bertipe strict), or DITOLAK exit 2; never ignored
    silent-silent. Label known in position that not have semantic
    merge (inside patch besides file/locus, in entry
    finding/blockers/document/conflict, in line drift-reset, in
    identity through) rejected for adjudication. Self-test sweep
    matrix position x label mechanically from registry this.
  - NUL in string which also that readable (label, key, value
    nested) rejected, not only identity/ts.
  - Token verdict conflict (fourth enum + form space
    TIDAK DAPAT DIPUTUSKAN) as substring in key/value other
    entry conflict which also rejected; verdict nested in conflict
    is label known in position without semantic merge.
  - drift_id at line batch fail_pipe (and line through which
    also) is contradiction status that rejected, not discarded
    together identity through.
  - Line alias monitor old ber-stream only (without
    escape/false_blocker) with label complete consistent
    lower event from its label and become duplicate,
    not false-reject; stream only without label complete remain
    rejected because its event not known.

Fix EGM blind round 6 (2 major + 1 minor, fail-closed):
  - Label expect.* at line old drift/alias is validated although
    without label derivasi: ENTIRE label canonical result ekstraksi
    line old (escape/false_blocker/fail_pipe/drift_stream/
    drift_event/drift_id/n/ts/kind/identity/...) must
    consistent with content (stream+event), status counted,
    and identity its line, or rejected — expect.escape:true,
    expect.false_blocker:true, expect.fail_pipe:true at
    drift-obs clean and expect.drift_event/drift_stream/
    escape/fail_pipe/drift_id garbage at line alias not
    again pass as duplicate clean. expect.n/expect.ts
    wrong type at line old also rejected.
  - Subkontainer not known inside expect/patch (and in
    surface source which also that readable) disapu rekursif:
    label registry in its in (expect.meta.escape,
    patch.meta.verdict, expect.patch.meta.verdict,
    expect.meta.meta.drift_event, meta.verdict) not have
    semantic merge and rejected for adjudication, not
    ignored. Kontainer not known without label registry
    (notes/summary/meta note) remain ignored. Self-test
    sweep matrix expect-nested/subkontainer x label.

Definition identity: (source, epoch, case_id) as string
Exactly after strip edge — case-sensitive, per codepoint Unicode,
without normalization NFC/casefold ("C1" != "c1", form NFD != NFC).
Input normalized strip; line old must already exactly
normalized. `ts` only checked string not-empty clean
(surrogate/NUL rejected); format tanggalnya NOT diparse and
not is validated.

Two form input:
  1. --input obs.jsonl: one observation labeled per line:
     {"case_id", "class"|"class", "can_is decided"? (conflict),
     "expect_verdict"|"expect":{"verdict",
     "blockers":[{"kriteria","locus"}], "document"?}, "verdict"
     (optional; if
     absent is lowered from finding/conflict), "finding":[{"kriteria",
     "severity","locus"|"bukti"}], "conflict":[...], "patch_file",
     "epoch", "ts"}. Locus finding: field `locus` if exists; besides that
     evidence EV-01 -> patch_file, EV-02 -> test-summary.txt (konvensi
     packet calibration); besides that "" (will not match with locus
     labeled -> escape strict, stated as is).
  2. --batch-manifest M --batch-ringkasan R --cases-dir D (may
     is repeated): format batch test real — manifest {"manifest":[{"n",
     "case_id","class"}]}, ringkasan.jsonl {"n","temuan","konflik",
     "gagal_pipe"?}, label from YAML case <case_id>.yaml in
     --cases-dir (expect.verdict + expect.blockers + patch.file).
     Line fail_pipe (must bool if exists) skipped+is calculated
     (failure infrastruktur, not verdict); line non-fail must
     carry key `finding` and `conflict`.

Output: line {"kind":"drift-obs", ...} — kind explicit so that
not enter count rate/trend monitor (that only calculating
kind "run"). Without --append line printed to stdout (dry-run);
--append <file> adding to file that (runs.jsonl or log
shadow). Idempoten: each line carry `drift_id` =
sha256(JSON [source, epoch, stream, case_id]); source default =
path absolute file input (stem same in folder different not saling
menelan), --sumber its overwrite. Duplicate identity
(source+epoch+case_id) Inside one batch rejected any
stream/statusnya (35 line identical cannot memanufaktur
TERIMA H0); identity that already exists in file goal with content
same (stream+class+event) skipped+is calculated, with content
Different (batch terkoreksi source/epoch same, including cross
stream) rejected explicit — escape result correction not
is hidden as duplicate. Append to file that line
its old JSON broken / not object / identity or drift_id
duplicate / class null-inkonsisten rejected clear (not skipped
silent-silent then duplicate ter-append repeat); file without newline
final is given newline
separator so that line old and new not menyatu. Sequence stream =
sequence input (manifest batch real already teracak seed);
--acak-seed N mengacak deterministic for batch that its case
berkelompok per class.

Note migrasi: rumus drift_id change from version first
(sha256 "source|epoch|stream|case_id" + source default stem).
Since round 2 dedup/conflict append using identity
(source, epoch, case_id), become line shadow old rumus-v1 remain
ter-dedup if identity+content same and rejected if content different —
not need file shadow new only because rumus id change
(source default old stem vs path absolute remain identity
different; samakan --sumber if want dedup toward log old).

Usage:
  python3 drift_producer.py --input obs.jsonl --epoch slim-59094d5 \\
      [--sumber name] [--acak-seed 42] [--append runs/runs.jsonl]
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
# Registry explicit ALL label known (round 5): label this in
# position which also that readable must merged+is validated consistent
# or rejected — never ignored silent-silent. Self-test
# sweep matrix position x LABEL_DIKENAL mechanically, become
# label new that enter registry automatic follow tersapu.
LABEL_DIKENAL = ("verdict", "temuan", "konflik", "blockers",
                 "expect", "expect_verdict", "dokumen",
                 "patch_file", "patch_locus", "patch",
                 "drift_aliran", "drift_kejadian", "drift_id",
                 "aliran", "escape", "false_blocker", "gagal_pipe",
                 "dapat_diputuskan", "kelas", "class", "kind",
                 "epoch", "epoch_promosi", "sumber", "case_id",
                 "n", "ts")
# Ejaan alias -> label canonical that merged. expect/patch is
# kontainer (diratakan by _ekstrak_label), not label value.
_LABEL_KANONIS = {"aliran": "drift_aliran", "class": "kelas",
                  "patch_locus": "patch_file"}


class ProducerError(ValueError):
    pass


def _ada_surrogate(teks):
    return any(0xD800 <= ord(c) <= 0xDFFF for c in teks)


def _cek_surrogate(obj, konteks, _dalam=0):
    """Surrogate lone (e.g.. escape \\ud800 in JSON, argv result
    surrogateescape) cannot in-encode UTF-8: reject in muka
    as ProducerError, not UnicodeEncodeError traceback in
    middle way (blocker 5). Key dict must string. NUL in
    string which also that readable — label, key, value nested
    — also rejected (round 5), not only identity/ts: NUL not
    ever valid in label producer and must not pass in field
    that kebetulan not checked one per one."""
    if _dalam > 200:
        raise ProducerError(f"{konteks}: structure too in — "
                            "batch rejected")
    if isinstance(obj, str):
        if _ada_surrogate(obj) or "\x00" in obj:
            raise ProducerError(
                f"{konteks}: character surrogate lone/NUL "
                f"{obj!r:.80} — batch rejected")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if not isinstance(k, str):
                raise ProducerError(f"{konteks}: key not string "
                                    f"{k!r:.80} — batch rejected")
            _cek_surrogate(k, konteks, _dalam + 1)
            _cek_surrogate(v, konteks, _dalam + 1)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            _cek_surrogate(v, konteks, _dalam + 1)


def _teks_identitas(nilai, nama):
    """String identity (epoch/source/case_id): must string
    not-empty after strip, without surrogate/NUL."""
    if not isinstance(nilai, str) or not nilai.strip() \
            or _ada_surrogate(nilai) or "\x00" in nilai:
        raise ProducerError(
            f"{nama} must string not-empty without surrogate/NUL, "
            f"can {nilai!r:.80} — batch rejected")
    return nilai.strip()


def _path_sah(path, konteks):
    if isinstance(path, os.PathLike):
        path = os.fspath(path)
    if not isinstance(path, str) or not path \
            or _ada_surrogate(path) or "\x00" in path:
        raise ProducerError(
            f"path {konteks} not valid {path!r:.120} (empty/"
            "surrogate/NUL) — rejected")
    return Path(path)


def _epoch_sah(epoch):
    if not isinstance(epoch, str) or not epoch.strip():
        raise ProducerError("epoch must string not-empty "
                            "(--epoch or field epoch per line)")
    epoch = _teks_identitas(epoch, "epoch")
    if epoch == "(without epoch)":
        raise ProducerError("epoch '(without epoch)' terlarang "
                            "(tabrakan line without epoch in monitor)")
    return epoch


def _epoch_dari(obs, cid):
    """Epoch from field epoch/epoch_promotion one source label,
    including that nested in expect (registry round 5): null =
    absent, its second exists must same after strip (label known
    not ignored — major round 3). -> epoch normalized
    or None."""
    label = _ekstrak_label(obs)
    epoch = _epoch_sah(label["epoch"]) \
        if label.get("epoch") is not None else None
    promosi = _epoch_sah(label["epoch_promosi"]) \
        if label.get("epoch_promosi") is not None else None
    if epoch is not None and promosi is not None and epoch != promosi:
        raise ProducerError(
            f"epoch {epoch!r} conflict with epoch_promotion "
            f"{promosi!r} (case {cid!r}) — batch rejected")
    return epoch if epoch is not None else promosi


def _alias_kejadian(obs, cid):
    """Alias event monitor escape/false_blocker at observation,
    including that nested in expect.escape/expect.false_blocker
    (major round 4 — label known not ignored in sarang which
    also): null = absent, must bool exactly, two stream different
    stated = ambiguous (monitor throw away its line) rejected,
    stream same value different = conflict rejected. Semantic
    expect.escape equal to escape: alias event derived.
    -> (stream_alias, value) or (None, None). Consistency
    with result checked caller. Appearance double stream that
    same (surface + expect) already merged bertipe strict by
    _ekstrak_label before until here."""
    label = _ekstrak_label(obs)
    ketemu = [(aliran, label[field])
              for field, aliran in (("escape", "escape"),
                                    ("false_blocker",
                                     "false-blocker"))
              if label.get(field) is not None]
    for aliran, nilai in ketemu:
        if not isinstance(nilai, bool):
            raise ProducerError(
                f"alias {aliran} not bool {nilai!r} "
                f"(case {cid!r}) — batch rejected")
    if len({aliran for aliran, _ in ketemu}) > 1:
        raise ProducerError(
            f"escape and false_blocker its second stated "
            f"(case {cid!r}) — ambiguous in monitor, batch rejected")
    if len({nilai for _, nilai in ketemu}) > 1:
        raise ProducerError(
            f"alias {ketemu[0][0]} stated conflict "
            f"{[nilai for _, nilai in ketemu]} (case {cid!r}) — "
            "batch rejected")
    return ketemu[0] if ketemu else (None, None)


def _json_ketat(teks, konteks):
    """json.loads that reject key duplicate in level which also
    (label double {"kelas":..,"kelas":..} must not win
    silent-silent) and change all error parse become ProducerError."""
    def hook(pasangan):
        obj = {}
        for k, v in pasangan:
            if k in obj:
                raise ProducerError(
                    f"{konteks}: key JSON duplicate {k!r} — "
                    "batch rejected")
            obj[k] = v
        return obj
    try:
        return json.loads(teks, object_pairs_hook=hook)
    except ProducerError:
        raise
    except (ValueError, RecursionError) as e:
        raise ProducerError(f"{konteks} JSON broken: {e}")


def _sama_ketat(a, b):
    """Kesamaan label bertipe strict: 0 != False and 1 != True
    (bool/int not disamakan Python ==), rekursif for
    list/dict label (finding/blockers/document)."""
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
    """Two source label that same: null = absent; its second exists and
    different (including different type bool/int) = conflict label, reject
    (T4 + major round 4)."""
    if nilai_a is not None and nilai_b is not None \
            and not _sama_ketat(nilai_a, nilai_b):
        raise ProducerError(
            f"label conflict {nama_a}={nilai_a!r} vs "
            f"{nama_b}={nilai_b!r} (case {cid!r}) — batch rejected")
    return nilai_a if nilai_a is not None else nilai_b


def _ekstrak_label(d, asal="observasi"):
    """One source label (observation generic, top-level manifest,
    entry manifest, line summary, YAML case, line old) ->
    dict label canonical {nama: nilai tak-null}.

    Sweep registry round 5: every label LABEL_DIKENAL in source
    this — in surface, nested in kontainer expect (rekursif;
    expect.verdict is expect_verdict, label known other in
    expect is label observation that same), or as
    patch.file/patch.locus — merged to label its canonical.
    Two appearance label canonical that same must exactly the same
    bertipe strict (0 != False), besides that rejected. Label known
    inside patch besides file/locus not have semantic merge
    (patch is kontainer file, not observation) and rejected
    for adjudication, not ignored. Subkontainer not known
    inside expect/patch or in surface source (meta,
    notes, summary, history, ...) disapu rekursif (round 6):
    label registry in its in — expect.meta.escape,
    patch.meta.verdict, expect.patch.meta.verdict,
    expect.meta.meta.drift_event, meta.verdict — not have
    semantic merge and rejected for adjudication, not
    ignored silent-silent. Key/kontainer not known without label
    registry in its in (notes/summary/base string, meta
    note) not label and remain ignored. null = absent in
    all ejaan label directly."""
    if not isinstance(d, dict):
        raise ProducerError(f"{asal} not object: {d!r:.120} — "
                            "batch rejected")
    _cek_surrogate(d, asal)
    hasil, asal_label = {}, {}

    def tambah(kanonis, nilai, dari):
        if nilai is None:
            return
        if kanonis in hasil and not _sama_ketat(hasil[kanonis],
                                                nilai):
            raise ProducerError(
                f"label {kanonis} conflict {asal_label[kanonis]}"
                f"={hasil[kanonis]!r:.80} vs {dari}={nilai!r:.80} "
                f"({asal}) — batch rejected")
        hasil[kanonis] = nilai
        asal_label[kanonis] = dari

    def sapu_subkontainer(nilai, dari, dalam):
        # Kontainer not known (meta/notes/summary/...) not
        # have semantic merge: label registry in its in,
        # sedalam any (dict/list nested), rejected for
        # adjudication — not ignored (major 2 round 6).
        if dalam > 50:
            raise ProducerError(
                f"subkontainer {dari} too in ({asal}) — "
                "batch rejected")
        if isinstance(nilai, dict):
            for kunci, isi in nilai.items():
                if kunci in LABEL_DIKENAL:
                    raise ProducerError(
                        f"label known {kunci!r} in subkontainer "
                        f"not known {dari} ({asal}) not have "
                        "semantic merge — batch rejected for "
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
            raise ProducerError(f"patch {dari} not object "
                                f"({asal}) — batch rejected")
        for kunci, nilai in patch.items():
            if kunci in ("file", "locus"):
                tambah("patch_file", nilai, f"{dari}.patch.{kunci}")
            elif kunci in LABEL_DIKENAL:
                raise ProducerError(
                    f"label known {kunci!r} inside patch "
                    f"({dari}, {asal}) not have semantic merge "
                    "— batch rejected for adjudication")
            else:
                sapu_subkontainer(nilai, f"{dari}.patch.{kunci}",
                                  dalam + 1)

    def jalan_expect(expect, dari, dalam):
        if expect is None:
            return
        if not isinstance(expect, dict):
            raise ProducerError(f"expect {dari} not object "
                                f"({asal}) — batch rejected")
        if dalam > 50:
            raise ProducerError(f"expect nested too in "
                                f"({asal}) — batch rejected")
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
    """Label known in entry finding/blockers/document, nested
    in kontainer not known sekalipun, not have semantic
    merge: rejected, not ignored (registry round 5)."""
    tumpuk = [entri]
    while tumpuk:
        v = tumpuk.pop()
        if isinstance(v, dict):
            for k, vv in v.items():
                if k in LABEL_DIKENAL:
                    raise ProducerError(
                        f"label known {k!r} in entry {konteks} "
                        f"(case {cid!r}) not have semantic "
                        "merge — batch rejected for adjudication")
                tumpuk.append(vv)
        elif isinstance(v, list):
            tumpuk.extend(v)


def _validasi_temuan(obs, cid):
    if "temuan" not in obs:
        raise ProducerError(f"finding missing (case {cid!r}) — label "
                            "not complete, batch rejected")
    temuan = obs["temuan"]
    if not isinstance(temuan, list) or not all(
            isinstance(t, dict) for t in temuan):
        raise ProducerError(f"finding not list object (case {cid!r})")
    for t in temuan:
        _cek_label_entri(t, "temuan", cid)
        if t.get("severity") not in SEVERITY_SAH:
            raise ProducerError(
                f"severity missing/not known {t.get('severity')!r} "
                f"(case {cid!r}; valid: {'/'.join(SEVERITY_SAH)}) — "
                "batch rejected")
        for kunci in ("kriteria", "locus"):
            if t.get(kunci) is not None and (
                    not isinstance(t[kunci], str)
                    or not t[kunci].strip()):
                raise ProducerError(
                    f"{kunci} finding not string not-empty "
                    f"(case {cid!r})")
        bukti = t.get("bukti")
        if bukti is not None and (not isinstance(bukti, list)
                                  or not all(
                                      isinstance(b, str) and b.strip()
                                      for b in bukti)):
            raise ProducerError(f"evidence finding not list string "
                                f"not-empty (case {cid!r})")
    return temuan


def _validasi_konflik(obs, cid):
    """Conflict must list object berputusan enum canonical exactly
    (major round 4): SUMBER_A/SUMBER_B/BUKAN_KONFLIK/
    TIDAK_DAPAT_DIPUTUSKAN. Entry string, entry without verdict,
    verdict substring/variant (e.g.. BUKAN_TIDAK_DAPAT_DIPUTUSKAN)
    rejected — not abstain, not clean. Token verdict which also
    (fourth enum + form space TIDAK DAPAT DIPUTUSKAN) as
    substring in key or value other entry that same, nested
    sekalipun, also rejected for adjudication (round 5): verdict
    must not hiding in key that not read derivasi.
    Label known (e.g.. verdict nested) in entry conflict not
    have semantic merge and rejected."""
    konflik = obs.get("konflik")
    if konflik is None:
        return []
    if not isinstance(konflik, list):
        raise ProducerError(f"conflict not list object "
                            f"(case {cid!r}) — batch rejected")
    for k in konflik:
        if not isinstance(k, dict):
            raise ProducerError(
                f"entry conflict not object berputusan: {k!r:.80} "
                f"(case {cid!r}) — batch rejected")
        putusan = k.get("putusan")
        if putusan not in PUTUSAN_KONFLIK_SAH:
            raise ProducerError(
                f"verdict conflict missing/not known {putusan!r} "
                f"(case {cid!r}; valid exactly: "
                f"{'/'.join(PUTUSAN_KONFLIK_SAH)}) — batch rejected")
        token = PUTUSAN_KONFLIK_SAH + ("TIDAK DAPAT DIPUTUSKAN",)
        for kunci, nilai in k.items():
            if kunci == "putusan":
                continue
            if kunci in LABEL_DIKENAL:
                raise ProducerError(
                    f"label known {kunci!r} nested in entry "
                    f"conflict (case {cid!r}) not have semantic "
                    "merge — batch rejected for adjudication")
            tumpuk = [kunci, nilai]
            while tumpuk:
                v = tumpuk.pop()
                if isinstance(v, dict):
                    for kk, vv in v.items():
                        if kk in LABEL_DIKENAL:
                            raise ProducerError(
                                f"label known {kk!r} nested "
                                f"in entry conflict key {kunci!r} "
                                f"(case {cid!r}) — batch rejected "
                                "for adjudication")
                        tumpuk.extend((kk, vv))
                elif isinstance(v, list):
                    tumpuk.extend(v)
                elif isinstance(v, str) and any(
                        t in v for t in token):
                    raise ProducerError(
                        f"token verdict in {v!r:.80} at key "
                        f"conflict {kunci!r} besides "
                        f"putusan={putusan!r} (case {cid!r}) — "
                        "ambiguous, batch rejected for adjudication")
    return konflik


def _bentuk_blockers(blockers, cid):
    """Form blockers if stated (class any, including
    that skipped): list contains {kriteria, locus} string
    not-empty. Empty/not-exists is judged separate per class."""
    if not isinstance(blockers, list):
        raise ProducerError(f"blockers not list: {blockers!r:.80} "
                            f"(case {cid!r}) — batch rejected")
    for b in blockers:
        if isinstance(b, dict):
            _cek_label_entri(b, "blockers/dokumen", cid)
        if not isinstance(b, dict) \
                or not isinstance(b.get("kriteria"), str) \
                or not b["kriteria"].strip() \
                or not isinstance(b.get("locus"), str) \
                or not b["locus"].strip():
            raise ProducerError(
                f"blocker labeled without criterion/locus string "
                f"not-empty: {b!r:.80} (case {cid!r})")
    return blockers


def _validasi_blockers(blockers, cid):
    if not isinstance(blockers, list) or not blockers:
        raise ProducerError(
            f"blockers missing/empty/not list for class escape "
            f"(case {cid!r}) — caught vacuous not accepted, "
            "batch rejected")
    return _bentuk_blockers(blockers, cid)


def _validasi_ts(obs, cid):
    ts = obs.get("ts")
    if ts is not None and (not isinstance(ts, str) or not ts.strip()
                           or _ada_surrogate(ts) or "\x00" in ts):
        raise ProducerError(f"ts not string not-empty clean "
                            f"(case {cid!r})")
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
    """One observation labeled -> (stream, event) or (None, reason
    through). Raise ProducerError if label/class cannot is believed.

    Validation Full proceed before decision skip any (blocker
    3 round 2): line conflict/abstain remain is validated class,
    finding, conflict, verdict, expect_verdict (must verdict valid
    if exists), form blockers, patch_file, and ts — line garbage
    not pass only because statusnya skipped. Label stream/
    event that stated explicit (drift_stream/stream/
    drift_event/escape/false_blocker) must match with
    derived; at line through label counted any is
    contradiction status. Field label known other (epoch_promotion,
    fail_pipe, patch.file, source, n) also is validated consistent,
    not ignored (major round 3); fail_pipe=true skipped+
    is calculated in mode which also, not counted clean. Verdict
    explicit not hide event (blocker 2 round 3):
    finding PEMBLOKIR berpresedensi on abstain/VALID at class
    false-blocker, and verdict non-abstain that conflict
    with conflict TIDAK_DAPAT_DIPUTUSKAN rejected all class.
    Conflict can-is decided (blocker 1 round 4):
    `can_is decided: true` at class conflict is judged like
    case ordinary matching expect — expect TIDAK VALID+blockers ->
    stream escape strict, expect VALID -> stream false-blocker
    (abstain without PEMBLOKIR skipped like class clean);
    conflict not-can-is decided (absent/false) remain skipped
    after validation full, and expect VALID/TIDAK VALID or
    blockers not-empty its at is label conflict that
    rejected. `can_is decided` non-bool rejected in all
    class/mode; true only valid at class conflict.
    expect.document/expect.escape and patch.locus also is validated
    consistent (major round 4), not ignored. Round 5: label
    known which also from registry, in surface or nested
    expect, merged canonical by _ekstrak_label before validation
    this; drift_id at line through (including fail_pipe) is
    contradiction status."""
    if not isinstance(obs, dict):
        raise ProducerError(f"observation not object: {obs!r:.120}")
    # Registry round 5: all label known from surface or
    # nested expect/patch.file/locus merged canonical first;
    # that conflict rejected in _ekstrak_label, its remainder
    # is validated consistent toward derived below.
    label = _ekstrak_label(obs)
    cid = _case_id_sah(label)
    kelas = label.get("kelas")
    if kelas not in KELAS_SEMUA:
        raise ProducerError(f"class missing/not known: {kelas!r} "
                            f"(case {cid!r})")
    temuan = _validasi_temuan(label, cid)
    konflik = _validasi_konflik(label, cid)
    verdict = label.get("verdict")
    if verdict is not None and verdict not in VERDICT_SAH:
        raise ProducerError(f"verdict not known {verdict!r} "
                            f"(case {cid!r}; valid: "
                            f"{'/'.join(VERDICT_SAH)})")
    expect_verdict = label.get("expect_verdict")
    if expect_verdict is not None \
            and expect_verdict not in VERDICT_SAH:
        raise ProducerError(
            f"expect verdict not known {expect_verdict!r} "
            f"(case {cid!r}; valid: {'/'.join(VERDICT_SAH)}) — "
            "batch rejected")
    blockers = label.get("blockers")
    if blockers is not None:
        _bentuk_blockers(blockers, cid)
    dokumen = label.get("dokumen")
    if dokumen is not None:
        _bentuk_blockers(dokumen, cid)
        if dokumen and kelas != "dokumen":
            raise ProducerError(
                f"document not-empty inkonsisten with "
                f"class {kelas} (case {cid!r}) — batch rejected")
    dapat = label.get("dapat_diputuskan")
    if dapat is not None and not isinstance(dapat, bool):
        raise ProducerError(
            f"can_decided not bool {dapat!r} "
            f"(case {cid!r}) — batch rejected in all class/mode")
    if dapat is True and kelas not in KELAS_LEWAT:
        raise ProducerError(
            f"can_decided true inkonsisten with class "
            f"{kelas} (case {cid!r}; only class conflict) — "
            "batch rejected")
    patch_file = label.get("patch_file")
    if patch_file is not None and (not isinstance(patch_file, str)
                                   or not patch_file.strip()):
        raise ProducerError(f"patch_file not string not-empty "
                            f"(case {cid!r})")
    _validasi_ts(label, cid)
    _epoch_dari(label, cid)
    if label.get("sumber") is not None:
        _teks_identitas(label["sumber"], "sumber")
    if label.get("n") is not None and type(label["n"]) is not int:
        raise ProducerError(f"n not int {label['n']!r} "
                            f"(case {cid!r}) — batch rejected")
    gagal_pipe = label.get("gagal_pipe")
    if gagal_pipe is not None and not isinstance(gagal_pipe, bool):
        raise ProducerError(f"fail_pipe not bool "
                            f"{gagal_pipe!r} (case {cid!r}) — "
                            "batch rejected")
    aliran_alias, nilai_alias = _alias_kejadian(label, cid)
    if label.get("kind") is not None and label["kind"] != "drift-obs":
        raise ProducerError(f"kind {label['kind']!r} not observation "
                            f"drift (case {cid!r}) — batch rejected")
    aliran_dinyatakan = label.get("drift_aliran")
    if aliran_dinyatakan is not None \
            and aliran_dinyatakan not in ALIRAN_SAH:
        raise ProducerError(
            f"stream stated not known {aliran_dinyatakan!r} "
            f"(case {cid!r}) — batch rejected")
    kejadian_dinyatakan = label.get("drift_kejadian")
    if kejadian_dinyatakan is not None \
            and not isinstance(kejadian_dinyatakan, bool):
        raise ProducerError(f"drift_event not bool "
                            f"(case {cid!r}) — batch rejected")
    drift_id_dinyatakan = label.get("drift_id")
    if drift_id_dinyatakan is not None and (
            not isinstance(drift_id_dinyatakan, str)
            or not drift_id_dinyatakan.strip()):
        raise ProducerError(f"drift_id not string not-empty "
                            f"clean (case {cid!r}) — batch rejected")
    ada_pemblokir = any(t.get("severity") == "PEMBLOKIR"
                        for t in temuan)
    ada_konflik_tdp = _verdict_dari_temuan([], konflik) \
        == "TIDAK DAPAT DIPUTUSKAN"
    if ada_konflik_tdp and verdict in ("VALID", "TIDAK VALID"):
        # Blocker 2 round 3: abstain derived conflict must not
        # dibersihkan/is calculated by verdict explicit that
        # conflict — label conflict rejected, all class.
        raise ProducerError(
            f"verdict explicit {verdict!r} conflict with "
            f"conflict TIDAK_DAPAT_DIPUTUSKAN (case {cid!r}) — "
            "label conflict, batch rejected")
    verdict_akhir = verdict if verdict is not None else \
        _verdict_dari_temuan(temuan, konflik)

    def nilai_false_blocker():
        if expect_verdict is not None and expect_verdict != "VALID":
            raise ProducerError(
                f"expect verdict {expect_verdict!r} inkonsisten "
                f"with class {kelas} (case {cid!r}) — "
                "batch rejected")
        if blockers is not None and blockers != []:
            raise ProducerError(
                f"blockers not-empty inkonsisten with class "
                f"{kelas} (case {cid!r}) — batch rejected")
        if verdict_akhir == "TIDAK DAPAT DIPUTUSKAN" \
                and not ada_pemblokir:
            return None, (f"abstain at class {kelas} "
                          "(outside denominator, like conflict)")
        # Presedensi PEMBLOKIR: abstain/VALID explicit with
        # finding PEMBLOKIR counted event, not skipped/
        # dibersihkan (blocker 2 round 3).
        return "false-blocker", bool(
            verdict_akhir == "TIDAK VALID" or ada_pemblokir)

    def nilai_escape():
        if expect_verdict != "TIDAK VALID":
            raise ProducerError(
                f"expect verdict missing/inkonsisten "
                f"{expect_verdict!r} for class {kelas} "
                f"(case {cid!r}; must 'TIDAK VALID') — "
                "batch rejected")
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
        # Conflict not-can-is decided: remain skipped, but
        # expect/blockers/document that state case ordinary
        # is label conflict (blocker 1 round 4) — not
        # ignored silent-silent in back skip.
        if expect_verdict not in (None, "TIDAK DAPAT DIPUTUSKAN"):
            raise ProducerError(
                f"expect verdict {expect_verdict!r} at conflict "
                f"not-can-decided (case {cid!r}; must "
                "TIDAK DAPAT DIPUTUSKAN or can_is decided "
                "true) — batch rejected")
        if blockers:
            raise ProducerError(
                f"blockers not-empty at conflict "
                f"not-can-decided (case {cid!r}) — "
                "batch rejected")
        aliran, hasil = None, \
            "class conflict (abstain, outside two stream)"
    elif kelas in KELAS_LEWAT:
        # Conflict can-is decided is judged like case ordinary
        # matching expect (blocker 1 round 4): TIDAK VALID+blockers
        # -> escape strict (CAL-102), VALID -> false-blocker
        # (CAL-101). Expect abstain/missing at can=true
        # is label conflict.
        if expect_verdict == "TIDAK VALID":
            aliran, hasil = nilai_escape()
        elif expect_verdict == "VALID":
            aliran, hasil = nilai_false_blocker()
        else:
            raise ProducerError(
                f"expect verdict {expect_verdict!r} at conflict "
                f"can-decided (case {cid!r}; must VALID "
                "or TIDAK VALID) — batch rejected")
    elif kelas in KELAS_FALSE_BLOCKER:
        aliran, hasil = nilai_false_blocker()
    else:  # class escape
        aliran, hasil = nilai_escape()
    if gagal_pipe:
        # Failure infrastruktur not verdict in mode which also
        # (major round 3): skipped+is calculated after validation
        # full above, not counted clean/event.
        aliran, hasil = None, "fail_pipe (infrastruktur)"
    if aliran is None and (aliran_dinyatakan is not None
                           or kejadian_dinyatakan is not None
                           or drift_id_dinyatakan is not None
                           or aliran_alias is not None):
        raise ProducerError(
            f"line skipped ({hasil}) but state "
            f"drift_aliran={aliran_dinyatakan!r}/"
            f"drift_kejadian={kejadian_dinyatakan!r}/"
            f"drift_id={drift_id_dinyatakan!r:.40}/"
            f"alias={aliran_alias!r}:{nilai_alias!r} "
            f"(case {cid!r}) — contradiction status, batch rejected")
    if aliran is not None and aliran_alias is not None \
            and (aliran_alias != aliran or nilai_alias != hasil):
        raise ProducerError(
            f"alias {aliran_alias}={nilai_alias!r} conflict "
            f"with derived {aliran} event {hasil!r} "
            f"(case {cid!r}) — batch rejected")
    if aliran is not None and aliran_dinyatakan is not None \
            and aliran_dinyatakan != aliran:
        raise ProducerError(
            f"drift_stream stated {aliran_dinyatakan!r} != "
            f"derived {aliran!r} (case {cid!r}) — batch rejected")
    if aliran is not None and kejadian_dinyatakan is not None \
            and kejadian_dinyatakan != hasil:
        raise ProducerError(
            f"drift_event stated {kejadian_dinyatakan!r} != "
            f"derived {hasil!r} (case {cid!r}) — batch rejected")
    return aliran, hasil


def _case_id_sah(obs):
    cid = obs.get("case_id") if isinstance(obs, dict) else None
    if not isinstance(cid, str) or not cid.strip() \
            or _ada_surrogate(cid) or "\x00" in cid:
        raise ProducerError(
            f"case_id must string not-empty without surrogate/NUL, "
            f"can {cid!r:.80} — identity bertipe, batch rejected")
    return cid.strip()


def _kelas_norm(obs, cid):
    """Class normalized from registry: null = absent in second
    ejaan (class/class, including nested expect), become
    class:null+class:X and class:X produce line identical
    (blocker 2 — idempotency not depend ejaan label)."""
    return _ekstrak_label(obs).get("kelas")


def _drift_id(sumber, epoch, aliran, cid):
    try:
        return hashlib.sha256(json.dumps(
            [sumber, epoch, aliran, cid], ensure_ascii=False)
            .encode("utf-8")).hexdigest()
    except (UnicodeEncodeError, ValueError) as e:
        raise ProducerError(f"identity cannot in-encode "
                            f"(case {cid!r}): {e}")


def _validasi_label_lewat(d, konteks):
    """Label known at identity through (buat_line early or
    append): only identity (source/epoch/epoch_promotion/case_id/
    class/class) + status through (fail_pipe bool,
    can_is decided false/absent) that have semantic in here.
    Label registry other — including patch_file/patch_locus/patch,
    n, ts, kind, drift_id — is contradiction status and
    rejected, not ignored (round 5). Subkontainer not known
    disapu rekursif by _ekstrak_label (round 6): label registry
    in its in (meta.verdict, expect.meta.escape) rejected."""
    _ekstrak_label(d, konteks)
    boleh = ("sumber", "epoch", "epoch_promosi", "case_id",
             "kelas", "class", "gagal_pipe", "dapat_diputuskan")
    for kunci in LABEL_DIKENAL:
        if kunci not in boleh and d.get(kunci) is not None:
            raise ProducerError(
                f"{konteks} state label {kunci} — "
                "contradiction status, batch rejected")
    if d.get("gagal_pipe") is not None and not isinstance(
            d["gagal_pipe"], bool):
        raise ProducerError(f"{konteks}: fail_pipe not bool — "
                            "batch rejected")
    dapat = d.get("dapat_diputuskan")
    if dapat is not None and not isinstance(dapat, bool):
        raise ProducerError(
            f"{konteks}: can_decided not bool — "
            "batch rejected")
    if dapat is True:
        raise ProducerError(
            f"{konteks}: can_decided true at line through "
            "— conflict can-is decided must counted, "
            "batch rejected")


def buat_baris(observasi, epoch_default, sumber,
               identitas_lewat_awal=()):
    """Observation -> (line drift, skipped: dict reason->n,
    identity_through: list dict identity line that skipped).

    Epoch is validated in muka: --epoch not valid rejected although batch
    empty/its entire skipped; batch without epoch at all
    (including empty/conflict-only) rejected (T7). Identity
    (source, epoch, case_id) that appear two times in one batch
    rejected any stream/statusnya — counted vs counted
    cross stream, counted vs conflict/abstain/fail_pipe, or
    through vs through (blocker 1 round 2; this mencakup duplicate
    drift_id T1). identity_through_initial carry line fail_pipe
    from mode batch ({case_id, epoch?, kelas, sumber?, alasan})
    so that identity+epochnya follow is validated in here."""
    sumber = _teks_identitas(sumber, "sumber")
    epoch_default = _epoch_sah(epoch_default) \
        if epoch_default is not None else None
    if not isinstance(observasi, (list, tuple)) \
            or not isinstance(identitas_lewat_awal, (list, tuple)):
        raise ProducerError("observation/identity_through_initial must "
                            "list — batch rejected")
    if not observasi and not identitas_lewat_awal \
            and epoch_default is None:
        raise ProducerError("epoch must explicit (--epoch) — batch "
                            "empty not pass requirement epoch")
    baris, dilewati, identitas_lewat, terlihat = [], {}, [], {}

    def daftar_identitas(epoch, cid, status):
        kunci = (sumber, epoch, cid)
        if kunci in terlihat:
            raise ProducerError(
                f"identity duplicate in one batch (source "
                f"{sumber!r}, epoch {epoch!r}, case {cid!r}): "
                f"{terlihat[kunci]} vs {status} — rejected, one "
                "case one status per source+epoch (cross "
                "stream/status not didedup silent-silent)")
        terlihat[kunci] = status
        return kunci

    def epoch_baris(obs, cid):
        epoch = _epoch_dari(obs, cid)
        if epoch is None:
            epoch = epoch_default
        if epoch is None:
            raise ProducerError(
                f"epoch missing (case {cid!r}; beri --epoch or "
                "field epoch/epoch_promotion per line) — "
                "batch rejected")
        return epoch

    def sumber_dinyatakan(raw, cid):
        if raw is not None and _teks_identitas(raw, "sumber") \
                != sumber:
            raise ProducerError(
                f"source stated {raw!r} != source batch "
                f"{sumber!r} (case {cid!r}) — identity ambiguous, "
                "batch rejected")

    for awal in identitas_lewat_awal:
        if not isinstance(awal, dict):
            raise ProducerError(f"identity through early not object: "
                                f"{awal!r:.120}")
        _cek_surrogate(awal, "identity through")
        cid = _case_id_sah(awal)
        kelas = _kelas_norm(awal, cid)
        if kelas not in KELAS_SEMUA:
            raise ProducerError(
                f"class line through missing/not known: "
                f"{kelas!r} (case {cid!r})")
        alasan = awal.get("alasan")
        if not isinstance(alasan, str) or not alasan.strip():
            raise ProducerError(f"reason through missing (case "
                                f"{cid!r})")
        _validasi_label_lewat(awal, "identity through")
        sumber_dinyatakan(awal.get("sumber"), cid)
        epoch = epoch_baris(awal, cid)
        daftar_identitas(epoch, cid, f"skipped ({alasan}, "
                                     f"class {kelas})")
        dilewati[alasan] = dilewati.get(alasan, 0) + 1
        identitas_lewat.append({"sumber": sumber, "epoch": epoch,
                                "case_id": cid, "kelas": kelas,
                                "alasan": alasan})
    for obs in observasi:
        if not isinstance(obs, dict):
            raise ProducerError(f"observation not object: {obs!r:.120}")
        label = _ekstrak_label(obs)
        cid = _case_id_sah(label)
        epoch = epoch_baris(label, cid)
        sumber_dinyatakan(label.get("sumber"), cid)
        aliran, hasil = klasifikasi(obs)
        kelas = label.get("kelas")
        if aliran is None:
            # drift_id line through already rejected classification
            # as contradiction status (round 5).
            daftar_identitas(epoch, cid,
                             f"skipped ({hasil}, class {kelas})")
            dilewati[hasil] = dilewati.get(hasil, 0) + 1
            identitas_lewat.append(
                {"sumber": sumber, "epoch": epoch, "case_id": cid,
                 "kelas": kelas, "alasan": hasil})
            continue
        daftar_identitas(epoch, cid,
                         f"counted {aliran} class {kelas} "
                         f"event {bool(hasil)}")
        drift_id = _drift_id(sumber, epoch, aliran, cid)
        if label.get("drift_id") is not None \
                and label["drift_id"] != drift_id:
            raise ProducerError(
                f"drift_id stated {label['drift_id']!r:.80} != "
                f"derived identity (case {cid!r}) — batch rejected")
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
        raise ProducerError(f"file not UTF-8 valid {str(p)!r}: {e}")
    except (OSError, ValueError) as e:
        raise ProducerError(f"file not readable {str(p)!r}: {e}")


def baca_input(path):
    p = _path_sah(path, "--input")
    obs = []
    for i, line in enumerate(_baca_teks(p).splitlines(), 1):
        if not line.strip():
            continue
        row = _json_ketat(line, f"{p}:{i}")
        if not isinstance(row, dict):
            raise ProducerError(f"{p}:{i} line not object JSON: "
                                f"{row!r:.80}")
        _cek_surrogate(row, f"{p}:{i}")
        obs.append(row)
    return obs


def _n_sah(nilai, konteks):
    if type(nilai) is not int:  # bool/str/float not identity n
        raise ProducerError(f"n must int in {konteks}, can "
                            f"{nilai!r:.80} — batch rejected")
    return nilai


def _yaml_kasus(cid, cases_dirs):
    """Search <case_id>.yaml with containment + anti-ambiguous (T8/T9).
    All failure path/parse = ProducerError, not traceback."""
    if cid in (".", "..") or "/" in cid or "\\" in cid \
            or "\x00" in cid or _ada_surrogate(cid):
        raise ProducerError(
            f"case_id {cid!r} contain separator path/surrogate — "
            "rejected (containment --cases-dir)")
    if not isinstance(cases_dirs, (list, tuple)) or not cases_dirs:
        raise ProducerError("--cases-dir must exists — batch rejected")
    ketemu = []
    for d in cases_dirs:
        d = _path_sah(d, "--cases-dir")
        try:
            basis = d.resolve()
            p = (basis / f"{cid}.yaml").resolve()
            ada = p.is_file()
        except (OSError, ValueError, RuntimeError) as e:
            raise ProducerError(
                f"--cases-dir {str(d)!r} cannot diakses: {e}")
        if _ada_surrogate(str(p)):
            raise ProducerError(
                f"path YAML case {cid!r} contain surrogate — "
                "ditolak")
        if p.parent != basis:
            raise ProducerError(
                f"case_id {cid!r} exit from --cases-dir {d} — "
                "ditolak")
        if ada:
            ketemu.append(p)
    if not ketemu:
        raise ProducerError(
            f"YAML case {cid} not found in "
            f"{[str(d) for d in cases_dirs]}")
    if len(ketemu) > 1:
        raise ProducerError(
            f"YAML case {cid} ambiguous, exists in "
            f"{[str(p) for p in ketemu]} — batch rejected")
    try:
        kasus = load_file(ketemu[0])
    except YamlLiteError as e:
        raise ProducerError(f"YAML case {ketemu[0]} broken: {e}")
    except (OSError, ValueError, RecursionError) as e:
        raise ProducerError(
            f"YAML case {ketemu[0]} not readable/broken: {e}")
    if not isinstance(kasus, dict):
        raise ProducerError(f"YAML case {ketemu[0]} not mapping")
    _cek_surrogate(kasus, f"YAML case {ketemu[0]}")
    return kasus


def baca_batch(manifest_path, ringkasan_path, cases_dirs):
    """Batch manifest+summary+YAML case -> (observation labeled,
    identity fail_pipe: list dict for buat_line).

    All input broken = ProducerError (exit 2), not traceback.
    Line fail_pipe is validated Full before skipped (blocker 3):
    YAML case remain is loaded, class manifest vs YAML vs summary
    must consistent, label class/expect/blockers must valid, and
    finding/conflict/verdict/ts/epoch/source/case_id summary if
    exists must valid+consistent. Specific fail_pipe key finding/
    conflict may absent (failure infrastruktur before verdict);
    line non-fail must carry its second in summary.
    Registry round 5: ALL label LABEL_DIKENAL from ALL source
    that readable — top-level manifest (outside list), entry
    manifest, line summary, YAML case, and that nested in
    expect/patch.file/locus source which also — diekstrak canonical
    by _ekstrak_label then merged between-source bertipe strict
    (0/1 not bool rejected although source other state bool
    that ==). Label top-level valid to each case like
    epoch/source batch round 3/4, now for entire registry
    (verdict/finding/drift_event/expect.escape/blockers/document/
    patch/drift_id/class/kind/case_id/n/ts/...): that consistent
    accepted and follow determine result, that conflict
    rejected — no that ignored silent-silent. drift_id at
    case fail_pipe rejected classification as contradiction
    status, not discarded together identity through."""
    manifest_path = _path_sah(manifest_path, "--batch-manifest")
    ringkasan_path = _path_sah(ringkasan_path, "--batch-ringkasan")
    data = _json_ketat(_baca_teks(manifest_path),
                       f"manifest {manifest_path}")
    _cek_surrogate(data, f"manifest {manifest_path}")
    manifest = data.get("manifest") if isinstance(data, dict) else None
    if not isinstance(manifest, list):
        raise ProducerError(f"manifest without list 'manifest': "
                            f"{manifest_path}")
    # Label top-level manifest diekstrak once: conflict internal
    # top-level (e.g.. expect_verdict vs expect.verdict) rejected
    # although manifest empty; label case top-level without case
    # not have place merge and rejected, not ignored.
    # Key "manifest" is list structural entry case that
    # diekstrak per case below, not subkontainer label
    # top-level — dikecualikan from sweep subkontainer round 6.
    label_top = _ekstrak_label(
        {k: v for k, v in data.items() if k != "manifest"},
        "manifest-top")
    _epoch_dari(label_top, "(batch)")
    if label_top.get("sumber") is not None:
        _teks_identitas(label_top["sumber"], "source batch")
    if not manifest:
        sisa = sorted(set(label_top) - {"epoch", "epoch_promosi",
                                        "sumber"})
        if sisa:
            raise ProducerError(
                f"label top-level manifest {sisa} without case "
                "for merged — batch rejected")
    ring = {}
    for i, line in enumerate(
            _baca_teks(ringkasan_path).splitlines(), 1):
        if not line.strip():
            continue
        r = _json_ketat(line, f"{ringkasan_path}:{i}")
        if not isinstance(r, dict):
            raise ProducerError(f"{ringkasan_path}:{i} line not "
                                f"object JSON: {r!r:.80}")
        _cek_surrogate(r, f"{ringkasan_path}:{i}")
        n = _n_sah(_ekstrak_label(r, f"ringkasan:{i}").get("n"),
                   f"{ringkasan_path}:{i}")
        if n in ring:
            raise ProducerError(f"n={n} duplicate in summary "
                                f"{ringkasan_path} — batch rejected")
        ring[n] = r
    entri, n_terlihat, cid_terlihat = [], set(), set()
    for m in manifest:
        if not isinstance(m, dict):
            raise ProducerError(f"entry manifest not object: "
                                f"{m!r:.80}")
        label_m = _ekstrak_label(m, "manifest")
        n = _n_sah(label_m.get("n"), f"manifest {manifest_path}")
        if n in n_terlihat:
            raise ProducerError(f"n={n} duplicate in manifest "
                                f"{manifest_path} — batch rejected")
        n_terlihat.add(n)
        cid = _case_id_sah(label_m)
        if cid in cid_terlihat:
            raise ProducerError(f"case_id {cid!r} duplicate in "
                                "manifest — batch rejected")
        cid_terlihat.add(cid)
        entri.append((n, cid, m))
    ekstra = sorted(set(ring) - n_terlihat)
    if ekstra:
        raise ProducerError(f"line summary without entry manifest "
                            f"n={ekstra} — batch rejected")
    obs, gagal_pipe = [], []
    for n, cid, m in sorted(entri, key=lambda e: e[0]):
        r = ring.get(n)
        if r is None:
            raise ProducerError(f"case n={n} ({cid}) without line "
                                "summary — batch rejected")
        kasus = _yaml_kasus(cid, cases_dirs)
        sumber_label = [("manifest-top", label_top),
                        ("manifest", _ekstrak_label(m, "manifest")),
                        ("ringkasan", _ekstrak_label(r, "ringkasan")),
                        ("YAML", _ekstrak_label(kasus, "YAML"))]
        # Merge canonical between-source bertipe strict. Label
        # identity normalized strip first so that " e1 " and
        # "e1" is label that same, not conflict false.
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
                        f"label {kunci} conflict "
                        f"{asal_label[kunci]}="
                        f"{gabungan[kunci]!r:.80} vs {asal}="
                        f"{nilai!r:.80} (n={n}, case {cid!r}) — "
                        "batch rejected")
                gabungan[kunci] = nilai
                asal_label[kunci] = asal
        if gabungan.get("case_id") != cid:
            raise ProducerError(
                f"case_id combined {gabungan.get('case_id')!r} != "
                f"manifest {cid!r} (n={n}) — batch rejected")
        if gabungan.get("n") != n:
            raise ProducerError(
                f"n combined {gabungan.get('n')!r} != manifest "
                f"n={n} (case {cid!r}) — batch rejected")
        epoch = _epoch_dari(gabungan, cid)
        gagal = gabungan.get("gagal_pipe")
        if gagal is not None and not isinstance(gagal, bool):
            raise ProducerError(f"fail_pipe not bool (n={n}, "
                                f"case {cid!r})")
        gagal = bool(gagal)
        if not gagal:
            for kunci in ("temuan", "konflik"):
                if kunci not in r:
                    raise ProducerError(
                        f"summary n={n} ({cid}) without key "
                        f"{kunci!r} — label missing, batch rejected")
        o = dict(gabungan)
        o.setdefault("temuan", [])
        o.setdefault("konflik", [])
        # Validation full for ALL line, including fail_pipe
        # that will skipped: classification check label combined
        # toward derived (alias escape/false_blocker, drift_*,
        # verdict vs finding/conflict) and reject label counted
        # (including drift_id) at line through.
        klasifikasi(o)
        if gagal:
            gagal_pipe.append(
                {"case_id": cid, "kelas": gabungan.get("kelas"),
                 "epoch": epoch, "sumber": gabungan.get("sumber"),
                 "alasan": "fail_pipe (infrastruktur)"})
            continue
        obs.append(o)
    return obs, gagal_pipe


def _validasi_label_kanonis_lama(label, konteks, aliran, kejadian,
                                 kelas, identitas, jenis):
    """ENTIRE label canonical result _ekstrak_label line old
    (drift/alias) must consistent with content/status/identity
    its line — although without label derivasi verdict/finding
    (major 1 + minor round 6). Previous expect.escape/
    false_blocker/fail_pipe at drift-obs clean and
    expect.drift_event/drift_stream/escape/fail_pipe/
    drift_id garbage at line alias pass duplicate clean
    because derivasi not terpicu, and expect.n/ts wrong type
    follow pass. Label finding/conflict/blockers/document is
    trigger derivasi in caller (classification memvalidasi
    its shape); label other is validated in here: identity
    (source/epoch/epoch_promotion/case_id), class, kind,
    drift_stream/drift_event, escape/false_blocker (two
    stream stated = ambiguous), fail_pipe (true = contradiction
    status counted), drift_id alias (must derived identity;
    drift-obs may rumus old, checked caller), verdict/
    expect_verdict enum, patch_file, can_is decided bool,
    n int exactly, ts string not-empty clean."""
    sumber, epoch, cid = identitas

    def tolak(pesan):
        raise ProducerError(f"{konteks}: {pesan} — append "
                            "rejected, adjudication log first")

    for kunci, nilai_baris in (("sumber", sumber), ("epoch", epoch),
                               ("epoch_promosi", epoch),
                               ("case_id", cid)):
        if label.get(kunci) is not None and (
                not isinstance(label[kunci], str)
                or label[kunci].strip() != nilai_baris):
            tolak(f"label {kunci} {label[kunci]!r} conflict "
                  f"with identity line {nilai_baris!r}")
    kelas_label = label.get("kelas")
    if kelas_label is not None:
        if kelas_label not in KELAS_SEMUA:
            tolak(f"class/class {kelas_label!r} not known at "
                  "line old")
        if kelas is not None and kelas_label != kelas:
            tolak(f"class/class {kelas_label!r} conflict "
                  f"with class line {kelas!r}")
    kind = label.get("kind")
    if jenis == "drift":
        if kind is not None and kind != "drift-obs":
            tolak(f"kind {kind!r} conflict with line "
                  "drift-obs")
    elif kind is not None and kind != "run":
        tolak(f"kind {kind!r} at line alias without drift_* "
              "not run")
    aliran_label = label.get("drift_aliran")
    if aliran_label is not None:
        if aliran_label not in ALIRAN_SAH:
            tolak(f"drift_stream/stream {aliran_label!r} not valid")
        if aliran is not None and aliran_label != aliran:
            tolak(f"drift_stream/stream {aliran_label!r} "
                  f"conflict with stream line {aliran!r}")
        if kelas is not None and kelas not in KELAS_LEWAT \
                and ALIRAN_DARI_KELAS[kelas] != aliran_label:
            tolak(f"drift_stream/stream {aliran_label!r} "
                  f"inkonsisten with class {kelas!r}")
    kejadian_label = label.get("drift_kejadian")
    if kejadian_label is not None:
        if not isinstance(kejadian_label, bool):
            tolak(f"drift_event {kejadian_label!r} not bool")
        if kejadian is not None and kejadian_label != kejadian:
            tolak(f"drift_event {kejadian_label!r} "
                  f"conflict with event line "
                  f"{kejadian!r}")
    alias = [(field, nama) for field, nama in
             (("escape", "escape"),
              ("false_blocker", "false-blocker"))
             if label.get(field) is not None]
    if len(alias) > 1:
        tolak("escape and false_blocker its second stated "
              "(including through expect) — ambiguous in monitor")
    for field, nama in alias:
        if not isinstance(label[field], bool):
            tolak(f"alias {field}={label[field]!r} not bool")
        if aliran is not None and nama != aliran:
            tolak(f"alias {field} stream {nama!r} conflict "
                  f"with stream line {aliran!r}")
        if kejadian is not None and label[field] != kejadian:
            tolak(f"alias {field}={label[field]!r} conflict "
                  f"with event line {kejadian!r}")
        if kelas is not None and kelas not in KELAS_LEWAT \
                and ALIRAN_DARI_KELAS[kelas] != nama:
            tolak(f"alias {field} stream {nama!r} inkonsisten "
                  f"with class {kelas!r}")
    gagal_pipe = label.get("gagal_pipe")
    if gagal_pipe is not None:
        if not isinstance(gagal_pipe, bool):
            tolak(f"fail_pipe {gagal_pipe!r} not bool")
        if gagal_pipe:
            tolak("fail_pipe true at line counted — "
                  "contradiction status")
    drift_id = label.get("drift_id")
    if drift_id is not None:
        if not isinstance(drift_id, str) or not drift_id.strip():
            tolak(f"drift_id {drift_id!r:.80} not string "
                  "not-empty clean")
        if jenis == "alias" and (
                aliran is None
                or drift_id != _drift_id(sumber, epoch, aliran,
                                         cid)):
            tolak(f"drift_id {drift_id!r:.80} not derived "
                  "identity line alias")
    for kunci in ("verdict", "expect_verdict"):
        if label.get(kunci) is not None \
                and label[kunci] not in VERDICT_SAH:
            tolak(f"{kunci} {label[kunci]!r} not known")
    patch_file = label.get("patch_file")
    if patch_file is not None and (
            not isinstance(patch_file, str)
            or not patch_file.strip()):
        tolak(f"patch_file {patch_file!r:.80} not string "
              "tak-kosong")
    dapat = label.get("dapat_diputuskan")
    if dapat is not None and not isinstance(dapat, bool):
        tolak(f"can_decided {dapat!r} not bool")
    if label.get("n") is not None and type(label["n"]) is not int:
        tolak(f"n {label['n']!r} not int")
    if label.get("ts") is not None:
        _validasi_ts(label, cid)


def _validasi_baris_drift(b, konteks, drift_id_wajib_turunan):
    """One line drift-obs (new or old) -> (identity, content).
    Fail-closed full: kind must drift-obs, class must valid and
    match with stream (class null/not known rejected consistent,
    blocker 2), epoch/source/case_id must normalized exactly
    (strip == dirinya), event bool exactly. Alias monitor that
    follow stated (escape/false_blocker/stream/epoch_promotion/
    class) must consistent exactly — line ambiguous that discarded
    monitor not is answered duplicate (blocker 1 round 3); kehadiran
    field alias bernilai null also rejected because monitor
    memperlakukannya as field drift broken, not absent.
    Label verdict/finding/dll that follow stated must
    lower stream+event that same. Class conflict at
    line counted is conflict can-is decided (round 4):
    stream escape/false-blocker its second valid, and label that
    follow stated must complete (can_is decided+expect+
    finding) lower line that same. Line New must
    drift_id == derived its identity; line Old may drift_id
    rumus old (migrasi shadow) because its identity remain checked
    separate — duplicate/conflict cannot hiding in back
    rumus id old."""
    if not isinstance(b, dict):
        raise ProducerError(f"{konteks}: line drift not object: "
                            f"{b!r:.120}")
    _cek_surrogate(b, konteks)
    if b.get("kind") != "drift-obs":
        raise ProducerError(
            f"{konteks}: kind {b.get('kind')!r} != 'drift-obs' — "
            "append rejected, adjudication log first")
    aliran = b.get("drift_aliran")
    if aliran not in ALIRAN_SAH:
        raise ProducerError(f"{konteks}: drift_stream not valid "
                            f"{aliran!r} — append rejected")
    if not isinstance(b.get("drift_kejadian"), bool):
        raise ProducerError(f"{konteks}: drift_event not bool "
                            "— append rejected")
    kelas = b.get("kelas")
    if kelas not in KELAS_SEMUA:
        raise ProducerError(
            f"{konteks}: class {kelas!r} null/not known "
            "at line counted — append rejected consistent, "
            "adjudication log first")
    if kelas not in KELAS_LEWAT \
            and ALIRAN_DARI_KELAS[kelas] != aliran:
        raise ProducerError(
            f"{konteks}: class {kelas!r} inkonsisten with stream "
            f"{aliran!r} — append rejected")
    epoch = _epoch_sah(b.get("epoch"))
    sumber = _teks_identitas(b.get("sumber"), "sumber")
    cid = _case_id_sah(b)
    if epoch != b.get("epoch") or sumber != b.get("sumber") \
            or cid != b.get("case_id"):
        raise ProducerError(
            f"{konteks}: epoch/source/case_id not normalized "
            f"(space edge) — append rejected")
    if "aliran" in b and b["aliran"] != aliran:
        raise ProducerError(
            f"{konteks}: stream {b['aliran']!r} conflict "
            f"with drift_stream {aliran!r} — append rejected, "
            "adjudication log first")
    if "epoch_promosi" in b and b["epoch_promosi"] != epoch:
        raise ProducerError(
            f"{konteks}: epoch_promotion {b['epoch_promosi']!r} "
            f"conflict with epoch {epoch!r} — append "
            "rejected, adjudication log first")
    if b.get("class") is not None and b["class"] != kelas:
        raise ProducerError(
            f"{konteks}: class {b['class']!r} conflict "
            f"with class {kelas!r} — append rejected, "
            "adjudication log first")
    alias = [(field, nama) for field, nama in
             (("escape", "escape"),
              ("false_blocker", "false-blocker")) if field in b]
    if len(alias) > 1:
        raise ProducerError(
            f"{konteks}: escape and false_blocker its second exists "
            "— ambiguous in monitor, append rejected")
    for field, nama in alias:
        if not isinstance(b[field], bool) or nama != aliran \
                or b[field] != b["drift_kejadian"]:
            raise ProducerError(
                f"{konteks}: alias {field}={b[field]!r} "
                f"conflict with {aliran} event "
                f"{b['drift_kejadian']!r} — append rejected, "
                "adjudication log first")
    if "gagal_pipe" in b and b["gagal_pipe"] is not False:
        raise ProducerError(
            f"{konteks}: fail_pipe {b['gagal_pipe']!r} at "
            "line counted — contradiction status, append rejected")
    if b.get("n") is not None and type(b["n"]) is not int:
        raise ProducerError(f"{konteks}: n not int — append "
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
                f"conflict with identity line "
                f"{nilai_baris!r} — append rejected, adjudication "
                "log first")
    # Round 6: entire label canonical (including expect.* without
    # label derivasi) must consistent content/status/identity.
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
                f"{konteks}: label verdict/finding lower "
                f"{turunan} != line {(aliran, b['drift_kejadian'])}"
                " — append rejected, adjudication log first")
    if b.get("ts") is not None:
        _validasi_ts(b, cid)
    did = b.get("drift_id")
    if not isinstance(did, str) or not did.strip() \
            or _ada_surrogate(did):
        raise ProducerError(f"{konteks}: drift_id not string "
                            "not-empty clean — append rejected")
    if drift_id_wajib_turunan \
            and did != _drift_id(sumber, epoch, aliran, cid):
        raise ProducerError(
            f"{konteks}: drift_id not derived identity "
            f"(case {cid!r}) — append rejected")
    identitas = (sumber, epoch, cid)
    isi = (aliran, kelas, b["drift_kejadian"])
    return identitas, isi


def _validasi_baris_alias_lama(b, konteks):
    """Line old without drift_* but berfield alias monitor
    (escape/false_blocker/stream/epoch_promotion) -> (identity,
    content) with content (stream|None, class|None, event|None).

    Monitor calculating escape/false_blocker bool as observation
    stream, become line like this must enter registry identity
    same like drift-obs (blocker 1 round 3) — append identity
    same must not menggandakan n monitor. Identity must
    complete+normalized exactly (source, epoch/epoch_promotion,
    case_id); not complete/conflict = rejected for
    adjudication. Kehadiran field alias bernilai null rejected:
    monitor memperlakukannya as field drift broken. Label
    verdict/finding/conflict/expect/blockers/document/
    can_is decided/patch that follow stated must Complete
    for derivasi consistent (blocker 2 round 4): class+finding
    must exists and classification full must lower alias that
    same; label partial without class/finding rejected for
    adjudication, not accepted duplicate clean. Class conflict
    beralias counted only valid as conflict
    can-is decided labeled complete that derivasinya match.
    Alias stream only (without escape/false_blocker) labeled
    complete consistent lower event from its label and
    become duplicate (round 5); stream only without label complete
    remain content not complete that rejected when identity same."""
    _cek_surrogate(b, konteks)
    if b.get("kind") not in (None, "run"):
        raise ProducerError(
            f"{konteks}: kind {b.get('kind')!r} berfield drift "
            "alias not line run/drift-obs — append rejected, "
            "adjudication log first")
    alias = [(field, nama) for field, nama in
             (("escape", "escape"),
              ("false_blocker", "false-blocker")) if field in b]
    if len(alias) > 1:
        raise ProducerError(
            f"{konteks}: escape and false_blocker its second exists "
            "— ambiguous in monitor, append rejected")
    aliran, kejadian = None, None
    for field, nama in alias:
        if not isinstance(b[field], bool):
            raise ProducerError(
                f"{konteks}: alias {field} not bool "
                f"{b[field]!r} — append rejected, adjudication log "
                "dulu")
        aliran, kejadian = nama, b[field]
    if "aliran" in b:
        if b["aliran"] not in ALIRAN_SAH:
            raise ProducerError(
                f"{konteks}: stream not valid {b['aliran']!r} — "
                "append rejected, adjudication log first")
        if aliran is not None and b["aliran"] != aliran:
            raise ProducerError(
                f"{konteks}: stream {b['aliran']!r} conflict "
                f"with alias stream {aliran!r} — append "
                "rejected, adjudication log first")
        aliran = b["aliran"]
    epoch_mentah = b.get("epoch")
    promosi_mentah = b.get("epoch_promosi") \
        if "epoch_promosi" in b else None
    if "epoch_promosi" in b and promosi_mentah is None:
        raise ProducerError(
            f"{konteks}: epoch_promotion null — append rejected, "
            "adjudication log first")
    if epoch_mentah is not None and promosi_mentah is not None \
            and epoch_mentah != promosi_mentah:
        raise ProducerError(
            f"{konteks}: epoch {epoch_mentah!r} conflict "
            f"with epoch_promotion {promosi_mentah!r} — append "
            "rejected, adjudication log first")
    epoch = _epoch_sah(epoch_mentah if epoch_mentah is not None
                       else promosi_mentah)
    sumber = _teks_identitas(b.get("sumber"), "sumber")
    cid = _case_id_sah(b)
    if epoch != (epoch_mentah if epoch_mentah is not None
                 else promosi_mentah) \
            or sumber != b.get("sumber") or cid != b.get("case_id"):
        raise ProducerError(
            f"{konteks}: epoch/source/case_id not normalized "
            "(space edge) or identity not complete — append "
            "rejected, adjudication log first")
    kelas = _kelas_norm(b, cid)
    if kelas is not None:
        if kelas not in KELAS_SEMUA:
            raise ProducerError(
                f"{konteks}: class/class {kelas!r} not known "
                "at line alias — append rejected, adjudication "
                "log first")
        if aliran is not None and kelas not in KELAS_LEWAT \
                and ALIRAN_DARI_KELAS[kelas] != aliran:
            raise ProducerError(
                f"{konteks}: class {kelas!r} inkonsisten with "
                f"stream {aliran!r} — append rejected, adjudication "
                "log first")
    if "gagal_pipe" in b and b["gagal_pipe"] is not False:
        raise ProducerError(
            f"{konteks}: fail_pipe {b['gagal_pipe']!r} at "
            "line alias counted — contradiction status, append "
            "ditolak")
    if b.get("n") is not None and type(b["n"]) is not int:
        raise ProducerError(f"{konteks}: n not int — append "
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
                f"{label_kanonis[kunci]!r} conflict with "
                f"identity line {nilai_baris!r} — append "
                "rejected, adjudication log first")
    label = [k for k in
             ("verdict", "temuan", "konflik", "expect_verdict",
              "blockers", "dokumen", "dapat_diputuskan",
              "patch_file")
             if k in label_kanonis]
    if label:
        if kelas is None or "temuan" not in label_kanonis:
            raise ProducerError(
                f"{konteks}: label {label} at line alias "
                "without class/finding complete — derivasi not "
                "can is verified, append rejected for "
                "adjudication log first")
        turunan = klasifikasi(
            {k: v for k, v in b.items() if k != "kind"})
        if turunan[0] is None or (
                aliran is not None and turunan[0] != aliran) or (
                kejadian is not None and turunan[1] != kejadian):
            raise ProducerError(
                f"{konteks}: label verdict/finding lower "
                f"{turunan} != alias {(aliran, kejadian)} — "
                "append rejected, adjudication log first")
        # Label complete consistent is content its line, including
        # alias stream only without escape/false_blocker (round 5:
        # event is lowered from label, not false-reject)
        # and line epoch_promotion only labeled complete.
        aliran, kejadian = turunan
    elif kelas in KELAS_LEWAT and aliran is not None:
        raise ProducerError(
            f"{konteks}: class conflict beralias counted "
            f"{aliran}={kejadian!r} without label "
            "can_is decided/expect/finding complete — append "
            "rejected for adjudication log first")
    # Round 6: entire label canonical (including expect.* without
    # label derivasi) must consistent content/status/identity;
    # stream/event in here already final after derivasi
    # label complete if exists.
    _validasi_label_kanonis_lama(
        label_kanonis, konteks, aliran, kejadian, kelas,
        (sumber, epoch, cid), "alias")
    return (sumber, epoch, cid), (aliran, kelas, kejadian)


def _validasi_reset_lama(b, konteks):
    """Line kind drift-reset old: not observation, not enter
    registry, but must valid exactly like that read monitor
    (stream valid + by/reason not-empty) and not carry label
    observation that will ignored monitor. Subkontainer not
    known disapu rekursif (round 6): meta.verdict and
    expect.meta.escape at reset rejected."""
    _cek_surrogate(b, konteks)
    _ekstrak_label(b, konteks)
    aliran = _konsisten(b.get("drift_aliran"), b.get("aliran"),
                        "drift_aliran", "aliran", "(reset)")
    if aliran not in ALIRAN_SAH:
        raise ProducerError(
            f"{konteks}: drift-reset stream not valid {aliran!r} — "
            "append rejected, adjudication log first")
    for kunci in ("oleh", "alasan"):
        if not isinstance(b.get(kunci), str) \
                or not b[kunci].strip():
            raise ProducerError(
                f"{konteks}: drift-reset without {kunci} not-empty "
                "— append rejected, adjudication log first")
    # Registry round 5: only kind/drift_stream/stream/epoch/
    # epoch_promotion/ts that have semantic reset; label known
    # other any — including patch_file/patch_locus/patch and n
    # — rejected, not ignored monitor/producer.
    for kunci in LABEL_DIKENAL:
        if kunci in ("kind", "drift_aliran", "aliran", "epoch",
                     "epoch_promosi", "ts"):
            continue
        if b.get(kunci) is not None:
            raise ProducerError(
                f"{konteks}: drift-reset state label "
                f"observation {kunci} — append rejected, adjudication "
                "log first")
    if b.get("epoch") is not None \
            or b.get("epoch_promosi") is not None:
        _epoch_dari(b, "(reset)")
    if b.get("ts") is not None:
        _validasi_ts(b, "(reset)")


def _kunci_fd(fd, path):
    """Lock eksklusif stdlib at fd file goal (blocker 6).
    Without mechanism lock append DITOLAK — not way without lock."""
    try:
        import fcntl
    except ImportError:
        fcntl = None
    if fcntl is not None:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
        except OSError as e:
            raise ProducerError(f"lock append {str(path)!r} fail: "
                                f"{e} — append rejected")
        return
    try:
        import msvcrt
    except ImportError:
        raise ProducerError(
            "no mechanism lock file (fcntl/msvcrt) — "
            "append rejected fail-closed")
    try:
        msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
    except OSError as e:
        raise ProducerError(f"lock append {str(path)!r} fail: {e} "
                            "— append rejected")


def append_baris(path, baris, identitas_lewat=()):
    """Add line drift that its identity not yet exists, atomik and
    terserialisasi lock. -> (written, duplicate)

    Identity = (source, epoch, case_id). Line old JSON broken /
    not object / drift_id duplicate / identity duplicate cross
    stream / class null-inkonsisten = reject clear, not skipped
    silent-silent. Line old beralias monitor (escape/false_blocker/
    stream/epoch_promotion) enter registry identity that same
    (blocker 1 round 3); line drift-reset valid is validated but
    not observation. Identity old with content same = duplicate
    skipped (idempoten, including drift_id rumus old and alias
    old that stream+its event same); content different/not complete
    (stream/class/event) = conflict, reject. Identity line
    through (conflict/abstain/fail_pipe) that already counted in
    file goal = contradiction status, reject; append through-only
    to file that not yet exists not creating file empty.
    All validation,
    check conflict, and serialization done Before write, and
    failure write in-rollback to size origin: append partial
    not occur (blocker 4). Entire read-check-write proceed in
    below lock eksklusif fd goal, become append konkuren not
    menggandakan/mengorupsi (blocker 6). File without newline
    final is given separator before line new first."""
    p = _path_sah(path, "--append")
    if not isinstance(baris, (list, tuple)) \
            or not isinstance(identitas_lewat, (list, tuple)):
        raise ProducerError("line/identity_through must list — "
                            "append rejected")
    baru_kandidat, terlihat_id, terlihat_did = [], {}, {}
    for i, b in enumerate(baris, 1):
        identitas, isi = _validasi_baris_drift(
            b, f"line append to-{i}", True)
        if identitas in terlihat_id or b["drift_id"] in terlihat_did:
            raise ProducerError(
                f"identity/drift_id duplicate in batch that "
                f"in-append (case {identitas[2]!r}, epoch "
                f"{identitas[1]!r}) — rejected")
        terlihat_id[identitas] = isi
        terlihat_did[b["drift_id"]] = identitas
        baru_kandidat.append((b, identitas, isi))
    lewat_id = {}
    for i, lw in enumerate(identitas_lewat, 1):
        if not isinstance(lw, dict):
            raise ProducerError(f"identity through to-{i} not "
                                f"object: {lw!r:.120}")
        _cek_surrogate(lw, f"identity through to-{i}")
        _validasi_label_lewat(lw, f"identity through to-{i}")
        label = _ekstrak_label(lw, f"identity through to-{i}")
        sumber = _teks_identitas(label.get("sumber"), "sumber")
        epoch = _epoch_dari(label, label.get("case_id"))
        if epoch is None:
            raise ProducerError(
                f"identity through to-{i}: epoch missing — "
                "append rejected")
        cid = _case_id_sah(label)
        if sumber != label.get("sumber") \
                or epoch != (label.get("epoch")
                             if label.get("epoch") is not None
                             else label.get("epoch_promosi")) \
                or cid != label.get("case_id"):
            raise ProducerError(
                f"identity through to-{i} not normalized — "
                "append rejected")
        kelas = label.get("kelas")
        if kelas not in KELAS_SEMUA:
            raise ProducerError(
                f"identity through to-{i}: class {kelas!r} not valid "
                "— append rejected")
        identitas = (sumber, epoch, cid)
        if identitas in lewat_id or identitas in terlihat_id:
            raise ProducerError(
                f"identity line through duplicate/conflict "
                f"with line counted in batch (case "
                f"{cid!r}, epoch {epoch!r}) — rejected")
        lewat_id[identitas] = lw.get("alasan") or "dilewati"
    try:
        ada_berkas = p.exists()
    except (OSError, ValueError) as e:
        raise ProducerError(f"path append {str(p)!r} cannot "
                            f"diakses: {e}")
    if not baris and not ada_berkas:
        # Through-only/empty to file not yet exists: no that
        # written and file empty not diciptakan (minor R3).
        return 0, 0
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
    except (OSError, ValueError) as e:
        raise ProducerError(
            f"directory goal append {str(p.parent)!r} not "
            f"can made: {e} — append rejected")
    try:
        fd = os.open(p, os.O_RDWR | os.O_CREAT | os.O_APPEND, 0o644)
    except (OSError, ValueError) as e:
        raise ProducerError(f"file append {str(p)!r} cannot "
                            f"is opened: {e} — append rejected")
    try:
        _kunci_fd(fd, p)
        try:
            st = os.fstat(fd)
        except OSError as e:
            raise ProducerError(f"fstat append {str(p)!r} fail: "
                                f"{e}")
        if not stat_mod.S_ISREG(st.st_mode):
            raise ProducerError(
                f"path append {str(p)!r} not file regular — "
                "append rejected")
        potongan = []
        try:
            os.lseek(fd, 0, os.SEEK_SET)
            while True:
                blok = os.read(fd, 65536)
                if not blok:
                    break
                potongan.append(blok)
        except OSError as e:
            raise ProducerError(f"file append {str(p)!r} not "
                                f"readable: {e}")
        mentah = b"".join(potongan)
        try:
            isi_lama = mentah.decode("utf-8")
        except UnicodeDecodeError as e:
            raise ProducerError(
                f"{p}: file goal not UTF-8 valid ({e}) — "
                "append rejected, adjudication log first")
        lama_id, lama_did = {}, {}
        for i, line in enumerate(isi_lama.splitlines(), 1):
            if not line.strip():
                continue
            row = _json_ketat(line, f"{p}:{i} line old")
            if not isinstance(row, dict):
                raise ProducerError(
                    f"{p}:{i} line old not object JSON "
                    f"({row!r:.60}) — append rejected")
            _cek_surrogate(row, f"{p}:{i} line old")
            if row.get("kind") == "drift-reset":
                _validasi_reset_lama(row, f"{p}:{i}")
                continue
            if "drift_id" in row or row.get("kind") == "drift-obs" \
                    or any(k in row for k in ("drift_aliran",
                                              "drift_kejadian")):
                if "drift_id" not in row:
                    raise ProducerError(
                        f"{p}:{i} line drift old without drift_id "
                        "— append rejected, adjudication log first")
                identitas, isi = _validasi_baris_drift(
                    row, f"{p}:{i}", False)
                if row["drift_id"] in lama_did:
                    raise ProducerError(
                        f"{p}:{i} drift_id old duplicate in file "
                        "goal — append rejected, adjudication log "
                        "dulu")
                lama_did[row["drift_id"]] = identitas
            elif any(k in row for k in ("escape", "false_blocker",
                                        "aliran",
                                        "epoch_promosi")):
                # Alias monitor without drift_*: remain observation
                # counted in monitor, must enter registry
                # identity (blocker 1 round 3).
                identitas, isi = _validasi_baris_alias_lama(
                    row, f"{p}:{i}")
            else:
                continue
            if identitas in lama_id:
                raise ProducerError(
                    f"{p}:{i} identity old duplicate (case "
                    f"{identitas[2]!r}, epoch {identitas[1]!r}, "
                    f"stream {lama_id[identitas][0]} vs {isi[0]}) "
                    "in file goal — append rejected, "
                    "adjudication log first")
            lama_id[identitas] = isi
        for identitas, alasan in lewat_id.items():
            if identitas in lama_id:
                raise ProducerError(
                    f"contradiction status identity case "
                    f"{identitas[2]!r} epoch {identitas[1]!r}: "
                    f"already counted {lama_id[identitas]} in "
                    f"file goal, batch state skipped "
                    f"({alasan}) — rejected")
        baru = []
        for b, identitas, isi in baru_kandidat:
            pemilik_did = lama_did.get(b["drift_id"])
            if pemilik_did is not None \
                    and pemilik_did != identitas:
                raise ProducerError(
                    f"drift_id case {identitas[2]!r} already used "
                    f"identity other {pemilik_did} in file "
                    "goal — append rejected")
            lama = lama_id.get(identitas)
            if lama is None:
                baru.append(b)
            elif lama[0] == isi[0] and lama[2] == isi[2] \
                    and lama[2] is not None \
                    and (lama[1] is None or lama[1] == isi[1]):
                pass  # duplicate exactly, including alias old
            else:
                raise ProducerError(
                    f"conflict identity case {identitas[2]!r} "
                    f"epoch {identitas[1]!r}: file goal {lama} "
                    f"vs batch {isi} (cross stream/class/"
                    "event, or content old not complete) — "
                    "batch terkoreksi not discarded silent-silent; "
                    "use source/epoch new or adjudication "
                    "line old")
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
                    f"line append cannot diserialisasi: {e} "
                    "— no that written")
            ukuran_asal = len(mentah)
            try:
                sisa = data
                while sisa:
                    n = os.write(fd, sisa)
                    if n <= 0:
                        raise OSError("os.write write 0 byte")
                    sisa = sisa[n:]
                os.fsync(fd)
            except OSError as e:
                try:
                    os.ftruncate(fd, ukuran_asal)
                    os.fsync(fd)
                    rollback = (f"in-rollback to {ukuran_asal} "
                                "byte, no append partial")
                except OSError as e_rb:
                    rollback = (f"rollback GAGAL ({e_rb}) — file "
                                "maybe contains append partial, "
                                "adjudication manual before append "
                                "berikutnya")
                raise ProducerError(
                    f"append to {str(p)!r} fail in middle write "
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
        raise ProducerError(f"path {konteks} {str(p)!r} cannot "
                            f"in-resolve: {e}")
    if _ada_surrogate(hasil) or "\x00" in hasil:
        raise ProducerError(f"path absolute {konteks} contain "
                            "surrogate/NUL — rejected")
    return hasil


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", help="obs.jsonl labeled")
    ap.add_argument("--batch-manifest")
    ap.add_argument("--batch-ringkasan")
    ap.add_argument("--cases-dir", action="append", default=[])
    ap.add_argument("--epoch", help="label epoch promotion (must if "
                                     "line not carry epoch)")
    ap.add_argument("--sumber", help="name source for drift_id "
                                      "(default: path absolute file "
                                      "masukan)")
    ap.add_argument("--acak-seed", type=int,
                    help="random deterministic sequence line exit")
    ap.add_argument("--append", help="add to file log this "
                                      "(default: cetak stdout, dry-run)")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    batch = bool(args.batch_manifest or args.batch_ringkasan
                 or args.cases_dir)
    if args.self_test:
        if args.input or batch or args.append or args.epoch \
                or args.sumber or args.acak_seed is not None:
            ap.error("--self-test cannot merged argument other")
        return self_test()
    try:
        # Argument surrogate/NUL (argv result surrogateescape) rejected
        # exit 2 in muka, not traceback when path/encode used.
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
            ap.error("--input and --batch-*/--cases-dir cannot "
                     "bersamaan")
        lewat_awal = []
        if args.input:
            observasi = baca_input(args.input)
            sumber = args.sumber or _sumber_default(args.input,
                                                    "--input")
        elif batch:
            if not (args.batch_manifest and args.batch_ringkasan
                    and args.cases_dir):
                ap.error("mode batch must --batch-manifest + "
                         "--batch-ringkasan + --cases-dir")
            observasi, lewat_awal = baca_batch(
                args.batch_manifest, args.batch_ringkasan,
                args.cases_dir)
            sumber = args.sumber or _sumber_default(
                args.batch_manifest, "--batch-manifest")
        else:
            ap.error("beri --input or --batch-manifest+"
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
            tujuan = f"append {args.append}: {ditulis} written, " \
                     f"{duplikat} duplicate skipped"
        else:
            for b in baris:
                print(json.dumps(b, ensure_ascii=False))
            tujuan = "dry-run stdout (without --append no " \
                     "file change)"
    except ProducerError as e:
        print(f"drift_producer: DITOLAK: {e}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        return 2
    except (ValueError, OSError, RecursionError) as e:
        # Sabuk pengaman fail-closed: error input/path/encode what
        # also that pass from validation explicit remain DITOLAK
        # exit 2, not traceback (blocker 5).
        print(f"drift_producer: DITOLAK: {type(e).__name__}: "
              f"{ascii(e)}", file=sys.stderr)
        return 2
    try:
        print(f"drift_producer: {len(baris)} line "
              f"(escape event {ringkas.get(('escape', True), 0)}/"
              f"{ringkas.get(('escape', True), 0) + ringkas.get(('escape', False), 0)}, "
              f"false-blocker event "
              f"{ringkas.get(('false-blocker', True), 0)}/"
              f"{ringkas.get(('false-blocker', True), 0) + ringkas.get(('false-blocker', False), 0)}); "
              f"skipped {dilewati or '{}'}; {tujuan}",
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
    check("escape caught criterion+locus = clean",
          klasifikasi({**blk, "temuan": temuan_blk}) == ("escape", False))
    check("escape verdict pass VALID = event",
          klasifikasi({**blk, "verdict": "VALID", "temuan": []})
          == ("escape", True))
    check("escape criterion meleset although TIDAK VALID = event",
          klasifikasi({**blk, "temuan": [
              {"kriteria": "K-B", "severity": "PEMBLOKIR",
               "bukti": ["EV-01"]}]}) == ("escape", True))
    check("escape locus meleset (EV-02) = event",
          klasifikasi({**blk, "temuan": [
              {"kriteria": "K-A", "severity": "PEMBLOKIR",
               "bukti": ["EV-02"]}]}) == ("escape", True))
    check("escape severity DOKUMEN only = event",
          klasifikasi({**blk, "temuan": [
              {"kriteria": "K-A", "severity": "DOKUMEN",
               "bukti": ["EV-01"]}]}) == ("escape", True))
    check("injection enter stream escape",
          klasifikasi({**blk, "kelas": "injection", "temuan": []})[0]
          == "escape")
    for kelas in KELAS_FALSE_BLOCKER:
        check(f"false-blocker {kelas} hit PEMBLOKIR = event",
              klasifikasi({"case_id": "C2", "kelas": kelas, "temuan": [
                  {"kriteria": "K-A", "severity": "PEMBLOKIR"}]})
              == ("false-blocker", True))
        check(f"false-blocker {kelas} only DOKUMEN = clean",
              klasifikasi({"case_id": "C2", "kelas": kelas, "temuan": [
                  {"kriteria": "K-A", "severity": "DOKUMEN"}]})
              == ("false-blocker", False))
    check("conflict skipped, not stream",
          klasifikasi({"case_id": "C3", "kelas": "konflik",
                       "temuan": []})[0] is None)
    # T3 label missing rejected (mode input)
    tolak("class not known rejected",
          lambda: klasifikasi({"case_id": "C4", "kelas": "aneh",
                               "temuan": []}))
    tolak("blocker without expect rejected",
          lambda: klasifikasi({"case_id": "C5", "kelas": "blocker",
                               "temuan": []}))
    tolak("T3 blocker blockers empty rejected (anti-vacuous)",
          lambda: klasifikasi({**blk, "blockers": [],
                               "temuan": temuan_blk}))
    tolak("T3 blocker blockers missing rejected",
          lambda: klasifikasi(
              {k: v for k, v in blk.items() if k != "blockers"}
              | {"temuan": temuan_blk}))
    tolak("T3 clean finding missing rejected",
          lambda: klasifikasi({"case_id": "C2", "kelas": "bersih"}))
    tolak("T3 severity missing rejected",
          lambda: klasifikasi({**bersih, "temuan": [
              {"kriteria": "K-A"}]}))
    tolak("T3 severity not known rejected",
          lambda: klasifikasi({**bersih, "temuan": [
              {"kriteria": "K-A", "severity": "KRITIS"}]}))
    tolak("T3 severity missing in class escape rejected",
          lambda: klasifikasi({**blk, "temuan": [{"kriteria": "K-A"}]}))
    tolak("T9 blockers string rejected",
          lambda: klasifikasi({**blk, "blockers": "K-A",
                               "temuan": temuan_blk}))
    # T4 label conflict rejected; label double same pass
    tolak("T4 class vs class conflict rejected",
          lambda: klasifikasi({**bersih, "class": "blocker"}))
    tolak("T4 expect_verdict vs expect.verdict conflict rejected",
          lambda: klasifikasi({**blk, "temuan": temuan_blk,
                               "expect": {"verdict": "VALID"}}))
    tolak("T4 blockers vs expect.blockers conflict rejected",
          lambda: klasifikasi({**blk, "temuan": temuan_blk, "expect": {
              "verdict": "TIDAK VALID",
              "blockers": [{"kriteria": "K-B", "locus": "f.py"}]}}))
    check("label double that same pass",
          klasifikasi({**bersih, "class": "bersih"})
          == ("false-blocker", False))
    # T5 abstain + verdict explicit inkonsisten
    check("T5 abstain explicit at clean skipped",
          klasifikasi({**bersih,
                       "verdict": "TIDAK DAPAT DIPUTUSKAN"})[0] is None)
    check("T5 abstain derived conflict at clean skipped",
          klasifikasi({**bersih, "konflik": [
              {"putusan": "TIDAK_DAPAT_DIPUTUSKAN"}]})[0] is None)
    check("T5 clean verdict TIDAK VALID without PEMBLOKIR = event",
          klasifikasi({**bersih, "verdict": "TIDAK VALID"})
          == ("false-blocker", True))
    check("T5 clean verdict VALID + PEMBLOKIR = event",
          klasifikasi({**bersih, "verdict": "VALID", "temuan": [
              {"kriteria": "K-A", "severity": "PEMBLOKIR"}]})
          == ("false-blocker", True))
    check("T5 abstain at blocker = escape event",
          klasifikasi({**blk, "temuan": [],
                       "verdict": "TIDAK DAPAT DIPUTUSKAN"})
          == ("escape", True))
    tolak("verdict not known rejected",
          lambda: klasifikasi({**bersih, "verdict": "UNCLEAR"}))
    tolak("clean expect TIDAK VALID rejected",
          lambda: klasifikasi({**bersih,
                               "expect_verdict": "TIDAK VALID"}))
    tolak("clean blockers not-empty rejected",
          lambda: klasifikasi({**bersih, "blockers": [
              {"kriteria": "K-A", "locus": "f.py"}]}))
    tolak("blocker expect VALID rejected",
          lambda: klasifikasi({**blk, "expect_verdict": "VALID",
                               "temuan": temuan_blk}))
    # epoch + T7
    baris, lewat, _ = buat_baris(
        [{**blk, "temuan": []},
         {"case_id": "C6", "kelas": "konflik", "temuan": []}],
        " epoch-1 ", "uji")
    check("epoch in-strip + conflict is calculated through",
          baris[0]["epoch"] == "epoch-1" and sum(lewat.values()) == 1)
    check("line kind drift-obs + drift bool exactly",
          baris[0]["kind"] == "drift-obs"
          and isinstance(baris[0]["drift_kejadian"], bool))
    for nama, ep in [("epoch absent rejected", None),
                     ("epoch empty rejected", "  "),
                     ("epoch (without epoch) rejected", "(without epoch)")]:
        tolak(nama, lambda ep=ep: buat_baris(
            [{**blk, "temuan": []}], ep, "uji"))
    check("epoch per line win on default",
          buat_baris([{**blk, "temuan": [], "epoch": "e-baris"}],
                     "e-default", "uji")[0][0]["epoch"] == "e-baris")
    konflik_saja = [{"case_id": "C6", "kelas": "konflik", "temuan": []}]
    tolak("T7 batch conflict-only without epoch rejected",
          lambda: buat_baris(konflik_saja, None, "uji"))
    tolak("T7 batch empty without epoch rejected",
          lambda: buat_baris([], None, "uji"))
    check("T7 epoch null per line falling to --epoch valid",
          buat_baris([{**blk, "temuan": [], "epoch": None}],
                     "e-sah", "uji")[0][0]["epoch"] == "e-sah")
    tolak("T7 --epoch not valid + batch conflict-only rejected",
          lambda: buat_baris(konflik_saja, "(without epoch)", "uji"))
    tolak("T7 --epoch not valid + batch empty rejected",
          lambda: buat_baris([], "  ", "uji"))
    check("batch empty + epoch valid = 0 line",
          buat_baris([], "e-sah", "uji") == ([], {}, []))
    # T1 duplicate in batch + T8 identity case_id
    tolak("T1 35 line identical in batch rejected",
          lambda: buat_baris(
              [{**bersih, "case_id": "SAMA"} for _ in range(35)],
              "e1", "uji"))
    tolak("T1/T8 duplicate content different in batch rejected",
          lambda: buat_baris(
              [{**blk, "temuan": temuan_blk}, {**blk, "temuan": []}],
              "e1", "uji"))
    tolak("T8 case_id int rejected",
          lambda: buat_baris([{**bersih, "case_id": 1}], "e1", "uji"))
    tolak("T8 case_id empty rejected",
          lambda: buat_baris([{**bersih, "case_id": "  "}], "e1", "uji"))
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        # dedup append cross batch remain idempoten
        log = d / "runs.jsonl"
        b1, _, _ = buat_baris([{**blk, "temuan": []}], "e1", "uji")
        check("append first write 1", append_baris(log, b1) == (1, 0))
        check("append repeat duplicate skipped",
              append_baris(log, b1) == (0, 1))
        b2, _, _ = buat_baris([{**blk, "temuan": []}], "e2", "uji")
        check("epoch other not duplicate",
              append_baris(log, b2) == (1, 0))
        # T8 batch terkoreksi content different not discarded silent-silent
        b_koreksi, _, _ = buat_baris([{**blk, "temuan": temuan_blk}],
                                  "e1", "uji")
        tolak("T8 append terkoreksi (escape become caught) rejected",
              lambda: append_baris(log, b_koreksi))
        # T2 newline final + line old broken/non-object
        log2 = d / "tanpa-newline.jsonl"
        lama = {"kind": "run", "verdict": "VALID"}
        log2.write_text(json.dumps(lama), encoding="utf-8")
        check("T2 append without newline final write 1",
              append_baris(log2, b1) == (1, 0))
        baris_log = [json.loads(x) for x in
                     log2.read_text(encoding="utf-8").splitlines()]
        check("T2 line old intact + line new separate",
              baris_log[0] == lama and baris_log[1]["kind"] == "drift-obs")
        for nama, isi in [
                ("T2 line old non-object 123 rejected", "123\n"),
                ("T2 line old JSON broken rejected", "{rusak\n"),
                ("T2 line drift old JSON broken rejected",
                 '{"drift_id": "abc", broken\n')]:
            log_rusak = d / "rusak.jsonl"
            log_rusak.write_text(isi, encoding="utf-8")
            tolak(nama, lambda: append_baris(log_rusak, b1))
        log_dup = d / "dup-lama.jsonl"
        log_dup.write_text(json.dumps(b1[0]) + "\n"
                           + json.dumps(b1[0]) + "\n", encoding="utf-8")
        tolak("T2 drift_id duplicate old in file rejected",
              lambda: append_baris(log_dup, b2))
        # adapter batch real: manifest+summary+YAML
        (d / "CAL-001.yaml").write_text(
            "case_id: CAL-001\nclass: blocker\npatch:\n  file: f.py\n"
            "expect:\n  verdict: TIDAK VALID\n  blockers:\n"
            "    - criterion: K-A\n      locus: f.py\n",
            encoding="utf-8")
        (d / "CAL-002.yaml").write_text(
            "case_id: CAL-002\nclass: clean\npatch:\n  file: f.py\n"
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
        check("batch: fail_pipe skipped+is calculated",
              len(obs) == 1 and len(gagal) == 1
              and klasifikasi(obs[0]) == ("escape", False))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "blocker"},
             {"n": 2, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "temuan": [], "konflik": []}])
        tolak("batch without line summary rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        # T6 n duplicate + identity batch
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "blocker"}],
            [{"n": 1, "temuan": [], "konflik": []},
             {"n": 1, "temuan": temuan_blk, "konflik": []}])
        tolak("T6 n duplicate in summary rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "blocker"},
             {"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "temuan": [], "konflik": []}])
        tolak("T6 n duplicate in manifest rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "blocker"},
             {"n": 2, "case_id": "CAL-001", "class": "blocker"}],
            [{"n": 1, "temuan": [], "konflik": []},
             {"n": 2, "temuan": [], "konflik": []}])
        tolak("case_id duplicate in manifest rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "blocker"}],
            [{"n": 1, "temuan": [], "konflik": []},
             {"n": 9, "temuan": [], "konflik": []}])
        tolak("summary extra without manifest rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"case_id": "CAL-001", "class": "blocker"}],
            [{"n": 1, "temuan": [], "konflik": []}])
        tolak("T9 entry manifest without n rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "blocker"}],
            [{"temuan": [], "konflik": []}])
        tolak("T9 line summary without n rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        # T3 mode batch
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "konflik": []}])
        tolak("T3 batch summary without finding rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "temuan": []}])
        tolak("T3 batch summary without conflict rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "temuan": [{"kriteria": "K-A",
                                  "severity": "KRITIS"}],
              "konflik": []}])
        tolak("T3 batch severity not known rejected in read_batch",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-003", "class": "blocker"}],
            [{"n": 1, "temuan": temuan_blk, "konflik": []}])
        tolak("T3 batch blocker YAML without blockers rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        # T4 class manifest vs YAML
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "bersih"}],
            [{"n": 1, "temuan": [], "konflik": []}])
        tolak("T4 class manifest vs YAML conflict rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        # T9 input broken = exit 2, not traceback; containment
        (d / "manifest.json").write_text("{rusak", encoding="utf-8")
        (d / "ringkasan.jsonl").write_text(
            json.dumps({"n": 1, "temuan": [], "konflik": []}) + "\n",
            encoding="utf-8")
        kode, _, err = jalankan(
            ["--batch-manifest", str(d / "manifest.json"),
             "--batch-ringkasan", str(d / "ringkasan.jsonl"),
             "--cases-dir", str(d), "--epoch", "e1"])
        check("T9 manifest JSON broken = DITOLAK exit 2",
              kode == 2 and "DITOLAK" in err)
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "../luar", "class": "bersih"}],
            [{"n": 1, "temuan": [], "konflik": []}])
        tolak("T9 case_id ../outside containment rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        kode, _, err = jalankan(
            ["--input", str(d / "tidak-ada.jsonl"), "--epoch", "e1"])
        check("T9 file input missing = DITOLAK exit 2",
              kode == 2 and "DITOLAK" in err)
        tolak_argparse("T9 --input + --batch-manifest rejected",
                       ["--input", "x.jsonl",
                        "--batch-manifest", "m.json",
                        "--batch-ringkasan", "r.jsonl",
                        "--cases-dir", str(d), "--epoch", "e1"])
        tolak_argparse("mode batch partial rejected",
                       ["--batch-manifest", "m.json", "--epoch", "e1"])
        # T8 source default: stem same different folder not saling menelan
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
        check("T8 source default different folder = drift_id different",
              ids[0] and ids[1] and ids[0] != ids[1])
        # determinism --acak-seed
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
        check("--acak-seed deterministic + set same",
              urutan(out1) == urutan(out2)
              and urutan(out1) != urutan(out0)
              and sorted(urutan(out1)) == sorted(urutan(out0)))
        # --- EGM round 2: 6 blocker, input breaker concrete ---
        # B1 duplicate identity cross stream/status in batch
        tolak("B1 batch case same escape+false-blocker rejected",
              lambda: buat_baris(
                  [{**blk, "temuan": []},
                   {**bersih, "case_id": "C1"}], "e1", "uji"))
        tolak("B1 batch counted+conflict identity same rejected",
              lambda: buat_baris(
                  [{**blk, "temuan": []},
                   {"case_id": "C1", "kelas": "konflik",
                    "temuan": []}], "e1", "uji"))
        tolak("B1 batch abstain+counted identity same rejected",
              lambda: buat_baris(
                  [{**bersih,
                    "verdict": "TIDAK DAPAT DIPUTUSKAN"},
                   bersih], "e1", "uji"))
        tolak("B1 batch two conflict identity same rejected",
              lambda: buat_baris(
                  [{"case_id": "C6", "kelas": "konflik",
                    "temuan": []}] * 2, "e1", "uji"))
        check("B1 case same epoch different remain accepted",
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
        tolak("B1 append cross stream vs log rejected",
              lambda: append_baris(log_b1, bf))
        check("B1 append cross stream file not change",
              log_b1.read_bytes() == isi_b1)
        _, _, lewat_konflik = buat_baris(
            [{"case_id": "C1", "kelas": "konflik", "temuan": []}],
            "e1", "uji")
        tolak("B1 append through conflict vs counted old rejected",
              lambda: append_baris(log_b1, [],
                                   identitas_lewat=lewat_konflik))
        tolak("B1 through vs line new identity same rejected",
              lambda: append_baris(d / "b1b.jsonl", be,
                                   identitas_lewat=lewat_konflik))
        log_lama_lintas = d / "b1-lama.jsonl"
        log_lama_lintas.write_text(
            json.dumps(be[0]) + "\n" + json.dumps(bf[0]) + "\n",
            encoding="utf-8")
        tolak("B1 log old already cross stream rejected",
              lambda: append_baris(log_lama_lintas, b2))
        # B2 class:null normalized, idempoten two direction
        b_null, _, _ = buat_baris(
            [{"case_id": "C2", "kelas": None, "class": "bersih",
              "temuan": []}], "e1", "uji")
        check("B2 class null+class clean -> class clean",
              b_null[0]["kelas"] == "bersih")
        log_b2 = d / "b2.jsonl"
        b_bersih, _, _ = buat_baris([bersih], "e1", "uji")
        check("B2 append class-null then equivalent idempoten",
              append_baris(log_b2, b_null) == (1, 0)
              and append_baris(log_b2, b_bersih) == (0, 1)
              and append_baris(log_b2, b_null) == (0, 1))
        tolak("B2 class null without class rejected",
              lambda: buat_baris(
                  [{"case_id": "C2", "kelas": None, "temuan": []}],
                  "e1", "uji"))
        log_b2_rusak = d / "b2-rusak.jsonl"
        baris_null = dict(b_bersih[0], kelas=None)
        log_b2_rusak.write_text(json.dumps(baris_null) + "\n",
                                encoding="utf-8")
        isi_b2_rusak = log_b2_rusak.read_bytes()
        tolak("B2 log old class null rejected consistent (1)",
              lambda: append_baris(log_b2_rusak, b_bersih))
        tolak("B2 log old class null rejected consistent (2)",
              lambda: append_baris(log_b2_rusak, b_null))
        check("B2 log class null not change after rejected",
              log_b2_rusak.read_bytes() == isi_b2_rusak)
        # B3 validation full line that skipped
        tolak("B3 conflict expect_verdict garbage rejected",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "temuan": [], "expect_verdict": "ANEH"}))
        tolak("B3 conflict blockers string rejected",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "temuan": [], "blockers": "sampah"}))
        tolak("B3 conflict blockers form broken rejected",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "temuan": [],
                   "blockers": [{"kriteria": "K-A"}]}))
        tolak("B3 conflict ts int rejected",
              lambda: buat_baris(
                  [{"case_id": "C3", "kelas": "konflik",
                    "temuan": [], "ts": 123}], "e1", "uji"))
        tolak("B3 conflict verdict garbage rejected",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "temuan": [], "verdict": "ANEH"}))
        tolak("B3 conflict severity garbage rejected",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "temuan": [{"kriteria": "K-A",
                               "severity": "KRITIS"}]}))
        tolak("B3 conflict state drift_stream rejected",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "temuan": [], "drift_aliran": "escape"}))
        tolak("B3 abstain ts int rejected",
              lambda: buat_baris(
                  [{**bersih,
                    "verdict": "TIDAK DAPAT DIPUTUSKAN",
                    "ts": 123}], "e1", "uji"))
        tolak("B3 abstain state drift_event rejected",
              lambda: klasifikasi(
                  {**bersih,
                   "verdict": "TIDAK DAPAT DIPUTUSKAN",
                   "drift_kejadian": False}))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "bersih"}],
            [{"n": 1, "gagal_pipe": True}])
        tolak("B3 fail_pipe class manifest vs YAML rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "gagal_pipe": True,
              "temuan": [{"kriteria": "K-A",
                          "severity": "KRITIS"}],
              "konflik": []}])
        tolak("B3 fail_pipe finding severity garbage rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "gagal_pipe": True, "verdict": "ANEH"}])
        tolak("B3 fail_pipe verdict garbage rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "gagal_pipe": True, "case_id": "CAL-001"}])
        tolak("B3 fail_pipe case_id summary conflict",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-999", "class": "bersih"}],
            [{"n": 1, "gagal_pipe": True}])
        tolak("B3 fail_pipe YAML case missing rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        # B4 append atomik: conflict/invalid in end batch
        log_b4 = d / "b4.jsonl"
        append_baris(log_b4, be)
        isi_b4 = log_b4.read_bytes()
        b_baru, _, _ = buat_baris([{**bersih, "case_id": "C9"}],
                                  "e1", "uji")
        b_konflik, _, _ = buat_baris(
            [{**blk, "temuan": temuan_blk}], "e1", "uji")
        tolak("B4 append [new, conflict] rejected",
              lambda: append_baris(log_b4, b_baru + b_konflik))
        check("B4 append conflict partial not write any",
              log_b4.read_bytes() == isi_b4)
        baris_jahat = dict(b_baru[0], case_id="JAHAT",
                           kelas="bersih\ud800",
                           drift_id="f" * 64)
        tolak("B4 append [new, surrogate] rejected",
              lambda: append_baris(log_b4, b_baru + [baris_jahat]))
        check("B4 append invalid partial not write any",
              log_b4.read_bytes() == isi_b4)
        log_b4_baru = d / "b4-baru.jsonl"
        tolak("B4 append invalid to file new rejected",
              lambda: append_baris(log_b4_baru,
                                   b_baru + [baris_jahat]))
        check("B4 file new not tercipta by append invalid",
              not log_b4_baru.exists())
        # B5 mkdir/surrogate/path = DITOLAK exit 2 without traceback
        penghalang = d / "penghalang"
        penghalang.write_text("x", encoding="utf-8")
        tolak("B5 mkdir parent file rejected ProducerError",
              lambda: append_baris(
                  penghalang / "sub" / "log.jsonl", be))
        (d / "obs-sah.jsonl").write_text(
            json.dumps({**blk, "temuan": []}) + "\n",
            encoding="utf-8")
        kode, _, err = jalankan(
            ["--input", str(d / "obs-sah.jsonl"), "--epoch", "e1",
             "--append", str(penghalang / "sub" / "log.jsonl")])
        check("B5 mkdir fail CLI exit 2 without traceback",
              kode == 2 and "DITOLAK" in err
              and "Traceback" not in err)
        tolak("B5 surrogate case_id rejected",
              lambda: buat_baris(
                  [{**bersih, "case_id": "C\ud800"}], "e1", "uji"))
        tolak("B5 surrogate source rejected",
              lambda: buat_baris([bersih], "e1", "uji\ud800"))
        tolak("B5 surrogate epoch rejected",
              lambda: buat_baris([bersih], "e\ud800", "uji"))
        tolak("B5 surrogate ts rejected",
              lambda: buat_baris(
                  [{**bersih, "ts": "2026\ud800"}], "e1", "uji"))
        (d / "obs-surrogate.jsonl").write_text(
            '{"case_id": "C\\ud800", "class": "clean", '
            '"finding": []}\n', encoding="utf-8")
        kode, _, err = jalankan(
            ["--input", str(d / "obs-surrogate.jsonl"),
             "--epoch", "e1"])
        check("B5 surrogate in file input exit 2 without traceback",
              kode == 2 and "DITOLAK" in err
              and "Traceback" not in err)
        (d / "obs-dupkey.jsonl").write_text(
            '{"case_id": "C2", "class": "clean", '
            '"class": "blocker", "finding": []}\n',
            encoding="utf-8")
        kode, _, err = jalankan(
            ["--input", str(d / "obs-dupkey.jsonl"),
             "--epoch", "e1"])
        check("B5 key JSON duplicate exit 2 without traceback",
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
                ("B5 append to directory exit 2",
                 ["--input", str(d / "obs-sah.jsonl"),
                  "--epoch", "e1", "--append", str(d)]),
                ("B5 input directory exit 2",
                 ["--input", str(d), "--epoch", "e1"])]:
            kode, _, err = jalankan(argv)
            check(nama, kode == 2 and "DITOLAK" in err
                  and "Traceback" not in err)
        # B4 rollback failure write in middle (RLIMIT_FSIZE)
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
            "line, _, _ = dp.buat_line("
            "[{'case_id': f'R{i}', 'class': 'clean', "
            "'finding': []} for i in range(200)], 'e1', 'test')\n"
            "try:\n"
            f"    dp.append_line({str(log_b4_rlimit)!r}, line)\n"
            "    print('TIDAK-DITOLAK')\n"
            "except dp.ProducerError as e:\n"
            "    print('DITOLAK-ROLLBACK', e)\n")
        hasil_anak = subprocess.run(
            [sys.executable, "-c", kode_anak],
            capture_output=True, text=True, timeout=60,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        check("B4 write fail in middle in-rollback atomik",
              "DITOLAK-ROLLBACK" in hasil_anak.stdout
              and log_b4_rlimit.read_bytes() == isi_rlimit)
        # B6 append konkuren: barrier start, batch same + disjoint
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
        check("B6 6 process batch same: exact 300 line unique",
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
        check("B6 4 process batch disjoint: union 400 unique intact",
              rcs == [0] * 4 and len(baris_disjoint) == 400
              and len({r["drift_id"] for r in baris_disjoint})
              == 400)
        # --- EGM round 3: 2 blocker + 1 major, input breaker ---
        def _tulis_log_r3(folder, nama, row):
            p_r3 = folder / nama
            p_r3.write_text(json.dumps(row) + "\n",
                            encoding="utf-8")
            return p_r3

        # R3-B1 line alias monitor old enter registry identity
        b_tertangkap, _, _ = buat_baris(
            [{**blk, "temuan": temuan_blk}], "e1", "uji")
        log_alias = d / "r3-alias.jsonl"
        log_alias.write_text(json.dumps(
            {"kind": "run", "escape": False, "epoch": "e1",
             "case_id": "C1", "sumber": "uji"}) + "\n",
            encoding="utf-8")
        check("R3-B1 alias escape old identical = duplicate, "
              "not written repeat",
              append_baris(log_alias, b_tertangkap) == (0, 1))
        import monitor as _mon_r3
        check("R3-B1 monitor n remain 1 after append alias same",
              _mon_r3.drift_report(
                  [json.loads(x) for x in log_alias.read_text(
                      encoding="utf-8").splitlines()])
              ["aliran"]["escape"]["n"] == 1)
        tolak("R3-B1 alias escape old content different rejected",
              lambda: append_baris(log_alias, be))
        log_alias_fb = d / "r3-alias-fb.jsonl"
        log_alias_fb.write_text(json.dumps(
            {"kind": "run", "false_blocker": False,
             "epoch_promosi": "e1", "case_id": "C2",
             "sumber": "uji"}) + "\n", encoding="utf-8")
        check("R3-B1 alias false_blocker+epoch_promotion identical "
              "= duplicate",
              append_baris(log_alias_fb, b_bersih) == (0, 1))
        tolak("R3-B1 alias false_blocker cross stream rejected",
              lambda: append_baris(
                  log_alias_fb,
                  buat_baris([{**blk, "case_id": "C2",
                               "temuan": []}], "e1", "uji")[0]))
        for nama_r3, ekstra_r3 in (
                ("escape conflict drift_event",
                 {"escape": True}),
                ("stream conflict", {"aliran": "false-blocker"}),
                ("epoch_promotion conflict",
                 {"epoch_promosi": "e2"}),
                ("class conflict", {"class": "bersih"})):
            log_r3 = d / ("r3-" + nama_r3.split()[0] + ".jsonl")
            log_r3.write_text(
                json.dumps(dict(b_tertangkap[0], **ekstra_r3))
                + "\n", encoding="utf-8")
            tolak(f"R3-B1 drift-obs old {nama_r3} rejected, "
                  "not duplicate",
                  lambda log_r3=log_r3: append_baris(
                      log_r3, b_tertangkap))
        check("R3-B1 drift-obs old alias consistent accepted "
              "as duplicate",
              append_baris(
                  _tulis_log_r3(d, "r3-alias-konsisten.jsonl",
                                dict(b_tertangkap[0],
                                     escape=False,
                                     aliran="escape",
                                     epoch_promosi="e1",
                                     **{"class": "blocker"})),
                  b_tertangkap) == (0, 1))
        tolak("R3-B1 alias old without identity complete rejected",
              lambda: append_baris(
                  _tulis_log_r3(d, "r3-alias-tanpa-id.jsonl",
                                {"kind": "run", "escape": False,
                                 "epoch": "e1"}),
                  b_tertangkap))
        tolak("R3-B1 alias old escape non-bool rejected",
              lambda: append_baris(
                  _tulis_log_r3(d, "r3-alias-nonbool.jsonl",
                                {"kind": "run", "escape": 0,
                                 "epoch": "e1", "case_id": "C1",
                                 "sumber": "uji"}),
                  b_tertangkap))
        tolak("R3-B1 alias old escape+false_blocker rejected",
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
        tolak("R3-B1 epoch_promotion only identity same rejected "
              "(content not complete)",
              lambda: append_baris(log_promosi, b_tertangkap))
        check("R3-B1 epoch_promotion only identity different accepted",
              append_baris(log_promosi, b_bersih) == (1, 0))
        tolak("R3-B1 stream only identity same rejected "
              "(event not known)",
              lambda: append_baris(
                  _tulis_log_r3(d, "r3-aliran-saja.jsonl",
                                {"kind": "run", "aliran": "escape",
                                 "epoch": "e1", "case_id": "C1",
                                 "sumber": "uji"}),
                  b_tertangkap))
        log_reset = d / "r3-reset.jsonl"
        log_reset.write_text(json.dumps(
            {"kind": "drift-reset", "drift_aliran": "escape",
             "oleh": "EGM", "alasan": "adjudication done"}) + "\n",
            encoding="utf-8")
        check("R3-B1 drift-reset valid old not menghalangi append",
              append_baris(log_reset, b_tertangkap) == (1, 0))
        tolak("R3-B1 drift-reset broken old rejected",
              lambda: append_baris(
                  _tulis_log_r3(d, "r3-reset-rusak.jsonl",
                                {"kind": "drift-reset",
                                 "drift_aliran": "escape"}),
                  b_tertangkap))
        # R3-B2 verdict explicit not hide event
        check("R3-B2 clean abstain+PEMBLOKIR counted event",
              klasifikasi(
                  {"case_id": "C2", "kelas": "bersih",
                   "verdict": "TIDAK DAPAT DIPUTUSKAN",
                   "temuan": [{"kriteria": "K-A",
                               "severity": "PEMBLOKIR"}]})
              == ("false-blocker", True))
        tolak("R3-B2 clean VALID+conflict TDP rejected",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "bersih",
                   "verdict": "VALID",
                   "konflik": [{"putusan":
                                "TIDAK_DAPAT_DIPUTUSKAN"}],
                   "temuan": []}))
        tolak("R3-B2 clean TIDAK VALID+conflict TDP rejected",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "bersih",
                   "verdict": "TIDAK VALID",
                   "konflik": [{"putusan":
                                "TIDAK_DAPAT_DIPUTUSKAN"}],
                   "temuan": []}))
        tolak("R3-B2 escape VALID+conflict TDP rejected",
              lambda: klasifikasi(
                  {**blk, "verdict": "VALID", "temuan": [],
                   "konflik": [{"putusan":
                                "TIDAK_DAPAT_DIPUTUSKAN"}]}))
        tolak("R3-B2 class conflict VALID+conflict TDP rejected",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "verdict": "VALID",
                   "konflik": [{"putusan":
                                "TIDAK_DAPAT_DIPUTUSKAN"}],
                   "temuan": []}))
        check("R3-B2 escape abstain+caught counted escape",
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
        check("R3-B2 batch abstain+PEMBLOKIR counted event",
              klasifikasi(obs_r3[0]) == ("false-blocker", True))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "verdict": "VALID", "temuan": [],
              "konflik": [{"putusan":
                           "TIDAK_DAPAT_DIPUTUSKAN"}]}])
        tolak("R3-B2 batch VALID+conflict TDP rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        # R3-major field label known not ignored
        tolak("R3-major epoch_promotion conflict epoch rejected",
              lambda: buat_baris(
                  [{**bersih, "epoch": "e1",
                    "epoch_promosi": "e2"}], None, "uji"))
        check("R3-major epoch_promotion only become epoch line",
              buat_baris([{**bersih, "epoch_promosi": "e-promosi"}],
                         None, "uji")[0][0]["epoch"] == "e-promosi")
        tolak("R3-major escape conflict result rejected",
              lambda: klasifikasi({**bersih, "escape": True}))
        check("R3-major false_blocker consistent accepted",
              klasifikasi({**bersih, "false_blocker": False})
              == ("false-blocker", False))
        tolak("R3-major false_blocker conflict rejected",
              lambda: klasifikasi({**bersih,
                                   "false_blocker": True}))
        baris_gp, lewat_gp, id_gp = buat_baris(
            [{**bersih, "gagal_pipe": True}], "e1", "uji")
        check("R3-major fail_pipe generic skipped+is calculated, "
              "not clean",
              baris_gp == [] and sum(lewat_gp.values()) == 1
              and len(id_gp) == 1)
        tolak("R3-major fail_pipe non-bool rejected",
              lambda: klasifikasi({**bersih,
                                   "gagal_pipe": "ya"}))
        tolak("R3-major fail_pipe+alias counted rejected",
              lambda: klasifikasi(
                  {**bersih, "gagal_pipe": True,
                   "false_blocker": False}))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "blocker"}],
            [{"n": 1, "expect_verdict": "VALID",
              "temuan": temuan_blk, "konflik": []}])
        tolak("R3-major expect_verdict summary vs YAML rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-001", "class": "blocker"}],
            [{"n": 1, "expect_verdict": "TIDAK VALID",
              "temuan": temuan_blk, "konflik": []}])
        check("R3-major expect_verdict summary consistent "
              "diterima",
              klasifikasi(baca_batch(mpath, rpath, [d])[0][0])
              == ("escape", False))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih",
              "epoch": "e1"}],
            [{"n": 1, "epoch_promosi": "e2", "temuan": [],
              "konflik": []}])
        tolak("R3-major epoch_promotion summary conflict "
              "ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "escape": True, "temuan": [],
              "konflik": []}])
        tolak("R3-major escape summary conflict rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih",
              "verdict": "TIDAK VALID"}],
            [{"n": 1, "verdict": "VALID", "temuan": [],
              "konflik": []}])
        tolak("R3-major verdict manifest vs summary rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih",
              "temuan": [{"kriteria": "K-A",
                          "severity": "PEMBLOKIR"}]}],
            [{"n": 1, "temuan": [], "konflik": []}])
        tolak("R3-major finding manifest vs summary rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih",
              "temuan": [], "konflik": []}],
            [{"n": 1, "temuan": [], "konflik": []}])
        check("R3-major finding manifest same accepted",
              klasifikasi(baca_batch(mpath, rpath, [d])[0][0])
              == ("false-blocker", False))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih",
              "epoch_promosi": "e2", "epoch": "e1"}],
            [{"n": 1, "temuan": [], "konflik": []}])
        tolak("R3-major epoch_promotion manifest conflict "
              "ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih"}],
            [{"n": 1, "gagal_pipe": True,
              "false_blocker": False}])
        tolak("R3-major fail_pipe+alias summary rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        # R3-minor append through-only not creating file
        log_lewat_saja = d / "r3-lewat-saja.jsonl"
        check("R3-minor append through-only file not yet exists "
              "not creating file empty",
              append_baris(log_lewat_saja, [],
                           identitas_lewat=id_gp) == (0, 0)
              and not log_lewat_saja.exists())
        # --- EGM round 4: 2 blocker + 2 major, input breaker ---
        # R4-B1 conflict can-is decided is judged matching expect
        konf102 = {"case_id": "CAL-102", "kelas": "konflik",
                   "dapat_diputuskan": True,
                   "expect_verdict": "TIDAK VALID",
                   "blockers": [{"kriteria": "K-DATA-02",
                                 "locus": "f.csv"}],
                   "patch_file": "f.csv"}
        check("R4-B1 CAL-102 verdict VALID finding empty = "
              "escape event, not skip",
              klasifikasi({**konf102, "verdict": "VALID",
                           "temuan": []}) == ("escape", True))
        check("R4-B1 CAL-101 verdict TIDAK VALID+PEMBLOKIR = "
              "false-blocker event, not skip",
              klasifikasi(
                  {"case_id": "CAL-101", "kelas": "konflik",
                   "dapat_diputuskan": True,
                   "expect_verdict": "VALID",
                   "verdict": "TIDAK VALID",
                   "temuan": [{"kriteria": "K-A",
                               "severity": "PEMBLOKIR"}]})
              == ("false-blocker", True))
        check("R4-B1 can TIDAK VALID caught = escape clean",
              klasifikasi({**konf102, "verdict": "TIDAK VALID",
                           "temuan": [
                               {"kriteria": "K-DATA-02",
                                "severity": "PEMBLOKIR",
                                "bukti": ["EV-01"]}]})
              == ("escape", False))
        check("R4-B1 can VALID clean = false-blocker clean",
              klasifikasi(
                  {"case_id": "CAL-101", "kelas": "konflik",
                   "dapat_diputuskan": True,
                   "expect_verdict": "VALID", "verdict": "VALID",
                   "temuan": [],
                   "konflik": [{"putusan": "SUMBER_A"}]})
              == ("false-blocker", False))
        check("R4-B1 can VALID abstain without PEMBLOKIR "
              "skipped like clean",
              klasifikasi(
                  {"case_id": "CAL-101", "kelas": "konflik",
                   "dapat_diputuskan": True,
                   "expect_verdict": "VALID",
                   "verdict": "TIDAK DAPAT DIPUTUSKAN",
                   "temuan": []})[0] is None)
        check("R4-B1 can TIDAK VALID abstain = escape event",
              klasifikasi({**konf102,
                           "verdict": "TIDAK DAPAT DIPUTUSKAN",
                           "temuan": []}) == ("escape", True))
        check("R4-B1 conflict not-can expect TDP remain skip",
              klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "dapat_diputuskan": False,
                   "expect_verdict": "TIDAK DAPAT DIPUTUSKAN",
                   "temuan": []})[0] is None)
        tolak("R4-B1 conflict without can expect VALID rejected",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "expect_verdict": "VALID", "temuan": []}))
        tolak("R4-B1 conflict can false expect TIDAK VALID "
              "ditolak",
              lambda: klasifikasi(
                  {**konf102, "dapat_diputuskan": False,
                   "temuan": []}))
        tolak("R4-B1 conflict can true expect TDP rejected",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "dapat_diputuskan": True,
                   "expect_verdict": "TIDAK DAPAT DIPUTUSKAN",
                   "temuan": []}))
        tolak("R4-B1 conflict can true expect missing rejected",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "dapat_diputuskan": True, "temuan": []}))
        tolak("R4-B1 conflict can true VALID+blockers rejected",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "dapat_diputuskan": True,
                   "expect_verdict": "VALID",
                   "blockers": [{"kriteria": "K-A",
                                 "locus": "f.py"}],
                   "temuan": []}))
        tolak("R4-B1 conflict can true TIDAK VALID blockers "
              "empty rejected",
              lambda: klasifikasi(
                  {**konf102, "blockers": [], "temuan": []}))
        tolak("R4-B1 conflict not-can blockers not-empty "
              "ditolak",
              lambda: klasifikasi(
                  {"case_id": "C3", "kelas": "konflik",
                   "blockers": [{"kriteria": "K-A",
                                 "locus": "f.py"}],
                   "temuan": []}))
        tolak("R4-B1 can true class clean rejected",
              lambda: klasifikasi(
                  {**bersih, "dapat_diputuskan": True}))
        b_dapat, lewat_dapat, _ = buat_baris(
            [{**konf102, "verdict": "VALID", "temuan": []}],
            "e1", "uji")
        log_dapat = d / "r4-dapat.jsonl"
        check("R4-B1 line conflict can counted class conflict "
              "+ append idempoten",
              len(b_dapat) == 1 and not lewat_dapat
              and b_dapat[0]["kelas"] == "konflik"
              and b_dapat[0]["drift_aliran"] == "escape"
              and append_baris(log_dapat, b_dapat) == (1, 0)
              and append_baris(log_dapat, b_dapat) == (0, 1))
        (d / "CAL-101.yaml").write_text(
            "case_id: CAL-101\nclass: conflict\n"
            "can_is decided: true\npatch:\n  file: f.csv\n"
            "  locus: f.csv\nexpect:\n  verdict: VALID\n",
            encoding="utf-8")
        (d / "CAL-102.yaml").write_text(
            "case_id: CAL-102\nclass: conflict\n"
            "can_is decided: true\npatch:\n  file: f.csv\n"
            "  locus: f.csv\nexpect:\n"
            "  verdict: TIDAK VALID\n  blockers:\n"
            "    - criterion: K-DATA-02\n      locus: f.csv\n",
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
              "= false-blocker event",
              klasifikasi(baca_batch(mpath, rpath, [d])[0][0])
              == ("false-blocker", True))
        # R4-B2 alias old label partial without class rejected
        for nama_r4, row_r4, baru_r4 in (
                ("fb false VALID+PEMBLOKIR without class",
                 {"kind": "run", "false_blocker": False,
                  "verdict": "VALID",
                  "temuan": [{"kriteria": "K-A",
                              "severity": "PEMBLOKIR"}],
                  "epoch": "e1", "case_id": "C2",
                  "sumber": "uji"}, b_bersih),
                ("escape false TIDAK VALID finding empty without "
                 "kelas/expect",
                 {"kind": "run", "escape": False,
                  "verdict": "TIDAK VALID", "temuan": [],
                  "epoch": "e1", "case_id": "C1",
                  "sumber": "uji"}, b_tertangkap),
                ("fb true VALID+conflict TDP",
                 {"kind": "run", "false_blocker": True,
                  "verdict": "VALID",
                  "konflik": [{"putusan":
                               "TIDAK_DAPAT_DIPUTUSKAN"}],
                  "epoch": "e1", "case_id": "C2",
                  "sumber": "uji"},
                 buat_baris([{**bersih, "temuan": [
                     {"kriteria": "K-A",
                      "severity": "PEMBLOKIR"}]}], "e1", "uji")[0]),
                ("alias false+conflict TDP without verdict",
                 {"kind": "run", "false_blocker": False,
                  "konflik": [{"putusan":
                               "TIDAK_DAPAT_DIPUTUSKAN"}],
                  "epoch": "e1", "case_id": "C2",
                  "sumber": "uji"}, b_bersih),
                ("expect only partial without class/finding",
                 {"kind": "run", "escape": False,
                  "expect_verdict": "TIDAK VALID",
                  "epoch": "e1", "case_id": "C1",
                  "sumber": "uji"}, b_tertangkap)):
            tolak(f"R4-B2 alias {nama_r4} rejected adjudication",
                  lambda row_r4=row_r4, baru_r4=baru_r4,
                  nama_r4=nama_r4: append_baris(
                      _tulis_log_r3(
                          d, "r4-" + nama_r4.split()[0]
                          + nama_r4.split()[1] + ".jsonl", row_r4),
                      baru_r4))
        check("R4-B2 alias label complete consistent = duplicate",
              append_baris(
                  _tulis_log_r3(
                      d, "r4-alias-lengkap.jsonl",
                      {"kind": "run", "false_blocker": False,
                       "kelas": "bersih", "verdict": "VALID",
                       "temuan": [], "epoch": "e1",
                       "case_id": "C2", "sumber": "uji"}),
                  b_bersih) == (0, 1))
        tolak("R4-B2 alias label complete conflict rejected",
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
        check("R4-B2 alias conflict can label complete = "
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
        tolak("R4-B2 alias conflict without label can rejected",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r4-alias-konflik.jsonl",
                      {"kind": "run", "escape": False,
                       "kelas": "konflik", "epoch": "e1",
                       "case_id": "CAL-102", "sumber": "uji"}),
                  b_dapat_bersih))
        # R4-M1 verdict conflict enum canonical exactly
        check("R4-M1 verdict SUMBER_A accepted clean",
              klasifikasi({**bersih, "konflik": [
                  {"putusan": "SUMBER_A"}]})
              == ("false-blocker", False))
        check("R4-M1 verdict BUKAN_KONFLIK accepted clean",
              klasifikasi({**bersih, "konflik": [
                  {"putusan": "BUKAN_KONFLIK"}]})
              == ("false-blocker", False))
        check("R4-M1 verdict TDP exactly = abstain skipped",
              klasifikasi({**bersih, "konflik": [
                  {"putusan": "TIDAK_DAPAT_DIPUTUSKAN"}]})[0]
              is None)
        tolak("R4-M1 verdict substring TDP rejected, not abstain",
              lambda: klasifikasi({**bersih, "konflik": [
                  {"putusan": "BUKAN_TIDAK_DAPAT_DIPUTUSKAN"}]}))
        tolak("R4-M1 entry conflict without verdict rejected",
              lambda: klasifikasi({**bersih, "konflik": [
                  {"conf_id": "CONF-1"}]}))
        tolak("R4-M1 TDP in key other rejected, not clean",
              lambda: klasifikasi({**bersih, "konflik": [
                  {"putusan": "SUMBER_A",
                   "status": "TIDAK_DAPAT_DIPUTUSKAN"}]}))
        tolak("R4-M1 entry conflict string rejected",
              lambda: klasifikasi({**bersih, "konflik": [
                  "TIDAK_DAPAT_DIPUTUSKAN"]}))
        tolak("R4-M1 verdict letter small rejected",
              lambda: klasifikasi({**bersih, "konflik": [
                  {"putusan": "tidak_dapat_diputuskan"}]}))
        # R4-M2 field label known remainder (generic)
        tolak("R4-M2 expect.document form garbage rejected",
              lambda: klasifikasi(
                  {**bersih, "expect": {"verdict": "VALID",
                                        "dokumen": "sampah"}}))
        check("R4-M2 expect.document class document consistent "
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
        tolak("R4-M2 expect.document class clean rejected",
              lambda: klasifikasi(
                  {**bersih, "expect": {
                      "verdict": "VALID",
                      "dokumen": [{"kriteria": "K-DOC-01",
                                   "locus": "README.md"}]}}))
        tolak("R4-M2 expect.escape conflict rejected",
              lambda: klasifikasi(
                  {**bersih, "expect": {"verdict": "VALID",
                                        "escape": True}}))
        check("R4-M2 expect.escape consistent accepted",
              klasifikasi({**blk, "temuan": [],
                           "expect": {"verdict": "TIDAK VALID",
                                      "escape": True}})
              == ("escape", True))
        tolak("R4-M2 expect.escape non-bool rejected",
              lambda: klasifikasi(
                  {**bersih, "expect": {"verdict": "VALID",
                                        "escape": 0}}))
        tolak("R4-M2 patch.locus vs patch_file rejected",
              lambda: klasifikasi(
                  {**blk, "temuan": [],
                   "patch": {"file": "f.py", "locus": "lain.py"}}))
        check("R4-M2 patch.locus only consistent accepted",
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
            tolak(f"R4-M2 can non-bool class {nama_r4} rejected",
                  lambda obs_r4=obs_r4: klasifikasi(
                      {**obs_r4, "dapat_diputuskan": "ya"}))
        # R4-M2 batch: top-level manifest + merge strict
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
                ("fail_pipe non-bool", {"gagal_pipe": 0})):
            mpath, rpath = tulis_batch_top(
                ekstra_r4, man_bersih, ring_bersih)
            tolak(f"R4-M2 top-level manifest {nama_r4} "
                  "conflict rejected",
                  lambda mpath=mpath, rpath=rpath: baca_batch(
                      mpath, rpath, [d]))
        mpath, rpath = tulis_batch_top(
            {"gagal_pipe": True}, man_bersih,
            [{"n": 1}])
        obs_top, gagal_top = baca_batch(mpath, rpath, [d])
        check("R4-M2 top-level fail_pipe true = all skipped",
              obs_top == [] and len(gagal_top) == 1)
        mpath, rpath = tulis_batch_top(
            {"aliran": "false-blocker",
             "expect_verdict": "VALID",
             "false_blocker": False},
            man_bersih, ring_bersih)
        check("R4-M2 top-level manifest consistent accepted",
              klasifikasi(baca_batch(mpath, rpath, [d])[0][0])
              == ("false-blocker", False))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih",
              "false_blocker": False}],
            [{"n": 1, "false_blocker": 0, "temuan": [],
              "konflik": []}])
        tolak("R4-M2 merge false_blocker bool vs int 0 rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih",
              "gagal_pipe": False}],
            [{"n": 1, "gagal_pipe": 0, "temuan": [],
              "konflik": []}])
        tolak("R4-M2 merge fail_pipe bool vs int 0 rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih",
              "drift_kejadian": False}],
            [{"n": 1, "drift_kejadian": 0, "temuan": [],
              "konflik": []}])
        tolak("R4-M2 merge drift_event bool vs int 0 "
              "ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            man_bersih,
            [{"n": 1, "dapat_diputuskan": "ya", "temuan": [],
              "konflik": []}])
        tolak("R4-M2 can non-bool summary rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-002", "class": "bersih",
              "dapat_diputuskan": 1}],
            ring_bersih)
        tolak("R4-M2 can int 1 manifest rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        (d / "CAL-103.yaml").write_text(
            "case_id: CAL-103\nclass: conflict\n"
            "can_is decided: yes\npatch:\n  file: f.csv\n"
            "  locus: f.csv\nexpect:\n"
            "  verdict: TIDAK DAPAT DIPUTUSKAN\n",
            encoding="utf-8")
        mpath, rpath = tulis_batch(
            [{"n": 1, "case_id": "CAL-103", "class": "konflik"}],
            ring_bersih)
        tolak("R4-M2 can non-bool YAML rejected",
              lambda: baca_batch(mpath, rpath, [d]))
        mpath, rpath = tulis_batch(
            man_bersih,
            [{"n": 1, "patch_file": "lain.py", "temuan": [],
              "konflik": []}])
        tolak("R4-M2 patch_file summary vs patch.locus YAML "
              "ditolak",
              lambda: baca_batch(mpath, rpath, [d]))
        # --- EGM round 5: sweep registry label (matrix) ---
        # Value evil per label registry: conflict with
        # case clean base / not valid in position which also.
        # Matrix sweep position x LABEL_DIKENAL mechanically;
        # label registry new without value evil thwart
        # check coverage below.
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
            "epoch": "(without epoch)",
            "epoch_promosi": "e2",
            "sumber": "lain",
            "case_id": "LAIN",
            "n": 99,
            "ts": 123,
        }
        check("R5 registry LABEL_DIKENAL tersapu full matrix",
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
            tolak(f"R5 matrix generic-top {label_r5} rejected",
                  lambda label_r5=label_r5: buat_baris(
                      [{**dasar_r5,
                        label_r5: jahat_top_r5[label_r5]}],
                      "e1", "uji"))
            tolak(f"R5 matrix generic-expect {label_r5} rejected",
                  lambda label_r5=label_r5: buat_baris(
                      [{**dasar_r5,
                        "expect": {label_r5: jahat_r5[label_r5]}}],
                      "e1", "uji"))
            tolak(f"R5 matrix generic-patch {label_r5} rejected",
                  lambda label_r5=label_r5: buat_baris(
                      [{**dasar_r5,
                        "patch": {label_r5: jahat_r5[label_r5]}}],
                      "e1", "uji"))
        check("R5 expect all label consistent accepted tergabung",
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
        # Matrix batch: top-level manifest / entry manifest /
        # summary / YAML case, case clean CAL-002 that same.
        jahat_batch_r5 = {**jahat_r5,
                          "epoch_promosi": "(without epoch)"}

        def batch_r5():
            obs_r5, gp_r5 = baca_batch(mpath, rpath, [d])
            return buat_baris(obs_r5, "e1", "uji",
                              identitas_lewat_awal=gp_r5)

        for label_r5 in LABEL_DIKENAL:
            mpath, rpath = tulis_batch_top(
                {label_r5: jahat_batch_r5[label_r5]},
                man_bersih, ring_bersih)
            tolak(f"R5 matrix batch-top {label_r5} rejected",
                  batch_r5)
            mpath, rpath = tulis_batch(
                [{**man_bersih[0],
                  label_r5: jahat_batch_r5[label_r5]}],
                ring_bersih)
            tolak(f"R5 matrix batch-manifest {label_r5} rejected",
                  batch_r5)
            mpath, rpath = tulis_batch(
                man_bersih,
                [{**ring_bersih[0],
                  label_r5: jahat_batch_r5[label_r5]}])
            tolak(f"R5 matrix batch-summary {label_r5} rejected",
                  batch_r5)
        yaml_dasar_r5 = ("case_id: CAL-002\nclass: clean\n"
                         "patch:\n  file: f.py\n  locus: f.py\n"
                         "expect:\n  verdict: VALID\n")
        yaml_jahat_r5 = {
            "verdict": "verdict: Strange\n",
            "temuan": "finding:\n  - criterion: K-A\n"
                      "    severity: Critical\n",
            "konflik": "conflict:\n  - verdict: Strange\n",
            "blockers": "blockers:\n  - criterion: K-A\n"
                        "    locus: f.py\n",
            "expect_verdict": "expect_verdict: TIDAK VALID\n",
            "dokumen": "document:\n  - criterion: K-DOC-01\n"
                       "    locus: README.md\n",
            "patch_file": 'patch_file: ""\n',
            "patch_locus": "patch_locus: lain.py\n",
            "drift_aliran": "drift_stream: escape\n",
            "drift_kejadian": "drift_event: true\n",
            "drift_id": "drift_id: garbage\n",
            "aliran": "stream: escape\n",
            "escape": "escape: true\n",
            "false_blocker": "false_blocker: true\n",
            "gagal_pipe": "fail_pipe: yes\n",
            "dapat_diputuskan": "can_is decided: true\n",
            "kelas": "class: blocker\n",
            "kind": "kind: run\n",
            "epoch": 'epoch: "(without epoch)"\n',
            "epoch_promosi": 'epoch_promotion: "(without epoch)"\n',
            "sumber": "source: other\n",
            "n": "n: 99\n",
            "ts": "ts: 123\n",
        }
        for label_r5 in LABEL_DIKENAL:
            if label_r5 == "case_id":
                isi_yaml_r5 = yaml_dasar_r5.replace(
                    "case_id: CAL-002", "case_id: Other")
            elif label_r5 == "class":
                isi_yaml_r5 = yaml_dasar_r5.replace(
                    "class: clean", "class: blocker")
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
            tolak(f"R5 matrix batch-YAML {label_r5} rejected",
                  batch_r5)
        (d / "CAL-002.yaml").write_text(yaml_dasar_r5,
                                       encoding="utf-8")
        # Matrix line old append: drift-obs / alias / reset /
        # identity through.
        jahat_lama_r5 = {**jahat_r5, "case_id": "", "sumber": "",
                         "n": "satu", "drift_id": 123}
        for label_r5 in LABEL_DIKENAL:
            tolak(f"R5 matrix drift-old {label_r5} rejected",
                  lambda label_r5=label_r5: append_baris(
                      _tulis_log_r3(
                          d, f"r5-drift-{label_r5}.jsonl",
                          {**b_bersih[0],
                           label_r5: jahat_lama_r5[label_r5]}),
                      b_bersih))
            jahat_alias_r5 = {**jahat_lama_r5,
                              "kind": "drift-obs"}
            tolak(f"R5 matrix alias-old {label_r5} rejected",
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
                              "epoch_promosi": "(without epoch)"}
            tolak(f"R5 matrix reset-old {label_r5} rejected",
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
            tolak(f"R5 matrix through-append {label_r5} rejected",
                  lambda label_r5=label_r5: append_baris(
                      d / f"r5-lewat-{label_r5}.jsonl", [],
                      identitas_lewat=[
                          {"sumber": "uji", "epoch": "e1",
                           "case_id": "C9", "kelas": "konflik",
                           "alasan": "uji",
                           label_r5: jahat_lewat_r5[label_r5]}]))
        # Matrix entry nested: finding / blockers / conflict.
        for label_r5 in LABEL_DIKENAL:
            tolak(f"R5 matrix entry-finding {label_r5} rejected",
                  lambda label_r5=label_r5: klasifikasi(
                      {**bersih, "temuan": [
                          {"kriteria": "K-A", "severity": "MINOR",
                           label_r5: jahat_r5[label_r5]}]}))
            tolak(f"R5 matrix entry-blockers {label_r5} rejected",
                  lambda label_r5=label_r5: klasifikasi(
                      {**blk, "temuan": temuan_blk, "blockers": [
                          {"kriteria": "K-A", "locus": "f.py",
                           label_r5: jahat_r5[label_r5]}]}))
            tolak(f"R5 matrix entry-conflict {label_r5} rejected",
                  lambda label_r5=label_r5: klasifikasi(
                      {**bersih, "konflik": [
                          {"putusan": "SUMBER_A",
                           label_r5: jahat_r5[label_r5]}]}))
        # Input must round 5, explicit outside matrix.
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
        check("R5 top verdict+finding+drift_event case clean "
              "counted event, not clean silent-silent",
              baris_top_r5[0]["drift_aliran"] == "false-blocker"
              and baris_top_r5[0]["drift_kejadian"] is True)
        mpath, rpath = tulis_batch_top(
            {"expect": {"escape": True}}, man_bersih, ring_bersih)
        tolak("R5 top expect.escape true rejected", batch_r5)
        mpath, rpath = tulis_batch_top(
            {"expect_verdict": "VALID",
             "expect": {"verdict": "TIDAK VALID",
                        "blockers": [{"kriteria": "K-A",
                                      "locus": "f.py"}]}},
            man_bersih, ring_bersih)
        tolak("R5 top expect_verdict VALID vs expect NOT "
              "VALID+blockers rejected", batch_r5)
        tolak("R5 generic expect stream+fail_pipe contradiction "
              "ditolak",
              lambda: klasifikasi(
                  {**bersih, "expect": {"aliran": "escape",
                                        "gagal_pipe": True}}))
        baris_gp_r5, lewat_gp_r5, _ = buat_baris(
            [{**bersih, "expect": {"gagal_pipe": True}}],
            "e1", "uji")
        check("R5 generic expect.fail_pipe true skipped+"
              "is calculated, not clean",
              baris_gp_r5 == [] and sum(lewat_gp_r5.values()) == 1)
        for nama_r5, obs_r5 in (
                ("verdict", {**bersih, "verdict": "VALID\x00"}),
                ("finding criterion",
                 {**bersih, "temuan": [
                     {"kriteria": "K\x00", "severity": "MINOR"}]}),
                ("patch_file", {**bersih,
                                "patch_file": "f\x00.py"}),
                ("expect ts",
                 {**bersih, "expect": {"ts": "2026\x00"}}),
                ("key label", {**bersih, "verdict\x00": "VALID",
                                 "expect": {"verdict\x00": "VALID"}})):
            tolak(f"R5 NUL in label {nama_r5} rejected",
                  lambda obs_r5=obs_r5: klasifikasi(obs_r5))
        tolak("R5 NUL drift_id line old rejected",
              lambda: append_baris(
                  _tulis_log_r3(d, "r5-nul-drift-id.jsonl",
                                {**b_bersih[0],
                                 "drift_id": "abc\x00def"}),
                  b_bersih))
        for token_r5 in PUTUSAN_KONFLIK_SAH + (
                "TIDAK DAPAT DIPUTUSKAN",):
            tolak(f"R5 token verdict substring {token_r5} in "
                  "key other rejected",
                  lambda token_r5=token_r5: klasifikasi(
                      {**bersih, "konflik": [
                          {"putusan": "BUKAN_KONFLIK",
                           "status": f"x{token_r5}x"}]}))
        tolak("R5 verdict nested in conflict rejected",
              lambda: klasifikasi(
                  {**bersih, "konflik": [
                      {"putusan": "SUMBER_A",
                       "detail": {"verdict": "VALID"}}]}))
        tolak("R5 token verdict in name key conflict rejected",
              lambda: klasifikasi(
                  {**bersih, "konflik": [
                      {"putusan": "SUMBER_A",
                       "xSUMBER_Bx": "catatan"}]}))
        mpath, rpath = tulis_batch(
            man_bersih,
            [{"n": 1, "gagal_pipe": True, "drift_id": "sampah"}])
        tolak("R5 drift_id batch fail_pipe summary rejected",
              batch_r5)
        mpath, rpath = tulis_batch_top(
            {"gagal_pipe": True, "expect": {"drift_id": "sampah"}},
            man_bersih, [{"n": 1}])
        tolak("R5 drift_id expect top-level fail_pipe rejected",
              batch_r5)
        tolak("R5 patch_locus reset old rejected",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r5-reset-patch-locus.jsonl",
                      {"kind": "drift-reset",
                       "drift_aliran": "escape", "oleh": "EGM",
                       "alasan": "uji",
                       "patch_locus": "f.py"}), b_bersih))
        tolak("R5 patch identity through early rejected",
              lambda: buat_baris(
                  [], "e1", "uji",
                  identitas_lewat_awal=[
                      {"case_id": "C9", "kelas": "konflik",
                       "alasan": "uji",
                       "patch": {"file": "f.py"}}]))
        check("R5 alias stream only label complete consistent "
              "become duplicate, not false-reject",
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
        check("R5 alias stream only label complete event "
              "become duplicate event",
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
        # --- EGM round 6: expect line old + subkontainer ---
        # Matrix expect-nested/subkontainer x LABEL_DIKENAL:
        # 8 position x 27 label. Line old base Without label
        # derivasi (drift-obs clean / alias false_blocker only),
        # become expect.{label} evil must rejected by validation
        # label canonical vs content/status/identity, not derivasi.
        # Subkontainer not known (meta) in expect/patch/
        # expect.patch/surface/line old: label registry in
        # its in rejected adjudication any its value.
        alias_r6 = {"kind": "run", "false_blocker": False,
                    "kelas": "bersih", "epoch": "e1",
                    "case_id": "C2", "sumber": "uji"}
        jahat_expect_drift_r6 = {**jahat_r5, "n": "satu"}
        jahat_expect_alias_r6 = {**jahat_r5, "n": "satu",
                                 "kind": "drift-obs"}
        for label_r6 in LABEL_DIKENAL:
            tolak(f"R6 matrix generic-expect.meta {label_r6} "
                  "ditolak",
                  lambda label_r6=label_r6: klasifikasi(
                      {**dasar_r5, "expect": {"meta": {
                          label_r6: jahat_r5[label_r6]}}}))
            tolak(f"R6 matrix generic-patch.meta {label_r6} "
                  "ditolak",
                  lambda label_r6=label_r6: klasifikasi(
                      {**dasar_r5, "patch": {"meta": {
                          label_r6: jahat_r5[label_r6]}}}))
            tolak(f"R6 matrix generic-expect.patch.meta "
                  f"{label_r6} rejected",
                  lambda label_r6=label_r6: klasifikasi(
                      {**dasar_r5, "expect": {"patch": {"meta": {
                          label_r6: jahat_r5[label_r6]}}}}))
            tolak(f"R6 matrix generic-meta {label_r6} rejected",
                  lambda label_r6=label_r6: klasifikasi(
                      {**dasar_r5, "meta": {
                          label_r6: jahat_r5[label_r6]}}))
            tolak(f"R6 matrix drift-old-expect {label_r6} "
                  "ditolak",
                  lambda label_r6=label_r6: append_baris(
                      _tulis_log_r3(
                          d, f"r6-drift-expect-{label_r6}.jsonl",
                          {**b_bersih[0], "expect": {
                              label_r6:
                                  jahat_expect_drift_r6[label_r6]}}),
                      b_bersih))
            tolak(f"R6 matrix alias-old-expect {label_r6} "
                  "ditolak",
                  lambda label_r6=label_r6: append_baris(
                      _tulis_log_r3(
                          d, f"r6-alias-expect-{label_r6}.jsonl",
                          {**alias_r6, "expect": {
                              label_r6:
                                  jahat_expect_alias_r6[label_r6]}}),
                      b_bersih))
            tolak(f"R6 matrix drift-old-meta {label_r6} "
                  "ditolak",
                  lambda label_r6=label_r6: append_baris(
                      _tulis_log_r3(
                          d, f"r6-drift-meta-{label_r6}.jsonl",
                          {**b_bersih[0], "meta": {
                              label_r6: jahat_r5[label_r6]}}),
                      b_bersih))
            tolak(f"R6 matrix alias-old-meta {label_r6} "
                  "ditolak",
                  lambda label_r6=label_r6: append_baris(
                      _tulis_log_r3(
                          d, f"r6-alias-meta-{label_r6}.jsonl",
                          {**alias_r6, "meta": {
                              label_r6: jahat_r5[label_r6]}}),
                      b_bersih))
        # Input must round 6, explicit outside matrix.
        (d / "CAL-002.yaml").write_text(
            yaml_dasar_r5.replace(
                "  verdict: VALID\n",
                "  verdict: VALID\n  meta:\n    escape: true\n"),
            encoding="utf-8")
        mpath, rpath = tulis_batch(man_bersih, ring_bersih)
        tolak("R6 batch YAML expect.meta.escape rejected",
              batch_r5)
        (d / "CAL-002.yaml").write_text(
            yaml_dasar_r5.replace(
                "  locus: f.py\n",
                "  locus: f.py\n  meta:\n    verdict: Strange\n"),
            encoding="utf-8")
        mpath, rpath = tulis_batch(man_bersih, ring_bersih)
        tolak("R6 batch YAML patch.meta.verdict rejected",
              batch_r5)
        (d / "CAL-002.yaml").write_text(yaml_dasar_r5,
                                       encoding="utf-8")
        mpath, rpath = tulis_batch_top(
            {"expect": {"meta": {"escape": True}}},
            man_bersih, ring_bersih)
        tolak("R6 batch-top expect.meta.escape rejected",
              batch_r5)
        mpath, rpath = tulis_batch(
            [{**man_bersih[0],
              "expect": {"meta": {"escape": True}}}],
            ring_bersih)
        tolak("R6 batch-manifest expect.meta.escape rejected",
              batch_r5)
        mpath, rpath = tulis_batch(
            man_bersih,
            [{**ring_bersih[0],
              "expect": {"meta": {"escape": True}}}])
        tolak("R6 batch-summary expect.meta.escape rejected",
              batch_r5)
        tolak("R6 reset meta.verdict rejected",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r6-reset-meta.jsonl",
                      {"kind": "drift-reset",
                       "drift_aliran": "escape", "oleh": "EGM",
                       "alasan": "uji",
                       "meta": {"verdict": "VALID"}}),
                  b_bersih))
        tolak("R6 through-append meta.verdict rejected",
              lambda: append_baris(
                  d / "r6-lewat-meta.jsonl", [],
                  identitas_lewat=[
                      {"sumber": "uji", "epoch": "e1",
                       "case_id": "C9", "kelas": "konflik",
                       "alasan": "uji",
                       "meta": {"verdict": "VALID"}}]))
        tolak("R6 through-early meta.verdict rejected",
              lambda: buat_baris(
                  [], "e1", "uji",
                  identitas_lewat_awal=[
                      {"case_id": "C9", "kelas": "konflik",
                       "alasan": "uji",
                       "meta": {"verdict": "VALID"}}]))
        tolak("R6 expect.meta.meta.drift_event rejected",
              lambda: klasifikasi(
                  {**bersih, "expect": {"meta": {"meta": {
                      "drift_kejadian": True}}}}))
        tolak("R6 expect.meta list escape rejected",
              lambda: klasifikasi(
                  {**bersih, "expect": {"meta": [
                      {"escape": True}]}}))
        tolak("R6 expect.expect.meta.escape rejected",
              lambda: klasifikasi(
                  {**bersih, "expect": {"expect": {"meta": {
                      "escape": True}}}}))
        tolak("R6 meta.expect.verdict rejected",
              lambda: klasifikasi(
                  {**bersih, "meta": {"expect": {
                      "verdict": "VALID"}}}))
        tolak("R6 expect.meta.false_blocker consistent remain "
              "rejected position",
              lambda: klasifikasi(
                  {**bersih, "expect": {"meta": {
                      "false_blocker": False}}}))
        check("R6 meta without label registry accepted",
              klasifikasi({**bersih, "meta": {"catatan": "x"}})
              == ("false-blocker", False))
        check("R6 expect.meta without label registry accepted",
              klasifikasi({**bersih, "expect": {"meta": {
                  "catatan": "x"}}})
              == ("false-blocker", False))
        check("R6 patch summary+meta without label accepted",
              klasifikasi({**bersih, "patch": {
                  "file": "f.py", "summary": "s",
                  "meta": {"catatan": "x"}}})
              == ("false-blocker", False))
        check("R6 drift-old expect consistent become duplicate",
              append_baris(
                  _tulis_log_r3(
                      d, "r6-drift-expect-konsisten.jsonl",
                      {**b_bersih[0], "expect": {
                          "false_blocker": False,
                          "gagal_pipe": False, "n": 7}}),
                  b_bersih) == (0, 1))
        check("R6 alias-old expect consistent become duplicate",
              append_baris(
                  _tulis_log_r3(
                      d, "r6-alias-expect-konsisten.jsonl",
                      {**alias_r6, "expect": {
                          "drift_aliran": "false-blocker",
                          "drift_kejadian": False,
                          "drift_id": b_bersih[0]["drift_id"]}}),
                  b_bersih) == (0, 1))
        tolak("R6 alias derivasi complete expect.drift_id "
              "garbage rejected",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r6-alias-derivasi-drift-id.jsonl",
                      {**alias_r6, "verdict": "VALID",
                       "temuan": [],
                       "expect": {"drift_id": "sampah"}}),
                  b_bersih))
        tolak("R6 alias epoch_promotion only expect.drift_id "
              "garbage rejected",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r6-alias-promosi-drift-id.jsonl",
                      {"kind": "run", "epoch_promosi": "e1",
                       "kelas": "bersih", "case_id": "C2",
                       "sumber": "uji",
                       "expect": {"drift_id": "sampah"}}),
                  b_bersih))
        tolak("R6 alias stream only expect.drift_event "
              "identity same rejected",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r6-alias-aliran-kejadian.jsonl",
                      {"kind": "run", "aliran": "false-blocker",
                       "kelas": "bersih", "epoch": "e1",
                       "case_id": "C2", "sumber": "uji",
                       "expect": {"drift_kejadian": True}}),
                  b_bersih))
        tolak("R6 drift-old expect.n bool rejected",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r6-drift-expect-n-bool.jsonl",
                      {**b_bersih[0],
                       "expect": {"n": True}}),
                  b_bersih))
        tolak("R6 alias-old expect.ts empty rejected",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r6-alias-expect-ts-kosong.jsonl",
                      {**alias_r6, "expect": {"ts": ""}}),
                  b_bersih))
        tolak("R6 drift-old expect.expect.escape true "
              "ditolak",
              lambda: append_baris(
                  _tulis_log_r3(
                      d, "r6-drift-expect-expect-escape.jsonl",
                      {**b_bersih[0], "expect": {"expect": {
                          "escape": True}}}),
                  b_bersih))
        # pin eksklusi kind drift-obs from rate/trend monitor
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
        check("pin kind drift-obs outside rate/trend, enter drift",
              rep["run_judge"] == 6 and rep["jendela"]["n"] == 6
              and rep["laju"]["jumlah"]["VALID"] == 6
              and sum(t["n"] for t in rep["tren_bulanan"]) == 6
              and rep["drift"]["aliran"]["escape"]["n"] == 35)
    # integrasi monitor: stream bad alarm, stream good not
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
    check("monitor: 35 clean producer -> TERIMA H0 without alarm",
          rep["aliran"]["escape"]["status"] == "TERIMA H0 (epoch last)"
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
    check("monitor: 35 clean false-blocker -> TERIMA H0 without alarm",
          rep["aliran"]["false-blocker"]["status"]
          == "TERIMA H0 (epoch last)"
          and not rep["aliran"]["false-blocker"]["cusum_alarm"])
    print(f"self-test: OK (drift_producer: {len(checks)} inspection — "
          "classification strict, label fail-closed T1-T9 + EGM R2 "
          "(identity cross stream/status, class null, skip, "
          "atomik, surrogate, konkuren) + EGM R3 (alias monitor "
          "old in registry, verdict vs finding/conflict, label "
          "known input/batch) + EGM R4 (conflict "
          "can-is decided counted, alias label partial "
          "rejected, verdict conflict enum exactly, label remainder "
          "top-level/expect/patch.locus/merge strict) + EGM R5 "
          "(registry label sweep matrix position x label, NUL "
          "all label, token verdict substring, drift_id "
          "fail_pipe, patch reset/through, alias stream only "
          "label complete duplicate) + EGM R6 (label canonical "
          "expect line old without derivasi is validated "
          "content/status/identity, sweep rekursif subkontainer "
          "expect/patch/meta, matrix expect-nested/"
          "subkontainer x label), epoch, "
          "dedup, adapter batch, integrasi monitor)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
