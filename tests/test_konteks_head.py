#!/usr/bin/env python3
"""Konteks berkas head di paket cek: spesifikasi utuh, blok buta tetap buta.

Pengukuran cek-loop ronde 1 menunjukkan cacat paketnya secara konkret:
docstring yang tidak berubah hanya sampai ke hakim sebatas tiga baris
konteks hunk, dan potongannya bisa memotong kalimat di tengah sampai
artinya terbalik. Paket cek kini membawa isi penuh berkas yang
berubah. Tes di sini menjaga tiga sisinya sekaligus: spesifikasi yang
jauh dari hunk benar-benar sampai, isi yang ditahan di diff tidak
bocor lewat konteks, dan konteks tidak menjadi jalan kutipan baru,
karena temuan tetap wajib menyentuh baris yang berubah.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import judge  # noqa: E402

ENV = {**os.environ, "GIT_AUTHOR_NAME": "Uji", "GIT_AUTHOR_EMAIL": "u@c",
       "GIT_COMMITTER_NAME": "Uji", "GIT_COMMITTER_EMAIL": "u@c",
       "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}


def git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True,
                          capture_output=True, text=True, env=ENV).stdout.strip()


class Dasar(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"; self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        # Klausa kuncinya jauh di atas badannya, jadi konteks hunk tiga
        # baris tidak akan pernah membawanya.
        (self.repo / "kode.py").write_text(
            'def rata(daftar):\n'
            '    """Rata-rata daftar, dibagi banyaknya data,\n'
            '    bukan banyaknya data dikurangi satu.\n'
            '\n'
            '    Domain: daftar tak kosong.\n'
            '    """\n'
            '    total = 0\n'
            '    for x in daftar:\n'
            '        total += x\n'
            '    n = len(daftar)\n'
            '    return 0\n')
        self.base = self.commit("stub")

    def tearDown(self):
        self.tmp.cleanup()

    def commit(self, pesan):
        git(self.repo, "add", "-A"); git(self.repo, "commit", "-qm", pesan)
        return git(self.repo, "rev-parse", "HEAD")

    def paket(self, head):
        bukti = judge.buat_bukti(self.repo, self.base, head, None)
        konteks = judge._konteks_head(self.repo, self.base, head)
        return (judge.buat_prompt_cek(self.base, head, "pesan", bukti,
                                       konteks), bukti, konteks)

    def ganti_badan(self):
        p = self.repo / "kode.py"
        p.write_text(p.read_text().replace("return 0", "return total / n"))
        return self.commit("implementasikan rata")


class TesIsiPenuh(Dasar):
    def test_docstring_jauh_dari_hunk_sampai_utuh(self):
        head = self.ganti_badan()
        p, bukti, konteks = self.paket(head)
        klausa = "bukan banyaknya data dikurangi satu."
        self.assertNotIn(klausa, "\n".join(b["isi"] for b in bukti))
        self.assertIn(klausa, p)
        self.assertIn("KONTEKS BERKAS HEAD", p)
        self.assertLess(p.index("KONTEKS BERKAS HEAD"), p.index("## BUKTI"))
        self.assertIn('|     """Rata-rata daftar', p)

    def test_prompt_mewajibkan_pemeriksaan_per_klausa(self):
        p, _, _ = self.paket(self.ganti_badan())
        for wajib in ("PEMERIKSAAN SPESIFIKASI SEBELUM NIHIL",
                      "klausanya satu per satu",
                      "tiap bentuk masukan",
                      "Daftar nihil hanya sah bila tiap klausa"):
            self.assertIn(wajib, p)

    def test_kutipan_hanya_di_konteks_tetap_ditolak(self):
        head = self.ganti_badan()
        _, bukti, _ = self.paket(head)
        temuan = (f"Rentang: {self.base}..{head}\n"
                  'T1 — [K-CODE-01] [EV-01] Pemblokir kutipan: '
                  '"    bukan banyaknya data dikurangi satu."\n')
        hasil = judge._urai_hakim_cek(temuan, "T1: pembaginya salah.\n",
                                      self.base, head, bukti)
        self.assertEqual([t["tingkat"] for t in hasil["temuan"]],
                         ["DITOLAK"])

    def test_berkas_baru_dan_tes_ikut_utuh(self):
        (self.repo / "baru.py").write_text("X = 1\n" * 1 + "Y = 2\n")
        head = self.commit("tambah baru")
        _, _, konteks = self.paket(head)
        x = next(x for x in konteks["berkas"] if x["path"] == "baru.py")
        self.assertEqual(x["isi"], "X = 1\nY = 2\n")


class TesYangDitahan(Dasar):
    def test_biner_non_utf8_dan_lfs_tidak_bocor(self):
        (self.repo / "a.bin").write_bytes(b"RAHASIA-BINER\x00\x01")
        (self.repo / "b.txt").write_bytes(b"RAHASIA-UTF8 \xff\xfe\n")
        (self.repo / "c.dat").write_text(
            "version https://git-lfs.github.com/spec/v1\n"
            "oid sha256:" + "a" * 64 + "\nsize 123\n")
        head = self.commit("tambah berkas")
        p, bukti, konteks = self.paket(head)
        for x in konteks["berkas"]:
            self.assertIsNone(x["isi"], x)
        self.assertNotIn("RAHASIA-BINER", p.split("## BUKTI")[0]
                         .split("KONTEKS BERKAS HEAD")[1])
        buta = judge._blok_buta(bukti, konteks)
        self.assertTrue(buta["biner"] and buta["non_utf8"]
                        and buta["pointer_lfs"])
        self.assertFalse(buta["konteks_terlalu_besar"])

    def test_hapus_rename_murni_dan_symlink_bukan_kebutaan(self):
        (self.repo / "lama.txt").write_text("isi tetap\n")
        (self.repo / "buang.txt").write_text("pergi\n")
        self.base = self.commit("siapkan")
        git(self.repo, "mv", "lama.txt", "baru.txt")
        (self.repo / "buang.txt").unlink()
        os.symlink("kode.py", self.repo / "tautan")
        head = self.commit("pindah hapus tautan")
        _, bukti, konteks = self.paket(head)
        sebab = {x["path"]: x["sebab"] for x in konteks["berkas"]}
        self.assertIn("tidak berubah", sebab["baru.txt"])
        self.assertIn("dihapus", sebab["buang.txt"])
        self.assertIn("symlink", sebab["tautan"])
        self.assertFalse(judge._blok_buta(bukti, konteks)
                         ["konteks_terlalu_besar"])

    def test_total_melewati_batas_ditahan_seluruhnya_dan_menahan_nol(self):
        (self.repo / "x.py").write_text("# " + "x" * 80 + "\n")
        (self.repo / "y.py").write_text("# " + "y" * 80 + "\n")
        head = self.commit("dua berkas")
        with mock.patch.object(judge, "BATAS_KONTEKS_HEAD", 100):
            konteks = judge._konteks_head(self.repo, self.base, head)
            bukti = judge.buat_bukti(self.repo, self.base, head, None)
            buta = judge._blok_buta(bukti, konteks)
            hakim = {"hakim": "uji", "status_baca": "OK", "temuan": [],
                     "galat": [], "narasi_ditahan": False,
                     "narasi_tak_terklasifikasi": []}
            gabung = judge._gabung_cek(hakim, {"status": "LULUS_KEDUANYA"},
                                       buta, {})
        self.assertTrue(konteks["terlalu_besar"])
        self.assertTrue(all(x["isi"] is None for x in konteks["berkas"]))
        self.assertEqual(gabung["kode_keluar"], 10)

    def test_satu_berkas_raksasa_tidak_dibaca_dan_menahan(self):
        (self.repo / "besar.py").write_text("# " + "z" * 500 + "\n")
        (self.repo / "kecil.py").write_text("A = 1\n")
        head = self.commit("besar kecil")
        asli, blob_dibaca = judge.git, []
        def mata(repo, *a, **k):
            if a[:2] == ("cat-file", "blob"):
                blob_dibaca.append(a[2])
            return asli(repo, *a, **k)
        with mock.patch.object(judge, "BATAS_KONTEKS_HEAD", 100), \
                mock.patch.object(judge, "git", mata):
            konteks = judge._konteks_head(self.repo, self.base, head)
        # Hanya blob kecil.py yang dibaca; ukuran besar.py sudah cukup
        # untuk menolaknya sebelum isinya dimuat.
        self.assertEqual(len(blob_dibaca), 1)
        per = {x["path"]: x for x in konteks["berkas"]}
        self.assertTrue(konteks["terlalu_besar"])
        self.assertIsNone(per["besar.py"]["isi"])
        self.assertIn("bukan dipotong", per["besar.py"]["sebab"])
        self.assertEqual(per["kecil.py"]["isi"], "A = 1\n")


if __name__ == "__main__":
    unittest.main()
