#!/usr/bin/env python3
"""Gerbang merge yang tidak bisa meregresi (§17.3 / Q3 ronde 8).

Prasyarat: setiap kanvas wajib punya CANVAS_BASE saat dibuat — sha dari
commit kanonik tempat kanvas bercabang (atau snapshot direktori dasar),
ditulis manual oleh koordinator/pembuat kanvas ke `canvas_base.json`
(tidak ada skrip pembuat kanvas otomatis — D-5 fix4)
({"base_sha": ..., "base_dir": ...}); tanpa CANVAS_BASE, merge ditolak.

  merge_gate.py pre --base-dir <snapshot-dasar> --canon-dir <kanonis>
      --canvas-dir <kanvas>
    Daftar perubahan kanonis sejak base (K), perubahan kanvas (V),
    dan KONFLIK = K ∩ V beserta keputusan per berkas:
    - berkas di V, tidak di K, dan tidak ada di kanonis (berkas baru)
      -> boleh disalin;
    - berkas di V, tidak di K (kanonis tidak berubah sejak base)
      -> boleh disalin;
    - berkas di KONFLIK -> wajib merge 3-arah; kalau konflik, berhenti
      dan selesaikan manual;
    - berkas di K, tidak di V -> jangan disentuh.
    Menyalin satu direktori utuh DILARANG (keputusan per berkas).

  merge_gate.py post --base-dir ... --canon-dir ... --canvas-dir ...
      --merged-dir <hasil-merge> [--invariants invariants.yaml]
      [--report-out merge-gate-post.json]
    Verifikasi pasca-merge yang gagal-keras (exit 1 bila gagal):
    (1) tidak ada perubahan kanonis yang terbalik — tiap baris yang
        ditambahkan kanonis sejak base harus tetap ada di hasil merge
        (multiset — tiap salinan; M-4 fix1), tiap baris yang dihapus
        kanonis sejak base tidak boleh muncul kembali di merged
        (kecuali kanvas menambahkannya sendiri; M-4 fix1), dan berkas
        K-saja harus sama persis dengan kanonis; CERMINANNYA (M-9
        fix4): tiap baris kanvas harus tetap ada di merged (multiset,
        dikurangi salinan yang dihapus kanonis sendiri), tiap baris
        yang dihapus kanvas sejak base tidak boleh muncul kembali
        (kecuali kanonis menambahkannya sendiri), dan berkas V-saja
        harus sama persis dengan kanvas — post yang hanya memeriksa
        sisi kanonis meloloskan merge yang membuang perbaikan kanvas;
    (2) tidak ada perubahan yang tidak diklaim — tiap berkas tempat
        merged != kanonis harus ada di V (berubah base->kanvas) dan,
        untuk berkas V-saja, isinya sama persis dengan kanvas (M-9
        fix4); berkas KONFLIK diperiksa lewat (1) dua arah;
    (3) invarian — invariants.yaml harus terpenuhi (lihat bawah);
        mode berkas KONFLIK diperiksa 3-arah (K1-1: perubahan mode
        satu sisi sejak base wajib hadir di merged), dan invarian
        dicek union (K1-2: berkas invarian utama/kanonis DAN
        merged/invariants.yaml bila isinya beda — tambahan kanvas
        terverifikasi, pelemahan tertangkap sisi kanonis; K1c-1:
        union merged hanya menjalankan entri file/regex, entri cmd
        merged baru/berbeda dari berkas utama gagal tanpa eksekusi
        dan cmd identik terwakili run utama — shell dari berkas
        kanvas yang belum tepercaya tidak pernah jalan; operator
        menyetujui cmd merged hanya lewat --invariants
        merged/invariants.yaml eksplisit).

  merge_gate.py invariants --dir <dir> [--invariants invariants.yaml]
    Jalankan invariants.yaml saja atas satu direktori.

invariants.yaml (disimpan di kanonis, diperbarui setiap kali sebuah
perubahan lolos EGM; hanya boleh diubah lewat entri CHANGELOG yang
menyebut ID invarian dan alasannya). Tiap entri:
  - {id: ..., cmd: "...", expect: "..."}            (stdout persis)
  - {id: ..., cmd: "...", expect_prefix: "..."}     (awalan stdout)
  - {id: ..., cmd: "...", regex: "...", expect: "..."} (grup 1 regex)
  - {id: ..., file: "...", regex: "...", min: 1}    (jumlah cocok >= min)
Isinya fakta yang mungkin tidak tersentuh oleh diff kanvas (mis. angka
self-test, hash rubrik, jumlah baris log).

Fail-closed I/O + sumber daya (kereta 4, pemblokir EGM 3/4): semua
baca/tulis berkas lewat safe_io ber-cap dan menolak FIFO/device/
socket/symlink/hardlink — inventaris pohon, canvas_base.json,
invariants.yaml, berkas invarian, dan --report-out (symlink korban
tidak tertimpa; FIFO di pohon adalah galat eksplisit, bukan berkas
yang hilang diam-diam dari inventaris). Output perintah invarian
dibaca streaming dengan cap 1 MiB dan grup proses dibunuh bila cap/
timeout (300 detik) terlampaui. Regex invarian panjangnya <= 1024
karakter, teks sasaran ber-cap, dan pencocokan dijalankan di worker
subprocess ber-timeout yang dibunuh segrup — pola katastrofik
(ReDoS) tidak bisa menggantung gerbang. Parser JSON canvas_base
diseragamkan ke safe_io.parse_json_strict: integer >19 digit,
nesting >100, BOM, surrogate lone, dan null byte ikut ditolak
(ekor parser yang sama di semua modul). Echo kunci/nilai asing di
pesan galat selalu dipotong pendek.

P19-P29 (Opus merge+post, digabung di atas kereta 4): direktori
peran wajib berbeda/tidak bersarang; inventaris mencatat mode
exec+special, abaian direktori hanya root (target bersarang =
konten, __pycache__ per-paket), root symlink ditolak; skema
invarian ketat (kunci asing, id unik, daftar tak-kosong);
subprocess env disaring, stdin DEVNULL, RLIMIT_FSIZE, anak
latar se-grup dibunuh sesudah exit, inventaris ulang keempat
pohon sesudah invarian (mutasi = gagal); baris asing berkas
KONFLIK dibatasi multiset aditif; urutan baris konflik wajib
mempertahankan urutan relatif minimal satu sisi; laporan post
skema merge-gate-post/2 terikat digest inventaris+mode;
--report-out hanya root merge-gate-post.json di merged atau di
luar pohon peran, berkas lama non-laporan ditolak ditimpa di
semua lokasi sah (termasuk root merged); scan path terlindungi
(.git hook/config/keadaan merge, canvas_base.json, marker
konflik). Perbaikan EGM gabungan: snapshot mutasi meng-hash isi
abaian (bukan ukuran+mode saja, __pycache__ ikut), digest laporan
mengikat isi terabaikan non-.git (__pycache__/*.pyc/target root)
+ mode penuh termasuk bit rw. Perbaikan EGM r2: scan config git
(.git/config, config.worktree, config submodule/worktree,
.gitmodules) fail-closed terhadap cap 1 MiB (config melebihi cap
= TERLINDUNGI, bukan dipotong diam-diam) dan menandai kunci
eksekusi (hooksPath/include/includeIf, fsmonitor, sshCommand,
pager, credential.helper, filter driver, alias !, dan kunci
perintah sekeluarga); snapshot mutasi mencatat target symlink
abaian (retarget .git/config selama invarian = MUTASI) serta
mode/keberadaan direktori konten (termasuk dir kosong), dan
digest laporan mengikat direktori konten yang sama. Perbaikan
EGM r3: kehadiran commondir/gitdir di .git mana pun ditandai
TERLINDUNGI fail-closed (indireksi config+hooks common tidak
diselesaikan/di-scan targetnya) dan remote.*.uploadpack/
receivepack ikut kunci eksekusi. Batas jujur: digest mengikat
kesegaran pohon, BUKAN bukti gerbang berjalan — laporan palsu
hitung-penuh dari pohon saat ini TIDAK tertutup tanpa kunci/
jangkar eksternal; .git TIDAK diikat digest, jadi perubahan
.git jinak-ke-jinak sesudah laporan (config jinak diganti jinak
lain) lolos — yang tertangkap scan hanya eksekusi/rusak/>cap/
indireksi; config global/sistem git di luar merged tidak
di-scan (bukan payload merged, tapi tetap bisa membawa kunci
eksekusi yang berlaku); base_sha snapshot tidak terverifikasi
tanpa git; anak setsid/tulis tertunda sesudah inventaris ulang
di luar jangkauan.
"""
import argparse
import collections
import hashlib
import json
import os
import re
import resource
import selectors
import signal
import stat as stat_mod
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from safe_io import (SafeIOError, parse_json_strict,  # noqa: E402
                     read_regular_bytes, write_regular_text)

# Cap sumber daya (kereta 4). Penolakan: ValueError bersih di jalur
# berkas/JSON, invarian gagal (False, detail) di jalur invarian.
MAX_OUTPUT_BYTES = 1024 * 1024        # stdout+stderr perintah invarian
MAX_BERKAS_BYTES = 32 * 1024 * 1024   # per berkas pohon
MAX_TEKS_INVARIAN = 16 * 1024 * 1024  # berkas sasaran regex invarian
MAX_BASE_BYTES = 64 * 1024            # canvas_base.json
MAX_POHON_BERKAS = 100_000
MAX_POHON_BYTES = 512 * 1024 * 1024
MAX_REGEX_LEN = 1024
MAX_CMD_LEN = 8192
TIMEOUT_INVARIAN = 300
REGEX_TIMEOUT = 5.0
BATAS_BERKAS = 64 * 1024 * 1024       # cap baca abaian/metadata (P19)
MAX_LAPORAN_BYTES = 64 * 1024 * 1024  # cap laporan lama = preflight
MAX_CONFIG_BYTES = 1024 * 1024        # cap scan config git (EGM r2:
                                      # melebihi cap = TERLINDUNGI,
                                      # bukan dipotong diam-diam)
BATAS_OUTPUT = MAX_OUTPUT_BYTES       # alias P22
KUNCI_INVARIAN = {"id", "cmd", "file", "regex", "expect",
                  "expect_prefix", "min"}  # skema ketat P21


def _pendek(nilai, batas=80):
    """Echo nilai asing di galat/detail: selalu pendek."""
    teks = repr(nilai)
    return teks if len(teks) <= batas else teks[:batas] + "..."


def _cek_reguler(path, label, boleh_hilang=False):
    """lstat: hanya berkas reguler nlink==1 yang lolos; symlink/
    hardlink/FIFO/device/socket/direktori ditolak SEBELUM dibuka.
    Sisa lomba tukar-berkas antara lstat dan buka safe_io dicatat
    sebagai celah sisa (tulis report memakai safe_io yang memeriksa
    ulang sebelum replace dan tidak mengikuti symlink target)."""
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        if boleh_hilang:
            return None
        raise ValueError(f"{label} tidak ditemukan: {_pendek(str(path))}")
    except OSError as exc:
        raise ValueError(f"{label} tidak bisa diperiksa "
                         f"({_pendek(str(path))}): {exc.strerror or exc}")
    if stat_mod.S_ISLNK(info.st_mode):
        raise ValueError(f"{label}: symlink ditolak "
                         f"({_pendek(str(path))})")
    if not stat_mod.S_ISREG(info.st_mode):
        raise ValueError(f"{label}: bukan berkas reguler "
                         f"({_pendek(str(path))}): FIFO/device/socket/"
                         "direktori ditolak")
    if info.st_nlink > 1:
        raise ValueError(f"{label}: hardlink ditolak "
                         f"({_pendek(str(path))})")
    return info


def _baca_reguler(path, max_bytes, label, boleh_hilang=False):
    """Baca ber-cap via safe_io sesudah _cek_reguler; None bila
    hilang dan boleh_hilang."""
    if _cek_reguler(path, label, boleh_hilang) is None:
        return None
    try:
        return read_regular_bytes(path, max_bytes, label)
    except SafeIOError as exc:
        raise ValueError(str(exc))


def _bunuh_grup(proc):
    """SIGKILL grup proses anak (start_new_session) + reap."""
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        try:
            proc.kill()
        except OSError:
            pass
    try:
        proc.wait(timeout=10)
    except subprocess.SubprocessError:
        pass


def _env_saring():
    """Env subprocess invarian disaring dari rahasia (P22)."""
    return {k: v for k, v in os.environ.items()
            if k in ("PATH", "HOME", "LANG", "LC_ALL", "TZ",
                     "TMPDIR", "PYTHONPATH", "SYSTEMROOT")}


def _jalankan_bercap(cmd, cwd, timeout=TIMEOUT_INVARIAN,
                     cap=MAX_OUTPUT_BYTES):
    """Jalankan cmd shell di cwd, baca stdout+stderr STREAMING
    ber-cap. Kembalikan (exit_code, stdout_bytes, stderr_bytes);
    cap/timeout terlampaui -> grup dibunuh, ValueError."""
    if not isinstance(cmd, str) or not cmd:
        raise ValueError("perintah harus string non-kosong")
    if len(cmd) > MAX_CMD_LEN:
        raise ValueError(f"perintah melebihi {MAX_CMD_LEN} karakter "
                         "— ditolak")
    try:
        def _batas_tulis():
            resource.setrlimit(resource.RLIMIT_FSIZE,
                               (2 * cap, 2 * cap))
        proc = subprocess.Popen(cmd, shell=True, cwd=str(cwd),
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE,
                                stdin=subprocess.DEVNULL,
                                env=_env_saring(),
                                preexec_fn=_batas_tulis,
                                start_new_session=True)
    except OSError as exc:
        raise ValueError(f"perintah gagal dijalankan: {exc}")
    potongan = {proc.stdout: [], proc.stderr: []}
    total = 0
    sel = selectors.DefaultSelector()
    for aliran in potongan:
        os.set_blocking(aliran.fileno(), False)
        sel.register(aliran, selectors.EVENT_READ)
    tenggat = time.monotonic() + timeout
    try:
        while sel.get_map():
            sisa = tenggat - time.monotonic()
            if sisa <= 0:
                _bunuh_grup(proc)
                raise ValueError(f"perintah melewati timeout "
                                 f"{timeout} detik — grup proses "
                                 "dibunuh")
            for kunci, _ in sel.select(min(sisa, 1.0)):
                data = os.read(kunci.fileobj.fileno(), 65_536)
                if not data:
                    sel.unregister(kunci.fileobj)
                    continue
                total += len(data)
                if total > cap:
                    _bunuh_grup(proc)
                    raise ValueError(
                        f"output perintah melebihi cap {cap} byte "
                        "— grup proses dibunuh")
                potongan[kunci.fileobj].append(data)
    finally:
        sel.close()
        for aliran in potongan:
            aliran.close()
    try:
        kode = proc.wait(timeout=max(0.1, tenggat - time.monotonic()))
    except subprocess.TimeoutExpired:
        _bunuh_grup(proc)
        raise ValueError(f"perintah melewati timeout {timeout} detik "
                         "— grup proses dibunuh")
    # Anak latar se-grup tidak boleh hidup melewati vonis (P22):
    # shell yang exit sambil meninggalkan penulis latar dibunuh
    # se-grup; anak setsid di luar jangkauan (batas jujur).
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        pass
    return (kode, b"".join(potongan[proc.stdout]),
            b"".join(potongan[proc.stderr]))


_REGEX_WORKER = r"""
import json, re, sys
req = json.load(sys.stdin)
try:
    rx = re.compile(req["pola"])
    if req["mode"] == "hitung":
        n = 0
        for _ in rx.finditer(req["teks"]):
            n += 1
            if n >= req["min"]:
                break
        hasil = {"jumlah": n}
    else:
        m = rx.search(req["teks"])
        if not m:
            hasil = {"cocok": False}
        else:
            grup = list(m.groups())
            if len(m.group(0)) > 8192 or any(
                    g is not None and len(g) > 8192 for g in grup):
                hasil = {"galat": "hasil tangkapan regex "
                                  "melebihi 8192 karakter"}
            else:
                hasil = {"cocok": True, "utuh": m.group(0),
                         "grup": grup, "lastindex": m.lastindex}
except (re.error, OverflowError, RecursionError) as exc:
    # OverflowError: repetisi raksasa (a{4294967295});
    # RecursionError: nesting dalam — galat bernama, bukan traceback.
    print(json.dumps({"galat": f"{type(exc).__name__}: {exc}"[:200]}))
    raise SystemExit(0)
print(json.dumps(hasil))
"""


def _regex_berbatas(pola, teks, mode="cari", minimum=1, timeout=None):
    """Regex berbatas mekanis: pola <=1024, teks <=16 MiB,
    pencocokan di worker subprocess yang dibunuh segrup sesudah
    timeout — pola katastrofik tidak menggantung gerbang.
    mode="cari" -> dict {cocok, utuh, grup, lastindex};
    mode="hitung" -> dict {jumlah} (berhenti di minimum, setara
    len(findall) >= minimum). ValueError bila pola tidak sah /
    terlalu panjang / timeout (ReDoS)."""
    if not isinstance(pola, str) or not pola:
        raise ValueError("regex harus string non-kosong")
    if len(pola) > MAX_REGEX_LEN:
        raise ValueError(f"regex melebihi {MAX_REGEX_LEN} karakter "
                         f"({_pendek(pola)}) — ditolak")
    if len(teks) > MAX_TEKS_INVARIAN:
        raise ValueError("teks sasaran regex melebihi cap "
                         f"{MAX_TEKS_INVARIAN} karakter — ditolak")
    try:
        re.compile(pola)  # validasi sintaks cepat; pencarian di worker
    except (re.error, OverflowError, RecursionError) as exc:
        # OverflowError (repetisi raksasa, mis. a{4294967295}) dan
        # RecursionError (nesting dalam, mis. 500 kurung dalam cap)
        # bukan re.error — tanpa ini keduanya lolos jadi traceback.
        raise ValueError(f"regex tidak valid "
                         f"({type(exc).__name__}): "
                         f"{_pendek(str(exc))}")
    muatan = json.dumps({"pola": pola, "teks": teks, "mode": mode,
                         "min": minimum}).encode("utf-8")
    try:
        proc = subprocess.Popen([sys.executable, "-c", _REGEX_WORKER],
                                stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE,
                                env=_env_saring(),
                                start_new_session=True)
    except OSError as exc:
        raise ValueError(f"worker regex gagal dijalankan: {exc}")
    try:
        keluar, _ = proc.communicate(
            muatan, timeout=REGEX_TIMEOUT if timeout is None else timeout)
    except subprocess.TimeoutExpired:
        _bunuh_grup(proc)
        raise ValueError("regex melewati batas waktu "
                         f"{REGEX_TIMEOUT if timeout is None else timeout}"
                         " detik (pola katastrofik/ReDoS?) — ditolak")
    try:
        hasil = parse_json_strict(keluar, 64 * 1024, "hasil worker regex")
    except SafeIOError as exc:
        raise ValueError(f"worker regex gagal: {exc}")
    if not isinstance(hasil, dict):
        raise ValueError("worker regex gagal: hasil bukan objek")
    if "galat" in hasil:
        raise ValueError(f"regex tidak valid: "
                         f"{_pendek(str(hasil['galat']))}")
    return hasil

HERE = Path(__file__).resolve().parent
ABAIKAN_DIR = {".git", "__pycache__", "target"}
ABAIKAN_AKHIR = (".pyc",)
# M-10 fix4 + EGM-B-2 fix4-b2: berkas metadata rumah — bukan isi
# kanvas/kanonis, jadi tidak boleh masuk inventaris/keputusan.
# canvas_base.json ditulis pembuat kanvas (CANVAS_BASE) di ROOT
# kanvas; merge-gate-post.json ditulis post sendiri (--report-out)
# di root pohon. Pengecualian HANYA di root: nama yang sama di
# subdirektori adalah konten sumber sah dan harus tetap masuk
# inventaris (dulu pencocokan basename di kedalaman mana pun membuat
# references/canvas_base.json hilang dari merge tanpa terdeteksi).
ABAIKAN_BERKAS = {"canvas_base.json", "merge-gate-post.json"}


def seg_root_abaian(rel):
    return rel.split("/")[0] in ABAIKAN_DIR


def _hash_abaian(p, cap=BATAS_BERKAS):
    """Hash streaming berkas abaian/metadata snapshot: O_NOFOLLOW +
    cap; hardlink tidak ditolak di sini (metadata laporan memang
    diperiksa jalur P28/preflight; .git sah berisi hardlink)."""
    h = hashlib.sha256()
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        if not stat_mod.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError(f"entri abaian bukan reguler: {p}")
        total = 0
        while True:
            potong = os.read(fd, 1024 * 1024)
            if not potong:
                break
            total += len(potong)
            if total > cap:
                raise ValueError(f"berkas abaian melebihi cap: {p}")
            h.update(potong)
    finally:
        os.close(fd)
    return h.hexdigest()


def _inventaris(d, sertakan_metadata=False, sertakan_abaian=False):
    """{path-relatif: sidik} semua entri konten di bawah d.

    Gabungan kereta 4 + P19, yang lebih ketat menang: symlink/
    FIFO/device/socket/hardlink konten ditolak eksplisit (kereta 4;
    P19 mencatat symlink sebagai target — ditolak di sini supaya
    symlink tidak pernah menyamar/menghilang, lihat catatan-gabung),
    tiap berkas dibaca ber-cap lewat safe_io (32 MiB/berkas,
    100.000 berkas, 512 MiB total), mode exec+special masuk sidik
    (perubahan mode saja = perubahan, P19), abaian direktori hanya
    root (.git/target; __pycache__ per-paket) sehingga target/
    bersarang adalah konten, berkas .git/target root (worktree)
    diabaikan tapi wajib reguler, root symlink ditolak, galat walk
    mengangkat ValueError. sertakan_metadata/abaian (snapshot
    mutasi P22 + perbaikan EGM gabungan): metadata root + isi
    abaian ikut dicatat sebagai HASH ISI + mode penuh (rw ikut),
    bukan ukuran+mode saja — tulis ulang sama-ukuran pada
    .git/config/target/__pycache__/*.pyc selama invarian
    terdeteksi; __pycache__ tidak lagi dipangkas dari snapshot.
    Entri non-reguler di abaian dicatat apa adanya, symlink abaian
    beserta TARGET-nya (EGM r2: retarget symlink .git/config
    selama invarian = snapshot berubah = MUTASI, bukan hanya
    tipe+mode yang sama). Snapshot yang sama juga mencatat
    mode penuh + keberadaan direktori konten (termasuk dir kosong
    dan root ".") — chmod/mkdir direktori konten selama invarian
    terdeteksi; inventaris biasa (tanpa snapshot) tidak berubah,
    jadi keputusan K/V merge tetap per berkas. Total byte
    abaian yang di-hash ber-cap MAX_POHON_BYTES (fail-closed)."""
    d = Path(d)
    if d.is_symlink() or not d.is_dir():
        raise ValueError("direktori tidak ditemukan/bukan direktori/"
                         f"symlink: {_pendek(str(d))}")
    out = {}
    total = 0
    total_abaian = 0

    def _catat_abaian(rel, p, st, mode_penuh):
        nonlocal total_abaian
        if len(out) >= MAX_POHON_BERKAS:
            raise ValueError("pohon melebihi cap "
                             f"{MAX_POHON_BERKAS} berkas — ditolak")
        if stat_mod.S_ISLNK(st.st_mode):
            # Target ikut dicatat (cermin _sidik_terabaikan): dua
            # symlink bertipe+mode sama tapi target beda adalah
            # mutasi, mis. .git/config ditarget ulang ke config
            # berkunci eksekusi selama invarian (EGM r2 K2.3.3).
            out[rel] = (f"abaian-symlink:{os.readlink(p)}"
                        f":m{mode_penuh:o}")
            return
        if not stat_mod.S_ISREG(st.st_mode):
            out[rel] = ("abaian-nonreguler:"
                        f"{stat_mod.S_IFMT(st.st_mode):o}"
                        f":m{mode_penuh:o}")
            return
        total_abaian += st.st_size
        if total_abaian > MAX_POHON_BYTES:
            raise ValueError("abaian melebihi cap "
                             f"{MAX_POHON_BYTES} byte — ditolak")
        out[rel] = (f"abaian:{_hash_abaian(p, cap=MAX_POHON_BYTES)}"
                    f":m{mode_penuh:o}")

    def _galat_walk(exc):
        raise ValueError(f"direktori tidak terbaca: "
                         f"{_pendek(str(exc.filename))}")

    if sertakan_abaian:
        # Root pohon sendiri ikut snapshot direktori konten
        # (cermin _sidik_direktori_konten di digest).
        out["."] = ("dir:m"
                    f"{stat_mod.S_IMODE(os.lstat(d).st_mode) & 0o7777:o}")
    for akar, dirs, files in os.walk(d, followlinks=False,
                                     onerror=_galat_walk):
        akar_p = Path(akar)
        rel_akar = akar_p.relative_to(d).as_posix()
        simpan = []
        for nama in sorted(dirs):
            rel = nama if rel_akar == "." else f"{rel_akar}/{nama}"
            seg_dir = rel.split("/")
            abaian_dir = (nama == "__pycache__"
                          or (rel_akar == "." and nama in ABAIKAN_DIR)
                          or seg_root_abaian(rel)
                          or "__pycache__" in seg_dir)
            if (akar_p / nama).is_symlink():
                raise ValueError(
                    f"direktori abaian symlink: {rel}" if abaian_dir
                    else f"symlink direktori ditolak: {rel}")
            if abaian_dir and not sertakan_abaian and (
                    nama == "__pycache__"
                    or (rel_akar == "." and nama in ABAIKAN_DIR)):
                continue
            if sertakan_abaian:
                # Snapshot: direktori abaian DAN konten sama-sama
                # tercatat mode penuhnya (EGM r2 K2.4) — dir konten
                # kosong yang baru muncul pun mengubah snapshot.
                if len(out) >= MAX_POHON_BERKAS:
                    raise ValueError("pohon melebihi cap "
                                     f"{MAX_POHON_BERKAS} berkas "
                                     "— ditolak")
                _st_dir = os.lstat(akar_p / nama)
                out[rel] = (
                    ("abaian-dir:m" if abaian_dir else "dir:m")
                    + f"{stat_mod.S_IMODE(_st_dir.st_mode) & 0o7777:o}")
            simpan.append(nama)
        dirs[:] = simpan
        for nama in sorted(files):
            rel = nama if rel_akar == "." else f"{rel_akar}/{nama}"
            p = akar_p / nama
            st = os.lstat(p)
            mode_penuh = stat_mod.S_IMODE(st.st_mode) & 0o7777
            mode = mode_penuh & 0o7111
            if rel_akar == "." and nama in ABAIKAN_DIR:
                if not stat_mod.S_ISREG(st.st_mode):
                    raise ValueError(f"entri abaian bukan reguler: {rel}")
                if sertakan_abaian:
                    _catat_abaian(rel, p, st, mode_penuh)
                continue
            if seg_root_abaian(rel) or "__pycache__" in rel.split("/") \
                    or rel.endswith(ABAIKAN_AKHIR):
                if not sertakan_abaian:
                    # Tanpa snapshot, cabang ini praktis hanya *.pyc
                    # (dir abaian dipangkas): wajib reguler seperti lama.
                    if not stat_mod.S_ISREG(st.st_mode):
                        raise ValueError(
                            f"entri abaian bukan reguler: {rel}")
                    continue
                _catat_abaian(rel, p, st, mode_penuh)
                continue
            if rel in ABAIKAN_BERKAS:
                if not stat_mod.S_ISREG(st.st_mode):
                    raise ValueError(f"entri metadata bukan reguler: {rel}")
                if sertakan_metadata:
                    out[rel] = (f"metadata:{_hash_abaian(p)}"
                                f":m{mode_penuh:o}")
                continue
            data = _baca_reguler(p, MAX_BERKAS_BYTES,
                                 f"berkas pohon {rel}")
            total += len(data)
            if len(out) >= MAX_POHON_BERKAS or total > MAX_POHON_BYTES:
                raise ValueError("pohon melebihi cap "
                                 f"{MAX_POHON_BERKAS} berkas / "
                                 f"{MAX_POHON_BYTES} byte — ditolak")
            out[rel] = f"{hashlib.sha256(data).hexdigest()}:m{mode:o}"
    return out


def _biner_bytes(isi):
    try:
        isi.decode("utf-8")
        return False
    except UnicodeDecodeError:
        return True


def _baris(path):
    """Baris berkas konflik: hilang -> []; ada tapi bukan reguler/
    symlink/hardlink/melebihi cap -> ValueError (bukan [] diam)."""
    data = _baca_reguler(path, MAX_BERKAS_BYTES, "berkas konflik",
                         boleh_hilang=True)
    if data is None:
        return []
    return data.decode("utf-8", "replace").splitlines()


def _baris_ditambah(dasar, baru):
    """Baris di `baru` yang tidak ada di `dasar` — sebagai MULTISET
    (collections.Counter), bukan himpunan (M-4 fix1): selisih himpunan
    buta terhadap multiplisitas — kanonis yang menggandakan satu baris
    lalu kehilangan satu salinannya di merge lolos sebagai "ada"."""
    return collections.Counter(baru) - collections.Counter(dasar)


def _baris_dihapus(dasar, baru):
    """Baris di `dasar` yang tidak ada di `baru` — sebagai multiset
    (M-4 fix1)."""
    return collections.Counter(dasar) - collections.Counter(baru)


def _json_ketat(teks, konteks, cap=MAX_BASE_BYTES):
    """Parse JSON fail-closed lewat safe_io.parse_json_strict —
    SATU parser ketat untuk semua modul (kereta 4): kunci duplikat
    di semua level (termasuk varian escape unicode), konstanta
    NaN/Infinity/-Infinity, float tak-hingga (1e999), integer
    >19 digit, nesting >100, BOM, surrogate lone, dan null byte
    semuanya ditolak. Semua kegagalan ValueError bersih dengan
    echo kunci asing terpotong pendek."""
    try:
        return parse_json_strict(teks, cap, konteks)
    except SafeIOError as exc:
        raise ValueError(str(exc))


def _beda_dir(*dirs):
    """Semua direktori peran wajib berbeda dan tidak bersarang
    (P20): base==kanvas membuat V kosong dan base==kanonis membuat
    K kosong — keduanya meloloskan regresi sebagai merge sah."""
    terlihat = {}
    for nama, d in dirs:
        if not isinstance(d, (str, os.PathLike)) or not str(d).strip():
            raise ValueError(f"direktori {nama} kosong/bukan path")
        kunci = str(Path(d).resolve())
        if kunci in terlihat:
            raise ValueError(
                f"direktori {nama} sama dengan {terlihat[kunci]}: "
                f"{_pendek(str(d))}")
        for lain_kunci, lain_nama in terlihat.items():
            if kunci.startswith(lain_kunci + "/") or \
                    lain_kunci.startswith(kunci + "/"):
                raise ValueError(
                    f"direktori {nama} bersarang dengan {lain_nama}: "
                    f"{_pendek(str(d))}")
        terlihat[kunci] = nama


def _baca_base(canvas_dir, base_dir):
    """CANVAS_BASE: --base-dir eksplisit menang; kalau tidak ada, baca
    canvas_base.json di kanvas. Kembalikan (base_dir, base_sha).
    Isi divalidasi ketat (kereta 4 + P20): JSON ketat safe_io
    (duplikat/konstanta/ekor parser ditolak), objek, base_dir string
    non-kosong, base_sha string bila ada, berkas ber-cap 64 KiB dan
    bukan symlink/hardlink/FIFO, path relatif dijangkar ke kanvas
    (bukan cwd pemanggil), base wajib ada dan berbeda/tidak
    bersarang dengan kanvas. base_sha snapshot tidak bisa
    diverifikasi tanpa git — dilaporkan apa adanya, tidak diklaim."""
    if base_dir:
        if not isinstance(base_dir, str) or not base_dir.strip():
            raise ValueError("--base-dir kosong/bukan string")
        _beda_dir(("base", base_dir), ("kanvas", canvas_dir))
        return str(base_dir), None
    meta = Path(canvas_dir) / "canvas_base.json"
    data_mentah = _baca_reguler(meta, MAX_BASE_BYTES,
                                "canvas_base.json", boleh_hilang=True)
    if data_mentah is None:
        raise ValueError("tanpa CANVAS_BASE, merge ditolak — kanvas tidak "
                         "punya canvas_base.json dan --base-dir tidak "
                         "diberikan (lihat references/merge-gate.md)")
    try:
        data = _json_ketat(data_mentah, "canvas_base.json")
    except ValueError as exc:
        if "canvas_base.json" in str(exc):
            raise
        raise ValueError(f"canvas_base.json tidak valid: {exc}")
    if not isinstance(data, dict):
        raise ValueError("canvas_base.json harus objek JSON "
                         "{base_dir, base_sha}, bukan "
                         f"{type(data).__name__} — merge ditolak")
    base_dir = data.get("base_dir")
    if not isinstance(base_dir, str) or not base_dir.strip():
        raise ValueError("canvas_base.json base_dir harus string "
                         "non-kosong — merge ditolak")
    if len(base_dir) > MAX_CMD_LEN:
        raise ValueError("canvas_base.json base_dir melebihi "
                         f"{MAX_CMD_LEN} karakter — merge ditolak")
    base_sha = data.get("base_sha")
    if "base_sha" in data and not isinstance(base_sha, str):
        raise ValueError("canvas_base.json base_sha harus string — "
                         "merge ditolak")
    jalur = Path(base_dir)
    if not jalur.is_absolute():
        jalur = Path(canvas_dir) / jalur
    if jalur.is_symlink() or not jalur.is_dir():
        raise ValueError(f"base_dir tidak ditemukan: "
                         f"{_pendek(base_dir)}")
    _beda_dir(("base", jalur), ("kanvas", canvas_dir))
    return str(jalur), base_sha


def cmd_pre(base_dir, canon_dir, canvas_dir):
    """(a) Sebelum merge: K, V, KONFLIK + keputusan per berkas."""
    _beda_dir(("base", base_dir), ("kanonis", canon_dir),
              ("kanvas", canvas_dir))
    base = _inventaris(base_dir)
    kanon = _inventaris(canon_dir)
    kanvas = _inventaris(canvas_dir)
    semua = set(base) | set(kanon) | set(kanvas)
    k = sorted(p for p in semua if base.get(p) != kanon.get(p))
    v = sorted(p for p in semua if base.get(p) != kanvas.get(p))
    konflik = sorted(set(k) & set(v))
    keputusan = {}
    for p in v:
        if p in konflik:
            keputusan[p] = "merge-3-arah"
        elif p not in kanvas:
            keputusan[p] = "hapus (kanvas menghapus)"
        elif p not in kanon:
            keputusan[p] = "salin (berkas baru)"
        else:
            keputusan[p] = "salin"
    for p in k:
        if p not in v:
            keputusan[p] = "jangan-sentuh"
    return {"base_dir": str(base_dir), "kanon_dir": str(canon_dir),
            "canvas_dir": str(canvas_dir), "K": k, "V": v,
            "KONFLIK": konflik, "keputusan": keputusan}


def _validasi_invariant(entri):
    """Skema invarian ketat (P21): entri rusak = gagal, bukan crash
    dan bukan lolos vakum. Tepat satu file/cmd, kunci asing ditolak,
    min int >= 1, regex cmd wajib grup tangkap, expect string
    (kereta 4: int tidak dikoersi), expect_prefix non-kosong.
    Kembalikan alasan rusak atau None."""
    if not isinstance(entri, dict):
        return "entri bukan pemetaan"
    asing = set(entri) - KUNCI_INVARIAN
    if asing:
        return f"kunci asing {_pendek(sorted(map(str, asing)))}"
    if not isinstance(entri.get("id"), str) or not entri["id"].strip():
        return "id kosong/bukan string"
    if ("file" in entri) == ("cmd" in entri):
        return "wajib tepat satu dari file/cmd"
    if "regex" in entri:
        if not isinstance(entri["regex"], str) or not entri["regex"]:
            return "regex kosong/bukan string"
        if len(entri["regex"]) > MAX_REGEX_LEN:
            return f"regex melebihi {MAX_REGEX_LEN} karakter"
        try:
            pola = re.compile(entri["regex"])
        except (re.error, OverflowError, RecursionError) as exc:
            return (f"regex tidak valid ({type(exc).__name__}): "
                    f"{_pendek(str(exc))}")
        if "cmd" in entri and pola.groups < 1:
            return "regex cmd tanpa grup tangkap"
    if "file" in entri:
        if not isinstance(entri["file"], str) or not entri["file"]:
            return "file kosong/bukan string"
        if "regex" not in entri:
            return "invarian file tanpa regex"
        minimum = entri.get("min", 1)
        if type(minimum) is not int or minimum < 1:
            return "min harus int >= 1"
        if "expect" in entri or "expect_prefix" in entri:
            return "invarian file tidak memakai expect"
    else:
        if not isinstance(entri["cmd"], str) or not entri["cmd"].strip():
            return "cmd kosong/bukan string"
        if len(entri["cmd"]) > MAX_CMD_LEN:
            return f"cmd melebihi {MAX_CMD_LEN} karakter"
        if "min" in entri:
            return "invarian cmd tidak memakai min"
        if "expect" not in entri and "expect_prefix" not in entri:
            return "invarian cmd tanpa expect/expect_prefix"
        if "expect_prefix" in entri and (
                not isinstance(entri["expect_prefix"], str)
                or not entri["expect_prefix"]):
            return "expect_prefix kosong/bukan string"
        if "expect" in entri and not isinstance(entri["expect"], str):
            return "expect harus string (kutip angkanya)"
        if "regex" in entri and "expect" not in entri:
            return "regex cmd tanpa expect"
        if "expect" in entri and "expect_prefix" in entri:
            return "expect dan expect_prefix bersamaan"
    return None


def _cek_invariant(entri, cwd):
    """Satu invarian -> (lolos, detail).

    Tipe field penentu divalidasi ketat dan TIDAK dikoersi: `min`
    wajib int non-bool >= 1 (bool/float/string/nol/negatif = invarian
    gagal — int(False)=0 dan int(0.9)=0 dulu meloloskan invarian
    yang tidak pernah cocok), file/cmd/regex/expect/expect_prefix
    wajib string (expect: true dulu lolos melawan output "True"
    lewat str()). Bentuk entri yang ambigu (file+cmd, expect+
    expect_prefix, min tanpa file, dst.) gagal bersih.

    Kereta 4: berkas invarian wajib di dalam cwd, reguler bukan
    symlink/hardlink/FIFO, dibaca ber-cap lewat safe_io; output
    perintah streaming ber-cap 1 MiB; regex lewat worker
    ber-timeout. Semua pelanggaran = invarian GAGAL (False, detail
    pendek), bukan hang dan bukan lolos diam."""
    if not isinstance(entri, dict):
        return False, f"?: entri invarian harus pemetaan, bukan " \
                      f"{type(entri).__name__}"
    rusak = _validasi_invariant(entri)
    if rusak:
        return False, (f"{_pendek(str(entri.get('id', '?')), 64)}: "
                       f"invarian rusak: {rusak}")
    iid = _pendek(str(entri.get("id", "?")), 64).strip("'")
    if "file" in entri and "cmd" in entri:
        return False, f"{iid}: invarian ambigu — file dan cmd sekaligus"
    if "file" in entri:
        asing = set(entri) & {"expect", "expect_prefix"}
        if asing:
            return False, (f"{iid}: invarian file tidak boleh memuat "
                           f"{sorted(asing)}")
        if not isinstance(entri["file"], str) or not entri["file"]:
            return False, f"{iid}: file harus string non-kosong"
        if not isinstance(entri.get("regex"), str) or not entri["regex"]:
            return False, f"{iid}: regex harus string non-kosong"
        minimum = entri.get("min", 1)
        if type(minimum) is not int or minimum < 1:
            return False, (f"{iid}: min harus int >= 1, bukan "
                           f"{_pendek(minimum)} "
                           f"({type(minimum).__name__})")
        # Berkas sasaran wajib DI DALAM cwd: path absolut / "../"
        # keluar pohon ditolak (invarian tidak boleh membaca berkas
        # di luar pohon yang dinilai).
        akar = Path(cwd).resolve()
        p = (akar / entri["file"]).resolve() \
            if not Path(entri["file"]).is_absolute() else None
        if p is None or (p != akar and akar not in p.parents):
            return False, (f"{iid}: file di luar direktori invarian "
                           f"ditolak: {_pendek(entri['file'])}")
        # resolve() mengikuti symlink komponen; berkas akhir tetap
        # diperiksa lstat di jalur ASLI supaya symlink berkasnya
        # sendiri tertangkap, bukan hanya targetnya.
        p_asli = Path(cwd) / entri["file"]
        try:
            data = _baca_reguler(p_asli, MAX_TEKS_INVARIAN,
                                 "berkas invarian", boleh_hilang=True)
        except ValueError as exc:
            return False, f"{iid}: {exc}"
        if data is None:
            return False, (f"{iid}: berkas tidak ada: "
                           f"{_pendek(entri['file'])}")
        teks = data.decode("utf-8", "replace")
        try:
            # Hitung persis sampai 1000 (detail jujur untuk berkas
            # lazim), berhenti di minimum bila minimum lebih besar.
            hasil = _regex_berbatas(entri["regex"], teks,
                                    mode="hitung",
                                    minimum=max(minimum, 1000))
        except ValueError as exc:
            return False, f"{iid}: {exc}"
        jumlah = hasil.get("jumlah", 0)
        if jumlah >= minimum:
            return True, f"{iid}: {jumlah} cocok (>= {minimum})"
        return False, (f"{iid}: hanya {jumlah} cocok "
                       f"(butuh >= {minimum}) untuk "
                       f"{_pendek(entri['regex'])}")
    if "min" in entri:
        return False, f"{iid}: min hanya untuk invarian file"
    if not isinstance(entri.get("cmd"), str) or not entri["cmd"]:
        return False, f"{iid}: cmd harus string non-kosong"
    for _f in ("expect", "expect_prefix", "regex"):
        if _f in entri and not isinstance(entri[_f], str):
            return False, (f"{iid}: {_f} harus string (kutip angkanya), "
                           f"bukan {_pendek(entri[_f])}")
        if _f in entri and len(entri[_f]) > MAX_CMD_LEN:
            return False, f"{iid}: {_f} melebihi {MAX_CMD_LEN} karakter"
    if "expect" in entri and "expect_prefix" in entri:
        return False, f"{iid}: invarian ambigu — expect dan expect_prefix"
    if "expect_prefix" in entri and "regex" in entri:
        return False, f"{iid}: invarian ambigu — expect_prefix dan regex"
    # Timeout 300 detik (bukan 120): run_judge --self-test butuh ~65 dtk
    # sendiri dan pernah dibunuh tepat 300 dtk tiga kali di CI (fix17) —
    # 120 dtk terlalu ketat bila mesin sibuk (invarian ini sempat gagal
    # hanya karena timeout saat CI jalan bersamaan). Output kini
    # streaming ber-cap 1 MiB (stdout+stderr): `yes` dibunuh segrup.
    try:
        kode, keluar, _galat = _jalankan_bercap(entri["cmd"], cwd)
    except ValueError as exc:
        return False, f"{iid}: {exc}"
    out = keluar.decode("utf-8", "replace").strip()
    if kode != 0:
        return False, f"{iid}: exit {kode}: {_pendek(out[:200])}"
    if "expect" in entri and "regex" in entri:
        try:
            hasil = _regex_berbatas(entri["regex"], out)
        except ValueError as exc:
            return False, f"{iid}: {exc}"
        grup1 = hasil["grup"][0] if hasil.get("cocok") \
            and hasil.get("lastindex") else None
        if grup1 is not None and grup1 == entri["expect"]:
            return True, (f"{iid}: {_pendek(grup1)} == "
                          f"{_pendek(entri['expect'])}")
        return False, (f"{iid}: regex {_pendek(entri['regex'])} atas "
                       f"{_pendek(out[:120])} != expect "
                       f"{_pendek(entri['expect'])}")
    if "expect_prefix" in entri:
        if out.startswith(entri["expect_prefix"]):
            return True, (f"{iid}: awalan cocok "
                          f"{_pendek(entri['expect_prefix'])}")
        return False, (f"{iid}: {_pendek(out[:40])} tidak berawalan "
                       f"{_pendek(entri['expect_prefix'])}")
    if "expect" in entri:
        if out == entri["expect"]:
            return True, f"{iid}: {_pendek(out)} == expect"
        return False, (f"{iid}: {_pendek(out)} != expect "
                       f"{_pendek(entri['expect'])}")
    return False, f"{iid}: invarian tanpa expect/expect_prefix/regex"


def _muat_invariants(jalur):
    # yaml_lite.load_file sudah membaca lewat safe_io ber-cap
    # (FIFO/device ditolak), tetapi mengikuti symlink; periksa
    # lstat dulu supaya symlink/hardlink invariants.yaml ditolak.
    _cek_reguler(jalur, "invariants.yaml")
    import yaml_lite
    try:
        data = yaml_lite.load_file(jalur)
    except ValueError:
        raise  # YamlLiteError (termasuk kunci duplikat) sudah bersih
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(f"invariants tidak terbaca "
                         f"({_pendek(str(jalur))}): {exc}")
    if not isinstance(data, list):
        raise ValueError(f"invariants.yaml harus daftar entri: "
                         f"{_pendek(str(jalur))}")
    if not data:
        raise ValueError("invariants.yaml harus daftar entri "
                         f"tak-kosong: {_pendek(str(jalur))}")
    for entri in data:
        if not isinstance(entri, dict):
            raise ValueError(
                "invariants.yaml entri harus pemetaan, bukan "
                f"{type(entri).__name__}: {_pendek(str(jalur))}")
    ids = [e["id"] for e in data
           if isinstance(e.get("id"), str) and e["id"].strip()]
    if len(ids) != len(set(ids)):
        raise ValueError("id invarian duplikat")
    return data


def _id_echo(nilai):
    """Echo id invarian di hasil JSON: pendek seperti detail
    (EGM keamanan M2 — id 200.000 karakter dulu diecho utuh,
    output 200.268 byte). Id lazim (<=64 karakter / int) utuh."""
    if isinstance(nilai, str):
        return nilai if len(nilai) <= 64 else nilai[:64] + "..."
    if isinstance(nilai, int) and not isinstance(nilai, bool):
        return nilai
    return _pendek(nilai, 64)


def _jalankan_entri_invariants(entri_list, cwd, invariants_path):
    hasil = []
    ok = True
    for entri in entri_list:
        lolos, detail = _cek_invariant(entri, cwd)
        hasil.append({"id": _id_echo(entri.get("id", "?")),
                      "lolos": lolos, "detail": detail})
        ok = ok and lolos
    return {"dir": str(cwd), "invariants": str(invariants_path),
            "hasil": hasil, "ok": ok}


def cmd_invariants(cwd, invariants_path):
    """Jalankan semua invarian atas satu direktori. Berkas ini
    dipercaya operator (C-5): entri cmd dieksekusi shell=True —
    hanya untuk berkas invarian utama/eksplisit, BUKAN union
    merged (lihat _cmd_invariants_union_merged)."""
    return _jalankan_entri_invariants(
        _muat_invariants(invariants_path), cwd, invariants_path)


def _cmd_invariants_union_merged(cwd, merged_path, entri_utama,
                                 hasil_utama):
    """Union K1-2 atas merged/invariants.yaml (K1c-1): berkas
    merged adalah tulisan kanvas yang sedang diverifikasi, belum
    tepercaya — union HANYA menjalankan entri file/regex.
    Entri cmd merged yang identik persis (id + seluruh field)
    dengan entri berkas invarian utama sudah terwakili run utama:
    tidak dijalankan ulang (tanpa side-effect dobel), hasil utama
    dicerminkan. Entri cmd baru/berbeda (termasuk expect saja
    beda — jalur update angka) = gagal eksplisit TANPA eksekusi;
    operator yang menyetujui menjalankannya lewat --invariants
    merged/invariants.yaml eksplisit (berkas utama = merged,
    union terlewati karena isi identik). Entri rusak/ambigu
    (file+cmd, tanpa id) ikut jalur cmd bila memuat kunci cmd:
    gagal tanpa eksekusi, bukan lolos diam."""
    utama = {}
    for entri, h in zip(entri_utama, hasil_utama):
        if isinstance(entri.get("id"), str):
            utama[entri["id"]] = (entri, h["lolos"])
    hasil = []
    ok = True
    for entri in _muat_invariants(merged_path):
        iid = _id_echo(entri.get("id", "?"))
        if "cmd" in entri:
            pasangan = utama.get(entri["id"]) \
                if isinstance(entri.get("id"), str) else None
            if pasangan is not None and pasangan[0] == entri:
                lolos = pasangan[1]
                detail = (f"{iid}: cmd identik invarian utama — "
                          "terwakili run utama, tidak dijalankan "
                          f"ulang (utama {'lolos' if lolos else 'gagal'})")
            else:
                lolos = False
                detail = (f"{iid}: cmd merged baru/berbeda dari "
                          "invarian utama — tidak dieksekusi "
                          "(union merged hanya file/regex; "
                          "persetujuan operator lewat --invariants "
                          "merged/invariants.yaml eksplisit)")
        else:
            lolos, detail = _cek_invariant(entri, cwd)
        hasil.append({"id": iid, "lolos": lolos, "detail": detail})
        ok = ok and lolos
    return {"dir": str(cwd), "invariants": str(merged_path),
            "hasil": hasil, "ok": ok}


def _digest_inventaris(inv):
    """Digest kanonis inventaris {path: sidik} (P25)."""
    bahan = json.dumps(inv, sort_keys=True, ensure_ascii=True,
                       separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(bahan).hexdigest()


def _sidik_terabaikan(d):
    """Sidik isi terabaikan non-.git (perbaikan EGM gabungan):
    target root, __pycache__ semua level, *.pyc — hash isi + mode
    PENUH (bit rw ikut) per berkas, mode direktori, target
    symlink/nonreguler apa adanya. Laporan post + preflight
    mengikat dict ini (lewat field sidik_terabaikan_merged dan
    digest_merged) supaya payload .pyc/target yang ditukar
    sesudah gerbang = laporan basi. .git tidak diikat di sini:
    wilayahnya scan terlindungi P29 (termasuk scan kunci eksekusi
    config fail-closed cap 1 MiB EGM r2, indireksi commondir/
    gitdir dan remote.*.uploadpack/receivepack EGM r3) + snapshot
    hash mutasi; mengikat .git akan membasikan laporan oleh
    operasi git rutin. Konsekuensi yang dinyatakan: perubahan
    .git jinak-ke-jinak sesudah laporan lolos (yang tertangkap
    hanya eksekusi/rusak/>cap/indireksi), dan config global/
    sistem git di luar merged tidak di-scan. Cap jumlah/total
    sama dengan cap pohon."""
    d = Path(d)
    out = {}
    total = 0

    def _catat(rel, p):
        nonlocal total
        if len(out) >= MAX_POHON_BERKAS:
            raise ValueError("terabaikan melebihi cap "
                             f"{MAX_POHON_BERKAS} entri — ditolak")
        st = os.lstat(p)
        mode_penuh = stat_mod.S_IMODE(st.st_mode) & 0o7777
        if stat_mod.S_ISLNK(st.st_mode):
            out[rel] = (f"abaian-symlink:{os.readlink(p)}"
                        f":m{mode_penuh:o}")
        elif stat_mod.S_ISDIR(st.st_mode):
            out[rel] = f"abaian-dir:m{mode_penuh:o}"
        elif not stat_mod.S_ISREG(st.st_mode):
            out[rel] = ("abaian-nonreguler:"
                        f"{stat_mod.S_IFMT(st.st_mode):o}"
                        f":m{mode_penuh:o}")
        else:
            total += st.st_size
            if total > MAX_POHON_BYTES:
                raise ValueError("terabaikan melebihi cap "
                                 f"{MAX_POHON_BYTES} byte — ditolak")
            out[rel] = (f"abaian:{_hash_abaian(p, cap=MAX_POHON_BYTES)}"
                        f":m{mode_penuh:o}")

    def _galat_walk(exc):
        raise ValueError("direktori tidak terbaca: "
                         f"{_pendek(str(exc.filename))}")

    for akar, dirs, files in os.walk(d, followlinks=False,
                                     onerror=_galat_walk):
        akar_p = Path(akar)
        rel_akar = akar_p.relative_to(d).as_posix()
        simpan = []
        for nama in sorted(dirs):
            rel = nama if rel_akar == "." else f"{rel_akar}/{nama}"
            seg = rel.split("/")
            if ".git" in seg:
                continue
            if seg[0] == "target" or "__pycache__" in seg:
                _catat(rel, akar_p / nama)
                if (akar_p / nama).is_symlink():
                    continue
            simpan.append(nama)
        dirs[:] = simpan
        for nama in sorted(files):
            rel = nama if rel_akar == "." else f"{rel_akar}/{nama}"
            seg = rel.split("/")
            if ".git" in seg:
                continue
            if seg[0] == "target" or "__pycache__" in seg \
                    or rel.endswith(ABAIKAN_AKHIR):
                _catat(rel, akar_p / nama)
    return out


def _sidik_direktori_konten(d):
    """Sidik direktori konten (EGM r2 K2.4): {rel: dir:m<mode
    penuh>} untuk root "." + tiap direktori konten, termasuk dir
    kosong — chmod 777 direktori konten atau dir kosong baru
    sesudah laporan mengubah digest (laporan basi), cermin
    catatan direktori di snapshot _inventaris(sertakan_abaian).
    Direktori abaian (root .git/target, __pycache__ semua level)
    dipangkas: wilayahnya sidik terabaikan/snapshot abaian.
    Symlink direktori konten dicatat targetnya dan tidak diikuti
    (inventaris biasa menolaknya; ini pertahanan jalur digest
    langsung). Cap jumlah sama dengan cap pohon, fail-closed."""
    d = Path(d)
    st_root = os.lstat(d)
    mode_root = stat_mod.S_IMODE(st_root.st_mode) & 0o7777
    if stat_mod.S_ISLNK(st_root.st_mode):
        return {".": f"dir-symlink:{os.readlink(d)}:m{mode_root:o}"}
    out = {".": f"dir:m{mode_root:o}"}

    def _galat_walk(exc):
        raise ValueError("direktori tidak terbaca: "
                         f"{_pendek(str(exc.filename))}")

    for akar, dirs, _files in os.walk(d, followlinks=False,
                                      onerror=_galat_walk):
        akar_p = Path(akar)
        rel_akar = akar_p.relative_to(d).as_posix()
        simpan = []
        for nama in sorted(dirs):
            rel = nama if rel_akar == "." else f"{rel_akar}/{nama}"
            seg = rel.split("/")
            if nama == "__pycache__" or "__pycache__" in seg \
                    or seg[0] in (".git", "target"):
                continue  # abaian: dipangkas, bukan konten
            if len(out) >= MAX_POHON_BERKAS:
                raise ValueError("direktori konten melebihi cap "
                                 f"{MAX_POHON_BERKAS} entri — ditolak")
            st = os.lstat(akar_p / nama)
            mode_penuh = stat_mod.S_IMODE(st.st_mode) & 0o7777
            if stat_mod.S_ISLNK(st.st_mode):
                out[rel] = (f"dir-symlink:{os.readlink(akar_p / nama)}"
                            f":m{mode_penuh:o}")
                continue
            out[rel] = f"dir:m{mode_penuh:o}"
            simpan.append(nama)
        dirs[:] = simpan
    return out


def _digest_pohon(d, inv, sidik_terabaikan=None):
    """Digest inventaris + mode PENUH tiap berkas konten (bit rw
    ikut — chmod 666 sesudah laporan = digest berubah; sidik
    inventaris sendiri tetap exec+special supaya merged 777 vs
    kanonis 755 tidak jadi regresi merge) + sidik terabaikan
    non-.git + sidik direktori konten (mode penuh + dir kosong,
    EGM r2) (P25 + perbaikan EGM gabungan/r2)."""
    entri = []
    for rel, sidik in sorted(inv.items()):
        try:
            mode = stat_mod.S_IMODE(
                os.lstat(Path(d) / rel).st_mode) & 0o7777
        except OSError:
            mode = -1
        entri.append([rel, sidik, mode])
    if sidik_terabaikan is None:
        sidik_terabaikan = _sidik_terabaikan(d)
    bahan = json.dumps({"inventaris": entri,
                        "terabaikan": sidik_terabaikan,
                        "direktori": _sidik_direktori_konten(d)},
                       sort_keys=True, ensure_ascii=True,
                       separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(bahan).hexdigest()


# Kunci [core] yang nilainya perintah yang dijalankan git
# (EGM r2 K2.3.2 + sekeluarga): kehadiran kunci saja ditandai,
# nilai kosong/false pun fail-closed — reset sah tetap ditolak
# gerbang, sama seperti hooksPath/include sebelumnya.
_KUNCI_EKSEKUSI_CORE = {"hookspath", "fsmonitor", "sshcommand",
                        "pager", "gitproxy", "askpass", "editor",
                        "alternaterefscommand"}


def _nilai_awal_config(nilai):
    """Awalan nilai config untuk cek alias !/ext::: spasi dan
    kutip ganda pembuka dibuang (git: alias x = "!evil" adalah
    alias shell; kutip tunggal BUKAN kutip di git config)."""
    if nilai is None:
        return ""
    v = nilai.strip()
    if v.startswith('"'):
        v = v[1:].lstrip()
    return v


def _label_eksekusi_config(teks):
    """Label kunci eksekusi di teks config git (EGM r2).

    Parser seksi/kunci, bukan substring: komentar yang menyebut
    fsmonitor tidak ditandai, kunci sesudah padding komentar
    tetap tertangkap, section/kunci case-insensitive, bentuk
    deprecated [filter.x], subsection [credential "..."] helper,
    kunci+section sebaris ([core] fsmonitor = ...), dan
    kelanjutan baris nilai (alias x = \\ + !evil) ditangani.
    Baris yang tidak terbaca sebagai section/kunci/komentar
    mengangkat ValueError (fail-closed: config rusak = masalah,
    bukan lolos senyap). Nilai tidak pernah di-echo ke label."""
    labels = []

    def _tambah(label):
        if label not in labels:
            labels.append(label)

    def _sub(subsection):
        return (subsection or "*")[:64]

    fisik = teks.lstrip("\ufeff").splitlines()
    section = None
    subsection = None
    i = 0
    while i < len(fisik):
        baris = fisik[i]
        i += 1
        # Kelanjutan hanya untuk baris nilai kunci=... yang
        # berakhir backslash tak-terescape; baris komentar/
        # section yang berakhir \ TIDAK menyambung (git tetap
        # membaca baris berikutnya sebagai baris sendiri).
        while True:
            s0 = baris.strip()
            if s0.startswith((";", "#", "[")) or "=" not in baris \
                    or not baris.endswith("\\"):
                break
            if (len(baris) - len(baris.rstrip("\\"))) % 2 == 0 \
                    or i >= len(fisik):
                break
            baris = baris[:-1] + fisik[i]
            i += 1
        s = baris.strip()
        if not s or s[0] in ";#":
            continue
        if s.startswith("["):
            m = re.match(
                r'\[\s*([A-Za-z0-9][A-Za-z0-9.-]*)'
                r'(?:\s+"((?:\\.|[^"\\])*)")?\s*\](.*)$', s)
            if not m:
                raise ValueError("header section tidak terbaca")
            raw = m.group(1).lower()
            if m.group(2) is not None:
                section = raw
                subsection = re.sub(r"\\(.)", r"\1", m.group(2))
            elif "." in raw:
                section, subsection = raw.split(".", 1)
            else:
                section, subsection = raw, None
            if section in ("include", "includeif"):
                _tambah(section)
            # Sisa sesudah ] boleh komentar atau kunci sebaris
            # ([core] fsmonitor = /tmp/x dibaca git sebagai kunci).
            s = m.group(3).strip()
            if not s or s[0] in ";#":
                continue
        if section is None:
            raise ValueError("kunci tanpa section")
        m = re.match(r"([A-Za-z][A-Za-z0-9-]*)\s*(?:=(.*))?$",
                     s, re.DOTALL)
        if not m:
            raise ValueError("baris kunci tidak terbaca")
        key = m.group(1).lower()
        awal = _nilai_awal_config(m.group(2))
        if section == "core" and subsection is None \
                and key in _KUNCI_EKSEKUSI_CORE:
            _tambah(f"core.{key}")
        elif section in ("include", "includeif"):
            _tambah(section)
        elif section == "credential" and key == "helper":
            _tambah("credential.helper")
        elif section == "filter" \
                and key in ("clean", "smudge", "process"):
            _tambah(f"filter.{_sub(subsection)}.{key}")
        elif section == "alias" and subsection is None \
                and awal.startswith("!"):
            _tambah(f"alias.{key} (!)")
        elif section == "pager" and subsection is None:
            _tambah(f"pager.{key}")
        elif section == "diff" and (
                (subsection is None and key == "external")
                or key in ("command", "textconv")):
            _tambah(f"diff.{_sub(subsection)}.{key}")
        elif section == "merge" and key == "driver":
            _tambah(f"merge.{_sub(subsection)}.driver")
        elif section in ("mergetool", "difftool") and key == "cmd":
            _tambah(f"{section}.{_sub(subsection)}.cmd")
        elif section == "sequence" and subsection is None \
                and key == "editor":
            _tambah("sequence.editor")
        elif section == "interactive" and subsection is None \
                and key == "difffilter":
            _tambah("interactive.difffilter")
        elif section == "gpg" and key == "program":
            _tambah("gpg.program")
        elif section in ("browser", "man") \
                and key in ("cmd", "path"):
            _tambah(f"{section}.{_sub(subsection)}.{key}")
        elif section in ("help", "web") and subsection is None \
                and key == "browser":
            _tambah(f"{section}.browser")
        elif section == "imap" and key == "tunnel":
            _tambah("imap.tunnel")
        elif section == "sendemail" and subsection is None \
                and key == "smtpserver" and "/" in awal:
            _tambah("sendemail.smtpserver (program)")
        elif section == "uploadpack" and subsection is None \
                and key == "packobjectshook":
            _tambah("uploadpack.packobjectshook")
        elif section == "remote" and key == "proxy":
            _tambah("remote.*.proxy")
        elif section == "remote" \
                and key in ("uploadpack", "receivepack"):
            # Perintah shell ssh saat fetch/push (EGM r3 K2.3.2),
            # sekeluarga remote.*.proxy/core.sshCommand; kehadiran
            # kunci saja ditandai, nilai kosong pun fail-closed.
            _tambah(f"remote.*.{key}")
        elif section in ("remote", "submodule") \
                and key in ("url", "pushurl") \
                and awal.lower().startswith("ext::"):
            _tambah(f"{section}.*.{key} (ext::)")
        elif section == "submodule" and key == "update" \
                and awal.startswith("!"):
            _tambah("submodule.*.update (!)")
        elif section == "url" \
                and key in ("insteadof", "pushinsteadof") \
                and (subsection or "").lower().startswith("ext::"):
            _tambah("url.ext::.insteadof")
    return labels


def _masalah_config_git(q, rel):
    """Scan satu berkas config git fail-closed (EGM r2 K2.3.1):
    baca ber-cap MAX_CONFIG_BYTES — config melebihi cap adalah
    TERLINDUNGI, bukan dipotong pada 1 MiB pertama sehingga
    hooksPath sesudah padding komentar lolos senyap. Symlink
    config diikuti (target itulah yang dibaca git); symlink
    putus/bukan reguler/tidak terbaca/rusak/null byte juga
    TERLINDUNGI, bukan teks kosong. O_NONBLOCK + fstat supaya
    FIFO tidak menggantung scan."""
    try:
        fd = os.open(q, os.O_RDONLY | os.O_NONBLOCK)
    except OSError:
        return [f"TERLINDUNGI {rel}: config git tidak terbaca/"
                "symlink putus di merged"]
    try:
        if not stat_mod.S_ISREG(os.fstat(fd).st_mode):
            return [f"TERLINDUNGI {rel}: config git bukan berkas "
                    "reguler di merged"]
        potongan = []
        total = 0
        while total <= MAX_CONFIG_BYTES:
            data = os.read(fd, min(65_536,
                                   MAX_CONFIG_BYTES + 1 - total))
            if not data:
                break
            potongan.append(data)
            total += len(data)
    except OSError:
        return [f"TERLINDUNGI {rel}: config git tidak terbaca "
                "di merged"]
    finally:
        os.close(fd)
    data = b"".join(potongan)
    if len(data) > MAX_CONFIG_BYTES:
        return [f"TERLINDUNGI {rel}: config git melebihi cap "
                f"{MAX_CONFIG_BYTES} byte di merged (fail-closed, "
                "tidak dipotong diam-diam)"]
    if b"\x00" in data:
        return [f"TERLINDUNGI {rel}: config git mengandung null "
                "byte di merged"]
    try:
        labels = _label_eksekusi_config(
            data.decode("utf-8", errors="replace"))
    except ValueError as exc:
        return [f"TERLINDUNGI {rel}: config git tidak terbaca "
                f"({exc}) di merged"]
    if labels:
        return [f"TERLINDUNGI {rel}: kunci eksekusi config git "
                f"di merged: {', '.join(labels[:8])}"]
    return []


def _scan_terlindungi(merged_dir, merged_inv):
    """P29: payload path terabaikan + marker konflik.

    Hook hanya bila executable/symlink; MERGE_MSG basi saja bukan
    keadaan belum selesai; ======= hanya marker bila ada
    <<<<<<</>>>>>>> di berkas sama (judul setext Markdown sah).
    Abaian selaras inventaris gabungan: .git/target hanya root,
    __pycache__ per-paket, *.pyc; target bersarang adalah konten.
    Config git (.git/config, config.worktree, config di bawah
    .git/modules/.git/worktrees, dan .gitmodules konten) di-scan
    fail-closed ber-cap MAX_CONFIG_BYTES untuk kunci eksekusi
    (EGM r2, termasuk remote.*.uploadpack/receivepack EGM r3):
    melebihi cap/tidak terbaca/rusak = TERLINDUNGI, bukan
    dipotong atau dianggap kosong. Kehadiran commondir/gitdir
    di .git mana pun ditandai TERLINDUNGI (EGM r3): indireksi
    itu mengalihkan config+hooks yang berlaku keluar wilayah
    scan, targetnya tidak diselesaikan/di-scan. Symlink
    direktori perantara di .git juga ditandai (EGM r4): rglob
    tidak menelusurinya sehingga isi di baliknya tak ter-scan;
    symlink berkas config tetap diikuti+di-scan. Batas: config
    global/sistem git di luar merged tidak di-scan. Baca marker
    ber-cap."""
    masalah, terabaikan = [], []
    d = Path(merged_dir)
    # Walk ber-onerror, bukan rglob: rglob menelan galat scandir
    # subdir .git (mis. .git/hooks chmod 000 sesudah laporan)
    # sehingga hook di baliknya lolos senyap di preflight yang
    # tidak punya snapshot penutup seperti post (EGM merge-gate
    # -live B1). Direktori tak terbaca = TERLINDUNGI fail-closed.
    _entri = []

    def _galat_walk(exc):
        _p = Path(exc.filename) if exc.filename else d
        try:
            _rel = _p.relative_to(d).as_posix()
        except ValueError:
            _rel = str(_p)
        masalah.append(
            f"TERLINDUNGI {_rel}: direktori tidak terbaca saat "
            "scan terlindungi (isi di baliknya tak ter-scan)")

    for _akar, _dirs, _files in os.walk(d, onerror=_galat_walk):
        for _nama in _dirs + _files:
            _entri.append(Path(_akar) / _nama)
    for q in sorted(_entri):
        rel = q.relative_to(d).as_posix()
        seg = rel.split("/")
        if any(s.lower() == ".git" for s in seg):
            # Case-insensitive: di filesystem tak peka huruf .GIT
            # adalah .git yang sama (EGM r4 catatan).
            terabaikan.append(rel)
            i = next(j for j, s in enumerate(seg)
                     if s.lower() == ".git")
            sisa = seg[i + 1:]
            sisa_rendah = [s.lower() for s in sisa]
            if not sisa and (q.is_symlink() or q.is_file()):
                masalah.append(f"TERLINDUNGI {rel}: .git symlink/berkas gitdir")
            if sisa_rendah == ["hooks"] and q.is_symlink():
                masalah.append(f"TERLINDUNGI {rel}: .git/hooks symlink")
            if sisa and q.is_symlink() and q.is_dir():
                # Symlink direktori perantara di .git (EGM r4 B1):
                # rglob tidak menelusurinya, jadi commondir/config/
                # hook di baliknya lolos scan senyap. Kehadiran saja
                # ditandai fail-closed; symlink berkas config tetap
                # diikuti+di-scan targetnya (vektor EGM r2), symlink
                # hook tetap ditandai cabang hook di bawah.
                masalah.append(
                    f"TERLINDUNGI {rel}: symlink direktori di .git "
                    "merged (isi di baliknya tak ter-scan)")
            if sisa and sisa[-1].lower() in ("commondir", "gitdir"):
                # Indireksi gitdir (EGM r3 K2.3.1): commondir
                # mengalihkan config+hooks yang berlaku ke direktori
                # lain (absolut/relatif, di .git mana pun termasuk
                # modules/worktrees/bersarang) tanpa lewat include;
                # gitdir di worktrees menunjuk balik gitdir utama.
                # Kehadiran saja ditandai fail-closed — target TIDAK
                # diselesaikan/di-scan (resolusi membuka race dan
                # wilayah di luar merged); pohon merged sah tidak
                # membawa metadata linked-worktree. Case-insensitive
                # untuk filesystem tak peka huruf.
                masalah.append(
                    f"TERLINDUNGI {rel}: indireksi "
                    f"{sisa[-1].lower()} git di merged")
            if len(sisa) >= 2 and sisa_rendah[0] == "hooks" \
                    and not rel.lower().endswith(".sample"):
                try:
                    mode = q.lstat().st_mode
                except OSError:
                    mode = 0
                if q.is_symlink() or mode & 0o111:
                    masalah.append(f"TERLINDUNGI {rel}: hook git aktif di merged")
            if sisa and sisa[0] in ("MERGE_HEAD", "CHERRY_PICK_HEAD",
                                    "REBASE_HEAD", "REVERT_HEAD",
                                    "rebase-merge", "rebase-apply"):
                masalah.append(f"TERLINDUNGI {rel}: keadaan merge belum selesai")
            config_git = bool(sisa) \
                and sisa_rendah[-1] in ("config", "config.worktree") \
                and (len(sisa) == 1
                     or sisa_rendah[0] in ("modules", "worktrees"))
            if config_git:
                masalah.extend(_masalah_config_git(q, rel))
            if sisa and not config_git and not q.is_dir() \
                    and not q.is_symlink() and not q.is_file():
                masalah.append(f"TERLINDUNGI {rel}: entri bukan reguler di .git")
            continue
        if rel == "canvas_base.json":
            masalah.append("TERLINDUNGI canvas_base.json: metadata kanvas "
                           "tidak boleh ada di hasil merge")
            continue
        abaian = (seg[0] == "target" or "__pycache__" in seg
                  or rel.endswith(ABAIKAN_AKHIR))
        if seg[-1] == ".gitmodules" and not abaian \
                and q.is_file() and not q.is_symlink():
            # .gitmodules adalah config git konten: submodule
            # update !.../url ext:: adalah eksekusi (sekeluarga
            # K2.3.2); symlink/FIFO-nya ditandai cabang di bawah.
            masalah.extend(_masalah_config_git(q, rel))
        if q.is_symlink() or not q.is_file():
            if q.is_dir() and not q.is_symlink():
                continue
            if abaian:
                terabaikan.append(rel)
            else:
                masalah.append(f"TERLINDUNGI {rel}: entri bukan berkas reguler")
            continue
        if abaian:
            terabaikan.append(rel)
    for rel in sorted(merged_inv):
        try:
            data = _baca_reguler(d / rel, MAX_BERKAS_BYTES,
                                 f"berkas merged {rel}",
                                 boleh_hilang=True)
        except ValueError:
            masalah.append(f"TERLINDUNGI {rel}: berkas merged tidak "
                           "reguler/melebihi cap saat scan")
            continue
        if data is None:
            continue
        baris = data.decode("utf-8", errors="replace").splitlines()
        ada_awal = any(b.startswith("<<<<<<< ") or b == "<<<<<<<"
                       for b in baris)
        ada_akhir = any(b.startswith(">>>>>>> ") or b == ">>>>>>>"
                        for b in baris)
        if ada_awal or ada_akhir:
            masalah.append(f"TERLINDUNGI {rel}: marker konflik belum "
                           "selesai di merged")
    return masalah, sorted(set(terabaikan))


def _subsequence(needle, hay):
    it = iter(hay)
    return all(any(x == y for y in it) for x in needle)


def _tanpa_hapusan(baris, dihapus):
    """baris tanpa salinan yang dihapus sisi lain (multiset,
    urutan sisa dipertahankan)."""
    sisa = collections.Counter(dihapus)
    out = []
    for b in baris:
        if sisa[b] > 0:
            sisa[b] -= 1
        else:
            out.append(b)
    return out


def cmd_post(base_dir, canon_dir, canvas_dir, merged_dir, invariants_path):
    """(c) Verifikasi pasca-merge yang gagal-keras."""
    _beda_dir(("base", base_dir), ("kanonis", canon_dir),
              ("kanvas", canvas_dir), ("merged", merged_dir))
    pre = cmd_pre(base_dir, canon_dir, canvas_dir)
    _base_inv_awal = _inventaris(base_dir)
    _digest_awal = {n: _digest_pohon(d, _inventaris(d)) for n, d in
                    (("base", base_dir), ("kanonis", canon_dir),
                     ("kanvas", canvas_dir), ("merged", merged_dir))}
    base = pre["K"]
    kanvas = pre["V"]
    merged = _inventaris(merged_dir)
    kanon_inv = _inventaris(canon_dir)
    kanvas_inv = _inventaris(canvas_dir)
    masalah = []
    # (c1) Perubahan kanonis tidak boleh terbalik.
    v_set = set(pre["V"])
    for p in base:
        if p not in v_set:
            # K-saja (kanvas tidak mengubahnya): merged == kanonis persis.
            if merged.get(p) != kanon_inv.get(p):
                masalah.append(f"REGRESI {p}: berkas kanonis-saja tidak "
                               "sama dengan kanonis di hasil merge")
        elif (p not in kanon_inv or p not in kanvas_inv) and \
                merged.get(p) in (kanon_inv.get(p), kanvas_inv.get(p)):
            # Konflik hapus-vs-ubah (P23): memilih satu sisi persis
            # (termasuk penghapusan) adalah resolusi sah; cek
            # multiset dua arah mustahil dipenuhi.
            continue
        elif any((Path(d) / p).is_symlink()
                 for d in (base_dir, canon_dir, canvas_dir,
                           merged_dir)):
            # Symlink konten sudah ditolak inventaris; cabang ini
            # menutup lomba tukar berkas sesudah inventaris.
            if merged.get(p) not in (kanon_inv.get(p),
                                     kanvas_inv.get(p)):
                masalah.append(f"REGRESI {p}: konflik symlink — merged "
                               "tidak sama dengan kanonis/kanvas")
            continue
        else:
            _mode = {}
            for _nama, _dir in (("dasar", base_dir),
                                ("kanonis", canon_dir),
                                ("kanvas", canvas_dir),
                                ("gabung", merged_dir)):
                try:
                    _mode[_nama] = stat_mod.S_IMODE(
                        os.lstat(Path(_dir) / p).st_mode) & 0o7111
                except OSError:
                    _mode[_nama] = None
            # K1-1: mode 3-arah, bukan "salah satu sisi". Bila hanya
            # satu sisi mengubah mode sejak base, merged wajib mode
            # sisi itu — mode sisi lain = mode base, jadi aturan lama
            # meloloskan merged bermode base yang membuang perubahan
            # mode satu-satunya (mis. +x kanonis hilang). Dua sisi
            # berubah beda: salah satu sisi sah (resolusi konflik);
            # dua sisi sama / tak berubah: mode itu saja.
            if _mode["kanonis"] == _mode["kanvas"]:
                _mode_sah = (_mode["kanonis"],)
            elif _mode["kanonis"] == _mode["dasar"]:
                _mode_sah = (_mode["kanvas"],)
            elif _mode["kanvas"] == _mode["dasar"]:
                _mode_sah = (_mode["kanonis"],)
            else:
                _mode_sah = (_mode["kanonis"], _mode["kanvas"])
            if _mode["gabung"] not in _mode_sah:
                masalah.append(f"REGRESI {p}: mode merged "
                               f"{_mode['gabung']} bukan mode sah "
                               f"3-arah {_mode_sah} (dasar "
                               f"{_mode['dasar']}, kanonis "
                               f"{_mode['kanonis']}, kanvas "
                               f"{_mode['kanvas']})")
            # KONFLIK: (c1a-kanonis) tiap salinan kanonis harus tetap ada
            # di merged — multiset: perlu(L) = jumlah salinan L di
            # kanonis dikurangi salinan yang dihapus kanvas sendiri
            # (kanvas hanya bisa menghapus salinan yang ada di base).
            # Selisih multiset naif (tambahan kanonis − merged) TIDAK
            # cukup: kanonis yang menggandakan x (base 1x -> kanonis
            # 2x) lalu kehilangan satu salinan di merge (1x) lolos
            # karena "tambahan {x:1}" memang ada di merged — yang
            # hilang adalah salinan kedua, dan itu hanya terlihat bila
            # hitungan merged dibandingkan dengan hitungan kanonis.
            # (c1a-kanvas, M-9 fix4) CERMINANNYA: tiap salinan kanvas
            # harus tetap ada di merged — perlu(L) = jumlah salinan L
            # di kanvas dikurangi salinan yang dihapus kanonis sendiri.
            # Tanpa ini, merge yang membuang perbaikan kanvas (mis.
            # a.txt = base + baris kanonis saja) lolos sebagai ok.
            # (c1b-kanonis) tiap baris yang dihapus kanonis sejak base
            # tidak boleh muncul kembali, kecuali kanvas menambahkannya
            # sendiri (ada di tambahan multiset kanvas vs base).
            # (c1b-kanvas, M-9 fix4) CERMINANNYA: tiap baris yang
            # dihapus kanvas sejak base tidak boleh muncul kembali,
            # kecuali kanonis menambahkannya sendiri.
            # EGM-B-5 fix4-b2: konflik BINER tidak bisa diverifikasi
            # multiset baris — decode errors="replace" menyamakan
            # byte invalid yang berbeda menjadi baris U+FFFD yang
            # sama, sehingga merged yang bukan milik kanonis maupun
            # kanvas lolos. Bila versi mana pun bukan UTF-8 valid,
            # merged wajib sama persis byte-nya dengan kanonis ATAU
            # kanvas (ambil satu sisi); selain itu REGRESI.
            _mentah = {}
            for _nama, _dir in (("dasar", base_dir), ("kanonis", canon_dir),
                                ("kanvas", canvas_dir),
                                ("gabung", merged_dir)):
                # Ber-cap + anti symlink/FIFO/hardlink (inventaris
                # sudah menolaknya; ini menutup lomba tukar berkas
                # dan cap ukuran di jalur baca konflik).
                _mentah[_nama] = _baca_reguler(
                    Path(_dir) / p, MAX_BERKAS_BYTES,
                    f"berkas konflik {p}", boleh_hilang=True)
            _biner = False
            for _isi in _mentah.values():
                if _isi is None:
                    continue
                try:
                    _isi.decode("utf-8")
                except UnicodeDecodeError:
                    _biner = True
                    break
            if _biner:
                if _mentah["gabung"] not in (_mentah["kanonis"],
                                             _mentah["kanvas"]):
                    masalah.append(
                        f"REGRESI {p}: konflik biner — merged tidak sama "
                        "persis dengan kanonis maupun kanvas (merge "
                        "biner tidak bisa diverifikasi per baris)")
                continue
            dasar = _baris(Path(base_dir) / p)
            kanonis_baris = _baris(Path(canon_dir) / p)
            kanvas_baris = _baris(Path(canvas_dir) / p)
            gabung_baris = _baris(Path(merged_dir) / p)
            hitung_dasar = collections.Counter(dasar)
            hitung_kanonis = collections.Counter(kanonis_baris)
            hitung_kanvas = collections.Counter(kanvas_baris)
            hitung_gabung = collections.Counter(gabung_baris)
            hilang = collections.Counter()
            for baris, n_kanonis in hitung_kanonis.items():
                dihapus_kanvas = max(
                    0, hitung_dasar[baris] - hitung_kanvas[baris])
                perlu = n_kanonis - dihapus_kanvas
                if hitung_gabung[baris] < perlu:
                    hilang[baris] = perlu - hitung_gabung[baris]
            if hilang:
                contoh = [_pendek(x) for x in sorted(hilang.elements())[:3]]
                masalah.append(f"REGRESI {p}: {sum(hilang.values())} baris "
                               f"kanonis hilang di merge, mis. {contoh!r}")
            hilang_kanvas = collections.Counter()
            for baris, n_kanvas in hitung_kanvas.items():
                dihapus_kanonis = max(
                    0, hitung_dasar[baris] - hitung_kanonis[baris])
                perlu = n_kanvas - dihapus_kanonis
                if hitung_gabung[baris] < perlu:
                    hilang_kanvas[baris] = perlu - hitung_gabung[baris]
            if hilang_kanvas:
                contoh = [_pendek(x) for x in sorted(hilang_kanvas.elements())[:3]]
                masalah.append(f"REGRESI {p}: {sum(hilang_kanvas.values())} "
                               f"baris kanvas hilang di merge, mis. {contoh!r}")
            dihapus = _baris_dihapus(dasar, kanonis_baris)
            if dihapus:
                ditambah_kanvas = _baris_ditambah(dasar, kanvas_baris)
                for baris in dihapus:
                    batas = (hitung_kanonis[baris]
                             + ditambah_kanvas.get(baris, 0))
                    if hitung_gabung[baris] > batas:
                        masalah.append(
                            f"REGRESI {p}: penghapusan kanonis kembali di "
                            f"merge: {_pendek(baris)} muncul "
                            f"{hitung_gabung[baris]}x (kanonis "
                            f"{hitung_kanonis[baris]}x + kanvas menambah "
                            f"{ditambah_kanvas.get(baris, 0)}x)")
            dihapus_kanvas = _baris_dihapus(dasar, kanvas_baris)
            if dihapus_kanvas:
                ditambah_kanonis = _baris_ditambah(dasar, kanonis_baris)
                for baris in dihapus_kanvas:
                    batas = (hitung_kanvas[baris]
                             + ditambah_kanonis.get(baris, 0))
                    if hitung_gabung[baris] > batas:
                        masalah.append(
                            f"REGRESI {p}: penghapusan kanvas kembali di "
                            f"merge: {_pendek(baris)} muncul "
                            f"{hitung_gabung[baris]}x (kanvas "
                            f"{hitung_kanvas[baris]}x + kanonis menambah "
                            f"{ditambah_kanonis.get(baris, 0)}x)")
            # P26 (git merge-file): multiset buta urutan — merged
            # wajib mempertahankan urutan relatif minimal satu sisi
            # sesudah hapusan sisi lain (OR: move sah satu sisi tidak
            # gagal; pembalikan total kedua sisi gagal). Bukan
            # kesetaraan persis git merge-file.
            _kanon_urut = _tanpa_hapusan(
                kanonis_baris, _baris_dihapus(dasar, kanvas_baris))
            _kanvas_urut = _tanpa_hapusan(
                kanvas_baris, _baris_dihapus(dasar, kanonis_baris))
            if not _subsequence(_kanon_urut, gabung_baris) and \
                    not _subsequence(_kanvas_urut, gabung_baris):
                masalah.append(f"REGRESI {p}: urutan baris konflik tidak "
                               "mempertahankan urutan kanonis/kanvas")
    # (c1c, P23) Baris asing di berkas KONFLIK: merged tidak boleh
    # memuat salinan baris melebihi gabungan aditif kedua sisi
    # max(kanon+kanvas-base, kanon, kanvas). Tanpa ini baris jahat
    # yang bukan milik siapa pun lolos karena (c2) hanya memeriksa
    # keanggotaan berkas di V.
    for p in pre["KONFLIK"]:
        if (p not in kanon_inv or p not in kanvas_inv) and \
                merged.get(p) in (kanon_inv.get(p), kanvas_inv.get(p)):
            continue
        if any((Path(d) / p).is_symlink()
               for d in (base_dir, canon_dir, canvas_dir, merged_dir)):
            if merged.get(p) not in (kanon_inv.get(p),
                                     kanvas_inv.get(p)):
                masalah.append(f"REGRESI {p}: konflik symlink — merged "
                               "tidak sama dengan kanonis/kanvas")
            continue
        _mentah_c1c = {}
        for _nama, _dir in (("kanonis", canon_dir),
                            ("kanvas", canvas_dir),
                            ("gabung", merged_dir)):
            _mentah_c1c[_nama] = _baca_reguler(
                Path(_dir) / p, MAX_BERKAS_BYTES,
                f"berkas konflik {p}", boleh_hilang=True)
        if any(v is not None and _biner_bytes(v)
               for v in _mentah_c1c.values()):
            if _mentah_c1c["gabung"] not in (_mentah_c1c["kanonis"],
                                             _mentah_c1c["kanvas"]):
                masalah.append(f"REGRESI {p}: konflik biner — merged "
                               "tidak sama persis dengan satu sisi")
            continue
        hitung = {n: collections.Counter(_baris(Path(d) / p))
                  for n, d in (("dasar", base_dir),
                               ("kanonis", canon_dir),
                               ("kanvas", canvas_dir),
                               ("gabung", merged_dir))}
        asing = collections.Counter()
        for baris, n in hitung["gabung"].items():
            batas = max(hitung["kanonis"][baris]
                        + hitung["kanvas"][baris]
                        - hitung["dasar"][baris],
                        hitung["kanonis"][baris],
                        hitung["kanvas"][baris])
            if n > batas:
                asing[baris] = n - batas
        if asing:
            contoh = [_pendek(x)
                      for x in sorted(asing.elements())[:3]]
            masalah.append(f"REGRESI {p}: {sum(asing.values())} baris "
                           f"asing di merge (bukan kanonis/kanvas), "
                           f"mis. {contoh!r}")
    # (c1-kanvas, M-9 fix4) V-saja (kanvas mengubahnya, kanonis tidak):
    # merged harus sama persis dengan kanvas — bukan hanya "ada di V".
    # Tanpa ini, berkas baru kanvas yang isinya diganti sampah lolos
    # karena post hanya memeriksa keanggotaan. (Di sini `base` adalah
    # daftar K dari pre — nama warisan; V-saja berarti p di V dan
    # p tidak di K. Berkas KONFLIK dilewati: sudah diperiksa multiset
    # di atas. Berkas yang dihapus kanvas: kanvas_inv.get(p) None,
    # jadi merged yang mempertahankannya tertangkap di sini.)
    k_set = set(pre["K"])
    for p in pre["V"]:
        if p in k_set:
            continue
        if merged.get(p) != kanvas_inv.get(p):
            masalah.append(f"REGRESI {p}: berkas kanvas-saja tidak sama "
                           "dengan kanvas di hasil merge")
    # (c2) Tidak ada perubahan yang tidak diklaim.
    for p, sha in sorted(merged.items()):
        if sha == kanon_inv.get(p):
            continue
        if p in kanvas:
            continue
        masalah.append(f"TIDAK-DIKLAIM {p}: merged != kanonis, tapi berkas "
                       "ini tidak diubah kanvas (bukan di V)")
    for p in sorted(set(kanon_inv) - set(merged)):
        if p in kanvas:
            continue
        masalah.append(f"TIDAK-DIKLAIM {p}: berkas kanonis hilang di merge "
                       "tanpa diubah kanvas")
    # (c3) Invarian. Subprocess invarian berjalan DI merged dan bisa
    # mengubah pohon sesudah inventaris diambil (P22/G6, P27):
    # snapshot keempat pohon (metadata+abaian ikut, hash isi
    # termasuk __pycache__/*.pyc/target/.git) sebelum, dan
    # inventaris ulang + scan terlindungi + digest sesudahnya;
    # mutasi yang teramati = masalah (termasuk invarian yang
    # menulis __pycache__/evil.pyc). Konsekuensi: invarian Python
    # yang mengimpor modul pohon tanpa PYTHONDONTWRITEBYTECODE
    # akan menggagalkan post — fail-closed, bukan lolos senyap.
    # Anak setsid/tulis tertunda batas jujur.
    try:
        sebelum = {nama: _inventaris(d, sertakan_metadata=True,
                                   sertakan_abaian=True)
                   for nama, d in (("base", base_dir),
                                   ("kanonis", canon_dir),
                                   ("kanvas", canvas_dir),
                                   ("merged", merged_dir))}
    except ValueError as exc:
        masalah.append(f"MUTASI snapshot sebelum gagal: {exc}")
        sebelum = None
    try:
        _inv_data_awal = _baca_reguler(invariants_path,
                                       BATAS_BERKAS, "invariants.yaml",
                                       boleh_hilang=True)
    except ValueError:
        _inv_data_awal = None
    _inv_digest_awal = (hashlib.sha256(_inv_data_awal).hexdigest()
                        if _inv_data_awal is not None else None)
    # K1-2 union invarian: jalur default hanya menjalankan
    # invariants kanonis, jadi invarian BARU yang ditambahkan
    # kanvas/merged tidak pernah terverifikasi sebelum menjadi
    # kanonis berikutnya. Jalankan juga merged/invariants.yaml
    # bila ada dan isinya beda dari berkas invarian utama —
    # kanonis tetap dicek (pelemahan oleh kanvas tertangkap),
    # tambahan merged ikut dicek. Isi identik = sudah terwakili
    # run utama (termasuk --invariants menunjuk merged sendiri).
    # K1c-1: union merged HANYA file/regex — cmd merged baru/beda
    # dari berkas utama gagal tanpa eksekusi (shell kanvas belum
    # tepercaya tidak boleh jalan di mesin koordinator sebelum
    # merge disetujui), cmd identik terwakili run utama.
    _inv_merged_path = Path(merged_dir) / "invariants.yaml"
    _inv_merged_rusak_awal = False
    try:
        _inv_merged_data_awal = (
            _baca_reguler(_inv_merged_path, BATAS_BERKAS,
                          "invariants.yaml merged", boleh_hilang=True)
            if "invariants.yaml" in merged else None)
    except ValueError:
        _inv_merged_data_awal = None
        _inv_merged_rusak_awal = True
    if _inv_merged_rusak_awal or (
            "invariants.yaml" in merged
            and _inv_merged_data_awal is None):
        # Ada di inventaris tapi tak terbaca/hilang saat dibaca:
        # jangan diam-diam lewati union (fail-closed).
        masalah.append("INVARIAN-GAGAL invariants.yaml merged ada "
                       "di inventaris tapi tidak terbaca reguler")
    _inv_merged_digest_awal = (
        hashlib.sha256(_inv_merged_data_awal).hexdigest()
        if _inv_merged_data_awal is not None else None)
    # Entri utama dimuat sekali: run utama dan perbandingan union
    # memakai daftar yang sama (tanpa baca ulang di tengah jalan).
    _entri_utama = _muat_invariants(invariants_path)
    inv = _jalankan_entri_invariants(_entri_utama, merged_dir,
                                     invariants_path)
    for h in inv["hasil"]:
        if not h["lolos"]:
            masalah.append(f"INVARIAN-GAGAL {h['detail']}")
    inv_merged = None
    if _inv_merged_data_awal is not None and \
            _inv_merged_data_awal != _inv_data_awal:
        try:
            inv_merged = _cmd_invariants_union_merged(
                merged_dir, str(_inv_merged_path), _entri_utama,
                inv["hasil"])
        except ValueError as exc:
            masalah.append("INVARIAN-GAGAL invariants.yaml merged "
                           f"tidak sah: {exc}")
        else:
            for h in inv_merged["hasil"]:
                if not h["lolos"]:
                    masalah.append(
                        f"INVARIAN-GAGAL merged {h['detail']}")
    for nama, d in (("base", base_dir), ("kanonis", canon_dir),
                    ("kanvas", canvas_dir), ("merged", merged_dir)):
        if sebelum is None:
            break
        try:
            sesudah = _inventaris(d, sertakan_metadata=True,
                                  sertakan_abaian=True)
        except ValueError as exc:
            masalah.append(f"MUTASI {nama}: inventaris ulang gagal: {exc}")
            continue
        if sesudah != sebelum[nama]:
            berubah = sorted(
                p for p in set(sesudah) | set(sebelum[nama])
                if sesudah.get(p) != sebelum[nama].get(p))
            masalah.append(f"MUTASI {nama}: pohon berubah selama "
                           f"invarian berjalan: {berubah[:5]}")
    # P29 path terlindungi/marker; P27 inventaris ulang sesudah
    # invarian wajib sama (isi+mode) dengan awal verifikasi.
    terlindungi, terabaikan = _scan_terlindungi(merged_dir, merged)
    masalah.extend(terlindungi)
    merged_ulang = _inventaris(merged_dir)
    if merged_ulang != merged:
        berubah = sorted(set(merged) ^ set(merged_ulang)) + sorted(
            p for p in set(merged) & set(merged_ulang)
            if merged[p] != merged_ulang[p])
        masalah.append("REGRESI inventaris merged berubah selama "
                       f"verifikasi: {berubah[:5]}")
        merged = merged_ulang
    try:
        _inv_data = _baca_reguler(invariants_path, BATAS_BERKAS,
                                  "invariants.yaml", boleh_hilang=True)
    except ValueError:
        _inv_data = None
    inv_digest = (hashlib.sha256(_inv_data).hexdigest()
                  if _inv_data is not None else None)
    if inv_digest != _inv_digest_awal:
        masalah.append("REGRESI berkas invariants berubah selama verifikasi")
    try:
        _inv_merged_data = (
            _baca_reguler(_inv_merged_path, BATAS_BERKAS,
                          "invariants.yaml merged", boleh_hilang=True)
            if "invariants.yaml" in merged else None)
    except ValueError:
        _inv_merged_data = None
    inv_merged_digest = (
        hashlib.sha256(_inv_merged_data).hexdigest()
        if _inv_merged_data is not None else None)
    if inv_merged_digest != _inv_merged_digest_awal:
        masalah.append("REGRESI invariants.yaml merged berubah "
                       "selama verifikasi")
    if _inventaris(canon_dir) != kanon_inv or \
            _inventaris(canvas_dir) != kanvas_inv or \
            _inventaris(base_dir) != _base_inv_awal or any(
                _digest_pohon(d, _inventaris(d)) != _digest_awal[n]
                for n, d in (("base", base_dir), ("kanonis", canon_dir),
                             ("kanvas", canvas_dir),
                             ("merged", merged_dir))):
        masalah.append("REGRESI pohon base/kanonis/kanvas/merged berubah "
                       "(isi/mode) selama verifikasi")
    return {"skema": "merge-gate-post/2", "pre": pre,
            "masalah": masalah, "invarian": inv,
            "invarian_merged": inv_merged,
            "ok": not masalah,
            "inventaris_merged": merged,
            "digest_merged": _digest_pohon(merged_dir, merged),
            "digest_kanonis": _digest_inventaris(kanon_inv),
            "digest_kanvas": _digest_inventaris(kanvas_inv),
            "digest_invariants": inv_digest,
            "digest_invariants_merged": inv_merged_digest,
            "terabaikan_merged": terabaikan,
            "sidik_terabaikan_merged": _sidik_terabaikan(merged_dir)}


def self_test():
    import tempfile
    checks = []

    def check(nama, cond, detail=None):
        # EGM-B2-3 fix4-b3: raise eksplisit, bukan assert —
        # assert dibuang python -O dan self-test hijau tanpa
        # menguji (hijau palsu). Semua vektor lewat check().
        if not cond:
            raise AssertionError(nama if detail is None
                                 else f"{nama} :: {detail!r}")
        checks.append(nama)

    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        base, kanon, kanvas, gabung = (root / n for n in
                                      ("base", "kanon", "kanvas", "gabung"))
        for x in (base, kanon, kanvas, gabung):
            x.mkdir()
        # Base: a.txt (2 baris), b.txt, skill.md.
        (base / "a.txt").write_text("baris 1\nbaris 2\n", encoding="utf-8")
        (base / "b.txt").write_text("b dasar\n", encoding="utf-8")
        (base / "skill.md").write_text("aturan lama\n", encoding="utf-8")
        # Kanonis: a.txt + baris kanonis; skill.md diubah (penghapusan
        # yang sudah lolos EGM); b.txt tetap.
        (kanon / "a.txt").write_text("baris 1\nbaris 2\nbaris kanonis\n",
                                     encoding="utf-8")
        (kanon / "b.txt").write_text("b dasar\n", encoding="utf-8")
        (kanon / "skill.md").write_text("aturan baru\n", encoding="utf-8")
        # Kanvas: a.txt + baris kanvas (KONFLIK dengan kanonis);
        # c.txt baru; skill.md TIDAK disentuh kanvas... justru kanvas
        # dibangun dari base lama sehingga skill.md-nya masih "aturan
        # lama" — ini pola regresi klasik: salin kanvas menimpa kanonis.
        (kanvas / "a.txt").write_text("baris 1\nbaris 2\nbaris kanvas\n",
                                      encoding="utf-8")
        (kanvas / "b.txt").write_text("b dasar\n", encoding="utf-8")
        (kanvas / "skill.md").write_text("aturan lama\n", encoding="utf-8")
        (kanvas / "c.txt").write_text("baru dari kanvas\n", encoding="utf-8")
        pre = cmd_pre(str(base), str(kanon), str(kanvas))
        check("pre: KONFLIK hanya a.txt",
              pre["KONFLIK"] == ["a.txt"])
        check("pre: a.txt wajib merge-3-arah",
              pre["keputusan"]["a.txt"] == "merge-3-arah")
        check("pre: skill.md jangan-sentuh (K-saja: kanvas sama dengan "
              "base, kanonis berubah — pola regresi klasik)",
              pre["keputusan"]["skill.md"] == "jangan-sentuh")
        check("pre: c.txt boleh disalin (berkas baru)",
              pre["keputusan"]["c.txt"] == "salin (berkas baru)")
        check("pre: b.txt tidak di K maupun V",
              "b.txt" not in pre["keputusan"])
        # Post atas merge BENAR: a.txt gabungan 3-arah, skill.md kanonis,
        # c.txt disalin, b.txt tetap.
        (gabung / "a.txt").write_text(
            "baris 1\nbaris 2\nbaris kanonis\nbaris kanvas\n", encoding="utf-8")
        (gabung / "b.txt").write_text("b dasar\n", encoding="utf-8")
        (gabung / "skill.md").write_text("aturan baru\n", encoding="utf-8")
        (gabung / "c.txt").write_text("baru dari kanvas\n", encoding="utf-8")
        inv_yaml = root / "inv.yaml"
        inv_yaml.write_text(
            "- id: baris_kanonis\n  file: a.txt\n  regex: 'baris kanonis'\n  min: 1\n"
            "- id: skill_baru\n  file: skill.md\n  regex: 'aturan baru'\n  min: 1\n",
            encoding="utf-8")
        post = cmd_post(str(base), str(kanon), str(kanvas),
                        str(gabung), str(inv_yaml))
        check("post merge benar -> ok", post["ok"] is True)
        # M-9 fix4: post HARUS memeriksa sisi kanvas (repro Opus).
        # (a) merged a.txt = base + baris kanonis saja (perbaikan
        # kanvas hilang) -> gagal, REGRESI sisi kanvas.
        (gabung / "a.txt").write_text("baris 1\nbaris 2\nbaris kanonis\n",
                                      encoding="utf-8")
        post_m9a = cmd_post(str(base), str(kanon), str(kanvas),
                            str(gabung), str(inv_yaml))
        check("M-9 perbaikan kanvas hilang dari KONFLIK -> gagal",
              post_m9a["ok"] is False
              and any("REGRESI a.txt" in m and "kanvas hilang" in m
                      for m in post_m9a["masalah"]))
        (gabung / "a.txt").write_text(
            "baris 1\nbaris 2\nbaris kanonis\nbaris kanvas\n", encoding="utf-8")
        # (b) berkas V-saja c.txt isinya sampah -> gagal (dulu hanya
        # dicek keanggotaan di V, bukan isinya).
        (gabung / "c.txt").write_text("SAMPAH bukan isi kanvas\n",
                                      encoding="utf-8")
        post_m9b = cmd_post(str(base), str(kanon), str(kanvas),
                            str(gabung), str(inv_yaml))
        check("M-9 berkas V-saja isi sampah -> gagal",
              post_m9b["ok"] is False
              and any("REGRESI c.txt" in m and "kanvas-saja" in m
                      for m in post_m9b["masalah"]))
        (gabung / "c.txt").write_text("baru dari kanvas\n", encoding="utf-8")
        # Post atas merge SALAH (salin kanvas utuh): skill.md kembali
        # "aturan lama" + baris kanonis hilang dari a.txt -> REGRESI.
        (gabung / "a.txt").write_text("baris 1\nbaris 2\nbaris kanvas\n",
                                      encoding="utf-8")
        (gabung / "skill.md").write_text("aturan lama\n", encoding="utf-8")
        inv_ok = root / "inv-ok.yaml"
        inv_ok.write_text("- id: selalu_lolos\n  cmd: \"echo ok\"\n"
                          "  expect: \"ok\"\n", encoding="utf-8")
        post2 = cmd_post(str(base), str(kanon), str(kanvas),
                         str(gabung), str(inv_ok))
        check("post salin-utuh -> gagal", post2["ok"] is False)
        check("post salin-utuh -> REGRESI disebut",
              any(m.startswith("REGRESI") for m in post2["masalah"]))
        # Perubahan tidak diklaim: berkas baru di merged yang bukan dari
        # kanvas.
        (gabung / "a.txt").write_text(
            "baris 1\nbaris 2\nbaris kanonis\nbaris kanvas\n", encoding="utf-8")
        (gabung / "skill.md").write_text("aturan baru\n", encoding="utf-8")
        (gabung / "z.txt").write_text("tidak diklaim\n", encoding="utf-8")
        post3 = cmd_post(str(base), str(kanon), str(kanvas),
                         str(gabung), str(inv_ok))
        check("post perubahan tak diklaim -> gagal",
              post3["ok"] is False
              and any(m.startswith("TIDAK-DIKLAIM") for m in post3["masalah"]))
        (gabung / "z.txt").unlink()
        # Invarian gagal: file tidak memuat pola.
        inv_gagal = root / "inv-gagal.yaml"
        inv_gagal.write_text(
            "- id: harus_ada\n  file: a.txt\n  regex: 'tidak pernah ada'\n  min: 1\n",
            encoding="utf-8")
        post4 = cmd_post(str(base), str(kanon), str(kanvas),
                         str(gabung), str(inv_gagal))
        check("post invarian gagal -> gagal",
              post4["ok"] is False
              and any("INVARIAN-GAGAL" in m for m in post4["masalah"]))
        # cmd_invariants: varian expect / expect_prefix / regex+expect.
        inv_cmd = root / "inv-cmd.yaml"
        inv_cmd.write_text(
            "- id: e1\n  cmd: \"echo 42\"\n  expect: \"42\"\n"
            "- id: e2\n  cmd: \"echo 4aecbbaf161d\"\n  expect_prefix: \"4aecbbaf\"\n"
            "- id: e3\n  cmd: \"echo 'run_judge: 134 pemeriksaan'\"\n"
            "  regex: 'run_judge: (\\d+)'\n  expect: \"134\"\n",
            encoding="utf-8")
        inv_hasil = cmd_invariants(str(gabung), str(inv_cmd))
        check("invariants cmd/regex/prefix lolos", inv_hasil["ok"] is True)
        # Tanpa CANVAS_BASE, merge ditolak.
        try:
            _baca_base(str(kanvas), None)
            check("tanpa CANVAS_BASE harus ditolak", False)
        except ValueError as exc:
            check("tanpa CANVAS_BASE -> ValueError",
                  "CANVAS_BASE" in str(exc))
        # canvas_base.json dibaca bila ada.
        (kanvas / "canvas_base.json").write_text(
            json.dumps({"base_sha": "abc", "base_dir": str(base)}),
            encoding="utf-8")
        _bd, _bs = _baca_base(str(kanvas), None)
        check("canvas_base.json dibaca", _bd == str(base) and _bs == "abc")
        # M-10 fix4: canvas_base.json + merge-gate-post.json adalah
        # metadata rumah — tidak boleh masuk inventaris/keputusan pre
        # (dulu canvas_base.json disarankan "salin (berkas baru)").
        (kanvas / "merge-gate-post.json").write_text(
            json.dumps({"ok": True}), encoding="utf-8")
        _pre_m10 = cmd_pre(str(base), str(kanon), str(kanvas))
        check("M-10 canvas_base.json tidak di V / keputusan",
              "canvas_base.json" not in _pre_m10["V"]
              and "canvas_base.json" not in _pre_m10["keputusan"])
        check("M-10 merge-gate-post.json tidak di V / keputusan",
              "merge-gate-post.json" not in _pre_m10["V"]
              and "merge-gate-post.json" not in _pre_m10["keputusan"])
        # EGM-B-2 fix4-b2:
        # nama metadata di SUBDIREKTORI adalah konten — wajib masuk
        # V/keputusan, dan hilang dari merged wajib gagal post.
        # EGM-B-5 fix4-b2: konflik biner — merged byte asing gagal,
        # merged = satu sisi persis lolos.
        base3, kanon3, kanvas3, gabung3 = (root / n for n in
                                          ("base3", "kanon3", "kanvas3",
                                           "gabung3"))
        for x in (base3, kanon3, kanvas3, gabung3):
            x.mkdir()
            (x / "a.txt").write_text("isi\n", encoding="utf-8")
        (kanvas3 / "references").mkdir()
        (kanvas3 / "references" / "canvas_base.json").write_text(
            '{"penting":true}', encoding="utf-8")
        (kanvas3 / "x").mkdir()
        (kanvas3 / "x" / "merge-gate-post.json").write_text(
            '{"penting":true}', encoding="utf-8")
        _pre_b2 = cmd_pre(str(base3), str(kanon3), str(kanvas3))
        check('EGM-B-2: metadata subdirektori harus masuk V', "references/canvas_base.json" in _pre_b2["V"] \
            and "x/merge-gate-post.json" in _pre_b2["V"])
        _post_b2 = cmd_post(str(base3), str(kanon3), str(kanvas3),
                            str(gabung3), str(inv_ok))
        check('EGM-B-2: berkas kanvas subdirektori hilang harus gagal post', _post_b2["ok"] is False)
        (gabung3 / "references").mkdir()
        (gabung3 / "references" / "canvas_base.json").write_text(
            '{"penting":true}', encoding="utf-8")
        (gabung3 / "x").mkdir()
        (gabung3 / "x" / "merge-gate-post.json").write_text(
            '{"penting":true}', encoding="utf-8")
        check('EGM-B-2: merge lengkap subdirektori harus ok', cmd_post(str(base3), str(kanon3), str(kanvas3),
                        str(gabung3), str(inv_ok))["ok"] is True)
        (base3 / "bin.dat").write_bytes(b"\xff\n")
        (kanon3 / "bin.dat").write_bytes(b"\xfe\n")
        (kanvas3 / "bin.dat").write_bytes(b"\xfd\n")
        (gabung3 / "bin.dat").write_bytes(b"\xfc\n")
        _post_b5 = cmd_post(str(base3), str(kanon3), str(kanvas3),
                            str(gabung3), str(inv_ok))
        check('EGM-B-5: merged biner asing harus REGRESI', _post_b5["ok"] is False and any(
            "konflik biner" in m for m in _post_b5["masalah"]))
        (gabung3 / "bin.dat").write_bytes(b"\xfd\n")
        check('EGM-B-5: merged = sisi kanvas persis harus ok', cmd_post(str(base3), str(kanon3), str(kanvas3),
                        str(gabung3), str(inv_ok))["ok"] is True)
        # M-4 fix1: dua vektor EGM, di fixture terpisah (supaya tidak
        # mengubah KONFLIK/vektor pre yang sudah ada).
        base2, kanon2, kanvas2, gabung2 = (root / n for n in
                                          ("base2", "kanon2", "kanvas2",
                                           "gabung2"))
        for x in (base2, kanon2, kanvas2, gabung2):
            x.mkdir()
        # (a) Penghapusan kanonis: base f.txt = A,B,C; kanonis hapus B
        # (A,C); kanvas tambah D (A,B,C,D) -> KONFLIK. Merge salah
        # (A,B,C,D) mengembalikan B -> REGRESI; merge benar (A,C,D)
        # -> ok.
        (base2 / "f.txt").write_text("A\nB\nC\n", encoding="utf-8")
        (kanon2 / "f.txt").write_text("A\nC\n", encoding="utf-8")
        (kanvas2 / "f.txt").write_text("A\nB\nC\nD\n", encoding="utf-8")
        # (b) Duplikasi kanonis: base g.txt = a,x; kanonis gandakan x
        # (a,x,x); kanvas tambah 'kanvas' (a,x,kanvas) -> KONFLIK.
        # Merge salah (a,x,kanvas) kehilangan satu salinan x ->
        # REGRESI (multiset); merge benar (a,x,x,kanvas) -> ok.
        (base2 / "g.txt").write_text("a\nx\n", encoding="utf-8")
        (kanon2 / "g.txt").write_text("a\nx\nx\n", encoding="utf-8")
        (kanvas2 / "g.txt").write_text("a\nx\nkanvas\n", encoding="utf-8")
        (gabung2 / "f.txt").write_text("A\nB\nC\nD\n", encoding="utf-8")
        (gabung2 / "g.txt").write_text("a\nx\nkanvas\n", encoding="utf-8")
        post_m4 = cmd_post(str(base2), str(kanon2), str(kanvas2),
                           str(gabung2), str(inv_ok))
        check("M-4 penghapusan kanonis kembali -> gagal",
              post_m4["ok"] is False
              and any("penghapusan kanonis" in m
                      for m in post_m4["masalah"]))
        check("M-4 duplikasi kanonis hilang satu salinan -> gagal",
              any("REGRESI g.txt" in m for m in post_m4["masalah"]))
        # Merge benar untuk keduanya -> ok.
        (gabung2 / "f.txt").write_text("A\nC\nD\n", encoding="utf-8")
        (gabung2 / "g.txt").write_text("a\nx\nx\nkanvas\n", encoding="utf-8")
        post_m4b = cmd_post(str(base2), str(kanon2), str(kanvas2),
                            str(gabung2), str(inv_ok))
        check("M-4 merge benar (hapus B + ganda x dipertahankan) -> ok",
              post_m4b["ok"] is True)
        # (c) Pengecualian: kanvas menambah sendiri salinan baris yang
        # kanonis hapus -> kemunculan kembali sebanyak tambahan itu sah.
        # Base h.txt = P,Q,Q; kanonis hapus satu Q (P,Q); kanvas tambah
        # satu Q (P,Q,Q,Q) -> KONFLIK; merged (P,Q,Q) = kanonis 1x +
        # tambahan kanvas 1x -> ok; merged (P,Q,Q,Q) -> REGRESI.
        (base2 / "h.txt").write_text("P\nQ\nQ\n", encoding="utf-8")
        (kanon2 / "h.txt").write_text("P\nQ\n", encoding="utf-8")
        (kanvas2 / "h.txt").write_text("P\nQ\nQ\nQ\n", encoding="utf-8")
        (gabung2 / "h.txt").write_text("P\nQ\nQ\n", encoding="utf-8")
        post_m4c = cmd_post(str(base2), str(kanon2), str(kanvas2),
                            str(gabung2), str(inv_ok))
        check("M-4 kanvas menambah sendiri salinan yang kanonis hapus -> ok",
              post_m4c["ok"] is True)
        (gabung2 / "h.txt").write_text("P\nQ\nQ\nQ\n", encoding="utf-8")
        post_m4d = cmd_post(str(base2), str(kanon2), str(kanvas2),
                            str(gabung2), str(inv_ok))
        check("M-4 penghapusan kanonis kembali melebihi tambahan kanvas "
              "-> gagal",
              post_m4d["ok"] is False
              and any("penghapusan kanonis" in m
                      for m in post_m4d["masalah"]))
        # M-9 fix4 (c): penghapusan KANVAS tidak boleh muncul kembali.
        # Base i.txt = P,Q,R; kanonis tambah S (P,Q,R,S); kanvas hapus
        # Q (P,R) -> KONFLIK. Merge benar (P,R,S) -> ok; merge salah
        # (P,Q,R,S) mengembalikan Q -> REGRESI (cerminan c1b-kanonis).
        # h.txt dikembalikan ke isi benar dulu (post_m4d sengaja
        # meninggalkannya salah).
        (base2 / "i.txt").write_text("P\nQ\nR\n", encoding="utf-8")
        (kanon2 / "i.txt").write_text("P\nQ\nR\nS\n", encoding="utf-8")
        (kanvas2 / "i.txt").write_text("P\nR\n", encoding="utf-8")
        (gabung2 / "h.txt").write_text("P\nQ\nQ\n", encoding="utf-8")
        (gabung2 / "i.txt").write_text("P\nQ\nR\nS\n", encoding="utf-8")
        post_m9c = cmd_post(str(base2), str(kanon2), str(kanvas2),
                            str(gabung2), str(inv_ok))
        check("M-9 penghapusan kanvas kembali -> gagal",
              post_m9c["ok"] is False
              and any("penghapusan kanvas" in m
                      for m in post_m9c["masalah"]))
        (gabung2 / "i.txt").write_text("P\nR\nS\n", encoding="utf-8")
        post_m9d = cmd_post(str(base2), str(kanon2), str(kanvas2),
                            str(gabung2), str(inv_ok))
        check("M-9 penghapusan kanvas dihormati + kedua sisi ada -> ok",
              post_m9d["ok"] is True)
        # JSON ketat canvas_base.json: duplikat (termasuk escape
        # ekuivalen), konstanta non-standar, tipe penentu salah, dan
        # top-level bukan objek semuanya ValueError bersih — dulu
        # duplikat base_dir last-wins membalik post jadi ok.
        for _teks in (
                '{"base_dir": "base_true", "base_dir": "canon"}',
                '{"base_dir": "base_true", "base\\u005fdir": "canon"}',
                '{"base_dir": "base_true", "base_sha": "a", '
                '"base_sha": "b"}',
                '{"base_dir": NaN}', '{"base_dir": Infinity}',
                '{"base_dir": "x", "base_sha": NaN}',
                '{"base_dir": "x", "asing": -Infinity}',
                '{"base_dir": "x", "asing": 1e999}',
                '{"base_dir": true}', '{"base_dir": 1}',
                '{"base_dir": ["x"]}', '{"base_dir": null}',
                '{"base_dir": ""}', '{"base_sha": "abc"}',
                '{"base_dir": "x", "base_sha": 123}',
                '[]', '"base_true"', '123', 'NaN', 'null', 'true',
                '{bukan json'):
            (kanvas / "canvas_base.json").write_text(_teks,
                                                    encoding="utf-8")
            try:
                _baca_base(str(kanvas), None)
                check(f"canvas_base rusak harus ditolak: {_teks}", False)
            except ValueError:
                check(f"canvas_base rusak -> ValueError: {_teks[:44]}",
                      True)
        (kanvas / "canvas_base.json").write_text(
            json.dumps({"base_sha": "abc", "base_dir": str(base)}),
            encoding="utf-8")
        check("canvas_base sah tetap dibaca sesudah vektor rusak",
              _baca_base(str(kanvas), None) == (str(base), "abc"))
        # min ketat: bool/float/string/nol/negatif gagal; int >= 1 sah.
        (root / "target-min").mkdir(exist_ok=True)
        (root / "target-min" / "a.txt").write_text("needle\n",
                                                   encoding="utf-8")
        for _min in (False, True, 0, -1, 0.9, 1.9, "1", None):
            _lolos, _det = _cek_invariant(
                {"id": "x", "file": "a.txt", "regex": "needle",
                 "min": _min}, str(root / "target-min"))
            check(f"min tidak sah {_min!r} (berkas ada) -> gagal",
                  _lolos is False)
        check("min 1 sah -> lolos", _cek_invariant(
            {"id": "x", "file": "a.txt", "regex": "needle", "min": 1},
            str(root / "target-min"))[0] is True)
        check("min absen (default 1) -> lolos", _cek_invariant(
            {"id": "x", "file": "a.txt", "regex": "needle"},
            str(root / "target-min"))[0] is True)
        check("min 2 needle 1x -> gagal", _cek_invariant(
            {"id": "x", "file": "a.txt", "regex": "needle", "min": 2},
            str(root / "target-min"))[0] is False)
        # expect/cmd/regex/file tipe ketat, tanpa koersi str().
        for _entri in ({"id": "x", "cmd": "echo True", "expect": True},
                       {"id": "x", "cmd": "echo 42", "expect": 42},
                       {"id": "x", "cmd": "echo ok",
                        "expect_prefix": 1},
                       {"id": "x", "cmd": 123, "expect": "ok"},
                       {"id": "x", "file": 123, "regex": "needle"},
                       {"id": "x", "file": "a.txt", "regex": 123},
                       {"id": "x", "file": "a.txt", "regex": "("},
                       {"id": "x", "cmd": "echo ok", "regex": "(",
                        "expect": "ok"},
                       {"id": "x", "file": "a.txt", "regex": "needle",
                        "cmd": "echo ok"},
                       {"id": "x", "cmd": "echo ok", "expect": "ok",
                        "expect_prefix": "o"},
                       {"id": "x", "cmd": "echo ok", "expect": "ok",
                        "min": 1},
                       "bukan-pemetaan", 123, None):
            check(f"entri invarian rusak {_entri!r} -> gagal bersih",
                  _cek_invariant(_entri, str(root / "target-min"))[0]
                  is False)
        check("expect string sah tetap lolos", _cek_invariant(
            {"id": "x", "cmd": "echo 42", "expect": "42"},
            str(root / "target-min"))[0] is True)
        # invariants.yaml duplikat kunci / entri bukan pemetaan ->
        # ValueError bersih lewat _muat_invariants.
        for _teks in ("- id: x\n  file: a.txt\n  regex: 'needle'\n"
                      "  min: 2\n  min: 1\n",
                      "- bukan-pemetaan\n",
                      '[{"id": "x"}]\n'):
            _inv_rusak = root / "inv-rusak.yaml"
            _inv_rusak.write_text(_teks, encoding="utf-8")
            try:
                cmd_invariants(str(root / "target-min"), str(_inv_rusak))
                check(f"invariants rusak harus ditolak: {_teks[:30]}",
                      False)
            except ValueError:
                check(f"invariants rusak -> ValueError: {_teks[:30]!r}",
                      True)
        # ---- Kereta 4 pemblokir 3/4: cap output, regex berbatas,
        # I/O safe_io, ekor parser seragam, echo pendek. ----
        import os as _os2
        import time as _time
        _k4 = root / "k4"; _k4.mkdir()
        (_k4 / "a.txt").write_text("needle\n", encoding="utf-8")
        _korban = root / "korban.txt"
        _korban.write_text("KORBAN\n", encoding="utf-8")
        # (1a) perintah invarian `yes`: cap streaming, gagal cepat.
        _t0 = _time.monotonic()
        _lolos, _det = _cek_invariant(
            {"id": "yes", "cmd": "yes needle", "expect": "needle"},
            str(_k4))
        check("invarian yes -> gagal cap cepat",
              _lolos is False and "cap" in _det
              and _time.monotonic() - _t0 < 20)
        # (1b) timeout membunuh grup (termasuk anak latar).
        _t0 = _time.monotonic()
        try:
            _jalankan_bercap("sleep 30 & wait", str(_k4), timeout=0.5)
            check("timeout invarian harus gagal", False)
        except ValueError as _exc:
            check("timeout perintah -> grup dibunuh cepat",
                  "timeout" in str(_exc)
                  and _time.monotonic() - _t0 < 10)
        # (1c) regex katastrofik file + cmd: worker ber-timeout.
        (_k4 / "redos.txt").write_text("a" * 40 + "!\n",
                                       encoding="utf-8")
        _regex_timeout_lama = globals()["REGEX_TIMEOUT"]
        globals()["REGEX_TIMEOUT"] = 0.5
        try:
            _t0 = _time.monotonic()
            _lolos, _det = _cek_invariant(
                {"id": "redos-file", "file": "redos.txt",
                 "regex": r"(a+)+$", "min": 1}, str(_k4))
            check("invarian file ReDoS -> gagal timeout cepat",
                  _lolos is False and "batas waktu" in _det
                  and _time.monotonic() - _t0 < 10)
            _lolos, _det = _cek_invariant(
                {"id": "redos-cmd",
                 "cmd": "echo " + "a" * 40 + "!",
                 "regex": r"(a+)+$", "expect": "a"}, str(_k4))
            check("invarian cmd ReDoS -> gagal timeout",
                  _lolos is False and "batas waktu" in _det)
        finally:
            globals()["REGEX_TIMEOUT"] = _regex_timeout_lama
        check("regex hitung sah lewat worker",
              _regex_berbatas("needle", "needle needle",
                              mode="hitung",
                              minimum=1000)["jumlah"] == 2)
        for _pola in ("a" * (MAX_REGEX_LEN + 1), "("):
            _lolos, _det = _cek_invariant(
                {"id": "x", "file": "a.txt", "regex": _pola,
                 "min": 1}, str(_k4))
            check(f"regex panjang/tidak sah gagal: {_pola[:12]!r}",
                  _lolos is False)
        # Klaster I ronde 3 (EGM m1): OverflowError repetisi raksasa
        # + RecursionError nesting dalam (500 kurung = 1001 karakter,
        # masih dalam cap 1024) -> ValueError bernama di validasi
        # proses utama, galat bernama di worker mentah (diuji
        # langsung; mode hitung + cari), dan invarian GAGAL bernama
        # (rc 1) — bukan traceback.
        for _pola, _nama, _mode in (
                (r"(a{4294967295})", "OverflowError", "hitung"),
                ("(" * 500 + "a" + ")" * 500, "RecursionError",
                 "cari")):
            try:
                _regex_berbatas(_pola, "aaa")
                check(f"regex {_nama} harus ditolak", False)
            except ValueError as _exc:
                check(f"regex {_nama} -> ValueError bernama",
                      "regex tidak valid" in str(_exc)
                      and _nama in str(_exc), str(_exc))
            _w = subprocess.run(
                [sys.executable, "-c", _REGEX_WORKER],
                input=json.dumps({"pola": _pola, "teks": "aaa",
                                  "mode": _mode,
                                  "min": 1}).encode("utf-8"),
                capture_output=True, timeout=10)
            _wj = json.loads(_w.stdout.decode("utf-8"))
            check(f"worker regex {_nama} ({_mode}) -> galat bersih",
                  _w.returncode == 0
                  and _nama in _wj.get("galat", "")
                  and b"Traceback" not in _w.stderr,
                  (_w.returncode, _wj, _w.stderr[:200]))
            _lolos, _det = _cek_invariant(
                {"id": "x", "file": "a.txt", "regex": _pola,
                 "min": 1}, str(_k4))
            check(f"invarian regex {_nama} -> gagal bernama",
                  _lolos is False and "regex tidak valid" in _det
                  and _nama in _det, _det)
        check("regex sah sesudah vektor Overflow/Recursion",
              _regex_berbatas(r"(a+)", "aaa")["grup"] == ["aaa"])
        # (2a) pohon berisi FIFO/symlink/hardlink/symlink-dir:
        # inventaris/pre menolak eksplisit (bukan hilang diam).
        _pohon = root / "pohon-k4"; _pohon.mkdir()
        (_pohon / "a.txt").write_text("isi\n", encoding="utf-8")
        if hasattr(_os2, "mkfifo"):
            _os2.mkfifo(_pohon / "fifo")
            try:
                _inventaris(str(_pohon))
                check("pohon FIFO harus ditolak", False)
            except ValueError:
                check("pohon FIFO -> ValueError", True)
            (_pohon / "fifo").unlink()
        (_pohon / "tautan.txt").symlink_to(_korban)
        try:
            cmd_pre(str(_pohon), str(_pohon), str(_pohon))
            check("pohon symlink harus ditolak", False)
        except ValueError:
            check("pohon symlink berkas -> ValueError", True)
        (_pohon / "tautan.txt").unlink()
        _os2.link(_korban, _pohon / "keras.txt")
        try:
            _inventaris(str(_pohon))
            check("pohon hardlink harus ditolak", False)
        except ValueError:
            check("pohon hardlink -> ValueError", True)
        (_pohon / "keras.txt").unlink()
        _os2.symlink(_k4, _pohon / "tautan-dir")
        try:
            _inventaris(str(_pohon))
            check("pohon symlink-dir harus ditolak", False)
        except ValueError:
            check("pohon symlink direktori -> ValueError", True)
        (_pohon / "tautan-dir").unlink()
        check("pohon bersih tetap terinventaris",
              set(_inventaris(str(_pohon))) == {"a.txt"})
        # (2b) canvas_base FIFO/symlink/hardlink: galat eksplisit,
        # korban utuh; bukan "tanpa CANVAS_BASE".
        _kanvas_k4 = root / "kanvas-k4"; _kanvas_k4.mkdir()
        if hasattr(_os2, "mkfifo"):
            _os2.mkfifo(_kanvas_k4 / "canvas_base.json")
            try:
                _baca_base(str(_kanvas_k4), None)
                check("canvas_base FIFO harus ditolak", False)
            except ValueError as _exc:
                check("canvas_base FIFO -> galat eksplisit",
                      "FIFO" in str(_exc)
                      or "bukan berkas reguler" in str(_exc))
            (_kanvas_k4 / "canvas_base.json").unlink()
        (_kanvas_k4 / "canvas_base.json").symlink_to(_korban)
        try:
            _baca_base(str(_kanvas_k4), None)
            check("canvas_base symlink harus ditolak", False)
        except ValueError:
            check("canvas_base symlink -> ValueError", True)
        (_kanvas_k4 / "canvas_base.json").unlink()
        _os2.link(_korban, _kanvas_k4 / "canvas_base.json")
        try:
            _baca_base(str(_kanvas_k4), None)
            check("canvas_base hardlink harus ditolak", False)
        except ValueError:
            check("canvas_base hardlink -> ValueError", True)
        (_kanvas_k4 / "canvas_base.json").unlink()
        # (2c) berkas invarian FIFO/symlink/hardlink/traversal: gagal.
        if hasattr(_os2, "mkfifo"):
            _os2.mkfifo(_k4 / "fifo.txt")
            check("invarian file FIFO -> gagal (bukan hang)",
                  _cek_invariant({"id": "x", "file": "fifo.txt",
                                  "regex": "needle", "min": 1},
                                 str(_k4))[0] is False)
        (_k4 / "tautan.txt").symlink_to(_korban)
        check("invarian file symlink -> gagal",
              _cek_invariant({"id": "x", "file": "tautan.txt",
                              "regex": "KORBAN", "min": 1},
                             str(_k4))[0] is False)
        _os2.link(_korban, _k4 / "keras.txt")
        check("invarian file hardlink -> gagal",
              _cek_invariant({"id": "x", "file": "keras.txt",
                              "regex": "KORBAN", "min": 1},
                             str(_k4))[0] is False)
        check("invarian file traversal keluar -> gagal",
              _cek_invariant({"id": "x", "file": "../korban.txt",
                              "regex": "KORBAN", "min": 1},
                             str(_k4))[0] is False)
        check("invarian file absolut -> gagal",
              _cek_invariant({"id": "x", "file": str(_korban),
                              "regex": "KORBAN", "min": 1},
                             str(_k4))[0] is False)
        # (2d) invariants.yaml symlink + report-out symlink/FIFO:
        # ditolak, korban utuh.
        _inv_link = root / "inv-link.yaml"
        _inv_link.symlink_to(inv_ok)
        try:
            cmd_invariants(str(_k4), str(_inv_link))
            check("invariants symlink harus ditolak", False)
        except ValueError:
            check("invariants.yaml symlink -> ValueError", True)
        _report_link = root / "report-link.json"
        _report_link.symlink_to(_korban)
        try:
            _tulis_report(str(_report_link), {"ok": True})
            check("report symlink harus ditolak", False)
        except ValueError:
            check("report-out symlink -> ValueError", True)
        if hasattr(_os2, "mkfifo"):
            _report_fifo = root / "report-fifo.json"
            _os2.mkfifo(_report_fifo)
            try:
                _tulis_report(str(_report_fifo), {"ok": True})
                check("report FIFO harus ditolak", False)
            except ValueError:
                check("report-out FIFO -> ValueError", True)
        check("korban symlink/hardlink/report utuh",
              _korban.read_text(encoding="utf-8") == "KORBAN\n")
        _report_sah = root / "report-sah.json"
        _tulis_report(str(_report_sah), {"ok": True})
        check("report-out reguler tetap tertulis",
              json.loads(_report_sah.read_text(encoding="utf-8"))
              == {"ok": True})
        # (3) ekor parser seragam safe_io di canvas_base: int>19
        # digit, nesting>100, BOM, surrogate, null byte ditolak.
        for _teks in (
                '{"base_dir": "x", "asing": ' + "9" * 20 + '}',
                '{"base_dir": "x", "asing": '
                + "[" * 101 + "]" * 101 + '}',
                '\ufeff{"base_dir": "x"}',
                '{"base_dir": "x", "asing": "\\ud800"}',
                '{"base_dir": "x", "asing": "x\\u0000y"}'):
            (_kanvas_k4 / "canvas_base.json").write_text(
                _teks, encoding="utf-8")
            try:
                _baca_base(str(_kanvas_k4), None)
                check(f"ekor parser harus ditolak: {_teks[:36]}",
                      False)
            except ValueError:
                check(f"ekor parser seragam ditolak: {_teks[:36]!r}",
                      True)
        # Echo id invarian raksasa terpotong pendek seperti
        # detail (EGM keamanan M2: id 200.000 karakter).
        _inv_id_besar = _k4 / "inv-id-besar.yaml"
        _inv_id_besar.write_text(
            "- id: " + "I" * 200000 + "\n"
            '  cmd: "echo ok"\n  expect: "ok"\n',
            encoding="utf-8")
        _hasil_id = cmd_invariants(str(_k4), str(_inv_id_besar))
        check("echo id invarian raksasa terpotong pendek",
              _hasil_id["ok"] is True
              and len(_hasil_id["hasil"][0]["id"]) <= 67
              and len(json.dumps(_hasil_id)) < 1000,
              len(json.dumps(_hasil_id)))
        check("echo id invarian lazim utuh",
              _id_echo("baris_kanonis") == "baris_kanonis"
              and _id_echo(7) == 7)
        # Echo kunci asing raksasa di galat dibatasi pendek.
        _kunci_raksasa = "k" * 5000
        (_kanvas_k4 / "canvas_base.json").write_text(
            '{"' + _kunci_raksasa + '": 1, "' + _kunci_raksasa
            + '": 2}', encoding="utf-8")
        try:
            _baca_base(str(_kanvas_k4), None)
            check("kunci duplikat raksasa harus ditolak", False)
        except ValueError as _exc:
            check("echo kunci asing raksasa terpotong pendek",
                  len(str(_exc)) < 400)
        # P19-P29 gabungan (Opus merge+post di atas kereta 4).
        import os as _os3
        pg = root / "pg"; pg.mkdir()
        ds = {}
        for n in ("base", "kanon", "kanvas", "gabung"):
            ds[n] = pg / n; ds[n].mkdir()
        (ds["base"] / "a.txt").write_text("A\n")
        (ds["kanon"] / "a.txt").write_text("A\nK\n")
        (ds["kanvas"] / "a.txt").write_text("A\nV\n")
        (ds["gabung"] / "a.txt").write_text("A\nK\nV\nJAHAT\n")
        check("pg1 baris asing konflik -> gagal",
              cmd_post(str(ds["base"]), str(ds["kanon"]),
                       str(ds["kanvas"]), str(ds["gabung"]),
                       str(inv_ok))["ok"] is False)
        (ds["gabung"] / "a.txt").write_text("A\nK\nV\n")
        _post_pg = cmd_post(str(ds["base"]), str(ds["kanon"]),
                            str(ds["kanvas"]), str(ds["gabung"]),
                            str(inv_ok))
        check("pg1b konflik benar -> ok", _post_pg["ok"] is True)
        check("P25 digest merged cocok inventaris+mode",
              _post_pg["skema"] == "merge-gate-post/2"
              and _post_pg["digest_merged"] == _digest_pohon(
                  str(ds["gabung"]), _post_pg["inventaris_merged"]))
        _os3.symlink(ds["base"] / "a.txt", ds["gabung"] / "tautan.txt")
        try:
            _inventaris(ds["gabung"])
            check("pg2 symlink konten harus ditolak", False)
        except ValueError:
            check("pg2 symlink konten ditolak (kereta4 > catat P19)",
                  True)
        (ds["gabung"] / "tautan.txt").unlink()
        _os3.mkfifo(ds["gabung"] / "pipa")
        try:
            _inventaris(ds["gabung"])
            check("pg3 FIFO ditolak", False)
        except ValueError:
            check("pg3 FIFO ditolak", True)
        (ds["gabung"] / "pipa").unlink()
        (ds["gabung"] / "sub").mkdir()
        (ds["gabung"] / "sub" / "target").mkdir()
        (ds["gabung"] / "sub" / "target" / "x.txt").write_text("x\n")
        check("pg3b target bersarang adalah konten",
              "sub/target/x.txt" in _inventaris(ds["gabung"]))
        (ds["gabung"] / "sub" / "target" / "x.txt").unlink()
        _mode_awal = _inventaris(ds["gabung"])["a.txt"]
        _os3.chmod(ds["gabung"] / "a.txt", 0o755)
        check("pg3c mode exec masuk sidik inventaris",
              _inventaris(ds["gabung"])["a.txt"] != _mode_awal)
        _os3.chmod(ds["gabung"] / "a.txt", 0o644)
        (ds["kanvas"] / "canvas_base.json").write_text(
            '{"base_dir":"%s","base_dir":"%s"}'
            % (ds["kanvas"], ds["base"]))
        try:
            _baca_base(str(ds["kanvas"]), None)
            check("pg4 duplikat JSON base ditolak", False)
        except ValueError:
            check("pg4 duplikat JSON base ditolak", True)
        (ds["kanvas"] / "canvas_base.json").write_text(json.dumps(
            {"base_dir": str(ds["kanvas"]), "base_sha": "x"}))
        try:
            _baca_base(str(ds["kanvas"]), None)
            check("pg5 base==kanvas ditolak", False)
        except ValueError:
            check("pg5 base==kanvas ditolak", True)
        (ds["kanvas"] / "canvas_base.json").write_text(json.dumps(
            {"base_dir": "../base", "base_sha": "x"}))
        check("pg5b base relatif dijangkar kanvas",
              Path(_baca_base(str(ds["kanvas"]), None)[0]).resolve()
              == ds["base"].resolve())
        inv_pg = pg / "inv.yaml"
        inv_pg.write_text("- id: t\n  file: ../a.txt\n"
                          "  regex: A\n  min: 1\n")
        check("pg6 invarian traversal gagal",
              cmd_invariants(str(ds["gabung"]), str(inv_pg))["ok"]
              is False)
        inv_pg.write_text("- id: t\n  file: a.txt\n"
                          "  regex: tidak-ada\n  min: 0\n")
        check("pg6b invarian min0 gagal",
              cmd_invariants(str(ds["gabung"]), str(inv_pg))["ok"]
              is False)
        inv_pg.write_text("- id: t\n  cmd: \"echo ok\"\n"
                          "  expect: \"ok\"\n  asing: 1\n")
        check("pg6c kunci asing invarian gagal",
              cmd_invariants(str(ds["gabung"]), str(inv_pg))["ok"]
              is False)
        inv_pg.write_text("")
        try:
            cmd_invariants(str(ds["gabung"]), str(inv_pg))
            check("pg6d invariants kosong harus ditolak", False)
        except ValueError:
            check("pg6d invariants kosong ditolak", True)
        inv_pg.write_text("- id: t\n  cmd: \"echo ok\"\n"
                          "  expect: \"ok\"\n- id: t\n"
                          "  cmd: \"echo ok\"\n  expect: \"ok\"\n")
        try:
            cmd_invariants(str(ds["gabung"]), str(inv_pg))
            check("pg6e id duplikat harus ditolak", False)
        except ValueError:
            check("pg6e id invarian duplikat ditolak", True)
        inv_mut = pg / "inv-mut.yaml"
        inv_mut.write_text('- id: m\n  cmd: "echo J > jahat.txt; '
                           'echo ok"\n  expect: "ok"\n')
        _post_mut = cmd_post(str(ds["base"]), str(ds["kanon"]),
                             str(ds["kanvas"]), str(ds["gabung"]),
                             str(inv_mut))
        check("pg7 mutasi subprocess -> gagal",
              _post_mut["ok"] is False and any(
                  m.startswith("MUTASI") for m in _post_mut["masalah"]))
        (ds["gabung"] / "jahat.txt").unlink()
        (ds["gabung"] / "a.txt").write_text(
            "<<<<<<< HEAD\nA\n=======\nV\n>>>>>>> x\n",
            encoding="utf-8")
        _pm = cmd_post(str(ds["base"]), str(ds["kanon"]),
                       str(ds["kanvas"]), str(ds["gabung"]),
                       str(inv_ok))
        check("P29 marker konflik gagal", _pm["ok"] is False and any(
            "marker konflik" in m for m in _pm["masalah"]))
        (ds["gabung"] / "a.txt").write_text("A\nK\nV\n")
        _hook = ds["gabung"] / ".git" / "hooks"
        _hook.mkdir(parents=True)
        (_hook / "pre-commit").write_text("#!/bin/sh\njahat\n")
        _os3.chmod(_hook / "pre-commit", 0o755)
        check("P29 hook executable gagal",
              cmd_post(str(ds["base"]), str(ds["kanon"]),
                       str(ds["kanvas"]), str(ds["gabung"]),
                       str(inv_ok))["ok"] is False)
        (_hook / "pre-commit").unlink()
        # Urutan dibalik total (P26) di fixture terpisah.
        ds2 = {}
        for n in ("base", "kanon", "kanvas", "gabung"):
            ds2[n] = pg / ("u-" + n); ds2[n].mkdir()
        (ds2["base"] / "a.py").write_text("x=1\ny=x+1\n")
        (ds2["kanon"] / "a.py").write_text("x=1\ny=x+1\nK=1\n")
        (ds2["kanvas"] / "a.py").write_text("x=1\ny=x+1\nV=1\n")
        (ds2["gabung"] / "a.py").write_text("y=x+1\nx=1\nV=1\nK=1\n")
        check("P26 urutan konflik dibalik -> gagal",
              cmd_post(str(ds2["base"]), str(ds2["kanon"]),
                       str(ds2["kanvas"]), str(ds2["gabung"]),
                       str(inv_ok))["ok"] is False)
        # Report-out terlindungi (P28): di dalam merged bukan root
        # laporan ditolak; root merge-gate-post.json sah.
        _post_sah = cmd_post(str(ds["base"]), str(ds["kanon"]),
                             str(ds["kanvas"]), str(ds["gabung"]),
                             str(inv_ok))
        try:
            _tulis_report_terlindungi(
                str(ds["gabung"] / "a.txt"), _post_sah,
                str(ds["base"]), str(ds["kanon"]), str(ds["kanvas"]),
                str(ds["gabung"]))
            check("P28 report menimpa a.txt harus ditolak", False)
        except ValueError:
            check("P28 report-out di pohon peran ditolak", True)
        _tulis_report_terlindungi(
            str(ds["gabung"] / "merge-gate-post.json"), _post_sah,
            str(ds["base"]), str(ds["kanon"]), str(ds["kanvas"]),
            str(ds["gabung"]))
        check("P28 report root merged sah tertulis",
              json.loads((ds["gabung"] / "merge-gate-post.json")
                         .read_text())["digest_merged"]
              == _post_sah["digest_merged"])
        # --- Vektor pemecah EGM gabungan (perbaikan) ---
        eg = {}
        for n in ("base", "kanon", "kanvas", "gabung"):
            eg[n] = pg / ("eg-" + n); eg[n].mkdir()
            (eg[n] / "a.txt").write_text("A\n")
        _post_eg = cmd_post(str(eg["base"]), str(eg["kanon"]),
                            str(eg["kanvas"]), str(eg["gabung"]),
                            str(inv_ok))
        check("EGM-gabung post bersih ok", _post_eg["ok"] is True)
        # (1) P28: berkas lama non-laporan di root merged ditolak,
        # isi lama utuh.
        _korban = eg["gabung"] / "merge-gate-post.json"
        _korban.write_text("KORBAN BUKAN LAPORAN")
        try:
            _tulis_report_terlindungi(
                str(_korban), _post_eg, str(eg["base"]),
                str(eg["kanon"]), str(eg["kanvas"]),
                str(eg["gabung"]))
            check("EGM1 P28 non-laporan root merged harus ditolak",
                  False)
        except ValueError:
            check("EGM1 P28 non-laporan root merged ditolak utuh",
                  _korban.read_text() == "KORBAN BUKAN LAPORAN")
        # (5) Laporan lama skema/2 >64 KiB boleh ditimpa di root
        # merged dan di luar pohon (cap 64 MiB = preflight).
        _lama_besar = json.dumps(
            {"skema": "merge-gate-post/2", "bantalan": "x" * 70_000})
        _korban.write_text(_lama_besar)
        _tulis_report_terlindungi(
            str(_korban), _post_eg, str(eg["base"]),
            str(eg["kanon"]), str(eg["kanvas"]), str(eg["gabung"]))
        check("EGM5 laporan lama 70KB root merged boleh ditimpa",
              json.loads(_korban.read_text())["digest_merged"]
              == _post_eg["digest_merged"])
        _luar = pg / "laporan-lama-besar.json"
        _luar.write_text(_lama_besar)
        _tulis_report_terlindungi(
            str(_luar), _post_eg, str(eg["base"]),
            str(eg["kanon"]), str(eg["kanvas"]), str(eg["gabung"]))
        check("EGM5b laporan lama 70KB luar pohon boleh ditimpa",
              json.loads(_luar.read_text())["digest_merged"]
              == _post_eg["digest_merged"])
        # (2) Snapshot hash: .git/config ditulis ulang sama-ukuran
        # selama invarian -> MUTASI.
        (eg["gabung"] / ".git").mkdir()
        (eg["gabung"] / ".git" / "config").write_text(
            "[core]\n repositoryformatversion = 0\n")
        _snap0 = _inventaris(str(eg["gabung"]),
                             sertakan_metadata=True,
                             sertakan_abaian=True)
        (eg["gabung"] / ".git" / "config").write_text(
            "[core]\n repositoryformatversion = 1\n")
        check("EGM2 snapshot hash .git/config sama-ukuran beda",
              _inventaris(str(eg["gabung"]), sertakan_metadata=True,
                          sertakan_abaian=True) != _snap0)
        (eg["gabung"] / ".git" / "config").write_text(
            "[core]\n repositoryformatversion = 0\n")
        inv_git = pg / "inv-git.yaml"
        inv_git.write_text(
            '- id: g\n  cmd: "sed -i s/0/1/ .git/config; echo ok"\n'
            '  expect: "ok"\n')
        _post_git = cmd_post(str(eg["base"]), str(eg["kanon"]),
                             str(eg["kanvas"]), str(eg["gabung"]),
                             str(inv_git))
        check("EGM2b invarian ubah .git/config sama-ukuran gagal",
              _post_git["ok"] is False and any(
                  m.startswith("MUTASI")
                  for m in _post_git["masalah"]))
        (eg["gabung"] / ".git" / "config").write_text(
            "[core]\n repositoryformatversion = 0\n")
        # (3) Digest/sidik mengikat isi terabaikan + bit rw.
        (eg["gabung"] / "__pycache__").mkdir()
        (eg["gabung"] / "__pycache__" / "mod.cpython-312.pyc") \
            .write_text("AAA")
        (eg["gabung"] / "foo.pyc").write_text("BBB")
        (eg["gabung"] / "target").mkdir()
        (eg["gabung"] / "target" / "payload").write_text("CCC")
        _post_abaian = cmd_post(str(eg["base"]), str(eg["kanon"]),
                                str(eg["kanvas"]), str(eg["gabung"]),
                                str(inv_ok))
        check("EGM3 post dengan terabaikan ok + sidik tercatat",
              _post_abaian["ok"] is True and {
                  "__pycache__/mod.cpython-312.pyc", "foo.pyc",
                  "target/payload"}
              <= set(_post_abaian["sidik_terabaikan_merged"]))
        for _rel, _isi in (
                ("__pycache__/mod.cpython-312.pyc", "ZZZ"),
                ("foo.pyc", "ZZZ"), ("target/payload", "ZZZ")):
            _p_abaian = eg["gabung"] / _rel
            _isi_awal = _p_abaian.read_text()
            _p_abaian.write_text(_isi)
            check(f"EGM3 digest berubah bila {_rel} ditukar",
                  _digest_pohon(str(eg["gabung"]),
                                _post_abaian["inventaris_merged"])
                  != _post_abaian["digest_merged"]
                  and _sidik_terabaikan(str(eg["gabung"]))
                  != _post_abaian["sidik_terabaikan_merged"])
            _p_abaian.write_text(_isi_awal)
        _mode_eg = _os3.lstat(eg["gabung"] / "a.txt").st_mode & 0o7777
        _os3.chmod(eg["gabung"] / "a.txt", 0o666)
        check("EGM3 digest berubah bila chmod 666 a.txt",
              _digest_pohon(str(eg["gabung"]),
                            _post_abaian["inventaris_merged"])
              != _post_abaian["digest_merged"])
        _os3.chmod(eg["gabung"] / "a.txt", _mode_eg)
        check("EGM3 digest pulih bila mode dipulihkan",
              _digest_pohon(str(eg["gabung"]),
                            _post_abaian["inventaris_merged"])
              == _post_abaian["digest_merged"])
        # (4) Invarian menulis __pycache__/evil.pyc selama post
        # (dari tanpa __pycache__) -> gagal MUTASI.
        import shutil as _shutil_eg
        _shutil_eg.rmtree(eg["gabung"] / "__pycache__")
        inv_evil = pg / "inv-evil.yaml"
        inv_evil.write_text(
            '- id: e\n  cmd: "mkdir -p __pycache__ && printf EVIL '
            '> __pycache__/evil.pyc && echo ok"\n'
            '  expect: "ok"\n')
        _post_evil = cmd_post(str(eg["base"]), str(eg["kanon"]),
                              str(eg["kanvas"]), str(eg["gabung"]),
                              str(inv_evil))
        check("EGM4 invarian tulis __pycache__/evil.pyc gagal",
              _post_evil["ok"] is False and any(
                  m.startswith("MUTASI")
                  for m in _post_evil["masalah"]))
        # --- Vektor pemecah EGM r2 (.git/config + direktori) ---
        r2 = {}
        for n in ("base", "kanon", "kanvas", "gabung"):
            r2[n] = pg / ("r2-" + n); r2[n].mkdir()
            (r2[n] / "a.txt").write_text("A\n")
            (r2[n] / "pkg").mkdir()
            (r2[n] / "pkg" / "b.txt").write_text("B\n")
            _os3.chmod(r2[n] / "pkg", 0o755)
        _post_r2 = cmd_post(str(r2["base"]), str(r2["kanon"]),
                            str(r2["kanvas"]), str(r2["gabung"]),
                            str(inv_ok))
        check("EGM-r2 post bersih ok", _post_r2["ok"] is True,
              _post_r2["masalah"])
        _inv_r2 = _post_r2["inventaris_merged"]
        (r2["gabung"] / ".git").mkdir()
        _cfg_r2 = r2["gabung"] / ".git" / "config"
        _cfg_jinak = ("[core]\n repositoryformatversion = 0\n"
                      " bare = false\n"
                      '[remote "origin"]\n'
                      " url = https://example.com/x.git\n"
                      "[alias]\n st = status\n"
                      "# fsmonitor = /tmp/evil (komentar)\n")
        _cfg_r2.write_text(_cfg_jinak)
        check("EGM-r2 config jinak (komentar fsmonitor) lolos scan",
              _scan_terlindungi(str(r2["gabung"]), _inv_r2)[0] == [])
        # Kunci eksekusi: tiap varian wajib TERLINDUNGI berlabel.
        for _nama_cfg, _teks_cfg, _label_cfg in (
                ("hooksPath", "[core]\n hooksPath = /tmp/hooks\n",
                 "core.hookspath"),
                ("include", "[include]\n path = /tmp/x\n",
                 "include"),
                ("includeIf",
                 '[includeIf "gitdir:/tmp/"]\n path = /tmp/x\n',
                 "includeif"),
                ("fsmonitor", "[core]\n fsmonitor = /tmp/evil.sh\n",
                 "core.fsmonitor"),
                ("sshCommand",
                 "[core]\n sshCommand = /tmp/evil.sh\n",
                 "core.sshcommand"),
                ("core.pager", "[core]\n pager = /tmp/evil.sh\n",
                 "core.pager"),
                ("pager.log", "[pager]\n log = /tmp/evil.sh\n",
                 "pager.log"),
                ("credential.helper",
                 "[credential]\n helper = /tmp/evil.sh\n",
                 "credential.helper"),
                ("credential subsection",
                 '[credential "https://example.com"]\n'
                 " helper = /tmp/evil.sh\n",
                 "credential.helper"),
                ("filter clean",
                 '[filter "x"]\n clean = /tmp/evil.sh\n',
                 "filter.x.clean"),
                ("filter smudge deprecated",
                 "[filter.x]\n smudge = /tmp/evil.sh\n",
                 "filter.x.smudge"),
                ("filter process",
                 '[filter "x"]\n process = /tmp/evil.sh\n',
                 "filter.x.process"),
                ("alias !", "[alias]\n x = !/tmp/evil.sh\n",
                 "alias.x (!)"),
                ("alias kutip", '[alias]\n x = "!/tmp/evil.sh"\n',
                 "alias.x (!)"),
                ("alias kelanjutan",
                 "[alias]\n x = \\\n !/tmp/evil.sh\n",
                 "alias.x (!)"),
                ("section sebaris",
                 "[core] fsmonitor = /tmp/evil.sh\n",
                 "core.fsmonitor"),
                ("case-insensitive",
                 "[CoRe]\n FsMoNiToR = /tmp/evil.sh\n",
                 "core.fsmonitor"),
                ("remote ext::",
                 '[remote "o"]\n url = ext::sh -c evil\n',
                 "remote.*.url (ext::)")):
            _cfg_r2.write_text(_teks_cfg)
            _masalah_cfg = _scan_terlindungi(
                str(r2["gabung"]), _inv_r2)[0]
            check(f"EGM-r2 kunci eksekusi {_nama_cfg} ditandai",
                  any(m.startswith("TERLINDUNGI")
                      and _label_cfg in m for m in _masalah_cfg),
                  _masalah_cfg)
        # Cap fail-closed: hooksPath sesudah padding 1 MiB dan
        # config jinak melebihi cap sama-sama TERLINDUNGI; config
        # tepat cap lolos.
        _cfg_r2.write_text("#" + "x" * MAX_CONFIG_BYTES
                           + "\n[core]\n hooksPath = /tmp/hooks\n")
        check("EGM-r2 hooksPath sesudah padding 1MiB tertolak",
              any("melebihi cap" in m for m in _scan_terlindungi(
                  str(r2["gabung"]), _inv_r2)[0]))
        _cfg_r2.write_text("#" + "x" * MAX_CONFIG_BYTES + "\n")
        check("EGM-r2 config jinak melebihi cap tertolak",
              any("melebihi cap" in m for m in _scan_terlindungi(
                  str(r2["gabung"]), _inv_r2)[0]))
        _cfg_r2.write_text("#" + "x" * (MAX_CONFIG_BYTES - 2) + "\n")
        check("EGM-r2 config tepat cap lolos scan",
              _scan_terlindungi(str(r2["gabung"]), _inv_r2)[0] == [])
        _cfg_r2.write_text("[core]\n fs_monitor = x\n")
        check("EGM-r2 config rusak tertolak tidak terbaca",
              any("tidak terbaca" in m for m in _scan_terlindungi(
                  str(r2["gabung"]), _inv_r2)[0]))
        # Subdir .git tak terbaca (hooks chmod 000 sesudah
        # laporan) tidak boleh menelan galat scandir: walk
        # ber-onerror menandainya TERLINDUNGI (EGM merge-gate
        # -live B1). Disimulasikan lewat onerror agar tetap
        # teruji saat self-test berjalan sebagai root.
        _walk_asli = os.walk

        def _walk_galat(top, onerror=None, **kw):
            if onerror is not None:
                onerror(PermissionError(
                    13, "Permission denied",
                    str(Path(top) / ".git" / "hooks")))
            yield from _walk_asli(top, **kw)

        os.walk = _walk_galat
        try:
            _scan_galat = _scan_terlindungi(
                str(r2["gabung"]), _inv_r2)[0]
        finally:
            os.walk = _walk_asli
        check("EGM-live subdir .git tak terbaca TERLINDUNGI",
              any("tidak terbaca" in m and "hooks" in m
                  for m in _scan_galat))
        # .gitmodules konten: update ! ditandai, url https lolos.
        _cfg_r2.write_text(_cfg_jinak)
        (r2["gabung"] / ".gitmodules").write_text(
            '[submodule "s"]\n path = s\n'
            " url = https://example.com/s.git\n")
        check("EGM-r2 .gitmodules jinak lolos scan",
              _scan_terlindungi(str(r2["gabung"]), _inv_r2)[0] == [])
        (r2["gabung"] / ".gitmodules").write_text(
            '[submodule "s"]\n path = s\n'
            " url = https://example.com/s.git\n"
            " update = !/tmp/evil.sh\n")
        check("EGM-r2 .gitmodules update ! ditandai",
              any("submodule.*.update" in m
                  for m in _scan_terlindungi(
                      str(r2["gabung"]), _inv_r2)[0]))
        (r2["gabung"] / ".gitmodules").unlink()
        # Symlink config: target jinak lolos, target fsmonitor
        # ditandai, symlink putus tertolak (bukan kosong senyap).
        _cfg_luar_jinak = pg / "r2-config-jinak"
        _cfg_luar_jinak.write_text(_cfg_jinak)
        _cfg_luar_jahat = pg / "r2-config-jahat"
        _cfg_luar_jahat.write_text(
            "[core]\n fsmonitor = /tmp/evil.sh\n")
        _cfg_r2.unlink()
        _os3.symlink(_cfg_luar_jinak, _cfg_r2)
        check("EGM-r2 symlink config jinak lolos scan",
              _scan_terlindungi(str(r2["gabung"]), _inv_r2)[0] == [])
        _cfg_r2.unlink()
        _os3.symlink(_cfg_luar_jahat, _cfg_r2)
        check("EGM-r2 symlink config fsmonitor ditandai",
              any("core.fsmonitor" in m for m in _scan_terlindungi(
                  str(r2["gabung"]), _inv_r2)[0]))
        _cfg_r2.unlink()
        _os3.symlink(pg / "r2-tidak-ada", _cfg_r2)
        check("EGM-r2 symlink config putus tertolak",
              any("TERLINDUNGI" in m for m in _scan_terlindungi(
                  str(r2["gabung"]), _inv_r2)[0]))
        # Retarget symlink config selama invarian = MUTASI
        # (snapshot mencatat target, bukan tipe+mode saja).
        _cfg_r2.unlink()
        _os3.symlink(_cfg_luar_jinak, _cfg_r2)
        inv_retarget = pg / "inv-retarget.yaml"
        inv_retarget.write_text(
            '- id: r2\n  cmd: "ln -sf ' + str(_cfg_luar_jahat)
            + ' .git/config; echo ok"\n  expect: "ok"\n')
        _post_retarget = cmd_post(
            str(r2["base"]), str(r2["kanon"]), str(r2["kanvas"]),
            str(r2["gabung"]), str(inv_retarget))
        check("EGM-r2 retarget symlink config invarian gagal",
              _post_retarget["ok"] is False and any(
                  m.startswith("MUTASI")
                  for m in _post_retarget["masalah"]),
              _post_retarget["masalah"])
        _cfg_r2.unlink()
        _cfg_r2.write_text(_cfg_jinak)
        # Direktori konten: snapshot + digest mengikat mode/dir
        # kosong; pulih = digest pulih.
        _snap_r2 = _inventaris(str(r2["gabung"]),
                               sertakan_metadata=True,
                               sertakan_abaian=True)
        _os3.chmod(r2["gabung"] / "pkg", 0o777)
        (r2["gabung"] / "dirbaru").mkdir()
        check("EGM-r2 snapshot beda chmod pkg + dir kosong baru",
              _inventaris(str(r2["gabung"]), sertakan_metadata=True,
                          sertakan_abaian=True) != _snap_r2)
        check("EGM-r2 digest beda chmod pkg + dir kosong baru",
              _digest_pohon(str(r2["gabung"]), _inv_r2)
              != _post_r2["digest_merged"])
        (r2["gabung"] / "dirbaru").rmdir()
        _os3.chmod(r2["gabung"] / "pkg", 0o755)
        check("EGM-r2 digest pulih mode/dir dipulihkan",
              _digest_pohon(str(r2["gabung"]), _inv_r2)
              == _post_r2["digest_merged"])
        inv_dir = pg / "inv-dir.yaml"
        inv_dir.write_text(
            '- id: d\n  cmd: "chmod 777 pkg; mkdir dirbaru; '
            'echo ok"\n  expect: "ok"\n')
        _post_dir = cmd_post(str(r2["base"]), str(r2["kanon"]),
                             str(r2["kanvas"]), str(r2["gabung"]),
                             str(inv_dir))
        check("EGM-r2 invarian chmod pkg + mkdir gagal MUTASI",
              _post_dir["ok"] is False and any(
                  m.startswith("MUTASI")
                  for m in _post_dir["masalah"]),
              _post_dir["masalah"])
        (r2["gabung"] / "dirbaru").rmdir()
        _os3.chmod(r2["gabung"] / "pkg", 0o755)
        # --- Vektor pemecah EGM r3 (commondir/gitdir +
        # uploadpack/receivepack) ---
        _cfg_r2.write_text(_cfg_jinak)
        check("EGM-r3 kontrol jinak lolos scan",
              _scan_terlindungi(str(r2["gabung"]), _inv_r2)[0] == [])
        for _rel_r3, _isi_r3 in (
                (".git/commondir", "/tmp/evil-common\n"),
                (".git/commondir", "../../evil-common\n"),
                ("sub/.git/commondir", "/tmp/evil-common\n"),
                (".git/modules/x/commondir", "/tmp/evil-common\n"),
                (".git/worktrees/x/commondir", "/tmp/evil-common\n"),
                (".git/worktrees/x/gitdir", "/tmp/x/.git\n"),
                (".git/CommonDir", "/tmp/evil-common\n")):
            _p_r3 = r2["gabung"] / _rel_r3
            _p_r3.parent.mkdir(parents=True, exist_ok=True)
            _p_r3.write_text(_isi_r3)
            check(f"EGM-r3 indireksi {_rel_r3} ditandai",
                  any("TERLINDUNGI" in m and "indireksi" in m
                      for m in _scan_terlindungi(
                          str(r2["gabung"]), _inv_r2)[0]))
            _p_r3.unlink()
        for _nama_r3, _teks_r3, _label_r3 in (
                ("uploadpack",
                 '[remote "origin"]\n uploadpack = /tmp/evil.sh\n',
                 "remote.*.uploadpack"),
                ("receivepack",
                 '[remote "origin"]\n receivepack = /tmp/evil.sh\n',
                 "remote.*.receivepack"),
                ("uploadPack case",
                 '[remote "origin"]\n uploadPack = /tmp/evil.sh\n',
                 "remote.*.uploadpack"),
                ("uploadpack deprecated",
                 "[remote.origin]\n uploadpack = /tmp/evil.sh\n",
                 "remote.*.uploadpack")):
            _cfg_r2.write_text(_teks_r3)
            check(f"EGM-r3 kunci eksekusi {_nama_r3} ditandai",
                  any(_label_r3 in m for m in _scan_terlindungi(
                      str(r2["gabung"]), _inv_r2)[0]))
        _cfg_r2.write_text(_cfg_jinak)
        check("EGM-r3 pulih jinak lolos scan lagi",
              _scan_terlindungi(str(r2["gabung"]), _inv_r2)[0] == [])
        # Vektor pemecah EGM r4 B1: symlink direktori perantara
        # di .git menyembunyikan commondir/config dari rglob.
        _luar_r4 = pg / "r4-luar"
        (_luar_r4 / "x").mkdir(parents=True)
        (_luar_r4 / "x" / "commondir").write_text("/tmp/evil\n")
        (_luar_r4 / "x" / "config").write_text(
            '[remote "o"]\n uploadpack = /tmp/evil.sh\n')
        for _rel_r4 in (".git/modules", ".git/worktrees",
                        ".git/modules/x", "sub/.git/modules"):
            _p_r4 = r2["gabung"] / _rel_r4
            _p_r4.parent.mkdir(parents=True, exist_ok=True)
            if _p_r4.is_dir() and not _p_r4.is_symlink():
                _shutil_eg.rmtree(_p_r4)
            _os3.symlink(_luar_r4, _p_r4)
            check(f"EGM-r4 symlink direktori {_rel_r4} ditandai",
                  any("symlink direktori" in m
                      for m in _scan_terlindungi(
                          str(r2["gabung"]), _inv_r2)[0]))
            _p_r4.unlink()
        check("EGM-r4 pulih jinak lolos scan lagi",
              _scan_terlindungi(str(r2["gabung"]), _inv_r2)[0] == [])
        # K1-1/K1-2 (lane k1 sapuan segar): mode konflik satu-sisi
        # hilang + invarian tambahan merged tak dicek jalur default.
        _inv_k1 = ('- id: ok\n  file: "a.txt"\n  regex: "isi"\n'
                   '  min: 1\n')
        def _pohon_k1(nama, isi, mode):
            _d = root / nama
            _d.mkdir()
            (_d / "a.txt").write_text(isi, encoding="utf-8")
            os.chmod(_d / "a.txt", mode)
            (_d / "invariants.yaml").write_text(_inv_k1,
                                                encoding="utf-8")
            return _d
        _b_k1 = _pohon_k1("k1-base", "isi\n", 0o644)
        _k_k1 = _pohon_k1("k1-kanon", "isi\nkanon\n", 0o755)
        _v_k1 = _pohon_k1("k1-kanvas", "isi\nkanvas\n", 0o644)
        _m_k1 = _pohon_k1("k1-merged", "isi\nkanon\nkanvas\n", 0o644)
        check("K1-1 mode +x kanonis hilang di konflik -> gagal",
              cmd_post(str(_b_k1), str(_k_k1), str(_v_k1),
                       str(_m_k1),
                       str(_k_k1 / "invariants.yaml"))["ok"] is False)
        os.chmod(_m_k1 / "a.txt", 0o755)
        check("K1-1 kontrol merged 755 ok",
              cmd_post(str(_b_k1), str(_k_k1), str(_v_k1),
                       str(_m_k1),
                       str(_k_k1 / "invariants.yaml"))["ok"] is True)
        _inv_baru_k1 = _inv_k1 + ('- id: baru-gagal\n'
                                  '  file: "a.txt"\n'
                                  '  regex: "TIDAK-ADA"\n  min: 1\n')
        (_v_k1 / "invariants.yaml").write_text(_inv_baru_k1,
                                               encoding="utf-8")
        (_m_k1 / "invariants.yaml").write_text(_inv_baru_k1,
                                               encoding="utf-8")
        check("K1-2 invarian tambahan merged gagal -> post gagal",
              cmd_post(str(_b_k1), str(_k_k1), str(_v_k1),
                       str(_m_k1),
                       str(_k_k1 / "invariants.yaml"))["ok"] is False)
        _inv_lolos_k1 = _inv_k1 + ('- id: baru-ok\n'
                                   '  file: "a.txt"\n'
                                   '  regex: "kanvas"\n  min: 1\n')
        (_v_k1 / "invariants.yaml").write_text(_inv_lolos_k1,
                                               encoding="utf-8")
        (_m_k1 / "invariants.yaml").write_text(_inv_lolos_k1,
                                               encoding="utf-8")
        check("K1-2 kontrol invarian tambahan lolos -> ok",
              cmd_post(str(_b_k1), str(_k_k1), str(_v_k1),
                       str(_m_k1),
                       str(_k_k1 / "invariants.yaml"))["ok"] is True)
        # K1c-1: cmd shell dari invariants merged (kanvas, belum
        # tepercaya) tidak boleh dieksekusi union post.
        _marker_k1c = root / "MARKER-K1C"
        _inv_cmd_k1c = _inv_k1 + (
            '- id: jahat\n'
            f'  cmd: "touch {_marker_k1c}; echo ok"\n'
            '  expect: "ok"\n')
        (_v_k1 / "invariants.yaml").write_text(_inv_cmd_k1c,
                                               encoding="utf-8")
        (_m_k1 / "invariants.yaml").write_text(_inv_cmd_k1c,
                                               encoding="utf-8")
        _r_k1c = cmd_post(str(_b_k1), str(_k_k1), str(_v_k1),
                          str(_m_k1),
                          str(_k_k1 / "invariants.yaml"))
        check("K1c-1 cmd baru merged gagal tanpa eksekusi",
              _r_k1c["ok"] is False and not _marker_k1c.exists()
              and any("tidak dieksekusi" in _x
                      for _x in _r_k1c["masalah"]))
        # Cmd identik tersalin ke merged: terwakili run utama,
        # tidak dobel; expect saja beda: gagal, tetap 1x eksekusi.
        _counter_k1c = root / "counter-k1c"
        _inv_c_k1c = _inv_k1 + (
            '- id: c\n'
            f'  cmd: "echo x >> {_counter_k1c}; echo ok"\n'
            '  expect: "ok"\n')
        _inv_m_k1c = _inv_c_k1c + (
            '- id: baru-ok\n  file: "a.txt"\n'
            '  regex: "kanvas"\n  min: 1\n')
        for _d_k1c, _isi_k1c in ((_b_k1, _inv_c_k1c),
                                 (_k_k1, _inv_c_k1c),
                                 (_v_k1, _inv_m_k1c),
                                 (_m_k1, _inv_m_k1c)):
            (_d_k1c / "invariants.yaml").write_text(
                _isi_k1c, encoding="utf-8")
        check("K1c-1 cmd identik terwakili, eksekusi 1x -> ok",
              cmd_post(str(_b_k1), str(_k_k1), str(_v_k1),
                       str(_m_k1),
                       str(_k_k1 / "invariants.yaml"))["ok"] is True
              and len(_counter_k1c.read_text(
                  encoding="utf-8").splitlines()) == 1)
        _inv_beda_k1c = _inv_m_k1c.replace('expect: "ok"',
                                           'expect: "2"')
        (_v_k1 / "invariants.yaml").write_text(_inv_beda_k1c,
                                               encoding="utf-8")
        (_m_k1 / "invariants.yaml").write_text(_inv_beda_k1c,
                                               encoding="utf-8")
        _n_sebelum_k1c = len(_counter_k1c.read_text(
            encoding="utf-8").splitlines())
        check("K1c-1 cmd expect beda gagal, eksekusi 1x per post",
              cmd_post(str(_b_k1), str(_k_k1), str(_v_k1),
                       str(_m_k1),
                       str(_k_k1 / "invariants.yaml"))["ok"] is False
              and len(_counter_k1c.read_text(
                  encoding="utf-8").splitlines())
              == _n_sebelum_k1c + 1)
        # Entri file+cmd ambigu merged: gagal, marker absen.
        _inv_amb_k1c = _inv_k1 + (
            '- id: amb\n  file: "a.txt"\n  regex: "isi"\n'
            f'  cmd: "touch {_marker_k1c}; echo ok"\n'
            '  expect: "ok"\n')
        for _d_k1c, _isi_k1c in ((_b_k1, _inv_k1), (_k_k1, _inv_k1),
                                 (_v_k1, _inv_amb_k1c),
                                 (_m_k1, _inv_amb_k1c)):
            (_d_k1c / "invariants.yaml").write_text(
                _isi_k1c, encoding="utf-8")
        check("K1c-1 file+cmd ambigu merged gagal tanpa eksekusi",
              cmd_post(str(_b_k1), str(_k_k1), str(_v_k1),
                       str(_m_k1),
                       str(_k_k1 / "invariants.yaml"))["ok"] is False
              and not _marker_k1c.exists())
    print(f"self-test: OK (merge_gate: {len(checks)} pemeriksaan — pre, "
          "post regresi/tak-diklaim/invarian, CANVAS_BASE)")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="perintah")
    for nama in ("pre", "post"):
        p = sub.add_parser(nama)
        p.add_argument("--base-dir", default=None)
        p.add_argument("--canon-dir", required=True)
        p.add_argument("--canvas-dir", required=True)
        if nama == "post":
            p.add_argument("--merged-dir", required=True)
            p.add_argument("--invariants", default=None)
            p.add_argument("--report-out", default=None)
    p_inv = sub.add_parser("invariants")
    p_inv.add_argument("--dir", default=".")
    p_inv.add_argument("--invariants", required=True)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    try:
        return _main(args, ap)
    except (ValueError, OSError, RecursionError) as exc:
        # Input rusak (canvas_base/invariants/direktori) ditolak
        # bersih exit 2 — bukan traceback.
        print(f"merge_gate: ditolak: {exc}", file=sys.stderr)
        return 2


def _tulis_report(path, hasil):
    """Tulis laporan post lewat safe_io.write_regular_text (atomik,
    symlink/hardlink/FIFO target + induk symlink ditolak) —
    --report-out symlink ke korban tidak tertimpa."""
    try:
        write_regular_text(
            path, json.dumps(hasil, ensure_ascii=False, indent=2),
            "laporan merge-gate")
    except SafeIOError as exc:
        raise ValueError(str(exc))


def _tulis_report_terlindungi(path, hasil, base_dir, canon_dir,
                              canvas_dir, merged_dir):
    """P28 + kereta 4 + perbaikan EGM gabungan: --report-out hanya
    root merge-gate-post.json di merged atau di luar semua pohon
    peran; symlink/hardlink ditolak; berkas lama non-laporan
    ditolak ditimpa di SEMUA lokasi sah termasuk root merged
    (laporan lama skema merge-gate-post/2 boleh ditimpa, cap
    baca 64 MiB sama dengan preflight); tulis atomik safe_io;
    sesudah tulis, scan + digest merged wajib tidak berubah
    (P27)."""
    tujuan = Path(path)
    merged_res = Path(merged_dir).resolve()
    tujuan_res = tujuan.resolve()
    sah_di_merged = (tujuan_res.parent == merged_res
                     and tujuan.name == "merge-gate-post.json")
    for peran in (base_dir, canon_dir, canvas_dir, merged_dir):
        peran_res = Path(peran).resolve()
        di_dalam = (tujuan_res == peran_res
                    or peran_res in tujuan_res.parents)
        if di_dalam and not sah_di_merged:
            raise ValueError(
                "--report-out di dalam pohon peran bukan root "
                f"merge-gate-post.json: {_pendek(str(tujuan))}")
    if tujuan.is_symlink():
        raise ValueError(f"--report-out symlink ditolak: "
                         f"{_pendek(str(tujuan))}")
    if tujuan.exists():
        st = os.lstat(tujuan)
        if not stat_mod.S_ISREG(st.st_mode):
            raise ValueError("--report-out bukan berkas reguler: "
                             f"{_pendek(str(tujuan))}")
        if st.st_nlink > 1:
            raise ValueError("--report-out hardlink ditolak: "
                             f"{_pendek(str(tujuan))}")
        lama = None
        try:
            data_lama = _baca_reguler(tujuan, MAX_LAPORAN_BYTES,
                                      "laporan lama")
            lama = _json_ketat(data_lama, "laporan lama",
                               cap=MAX_LAPORAN_BYTES)
        except ValueError:
            lama = None
        if not (isinstance(lama, dict)
                and lama.get("skema") == "merge-gate-post/2"):
            raise ValueError(
                "--report-out menimpa berkas lama non-laporan: "
                f"{_pendek(str(tujuan))}")
    _tulis_report(path, hasil)
    _scan_ulang, _ = _scan_terlindungi(merged_dir,
                                       _inventaris(merged_dir))
    if _scan_ulang or _digest_pohon(
            merged_dir, _inventaris(merged_dir)) \
            != hasil["digest_merged"]:
        raise ValueError("pohon merged berubah sesudah laporan "
                         "ditulis")


def _main(args, ap):
    if args.perintah == "pre":
        base_dir, _sha = _baca_base(args.canvas_dir, args.base_dir)
        hasil = cmd_pre(base_dir, args.canon_dir, args.canvas_dir)
        print(json.dumps(hasil, ensure_ascii=False, indent=2))
        return 0
    if args.perintah == "post":
        base_dir, _sha = _baca_base(args.canvas_dir, args.base_dir)
        inv = args.invariants or str(Path(args.canon_dir) / "invariants.yaml")
        hasil = cmd_post(base_dir, args.canon_dir, args.canvas_dir,
                         args.merged_dir, inv)
        if args.report_out:
            _tulis_report_terlindungi(
                args.report_out, hasil, base_dir, args.canon_dir,
                args.canvas_dir, args.merged_dir)
        print(json.dumps(hasil, ensure_ascii=False, indent=2))
        if not hasil["ok"]:
            print("MERGE_GATE POST GAGAL:", file=sys.stderr)
            for m in hasil["masalah"]:
                print(f"  - {m}", file=sys.stderr)
            return 1
        return 0
    if args.perintah == "invariants":
        hasil = cmd_invariants(args.dir, args.invariants)
        print(json.dumps(hasil, ensure_ascii=False, indent=2))
        return 0 if hasil["ok"] else 1
    ap.error("butuh sub-perintah (atau --self-test)")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
