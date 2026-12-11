#!/usr/bin/env python3
"""Pembuktian klaim agen dari berkas, bukan ingatan (§17.4 / Q4 ronde 8).

Angka di dalam teks klaim WAJIB diekstrak oleh skrip dari output perintah
— tidak boleh diketik. `claim.py` menulis `runs/claims.jsonl`, dan paket
mengutip ID klaim. Format klaim (Opus ronde 8, Q4(a)):

  KLAIM[KLAIM-001]: run_judge self-test = 177
    bukti: scripts/run_judge.py (sha256 1a2b...) | perintah: python3
    scripts/run_judge.py --self-test | output: "self-test: OK
    (run_judge: 177 pemeriksaan ...)" | ts: ... | tree_sha: 9f8e...

Entri ganda untuk angka yang ditranskripsi dari sumber manusia (mis.
angka di layar/footer): angka ditulis dua kali secara terpisah, lalu
skrip membandingkan keduanya — bila berbeda, klaim tidak boleh dipakai
(mis. salah ketik 0,2109 menjadi 0,2139 akan tertangkap di sini).

Perintah:
  claim.py extract --cmd "..." --regex "..." --label "..."
      [--sumber berkas] [--tree dir] [--claims runs/claims.jsonl]
  claim.py double --label "..." --nilai1 X --nilai2 Y --sumber "..."
  claim.py check --id KLAIM-001 [--tree dir]
  claim.py rebut --id KLAIM-001 --dinilai-sha <sha>
  claim.py list [--claims ...]
  claim.py --self-test

MINTA_BUKTI_VERSI (Q4(c)): klaim yang menyalahkan judge (mis. klaim
"Opus salah baca" atau "temuan X gugur") wajib membawa bukti atas
versi artefak yang SAMA dengan yang dinilai judge saat itu — sha yang
sama dan kanvas yang sama; bukti atas versi lain tidak mencabut temuan.
`rebut` membandingkan tree_sha klaim dengan sha artefak yang dinilai;
bila berbeda -> status MINTA_BUKTI_VERSI, exit 2.

Klaim tanpa bukti ditulis BELUM_TERVERIFIKASI di paket (Q4(b)): di
verdict, klaim itu diperlakukan sama seperti TIDAK_TERBUKTI — bila
menyentuh kriteria kelas kritis: PEMBLOKIR; selain itu: catatan, dan
tidak boleh menjadi dasar VALID untuk klaim yang bersangkutan.
[ATURAN PAKET — BELUM DIIMPLEMENTASI di claim.py: skrip ini tidak
menulis paket dan tidak punya status BELUM_TERVERIFIKASI; yang ditulis
ke claims.jsonl hanya COCOK/TIDAK_COCOK (extract/double), sementara
KEDALUWARSA/MINTA_BUKTI_VERSI hanya dikembalikan check/rebut tanpa
ditulis. Jangan baca paragraf ini sebagai perilaku skrip ini.]

Output mentah perintah di bukti dipotong 500 karakter pertama
(bukti["output"] = output[:500]) — bukan output lengkap.

Penanda [DARI-RINGKASAN] tidak diterima sebagai bukti (Q7(d)): extract
dan double menolak label/nilai yang memuatnya, termasuk varian
case/zero-width/fullwidth (pencocokan ternormalisasi, EGM-B2-2).
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CLAIMS = HERE.parent / "runs" / "claims.jsonl"
RINGKASAN_MARKER = "[DARI-RINGKASAN]"
STATUS_COCOK = "COCOK"
STATUS_TIDAK_COCOK = "TIDAK_COCOK"
STATUS_MINTA_BUKTI_VERSI = "MINTA_BUKTI_VERSI"


def _ts():
    return datetime.now(timezone.utc).isoformat()


def _sha_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _tree_sha(tree_dir):
    """sha pohon kerja: hash ISI pohon (manifest path + sha256 isi,
    terurut) — SELALU dari isi, tidak pernah dari `git rev-parse HEAD`.

    M-8 fix4: HEAD tidak mencerminkan perubahan yang belum di-commit,
    jadi KEDALUWARSA tidak pernah muncul di pohon git (kanvas yang
    menyalin .git semuanya bernilai sha HEAD yang sama, sehingga rebut
    antarkanvas memberi COCOK). Hash isi berubah begitu satu byte
    berkas berubah — ter-commit atau belum. Pohon tanpa .git berperilaku
    SAMA (dulu sudah hash isi; kini kedua jalur satu).
    Mengabaikan .git, __pycache__, target, *.pyc — dan SELURUH
    direktori runs/ (M-3 fix1): runs/claims.jsonl ditulis tiap extract
    dan runs/runs.jsonl berubah tiap run, jadi menulis klaim langsung
    menginvalidasi klaim itu sendiri (check langsung KEDALUWARSA di
    pohon tanpa .git).
    Catatan desain: dua pohon dengan ISI sama punya sha sama walau
    riwayat git-nya berbeda — itu benar untuk klaim ini, karena bukti
    yang dinilai adalah isi pohon, bukan riwayatnya."""
    d = Path(tree_dir)
    h = hashlib.sha256()
    entri = []
    for p in sorted(d.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(d).as_posix()
        if rel.startswith(".git/") or "__pycache__" in rel \
                or rel.startswith("target/") or rel.endswith(".pyc") \
                or rel.startswith("runs/"):
            continue
        entri.append(f"{rel} {hashlib.sha256(p.read_bytes()).hexdigest()}")
    h.update("\n".join(entri).encode("utf-8"))
    return h.hexdigest()


def _baca_claims(path):
    p = Path(path)
    if not p.is_file():
        return []
    out = []
    for ln in p.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            out.append(json.loads(ln))
    return out


def _tulis_claim(path, entri):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entri, ensure_ascii=False) + "\n")


def _id_berikutnya(claims):
    n = 0
    for c in claims:
        m = re.fullmatch(r"KLAIM-(\d+)", str(c.get("klaim_id", "")))
        if m:
            n = max(n, int(m.group(1)))
    return f"KLAIM-{n + 1:03d}"


# EGM-B2-2 fix4-b3: pencocokan penanda dinormalisasi sama seperti
# build_packet._memuat_penanda (buang zero-width, lipat fullwidth ke
# ASCII, lowercase) — varian yang terbaca sebagai penanda yang sama
# tidak lolos gerbang claim.py hanya karena beda encoding.
_PENANDA_ZERO_WIDTH = frozenset(
    "\u200b\u200c\u200d\u2060\ufeff\u00ad")


def _memuat_penanda(teks):
    norm = []
    for ch in str(teks or ""):
        if ch in _PENANDA_ZERO_WIDTH:
            continue
        o = ord(ch)
        if 0xFF01 <= o <= 0xFF5E:
            ch = chr(o - 0xFEE0)
        norm.append(ch)
    return "[dari-ringkasan]" in "".join(norm).lower()


def _tolak_ringakasan(teks, konteks):
    if _memuat_penanda(teks):
        raise ValueError(f"{konteks} memuat penanda {RINGKASAN_MARKER} — "
                         "klaim dari ringkasan bukan bukti")


def cmd_extract(cmd, regex, label, sumber=None, tree=".", claims_path=None):
    """Jalankan cmd, ekstrak angka lewat regex (grup 1, atau seluruh
    cocok bila tanpa grup), tulis klaim. Kembalikan entri klaim."""
    _tolak_ringakasan(label, "label")
    _tolak_ringakasan(cmd, "perintah")
    try:
        rx = re.compile(regex)
    except re.error as exc:
        raise ValueError(f"regex tidak valid: {exc}")
    proc = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                          timeout=120)
    output = (proc.stdout + proc.stderr).strip()
    m = rx.search(output)
    if not m:
        raise ValueError(f"regex {regex!r} tidak cocok dengan output "
                         f"perintah (keluar {proc.returncode}, "
                         f"output: {output[:200]!r})")
    nilai = m.group(1) if m.lastindex else m.group(0)
    bukti = {"perintah": cmd, "regex": regex, "output": output[:500],
             "ts": _ts(), "tree_sha": _tree_sha(tree),
             "exit_code": proc.returncode}
    if sumber:
        bukti["berkas"] = str(sumber)
        bukti["sha256"] = _sha_file(sumber)
    claims = _baca_claims(claims_path or DEFAULT_CLAIMS)
    kid = _id_berikutnya(claims)
    entri = {"klaim_id": kid, "ts": _ts(),
             "pernyataan": f"{label} = {nilai}", "label": label,
             "nilai": nilai, "bukti": bukti, "status": STATUS_COCOK}
    _tulis_claim(claims_path or DEFAULT_CLAIMS, entri)
    return entri


def cmd_double(label, nilai1, nilai2, sumber, claims_path=None):
    """Entri ganda untuk angka transkripsi manusia: dua nilai independen
    dibandingkan. Berbeda -> status TIDAK_COCOK, exit 1 (klaim tidak
    boleh dipakai); sama -> status COCOK."""
    _tolak_ringakasan(label, "label")
    _tolak_ringakasan(nilai1, "nilai1")
    _tolak_ringakasan(nilai2, "nilai2")
    claims = _baca_claims(claims_path or DEFAULT_CLAIMS)
    kid = _id_berikutnya(claims)
    cocok = str(nilai1) == str(nilai2)
    entri = {"klaim_id": kid, "ts": _ts(),
             "pernyataan": f"{label} = {nilai1}", "label": label,
             "nilai": str(nilai1) if cocok else None,
             "bukti": {"sumber": sumber, "entri_ganda": [str(nilai1),
                                                         str(nilai2)],
                       "ts": _ts()},
             "status": STATUS_COCOK if cocok else STATUS_TIDAK_COCOK}
    _tulis_claim(claims_path or DEFAULT_CLAIMS, entri)
    return entri, cocok


def cmd_check(klaim_id, tree=".", claims_path=None):
    """Verifikasi ulang klaim extract: jalankan ulang perintah, ekstrak
    ulang, bandingkan nilai + tree_sha. Kembalikan (status, detail)."""
    claims = _baca_claims(claims_path or DEFAULT_CLAIMS)
    entri = next((c for c in claims if c.get("klaim_id") == klaim_id), None)
    if entri is None:
        raise ValueError(f"klaim tidak ditemukan: {klaim_id}")
    bukti = entri.get("bukti", {})
    if "perintah" not in bukti:
        return STATUS_TIDAK_COCOK, "klaim bukan hasil extract (tanpa perintah)"
    proc = subprocess.run(bukti["perintah"], shell=True, capture_output=True,
                          text=True, timeout=120)
    output = (proc.stdout + proc.stderr).strip()
    # Regex asal tidak disimpan terpisah: ekstrak ulang memakai pola
    # yang sama dengan saat extract — disimpan di bukti["regex"].
    regex = bukti.get("regex")
    if not regex:
        return STATUS_TIDAK_COCOK, "bukti tidak menyimpan regex asal"
    m = re.search(regex, output)
    if not m:
        return STATUS_TIDAK_COCOK, "regex tidak lagi cocok dengan output"
    nilai = m.group(1) if m.lastindex else m.group(0)
    if str(nilai) != str(entri.get("nilai")):
        return STATUS_TIDAK_COCOK, (
            f"nilai berubah: {entri.get('nilai')} -> {nilai}")
    tree_kini = _tree_sha(tree)
    if tree_kini != bukti.get("tree_sha"):
        return "KEDALUWARSA", (
            f"tree_sha berubah: {str(bukti.get('tree_sha'))[:12]}… -> "
            f"{tree_kini[:12]}… — klaim berumur >1 run, ekstrak ulang")
    return STATUS_COCOK, "nilai + tree_sha sama"


def cmd_rebut(klaim_id, dinilai_sha, claims_path=None):
    """MINTA_BUKTI_VERSI: klaim sanggahan hanya sah bila tree_sha klaim
    sama dengan sha artefak yang dinilai judge. Kembalikan
    (status, detail); status MINTA_BUKTI_VERSI -> exit 2."""
    claims = _baca_claims(claims_path or DEFAULT_CLAIMS)
    entri = next((c for c in claims if c.get("klaim_id") == klaim_id), None)
    if entri is None:
        raise ValueError(f"klaim tidak ditemukan: {klaim_id}")
    tree_klaim = entri.get("bukti", {}).get("tree_sha")
    if not tree_klaim:
        return STATUS_MINTA_BUKTI_VERSI, (
            "klaim tanpa tree_sha — tidak bisa dibuktikan atas versi "
            "yang sama dengan yang dinilai")
    if tree_klaim != dinilai_sha:
        return STATUS_MINTA_BUKTI_VERSI, (
            f"tree_sha klaim {str(tree_klaim)[:12]}… != sha artefak yang "
            f"dinilai {str(dinilai_sha)[:12]}… — bukti atas versi lain "
            "tidak mencabut temuan")
    return STATUS_COCOK, "tree_sha klaim sama dengan artefak yang dinilai"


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
        claims = str(Path(d) / "claims.jsonl")
        tree = Path(d) / "pohon"
        tree.mkdir()
        (tree / "a.txt").write_text("isi a\n", encoding="utf-8")
        # extract: angka dari output perintah, bukan ketikan.
        e1 = cmd_extract("echo 'self-test: OK (run_judge: 134 pemeriksaan)'",
                         r"run_judge: (\d+)", "run_judge self-test",
                         sumber=str(tree / "a.txt"), tree=str(tree),
                         claims_path=claims)
        check("extract -> KLAIM-001", e1["klaim_id"] == "KLAIM-001")
        check("extract -> nilai 134", e1["nilai"] == "134")
        check("extract -> bukti ada sha + tree_sha",
              e1["bukti"].get("sha256") == _sha_file(tree / "a.txt")
              and e1["bukti"].get("tree_sha"))
        check("extract -> pernyataan memuat label + nilai",
              e1["pernyataan"] == "run_judge self-test = 134")
        # extract: regex tidak cocok -> ValueError, klaim tidak ditulis.
        try:
            cmd_extract("echo 'tidak ada angka'", r"(\d+)", "x",
                        tree=str(tree), claims_path=claims)
            check("extract regex tak cocok harus gagal", False)
        except ValueError:
            check("extract regex tak cocok -> ValueError", True)
        check('klaim gagal tidak boleh tertulis', len(_baca_claims(claims)) == 1)
        # double: sama -> COCOK; beda -> TIDAK_COCOK (kasus 0,2109/0,2139).
        e2, ok2 = cmd_double("kredit Kiro ronde 8", "4,75", "4,75",
                             "footer sesi 1801b364", claims_path=claims)
        check("double sama -> COCOK", ok2 and e2["status"] == STATUS_COCOK)
        e3, ok3 = cmd_double("kredit Kiro ronde 8", "0,2109", "0,2139",
                             "footer sesi X", claims_path=claims)
        check("double beda -> TIDAK_COCOK", (not ok3)
              and e3["status"] == STATUS_TIDAK_COCOK
              and e3["nilai"] is None)
        # check: jalankan ulang perintah, ekstrak ulang, bandingkan.
        st, det = cmd_check("KLAIM-001", tree=str(tree), claims_path=claims)
        check("check nilai + tree sama -> COCOK", st == STATUS_COCOK)
        (tree / "a.txt").write_text("isi a berubah lagi\n", encoding="utf-8")
        st, det = cmd_check("KLAIM-001", tree=str(tree), claims_path=claims)
        check("check tree berubah -> KEDALUWARSA", st == "KEDALUWARSA")
        (tree / "a.txt").write_text("isi a\n", encoding="utf-8")
        # rebut: tree_sha sama -> COCOK; beda -> MINTA_BUKTI_VERSI.
        st, _ = cmd_rebut("KLAIM-001", e1["bukti"]["tree_sha"],
                          claims_path=claims)
        check("rebut versi sama -> COCOK", st == STATUS_COCOK)
        st, det = cmd_rebut("KLAIM-001", "0" * 64, claims_path=claims)
        check("rebut versi lain -> MINTA_BUKTI_VERSI",
              st == STATUS_MINTA_BUKTI_VERSI and "tidak mencabut" in det)
        # [DARI-RINGKASAN] ditolak sebagai bukti.
        try:
            cmd_double("x", "7 [DARI-RINGKASAN]", "7", "sumber",
                       claims_path=claims)
            check("double [DARI-RINGKASAN] harus ditolak", False)
        except ValueError:
            check("double [DARI-RINGKASAN] -> ValueError", True)
        try:
            cmd_extract("echo 7", r"(\d+)", "x [DARI-RINGKASAN]",
                        tree=str(tree), claims_path=claims)
            check("extract [DARI-RINGKASAN] harus ditolak", False)
        except ValueError:
            check("extract [DARI-RINGKASAN] -> ValueError", True)
        # EGM-B2-2 fix4-b3: varian case/zero-width/fullwidth penanda
        # juga ditolak (pencocokan ternormalisasi).
        for _var in ("7 [dari-ringkasan]", "7 [DARI-\u200bRINGKASAN]",
                     "7 \uff3bDARI-RINGKASAN\uff3d"):
            try:
                cmd_double("x", _var, "7", "sumber", claims_path=claims)
                check(f"double varian penanda {_var!r} harus ditolak",
                      False)
            except ValueError:
                check(f"double varian penanda {_var!r} -> ValueError",
                      True)
        # CATATAN fix5: _memuat_penanda claim = salinan ketiga;
        # kunci kesetaraan dengan build_packet atas daftar varian
        # (termasuk di luar kelas ternormalisasi: NBSP, homoglyph,
        # kurung CJK, underscore, en-dash — keduanya harus sepakat).
        import build_packet as _bp
        for _var in ("[DARI-RINGKASAN]", "[dari-ringkasan]",
                     "[DARI-\u200bRINGKASAN]", "\uff3bDARI-RINGKASAN\uff3d",
                     "[DARI\u00a0RINGKASAN]", "[DARI_RINGKASAN]",
                     "[DARI\u2013RINGKASAN]", "\u3010DARI-RINGKASAN\u3011",
                     "[D\u0410RI-RINGK\u0410S\u0410N]",
                     "teks biasa", "", None):
            check(f"paritas penanda claim/build_packet {_var!r}",
                  _memuat_penanda(_var) == _bp._memuat_penanda(_var or ""))
        # _tree_sha: berubah bila isi pohon berubah; stabil bila sama.
        t1 = _tree_sha(str(tree))
        (tree / "a.txt").write_text("isi a berubah\n", encoding="utf-8")
        check("tree_sha berubah bila isi berubah",
              _tree_sha(str(tree)) != t1)
        check("tree_sha stabil", _tree_sha(str(tree)) == _tree_sha(str(tree)))
        # M-8 fix4 (repro Opus verbatim): di pohon GIT, perubahan yang
        # belum di-commit HARUS menginvalidasi klaim — dulu _tree_sha
        # memakai `git rev-parse HEAD`, jadi check tetap COCOK.
        # Vektor dilewati bila git tidak ada (bukan gagal).
        import shutil as _shutil
        if _shutil.which("git"):
            import os as _os
            _repo = Path(d) / "repo-git"
            _repo.mkdir()
            _env_git = dict(_os.environ, GIT_AUTHOR_NAME="uji",
                            GIT_AUTHOR_EMAIL="uji@uji",
                            GIT_COMMITTER_NAME="uji",
                            GIT_COMMITTER_EMAIL="uji@uji")

            def _git(*a):
                subprocess.run(["git", *a], cwd=str(_repo),
                               capture_output=True, check=True, env=_env_git)

            _git("init", "-q")
            (_repo / "a.txt").write_text("v1\n", encoding="utf-8")
            _git("add", "a.txt")
            _git("commit", "-qm", "c1")
            _claims_git = str(Path(d) / "claims-git.jsonl")
            _eg = cmd_extract(
                "echo 'self-test: OK (run_judge: 177 pemeriksaan)'",
                r"run_judge: (\d+)", "run_judge self-test",
                tree=str(_repo), claims_path=_claims_git)
            _st, _ = cmd_check(_eg["klaim_id"], tree=str(_repo),
                               claims_path=_claims_git)
            check("M-8 git tanpa perubahan -> COCOK", _st == STATUS_COCOK)
            (_repo / "a.txt").write_text("v2 belum commit\n",
                                         encoding="utf-8")
            _st, _ = cmd_check(_eg["klaim_id"], tree=str(_repo),
                               claims_path=_claims_git)
            check("M-8 git ubah tanpa commit -> KEDALUWARSA",
                  _st == "KEDALUWARSA")
            (_repo / "a.txt").write_text("v1\n", encoding="utf-8")
            # Commit KOSONG (HEAD berubah, isi sama) tidak boleh
            # menginvalidasi klaim — sha didefinisikan isi, bukan HEAD.
            _git("commit", "-qm", "kosong", "--allow-empty")
            _st, _ = cmd_check(_eg["klaim_id"], tree=str(_repo),
                               claims_path=_claims_git)
            check("M-8 git commit kosong (isi sama) -> tetap COCOK",
                  _st == STATUS_COCOK)
        else:
            print("  (lewati vektor git M-8: git tidak ditemukan)")
        # M-3 fix1: extract -> check dengan tree default yang sama dan
        # klaim DI DALAM tree (runs/claims.jsonl di bawah tree) — dulu
        # langsung KEDALUWARSA karena menulis klaim mengubah hash
        # pohon; runs/ kini dikecualikan dari _tree_sha.
        claims_dalam = str(tree / "runs" / "claims.jsonl")
        e4 = cmd_extract("echo 'self-test: OK (run_judge: 174 pemeriksaan)'",
                         r"run_judge: (\d+)", "run_judge self-test",
                         tree=str(tree), claims_path=claims_dalam)
        st, _ = cmd_check(e4["klaim_id"], tree=str(tree),
                          claims_path=claims_dalam)
        check("M-3 extract -> check satu tree, klaim di dalam tree -> COCOK",
              st == STATUS_COCOK)
        # list: 3 klaim tertulis (extract 1 + double 2).
        check("list membaca 3 klaim", len(_baca_claims(claims)) == 3)
    print(f"self-test: OK (claim: {len(checks)} pemeriksaan — extract, "
          "double, rebut, ringkasan)")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="perintah")
    p_ex = sub.add_parser("extract")
    p_ex.add_argument("--cmd", required=True)
    p_ex.add_argument("--regex", required=True)
    p_ex.add_argument("--label", required=True)
    p_ex.add_argument("--sumber", default=None)
    p_ex.add_argument("--tree", default=".")
    p_ex.add_argument("--claims", default=None)
    p_db = sub.add_parser("double")
    p_db.add_argument("--label", required=True)
    p_db.add_argument("--nilai1", required=True)
    p_db.add_argument("--nilai2", required=True)
    p_db.add_argument("--sumber", required=True)
    p_db.add_argument("--claims", default=None)
    p_ck = sub.add_parser("check")
    p_ck.add_argument("--id", required=True)
    p_ck.add_argument("--tree", default=".")
    p_ck.add_argument("--claims", default=None)
    p_rb = sub.add_parser("rebut")
    p_rb.add_argument("--id", required=True)
    p_rb.add_argument("--dinilai-sha", required=True)
    p_rb.add_argument("--claims", default=None)
    p_ls = sub.add_parser("list")
    p_ls.add_argument("--claims", default=None)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    claims = getattr(args, "claims", None) or str(DEFAULT_CLAIMS)
    if args.perintah == "extract":
        entri = cmd_extract(args.cmd, args.regex, args.label,
                            sumber=args.sumber, tree=args.tree,
                            claims_path=claims)
        print(f"{entri['klaim_id']}: {entri['pernyataan']}")
        return 0
    if args.perintah == "double":
        entri, cocok = cmd_double(args.label, args.nilai1, args.nilai2,
                                  args.sumber, claims_path=claims)
        print(f"{entri['klaim_id']}: {entri['pernyataan']} "
              f"[{entri['status']}]")
        if not cocok:
            print("ENTRI GANDA TIDAK COCOK — klaim tidak boleh dipakai.",
                  file=sys.stderr)
            return 1
        return 0
    if args.perintah == "check":
        status, detail = cmd_check(args.id, tree=args.tree,
                                   claims_path=claims)
        print(f"{args.id}: {status} — {detail}")
        return 0 if status == STATUS_COCOK else 1
    if args.perintah == "rebut":
        status, detail = cmd_rebut(args.id, args.dinilai_sha,
                                   claims_path=claims)
        print(f"{args.id}: {status} — {detail}")
        return 0 if status == STATUS_COCOK else 2
    if args.perintah == "list":
        for c in _baca_claims(claims):
            print(f"{c['klaim_id']}: {c.get('pernyataan')} "
                  f"[{c.get('status')}]")
        return 0
    ap.error("butuh sub-perintah (atau --self-test)")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
