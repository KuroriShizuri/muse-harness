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
    (3) invarian — invariants.yaml harus terpenuhi (lihat bawah).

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
"""
import argparse
import collections
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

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


def _inventaris(d):
    """{path-relatif: sha256} untuk semua berkas di bawah d."""
    d = Path(d)
    if not d.is_dir():
        raise ValueError(f"direktori tidak ditemukan: {d}")
    out = {}
    for p in sorted(d.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(d).as_posix()
        if any(seg in ABAIKAN_DIR for seg in rel.split("/")):
            continue
        if rel.endswith(ABAIKAN_AKHIR):
            continue
        if rel in ABAIKAN_BERKAS:
            continue
        out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def _baris(path):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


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


def _baca_base(canvas_dir, base_dir):
    """CANVAS_BASE: --base-dir eksplisit menang; kalau tidak ada, baca
    canvas_base.json di kanvas. Kembalikan (base_dir, base_sha)."""
    if base_dir:
        return str(base_dir), None
    meta = Path(canvas_dir) / "canvas_base.json"
    if not meta.is_file():
        raise ValueError("tanpa CANVAS_BASE, merge ditolak — kanvas tidak "
                         "punya canvas_base.json dan --base-dir tidak "
                         "diberikan (lihat references/merge-gate.md)")
    data = json.loads(meta.read_text(encoding="utf-8"))
    base_dir = data.get("base_dir")
    if not base_dir:
        raise ValueError("canvas_base.json tanpa base_dir — merge ditolak")
    return base_dir, data.get("base_sha")


def cmd_pre(base_dir, canon_dir, canvas_dir):
    """(a) Sebelum merge: K, V, KONFLIK + keputusan per berkas."""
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


def _cek_invariant(entri, cwd):
    """Satu invarian -> (lolos, detail)."""
    iid = entri.get("id", "?")
    if "file" in entri:
        p = Path(cwd) / entri["file"]
        if not p.is_file():
            return False, f"{iid}: berkas tidak ada: {entri['file']}"
        teks = p.read_text(encoding="utf-8", errors="replace")
        cocok = re.findall(entri["regex"], teks)
        minimum = int(entri.get("min", 1))
        if len(cocok) >= minimum:
            return True, f"{iid}: {len(cocok)} cocok (>= {minimum})"
        return False, (f"{iid}: hanya {len(cocok)} cocok "
                       f"(butuh >= {minimum}) untuk {entri['regex']!r}")
    # Timeout 300 detik (bukan 120): run_judge --self-test butuh ~65 dtk
    # sendiri dan pernah dibunuh tepat 300 dtk tiga kali di CI (fix17) —
    # 120 dtk terlalu ketat bila mesin sibuk (invarian ini sempat gagal
    # hanya karena timeout saat CI jalan bersamaan).
    try:
        proc = subprocess.run(entri["cmd"], shell=True, cwd=str(cwd),
                              capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f"{iid}: perintah gagal dijalankan: {exc}"
    out = proc.stdout.strip()
    if proc.returncode != 0:
        return False, f"{iid}: exit {proc.returncode}: {out[:200]}"
    if "expect" in entri and "regex" in entri:
        m = re.search(entri["regex"], out)
        if m and m.group(1) == str(entri["expect"]):
            return True, f"{iid}: {m.group(1)} == {entri['expect']}"
        return False, (f"{iid}: regex {entri['regex']!r} atas {out[:120]!r} "
                       f"!= expect {entri['expect']!r}")
    if "expect_prefix" in entri:
        if out.startswith(str(entri["expect_prefix"])):
            return True, f"{iid}: awalan cocok {entri['expect_prefix']!r}"
        return False, (f"{iid}: {out[:40]!r} tidak berawalan "
                       f"{entri['expect_prefix']!r}")
    if "expect" in entri:
        if out == str(entri["expect"]):
            return True, f"{iid}: {out!r} == expect"
        return False, f"{iid}: {out!r} != expect {entri['expect']!r}"
    return False, f"{iid}: invarian tanpa expect/expect_prefix/regex"


def _muat_invariants(jalur):
    import yaml_lite
    data = yaml_lite.load_file(jalur)
    if not isinstance(data, list):
        raise ValueError(f"invariants.yaml harus daftar entri: {jalur}")
    return data


def cmd_invariants(cwd, invariants_path):
    """Jalankan semua invarian atas satu direktori."""
    hasil = []
    ok = True
    for entri in _muat_invariants(invariants_path):
        lolos, detail = _cek_invariant(entri, cwd)
        hasil.append({"id": entri.get("id", "?"), "lolos": lolos,
                      "detail": detail})
        ok = ok and lolos
    return {"dir": str(cwd), "invariants": str(invariants_path),
            "hasil": hasil, "ok": ok}


def cmd_post(base_dir, canon_dir, canvas_dir, merged_dir, invariants_path):
    """(c) Verifikasi pasca-merge yang gagal-keras."""
    pre = cmd_pre(base_dir, canon_dir, canvas_dir)
    base = pre["K"]
    kanvas = pre["V"]
    merged = _inventaris(merged_dir)
    kanon_inv = _inventaris(canon_dir)
    masalah = []
    # (c1) Perubahan kanonis tidak boleh terbalik.
    v_set = set(pre["V"])
    for p in base:
        if p not in v_set:
            # K-saja (kanvas tidak mengubahnya): merged == kanonis persis.
            if merged.get(p) != kanon_inv.get(p):
                masalah.append(f"REGRESI {p}: berkas kanonis-saja tidak "
                               "sama dengan kanonis di hasil merge")
        else:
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
                try:
                    _mentah[_nama] = (Path(_dir) / p).read_bytes()
                except OSError:
                    _mentah[_nama] = None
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
                contoh = sorted(hilang.elements())[:3]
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
                contoh = sorted(hilang_kanvas.elements())[:3]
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
                            f"merge: {baris!r} muncul "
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
                            f"merge: {baris!r} muncul "
                            f"{hitung_gabung[baris]}x (kanvas "
                            f"{hitung_kanvas[baris]}x + kanonis menambah "
                            f"{ditambah_kanonis.get(baris, 0)}x)")
    # (c1-kanvas, M-9 fix4) V-saja (kanvas mengubahnya, kanonis tidak):
    # merged harus sama persis dengan kanvas — bukan hanya "ada di V".
    # Tanpa ini, berkas baru kanvas yang isinya diganti sampah lolos
    # karena post hanya memeriksa keanggotaan. (Di sini `base` adalah
    # daftar K dari pre — nama warisan; V-saja berarti p di V dan
    # p tidak di K. Berkas KONFLIK dilewati: sudah diperiksa multiset
    # di atas. Berkas yang dihapus kanvas: kanvas_inv.get(p) None,
    # jadi merged yang mempertahankannya tertangkap di sini.)
    kanvas_inv = _inventaris(canvas_dir)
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
    # (c3) Invarian.
    inv = cmd_invariants(merged_dir, invariants_path)
    for h in inv["hasil"]:
        if not h["lolos"]:
            masalah.append(f"INVARIAN-GAGAL {h['detail']}")
    return {"pre": pre, "masalah": masalah, "invarian": inv,
            "ok": not masalah}


def self_test():
    import tempfile
    checks = []

    def check(nama, cond, detail=None):
        # EGM-B2-3/M-13 fix4-b3: raise eksplisit, bukan assert —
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
            Path(args.report_out).write_text(
                json.dumps(hasil, ensure_ascii=False, indent=2),
                encoding="utf-8")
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
