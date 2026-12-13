#!/usr/bin/env python3
"""Alarm disiplin agen, bukan niat baik (§17.5 / Q5 ronde 8).

Aturan yang tidak punya alarm akan dilanggar. Skrip ini menjalankan
cek gagal-keras di awal dan akhir setiap run; hasilnya JSON
{"versi": "d1", "pelanggaran": [{kode, kelas, detail}],
 "keras": n, "ringan": n, "dilewati": [...]}. Exit 1 bila ada
pelanggaran keras, 0 bila tidak (pelanggaran ringan hanya dicatat).

  D-KONOHA  (ringan) — bila ada run harness hari ini, snapshot Konoha
    hari itu harus >0 panggilan. Bentuk lemah (Opus Q5(a)): tanpa log
    tool sesi, cek memakai "today_calls = 0 di hari dengan >=1 run
    harness" sebagai pelanggaran. Butuh --runs-log runs/runs.jsonl.
    Bentuk kuat: --search-events N (jumlah event pencarian di tool log
    sesi ini); N>0 dan delta panggilan selama run = 0 -> pelanggaran.
  D-TREE   (keras) — setiap run baterai mencetak TREE_SHA yang identik
    dengan artefak yang diklaim (HP-3). Butuh --battery-log + --tree-sha.
  D-IDEM   (keras) — setiap skrip fix dijalankan dua kali atas pohon
    yang SAMA sebelum diterapkan; run kedua harus menghasilkan diff
    kosong, kalau tidak skrip ditolak sebelum menyentuh kanvas.
    (M-4 fix4: dulu 1x di dua salinan segar — itu determinisme,
    bukan idempotensi.) Butuh --idem-cmd + --idem-dir.
  D-SUBAGENT (ringan; keras bila run target itu juga berakhir) — dilarang
    memakai subagent.send ke subagent yang sedang berjalan; status hanya
    dibaca dengan list + mtime berkas output. Yang diterapkan di sini
    (D-8 fix1): SETIAP send ke subagent berjalan adalah pelanggaran —
    tidak ada jendela observasi "stuck" (aturan 2 observasi >=10 menit
    terpisah + mtime output tidak berubah TIDAK diimplementasikan;
    docstring lama yang mengklaimnya sudah diperbaiki).
    Butuh --subagent-events (JSONL: {"aksi": "send"|"list"|"run-berakhir",
    "target": ..., "status_target": "berjalan"|"selesai", "ts": ...}).
  D-KLAIM  (ringan) — klaim berangka di laporan tanpa ID klaim (Q4).
    Butuh --laporan (berkas): baris berangka tanpa "KLAIM-" dilanggar.
    Tahun 4-digit (19xx/20xx) yang berdiri sendiri BUKAN klaim berangka
    (C-8 fix1) — tanggal/tahun saja tidak dihitung. Tanggal
    (2026-12-07), nomor bagian (§17.2), versi (v1.4), dan pengenal
    berangka (M-1, HP-4, N=3, #15, termasuk huruf kecil egm-b2-3,
    awalan panjang PEMBLOKIR-1, dan segmen berdigit fix5-1 /
    abc123-4 / EGM-BB2-3) juga BUKAN klaim berangka (M-6 fix4,
    M-3 fix5); angka satu digit DIHITUNG. Trade-off yang dinyatakan:
    N= dibatasi 1-2 digit dan # dibatasi 1-4 digit, jadi klaim
    berbentuk N=257 / #12345 tetap kena, sedangkan klaim kecil yang
    menyamar sebagai N=3 / #15 lolos — bentuk itu tak terbedakan
    dari rujukan replikasi/ronde.
  D-MERGE  (keras) — merge tanpa merge_gate.py pre/post (Q3). Butuh
    --merge-dir: laporan merge-gate-post.json skema merge-gate-post/2
    di direktori itu, ok persis true, masalah kosong, dan digest
    inventaris+mode penuh (bit rw ikut) + sidik isi terabaikan
    non-.git (__pycache__/*.pyc/target) + sidik direktori konten
    (mode penuh/dir kosong) cocok dengan pohon merged saat ini,
    dan scan config git fail-closed cap 1 MiB tidak menemukan
    kunci eksekusi (hooksPath/include, fsmonitor, sshCommand,
    pager, credential.helper, filter driver, alias !,
    remote.*.uploadpack/receivepack) serta tidak ada indireksi
    commondir/gitdir di .git mana pun
    (P25 + perbaikan EGM gabungan/r2/r3). Batas jujur: laporan
    palsu hitung-penuh dari pohon saat ini TIDAK tertutup tanpa
    kunci/jangkar eksternal — digest mengikat kesegaran, bukan
    bukti gerbang berjalan; .git tidak diikat digest (perubahan
    jinak-ke-jinak sesudah laporan lolos, yang tertangkap hanya
    eksekusi/rusak/>cap/indireksi) dan config global/sistem git
    di luar merged tidak di-scan.

Tanpa masukan untuk suatu cek, cek itu DILEWATI (dicatat di "dilewati",
bukan pelanggaran) — alarm tidak boleh berbunyi atas data yang tidak ada.

Ambang (Q5(c), diterapkan run_judge.py dari field "disiplin" di run log):
pelanggaran keras >=1 -> verdict ronde itu paling jauh UNCLEAR;
pelanggaran ringan >=2 dalam satu ronde -> juga paling jauh UNCLEAR;
pelanggaran ringan 1 -> hanya dicatat.

Disiplin vs cacat isi (Q5(d)): pelanggaran disiplin merusak kepercayaan
atas bukti, bukan isi artefak — karena itu pelanggaran disiplin TIDAK
PERNAH menghasilkan TIDAK VALID sendirian; VALID ditahan sampai bukti
dibangun ulang dengan disiplin yang benar; cacat isi menghasilkan
TIDAK VALID lewat temuan biasa; bila keduanya terjadi bersamaan, cacat
isi yang menentukan.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERSI = "d1"


def _hari_ini(ts):
    """Tanggal LOKAL dari stempel waktu run. Stempel aware (mis. UTC)
    dikonversi ke zona waktu lokal dulu (M-7 fix4: dulu tanggal UTC
    mentah dibandingkan dengan tanggal lokal `hari` di _cek_konoha,
    sehingga di WIB 00:00–07:00 run hari ini terbaca kemarin dan
    vektor D-KONOHA lolos). Stempel naif dibaca apa adanya."""
    try:
        dt = datetime.fromisoformat(str(ts))
    except (ValueError, TypeError):
        return None
    if dt.tzinfo is not None:
        dt = dt.astimezone()
    return dt.date().isoformat()


def _cek_konoha(runs_log, search_events, konoha_snapshot_fn=None):
    """D-KONOHA. Kembalikan (status, detail): status 'lolos' /
    'pelanggaran' / 'dilewati'. Snapshot Konoha hanya diambil bila ada
    data pembanding (run log / jumlah event) — tanpa itu cek dilewati
    tanpa memanggil CLI."""
    if search_events is None and not runs_log:
        return "dilewati", "tanpa --runs-log dan --search-events"
    n_hari_ini = None
    if search_events is None:
        p = Path(runs_log)
        if not p.is_file():
            return "dilewati", f"run log tidak ada: {runs_log}"
        hari = datetime.now(timezone.utc).astimezone().date().isoformat()
        n_hari_ini = 0
        for ln in p.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            try:
                row = json.loads(ln)
            except json.JSONDecodeError:
                continue
            if _hari_ini(row.get("ts")) == hari:
                n_hari_ini += 1
    if konoha_snapshot_fn is None:
        sys.path.insert(0, str(HERE))
        import konoha_usage
        konoha_snapshot_fn = konoha_usage.savings_snapshot
    try:
        snap = konoha_snapshot_fn()
    except Exception as exc:  # noqa: BLE001 - snapshot gagal bukan pelanggaran
        return "dilewati", f"snapshot Konoha gagal: {exc}"
    today = snap.get("today_calls")
    if today is None:
        return "dilewati", "snapshot Konoha tanpa today_calls"
    if search_events is not None:
        if int(search_events) > 0 and int(today) == 0:
            return ("pelanggaran",
                    f"search_events={search_events}, today_calls=0")
        return "lolos", (f"search_events={search_events}, "
                         f"today_calls={today}")
    if n_hari_ini >= 1 and int(today) == 0:
        return ("pelanggaran",
                f"today_calls=0 di hari dengan {n_hari_ini} run harness")
    return "lolos", f"today_calls={today}, run hari ini={n_hari_ini}"


def _cek_tree(battery_log, tree_sha):
    """D-TREE (keras)."""
    if not battery_log or not tree_sha:
        return "dilewati", "butuh --battery-log dan --tree-sha"
    p = Path(battery_log)
    if not p.is_file():
        return "pelanggaran", f"battery log tidak ada: {battery_log}"
    teks = p.read_text(encoding="utf-8")
    ada = [ln.split("=", 1)[1].strip() for ln in teks.splitlines()
           if ln.strip().startswith("TREE_SHA=")]
    if not ada:
        return "pelanggaran", "log baterai tidak memuat TREE_SHA (HP-3)"
    if str(tree_sha) not in ada:
        return ("pelanggaran",
                f"TREE_SHA di log {ada[0][:12]}… != artefak yang diklaim "
                f"{str(tree_sha)[:12]}… (HP-3: pohon salah)")
    return "lolos", f"TREE_SHA cocok ({str(tree_sha)[:12]}…)"


def _xattr(p, follow=False):
    """xattr sebagai tuple terurut (nama, sha256 nilai). Platform
    yang menolak listxattr/getxattr dinormalisasi kosong/tak-terbaca
    supaya hash deterministik, bukan crash (M-4 fix5)."""
    if not hasattr(os, "listxattr"):
        return ()
    try:
        nama = os.listxattr(p, follow_symlinks=follow)
    except (OSError, NotImplementedError):
        return ()
    hasil = []
    for n in sorted(nama):
        try:
            nilai = os.getxattr(p, n, follow_symlinks=follow)
            hasil.append((n, hashlib.sha256(nilai).hexdigest()))
        except (OSError, NotImplementedError):
            hasil.append((n, "tak-terbaca"))
    return tuple(hasil)


def _buka_dir(p, st, boleh_chmod=True):
    """Iterator isi direktori (MALAS: entri dihasilkan satu-satu,
    tidak pernah dimaterialisasi jadi list — direktori 500 ribu
    entri tidak membengkakkan memori sebelum batas entri tercapai,
    EGM r5); direktori 000 milik sendiri dibuka dengan chmod
    sementara (rwx pemilik). Kembalikan (iterator, mode_pulih):
    mode_pulih bukan None bila pemanggil WAJIB mengembalikan mode
    itu sesudah iterator habis/ditutup (anak butuh bit x selama
    itu). Bukan pemilik / boleh_chmod=False (target tautan) ->
    OSError diteruskan, tanpa chmod apa pun pada p. Urutan entri
    urutan filesystem: sidik hash dibandingkan sebagai dict dan
    urutan salin tidak bermakna, jadi tidak diurutkan (mengurutkan
    mewajibkan list penuh)."""
    mode_asli = stat.S_IMODE(st.st_mode)
    perlu = (boleh_chmod and os.geteuid() != 0
             and st.st_uid == os.geteuid()
             and mode_asli & 0o500 != 0o500)
    if perlu:
        os.chmod(p, mode_asli | 0o700)
    try:
        it = os.scandir(p)
    except OSError:
        if perlu:
            os.chmod(p, mode_asli)
        raise
    return it, (mode_asli if perlu else None)


def _jenis_khusus(st):
    if stat.S_ISFIFO(st.st_mode):
        return "fifo"
    if stat.S_ISSOCK(st.st_mode):
        return "socket"
    if stat.S_ISCHR(st.st_mode):
        return "char-device"
    if stat.S_ISBLK(st.st_mode):
        return "block-device"
    return "khusus-lain"


# Batas ukuran pohon sah D-IDEM (EGM r5, dinyatakan): paling banyak
# _BATAS_ENTRI_POHON entri yang dikunjungi dan _BATAS_BYTE_POHON
# byte isi berkas yang dimaterialisasi/dihash, dihitung PER JALUR
# (duplikat DAG tautan/hardlink dihitung tiap kemunculan, karena
# salinan memang menulisnya tiap kemunculan). Pohon sah harness
# (kanvas skill) jauh di bawah keduanya. Melebihi salah satu ->
# vonis pelanggaran bersih SEBELUM disk/memori penuh: berkas yang
# ukurannya saja melebihi sisa anggaran ditolak sebelum dibaca/
# ditulis, isi dibaca/ditulis streaming per chunk, dan direktori
# raksasa diiterasi malas sampai batas entri.
_BATAS_ENTRI_POHON = 20000
_BATAS_BYTE_POHON = 256 * 1024 * 1024
_CHUNK = 1024 * 1024


class _BatasPohon(Exception):
    """Pohon melebihi batas entri/byte D-IDEM."""

    def __init__(self, jenis, batas):
        super().__init__(
            f"pohon melebihi batas {jenis} {batas} "
            "(DAG tautan/berkas besar?)")
        self.jenis = jenis
        self.batas = batas


class _BatasEntriPohon(_BatasPohon):
    pass


class _AnggaranByte:
    def __init__(self, batas):
        self.batas = batas
        self.sisa = batas

    def pakai(self, n):
        if n > self.sisa:
            raise _BatasPohon("byte", self.batas)
        self.sisa -= n


def _stream_berkas(p, st, boleh_chmod, anggaran, tujuan=None):
    """Baca berkas reguler streaming; kembalikan sha256 isi.
    Bila tujuan (path) diberikan, isi sekaligus ditulis ke sana
    (salinan) — tujuan hanya dibuat sesudah sumber terbukti bisa
    dibuka dan ukurannya muat anggaran, jadi penolakan batas tidak
    meninggalkan berkas parsial besar. Berkas tak terbaca (chmod
    000 non-root) dibaca dengan chmod sementara lalu mode
    dipulihkan persis, bila proses pemiliknya (EGM fix5: dulu hash
    mencatat "tak-terbaca" sehingga isi yang berubah lalu diakhiri
    chmod 000 tidak terdeteksi). Bukan pemilik / boleh_chmod=False
    (target tautan: tidak boleh mengubah mode berkas di luar pohon,
    walau sementara) -> PermissionError diteruskan SEBELUM anggaran
    disentuh, pemanggil memakai placeholder. Mode sumber dipulihkan
    di semua jalur, termasuk penolakan batas byte."""
    mode_asli = stat.S_IMODE(st.st_mode)
    diubah = False
    try:
        try:
            f = open(p, "rb")
        except PermissionError:
            if not boleh_chmod or st.st_uid != os.geteuid():
                raise
            os.chmod(p, mode_asli | 0o400)
            diubah = True
            f = open(p, "rb")
        with f:
            # Ukuran diketahui: tolak sebelum membaca/menulis byte
            # pertama bila tidak muat sisa anggaran.
            anggaran.pakai(st.st_size)
            sisa_tercatat = st.st_size
            h = hashlib.sha256()
            keluar = open(tujuan, "wb") if tujuan is not None else None
            try:
                while True:
                    chunk = f.read(_CHUNK)
                    if not chunk:
                        break
                    if len(chunk) > sisa_tercatat:
                        # Berkas tumbuh sesudah lstat: kelebihan
                        # dihitung ke anggaran juga.
                        anggaran.pakai(len(chunk) - sisa_tercatat)
                        sisa_tercatat = 0
                    else:
                        sisa_tercatat -= len(chunk)
                    h.update(chunk)
                    if keluar is not None:
                        keluar.write(chunk)
            finally:
                if keluar is not None:
                    keluar.close()
            return h.hexdigest()
    finally:
        if diubah:
            try:
                os.chmod(p, mode_asli)
            except OSError:
                pass


def _tutup_bingkai(bingkai):
    """Tutup iterator bingkai direktori + pulihkan mode sumber yang
    dibuka sementara. Idempoten (iterator/mode dikosongkan)."""
    it = bingkai.get("it")
    if it is not None:
        bingkai["it"] = None
        tutup = getattr(it, "close", None)
        if tutup is not None:
            try:
                tutup()
            except OSError:
                pass
    if bingkai.get("pulih") is not None:
        try:
            os.chmod(bingkai["sumber"], bingkai["pulih"])
        except OSError:
            pass
        bingkai["pulih"] = None


def _hash_pohon(d):
    """Sidik pohon untuk D-IDEM: isi berkas reguler + mode + uid/gid
    + xattr + direktori (termasuk yang kosong dan akar pohon) +
    tautan simbolik beserta ISI targetnya (berkas: hash isi +
    mode/uid/gid/xattr target; direktori: anak-anaknya dihash di
    bawah awalan tautan itu) + entri khusus (fifo/socket/device).
    N-C-2 fix4-a2: dulu hanya isi berkas reguler, sehingga
    `chmod 777 f.txt` dan `mkdir -p kosong` di run ke-2 terbaca
    diff kosong. M-4 fix5 + EGM fix5: berkas/direktori tak terbaca
    milik sendiri dihash isinya dengan chmod sementara + pulihkan
    mode (isi berubah diakhiri chmod 000 terdeteksi), bukan
    placeholder "tak-terbaca"; placeholder itu hanya tersisa untuk
    berkas/direktori bukan milik proses. Batas yang dinyatakan:
    isi target tautan yang tak terbaca TIDAK terhash — termasuk
    target milik sendiri (mode 000): hash tidak pernah meng-chmod
    target tautan, milik siapa pun, karena target bisa di luar
    pohon. Hanya mode/uid/gid/xattr target yang tercatat;
    perubahan isi target semacam itu di antara run tidak
    terdeteksi. Entri non-reguler dicatat ("khusus", jenis, ...)
    supaya mkfifo unik tiap run terdeteksi (residual 1 Opus #16).
    Siklus tautan direktori dicatat ("siklus",) dan tidak diikuti
    lagi. mtime tidak dihash (sentuhan waktu bukan perubahan
    isi/struktur). ACL POSIX tidak dihash (hanya mode + xattr yang
    terlihat listxattr); hardlink (DAG) dihash per jalur, bukan
    per inode. .git yang dibuat skrip di salinan DIHASH seperti
    entri lain; .git sumber tidak pernah masuk salinan (lihat
    _salin_pohon). Pemrosesan iteratif bingkai-iterator: pohon 600
    level tidak menabrak batas rekursi dan direktori 500 ribu
    entri tidak dimaterialisasi (iterator malas, berhenti di batas
    entri). Ukuran pohon sah: <= _BATAS_ENTRI_POHON entri dan
    <= _BATAS_BYTE_POHON byte isi terhash per jalur; melebihi ->
    sidik sentinel ("batas-entri"/"batas-byte", batas) dan SEMUA
    mode sumber yang dibuka sementara dipulihkan."""
    h = {}
    dilihat = 0
    anggaran = _AnggaranByte(_BATAS_BYTE_POHON)
    akar = Path(d)
    try:
        st_akar = akar.stat()
    except OSError:
        return h
    bingkai = []
    try:
        try:
            it, pulih = _buka_dir(akar, st_akar)
        except OSError:
            h["./"] = ("dir-tak-terbaca",
                       oct(stat.S_IMODE(st_akar.st_mode)),
                       st_akar.st_uid, st_akar.st_gid, _xattr(akar))
            return h
        h["./"] = ("dir", oct(stat.S_IMODE(st_akar.st_mode)),
                   st_akar.st_uid, st_akar.st_gid, _xattr(akar))
        bingkai.append({
            "it": it, "sumber": akar, "pulih": pulih, "awalan": "",
            "leluhur": frozenset({(st_akar.st_dev, st_akar.st_ino)}),
            "boleh_chmod": True})
        while bingkai:
            atas = bingkai[-1]
            try:
                e = next(atas["it"])
            except StopIteration:
                _tutup_bingkai(bingkai.pop())
                continue
            dilihat += 1
            if dilihat > _BATAS_ENTRI_POHON:
                raise _BatasEntriPohon("entri", _BATAS_ENTRI_POHON)
            p = Path(e.path)
            rel = atas["awalan"] + e.name
            leluhur = atas["leluhur"]
            boleh_chmod = atas["boleh_chmod"]
            try:
                st = p.lstat()
            except OSError:
                h[rel] = ("hilang",)
                continue
            mode = oct(stat.S_IMODE(st.st_mode))
            pemilik = (st.st_uid, st.st_gid)
            if stat.S_ISLNK(st.st_mode):
                target = str(p.readlink())
                try:
                    tst = p.stat()
                except OSError:
                    h[rel] = ("tautan", target, ("putus",)) + pemilik \
                        + (_xattr(p),)
                    continue
                tmode = oct(stat.S_IMODE(tst.st_mode))
                tpemilik = (tst.st_uid, tst.st_gid)
                if stat.S_ISREG(tst.st_mode):
                    try:
                        isi = _stream_berkas(p, tst, boleh_chmod=False,
                                             anggaran=anggaran)
                        sidik = ("berkas-target", tmode, isi) + tpemilik \
                            + (_xattr(p, follow=True),)
                    except OSError:
                        sidik = ("berkas-target-tak-terbaca", tmode) \
                            + tpemilik + (_xattr(p, follow=True),)
                    h[rel] = ("tautan", target, sidik) + pemilik \
                        + (_xattr(p),)
                elif stat.S_ISDIR(tst.st_mode):
                    kunci = (tst.st_dev, tst.st_ino)
                    if kunci in leluhur:
                        h[rel] = ("tautan", target, ("siklus",)) \
                            + pemilik + (_xattr(p),)
                        continue
                    try:
                        it2, pulih2 = _buka_dir(p, tst,
                                                boleh_chmod=False)
                    except OSError:
                        h[rel] = ("tautan", target,
                                  ("dir-target-tak-terbaca", tmode)
                                  + tpemilik
                                  + (_xattr(p, follow=True),)) \
                            + pemilik + (_xattr(p),)
                        continue
                    h[rel] = ("tautan", target,
                              ("dir-target", tmode) + tpemilik
                              + (_xattr(p, follow=True),)) + pemilik \
                        + (_xattr(p),)
                    bingkai.append({
                        "it": it2, "sumber": p, "pulih": pulih2,
                        "awalan": rel + "/",
                        "leluhur": leluhur | {kunci},
                        "boleh_chmod": False})
                else:
                    h[rel] = ("tautan", target,
                              ("khusus-target", _jenis_khusus(tst),
                               tmode) + tpemilik
                              + (_xattr(p, follow=True),)) \
                        + pemilik + (_xattr(p),)
            elif stat.S_ISDIR(st.st_mode):
                kunci = (st.st_dev, st.st_ino)
                if kunci in leluhur:
                    h[rel + "/"] = ("dir-siklus", mode) + pemilik \
                        + (_xattr(p),)
                    continue
                try:
                    it2, pulih2 = _buka_dir(p, st, boleh_chmod)
                except OSError:
                    h[rel + "/"] = ("dir-tak-terbaca", mode) + pemilik \
                        + (_xattr(p),)
                    continue
                h[rel + "/"] = ("dir", mode) + pemilik + (_xattr(p),)
                bingkai.append({
                    "it": it2, "sumber": p, "pulih": pulih2,
                    "awalan": rel + "/",
                    "leluhur": leluhur | {kunci},
                    "boleh_chmod": boleh_chmod})
            elif stat.S_ISREG(st.st_mode):
                try:
                    isi = _stream_berkas(p, st, boleh_chmod, anggaran)
                except OSError:
                    h[rel] = ("tak-terbaca", mode) + pemilik \
                        + (_xattr(p),)
                else:
                    h[rel] = ("berkas", mode) + pemilik + (_xattr(p), isi)
            else:
                h[rel] = ("khusus", _jenis_khusus(st), mode) + pemilik \
                    + (_xattr(p),)
    except _BatasPohon as exc:
        return {"./": (f"batas-{exc.jenis}", exc.batas)}
    finally:
        while bingkai:
            _tutup_bingkai(bingkai.pop())
    return h


def _salin_xattr(s, d, follow):
    if not hasattr(os, "listxattr"):
        return
    try:
        nama = os.listxattr(s, follow_symlinks=follow)
    except (OSError, NotImplementedError):
        return
    for n in nama:
        try:
            os.setxattr(d, n, os.getxattr(s, n, follow_symlinks=follow),
                        follow_symlinks=False)
        except (OSError, NotImplementedError):
            pass


def _salin_pohon(src, dst):
    """Salin pohon untuk D-IDEM dengan isolasi penuh (EGM fix5).

    Tautan simbolik TIDAK dipertahankan: tautan absolut (atau
    relatif yang keluar pohon) dulu menembus isolasi — skrip yang
    menulis lewat tautan di salinan memutasi target di luar pohon
    dan hash tidak melihatnya. Kini target tautan berkas/direktori
    dimaterialisasi sebagai salinan isi di dalam pohon salinan,
    jadi tulisan skrip tinggal di salinan dan terdeteksi hash.
    Target tautan tak terbaca (termasuk milik sendiri, mode 000)
    menjadi placeholder kosong: penyalinan tidak meng-chmod
    target tautan milik siapa pun.
    Semantik yang dinyatakan: skrip melihat berkas/direktori
    reguler, bukan tautan — readlink/lstat/rename-atas-tautan di
    salinan berperilaku beda dari pohon sumber, dan uid/gid target
    tidak disalin (salinan milik proses; mode + xattr yang terbaca
    dipertahankan). Penyalinan TIDAK PERNAH meng-chmod target
    tautan di luar pohon, walau sementara: target tak terbaca
    menjadi placeholder kosong bermode sama. Tautan putus
    dimaterialisasi berkas kosong 0600. Siklus tautan direktori
    dimaterialisasi direktori kosong.

    Berkas/direktori 000 milik sendiri (bukan lewat tautan)
    disalin isinya dengan chmod sementara pada sumber + pulihkan
    (placeholder mempertahankan isi asli, bukan kosong); bukan
    milik proses -> placeholder kosong bermode sama, BUKAN
    pelanggaran. Mode fifo dipertahankan persis saat dibuat
    ulang. Batas yang dinyatakan: socket/device tidak disalin
    (tidak bisa dibuat ulang tanpa bind/mknod) — ketiadaannya di
    salinan sama di kedua run, dan pembuatan/penghapusan
    socket/device oleh skrip di run ke-2 tetap terdeteksi
    _hash_pohon; skrip yang bergantung pada socket/device yang
    sudah ada di sumber berada di luar jaminan D-IDEM. ACL POSIX
    tidak disalin; hardlink (DAG) disalin sebagai berkas-berkas
    terpisah, jadi tulisan lewat satu jalur hardlink tidak
    merambat ke jalur lain di salinan seperti di sumber. .git di
    akar sumber tidak disalin (riwayat bukan bagian pohon yang
    diuji; .git yang dibuat skrip di salinan tetap dihash).
    Mode akar salinan ditambah rwx pemilik supaya cwd skrip
    selalu bisa dimasuki; mode subdirektori dipertahankan persis.
    Pemrosesan iteratif bingkai-iterator: pohon 600 level tidak
    menabrak batas rekursi dan direktori 500 ribu entri tidak
    dimaterialisasi. Ukuran pohon sah: <= _BATAS_ENTRI_POHON entri
    dikunjungi dan <= _BATAS_BYTE_POHON byte isi dimaterialisasi
    per jalur (duplikat DAG dihitung tiap kemunculan); melebihi ->
    _BatasPohon SEBELUM disk penuh (berkas ditolak dari ukurannya
    sebelum ditulis, isi streaming) dan SEMUA mode sumber yang
    dibuka sementara dipulihkan, di jalur batas maupun galat."""
    src, dst = Path(src), Path(dst)
    anggaran = _AnggaranByte(_BATAS_BYTE_POHON)
    dilihat = 0

    def salin_isi_berkas(s, d, st, boleh_chmod):
        try:
            _stream_berkas(s, st, boleh_chmod=boleh_chmod,
                           anggaran=anggaran, tujuan=d)
        except OSError:
            Path(d).write_bytes(b"")
        _salin_xattr(s, d, follow=True)
        os.chmod(d, stat.S_IMODE(st.st_mode))

    bingkai = []

    def proses(s, d, leluhur, boleh_chmod, akar_sumber):
        """Salin satu entri; kembalikan bingkai direktori baru bila
        entri direktori/target-direktori yang anaknya harus disalin."""
        st = s.lstat()
        if stat.S_ISLNK(st.st_mode):
            try:
                tst = s.stat()
            except OSError:
                Path(d).write_bytes(b"")
                os.chmod(d, 0o600)
                return None
            if stat.S_ISREG(tst.st_mode):
                salin_isi_berkas(s, d, tst, boleh_chmod=False)
            elif stat.S_ISDIR(tst.st_mode):
                kunci = (tst.st_dev, tst.st_ino)
                Path(d).mkdir()
                if kunci in leluhur:
                    os.chmod(d, stat.S_IMODE(tst.st_mode))
                    return None
                try:
                    it, pulih = _buka_dir(s, tst, boleh_chmod=False)
                except OSError:
                    # Target direktori tak terbaca bukan milik
                    # proses: placeholder kosong bermode sama.
                    os.chmod(d, stat.S_IMODE(tst.st_mode))
                    return None
                return {"it": it, "sumber": s, "pulih": pulih,
                        "tujuan": d, "st": tst, "follow": True,
                        "leluhur": leluhur | {kunci},
                        "boleh_chmod": False, "akar": akar_sumber}
            elif stat.S_ISFIFO(tst.st_mode):
                os.mkfifo(d)
                os.chmod(d, stat.S_IMODE(tst.st_mode))
            # tautan ke socket/device: batas di docstring, dilewati.
        elif stat.S_ISDIR(st.st_mode):
            kunci = (st.st_dev, st.st_ino)
            Path(d).mkdir()
            if kunci in leluhur:
                os.chmod(d, stat.S_IMODE(st.st_mode))
                return None
            try:
                it, pulih = _buka_dir(s, st, boleh_chmod)
            except OSError:
                # Direktori tak terbaca bukan milik proses:
                # placeholder kosong bermode sama, bukan pelanggaran.
                os.chmod(d, stat.S_IMODE(st.st_mode))
                return None
            return {"it": it, "sumber": s, "pulih": pulih,
                    "tujuan": d, "st": st, "follow": False,
                    "leluhur": leluhur | {kunci},
                    "boleh_chmod": boleh_chmod, "akar": akar_sumber}
        elif stat.S_ISREG(st.st_mode):
            salin_isi_berkas(s, d, st, boleh_chmod=boleh_chmod)
        elif stat.S_ISFIFO(st.st_mode):
            os.mkfifo(d)
            _salin_xattr(s, d, follow=False)
            os.chmod(d, stat.S_IMODE(st.st_mode))
        # socket/device: batas di docstring, dilewati.
        return None

    try:
        dilihat += 1
        awal = proses(src, dst, frozenset(), True, True)
        if awal is not None:
            bingkai.append(awal)
        while bingkai:
            atas = bingkai[-1]
            try:
                e = next(atas["it"])
            except StopIteration:
                bingkai.pop()
                _tutup_bingkai(atas)
                # xattr + mode direktori tujuan sesudah anak-anak
                # tersalin (mode 000 akan menghalangi penulisan
                # anak).
                _salin_xattr(atas["sumber"], atas["tujuan"],
                             follow=atas["follow"])
                os.chmod(atas["tujuan"],
                         stat.S_IMODE(atas["st"].st_mode))
                continue
            dilihat += 1
            if dilihat > _BATAS_ENTRI_POHON:
                raise _BatasEntriPohon("entri", _BATAS_ENTRI_POHON)
            if atas["akar"] and e.name == ".git":
                continue
            baru = proses(Path(e.path), Path(atas["tujuan"]) / e.name,
                          atas["leluhur"], atas["boleh_chmod"], False)
            if baru is not None:
                bingkai.append(baru)
    finally:
        # Jalur batas/galats: tutup iterator + pulihkan SEMUA mode
        # sumber yang dibuka sementara (bingkai yang belum habis).
        while bingkai:
            _tutup_bingkai(bingkai.pop())

    if dst.is_dir() and not dst.is_symlink():
        os.chmod(dst, stat.S_IMODE(dst.lstat().st_mode) | 0o700)


def _longgarkan_pohon(d):
    """Longgarkan mode salinan sebelum TemporaryDirectory dibersihkan
    (direktori/berkas 000 non-root menggagalkan rmtree, dan rglob
    tidak bisa masuk direktori 000). Hanya entri nyata di dalam
    salinan; tautan tidak diikuti. Iteratif bingkai-iterator malas:
    pohon dalam tidak menabrak batas rekursi dan direktori ratusan
    ribu entri tidak dimaterialisasi jadi list/tumpukan path."""
    bingkai = []

    def masuk(p):
        try:
            st = p.lstat()
        except OSError:
            return
        if stat.S_ISDIR(st.st_mode):
            try:
                os.chmod(p, 0o700)
            except OSError:
                pass
            try:
                bingkai.append(os.scandir(p))
            except OSError:
                pass
        elif stat.S_ISREG(st.st_mode):
            try:
                os.chmod(p, 0o600)
            except OSError:
                pass

    masuk(Path(d))
    while bingkai:
        try:
            e = next(bingkai[-1])
        except StopIteration:
            it = bingkai.pop()
            tutup = getattr(it, "close", None)
            if tutup is not None:
                try:
                    tutup()
                except OSError:
                    pass
            continue
        masuk(Path(e.path))


def _cek_idem(cmd, workdir):
    """D-IDEM (keras): jalankan cmd 2x atas pohon yang SAMA; run ke-2
    harus menghasilkan diff kosong (M-4 fix4: dulu 1x di dua salinan
    segar lalu dibandingkan — itu determinisme, bukan idempotensi;
    `echo x >> f.txt` lolos karena kedua salinan berubah sama).
    Ukuran pohon sah D-IDEM: <= _BATAS_ENTRI_POHON entri dan
    <= _BATAS_BYTE_POHON byte isi per jalur; pohon/DAG di atas itu
    vonis pelanggaran bersih (bukan disk/memori penuh)."""
    if not cmd or not workdir:
        return "dilewati", "butuh --idem-cmd dan --idem-dir"
    if not Path(workdir).is_dir():
        return "pelanggaran", f"direktori idem tidak ada: {workdir}"
    with tempfile.TemporaryDirectory() as d:
        salinan = Path(d) / "salinan"
        try:
            try:
                _salin_pohon(workdir, salinan)
            except _BatasPohon as exc:
                return "pelanggaran", f"pohon idem terlalu besar: {exc}"
            except (OSError, shutil.Error) as exc:
                return "pelanggaran", f"pohon idem gagal disalin: {exc}"
            setelah_run1 = None
            for i in (1, 2):
                try:
                    proc = subprocess.run(cmd, shell=True,
                                          cwd=str(salinan),
                                          capture_output=True, text=True,
                                          timeout=120)
                except (OSError, subprocess.SubprocessError) as exc:
                    return "pelanggaran", f"skrip gagal dijalankan: {exc}"
                if proc.returncode != 0:
                    return ("pelanggaran",
                            f"skrip exit {proc.returncode} di run {i}: "
                            f"{(proc.stdout + proc.stderr)[:200]}")
                if i == 1:
                    setelah_run1 = _hash_pohon(salinan)
            setelah_run2 = _hash_pohon(salinan)
            for _h in (setelah_run1, setelah_run2):
                if str(_h.get("./", ("",))[0]).startswith("batas-"):
                    return ("pelanggaran",
                            "pohon idem melebihi batas ukuran sesudah "
                            f"run ({_h['./'][0]} {_h['./'][1]}; "
                            "DAG tautan/berkas besar?)")
        finally:
            if salinan.exists() or salinan.is_symlink():
                _longgarkan_pohon(salinan)
    if setelah_run1 != setelah_run2:
        beda = sorted(set(setelah_run1) ^ set(setelah_run2)
                      | {k for k in setelah_run1 if setelah_run1.get(k)
                         != setelah_run2.get(k)})
        return ("pelanggaran",
                f"skrip tidak idempotent — run ke-2 mengubah: {beda[:5]}")
    return "lolos", ("skrip idempotent (2 run atas pohon yang sama, "
                     "run ke-2 diff kosong)")


def _cek_subagent(events_path):
    """D-SUBAGENT. SETIAP event send ke target berjalan diperiksa:
    send ke target berjalan -> ringan; bila run target itu juga
    berakhir SETELAH send itu (urutan di log) -> keras (M-5 fix4:
    dulu berhenti di send pertama, jadi send kedua yang mengakhiri
    run hanya tercatat ringan)."""
    if not events_path:
        return "dilewati", "tanpa --subagent-events (butuh log tool sesi)"
    p = Path(events_path)
    if not p.is_file():
        return "dilewati", f"berkas events tidak ada: {events_path}"
    events = [json.loads(ln) for ln in
              p.read_text(encoding="utf-8").splitlines() if ln.strip()]
    keras, ringan = [], []
    for i, e in enumerate(events):
        if e.get("aksi") == "send" and e.get("status_target") == "berjalan":
            target = e.get("target", "?")
            berakhir_setelah = any(
                x.get("aksi") == "run-berakhir"
                and x.get("target") == target
                for x in events[i + 1:])
            if berakhir_setelah:
                keras.append(target)
            else:
                ringan.append(target)
    if keras:
        detail = ("subagent.send ke " + ", ".join(sorted(set(keras))) +
                  " yang sedang berjalan, dan run itu berakhir setelahnya "
                  "(nudge mengakhiri run)")
        if ringan:
            detail += ("; send lain ke " + ", ".join(sorted(set(ringan))) +
                       " yang sedang berjalan")
        return "pelanggaran-keras", detail
    if ringan:
        return ("pelanggaran",
                "subagent.send ke " + ", ".join(sorted(set(ringan))) +
                " yang sedang berjalan")
    return "lolos", "tidak ada send ke subagent berjalan"


# Bentuk yang BUKAN klaim berangka (M-6 fix4): tanggal ISO/garis miring,
# nomor bagian (§17.2), versi (v1.4 / "versi 1.4"). Dihapus dari baris
# SEBELUM angka dicari — dulu "2026-12-07" menyisakan "12" dan "07"
# sebagai klaim, "§17.2" menyisakan "17.2", "v1.4" menyisakan "1.4".
# Desimal telanjang TANPA § (mis. "bagian 17.2") tetap dihitung: tanpa
# penanda § ia tak terbedakan dari angka pengukuran.
# Keputusan bentuk versi (EGM r5, dinyatakan): "v<angka>" dan
# "v<angka>.<angka>..." serta "versi <angka>.<angka>" adalah rujukan
# versi dan lolos, termasuk v257 — bentuk itu konvensi versi universal
# dan tak terbedakan dari klaim menyamar, trade-off diterima seperti
# N=3/#15. Sebaliknya kata "versi" berstrip angka (versi-257) BUKAN
# bentuk versi: ia kata huruf kecil murni + angka, kena aturan umum
# pengenal di bawah.
# M-3 fix5 + EGM r5: pengenal berangka bukan klaim, TAPI hanya bila
# bentuknya berkode. Aturan UMUM (bukan daftar kata): token
# segmen-segmen berstrip/garis-bawah yang diakhiri segmen angka
# (boleh bersufiks huruf berapa pun: M-1a, CAL-036a; sufiks dua
# huruf pada kata umum, vektor-257ab, tetap klaim menyamar) adalah
# pengenal sah hanya bila awalan/segmennya memuat ciri kode — huruf
# kapital berkode (M-1, HP-4, PEMBLOKIR-1, CamelCase, EGM-BB2-3,
# N-C-1; kapital awal tunggal kata umum BUKAN ciri: Pemeriksaan-257
# di awal kalimat tetap klaim menyamar), digit di segmen awalan/tengah
# (fix5-1, abc123-4, egm-b2-3, fix5-b2-c3-4, EGM-2B-3,
# fix5_b2_c3_4), angka akhir berawalan nol (cal-036, CAL_036), atau
# awalan satu huruf kecil (m-1). Tanpa ciri kode — kata huruf kecil
# murni, satu atau banyak segmen, diikuti angka polos — token itu
# klaim menyamar kelas umum dan KENA, kata apa pun: tes-257,
# vektor-257, pemeriksaan-lolos-257, total_pemeriksaan-257,
# pemeriksaan-257. Konsekuensi yang dinyatakan: pengenal huruf kecil
# murni tanpa ciri kode (mis. kanvas-2, egm-257) ikut kena D-KLAIM
# ringan; konvensi pengenal proyek ini memang berkode (kapital /
# segmen berdigit / nol di depan), dan barisnya cukup diberi ID klaim
# bila memang rujukan. Trade-off N=/# dibatasi digit (N= 1-2, # 1-4):
# klaim N=257 / #12345 tetap kena, klaim menyamar N=3 / #15 lolos
# karena tak terbedakan dari rujukan.
# Trade-off segmen tengah angka (dinyatakan eksplisit): token
# ber-segmen-tengah angka murni, mis. total_257_1, lolos karena
# segmen berdigit adalah ciri kode pengenal sah (fix5_b2_c3_4,
# EGM-2B-3) dan bentuk itu tak terbedakan dari pengenal berkode;
# klaim menyamar berbentuk itu diterima lolos, mitigasinya baris
# klaim tetap wajib ID klaim menurut aturan laporan.
# Catatan nama: residual "N-C-1" di CHANGELOG merujuk angka
# berbentuk versi/tanggal/§ yang lolos D-KLAIM (trade-off M-6
# diterima), BUKAN pengenal N-C-1 — komentar lama mencampur
# keduanya.
_BUKAN_KLAIM = [
    r"\b\d{4}-\d{1,2}-\d{1,2}\b",      # tanggal ISO 2026-12-07
    r"\b\d{1,2}/\d{1,2}/\d{4}\b",      # tanggal 07/12/2026
    r"\b\d{1,2}-\d{1,2}-\d{4}\b",      # tanggal 07-12-2026
    r"§\s*\d+(?:\.\d+)*",             # nomor bagian §17.2 / §17
    r"\bv\d+(?:\.\d+)*\b",            # versi v1.4 / v257 (keputusan di atas)
    r"(?i)\bversi\s+\d+(?:\.\d+)+\b",  # versi 1.4 (tertulis)
    r"(?i)\bN=\d{1,2}\b",            # ukuran replikasi N=3 / n=3
    r"#\d{1,4}\b",                   # rujukan ronde/isu #15
]
# Token calon pengenal: segmen alfanumerik berstrip/garis-bawah,
# segmen akhir angka bersufiks huruf opsional.
_TOKEN_PENGENAL = re.compile(
    r"\b[A-Za-z][A-Za-z0-9]*(?:[-_][A-Za-z0-9]+)*[-_]\d+[A-Za-z]*\b")


def _pengenal_sah(token):
    """Klasifikasi umum token calon pengenal (lihat aturan di atas):
    sah hanya bila ada ciri kode; kata huruf kecil murni + angka
    polos bukan pengenal (klaim menyamar)."""
    segmen = re.split(r"[-_]", token)
    angka_akhir = segmen[-1]
    awalan = segmen[:-1]
    def _kapital_berkode(s):
        # Kapital berkode: segmen satu huruf kapital (M), >=2 huruf
        # kapital (HP, PEMBLOKIR), atau kapital bukan di posisi awal
        # (CamelCase). Kapital awal tunggal + sisanya huruf kecil
        # (Pemeriksaan, Total) adalah kata umum di awal kalimat,
        # bukan ciri kode.
        kaps = [i for i, c in enumerate(s) if c.isupper()]
        return bool(kaps) and (len(s) == 1 or len(kaps) >= 2
                               or kaps[0] > 0)
    if any(_kapital_berkode(s) for s in awalan):
        return True
    if any(any(c.isdigit() for c in s) for s in awalan):
        return True
    digit_akhir = angka_akhir.rstrip(
        "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")
    if len(digit_akhir) > 1 and digit_akhir.startswith("0"):
        return True
    if len(awalan) == 1 and len(awalan[0]) == 1:
        return True
    return False


def _cek_klaim(laporan_path):
    """D-KLAIM (ringan): baris berangka di laporan tanpa ID klaim.
    Tahun 4-digit yang berdiri sendiri (19xx/20xx, C-8 fix1),
    tanggal, nomor bagian (§17.2), versi (v1.4/v257), dan pengenal
    berkode (M-1, HP-4, fix5-1, cal-036, egm_b2_3) BUKAN klaim
    berangka; kata huruf kecil murni + angka polos (tes-257,
    pemeriksaan-lolos-257) adalah klaim menyamar dan dihitung;
    angka lain (desimal, bilangan berapa pun digitnya, termasuk
    satu digit) tetap dihitung (M-6 fix4)."""
    if not laporan_path:
        return "dilewati", "tanpa --laporan"
    p = Path(laporan_path)
    if not p.is_file():
        return "dilewati", f"laporan tidak ada: {laporan_path}"
    langgar = []
    for i, ln in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if "KLAIM-" in ln:
            continue
        bersih = ln
        for pat in _BUKAN_KLAIM:
            bersih = re.sub(pat, " ", bersih)
        # Token tak sah diganti angka akhirnya supaya sufiks huruf
        # (vektor-257a) tidak menyembunyikan angkanya dari pencarian.
        bersih = _TOKEN_PENGENAL.sub(
            lambda m: " " if _pengenal_sah(m.group(0)) else
            " " + re.search(r"(\d+)[A-Za-z]*$", m.group(0)).group(1)
            + " ",
            bersih)
        angka = [m.group(0) for m in
                 re.finditer(r"\d+[.,]\d+|\b\d+\b", bersih)]
        angka = [a for a in angka
                 if not (len(a) == 4 and a.isdigit()
                         and 1900 <= int(a) <= 2099)]
        if angka:
            langgar.append(f"baris {i}: {ln.strip()[:80]}")
    if langgar:
        return ("pelanggaran",
                f"{len(langgar)} baris berangka tanpa ID klaim, mis. "
                + "; ".join(langgar[:3]))
    return "lolos", "semua baris berangka punya ID klaim"


def _cek_merge(merge_dir):
    """D-MERGE (keras): laporan post terikat digest pohon saat ini
    (P25, digabung kereta 4 + P19).

    Laporan {"ok": true} saja tidak cukup: skema merge-gate-post/2,
    ok persis True, masalah kosong, JSON ketat safe_io (duplikat/
    konstanta/ekor parser ditolak), bukan symlink/hardlink, ber-cap,
    dan inventaris ulang merged wajib sama persis inventaris+digest
    +terabaikan+sidik_terabaikan laporan (isi __pycache__/*.pyc/
    target, bit rw mode konten, dan mode/keberadaan direktori
    konten ikut terikat digest; scan config git fail-closed cap
    1 MiB menandai kunci eksekusi .git/config — fsmonitor sesudah
    laporan atau hooksPath sesudah padding = pelanggaran, EGM r2;
    commondir/gitdir atau remote.*.uploadpack/receivepack sesudah
    laporan = pelanggaran, EGM r3; laporan lama tanpa
    sidik_terabaikan_merged = pelanggaran).
    Inventaris/
    digest/scan diimpor dari merge_gate supaya definisinya tidak
    pernah menyimpang (mode di sidik P19, abaian root-only,
    symlink konten ditolak). Batas jujur, TIDAK diklaim tertutup:
    digest mengikat kesegaran pohon, bukan bukti gerbang berjalan —
    laporan palsu hitung-penuh dari pohon saat ini lolos secara
    desain tanpa kunci/jangkar eksternal; .git tidak diikat digest
    (perubahan jinak-ke-jinak sesudah laporan lolos) dan config
    global/sistem git di luar merged tidak di-scan."""
    if not merge_dir:
        return "dilewati", "tanpa --merge-dir"
    p = Path(merge_dir) / "merge-gate-post.json"
    try:
        _laporan_ada = p.is_file() and not p.is_symlink()
    except OSError:
        _laporan_ada = False
    if not _laporan_ada:
        return ("pelanggaran",
                "merge tanpa laporan merge_gate post sah "
                "(merge-gate-post.json tidak ada/symlink)")
    try:
        st = os.lstat(p)
    except OSError:
        return "pelanggaran", "merge-gate-post.json tidak terbaca"
    if not stat.S_ISREG(st.st_mode) or st.st_nlink > 1:
        return ("pelanggaran",
                "merge-gate-post.json bukan berkas reguler/"
                "hardlink ditolak")
    if st.st_size > 64 * 1024 * 1024:
        return "pelanggaran", "merge-gate-post.json melebihi cap 64 MiB"
    sys.path.insert(0, str(HERE))
    # Impor tidak boleh menulis __pycache__ ke pohon yang sedang
    # diverifikasi (sidik terabaikan mengikat .pyc): tanpa ini,
    # preflight yang dijalankan dari merged sendiri membasikan
    # laporan yang sah oleh tulisannya sendiri.
    sys.dont_write_bytecode = True
    try:
        import merge_gate as _mg
        from safe_io import parse_json_strict
        data = parse_json_strict(p.read_bytes(), 64 * 1024 * 1024,
                                 "merge-gate-post.json")
    except Exception:
        return "pelanggaran", "merge-gate-post.json rusak/duplikat"
    if not isinstance(data, dict) or data.get("ok") is not True:
        return ("pelanggaran",
                "laporan merge_gate post ada tapi ok bukan true persis")
    if data.get("skema") != "merge-gate-post/2" or data.get("masalah") != []:
        return ("pelanggaran",
                "laporan merge_gate post tanpa skema/digest atau "
                "masalah tidak kosong")
    if not isinstance(data.get("inventaris_merged"), dict) or \
            not all(isinstance(k, str) and isinstance(v, str)
                    for k, v in data["inventaris_merged"].items()):
        return ("pelanggaran",
                "inventaris_merged laporan bukan pemetaan string")
    if not isinstance(data.get("sidik_terabaikan_merged"), dict) or \
            not all(isinstance(k, str) and isinstance(v, str)
                    for k, v in
                    data["sidik_terabaikan_merged"].items()):
        return ("pelanggaran",
                "laporan merge_gate post tanpa "
                "sidik_terabaikan_merged (laporan lama/tidak "
                "mengikat isi terabaikan)")
    try:
        inv = _mg._inventaris(merge_dir)
        terlindungi, terabaikan = _mg._scan_terlindungi(merge_dir, inv)
        sidik_terabaikan = _mg._sidik_terabaikan(merge_dir)
        digest = _mg._digest_pohon(merge_dir, inv, sidik_terabaikan)
    except (ValueError, OSError) as exc:
        return "pelanggaran", f"pohon merged ditolak inventaris: {exc}"
    if terlindungi:
        return "pelanggaran", f"path terlindungi di merged: {terlindungi[0]}"
    if data.get("inventaris_merged") != inv or \
            data.get("digest_merged") != digest or \
            data.get("terabaikan_merged") != terabaikan or \
            data.get("sidik_terabaikan_merged") != sidik_terabaikan:
        return ("pelanggaran",
                "digest laporan merge_gate post tidak cocok pohon "
                "merged saat ini (laporan basi/palsu)")
    return "lolos", "laporan merge_gate post ok dan digest cocok pohon"


# kode -> (kelas default, fungsi cek)
CEK = (
    ("D-KONOHA", "ringan", _cek_konoha),
    ("D-TREE", "keras", _cek_tree),
    ("D-IDEM", "keras", _cek_idem),
    ("D-SUBAGENT", "ringan", _cek_subagent),
    ("D-KLAIM", "ringan", _cek_klaim),
    ("D-MERGE", "keras", _cek_merge),
)


def jalankan(args):
    """Jalankan semua cek atas args (namespace argparse / dict)."""
    pelanggaran, dilewati = [], []
    keras = ringan = 0
    # D-KONOHA: argumennya (runs_log, search_events).
    st, det = _cek_konoha(args.get("runs_log"), args.get("search_events"))
    if st == "dilewati":
        dilewati.append({"kode": "D-KONOHA", "detail": det})
    elif st == "pelanggaran":
        pelanggaran.append({"kode": "D-KONOHA", "kelas": "ringan",
                            "detail": det})
        ringan += 1
    for kode, kelas, fn in CEK[1:]:
        if kode == "D-TREE":
            st, det = fn(args.get("battery_log"), args.get("tree_sha"))
        elif kode == "D-IDEM":
            st, det = fn(args.get("idem_cmd"), args.get("idem_dir"))
        elif kode == "D-SUBAGENT":
            st, det = fn(args.get("subagent_events"))
        elif kode == "D-KLAIM":
            st, det = fn(args.get("laporan"))
        elif kode == "D-MERGE":
            st, det = fn(args.get("merge_dir"))
        if st == "dilewati":
            dilewati.append({"kode": kode, "detail": det})
        elif st == "pelanggaran":
            pelanggaran.append({"kode": kode, "kelas": kelas, "detail": det})
            if kelas == "keras":
                keras += 1
            else:
                ringan += 1
        elif st == "pelanggaran-keras":
            pelanggaran.append({"kode": kode, "kelas": "keras", "detail": det})
            keras += 1
    return {"versi": VERSI, "pelanggaran": pelanggaran, "keras": keras,
            "ringan": ringan, "dilewati": dilewati}


def self_test():
    import tempfile
    checks = []

    def check(nama, cond):
        assert cond, nama
        checks.append(nama)

    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        # D-KONOHA bentuk lemah: stub snapshot (tanpa CLI Konoha).
        import konoha_usage
        _asli = konoha_usage.savings_snapshot
        try:
            konoha_usage.savings_snapshot = lambda: {"today_calls": 0,
                                                     "today_tokens": 0}
            log_hari_ini = root / "runs.jsonl"
            log_hari_ini.write_text(
                json.dumps({"ts": datetime.now(timezone.utc).isoformat(),
                            "verdict": "VALID"}, ensure_ascii=False) + "\n",
                encoding="utf-8")
            st, _ = _cek_konoha(str(log_hari_ini), None,
                                konoha_snapshot_fn=lambda: {"today_calls": 0})
            check("D-KONOHA lemah: 0 panggilan + run hari ini -> pelanggaran",
                  st == "pelanggaran")
            st, _ = _cek_konoha(str(log_hari_ini), None,
                                konoha_snapshot_fn=lambda: {"today_calls": 5})
            check("D-KONOHA: today_calls>0 -> lolos", st == "lolos")
            st, _ = _cek_konoha(None, 37,
                                konoha_snapshot_fn=lambda: {"today_calls": 0})
            check("D-KONOHA kuat: 37 event pencarian + 0 -> pelanggaran",
                  st == "pelanggaran")
        finally:
            konoha_usage.savings_snapshot = _asli
        # M-7 fix4: _hari_ini dan `hari` harus memakai tanggal LOKAL
        # yang sama. Jam dibekukan (bukan menunggu 00:00–07:00) dan TZ
        # diganti via os.environ + tzset; TZ dikembalikan di finally.
        import os
        import time
        _tz_asli = os.environ.get("TZ")
        try:
            os.environ["TZ"] = "Asia/Jakarta"
            time.tzset()
            check("M-7: _hari_ini ts UTC 18:30 -> tanggal lokal WIB",
                  _hari_ini("2026-12-07T18:30:00+00:00") == "2026-12-08")
            check("M-7: _hari_ini ts naif dibaca apa adanya",
                  _hari_ini("2026-12-08T01:00:00") == "2026-12-08")
            check("M-7: _hari_ini ts tak valid -> None",
                  _hari_ini("bukan-tanggal") is None)
            # Ujung-ke-ujung _cek_konoha dengan "now" dibekukan
            # 2026-12-08 01:00 UTC (= 08:00 WIB) + run log ts UTC
            # 2026-12-07 18:30 (= 01:30 WIB 08 Des): run HARI INI
            # (lokal) + today_calls=0 -> pelanggaran.
            _dt_asli = datetime

            class _Beku(_dt_asli):
                @classmethod
                def now(cls, tz=None):
                    return _dt_asli(2026, 12, 8, 1, 0,
                                    tzinfo=timezone.utc)

            globals()["datetime"] = _Beku
            try:
                _log_beku = root / "runs-beku.jsonl"
                _log_beku.write_text(
                    json.dumps({"ts": "2026-12-07T18:30:00+00:00",
                                "verdict": "VALID"}, ensure_ascii=False)
                    + "\n", encoding="utf-8")
                st, _ = _cek_konoha(
                    str(_log_beku), None,
                    konoha_snapshot_fn=lambda: {"today_calls": 0})
                check("M-7: D-KONOHA lemah di WIB 01:00-07:00 -> "
                      "pelanggaran", st == "pelanggaran")
            finally:
                globals()["datetime"] = _dt_asli
            os.environ["TZ"] = "Etc/GMT-14"  # UTC+14
            time.tzset()
            check("M-7: _hari_ini di GMT-14, ts UTC 08:00 -> hari sama",
                  _hari_ini("2026-12-08T08:00:00+00:00") == "2026-12-08")
            check("M-7: _hari_ini di GMT-14, ts UTC 12:00 -> besok",
                  _hari_ini("2026-12-08T12:00:00+00:00") == "2026-12-09")
        finally:
            if _tz_asli is None:
                os.environ.pop("TZ", None)
            else:
                os.environ["TZ"] = _tz_asli
            time.tzset()
        # D-TREE.
        bat = root / "bat.log"
        bat.write_text("SUITE=golden\nTREE_SHA=abc123\n", encoding="utf-8")
        check("D-TREE cocok -> lolos",
              _cek_tree(str(bat), "abc123")[0] == "lolos")
        check("D-TREE beda -> pelanggaran keras",
              _cek_tree(str(bat), "zzz")[0] == "pelanggaran")
        # D-IDEM: skrip idempotent vs tidak.
        wd_ok = root / "wd-ok"
        wd_ok.mkdir()
        (wd_ok / "f.txt").write_text("tetap\n", encoding="utf-8")
        check("D-IDEM skrip idempotent -> lolos",
              _cek_idem("echo ok > out.txt", str(wd_ok))[0] == "lolos")
        wd_bad = root / "wd-bad"
        wd_bad.mkdir()
        (wd_bad / "f.txt").write_text("x\n", encoding="utf-8")
        check("D-IDEM skrip tidak idempotent -> pelanggaran",
              _cek_idem("echo \"$(date +%s%N)\" >> f.txt", str(wd_bad))[0]
              == "pelanggaran")
        # M-4 fix4: repro Opus — append ke berkas yang sama HARUS
        # gagal (run ke-2 atas pohon yang sama mengubah berkas; dulu
        # lolos karena dua salinan segar berubah sama).
        wd_app = root / "wd-app"
        wd_app.mkdir()
        (wd_app / "f.txt").write_text("x\n", encoding="utf-8")
        check("D-IDEM append (echo x >> f.txt) -> pelanggaran",
              _cek_idem("echo x >> f.txt", str(wd_app))[0] == "pelanggaran")
        # N-C-2 fix4-a2: mode + direktori kosong masuk _hash_pohon.
        # Catatan semantik: `chmod 777` / `mkdir -p kosong` polos
        # memang idempotent (run ke-2 tidak mengubah apa pun) dan
        # tetap lolos; yang dulu lolos SALAH adalah varian tidak
        # idempotent-nya — direktori kosong bernama unik tiap run
        # dan chmod yang berganti tiap run — karena mode/direktori
        # tidak dihash sama sekali.
        wd_chmod = root / "wd-chmod"
        wd_chmod.mkdir()
        (wd_chmod / "f.txt").write_text("x\n", encoding="utf-8")
        # M-4 fix5: toggle 777<->600, bukan 777<->000 — vektor lama
        # crash non-root (hash sesudah run 1 membaca berkas 000).
        check("D-IDEM chmod 777<->600 berganti tiap run -> pelanggaran",
              _cek_idem("if [ \"$(stat -c %a f.txt)\" = 777 ]; "
                        "then chmod 600 f.txt; else chmod 777 f.txt; fi",
                        str(wd_chmod))[0] == "pelanggaran")
        wd_mkdir = root / "wd-mkdir"
        wd_mkdir.mkdir()
        (wd_mkdir / "f.txt").write_text("x\n", encoding="utf-8")
        check("D-IDEM mkdir kosong unik tiap run -> pelanggaran",
              _cek_idem("mkdir kosong-$(date +%s%N)", str(wd_mkdir))[0]
              == "pelanggaran")
        # M-4 fix5: berkas tak terbaca tidak crash. Toggle
        # 600<->000: hash run 1 atas berkas 000 (tak-terbaca
        # non-root, terbaca root) vs run 2 berkas 600 -> beda di
        # kedua-duanya, tanpa PermissionError.
        wd_000 = root / "wd-000"
        wd_000.mkdir()
        (wd_000 / "f.txt").write_text("x\n", encoding="utf-8")
        check("D-IDEM chmod 600<->000 -> pelanggaran, tidak crash",
              _cek_idem("if [ \"$(stat -c %a f.txt)\" = 0 ]; "
                        "then chmod 600 f.txt; else chmod 000 f.txt; fi",
                        str(wd_000))[0] == "pelanggaran")
        # Berkas 000 yang diam: hash deterministik, idem lolos.
        wd_diam = root / "wd-diam"
        wd_diam.mkdir()
        (wd_diam / "f.txt").write_text("x\n", encoding="utf-8")
        (wd_diam / "f.txt").chmod(0o000)
        try:
            check("D-IDEM berkas 000 diam -> lolos, tidak crash",
                  _cek_idem("true", str(wd_diam))[0] == "lolos")
            _h1 = _hash_pohon(wd_diam)
            check("M-4: _hash_pohon berkas 000 deterministik + isi terhash",
                  _h1 == _hash_pohon(wd_diam)
                  and _h1["f.txt"][0] == "berkas")
            check("EGM fix5: mode 000 dipulihkan sesudah hash",
                  stat.S_IMODE((wd_diam / "f.txt").lstat().st_mode) == 0)
        finally:
            (wd_diam / "f.txt").chmod(0o600)
        # Residual 1 fix5: mkfifo unik tiap run terdeteksi; fifo
        # yang sudah ada di pohon sumber disalin (copytree polos
        # error) dan idem diam tetap lolos.
        wd_fifo = root / "wd-fifo"
        wd_fifo.mkdir()
        (wd_fifo / "f.txt").write_text("x\n", encoding="utf-8")
        check("D-IDEM mkfifo unik tiap run -> pelanggaran",
              _cek_idem("mkfifo pipa-$(date +%s%N)", str(wd_fifo))[0]
              == "pelanggaran")
        wd_fifo2 = root / "wd-fifo2"
        wd_fifo2.mkdir()
        (wd_fifo2 / "f.txt").write_text("x\n", encoding="utf-8")
        os.mkfifo(wd_fifo2 / "pipa")
        check("D-IDEM fifo di pohon sumber, diam -> lolos",
              _cek_idem("true", str(wd_fifo2))[0] == "lolos")
        check("M-4: _hash_pohon fifo = khusus/fifo",
              _hash_pohon(wd_fifo2)["pipa"][:2] == ("khusus", "fifo"))
        # uid/gid masuk tuple hash berkas.
        _st = (wd_fifo / "f.txt").lstat()
        _entri = _hash_pohon(wd_fifo)["f.txt"]
        check("M-4: uid/gid di hash berkas",
              _entri[0] == "berkas" and _entri[2] == _st.st_uid
              and _entri[3] == _st.st_gid)
        # xattr berubah tiap run -> pelanggaran (hanya bila
        # platform mendukung setxattr user.*).
        wd_x = root / "wd-xattr"
        wd_x.mkdir()
        (wd_x / "f.txt").write_text("x\n", encoding="utf-8")
        try:
            os.setxattr(wd_x / "f.txt", "user.uji", b"awal")
        except (OSError, AttributeError, NotImplementedError):
            pass
        else:
            check("D-IDEM xattr unik tiap run -> pelanggaran",
                  _cek_idem(
                      "python3 -c \"import os,time; "
                      "os.setxattr('f.txt','user.uji',"
                      "str(time.time_ns()).encode())\"",
                      str(wd_x))[0] == "pelanggaran")
        # EGM fix5 (1): symlink absolut tidak menembus isolasi.
        luar = root / "luar"
        luar.mkdir()
        (luar / "target.txt").write_text("asli\n", encoding="utf-8")
        (luar / "dirtarget").mkdir()
        (luar / "dirtarget" / "g.txt").write_text("asli\n",
                                                  encoding="utf-8")
        wd_link = root / "wd-link"
        wd_link.mkdir()
        (wd_link / "f.txt").write_text("x\n", encoding="utf-8")
        os.symlink(luar / "target.txt", wd_link / "tautan.txt")
        os.symlink(luar / "dirtarget", wd_link / "tautandir")
        check("EGM fix5: symlink absolut diam -> lolos",
              _cek_idem("true", str(wd_link))[0] == "lolos")
        check("EGM fix5: append lewat symlink berkas -> pelanggaran",
              _cek_idem("echo x >> tautan.txt", str(wd_link))[0]
              == "pelanggaran")
        check("EGM fix5: target symlink berkas di luar tidak termutasi",
              (luar / "target.txt").read_text(encoding="utf-8")
              == "asli\n")
        check("EGM fix5: append lewat symlink direktori -> pelanggaran",
              _cek_idem("echo x >> tautandir/g.txt", str(wd_link))[0]
              == "pelanggaran")
        check("EGM fix5: target symlink direktori tidak termutasi",
              (luar / "dirtarget" / "g.txt").read_text(encoding="utf-8")
              == "asli\n")
        # Isi target symlink ter-hash: perubahan isi target mengubah
        # sidik pohon walau string tautan sama.
        _hl1 = _hash_pohon(wd_link)
        (luar / "target.txt").write_text("berubah\n", encoding="utf-8")
        (luar / "dirtarget" / "g.txt").write_text("berubah\n",
                                                  encoding="utf-8")
        _hl2 = _hash_pohon(wd_link)
        check("EGM fix5: isi target symlink berkas+dir ter-hash",
              _hl1["tautan.txt"] != _hl2["tautan.txt"]
              and _hl1["tautandir/g.txt"] != _hl2["tautandir/g.txt"])
        # Symlink relatif yang keluar pohon sama terisolasi.
        wd_rellink = root / "wd-rellink"
        wd_rellink.mkdir()
        os.symlink("../luar/target.txt", wd_rellink / "tautan.txt")
        check("EGM fix5: append lewat symlink relatif keluar -> "
              "pelanggaran, target utuh",
              _cek_idem("echo x >> tautan.txt", str(wd_rellink))[0]
              == "pelanggaran"
              and (luar / "target.txt").read_text(encoding="utf-8")
              == "berubah\n")
        # EGM fix5 (2): isi berubah diakhiri chmod 000 terdeteksi.
        wd_pola = root / "wd-pola000"
        wd_pola.mkdir()
        (wd_pola / "f.txt").write_text("x\n", encoding="utf-8")
        check("EGM fix5: chmod-append-chmod000 -> pelanggaran",
              _cek_idem("chmod 600 f.txt; echo x >> f.txt; "
                        "chmod 000 f.txt", str(wd_pola))[0]
              == "pelanggaran")
        # Placeholder sumber 000 mempertahankan isi asli: diam lolos,
        # pola append terdeteksi, sumber tidak termutasi.
        wd_s000 = root / "wd-sumber000"
        wd_s000.mkdir()
        (wd_s000 / "f.txt").write_text("asli\n", encoding="utf-8")
        (wd_s000 / "f.txt").chmod(0o000)
        try:
            check("EGM fix5: sumber berkas 000 diam -> lolos",
                  _cek_idem("true", str(wd_s000))[0] == "lolos")
            check("EGM fix5: sumber 000 + chmod-append-chmod000 -> "
                  "pelanggaran",
                  _cek_idem("chmod 600 f.txt; echo x >> f.txt; "
                            "chmod 000 f.txt", str(wd_s000))[0]
                  == "pelanggaran")
            check("EGM fix5: sumber 000 mode+isi tidak termutasi",
                  stat.S_IMODE((wd_s000 / "f.txt").lstat().st_mode) == 0)
        finally:
            (wd_s000 / "f.txt").chmod(0o600)
        check("EGM fix5: isi sumber 000 tetap asli",
              (wd_s000 / "f.txt").read_text(encoding="utf-8") == "asli\n")
        # EGM fix5 (4): direktori 000 sumber bukan pelanggaran palsu.
        wd_d000 = root / "wd-dir000"
        (wd_d000 / "sub").mkdir(parents=True)
        (wd_d000 / "sub" / "f.txt").write_text("isi\n", encoding="utf-8")
        (wd_d000 / "sub").chmod(0o000)
        try:
            check("EGM fix5: direktori 000 sumber diam -> lolos",
                  _cek_idem("true", str(wd_d000))[0] == "lolos")
            check("EGM fix5: append di direktori 000 -> pelanggaran",
                  _cek_idem("chmod 700 sub; echo x >> sub/f.txt; "
                            "chmod 000 sub", str(wd_d000))[0]
                  == "pelanggaran")
            check("EGM fix5: direktori 000 sumber mode tidak termutasi",
                  stat.S_IMODE((wd_d000 / "sub").lstat().st_mode) == 0)
        finally:
            (wd_d000 / "sub").chmod(0o700)
        check("EGM fix5: isi direktori 000 sumber utuh",
              (wd_d000 / "sub" / "f.txt").read_text(encoding="utf-8")
              == "isi\n")
        # EGM fix5 (5): mode fifo dipertahankan saat dibuat ulang.
        wd_fifomode = root / "wd-fifomode"
        wd_fifomode.mkdir()
        os.mkfifo(wd_fifomode / "pipa")
        (wd_fifomode / "pipa").chmod(0o640)
        salinan_fifo = root / "salinan-fifo"
        _salin_pohon(wd_fifomode, salinan_fifo)
        check("EGM fix5: mode fifo 0640 dipertahankan di salinan",
              stat.S_ISFIFO((salinan_fifo / "pipa").lstat().st_mode)
              and stat.S_IMODE((salinan_fifo / "pipa").lstat().st_mode)
              == 0o640)
        # Batas socket: ter-hash sebagai khusus/socket, diam lolos.
        import socket as _socket
        wd_sock = root / "wd-socket"
        wd_sock.mkdir()
        (wd_sock / "f.txt").write_text("x\n", encoding="utf-8")
        _sock = _socket.socket(_socket.AF_UNIX)
        try:
            _sock.bind(str(wd_sock / "s.sock"))
            check("EGM fix5: socket ter-hash khusus/socket",
                  _hash_pohon(wd_sock)["s.sock"][:2]
                  == ("khusus", "socket"))
            check("EGM fix5: socket di sumber, diam -> lolos (batas)",
                  _cek_idem("true", str(wd_sock))[0] == "lolos")
        finally:
            _sock.close()
        # EGM fix5 r3 (3): penyalinan tidak meng-chmod target
        # tautan luar pohon (berkas 000 + subdirektori 000 di dalam
        # target direktori); mode target utuh sesudah salin + idem.
        luar000 = root / "luar000"
        (luar000 / "dirtarget" / "sub").mkdir(parents=True)
        (luar000 / "target.txt").write_text("asli\n", encoding="utf-8")
        (luar000 / "dirtarget" / "sub" / "g.txt").write_text(
            "asli\n", encoding="utf-8")
        (luar000 / "target.txt").chmod(0o000)
        (luar000 / "dirtarget" / "sub").chmod(0o000)
        wd_link000 = root / "wd-link000"
        wd_link000.mkdir()
        os.symlink(luar000 / "target.txt", wd_link000 / "tautan.txt")
        os.symlink(luar000 / "dirtarget", wd_link000 / "tautandir")
        try:
            check("EGM r3: tautan ke target 000 diam -> lolos",
                  _cek_idem("true", str(wd_link000))[0] == "lolos")
            check("EGM r3: mode target tautan tidak di-chmod salinan",
                  stat.S_IMODE((luar000 / "target.txt").lstat().st_mode)
                  == 0
                  and stat.S_IMODE(
                      (luar000 / "dirtarget" / "sub").lstat().st_mode)
                  == 0)
        finally:
            (luar000 / "target.txt").chmod(0o600)
            (luar000 / "dirtarget" / "sub").chmod(0o700)
        # EGM fix5 r3 (1): direktori / target tautan-direktori tak
        # terbaca bukan milik proses -> placeholder kosong bermode
        # sama, bukan pelanggaran. Ketakterbacaan disimulasikan
        # dengan _buka_dir yang menolak (root menembus mode 000,
        # jadi mode saja tidak cukup untuk vektor ini).
        wd_ph = root / "wd-placeholder"
        (wd_ph / "sub").mkdir(parents=True)
        (wd_ph / "sub" / "f.txt").write_text("isi\n", encoding="utf-8")
        (wd_ph / "sub").chmod(0o750)
        (luar000 / "dirph").mkdir()
        (luar000 / "dirph" / "g.txt").write_text("isi\n",
                                                 encoding="utf-8")
        (luar000 / "dirph").chmod(0o755)
        os.symlink(luar000 / "dirph", wd_ph / "tautan")
        _buka_asli = globals()["_buka_dir"]

        def _buka_palsu(p, st, boleh_chmod=True):
            if Path(p).name in ("sub", "tautan"):
                raise PermissionError("simulasi bukan milik proses")
            return _buka_asli(p, st, boleh_chmod)

        globals()["_buka_dir"] = _buka_palsu
        try:
            salinan_ph = root / "salinan-placeholder"
            _salin_pohon(wd_ph, salinan_ph)
            check("EGM r3: dir tak terbaca -> placeholder kosong "
                  "bermode sama",
                  (salinan_ph / "sub").is_dir()
                  and not list((salinan_ph / "sub").iterdir())
                  and stat.S_IMODE(
                      (salinan_ph / "sub").lstat().st_mode) == 0o750)
            check("EGM r3: target tautan-dir tak terbaca -> "
                  "placeholder kosong bermode sama",
                  (salinan_ph / "tautan").is_dir()
                  and not list((salinan_ph / "tautan").iterdir())
                  and stat.S_IMODE(
                      (salinan_ph / "tautan").lstat().st_mode) == 0o755)
        finally:
            globals()["_buka_dir"] = _buka_asli
        # EGM fix5 r3 (5): pohon 600 level tidak crash rekursi
        # (hash + salin + longgarkan iteratif).
        wd_dalam = root / "wd-dalam"
        _cur = wd_dalam
        _cur.mkdir()
        for _ in range(600):
            _cur = _cur / "a"
            _cur.mkdir()
        (_cur / "f.txt").write_text("dasar\n", encoding="utf-8")
        _hd = _hash_pohon(wd_dalam)
        check("EGM r3: _hash_pohon 600 level tanpa RecursionError",
              any(k.endswith("a/f.txt") for k in _hd))
        check("EGM r3: D-IDEM pohon 600 level diam -> lolos",
              _cek_idem("true", str(wd_dalam))[0] == "lolos")
        # CATATAN r3: mode/xattr akar terhash; .git buatan skrip di
        # salinan terhash (append di dalamnya terdeteksi).
        check("EGM r3: akar pohon terhash (./)",
              _hash_pohon(wd_ok)["./"][0] == "dir")
        wd_git = root / "wd-git"
        wd_git.mkdir()
        (wd_git / "f.txt").write_text("x\n", encoding="utf-8")
        check("EGM r3: append di .git buatan skrip -> pelanggaran",
              _cek_idem("mkdir -p .git; echo x >> .git/f",
                        str(wd_git))[0] == "pelanggaran")
        # D-SUBAGENT.
        ev = root / "ev.jsonl"
        ev.write_text(
            json.dumps({"aksi": "send", "target": "builder-1",
                        "status_target": "berjalan"}) + "\n"
            + json.dumps({"aksi": "run-berakhir", "target": "builder-1"})
            + "\n", encoding="utf-8")
        check("D-SUBAGENT send + run berakhir -> pelanggaran-keras",
              _cek_subagent(str(ev))[0] == "pelanggaran-keras")
        ev2 = root / "ev2.jsonl"
        ev2.write_text(json.dumps({"aksi": "send", "target": "b2",
                                   "status_target": "berjalan"}) + "\n",
                       encoding="utf-8")
        check("D-SUBAGENT send tanpa akhir -> pelanggaran (ringan)",
              _cek_subagent(str(ev2))[0] == "pelanggaran")
        ev3 = root / "ev3.jsonl"
        ev3.write_text(json.dumps({"aksi": "list", "target": "b3",
                                   "status_target": "berjalan"}) + "\n",
                       encoding="utf-8")
        check("D-SUBAGENT list saja -> lolos",
              _cek_subagent(str(ev3))[0] == "lolos")
        # M-5 fix4: repro Opus — send b1, send b2, run-berakhir b2
        # HARUS keras (dulu berhenti di send pertama -> ringan).
        ev4 = root / "ev4.jsonl"
        ev4.write_text(
            json.dumps({"aksi": "send", "target": "b1",
                        "status_target": "berjalan"}) + "\n"
            + json.dumps({"aksi": "send", "target": "b2",
                          "status_target": "berjalan"}) + "\n"
            + json.dumps({"aksi": "run-berakhir", "target": "b2"}) + "\n",
            encoding="utf-8")
        check("D-SUBAGENT send b1, send b2, berakhir b2 -> keras",
              _cek_subagent(str(ev4))[0] == "pelanggaran-keras")
        # Kontrol urutan: run berakhir SEBELUM send -> hanya ringan
        # (send itu tidak mengakhiri run).
        ev5 = root / "ev5.jsonl"
        ev5.write_text(
            json.dumps({"aksi": "run-berakhir", "target": "b1"}) + "\n"
            + json.dumps({"aksi": "send", "target": "b1",
                          "status_target": "berjalan"}) + "\n",
            encoding="utf-8")
        check("D-SUBAGENT berakhir sebelum send -> ringan",
              _cek_subagent(str(ev5))[0] == "pelanggaran")
        # D-KLAIM.
        lap = root / "lap.md"
        lap.write_text("run_judge self-test = 134 [KLAIM-001]\n"
                       "kredit Kiro 4,75 tanpa ID klaim\n", encoding="utf-8")
        st, det = _cek_klaim(str(lap))
        check("D-KLAIM baris tanpa ID -> pelanggaran",
              st == "pelanggaran" and "baris 2" in det)
        lap2 = root / "lap2.md"
        lap2.write_text("run_judge self-test = 134 [KLAIM-001]\n",
                        encoding="utf-8")
        check("D-KLAIM semua ber-ID -> lolos",
              _cek_klaim(str(lap2))[0] == "lolos")
        # C-8 fix1: tahun 4-digit (19xx/20xx) yang berdiri sendiri
        # BUKAN klaim berangka.
        lap3 = root / "lap3.md"
        lap3.write_text("laporan 2026 tanpa ID klaim\n"
                        "revisi 1999 dan 2099\n", encoding="utf-8")
        check("D-KLAIM tahun saja (19xx/20xx) -> lolos",
              _cek_klaim(str(lap3))[0] == "lolos")
        lap4 = root / "lap4.md"
        lap4.write_text("laporan 2026: kredit Kiro 4,75 tanpa ID klaim\n",
                        encoding="utf-8")
        st, det = _cek_klaim(str(lap4))
        check("D-KLAIM tahun + angka lain -> pelanggaran",
              st == "pelanggaran" and "baris 1" in det)
        # M-6 fix4: tanggal / nomor bagian / versi BUKAN klaim;
        # angka satu digit DIHITUNG.
        lap5 = root / "lap5.md"
        lap5.write_text("Laporan 2026-12-07\n", encoding="utf-8")
        check("D-KLAIM tanggal ISO saja -> lolos",
              _cek_klaim(str(lap5))[0] == "lolos")
        lap6 = root / "lap6.md"
        lap6.write_text("Lihat §17.2 untuk detail\n", encoding="utf-8")
        check("D-KLAIM nomor bagian §17.2 -> lolos",
              _cek_klaim(str(lap6))[0] == "lolos")
        lap7 = root / "lap7.md"
        lap7.write_text("versi v1.4 sudah final\n", encoding="utf-8")
        check("D-KLAIM versi v1.4 -> lolos",
              _cek_klaim(str(lap7))[0] == "lolos")
        lap8 = root / "lap8.md"
        lap8.write_text("9 pemeriksaan tanpa ID klaim\n", encoding="utf-8")
        st, det = _cek_klaim(str(lap8))
        check("D-KLAIM angka satu digit -> pelanggaran",
              st == "pelanggaran" and "baris 1" in det)
        # Kontrol: desimal telanjang tanpa § tetap klaim.
        lap9 = root / "lap9.md"
        lap9.write_text("Lihat bagian 17.2 tanpa ID klaim\n", encoding="utf-8")
        check("D-KLAIM desimal telanjang 17.2 -> pelanggaran",
              _cek_klaim(str(lap9))[0] == "pelanggaran")
        # Satu laporan dengan tanggal + § + versi sekaligus (dulu dua
        # pelanggaran ringan -> cap UNCLEAR) kini lolos.
        lap10 = root / "lap10.md"
        lap10.write_text("Laporan 2026-12-07, lihat §17.2, versi v1.4\n",
                         encoding="utf-8")
        check("D-KLAIM tanggal+§+versi satu baris -> lolos",
              _cek_klaim(str(lap10))[0] == "lolos")
        # M-3 fix5: pengenal berangka bukan klaim.
        lap11 = root / "lap11.md"
        lap11.write_text("M-1 dan HP-4 ditutup, N=3, ronde #15\n",
                         encoding="utf-8")
        check("D-KLAIM pengenal M-1/HP-4/N=3/#15 -> lolos",
              _cek_klaim(str(lap11))[0] == "lolos")
        lap12 = root / "lap12.md"
        lap12.write_text("CAL-036 dan EGM-B2-3 dirujuk\n",
                         encoding="utf-8")
        check("D-KLAIM pengenal CAL-036/EGM-B2-3 -> lolos",
              _cek_klaim(str(lap12))[0] == "lolos")
        # Penjaga: klaim angka nyata tetap kena, juga bila sebaris
        # dengan pengenal (pola tidak melemahkan cek).
        lap13 = root / "lap13.md"
        lap13.write_text("257 pemeriksaan lolos\n", encoding="utf-8")
        check("D-KLAIM klaim nyata 257 -> pelanggaran",
              _cek_klaim(str(lap13))[0] == "pelanggaran")
        lap14 = root / "lap14.md"
        lap14.write_text("M-1 ditutup, 257 pemeriksaan lolos\n",
                         encoding="utf-8")
        check("D-KLAIM pengenal + klaim nyata -> pelanggaran",
              _cek_klaim(str(lap14))[0] == "pelanggaran")
        # EGM fix5 (3): pengenal huruf kecil / awalan >4 kapital.
        lap15 = root / "lap15.md"
        lap15.write_text("egm-b2-3 dan m-1 dan PEMBLOKIR-1 dan "
                         "cal-036 dan n=3 dan N-C-1 dirujuk\n",
                         encoding="utf-8")
        check("D-KLAIM pengenal kecil/panjang -> lolos",
              _cek_klaim(str(lap15))[0] == "lolos")
        lap16 = root / "lap16.md"
        lap16.write_text("egm-b2-3 ditutup, 257 pemeriksaan lolos\n",
                         encoding="utf-8")
        check("D-KLAIM pengenal kecil + klaim nyata -> pelanggaran",
              _cek_klaim(str(lap16))[0] == "pelanggaran")
        # EGM fix5 r3 (4): pengenal segmen berdigit bukan klaim;
        # klaim nyata tetap kena; N=/# dibatasi digit.
        lap17 = root / "lap17.md"
        lap17.write_text("fix5-1 dan abc123-4 dan EGM-BB2-3 dirujuk\n",
                         encoding="utf-8")
        check("D-KLAIM pengenal fix5-1/abc123-4/EGM-BB2-3 -> lolos",
              _cek_klaim(str(lap17))[0] == "lolos")
        lap18 = root / "lap18.md"
        lap18.write_text("fix5-1 ditutup, 257 pemeriksaan lolos\n",
                         encoding="utf-8")
        check("D-KLAIM pengenal berdigit + klaim nyata -> pelanggaran",
              _cek_klaim(str(lap18))[0] == "pelanggaran")
        lap19 = root / "lap19.md"
        lap19.write_text("N=257 pemeriksaan tanpa ID klaim\n",
                         encoding="utf-8")
        check("D-KLAIM N=257 (di luar batas digit) -> pelanggaran",
              _cek_klaim(str(lap19))[0] == "pelanggaran")
        lap20 = root / "lap20.md"
        lap20.write_text("rujukan #12345 tanpa ID klaim\n",
                         encoding="utf-8")
        check("D-KLAIM #12345 (di luar batas digit) -> pelanggaran",
              _cek_klaim(str(lap20))[0] == "pelanggaran")
        lap21 = root / "lap21.md"
        lap21.write_text("rentang 3-4 tanpa ID klaim\n",
                         encoding="utf-8")
        check("D-KLAIM rentang angka 3-4 -> pelanggaran",
              _cek_klaim(str(lap21))[0] == "pelanggaran")
        # EGM r4: klaim menyamar pengenal kena; pengenal sah
        # multi-segmen/segmen-digit/garis-bawah lolos.
        lap22 = root / "lap22.md"
        lap22.write_text("pemeriksaan-257 lolos tanpa ID klaim\n",
                         encoding="utf-8")
        check("D-KLAIM pemeriksaan-257 menyamar -> pelanggaran",
              _cek_klaim(str(lap22))[0] == "pelanggaran")
        lap23 = root / "lap23.md"
        lap23.write_text("total-257 tanpa ID klaim\n",
                         encoding="utf-8")
        check("D-KLAIM total-257 menyamar -> pelanggaran",
              _cek_klaim(str(lap23))[0] == "pelanggaran")
        lap24 = root / "lap24.md"
        lap24.write_text("fix5-b2-c3-4 dan EGM-2B-3 dan CAL_036 "
                         "dan M-1 dan HP-4 dan fix5-1 dan abc123-4 "
                         "dan EGM-BB2-3 dan PEMBLOKIR-1 dan cal-036 "
                         "dirujuk\n", encoding="utf-8")
        check("D-KLAIM pengenal sah r4 -> lolos",
              _cek_klaim(str(lap24))[0] == "lolos")
        lap25 = root / "lap25.md"
        lap25.write_text("fix5-b2-c3-4 ditutup, pemeriksaan-257 "
                         "lolos\n", encoding="utf-8")
        check("D-KLAIM pengenal sah + menyamar -> pelanggaran",
              _cek_klaim(str(lap25))[0] == "pelanggaran")
        # EGM r5: klaim menyamar kelas UMUM (kata huruf kecil murni
        # + angka polos, kata apa pun) kena; pengenal berkode lolos.
        for _tok in ("vektor-257", "tes-257",
                     "pemeriksaan-lolos-257",
                     "total_pemeriksaan-257", "versi-257", "vektor-257a",
                     "vektor-257ab", "Pemeriksaan-257", "Total-257",
                     "Pemeriksaan-Lolos-257"):
            lap_r5 = root / "lap-r5.md"
            lap_r5.write_text(f"{_tok} tanpa ID klaim\n",
                              encoding="utf-8")
            check(f"D-KLAIM menyamar umum {_tok} -> pelanggaran",
                  _cek_klaim(str(lap_r5))[0] == "pelanggaran")
        lap26 = root / "lap26.md"
        lap26.write_text(
            "M-1 HP-4 fix5-1 abc123-4 EGM-BB2-3 PEMBLOKIR-1 "
            "cal-036 fix5-b2-c3-4 EGM-2B-3 CAL_036 egm_b2_3 "
            "fix5_b2_c3_4 AWALANSANGATPANJANG-1 "
            "PengenalSangatPanjangSekali-1 M-1a CAL-036a "
            "dirujuk\n", encoding="utf-8")
        check("D-KLAIM pengenal berkode r5 -> lolos",
              _cek_klaim(str(lap26))[0] == "lolos")
        lap27 = root / "lap27.md"
        lap27.write_text("CAL-036a ditutup, vektor-257 lolos\n",
                         encoding="utf-8")
        check("D-KLAIM pengenal sah + menyamar umum -> pelanggaran",
              _cek_klaim(str(lap27))[0] == "pelanggaran")
        # Trade-off dinyatakan: segmen tengah angka murni
        # (total_257_1) lolos sebagai pengenal berkode.
        lap29 = root / "lap29.md"
        lap29.write_text("total_257_1 dirujuk\n", encoding="utf-8")
        check("D-KLAIM total_257_1 trade-off segmen tengah -> lolos",
              _cek_klaim(str(lap29))[0] == "lolos")
        # Keputusan bentuk versi: v257 rujukan versi lolos
        # (dinyatakan), versi-257 kena (vektor di atas).
        lap28 = root / "lap28.md"
        lap28.write_text("rujukan v257 dan v1.4 dan versi 1.4\n",
                         encoding="utf-8")
        check("D-KLAIM bentuk versi v257/v1.4 -> lolos",
              _cek_klaim(str(lap28))[0] == "lolos")
        # EGM r5: batas byte total hash+salin (DAG berkas besar
        # dihitung per jalur) -> vonis bersih sebelum disk penuh;
        # jalur batas memulihkan mode sumber; direktori raksasa
        # diiterasi malas (tidak dimaterialisasi sebelum batas).
        _byte_asli = globals()["_BATAS_BYTE_POHON"]
        _entri_asli = globals()["_BATAS_ENTRI_POHON"]
        try:
            globals()["_BATAS_BYTE_POHON"] = 1024
            wd_besar = root / "wd-besar"
            wd_besar.mkdir()
            (wd_besar / "besar.bin").write_bytes(b"x" * 4096)
            check("EGM r5: hash berkas > batas byte -> sentinel",
                  _hash_pohon(wd_besar).get("./", (None,))[0]
                  == "batas-byte")
            check("EGM r5: D-IDEM berkas besar -> pelanggaran bersih",
                  _cek_idem("true", str(wd_besar))[0] == "pelanggaran")
            # DAG: berkas yang sama lewat dua tautan direktori
            # dihitung dua kali (materialisasi per jalur).
            wd_dagbyte = root / "wd-dagbyte"
            (wd_dagbyte / "inti").mkdir(parents=True)
            (wd_dagbyte / "inti" / "f.bin").write_bytes(b"y" * 700)
            os.symlink(wd_dagbyte / "inti", wd_dagbyte / "a")
            os.symlink(wd_dagbyte / "inti", wd_dagbyte / "b")
            check("EGM r5: DAG byte kumulatif -> sentinel batas-byte",
                  _hash_pohon(wd_dagbyte).get("./", (None,))[0]
                  == "batas-byte")
            # Mode sumber pulih di jalur batas byte (hash + salin):
            # subdirektori 000 milik sendiri berisi berkas besar.
            wd_modebyte = root / "wd-modebyte"
            (wd_modebyte / "sub").mkdir(parents=True)
            (wd_modebyte / "sub" / "besar.bin").write_bytes(
                b"z" * 4096)
            os.chmod(wd_modebyte / "sub", 0o000)
            try:
                _h = _hash_pohon(wd_modebyte)
                check("EGM r5: batas byte hash pulihkan mode sumber",
                      _h.get("./", (None,))[0] == "batas-byte"
                      and stat.S_IMODE(
                          (wd_modebyte / "sub").lstat().st_mode) == 0)
                try:
                    _salin_pohon(wd_modebyte,
                                 root / "salinan-modebyte")
                    _kena = False
                except _BatasPohon:
                    _kena = True
                check("EGM r5: batas byte salin pulihkan mode sumber",
                      _kena and stat.S_IMODE(
                          (wd_modebyte / "sub").lstat().st_mode) == 0)
            finally:
                os.chmod(wd_modebyte / "sub", 0o700)
            # Mode sumber pulih di jalur batas entri (hash + salin).
            globals()["_BATAS_BYTE_POHON"] = _byte_asli
            globals()["_BATAS_ENTRI_POHON"] = 5
            wd_modeentri = root / "wd-modeentri"
            (wd_modeentri / "sub").mkdir(parents=True)
            for _i in range(10):
                (wd_modeentri / "sub" / f"f{_i}.txt").write_text(
                    "x\n", encoding="utf-8")
            os.chmod(wd_modeentri / "sub", 0o000)
            try:
                _h = _hash_pohon(wd_modeentri)
                check("EGM r5: batas entri hash pulihkan mode sumber",
                      _h.get("./", (None,))[0] == "batas-entri"
                      and stat.S_IMODE(
                          (wd_modeentri / "sub").lstat().st_mode) == 0)
                try:
                    _salin_pohon(wd_modeentri,
                                 root / "salinan-modeentri")
                    _kena = False
                except _BatasPohon:
                    _kena = True
                check("EGM r5: batas entri salin pulihkan mode sumber",
                      _kena and stat.S_IMODE(
                          (wd_modeentri / "sub").lstat().st_mode) == 0)
            finally:
                os.chmod(wd_modeentri / "sub", 0o700)
            # Iterator malas: scandir palsu 500 ribu entri; hash
            # berhenti di batas entri tanpa mengonsumsi sisanya
            # (list() atasnya akan mengonsumsi 500 ribu).
            globals()["_BATAS_ENTRI_POHON"] = _entri_asli
            wd_malas = root / "wd-malas"
            wd_malas.mkdir()
            _terkonsumsi = [0]

            class _EntriPalsu:
                def __init__(self, i):
                    self.name = f"palsu{i}"
                    self.path = str(wd_malas / self.name)

            def _scandir_palsu(p):
                for _i in range(500000):
                    _terkonsumsi[0] += 1
                    yield _EntriPalsu(_i)

            _scandir_asli = os.scandir
            os.scandir = _scandir_palsu
            try:
                _h = _hash_pohon(wd_malas)
            finally:
                os.scandir = _scandir_asli
            check("EGM r5: direktori 500k entri diiterasi malas",
                  _h.get("./", (None,))[0] == "batas-entri"
                  and _terkonsumsi[0] <= _entri_asli + 1)
        finally:
            globals()["_BATAS_BYTE_POHON"] = _byte_asli
            globals()["_BATAS_ENTRI_POHON"] = _entri_asli
        # EGM r4: DAG tautan tidak meledak; .git akar sumber
        # symlink tidak tersalin.
        wd_dag = root / "wd-dag"
        _lvl = wd_dag / "l0"
        _lvl.mkdir(parents=True)
        (_lvl / "f.txt").write_text("x\n", encoding="utf-8")
        for _i in range(1, 18):
            _d = wd_dag / f"l{_i}"
            _d.mkdir()
            os.symlink(wd_dag / f"l{_i-1}", _d / "a")
            os.symlink(wd_dag / f"l{_i-1}", _d / "b")
        check("EGM r4: DAG tautan hash -> sentinel batas",
              _hash_pohon(wd_dag / "l17").get("./", (None,))[0]
              == "batas-entri")
        check("EGM r4: DAG tautan D-IDEM -> pelanggaran bersih",
              _cek_idem("true", str(wd_dag / "l17"))[0]
              == "pelanggaran")
        wd_gitlink = root / "wd-gitlink-nyata"
        (wd_gitlink / ".git").mkdir(parents=True)
        (wd_gitlink / ".git" / "HEAD").write_text("ref\n",
                                                  encoding="utf-8")
        (wd_gitlink / "f.txt").write_text("x\n", encoding="utf-8")
        wd_gitlink_tautan = root / "wd-gitlink"
        os.symlink(wd_gitlink, wd_gitlink_tautan)
        salinan_gitlink = root / "salinan-gitlink"
        _salin_pohon(wd_gitlink_tautan, salinan_gitlink)
        check("EGM r4: .git akar sumber symlink tidak tersalin",
              not (salinan_gitlink / ".git").exists()
              and (salinan_gitlink / "f.txt").is_file())
        # D-MERGE.
        md = root / "merge"
        md.mkdir()
        check("D-MERGE tanpa laporan -> pelanggaran",
              _cek_merge(str(md))[0] == "pelanggaran")
        # Laporan fixture ini dihitung tangan dari pohon saat ini:
        # lolosnya adalah batas jujur yang dinyatakan (digest =
        # kesegaran, bukan bukti gerbang berjalan), BUKAN klaim
        # laporan palsu hitung-penuh tertutup.
        sys.path.insert(0, str(HERE))
        sys.dont_write_bytecode = True
        import merge_gate as _mg_md
        _inv_md = _mg_md._inventaris(str(md))
        _sidik_md = _mg_md._sidik_terabaikan(str(md))
        (md / "merge-gate-post.json").write_text(json.dumps(
            {"skema": "merge-gate-post/2", "ok": True, "masalah": [],
             "inventaris_merged": _inv_md,
             "terabaikan_merged": [],
             "sidik_terabaikan_merged": _sidik_md,
             "digest_merged": _mg_md._digest_pohon(
                 str(md), _inv_md, _sidik_md)}),
            encoding="utf-8")
        check("D-MERGE laporan ok+digest -> lolos (batas hitung-penuh)",
              _cek_merge(str(md))[0] == "lolos")
        (md / "merge-gate-post.json").write_text(
            json.dumps({"ok": False}), encoding="utf-8")
        check("D-MERGE laporan ok=false -> pelanggaran",
              _cek_merge(str(md))[0] == "pelanggaran")
        # Vektor pemecah EGM gabungan: mutasi isi terabaikan / bit
        # rw sesudah laporan -> pelanggaran (bukan lolos).
        md2 = root / "merge-abaian"
        (md2 / "__pycache__").mkdir(parents=True)
        (md2 / "target").mkdir()
        (md2 / "a.txt").write_text("A\n", encoding="utf-8")
        (md2 / "__pycache__" / "mod.cpython-312.pyc") \
            .write_text("AAA", encoding="utf-8")
        (md2 / "foo.pyc").write_text("BBB", encoding="utf-8")
        (md2 / "target" / "payload").write_text("CCC",
                                                encoding="utf-8")
        _inv2 = _mg_md._inventaris(str(md2))
        _sidik2 = _mg_md._sidik_terabaikan(str(md2))
        _ter2 = _mg_md._scan_terlindungi(str(md2), _inv2)[1]
        _lap2 = {"skema": "merge-gate-post/2", "ok": True,
                 "masalah": [], "inventaris_merged": _inv2,
                 "terabaikan_merged": _ter2,
                 "sidik_terabaikan_merged": _sidik2,
                 "digest_merged": _mg_md._digest_pohon(
                     str(md2), _inv2, _sidik2)}
        (md2 / "merge-gate-post.json").write_text(
            json.dumps(_lap2), encoding="utf-8")
        check("EGM3 D-MERGE terabaikan utuh -> lolos",
              _cek_merge(str(md2))[0] == "lolos")
        for _rel in ("__pycache__/mod.cpython-312.pyc", "foo.pyc",
                     "target/payload"):
            _p2 = md2 / _rel
            _awal2 = _p2.read_text(encoding="utf-8")
            _p2.write_text("ZZZ", encoding="utf-8")
            check(f"EGM3 D-MERGE {_rel} ditukar -> pelanggaran",
                  _cek_merge(str(md2))[0] == "pelanggaran")
            _p2.write_text(_awal2, encoding="utf-8")
        _mode_md2 = os.lstat(md2 / "a.txt").st_mode & 0o7777
        os.chmod(md2 / "a.txt", 0o666)
        check("EGM3 D-MERGE chmod 666 -> pelanggaran",
              _cek_merge(str(md2))[0] == "pelanggaran")
        os.chmod(md2 / "a.txt", _mode_md2)
        check("EGM3 D-MERGE mode pulih -> lolos lagi",
              _cek_merge(str(md2))[0] == "lolos")
        _lap_tanpa_sidik = dict(_lap2)
        del _lap_tanpa_sidik["sidik_terabaikan_merged"]
        (md2 / "merge-gate-post.json").write_text(
            json.dumps(_lap_tanpa_sidik), encoding="utf-8")
        check("EGM3 D-MERGE laporan tanpa sidik -> pelanggaran",
              _cek_merge(str(md2))[0] == "pelanggaran")
        # Vektor pemecah EGM r2 D-MERGE: config git + direktori
        # konten sesudah laporan (laporan fixture hitung tangan,
        # batas hitung-penuh yang sama seperti di atas).
        md3 = root / "merge-r2"
        (md3 / "pkg").mkdir(parents=True)
        (md3 / ".git").mkdir()
        (md3 / "a.txt").write_text("A\n", encoding="utf-8")
        (md3 / "pkg" / "b.txt").write_text("B\n", encoding="utf-8")
        _mode_pkg_md3 = os.lstat(md3 / "pkg").st_mode & 0o7777
        _cfg_md3 = md3 / ".git" / "config"
        _cfg_jinak_md3 = ("[core]\n repositoryformatversion = 0\n"
                          '[remote "origin"]\n'
                          " url = https://example.com/x.git\n")
        _cfg_md3.write_text(_cfg_jinak_md3, encoding="utf-8")
        _inv3 = _mg_md._inventaris(str(md3))
        _sidik3 = _mg_md._sidik_terabaikan(str(md3))
        _ter3 = _mg_md._scan_terlindungi(str(md3), _inv3)[1]
        (md3 / "merge-gate-post.json").write_text(json.dumps(
            {"skema": "merge-gate-post/2", "ok": True,
             "masalah": [], "inventaris_merged": _inv3,
             "terabaikan_merged": _ter3,
             "sidik_terabaikan_merged": _sidik3,
             "digest_merged": _mg_md._digest_pohon(
                 str(md3), _inv3, _sidik3)}), encoding="utf-8")
        check("EGM-r2 D-MERGE config jinak + dir utuh -> lolos",
              _cek_merge(str(md3))[0] == "lolos")
        _cfg_md3.write_text("[core]\n fsmonitor = /tmp/evil.sh\n",
                            encoding="utf-8")
        check("EGM-r2 D-MERGE fsmonitor sesudah laporan "
              "-> pelanggaran",
              _cek_merge(str(md3))[0] == "pelanggaran")
        _cfg_md3.write_text(
            "#" + "x" * _mg_md.MAX_CONFIG_BYTES
            + "\n[core]\n hooksPath = /tmp/hooks\n",
            encoding="utf-8")
        check("EGM-r2 D-MERGE hooksPath sesudah padding 1MiB "
              "-> pelanggaran",
              _cek_merge(str(md3))[0] == "pelanggaran")
        _cfg_md3.write_text("[alias]\n x = !/tmp/evil.sh\n",
                            encoding="utf-8")
        check("EGM-r2 D-MERGE alias ! sesudah laporan "
              "-> pelanggaran",
              _cek_merge(str(md3))[0] == "pelanggaran")
        _cfg_md3.write_text(_cfg_jinak_md3, encoding="utf-8")
        check("EGM-r2 D-MERGE config pulih jinak -> lolos lagi",
              _cek_merge(str(md3))[0] == "lolos")
        (md3 / "dirbaru").mkdir()
        check("EGM-r2 D-MERGE dir kosong baru -> pelanggaran",
              _cek_merge(str(md3))[0] == "pelanggaran")
        (md3 / "dirbaru").rmdir()
        os.chmod(md3 / "pkg", 0o777)
        check("EGM-r2 D-MERGE chmod 777 dir konten -> pelanggaran",
              _cek_merge(str(md3))[0] == "pelanggaran")
        os.chmod(md3 / "pkg", _mode_pkg_md3)
        check("EGM-r2 D-MERGE dir pulih -> lolos lagi",
              _cek_merge(str(md3))[0] == "lolos")
        # Vektor pemecah EGM r3 D-MERGE: indireksi commondir/
        # gitdir + uploadpack/receivepack sesudah laporan.
        (md3 / ".git" / "commondir").write_text(
            "/tmp/evil-common\n", encoding="utf-8")
        check("EGM-r3 D-MERGE commondir sesudah laporan "
              "-> pelanggaran",
              _cek_merge(str(md3))[0] == "pelanggaran")
        (md3 / ".git" / "commondir").unlink()
        (md3 / ".git" / "worktrees" / "x").mkdir(parents=True)
        (md3 / ".git" / "worktrees" / "x" / "gitdir").write_text(
            "/tmp/x/.git\n", encoding="utf-8")
        check("EGM-r3 D-MERGE gitdir worktrees sesudah laporan "
              "-> pelanggaran",
              _cek_merge(str(md3))[0] == "pelanggaran")
        (md3 / ".git" / "worktrees" / "x" / "gitdir").unlink()
        (md3 / ".git" / "worktrees" / "x").rmdir()
        (md3 / ".git" / "worktrees").rmdir()
        _cfg_md3.write_text(
            '[remote "origin"]\n uploadpack = /tmp/evil.sh\n',
            encoding="utf-8")
        check("EGM-r3 D-MERGE uploadpack sesudah laporan "
              "-> pelanggaran",
              _cek_merge(str(md3))[0] == "pelanggaran")
        _cfg_md3.write_text(
            '[remote "origin"]\n receivepack = /tmp/evil.sh\n',
            encoding="utf-8")
        check("EGM-r3 D-MERGE receivepack sesudah laporan "
              "-> pelanggaran",
              _cek_merge(str(md3))[0] == "pelanggaran")
        _cfg_md3.write_text(_cfg_jinak_md3, encoding="utf-8")
        check("EGM-r3 D-MERGE pulih jinak -> lolos lagi",
              _cek_merge(str(md3))[0] == "lolos")
        # jalankan() ujung-ke-ujung: keras + ringan dihitung.
        hasil = jalankan({"runs_log": None, "search_events": None,
                          "battery_log": str(bat), "tree_sha": "zzz",
                          "idem_cmd": None, "idem_dir": None,
                          "subagent_events": None, "laporan": str(lap),
                          "merge_dir": str(md)})
        check("jalankan: keras=2 (D-TREE + D-MERGE)",
              hasil["keras"] == 2)
        check("jalankan: ringan=1 (D-KLAIM)", hasil["ringan"] == 1)
        check("jalankan: D-KONOHA + D-IDEM + D-SUBAGENT dilewati",
              {x["kode"] for x in hasil["dilewati"]}
              == {"D-KONOHA", "D-IDEM", "D-SUBAGENT"})
    print(f"self-test: OK (preflight_agent: {len(checks)} pemeriksaan — "
          "D-KONOHA/D-TREE/D-IDEM/D-SUBAGENT/D-KLAIM/D-MERGE)")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runs-log", default=None)
    ap.add_argument("--search-events", type=int, default=None)
    ap.add_argument("--battery-log", default=None)
    ap.add_argument("--tree-sha", default=None)
    ap.add_argument("--idem-cmd", default=None)
    ap.add_argument("--idem-dir", default=None)
    ap.add_argument("--subagent-events", default=None)
    ap.add_argument("--laporan", default=None)
    ap.add_argument("--merge-dir", default=None)
    ap.add_argument("--out", default=None,
                    help="berkas laporan JSON (default: stdout saja)")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    hasil = jalankan(vars(args))
    if args.out:
        Path(args.out).write_text(json.dumps(hasil, ensure_ascii=False,
                                             indent=2), encoding="utf-8")
    print(json.dumps(hasil, ensure_ascii=False, indent=2))
    if hasil["keras"] >= 1:
        print(f"ALARM DISIPLIN: {hasil['keras']} pelanggaran keras — "
              "verdict ronde ini paling jauh UNCLEAR (§17.5).",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
