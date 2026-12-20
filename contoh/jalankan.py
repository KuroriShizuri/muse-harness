#!/usr/bin/env python3
"""Contoh ujung-ke-ujung dari clone bersih: python3 contoh/jalankan.py

Skrip ini membuat repo demo sungguhan di direktori sementara, menjalankan
mode paket, lalu memainkan peran hakim dengan verdict yang sudah ditulis
(SHA rentangnya diisi dari repo demo, karena SHA bergantung waktu commit),
dan menjalankan mode nilai dua kali: sekali apa adanya, sekali dengan
override. Dalam pemakaian nyata, prompt-nya ditempel ke LLM hakim dan
dua berkas keluarannya yang dinilai.
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

JUDGE = Path(__file__).resolve().parent.parent / "judge.py"
# CI menjalankannya lagi lewat perintah terpasang, karena --version
# saja tidak membuktikan entry point-nya benar-benar bekerja.
PERINTAH = [os.environ["JUDGE_CMD"]] if os.environ.get("JUDGE_CMD") else [sys.executable, str(JUDGE)]
ENV = {**os.environ, "GIT_AUTHOR_NAME": "Demo", "GIT_AUTHOR_EMAIL": "demo@contoh",
       "GIT_COMMITTER_NAME": "Demo", "GIT_COMMITTER_EMAIL": "demo@contoh"}


def jalankan(*a, **kw):
    r = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", env=ENV, **kw)
    print("$", " ".join(str(x) for x in a[1:]) if a[0] == sys.executable else " ".join(a))
    if r.stdout:
        print(r.stdout.rstrip())
    if r.stderr:
        print(r.stderr.rstrip(), file=sys.stderr)
    return r


def git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True,
                          capture_output=True, text=True, encoding="utf-8", env=ENV).stdout.strip()


def main():
    for aliran in (sys.stdout, sys.stderr):
        try:
            aliran.reconfigure(encoding="utf-8", newline="\n")
        except (AttributeError, ValueError, OSError):
            pass
    akar = Path(tempfile.mkdtemp(prefix="judge-demo-"))
    repo = akar / "toko"; repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    (repo / "harga.py").write_text(
        "def rata_harga(barang):\n"
        "    if not barang:\n        return 0\n"
        "    return sum(b['harga'] for b in barang) / len(barang)\n", encoding="utf-8", newline="\n")
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "rata_harga dengan cek kosong")
    base = git(repo, "rev-parse", "HEAD")
    (repo / "harga.py").write_text(
        "def rata_harga(barang):\n"
        "    total = sum(b['harga'] for b in barang)\n"
        "    return total / len(barang)\n", encoding="utf-8", newline="\n")
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "rapikan rata_harga")
    head = git(repo, "rev-parse", "HEAD")

    r = jalankan(*PERINTAH, "paket", "--repo", str(repo),
                 "--base", base, "--head", head, "--tulis", str(akar / "prompt.txt"))
    assert r.returncode == 0
    print("\n(prompt hakim ada di", akar / "prompt.txt",
          "— dalam pemakaian nyata, tempel isinya ke LLM hakim)\n")

    (akar / "verdict.txt").write_text(
        "Putusan: TIDAK VALID.\n"
        f"Rentang: {base}..{head}\n"
        'T1 — [K-CODE-01] [EV-01] Pemblokir kutipan: "+    return total / len(barang)"\n', encoding="utf-8", newline="\n")
    (akar / "narasi.txt").write_text(
        "T1: cek keranjang kosong dihapus. rata_harga([]) sekarang melempar "
        "ZeroDivisionError, padahal sebelumnya mengembalikan 0.\n", encoding="utf-8", newline="\n")

    dasar = [*PERINTAH, "nilai", "--repo", str(repo),
             "--base", base, "--head", head, "--verdict", str(akar / "verdict.txt"),
             "--narasi", str(akar / "narasi.txt"), "--hakim", "hakim-demo 1.0",
             "--log", str(akar / "judge-runs.jsonl")]
    r = jalankan(*dasar)
    assert r.returncode == 1, "pemblokir harus keluar dengan kode 1"
    r = jalankan(*dasar, "--override", "demo: pemanggilnya sudah menjamin tidak kosong")
    assert r.returncode == 0
    print("\nlog:", (akar / "judge-runs.jsonl").read_text(encoding="utf-8").count("\n"), "baris di",
          akar / "judge-runs.jsonl")

    # Mode triase, yang sebenarnya alat utamanya: hakim menyerahkan
    # daftar temuan tanpa putusan merge, dan alat memeriksa kutipannya.
    # Temuan kedua sengaja mengutip baris yang tidak ada di diff.
    r = jalankan(*PERINTAH, "paket", "--triase",
                 "--repo", str(repo), "--base", base, "--head", head,
                 "--tulis", str(akar / "prompt-triase.txt"))
    assert r.returncode == 0
    (akar / "temuan.txt").write_text(
        f"Rentang: {base}..{head}\n"
        'T1 — [K-CODE-01] [EV-01] Pemblokir kutipan: "+    return total / len(barang)"\n'
        'T2 — [K-SEC-01] [EV-01] Pemblokir kutipan: "+    kirim_semua_data()"\n',
        encoding="utf-8", newline="\n")
    (akar / "narasi-triase.txt").write_text(
        "T1: cek keranjang kosong dihapus, rata_harga([]) sekarang melempar.\n"
        "T2: ada pengiriman data yang tidak saya lihat buktinya.\n",
        encoding="utf-8", newline="\n")
    r = jalankan(*PERINTAH, "triase", "--repo", str(repo),
                 "--base", base, "--head", head,
                 "--temuan", str(akar / "temuan.txt"),
                 "--narasi", str(akar / "narasi-triase.txt"),
                 "--hakim", "hakim-demo 1.0",
                 "--json", str(akar / "triase.json"))
    assert r.returncode == 1, "pemblokir terverifikasi harus keluar dengan kode 1"
    assert "kirim_semua_data" not in r.stdout, "kutipan karangan tidak boleh sampai"
    assert "kirim_semua_data" not in (akar / "triase.json").read_text(encoding="utf-8")
    assert "T2 [K-SEC-01] Pemblokir: kutipan tidak ada verbatim" in r.stdout
    print("\ncontoh selesai: TIDAK VALID tertangkap, override tercatat, "
          "triase menolak kutipan karangannya.")


if __name__ == "__main__":
    main()
