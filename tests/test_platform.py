#!/usr/bin/env python3
"""Regresi lintas platform dari CI Windows pertama (20 Desember 2026).

Kegagalan aslinya 45 fail dan 4 error, hampir semuanya satu akar:
Python di Windows mewarisi cp1252, jadi prompt dan peringatan yang
memuat penanda ⟨0xNN⟩ jatuh dengan UnicodeEncodeError, sementara
berkas yang ditulis tanpa encoding tersimpan sebagai cp1252 dan
ditolak alat sebagai bukan UTF-8. Tes di sini memaksa locale sempit
itu lewat PYTHONIOENCODING, jadi regresinya tertangkap di Linux juga,
bukan hanya saat runner Windows kebetulan jalan.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import judge  # noqa: E402

JUDGE = Path(__file__).resolve().parent.parent / "judge.py"
ENV = {**os.environ, "GIT_AUTHOR_NAME": "Uji", "GIT_AUTHOR_EMAIL": "uji@contoh",
       "GIT_COMMITTER_NAME": "Uji", "GIT_COMMITTER_EMAIL": "uji@contoh",
       "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}


def git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True,
                          capture_output=True, text=True, encoding="utf-8",
                          env=ENV).stdout.strip()


class TesPlatform(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        (self.repo / "a.py").write_bytes(b"x = 1\n")
        git(self.repo, "add", "-A"); git(self.repo, "commit", "-qm", "awal")
        self.base = git(self.repo, "rev-parse", "HEAD")
        # Byte bukan UTF-8 sah: buktinya memuat penanda ⟨0xe9⟩.
        (self.repo / "a.py").write_bytes(b"x = 'caf\xe9'\n")
        git(self.repo, "add", "-A"); git(self.repo, "commit", "-qm", "non utf8")
        self.head = git(self.repo, "rev-parse", "HEAD")

    def tearDown(self):
        self.tmp.cleanup()

    def cli_sempit(self, *a):
        """Jalankan CLI dengan stdout cp1252; kembalikan byte mentahnya."""
        return subprocess.run(
            [sys.executable, str(JUDGE), *a], capture_output=True,
            env={**ENV, "PYTHONIOENCODING": "cp1252"}, cwd=self.tmp.name)

    def test_prompt_tidak_jatuh_di_locale_cp1252(self):
        r = self.cli_sempit("paket", "--triase", "--repo", str(self.repo),
                            "--base", self.base, "--head", self.head)
        self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace"))
        self.assertIn("⟨0xe9⟩", r.stdout.decode("utf-8"))

    def test_peringatan_terminal_tidak_jatuh_di_locale_cp1252(self):
        t = Path(self.tmp.name) / "t.txt"; n = Path(self.tmp.name) / "n.txt"
        t.write_text(f"Rentang: {self.base}..{self.head}\nTidak ada temuan.\n",
                     encoding="utf-8", newline="\n")
        n.write_text("Diperiksa.\n", encoding="utf-8", newline="\n")
        r = self.cli_sempit("triase", "--repo", str(self.repo), "--base", self.base,
                            "--head", self.head, "--temuan", str(t),
                            "--narasi", str(n), "--hakim", "Hakim Uji")
        self.assertEqual(r.returncode, 6, r.stderr.decode("utf-8", "replace"))
        self.assertIn("⟨0xNN⟩", r.stdout.decode("utf-8"))

    def test_berkas_keluaran_lf_dan_utf8(self):
        keluar = Path(self.tmp.name) / "prompt.txt"
        r = self.cli_sempit("paket", "--triase", "--repo", str(self.repo),
                            "--base", self.base, "--head", self.head,
                            "--tulis", str(keluar))
        self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace"))
        mentah = keluar.read_bytes()
        self.assertNotIn(b"\r\n", mentah)
        mentah.decode("utf-8")

    def test_pohon_kosong_tanpa_dev_null(self):
        self.assertEqual(judge.pohon_kosong(self.repo),
                         "4b825dc642cb6eb9a060e54bf8d69288fbee4904")

    def test_pipa_putus_tidak_mengubah_kode_keluar(self):
        # EGM Helium: BrokenPipeError yang membungkus seluruh main()
        # mengubah pemblokir jadi nol begitu pembacanya berhenti.
        # Narasinya dibuat jauh lebih besar dari buffer pipa supaya
        # penulisnya benar-benar menabrak pipa yang sudah ditutup.
        t = Path(self.tmp.name) / "t.txt"; n = Path(self.tmp.name) / "n.txt"
        t.write_text(f"Rentang: {self.base}..{self.head}\nTidak ada temuan.\n",
                     encoding="utf-8", newline="\n")
        n.write_text("Peringatan yang menunggu dibaca.\n" * 20000,
                     encoding="utf-8", newline="\n")
        p = subprocess.Popen(
            [sys.executable, str(JUDGE), "triase", "--repo", str(self.repo),
             "--base", self.base, "--head", self.head, "--temuan", str(t),
             "--narasi", str(n), "--hakim", "Hakim Uji"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=ENV,
            cwd=self.tmp.name)
        p.stdout.close()
        galat = p.stderr.read().decode("utf-8", "replace"); p.stderr.close()
        self.assertEqual(p.wait(), 6, galat)
        self.assertNotIn("Traceback", galat)

    def test_versi_satu_sumber(self):
        r = subprocess.run([sys.executable, str(JUDGE), "--version"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.stdout.strip(), f"judge-ramping {judge.__version__}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
