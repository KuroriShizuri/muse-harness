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
    (2026-12-07), nomor bagian (§17.2), dan versi (v1.4) juga BUKAN
    klaim berangka (M-6 fix4); angka satu digit DIHITUNG.
  D-MERGE  (keras) — merge tanpa merge_gate.py pre/post (Q3). Butuh
    --merge-dir: laporan merge-gate-post.json harus ada di direktori itu.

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
import re
import shutil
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


def _hash_pohon(d):
    """Sidik pohon untuk D-IDEM: isi berkas reguler + mode + direktori
    (termasuk yang kosong) + target tautan simbolik. N-C-2 fix4-a2:
    dulu hanya isi berkas reguler, sehingga `chmod 777 f.txt` dan
    `mkdir -p kosong` di run ke-2 terbaca diff kosong. mtime tidak
    dihash (sentuhan waktu bukan perubahan isi/struktur)."""
    h = {}
    for p in sorted(Path(d).rglob("*")):
        rel = p.relative_to(d).as_posix()
        if rel == ".git" or rel.startswith(".git/"):
            continue
        if p.is_symlink():
            h[rel] = ("tautan", str(p.readlink()))
        elif p.is_dir():
            h[rel + "/"] = ("dir", oct(p.stat().st_mode & 0o7777))
        elif p.is_file():
            h[rel] = ("berkas", oct(p.stat().st_mode & 0o7777),
                      hashlib.sha256(p.read_bytes()).hexdigest())
    return h


def _cek_idem(cmd, workdir):
    """D-IDEM (keras): jalankan cmd 2x atas pohon yang SAMA; run ke-2
    harus menghasilkan diff kosong (M-4 fix4: dulu 1x di dua salinan
    segar lalu dibandingkan — itu determinisme, bukan idempotensi;
    `echo x >> f.txt` lolos karena kedua salinan berubah sama)."""
    if not cmd or not workdir:
        return "dilewati", "butuh --idem-cmd dan --idem-dir"
    if not Path(workdir).is_dir():
        return "pelanggaran", f"direktori idem tidak ada: {workdir}"
    with tempfile.TemporaryDirectory() as d:
        salinan = Path(d) / "salinan"
        shutil.copytree(workdir, salinan)
        setelah_run1 = None
        for i in (1, 2):
            try:
                proc = subprocess.run(cmd, shell=True, cwd=str(salinan),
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
_BUKAN_KLAIM = [
    r"\b\d{4}-\d{1,2}-\d{1,2}\b",      # tanggal ISO 2026-12-07
    r"\b\d{1,2}/\d{1,2}/\d{4}\b",      # tanggal 07/12/2026
    r"\b\d{1,2}-\d{1,2}-\d{4}\b",      # tanggal 07-12-2026
    r"§\s*\d+(?:\.\d+)*",             # nomor bagian §17.2 / §17
    r"\bv\d+(?:\.\d+)*\b",            # versi v1.4 / v1
    r"(?i)\bversi\s+\d+(?:\.\d+)+\b",  # versi 1.4 (tertulis)
]


def _cek_klaim(laporan_path):
    """D-KLAIM (ringan): baris berangka di laporan tanpa ID klaim.
    Tahun 4-digit yang berdiri sendiri (19xx/20xx, C-8 fix1),
    tanggal, nomor bagian (§17.2), dan versi (v1.4) BUKAN klaim
    berangka — tanggal/tahun/versi/nomor bagian saja tidak dihitung;
    angka lain (desimal, bilangan berapa pun digitnya, termasuk satu
    digit) tetap dihitung (M-6 fix4: dulu angka satu digit tidak
    dihitung sama sekali)."""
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
    """D-MERGE (keras): laporan merge_gate post harus ada."""
    if not merge_dir:
        return "dilewati", "tanpa --merge-dir"
    p = Path(merge_dir) / "merge-gate-post.json"
    if not p.is_file():
        return ("pelanggaran",
                "merge tanpa laporan merge_gate post "
                "(merge-gate-post.json tidak ada)")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return "pelanggaran", "merge-gate-post.json rusak (bukan JSON)"
    if not data.get("ok"):
        return ("pelanggaran",
                "laporan merge_gate post ada tapi ok=false — merge "
                "tidak lolos gerbang")
    return "lolos", "laporan merge_gate post ada dan ok=true"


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
        check("D-IDEM chmod berganti tiap run -> pelanggaran",
              _cek_idem("if [ \"$(stat -c %a f.txt)\" = 777 ]; "
                        "then chmod 000 f.txt; else chmod 777 f.txt; fi",
                        str(wd_chmod))[0] == "pelanggaran")
        wd_mkdir = root / "wd-mkdir"
        wd_mkdir.mkdir()
        (wd_mkdir / "f.txt").write_text("x\n", encoding="utf-8")
        check("D-IDEM mkdir kosong unik tiap run -> pelanggaran",
              _cek_idem("mkdir kosong-$(date +%s%N)", str(wd_mkdir))[0]
              == "pelanggaran")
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
        # D-MERGE.
        md = root / "merge"
        md.mkdir()
        check("D-MERGE tanpa laporan -> pelanggaran",
              _cek_merge(str(md))[0] == "pelanggaran")
        (md / "merge-gate-post.json").write_text(
            json.dumps({"ok": True}), encoding="utf-8")
        check("D-MERGE laporan ok -> lolos",
              _cek_merge(str(md))[0] == "lolos")
        (md / "merge-gate-post.json").write_text(
            json.dumps({"ok": False}), encoding="utf-8")
        check("D-MERGE laporan ok=false -> pelanggaran",
              _cek_merge(str(md))[0] == "pelanggaran")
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
