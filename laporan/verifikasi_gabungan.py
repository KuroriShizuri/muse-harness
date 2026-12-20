#!/usr/bin/env python3
"""Verifikasi repo gabungan dari clone segar.

    python3 laporan/verifikasi_gabungan.py

Skrip ini sengaja TIDAK masuk CI atau suite tes: arsip keluar dari CI,
dan inilah satu-satunya tempat yang menjalankan kode arsip, justru
untuk membuktikan label advisory-nya benar. Pemeriksaannya:

1. Regresi fail-open markdown. Respons hakim yang sama — pemblokir
   dalam bullet markdown tebal, plus kata VALID — kembali VALID tanpa
   satu peringatan dari parser arsip, sedangkan triase alat aktif
   membacanya sebagai pemblokir TERVERIFIKASI dan mode nilainya
   UNCLEAR.
2. Isolasi. `judge.py` hanya meng-import pustaka standar, dan tidak
   ada berkas di jalur aktif (judge.py, tests/, contoh/, .github/)
   yang menyebut arsip.
3. Label dan packaging. Baris pertama kedua README arsip adalah
   peringatan advisory, packaging akar hanya membungkus judge tanpa
   penemuan otomatis, dan arsip tidak punya entry point.
4. Riwayat. Tag `legacy-final` dan `triage-final` ada, keduanya
   leluhur HEAD, dan `git log --follow` pada README arsip mencapai
   commit lama.
"""

import ast
import json
import subprocess
import sys
import tempfile
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))
import judge  # noqa: E402

B, H = "a" * 40, "b" * 40
EV = [{"id": "EV-01", "jenis": "diff", "isi":
       "diff --git a/x.py b/x.py\n@@ -1,2 +1,2 @@\n"
       " def bagi(total, count):\n+    return total / count"}]
RESPONS = (f"## Temuan\n\n- **Rentang: {B}..{H}**\n"
           '- **T1 — [K-CODE-01] [EV-01] Pemblokir:** kutipan: "+    return total / count"\n\n'
           "Putusan: VALID\n")
gagal = []


def cek(nama, ok, rincian=""):
    print(("LULUS " if ok else "GAGAL ") + nama + (f" — {rincian}" if rincian else ""))
    if not ok:
        gagal.append(nama)


def git(*a):
    return subprocess.run(["git", "-C", str(AKAR), *a],
                          capture_output=True, text=True, encoding="utf-8")


# 1. Regresi fail-open markdown, respons yang sama ke tiga jalur.
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "verdict.md"
    f.write_text(RESPONS, encoding="utf-8", newline="\n")
    r = subprocess.run(
        [sys.executable,
         str(AKAR / "arsip/muse-harness-advisory/scripts/parse_verdict.py"),
         str(f), "--no-log"], capture_output=True, text=True, encoding="utf-8")
    lama = json.loads(r.stdout)
cek("parser arsip masih fail-open (label advisory benar)",
    lama["verdict"] == "VALID" and lama["findings"] == []
    and lama["warnings"] == [] and r.returncode == 0,
    f"verdict={lama['verdict']} findings={len(lama['findings'])} "
    f"warnings={len(lama['warnings'])}")
t = judge.urai_triase(RESPONS, "T1: pembagian dengan nol\n", B, H, EV)
cek("triase aktif membaca pemblokir markdown yang sama",
    t["hasil_mekanis"] == "ADA-TEMUAN-TERVERIFIKASI"
    and t["temuan"][0]["tingkat"] == "TERVERIFIKASI",
    t["hasil_mekanis"])
cek("mode nilai aktif tidak meloloskannya senyap",
    judge.urai_verdict(RESPONS, "T1: pembagian dengan nol\n", B, H, EV)[0]
    == "UNCLEAR")

# 2. Isolasi jalur aktif.
pohon = ast.parse((AKAR / "judge.py").read_text(encoding="utf-8"))
impor = {a.name.split(".")[0] for n in ast.walk(pohon)
         if isinstance(n, ast.Import) for a in n.names} | {
        n.module.split(".")[0] for n in ast.walk(pohon)
        if isinstance(n, ast.ImportFrom) and n.module}
cek("judge.py hanya pustaka standar",
    impor <= sys.stdlib_module_names, ", ".join(sorted(impor)))
# Seluruh pohon di luar arsip dipindai, bukan daftar direktori: Makefile
# atau skrip baru di laporan/ tidak boleh jadi pintu belakang. Tiga
# berkas boleh menyebut arsip karena memang tugasnya menjelaskan atau
# membuktikannya.
# Dokumen yang memang bertugas menjelaskan batasnya ikut dikecualikan,
# begitu juga pyproject yang komentarnya menyebut kenapa penemuan
# otomatis dimatikan. Kode, tes, dan CI tetap tidak boleh menyebutnya.
BOLEH = {"README.md", "AGENTS.md", "laporan/verifikasi_gabungan.py",
         "pyproject.toml", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md"}
LARANG = ("arsip", "parse_verdict", "ci_local", "run_judge",
          "judge-harness-rs", "a*/", "muse-harness-advisory")
aktif = [p for p in AKAR.rglob("*") if p.is_file()
         and ".git" not in p.parts and "__pycache__" not in p.parts
         and p.relative_to(AKAR).parts[0] not in ("build", "dist", "htmlcov")
         and not p.relative_to(AKAR).parts[0].endswith(".egg-info") and p.relative_to(AKAR).parts[0] != "arsip"
         and str(p.relative_to(AKAR)) not in BOLEH]
kotor = [str(p.relative_to(AKAR)) for p in aktif
         if any(k in p.read_text(encoding="utf-8", errors="replace").lower() for k in LARANG)]
cek("jalur aktif tidak menyebut arsip", not kotor, ", ".join(kotor))

# 3. Label dan packaging.
for rel in ("arsip/README.md", "arsip/muse-harness-advisory/README.md"):
    baris = (AKAR / rel).read_text(encoding="utf-8").splitlines()[0]
    cek(f"peringatan di baris pertama {rel}",
        baris.startswith("**ADVISORY") and "<!--" not in baris
        and all(k in baris for k in ("TIDAK DIPELIHARA",
                                 "JANGAN DIPAKAI SEBAGAI GATE", "fail-open")))
# Packaging akar ada sejak 1.2.0, jadi ceknya bukan lagi "tidak ada
# packaging" melainkan yang lebih kuat: satu modul disebut eksplisit,
# penemuan otomatis mati, dan entry point-nya hanya alat aktif.
akar_py = (AKAR / "pyproject.toml").read_text(encoding="utf-8")
tanpa_komentar = "\n".join(b for b in akar_py.splitlines()
                          if not b.lstrip().startswith("#"))
seksi = [b.strip() for b in tanpa_komentar.splitlines()
         if b.strip().startswith("[")]
baris_isi = [b.strip() for b in tanpa_komentar.splitlines() if b.strip()]
cek("packaging akar hanya membungkus judge, tanpa penemuan otomatis",
    seksi == ["[build-system]", "[project]", "[project.optional-dependencies]",
              "[project.urls]", "[project.scripts]", "[tool.setuptools]",
              "[tool.setuptools.dynamic]", "[tool.ruff]", "[tool.ruff.lint]",
              "[tool.mypy]", "[tool.coverage.run]", "[tool.coverage.report]"]
    and 'py-modules = ["judge"]' in baris_isi
    and 'muse-harness = "judge:jalankan"' in baris_isi
    and sum(b.startswith("muse-harness =") for b in baris_isi) == 1
    and not any(k in tanpa_komentar for k in
                ("packages", "data-files", "gui-scripts", "entry-points",
                 "package-dir", "include-package-data", "arsip"))
    and not any((AKAR / n).exists()
                for n in ("setup.py", "setup.cfg", "MANIFEST.in")))
py = "\n".join(b for b in (AKAR / "arsip/muse-harness-advisory/pyproject.toml")
               .read_text(encoding="utf-8").splitlines() if not b.lstrip().startswith("#"))
cargo = "\n".join(b for b in (AKAR / "arsip/muse-harness-advisory/tools/"
                     "judge-harness-rs/Cargo.toml").read_text(encoding="utf-8").splitlines()
                  if not b.lstrip().startswith("#"))
cek("arsip tanpa entry point Python maupun Rust",
    "[project.scripts]" not in py and "[build-system]" not in py
    and "[[bin]]" not in cargo and "autobins = false" in cargo
    and "publish = false" in cargo)
cek("skill arsip tidak terdeteksi sebagai skill aktif",
    not (AKAR / "arsip/muse-harness-advisory/SKILL.md").exists()
    and all((AKAR / "arsip/muse-harness-advisory" / n)
            .read_text(encoding="utf-8").startswith("**ADVISORY")
            for n in ("SKILL-ARSIP.md", "SKILL-ARSIP.id.md")))

# 4. Riwayat dan tag.
for tag, sha in (("legacy-final", "97a7cad"), ("triage-final", "80d9607")):
    r = git("rev-parse", f"{tag}^{{commit}}")
    cek(f"tag {tag} menunjuk {sha}",
        r.returncode == 0 and r.stdout.strip().startswith(sha))
    cek(f"{tag} leluhur HEAD",
        git("merge-base", "--is-ancestor", tag, "HEAD").returncode == 0)
riwayat = git("log", "--follow", "--format=%h", "119221b", "--",
              "arsip/muse-harness-advisory/README.md").stdout.split()
# --follow dari HEAD salah mendeteksi README arsip sebagai kelanjutan
# README triase, karena merge mempertemukan dua README yang mirip.
# Garis yang benar dibuktikan bertahap: pemindahannya leluhur HEAD,
# berkasnya masih ada sekarang, dan --follow dari pemindahan itu
# mencapai riwayat lama.
cek("pemindahan arsip leluhur HEAD dan berkasnya masih ada",
    git("merge-base", "--is-ancestor", "119221b", "HEAD").returncode == 0
    and (AKAR / "arsip/muse-harness-advisory/README.md").exists())
cek("git log --follow dari pemindahan mencapai riwayat lama",
    "97a7cad" in riwayat and len(riwayat) > 3, f"{len(riwayat)} commit")

print()
if gagal:
    print(f"{len(gagal)} pemeriksaan gagal: {', '.join(gagal)}")
    sys.exit(1)
print("Semua pemeriksaan gabungan lulus.")
