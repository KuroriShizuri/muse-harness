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
   peringatan advisory, akar repo tidak punya pyproject atau setup
   yang bisa membungkus arsip, dan arsip tidak punya entry point.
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
                          capture_output=True, text=True)


# 1. Regresi fail-open markdown, respons yang sama ke tiga jalur.
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "verdict.md"
    f.write_text(RESPONS)
    r = subprocess.run(
        [sys.executable,
         str(AKAR / "arsip/muse-harness-advisory/scripts/parse_verdict.py"),
         str(f), "--no-log"], capture_output=True, text=True)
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
pohon = ast.parse((AKAR / "judge.py").read_text())
impor = {n.names[0].name.split(".")[0] for n in ast.walk(pohon)
         if isinstance(n, ast.Import)} | {
        n.module.split(".")[0] for n in ast.walk(pohon)
        if isinstance(n, ast.ImportFrom) and n.module}
cek("judge.py hanya pustaka standar",
    impor <= sys.stdlib_module_names, ", ".join(sorted(impor)))
aktif = [AKAR / "judge.py"] + [p for d in ("tests", "contoh", ".github")
                               for p in (AKAR / d).rglob("*") if p.is_file()]
kotor = [str(p.relative_to(AKAR)) for p in aktif
         if "arsip" in p.read_text(errors="replace")]
cek("jalur aktif tidak menyebut arsip", not kotor, ", ".join(kotor))

# 3. Label dan packaging.
for rel in ("arsip/README.md", "arsip/muse-harness-advisory/README.md"):
    baris = (AKAR / rel).read_text().splitlines()[0]
    cek(f"peringatan di baris pertama {rel}",
        all(k in baris for k in ("ADVISORY", "TIDAK DIPELIHARA",
                                 "JANGAN DIPAKAI SEBAGAI GATE", "fail-open")))
cek("akar repo tanpa packaging yang bisa membungkus arsip",
    not any((AKAR / n).exists()
            for n in ("pyproject.toml", "setup.py", "setup.cfg")))
py = "\n".join(b for b in (AKAR / "arsip/muse-harness-advisory/pyproject.toml")
               .read_text().splitlines() if not b.lstrip().startswith("#"))
cek("arsip tanpa entry point atau build system",
    "[project.scripts]" not in py and "[build-system]" not in py)

# 4. Riwayat dan tag.
for tag, sha in (("legacy-final", "97a7cad"), ("triage-final", "80d9607")):
    r = git("rev-parse", f"{tag}^{{commit}}")
    cek(f"tag {tag} menunjuk {sha}",
        r.returncode == 0 and r.stdout.strip().startswith(sha))
    cek(f"{tag} leluhur HEAD",
        git("merge-base", "--is-ancestor", tag, "HEAD").returncode == 0)
riwayat = git("log", "--follow", "--format=%h", "119221b", "--",
              "arsip/muse-harness-advisory/README.md").stdout.split()
cek("git log --follow mencapai riwayat lama",
    "97a7cad" in riwayat and len(riwayat) > 3, f"{len(riwayat)} commit")

print()
if gagal:
    print(f"{len(gagal)} pemeriksaan gagal: {', '.join(gagal)}")
    sys.exit(1)
print("Semua pemeriksaan gabungan lulus.")
