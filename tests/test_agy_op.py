#!/usr/bin/env python3
"""Tes regresi untuk 9 temuan audit adversarial (neon + helium) dan 2
perbaikan visibilitas (pointer Git LFS & non-UTF-8 di terminal).

Setiap temuan diuji bersama pasangan kasus sahnya agar perbaikan level
kelas tidak merusak perilaku kontrak yang sudah terbukti.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import judge  # noqa: E402

JUDGE = Path(__file__).resolve().parent.parent / "judge.py"
ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "Uji",
    "GIT_AUTHOR_EMAIL": "uji@contoh",
    "GIT_COMMITTER_NAME": "Uji",
    "GIT_COMMITTER_EMAIL": "uji@contoh",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_SYSTEM": os.devnull,
}
B, H = "a" * 40, "b" * 40
RENTANG = f"Rentang: {B}..{H}\n"


def git(repo, *a):
    return subprocess.run(
        ["git", "-C", str(repo), *a],
        check=True, capture_output=True, text=True, encoding="utf-8", env=ENV,
    ).stdout.strip()


def cli(cwd, *a, env=None):
    return subprocess.run(
        [sys.executable, str(JUDGE), *a],
        capture_output=True, text=True, encoding="utf-8",
        env={**ENV, **(env or {})}, cwd=cwd,
    )


def pasang_blob(repo, mode, isi, nama):
    """Pasang entri index lewat plumbing git, tanpa pohon kerja.

    Mode eksekusi dan symlink tidak bisa dibuat andal dari pohon
    kerja Windows (core.fileMode mati, symlink butuh hak khusus),
    padahal objek git-nya sama persis di semua platform. Tes yang
    melewati plumbing karena itu menguji alatnya, bukan sistem
    berkas runner-nya.
    """
    sha = subprocess.run(["git", "-C", str(repo), "hash-object", "-w", "--stdin"],
                         input=isi.encode("utf-8"), check=True,
                         capture_output=True, env=ENV).stdout.decode().strip()
    git(repo, "update-index", "--add", "--cacheinfo", f"{mode},{sha},{nama}")


def init_repo(path):
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q", "-b", "main")
    return path


class TesMenyentuhPerubahan(unittest.TestCase):
    """Temuan neon #1, #2, #3 beserta pasangan kasus sahnya."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_blok_tanpa_hunk_biner_mode_kosong_rename_terverifikasi(self):
        repo = init_repo(self.root / "repo1")
        (repo / "config.ini").write_text("mode=prod\n", encoding="utf-8", newline="\n")
        (repo / "lama.txt").write_text("tetap sama\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "awal")
        base = git(repo, "rev-parse", "HEAD")

        (repo / "payload.bin").write_bytes(b"\x00\x01\x02\x03biner")
        (repo / "kosong.txt").write_bytes(b"")
        git(repo, "mv", "lama.txt", "baru.txt")
        git(repo, "add", "-A")
        git(repo, "update-index", "--chmod=+x", "config.ini")
        git(repo, "commit", "-qm", "empat blok tanpa hunk")
        head = git(repo, "rev-parse", "HEAD")

        bukti = judge.buat_bukti(repo, base, head, None)
        ev_bin = next(b["id"] for b in bukti if judge.TANDA_BINER in b["isi"])
        ev_mode = next(b["id"] for b in bukti if "new mode 100755" in b["isi"])
        ev_kosong = next(b["id"] for b in bukti if "kosong.txt" in b["isi"])
        ev_rename = next(b["id"] for b in bukti if "rename to baru.txt" in b["isi"])

        temuan = (
            f"Rentang: {base}..{head}\n"
            f'T1 — [K-TRACE-01] [{ev_bin}] Pemblokir kutipan: "catatan-alat: isi biner ditahan (Binary files differ)"\n'
            f'T2 — [K-SEC-01] [{ev_mode}] Pemblokir kutipan: "new mode 100755"\n'
            f'T3 — [K-SCOPE-01] [{ev_kosong}] Minor kutipan: "new file mode 100644"\n'
            f'T4 — [K-SCOPE-01] [{ev_rename}] Minor kutipan: "rename to baru.txt"\n'
        )
        narasi = "T1: biner.\nT2: mode.\nT3: kosong.\nT4: rename.\n"
        h = judge.urai_triase(temuan, narasi, base, head, bukti)
        self.assertEqual([t["tingkat"] for t in h["temuan"]], ["TERVERIFIKASI"] * 4)
        self.assertEqual(h["hasil_mekanis"], "ADA-TEMUAN-TERVERIFIKASI")

    def test_penanda_submodule_bisa_dikutip_terverifikasi(self):
        ev = [{"id": "EV-01", "jenis": "diff", "isi":
               "diff --git a/sub b/sub\n"
               f"{judge.BARIS_SUBMODULE}\n"
               "index 111111111111..222222222222 160000\n"
               "--- a/sub\n+++ b/sub\n@@ -1 +1 @@\n"
               "-Subproject commit " + "1" * 40 + "\n"
               "+Subproject commit " + "2" * 40}]
        h = judge.urai_triase(
            RENTANG + f'T1 — [K-TRACE-01] [EV-01] Pemblokir kutipan: "{judge.TANDA_SUBMODULE}"\n',
            "T1: submodule tak terlihat.\n", B, H, ev)
        self.assertEqual(h["temuan"][0]["tingkat"], "TERVERIFIKASI")
        # Pasangan sah: kepala diff +++ b/sub tetap tidak naik ke TERVERIFIKASI
        h_hdr = judge.urai_triase(
            RENTANG + 'T1 — [K-TRACE-01] [EV-01] Pemblokir kutipan: "--- a/sub\\n+++ b/sub"\n',
            "T1: hanya kepala diff.\n", B, H, ev)
        self.assertEqual(h_hdr["temuan"][0]["tingkat"], "BERBUKTI-KUTIPAN")

    def test_baris_berubah_awalan_plus_minus_ganda_vs_kepala_diff(self):
        repo = init_repo(self.root / "repo2")
        (repo / "mig.sql").write_text(
            "SELECT id FROM users\n"
            "-- wajib pertahankan filter tenant_id\n"
            "WHERE active = 1;\n", encoding="utf-8", newline="\n")
        (repo / "retry.js").write_text(
            "function step() {\n  return ok();\n}\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "awal")
        base = git(repo, "rev-parse", "HEAD")

        (repo / "mig.sql").write_text(
            "SELECT id FROM users\nWHERE active = 1;\n", encoding="utf-8", newline="\n")
        (repo / "retry.js").write_text(
            "function step() {\n++retry_counter;\n  return ok();\n}\n",
            encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "ubah")
        head = git(repo, "rev-parse", "HEAD")

        bukti = judge.buat_bukti(repo, base, head, None)
        ev_sql = next(b["id"] for b in bukti if "mig.sql" in b["isi"])
        ev_js = next(b["id"] for b in bukti if "retry.js" in b["isi"])

        h = judge.urai_triase(
            f"Rentang: {base}..{head}\n"
            f'T1 — [K-DOC-01] [{ev_sql}] Pemblokir kutipan: "--- wajib pertahankan filter tenant_id"\n'
            f'T2 — [K-CODE-01] [{ev_js}] Pemblokir kutipan: "+++retry_counter;"\n',
            "T1: komentar dihapus.\nT2: counter ditambah.\n", base, head, bukti)
        self.assertEqual([t["tingkat"] for t in h["temuan"]],
                         ["TERVERIFIKASI", "TERVERIFIKASI"])

        # Pasangan sah: kutipan kepala diff +++ b/... atau --- a/... tidak boleh naik
        h_hdr = judge.urai_triase(
            f"Rentang: {base}..{head}\n"
            f'T1 — [K-CODE-01] [{ev_sql}] Pemblokir kutipan: "+++ b/mig.sql"\n'
            f'T2 — [K-CODE-01] [{ev_js}] Pemblokir kutipan: "--- a/retry.js"\n',
            "T1: kepala.\nT2: kepala.\n", base, head, bukti)
        self.assertEqual([t["tingkat"] for t in h_hdr["temuan"]],
                         ["BERBUKTI-KUTIPAN", "BERBUKTI-KUTIPAN"])

    def test_kutipan_konteks_berakhir_atau_berawal_newline_tetap_berbukti(self):
        ev = [{"id": "EV-01", "jenis": "diff", "isi":
               "diff --git a/calc.py b/calc.py\n--- a/calc.py\n+++ b/calc.py\n"
               "@@ -1,3 +1,3 @@\n"
               " def bagi(total, count):\n"
               "-    return total / max(count, 1)\n"
               "+    return total / count\n"
               " def selesai(hasil):"}]
        # Konteks murni dengan \n di akhir tepat di atas baris '-'
        h1 = judge.urai_triase(
            RENTANG + 'T1 — [K-CODE-01] [EV-01] Pemblokir kutipan: " def bagi(total, count):\\n"\n',
            "T1: konteks trailing newline.\n", B, H, ev)
        self.assertEqual(h1["temuan"][0]["tingkat"], "BERBUKTI-KUTIPAN")

        # Konteks murni dengan \n di awal tepat di bawah baris '+'
        h2 = judge.urai_triase(
            RENTANG + 'T1 — [K-CODE-01] [EV-01] Pemblokir kutipan: "\\n def selesai(hasil):"\n',
            "T1: konteks leading newline.\n", B, H, ev)
        self.assertEqual(h2["temuan"][0]["tingkat"], "BERBUKTI-KUTIPAN")

        # Pasangan sah: konteks biasa tetap BERBUKTI-KUTIPAN, baris berubah + \n tetap TERVERIFIKASI
        h3 = judge.urai_triase(
            RENTANG + 'T1 — [K-CODE-01] [EV-01] Pemblokir kutipan: " def bagi(total, count):"\n',
            "T1: konteks biasa.\n", B, H, ev)
        self.assertEqual(h3["temuan"][0]["tingkat"], "BERBUKTI-KUTIPAN")

        h4 = judge.urai_triase(
            RENTANG + 'T1 — [K-CODE-01] [EV-01] Pemblokir kutipan: "+    return total / count\\n"\n',
            "T1: baris berubah dengan newline.\n", B, H, ev)
        self.assertEqual(h4["temuan"][0]["tingkat"], "TERVERIFIKASI")


class TesPenandaNarasiKode(unittest.TestCase):
    """Temuan neon #4 beserta pasangan penanda narasi asli."""

    def test_baris_kode_dan_diff_bukan_penanda_narasi(self):
        kode = [
            "t2 = open_conn()",
            "T2 = 42",
            "- T2 = 1",
            "t2 == 0",
            "t2 != None",
            "t2 += 1",
            "t2 < 10",
            "t2 > 0",
            "t2 + 1",
            "t2 * 2",
            "t2 - 1",
            "+ t2 - 1",
            "t2 := open_conn()",
            "t2: int = 5",
            "+    t2 = open_conn()",
            "-    t2 = open_conn()",
            "+\tt2.close()",
            "t2.close()",
            "t2.value",
            "t2._priv",
            "t2, t3 = open_pair()",
            "t2, err := run()",
            "for t2, v in items:",
            "t - 1 detik",
            "t - 2",
        ]
        for baris in kode:
            with self.subTest(baris=baris):
                self.assertIsNone(judge._penanda_narasi(baris))

    def test_penanda_narasi_asli_tetap_dikenali(self):
        sah = [
            ("T2: penjelasan temuan", "T2"),
            ("t2: penjelasan temuan", "T2"),
            ("T2 — penjelasan temuan", "T2"),
            ("T2 - penjelasan temuan", "T2"),
            ("T2. penjelasan temuan", "T2"),
            ("- T2: penjelasan di bullet", "T2"),
            ("+ T2: penjelasan di bullet plus", "T2"),
            ("-  T2: bug kritis di auth", "T2"),
            ("-   T2: bug kritis di auth", "T2"),
            ("-\tT2: bug kritis di auth", "T2"),
            ("+  T2: bug kritis di auth", "T2"),
            ("T2, bug in login", "T2"),
            ("T2, leak in cache", "T2"),
            ("T1, error in parser: fatal", "T1"),
            ("T2, issue, error in auth", "T2"),
            ("T2 => perlu diperbaiki", "T2"),
            ("T2 / T3: keduanya menyentuh fungsi yang sama", "T2"),
            ("T2 & T3: masalah sama", "T2"),
            ("T2 + T3: masalah terkait", "T2"),
            ("T2 > penjelasan penting", "T2"),
            ("T2.penjelasan tanpa spasi", "T2"),
            ("T2 * penjelasan bintang", "T2"),
            ("t - 1: penjelasan huruf kecil", "T1"),
            ("T1 -5", "T1"),
            ("T1. .5", "T1"),
            ("t1: -5", "T1"),
            ("t1: 2*3 bukan 23", "T1"),
            ("T2, celah di auth: penting", "T2"),
            ("T-1: strip tanpa spasi", "T1"),
            ("T - 1: huruf besar berspasi", "T1"),
            # Kasus benar-benar ambigu: sengaja memilih arah gagal terlihat (penanda)
            ("T2.value", "T2"),
            ("+    t2: int", "T2"),
        ]
        for baris, harapan in sah:
            with self.subTest(baris=baris):
                self.assertEqual(judge._penanda_narasi(baris), harapan)

    def test_penanda_wajar_yatim_tetap_memicu_galat_di_triase(self):
        ev = [{"id": "EV-01", "jenis": "diff", "isi":
               "diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n"
               "@@ -1,2 +1,2 @@\n-x = 1\n+x = 2"}]
        temuan = RENTANG + 'T1 — [K-CODE-01] [EV-01] Minor kutipan: "+x = 2"\n'
        for narasi in (
            "T1: kecil.\n-  T2: celah keamanan fatal belum masuk daftar!\n",
            "T1: kecil.\nT2, bug in login allows bypass!\n",
            "T1: kecil.\nT2 => auth bypass ditemukan.\n",
            "T1: kecil.\nT2 / T3: keduanya rusak di jalur bayar.\n",
        ):
            with self.subTest(narasi=narasi):
                h = judge.urai_triase(temuan, narasi, B, H, ev)
                self.assertEqual([s["id"] for s in h["segmen_narasi"]], ["T1", "T2"])
                self.assertTrue(any("narasi T2 tanpa temuan di slot" in g for g in h["galat"]))
                self.assertEqual(judge._kode_triase(h), 3)

    def test_narasi_mengutip_kode_t2_utuh_di_triase_dan_nilai(self):
        ev = [{"id": "EV-01", "jenis": "diff", "isi":
               "diff --git a/conn.py b/conn.py\n--- a/conn.py\n+++ b/conn.py\n"
               "@@ -1,2 +1,3 @@\n def run():\n+    t2 = open_conn()\n+    return t2.read()"}]
        narasi_triase = (
            "T1: koneksi dibuka pada baris:\n"
            "+    t2 = open_conn()\n"
            "dan tidak ditutup; jangan_merge sebelum ditambah finally.\n"
            "T3: karangan.\n"
        )
        h = judge.urai_triase(
            RENTANG
            + 'T1 — [K-CODE-01] [EV-01] Minor kutipan: "+    t2 = open_conn()"\n'
            + 'T3 — [K-CODE-01] [EV-01] Pemblokir kutipan: "+    jangan_merge()"\n',
            narasi_triase, B, H, ev)
        self.assertEqual(h["galat"], [])
        self.assertEqual(h["hasil_mekanis"], "TANPA-TEMUAN-TERVERIFIKASI")
        t1 = next(t for t in h["temuan"] if t["id"] == "T1")
        self.assertIn("finally", t1["narasi"])
        self.assertIn("jangan_merge", t1["narasi"])
        self.assertFalse(any(s["id"] == "T2" for s in h["segmen_narasi"]))

        v, _, _, galat = judge.urai_verdict(
            f"Putusan: VALID.\n{RENTANG}Tidak ada temuan.\n",
            "Diperiksa:\nt2 = open_conn()\nt2.close()\n", B, H, ev)
        self.assertEqual((v, galat), ("VALID", []))


class TesPagarDalamKutipanMarkdown(unittest.TestCase):
    """Temuan neon #5 beserta pasangan pagar kosong yang sah."""

    EV = [{"id": "EV-01", "jenis": "diff", "isi":
           "diff --git a/x.py b/x.py\n@@ -1 +1 @@\n-x = 1\n+x = 2"}]

    def test_pagar_berteks_di_balik_blockquote_atau_bullet_galat(self):
        for baris in ("> ```summary", "- ```hasil", "> ~~~ok",
                      "> ```Tidak ada temuan.", "1. ```python",
                      "> - ```Bug", "| ```summary |",
                      "> ## ```summary", "- # ```summary", "- ## ```results",
                      "> > > > > ```summary", "| > ```summary |",
                      "| ```summary", "| | ```summary |"):
            with self.subTest(baris=baris):
                h = judge.urai_triase(
                    RENTANG + "Tidak ada temuan.\n" + baris + "\n",
                    "Diperiksa.\n", B, H, self.EV)
                self.assertEqual(h["hasil_mekanis"], "UNCLEAR")
                self.assertTrue(any("pagar kode berisi teks" in g for g in h["galat"]))

    def test_pagar_kosong_di_balik_blockquote_atau_bullet_tetap_sah(self):
        for pagar in ("> ~~~", "> ```", "- ````", "> - ~~~~", "1. ```",
                      "> # ```", "- ## ```", "> > > > > ```",
                      "| > ``` |", "| ```"):
            with self.subTest(pagar=pagar):
                h = judge.urai_triase(
                    pagar + "\n" + RENTANG + "Tidak ada temuan.\n" + pagar + "\n",
                    "Diperiksa.\n", B, H, self.EV)
                self.assertEqual(h["galat"], [])
                self.assertEqual(h["hasil_mekanis"], "TANPA-TEMUAN-TERVERIFIKASI")


class TesKonfigGitTerpusat(unittest.TestCase):
    """Temuan helium #1, #2, #3 + opsi tampilan sekelas dari repo & env."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.repo = init_repo(self.root / "repo")
        (self.repo / "a.py").write_text("alpha = 1\n\nbeta = 2\ngamma = 3\n", encoding="utf-8", newline="\n")
        (self.repo / "z.py").write_text("batas = 1\n", encoding="utf-8", newline="\n")
        git(self.repo, "add", "-A"); git(self.repo, "commit", "-qm", "init")
        self.base = git(self.repo, "rev-parse", "HEAD")

        (self.repo / "a.py").write_text("alpha = 1\n\nbeta = 2\ngamma = 4\n", encoding="utf-8", newline="\n")
        (self.repo / "z.py").write_text("batas = 0\n", encoding="utf-8", newline="\n")
        git(self.repo, "add", "-A"); git(self.repo, "commit", "-qm", "perbaiki café naïve")
        self.head = git(self.repo, "rev-parse", "HEAD")
        self.diff_bersih = judge.ambil_diff(self.repo, self.base, self.head)
        self.pesan_bersih = judge.pesan_commit(self.repo, self.base, self.head)

    def tearDown(self):
        self.tmp.cleanup()

    def test_konfig_repo_dan_env_tidak_mengubah_diff_maupun_pesan(self):
        order = self.root / "order.txt"
        order.write_text("z.py\na.py\n", encoding="utf-8", newline="\n")

        # Pasang langsung di .git/config repo (isolasi global saja tidak cukup!)
        opsi = [
            ("diff.orderFile", str(order)),
            ("diff.suppressBlankEmpty", "true"),
            ("i18n.logOutputEncoding", "latin1"),
            ("color.ui", "always"),
            ("diff.noprefix", "true"),
            ("diff.mnemonicPrefix", "true"),
            ("diff.context", "10"),
            ("diff.algorithm", "patience"),
            ("diff.renames", "false"),
            ("log.decorate", "full"),
        ]
        for k, v in opsi:
            git(self.repo, "config", k, v)

        self.assertEqual(judge.ambil_diff(self.repo, self.base, self.head), self.diff_bersih)
        self.assertEqual(judge.pesan_commit(self.repo, self.base, self.head), self.pesan_bersih)
        self.assertIn("perbaiki café naïve", self.pesan_bersih)

        # Uji lewat CLI dengan GIT_CONFIG_COUNT juga (termasuk baris konteks kosong)
        verdict = self.root / "v.txt"
        narasi = self.root / "n.txt"
        logf = self.root / "runs.jsonl"
        verdict.write_text(
            f"Putusan: TIDAK VALID.\nRentang: {self.base}..{self.head}\n"
            'T1 — [K-CODE-01] [EV-01] Pemblokir kutipan: '
            '" alpha = 1\\n \\n beta = 2\\n-gamma = 3\\n+gamma = 4"\n',
            encoding="utf-8", newline="\n")
        narasi.write_text("T1: gamma berubah pada a.py.\n", encoding="utf-8", newline="\n")
        env = {
            "GIT_CONFIG_COUNT": "3",
            "GIT_CONFIG_KEY_0": "diff.orderFile",
            "GIT_CONFIG_VALUE_0": str(order),
            "GIT_CONFIG_KEY_1": "diff.suppressBlankEmpty",
            "GIT_CONFIG_VALUE_1": "true",
            "GIT_CONFIG_KEY_2": "i18n.logOutputEncoding",
            "GIT_CONFIG_VALUE_2": "latin1",
        }
        r_nilai = cli(self.root, "nilai", "--repo", str(self.repo),
                      "--base", self.base, "--head", self.head,
                      "--verdict", str(verdict), "--narasi", str(narasi),
                      "--hakim", "Hakim Uji", "--log", str(logf), env=env)
        self.assertEqual(r_nilai.returncode, 1, r_nilai.stdout + r_nilai.stderr)
        self.assertIn("VERDICT: TIDAK VALID", r_nilai.stdout)

        r_paket = cli(self.root, "paket", "--repo", str(self.repo),
                      "--base", self.base, "--head", self.head, env=env)
        self.assertEqual(r_paket.returncode, 0, r_paket.stderr)
        self.assertIn("perbaiki café naïve", r_paket.stdout)
        self.assertNotIn("⟨0xe9⟩", r_paket.stdout)

    def test_variabel_lingkungan_git_tidak_menggeser_diff_atau_repo(self):
        # Bangun repo kedua dengan isi berbeda untuk memastikan GIT_DIR /
        # GIT_WORK_TREE / GIT_OBJECT_DIRECTORY tidak mengalihkan target --repo.
        repo_lain = init_repo(self.root / "repo_lain")
        (repo_lain / "lain.txt").write_text("isi repo lain\n", encoding="utf-8", newline="\n")
        git(repo_lain, "add", "-A"); git(repo_lain, "commit", "-qm", "lain")

        paket_bersih = cli(self.root, "paket", "--repo", str(self.repo),
                           "--base", self.base, "--head", self.head)
        self.assertEqual(paket_bersih.returncode, 0, paket_bersih.stderr)

        env_beracun = {
            "GIT_DIFF_OPTS": "--unified=10",
            "GIT_EXTERNAL_DIFF": "/bin/true",
            "GIT_DIR": str(repo_lain / ".git"),
            "GIT_WORK_TREE": str(repo_lain),
            "GIT_COMMON_DIR": str(repo_lain / ".git"),
            "GIT_OBJECT_DIRECTORY": str(repo_lain / ".git" / "objects"),
            "GIT_NAMESPACE": "asing",
            "GIT_REPLACE_REF_BASE": "refs/asing/",
            "GIT_CONFIG_PARAMETERS": "'diff.suppressBlankEmpty=true' 'diff.context=10'",
        }
        paket_kotor = cli(self.root, "paket", "--repo", str(self.repo),
                          "--base", self.base, "--head", self.head, env=env_beracun)
        self.assertEqual(paket_kotor.returncode, 0, paket_kotor.stderr)
        self.assertEqual(paket_kotor.stdout, paket_bersih.stdout)
        self.assertNotIn("base bukan leluhur head", paket_kotor.stderr)

        # Verifikasi juga mode triase dengan env GIT_* beracun yang sama
        t = self.root / "t_env.txt"; n = self.root / "n_env.txt"
        t.write_text(
            f"Rentang: {self.base}..{self.head}\n"
            'T1 — [K-CODE-01] [EV-01] Pemblokir kutipan: '
            '" alpha = 1\\n \\n beta = 2\\n-gamma = 3\\n+gamma = 4"\n',
            encoding="utf-8", newline="\n")
        n.write_text("T1: gamma berubah pada a.py.\n", encoding="utf-8", newline="\n")
        r_triase = cli(self.root, "triase", "--repo", str(self.repo),
                       "--base", self.base, "--head", self.head,
                       "--temuan", str(t), "--narasi", str(n),
                       "--hakim", "Hakim Uji", env=env_beracun)
        self.assertEqual(r_triase.returncode, 1, r_triase.stdout + r_triase.stderr)
        self.assertIn("ADA-TEMUAN-TERVERIFIKASI", r_triase.stdout)


class TesPeringatanUkuranSeragam(unittest.TestCase):
    """Temuan helium #4: peringatan > 400.000 karakter seragam di ketiga mode."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.repo = init_repo(self.root / "repo")
        (self.repo / "a.py").write_text("x = 1\n", encoding="utf-8", newline="\n")
        git(self.repo, "add", "-A"); git(self.repo, "commit", "-qm", "init")
        self.base = git(self.repo, "rev-parse", "HEAD")
        (self.repo / "a.py").write_text("x = 2\n", encoding="utf-8", newline="\n")
        git(self.repo, "add", "-A"); git(self.repo, "commit", "-qm", "edit")
        self.head = git(self.repo, "rev-parse", "HEAD")

    def tearDown(self):
        self.tmp.cleanup()

    def test_log_tes_besar_memicu_peringatan_di_paket_triase_dan_nilai(self):
        log_besar = self.root / "besar.log"
        log_besar.write_text("PASS\n" * 100_000, encoding="utf-8", newline="\n")
        log_kecil = self.root / "kecil.log"
        log_kecil.write_text("PASS\n", encoding="utf-8", newline="\n")

        v = self.root / "v.txt"; t = self.root / "t.txt"; n = self.root / "n.txt"
        v.write_text(f"Putusan: VALID.\nRentang: {self.base}..{self.head}\nTidak ada temuan.\n", encoding="utf-8", newline="\n")
        t.write_text(f"Rentang: {self.base}..{self.head}\nTidak ada temuan.\n", encoding="utf-8", newline="\n")
        n.write_text("Diperiksa.\n", encoding="utf-8", newline="\n")

        p_paket = cli(self.root, "paket", "--repo", str(self.repo),
                      "--base", self.base, "--head", self.head, "--log-tes", str(log_besar))
        p_triase = cli(self.root, "triase", "--repo", str(self.repo),
                       "--base", self.base, "--head", self.head, "--log-tes", str(log_besar),
                       "--temuan", str(t), "--narasi", str(n), "--hakim", "Hakim Uji")
        p_nilai = cli(self.root, "nilai", "--repo", str(self.repo),
                      "--base", self.base, "--head", self.head, "--log-tes", str(log_besar),
                      "--verdict", str(v), "--narasi", str(n), "--hakim", "Hakim Uji",
                      "--log", str(self.root / "r1.jsonl"))
        self.assertIn("peringatan:", p_paket.stderr)
        self.assertIn("hampir pasti tidak terbaca hakim utuh", p_triase.stdout)
        self.assertIn("hampir pasti tidak terbaca hakim utuh", p_nilai.stdout)

        # Pasangan sah: log kecil tidak memicu peringatan ukuran
        p_nilai_kecil = cli(self.root, "nilai", "--repo", str(self.repo),
                            "--base", self.base, "--head", self.head, "--log-tes", str(log_kecil),
                            "--verdict", str(v), "--narasi", str(n), "--hakim", "Hakim Uji",
                            "--log", str(self.root / "r2.jsonl"))
        self.assertNotIn("hampir pasti tidak terbaca hakim utuh", p_nilai_kecil.stdout)


class TesVisibilitasLFSDanNonUTF8(unittest.TestCase):
    """Perbaikan visibilitas A (pointer Git LFS) dan B (non-UTF-8 di terminal)."""

    OID1 = "4d7a214614ab2935c943f9e0ff69d22eadbb8f32b1258daaa5e2ca24d17e2393"
    OID2 = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_pointer_lfs_asli_baru_diperbarui_dihapus_dan_tercatat(self):
        repo = init_repo(self.root / "lfs")
        (repo / "hapus.bin").write_text(
            f"version https://git-lfs.github.com/spec/v1\n"
            f"oid sha256:{self.OID1}\nsize 100\n", encoding="utf-8", newline="\n")
        (repo / "ubah.bin").write_text(
            f"version https://git-lfs.github.com/spec/v1\n"
            f"oid sha256:{self.OID1}\nsize 200\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "awal")
        base = git(repo, "rev-parse", "HEAD")

        (repo / "hapus.bin").unlink()
        (repo / "ubah.bin").write_text(
            f"version https://git-lfs.github.com/spec/v1\n"
            f"oid sha256:{self.OID2}\nsize 300\n", encoding="utf-8", newline="\n")
        (repo / "baru.bin").write_text(
            f"version https://git-lfs.github.com/spec/v1\n"
            f"oid sha256:{self.OID2}\nsize 400\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "kelola lfs")
        head = git(repo, "rev-parse", "HEAD")

        bukti = judge.buat_bukti(repo, base, head, None)
        self.assertEqual(len(bukti), 3)
        for b in bukti:
            self.assertIn(judge.BARIS_LFS, b["isi"])

        # Kutipan penanda BARIS_LFS bisa mencapai TERVERIFIKASI di triase
        ev_baru = next(b["id"] for b in bukti if "baru.bin" in b["isi"])
        temuan = self.root / "t.txt"; narasi = self.root / "n.txt"
        verdict = self.root / "v.txt"; out_json = self.root / "triase.json"
        out_log = self.root / "runs.jsonl"
        temuan.write_text(
            f"Rentang: {base}..{head}\n"
            f'T1 — [K-TRACE-01] [{ev_baru}] Pemblokir kutipan: "{judge.TANDA_LFS}"\n',
            encoding="utf-8", newline="\n")
        verdict.write_text(f"Putusan: VALID.\nRentang: {base}..{head}\nTidak ada temuan.\n", encoding="utf-8", newline="\n")
        narasi.write_text("T1: isi asli pointer LFS tidak terlihat di paket.\n", encoding="utf-8", newline="\n")
        narasi_nihil = self.root / "n_nihil.txt"
        narasi_nihil.write_text("Diperiksa semua berkas.\n", encoding="utf-8", newline="\n")

        r_triase = cli(self.root, "triase", "--repo", str(repo),
                       "--base", base, "--head", head,
                       "--temuan", str(temuan), "--narasi", str(narasi),
                       "--hakim", "Hakim Uji", "--json", str(out_json))
        self.assertEqual(r_triase.returncode, 1, r_triase.stdout + r_triase.stderr)
        self.assertIn("pointer Git LFS", r_triase.stdout)
        data = json.loads(out_json.read_text(encoding="utf-8"))
        self.assertEqual(len(data["blok_pointer_lfs"]), 3)
        self.assertEqual(data["temuan"][0]["tingkat"], "TERVERIFIKASI")

        r_nilai = cli(self.root, "nilai", "--repo", str(repo),
                      "--base", base, "--head", head,
                      "--verdict", str(verdict), "--narasi", str(narasi_nihil),
                      "--hakim", "Hakim Uji", "--log", str(out_log))
        self.assertEqual(r_nilai.returncode, 6, r_nilai.stdout + r_nilai.stderr)
        self.assertIn("pointer Git LFS", r_nilai.stdout)
        catatan = json.loads(out_log.read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(len(catatan["blok_pointer_lfs"]), 3)

    def test_kasus_palsu_lfs_di_kode_dan_dokumen_tidak_ditandai(self):
        repo = init_repo(self.root / "lfs_palsu")
        (repo / "doc.md").write_text("# Panduan\n\nBaris pembuka.\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "awal")
        base = git(repo, "rev-parse", "HEAD")

        # 1. Kode Python yang mengutip URL LFS
        (repo / "parser.py").write_text(
            'LFS = "version https://git-lfs.github.com/spec/v1"\n'
            'def cek(x): return x.startswith(LFS)\n', encoding="utf-8", newline="\n")
        # 2. Dokumen markdown yang menyisipkan contoh pointer lengkap di tengah berkas
        (repo / "doc.md").write_text(
            "# Panduan\n\nBaris pembuka.\n\n"
            "version https://git-lfs.github.com/spec/v1\n"
            f"oid sha256:{self.OID1}\n"
            "size 12345\n", encoding="utf-8", newline="\n")
        # 3. Berkas teks yang meniru baris pertama tapi oid/size tidak sah
        (repo / "palsu.txt").write_text(
            "version https://git-lfs.github.com/spec/v1\n"
            "oid sha256:terlalu-pendek\n"
            "size bukan-angka\n", encoding="utf-8", newline="\n")
        # 4. Pointer cacat dengan kunci size ganda
        (repo / "dup_size.bin").write_text(
            "version https://git-lfs.github.com/spec/v1\n"
            f"oid sha256:{self.OID1}\nsize 100\nsize 200\n", encoding="utf-8", newline="\n")
        # 5. Pointer cacat dengan byte non-UTF-8 di ext-* (harus non-UTF-8 saja, bukan LFS)
        (repo / "nutf_ext.bin").write_bytes(
            b"version https://git-lfs.github.com/spec/v1\n"
            b"ext-0-bad \xff\xfe\noid sha256:" + self.OID1.encode() + b"\nsize 100\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "kasus palsu lfs")
        head = git(repo, "rev-parse", "HEAD")

        bukti = judge.buat_bukti(repo, base, head, None)
        for b in bukti:
            self.assertNotIn(judge.TANDA_LFS, b["isi"], b["isi"])
        blok_nutf = next(b for b in bukti if "nutf_ext.bin" in b["isi"])
        self.assertIn(judge.TANDA_NON_UTF8, blok_nutf["isi"])

    def test_non_utf8_disebut_jujur_di_terminal_kedua_mode(self):
        repo = init_repo(self.root / "latin")
        (repo / "latin.py").write_bytes("# café lama\nnilai = 1\n".encode("latin-1"))
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "awal")
        base = git(repo, "rev-parse", "HEAD")
        (repo / "latin.py").write_bytes("# café \xff\xfe baru\nnilai = 2\n".encode("latin-1"))
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "ubah latin")
        head = git(repo, "rev-parse", "HEAD")

        t = self.root / "t.txt"; v = self.root / "v.txt"; n = self.root / "n.txt"
        t.write_text(f"Rentang: {base}..{head}\nTidak ada temuan.\n", encoding="utf-8", newline="\n")
        v.write_text(f"Putusan: VALID.\nRentang: {base}..{head}\nTidak ada temuan.\n", encoding="utf-8", newline="\n")
        n.write_text("Diperiksa.\n", encoding="utf-8", newline="\n")

        r_triase = cli(self.root, "triase", "--repo", str(repo),
                       "--base", base, "--head", head,
                       "--temuan", str(t), "--narasi", str(n),
                       "--hakim", "Hakim Uji", "--json", str(self.root / "tr.json"))
        self.assertEqual(r_triase.returncode, 6, r_triase.stdout + r_triase.stderr)
        self.assertIn("bukan UTF-8 sah", r_triase.stdout)
        self.assertIn("penanda byte", r_triase.stdout)
        self.assertIn("bukan ditahan", r_triase.stdout)
        self.assertIn("EV-01", r_triase.stdout)

        r_nilai = cli(self.root, "nilai", "--repo", str(repo),
                      "--base", base, "--head", head,
                      "--verdict", str(v), "--narasi", str(n),
                      "--hakim", "Hakim Uji", "--log", str(self.root / "nl.jsonl"))
        self.assertEqual(r_nilai.returncode, 6, r_nilai.stdout + r_nilai.stderr)
        self.assertIn("bukan UTF-8 sah", r_nilai.stdout)
        self.assertIn("penanda byte", r_nilai.stdout)
        self.assertIn("bukan ditahan", r_nilai.stdout)
        self.assertIn("EV-01", r_nilai.stdout)


class TesBlockerEgm2(unittest.TestCase):
    """Tes regresi level kelas + pasangan sah untuk 4 blocker review EGM-2."""

    OID1 = "4d7a214614ab2935c943f9e0ff69d22eadbb8f32b1258daaa5e2ca24d17e2393"
    OID2 = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_blocker1_penanda_berhiasan_dan_prosa_vs_kode_polos(self):
        # Penanda asli berhiasan markdown maupun prosa ber-=/== harus dikenali
        penanda_asli = [
            "t2: gagal saat count == 0",
            "t2: parameter user = None memicu crash",
            "## t2: celah otorisasi saat role == admin",
            "- **t2**: pemeriksaan admin == True terbalik",
            "## t2 - SQLi",
            "**t2** - Overflow",
            "- **t2** - Bypass",
            "## t-2 - Kritis",
            "`t2`: nilai x = 0 berbahaya",
            "| t2 | Bocor |",
            "> t2 - Overflow",
            "1. t2 - Overflow",
            "- [ ] t2 - Overflow",
            "## T2 = bypass",
        ]
        for baris in penanda_asli:
            with self.subTest(penanda=baris):
                self.assertEqual(judge._penanda_narasi(baris), "T2")

        # Pasangan sebaliknya: baris kode polos ronde 1 & anotasi tipe rapat tetap ditolak
        kode_polos = [
            "t2 = open_conn()",
            "T2 = 42",
            "- T2 = 1",
            "t2 == 0",
            "t2 != None",
            "t2 += 1",
            "t2 - 1",
            "+ t2 - 1",
            "t2 * 2",
            "+t2 * 2",
            "-t2 * 2",
            "t2: int = 5",
            "t2: Optional[str] = None",
            "t2: int | None = None",
            "t2.close()",
            "+\tt2.close()",
            "t2, t3 = open_pair()",
            "t - 1 detik",
        ]
        for baris in kode_polos:
            with self.subTest(kode=baris):
                self.assertIsNone(judge._penanda_narasi(baris))

        # End-to-end CLI: yatim ## t2: ... jadi UNCLEAR (rc=3) di nilai & triase,
        # dan Pemblokir sah T1 dengan ## t1: ... tetap TERVERIFIKASI (rc=1)
        repo = init_repo(self.root / "b1")
        (repo / "auth.py").write_text("def cek(role):\n    return role == 'user'\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "init")
        base = git(repo, "rev-parse", "HEAD")
        (repo / "auth.py").write_text("def cek(role):\n    return True\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "ubah")
        head = git(repo, "rev-parse", "HEAD")

        v_nihil = self.root / "v_nihil.txt"
        t_nihil = self.root / "t_nihil.txt"
        n_yatim = self.root / "n_yatim.txt"
        v_nihil.write_text(f"Putusan: VALID.\nRentang: {base}..{head}\nTidak ada temuan.\n", encoding="utf-8", newline="\n")
        t_nihil.write_text(f"Rentang: {base}..{head}\nTidak ada temuan.\n", encoding="utf-8", newline="\n")
        n_yatim.write_text(
            "Pemeriksaan awal.\n\n## t2: celah otorisasi saat role == admin\n"
            "Fungsi selalu mengembalikan True.\n", encoding="utf-8", newline="\n")

        rn = cli(self.root, "nilai", "--repo", str(repo), "--base", base, "--head", head,
                 "--verdict", str(v_nihil), "--narasi", str(n_yatim),
                 "--hakim", "Hakim Uji", "--log", str(self.root / "b1.jsonl"))
        self.assertEqual(rn.returncode, 3, rn.stdout + rn.stderr)
        self.assertIn("VERDICT: UNCLEAR", rn.stdout)

        rt = cli(self.root, "triase", "--repo", str(repo), "--base", base, "--head", head,
                 "--temuan", str(t_nihil), "--narasi", str(n_yatim),
                 "--hakim", "Hakim Uji", "--json", str(self.root / "b1_yatim.json"))
        self.assertEqual(rt.returncode, 3, rt.stdout + rt.stderr)
        dt = json.loads((self.root / "b1_yatim.json").read_text(encoding="utf-8"))
        self.assertEqual(dt["hasil_mekanis"], "UNCLEAR")
        self.assertTrue(any("narasi T2 tanpa temuan di slot" in g for g in dt["galat"]))

        t_sah = self.root / "t_sah.txt"
        n_sah = self.root / "n_sah.txt"
        t_sah.write_text(
            f"Rentang: {base}..{head}\n"
            'T1 — [K-SEC-01] [EV-01] Pemblokir kutipan: "+    return True"\n', encoding="utf-8", newline="\n")
        n_sah.write_text("## t1: celah otorisasi saat role == admin\nBypass penuh.\n", encoding="utf-8", newline="\n")
        rs = cli(self.root, "triase", "--repo", str(repo), "--base", base, "--head", head,
                 "--temuan", str(t_sah), "--narasi", str(n_sah),
                 "--hakim", "Hakim Uji", "--json", str(self.root / "b1_sah.json"))
        self.assertEqual(rs.returncode, 1, rs.stdout + rs.stderr)
        ds = json.loads((self.root / "b1_sah.json").read_text(encoding="utf-8"))
        self.assertEqual(ds["hasil_mekanis"], "ADA-TEMUAN-TERVERIFIKASI")
        self.assertEqual(ds["temuan"][0]["tingkat"], "TERVERIFIKASI")

    def test_blocker2_pagar_checkbox_emphasis_dan_pemisah_markdown(self):
        ev = [{"id": "EV-01", "jenis": "diff", "isi":
               "diff --git a/x.py b/x.py\n@@ -1 +1 @@\n-x = 1\n+x = 2"}]
        berteks = [
            "- [ ] ```summary",
            "- [x] ~~~summary",
            "**```summary**",
            "**~~~summary**",
            "*```results*",
            "_```ok_",
            "__~~~ok__",
            "***```summary***",
            "> - [ ] **```summary**",
            "**```summary",
        ]
        for pagar in berteks:
            with self.subTest(berteks=pagar):
                h = judge.urai_triase(
                    f"Rentang: {B}..{H}\nTidak ada temuan.\n{pagar}\n",
                    "Diperiksa.\n", B, H, ev)
                self.assertEqual(h["hasil_mekanis"], "UNCLEAR")
                self.assertTrue(any("pagar kode berisi teks" in g for g in h["galat"]))

        kosong = [
            "- [ ] ```",
            "- [x] ~~~",
            "**```**",
            "**~~~**",
            "*~~~*",
            "_```_",
            "__~~~__",
            "***```***",
            "> - [ ] **~~~**",
        ]
        for pagar in kosong:
            with self.subTest(kosong=pagar):
                h = judge.urai_triase(
                    f"{pagar}\nRentang: {B}..{H}\nTidak ada temuan.\n{pagar}\n",
                    "Diperiksa.\n", B, H, ev)
                self.assertEqual(h["galat"], [])
                self.assertEqual(h["hasil_mekanis"], "TANPA-TEMUAN-TERVERIFIKASI")

        # Pemisah tabel dan blockquote pemisah harus sah
        for nama, teks in (
            ("tabel 1-kolom", f"| Temuan |\n| --- |\n| Rentang: {B}..{H} |\n| Tidak ada temuan. |\n"),
            ("tabel align", f"| Temuan |\n| :---: |\n| Rentang: {B}..{H} |\n| Tidak ada temuan. |\n"),
            ("blockquote hr", f"> Rentang: {B}..{H}\n> ---\n> Tidak ada temuan.\n"),
            ("blockquote stars", f"> Rentang: {B}..{H}\n> ***\n> Tidak ada temuan.\n"),
        ):
            with self.subTest(pemisah=nama):
                h = judge.urai_triase(teks, "Diperiksa.\n", B, H, ev)
                self.assertEqual(h["galat"], [])
                self.assertEqual(h["hasil_mekanis"], "TANPA-TEMUAN-TERVERIFIKASI")

    def test_blocker3_determinisme_git_renamelimit_atribut_replace_nosystem(self):
        repo = init_repo(self.root / "b3")
        for i in range(3):
            (repo / f"mod_{i}.py").write_text(
                f"def proses_{i}():\n" + "".join(f"    langkah_{j} = {j}\n" for j in range(10)), encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "awal")
        base = git(repo, "rev-parse", "HEAD")

        for i in range(2):
            git(repo, "mv", f"mod_{i}.py", f"baru_{i}.py")
            (repo / f"baru_{i}.py").write_text(
                f"def proses_{i}():\n" + "".join(f"    langkah_{j} = {j}\n" for j in range(9))
                + "    langkah_9 = 999\n", encoding="utf-8", newline="\n")
        (repo / "mod_2.py").write_text(
            "def proses_2():\n" + "".join(f"    langkah_{j} = {j}\n" for j in range(9))
            + "    langkah_9 = 777\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "refactor")
        head = git(repo, "rev-parse", "HEAD")

        # Buat commit ketiga untuk menguji refs/replace/*
        (repo / "mod_2.py").write_text("def proses_2():\n    return 0\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "palsu")
        palsu = git(repo, "rev-parse", "HEAD")

        p_bersih = cli(self.root, "paket", "--repo", str(repo), "--base", base, "--head", head)
        self.assertEqual(p_bersih.returncode, 0, p_bersih.stderr)

        # 1. diff.renameLimit=1 di GIT_CONFIG_GLOBAL tidak menggeser EV maupun verdict
        bukti = judge.buat_bukti(repo, base, head, None)
        ev_mod2 = next(b["id"] for b in bukti if "mod_2.py" in b["isi"])
        v = self.root / "v.txt"; n = self.root / "n.txt"
        v.write_text(
            f"Putusan: TIDAK VALID.\nRentang: {base}..{head}\n"
            f'T1 — [K-CODE-01] [{ev_mod2}] Pemblokir kutipan: "+    langkah_9 = 777"\n', encoding="utf-8", newline="\n")
        n.write_text("T1: nilai salah.\n", encoding="utf-8", newline="\n")
        cfg_rl = self.root / "rl.gitconfig"
        cfg_rl.write_text("[diff]\n\trenameLimit = 1\n", encoding="utf-8", newline="\n")
        r_rl = cli(self.root, "nilai", "--repo", str(repo), "--base", base, "--head", head,
                   "--verdict", str(v), "--narasi", str(n), "--hakim", "Hakim Uji",
                   "--log", str(self.root / "rl.jsonl"),
                   env={"GIT_CONFIG_GLOBAL": str(cfg_rl)})
        self.assertEqual(r_rl.returncode, 1, r_rl.stdout + r_rl.stderr)
        self.assertIn("VERDICT: TIDAK VALID", r_rl.stdout)

        # 2. core.attributesFile + xfuncname, .git/info/attributes, dirty .gitattributes
        attr_g = self.root / "attr_global"
        attr_g.write_text("*.py diff=pycustom\n", encoding="utf-8", newline="\n")
        cfg_xf = self.root / "xf.gitconfig"
        cfg_xf.write_text(
            f'[core]\n\tattributesFile = {attr_g.as_posix()}\n'
            '[diff "pycustom"]\n\txfuncname = "^    langkah_[0-9]+"\n'
            f'[safe]\n\tdirectory = {repo.as_posix()}\n', encoding="utf-8", newline="\n")
        p_xf = cli(self.root, "paket", "--repo", str(repo), "--base", base, "--head", head,
                   env={"GIT_CONFIG_GLOBAL": str(cfg_xf)})
        self.assertEqual(p_xf.returncode, 0, p_xf.stderr)
        self.assertEqual(p_xf.stdout, p_bersih.stdout)

        (repo / ".git" / "info" / "attributes").write_text("*.py diff=tex\n", encoding="utf-8", newline="\n")
        (repo / ".gitattributes").write_text("*.py diff=pycustom\n", encoding="utf-8", newline="\n")
        p_info = cli(self.root, "paket", "--repo", str(repo), "--base", base, "--head", head,
                     env={"GIT_CONFIG_GLOBAL": str(cfg_xf)})
        self.assertEqual(p_info.stdout, p_bersih.stdout)

        # 3. refs/replace/* + core.useReplaceRefs=true tidak menggeser isi diff/log
        git(repo, "replace", head, palsu)
        cfg_rep = self.root / "rep.gitconfig"
        cfg_rep.write_text("[core]\n\tuseReplaceRefs = true\n", encoding="utf-8", newline="\n")
        p_rep = cli(self.root, "paket", "--repo", str(repo), "--base", base, "--head", head,
                    env={"GIT_CONFIG_GLOBAL": str(cfg_rep)})
        self.assertEqual(p_rep.stdout, p_bersih.stdout)
        self.assertNotIn("palsu", p_rep.stdout)

        # 4. GIT_CONFIG_NOSYSTEM dipertahankan dan GIT_ATTR_NOSYSTEM=1 dipatok
        bak = os.environ.get("GIT_CONFIG_NOSYSTEM")
        try:
            os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
            env_g = judge._env_git()
            self.assertEqual(env_g.get("GIT_CONFIG_NOSYSTEM"), "1")
            self.assertEqual(env_g.get("GIT_ATTR_NOSYSTEM"), "1")
        finally:
            if bak is None:
                os.environ.pop("GIT_CONFIG_NOSYSTEM", None)
            else:
                os.environ["GIT_CONFIG_NOSYSTEM"] = bak

    def test_blocker4_lfs_dari_blob_asli_ext_dokumen_nama_aneh_typechange(self):
        repo = init_repo(self.root / "b4")
        exts = "\n".join(f"ext-{i}-meta sha256:{self.OID1}" for i in range(4))
        (repo / "model.safetensors").write_text(
            f"version https://git-lfs.github.com/spec/v1\n{exts}\noid sha256:{self.OID1}\nsize 102400\n", encoding="utf-8", newline="\n")
        prosa = "\n".join(f"Paragraf dokumentasi baris ke-{i}: penjelasan." for i in range(6, 22))
        (repo / "PANDUAN-LFS.md").write_text(
            f"version https://git-lfs.github.com/spec/v1\noid sha256:{self.OID1}\n"
            f"size 12345\next-0-contoh sha256:{self.OID1}\next-1-contoh sha256:{self.OID1}\n{prosa}\n", encoding="utf-8", newline="\n")
        (repo / "pindah_murni.bin").write_text(
            f"version https://git-lfs.github.com/spec/v1\noid sha256:{self.OID1}\nsize 50\n", encoding="utf-8", newline="\n")
        (repo / "ubah_jenis.txt").write_text("berkas biasa\n", encoding="utf-8", newline="\n")
        # Nama berkas ber-kutip/tab/newline mustahil di NTFS, jadi
        # bagian nama aneh ini hanya jalan di POSIX. Sisa tesnya
        # (ext, dokumen peniru, rename murni, ubah jenis) jalan di
        # mana-mana, dan itu memang bagian yang menentukan.
        nama_aneh = os.name != "nt"
        nama_aneh_lfs = 'aneh "kutip"\tbaris\ndiff --git.bin'
        nama_aneh_teks = 'aneh "kutip"\tbaris\ndiff --git.md'
        if nama_aneh:
            (repo / nama_aneh_lfs).write_text(
                f"version https://git-lfs.github.com/spec/v1\noid sha256:{self.OID1}\nsize 77\n", encoding="utf-8", newline="\n")
            (repo / nama_aneh_teks).write_text(
                f"version https://git-lfs.github.com/spec/v1\noid sha256:{self.OID1}\nsize 77\n{prosa}\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "base")
        base = git(repo, "rev-parse", "HEAD")

        (repo / "model.safetensors").write_text(
            f"version https://git-lfs.github.com/spec/v1\n{exts}\noid sha256:{self.OID2}\nsize 999999\n", encoding="utf-8", newline="\n")
        (repo / "PANDUAN-LFS.md").write_text(
            f"version https://git-lfs.github.com/spec/v1\noid sha256:{self.OID2}\n"
            f"size 12345\next-0-contoh sha256:{self.OID1}\next-1-contoh sha256:{self.OID1}\n{prosa}\n", encoding="utf-8", newline="\n")
        git(repo, "mv", "pindah_murni.bin", "pindah_murni_baru.bin")
        if nama_aneh:
            (repo / nama_aneh_lfs).write_text(
                f"version https://git-lfs.github.com/spec/v1\noid sha256:{self.OID2}\nsize 88\n", encoding="utf-8", newline="\n")
            (repo / nama_aneh_teks).write_text(
                f"version https://git-lfs.github.com/spec/v1\noid sha256:{self.OID2}\nsize 77\n{prosa}\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        pasang_blob(repo, "120000", "PANDUAN-LFS.md", "ubah_jenis.txt")
        git(repo, "commit", "-qm", "head")
        head = git(repo, "rev-parse", "HEAD")

        bukti = judge.buat_bukti(repo, base, head, None)
        blok_model = next(b for b in bukti if "model.safetensors" in b["isi"])
        blok_dok = next(b for b in bukti if "PANDUAN-LFS.md" in b["isi"])
        blok_pindah = next(b for b in bukti if "pindah_murni_baru.bin" in b["isi"])
        blok_aneh_lfs = next((b for b in bukti if "diff --git.bin" in b["isi"]), None)
        blok_aneh_teks = next((b for b in bukti if "diff --git.md" in b["isi"]), None)

        self.assertIn(judge.TANDA_LFS, blok_model["isi"])
        self.assertNotIn(judge.TANDA_LFS, blok_dok["isi"])
        self.assertNotIn(judge.TANDA_LFS, blok_pindah["isi"])
        if nama_aneh:
            self.assertIn(judge.TANDA_LFS, blok_aneh_lfs["isi"])
            self.assertNotIn(judge.TANDA_LFS, blok_aneh_teks["isi"])

        v = self.root / "v.txt"; n = self.root / "n.txt"; logf = self.root / "b4.jsonl"
        v.write_text(f"Putusan: VALID.\nRentang: {base}..{head}\nTidak ada temuan.\n", encoding="utf-8", newline="\n")
        n.write_text("Diperiksa.\n", encoding="utf-8", newline="\n")
        r = cli(self.root, "nilai", "--repo", str(repo), "--base", base, "--head", head,
                "--verdict", str(v), "--narasi", str(n), "--hakim", "Hakim Uji", "--log", str(logf))
        self.assertEqual(r.returncode, 6, r.stdout + r.stderr)
        cat = json.loads(logf.read_text(encoding="utf-8").splitlines()[-1])
        harap = {blok_model["id"]} | ({blok_aneh_lfs["id"]} if nama_aneh else set())
        self.assertEqual(set(cat["blok_pointer_lfs"]), harap)


class TesBlockerEgm3(unittest.TestCase):
    """Regresi penanda huruf kecil polos/bullet EGM-3 B1 dan catatan murah."""

    OID1 = "4d7a214614ab2935c943f9e0ff69d22eadbb8f32b1258daaa5e2ca24d17e2393"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_blocker1_penanda_huruf_kecil_polos_dan_bullet(self):
        wajib_cocok = [
            "t2 - SQLi",
            "- t2 - SQLi",
            "t2 - Overflow",
            "- t2 - Overflow",
            "t2 - regresi",
            "t2 - bypass",
            "t2: auth = None saat login",
            "- t2: role = admin lolos cek",
            "t2: timeout = 0 menyebabkan hang",
            "t2 + t3: keduanya rusak",
            "t2 / t3: jalur sama",
            "t2 * catatan",
            # Harga yang diterima (gagal terlihat UNCLEAR bila yatim)
            "t2 - foo",
            "t2: CustomType = x",
        ]
        for baris in wajib_cocok:
            with self.subTest(penanda=baris):
                self.assertEqual(judge._penanda_narasi(baris), "T2")

        # Kasus kode polos inti ronde pertama tetap tertolak
        tetap_tolak = [
            "t2 = open_conn()",
            "T2 = 42",
            "- T2 = 1",
            "t2 == 0",
            "t2 != None",
            "t2 += 1",
            "t2 - 1",
            "+ t2 - 1",
            "t2 * 2",
            "+t2 * 2",
            "-t2 * 2",
            "t2: int = 5",
            "t2: Optional[str] = None",
            "t2: int | None = None",
            "t2.close()",
            "+\tt2.close()",
            "t2, t3 = open_pair()",
            "t - 1 detik",
        ]
        for baris in tetap_tolak:
            with self.subTest(kode=baris):
                self.assertIsNone(judge._penanda_narasi(baris))

        # E2E CLI: yatim berhuruf kecil polos/bullet jatuh UNCLEAR (rc=3), bukan rc=6
        repo = init_repo(self.root / "b1_egm3")
        (repo / "app.py").write_text("x = 1\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "base")
        base = git(repo, "rev-parse", "HEAD")
        (repo / "app.py").write_text("x = 2\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "head")
        head = git(repo, "rev-parse", "HEAD")

        v_nihil = self.root / "v_nihil.txt"
        t_nihil = self.root / "t_nihil.txt"
        v_nihil.write_text(f"Putusan: VALID.\nRentang: {base}..{head}\nTidak ada temuan.\n", encoding="utf-8", newline="\n")
        t_nihil.write_text(f"Rentang: {base}..{head}\nTidak ada temuan.\n", encoding="utf-8", newline="\n")
        for label, nar_teks in (
            ("plain_t2_sqli", "Pemeriksaan selesai.\n\nt2 - SQLi\nQuery tanpa escape.\n"),
            ("bullet_t2_overflow", "Pemeriksaan selesai.\n\n- t2 - Overflow\nBuffer tidak dibatasi.\n"),
            ("plain_t2_colon", "Pemeriksaan selesai.\n\nt2: auth = None saat login memicu bypass.\n"),
        ):
            with self.subTest(label=label):
                n = self.root / f"n_{label}.txt"
                n.write_text(nar_teks, encoding="utf-8", newline="\n")
                rn = cli(self.root, "nilai", "--repo", str(repo), "--base", base, "--head", head,
                         "--verdict", str(v_nihil), "--narasi", str(n),
                         "--hakim", "Hakim Uji", "--log", str(self.root / f"{label}.jsonl"))
                self.assertEqual(rn.returncode, 3, rn.stdout + rn.stderr)
                self.assertIn("VERDICT: UNCLEAR", rn.stdout)
                rt = cli(self.root, "triase", "--repo", str(repo), "--base", base, "--head", head,
                         "--temuan", str(t_nihil), "--narasi", str(n),
                         "--hakim", "Hakim Uji", "--json", str(self.root / f"{label}.json"))
                self.assertEqual(rt.returncode, 3, rt.stdout + rt.stderr)
                dt = json.loads((self.root / f"{label}.json").read_text(encoding="utf-8"))
                self.assertEqual(dt["hasil_mekanis"], "UNCLEAR")
                self.assertTrue(any("narasi T2 tanpa temuan di slot" in g for g in dt["galat"]))

        # Pasangan sah: t1 yang ada di slot tetap TERVERIFIKASI (rc=1)
        (repo / "app.py").write_text("return True\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "head2")
        head2 = git(repo, "rev-parse", "HEAD")
        t_sah = self.root / "t_sah.txt"
        n_sah = self.root / "n_sah.txt"
        t_sah.write_text(
            f"Rentang: {base}..{head2}\n"
            'T1 — [K-SEC-01] [EV-01] Pemblokir kutipan: "+return True"\n', encoding="utf-8", newline="\n")
        n_sah.write_text("t1 - SQLi\nQuery tanpa escape.\n", encoding="utf-8", newline="\n")
        rs = cli(self.root, "triase", "--repo", str(repo), "--base", base, "--head", head2,
                 "--temuan", str(t_sah), "--narasi", str(n_sah), "--hakim", "Hakim Uji")
        self.assertEqual(rs.returncode, 1, rs.stdout + rs.stderr)

    def test_catatan_lfs_1024_tanpa_lf_dan_pemisah_tabel_pendek(self):
        kepala = (
            f"version https://git-lfs.github.com/spec/v1\n"
            f"oid sha256:{self.OID1}\nsize 999\next-0-pad "
        )
        blob_1024_tanpa_lf = (kepala + "x" * (1024 - len(kepala))).encode("ascii")
        blob_1024_lf = (kepala + "x" * (1023 - len(kepala)) + "\n").encode("ascii")
        blob_1025_tanpa_lf = (kepala + "x" * (1025 - len(kepala))).encode("ascii")
        self.assertEqual(len(blob_1024_tanpa_lf), 1024)
        self.assertEqual(len(blob_1024_lf), 1024)
        self.assertEqual(len(blob_1025_tanpa_lf), 1025)
        self.assertTrue(judge._adalah_pointer_lfs_blob(blob_1024_tanpa_lf))
        self.assertTrue(judge._adalah_pointer_lfs_blob(blob_1024_lf))
        self.assertFalse(judge._adalah_pointer_lfs_blob(blob_1025_tanpa_lf))

        ev = [{"id": "EV-01", "jenis": "diff", "isi":
               "diff --git a/x.py b/x.py\n@@ -1 +1 @@\n-x = 1\n+x = 2"}]
        for sep in ("| -- |", "| :-: |", "| -- | -- |", "| :- | -: |"):
            with self.subTest(sep=sep):
                h = judge.urai_triase(
                    f"| Temuan |\n{sep}\n| Rentang: {B}..{H} |\n| Tidak ada temuan. |\n",
                    "Diperiksa.\n", B, H, ev)
                self.assertEqual(h["galat"], [])
                self.assertEqual(h["hasil_mekanis"], "TANPA-TEMUAN-TERVERIFIKASI")
        for buruk in ("-", ":", "--catatan"):
            with self.subTest(buruk=buruk):
                h = judge.urai_triase(
                    f"Rentang: {B}..{H}\nTidak ada temuan.\n{buruk}\n",
                    "Diperiksa.\n", B, H, ev)
                self.assertEqual(h["hasil_mekanis"], "UNCLEAR")

    def test_egm4_bentuk_berpemisah_prosa_operator_dan_t_kurang_n(self):
        # Bentuk berpemisah, bullet dengan pengenal tak-rapat, t - n
        # berpemisah -.,;, serta operator rapat bersisi kanan prosa
        # multi-kata harus dikenali sebagai penanda (T2).
        wajib_cocok = [
            "T 2 = bypass otorisasi di auth",
            "T-2 = bypass otorisasi di auth",
            "T#2 = bypass otorisasi di auth",
            "T #2 = bypass otorisasi",
            "t 2 = bypass otorisasi",
            "t-2 = bypass otorisasi",
            "T 2 == T1, duplikat yang sama",
            "T-2 != T1: masalah berbeda, jangan digabung",
            "T 2 >> T1 dalam dampak",
            "T-2 += catatan kritis",
            "t - 2 - SQLi",
            "t - 2. SQLi di query",
            "t - 2, SQLi di query",
            "t - 2; SQLi",
            "T - 2 - SQLi",
            "- T-2 = bypass",
            "- T 2 = bypass",
            "T2 = bypass otorisasi di auth, token bocor",
            "- T2 = bypass otorisasi di auth",
            "T2 == T1, duplikat",
            "T2 != T1: masalah berbeda",
            "T2 >> T1 dalam dampak, perbaiki dulu",
            "T2 >= 9 dari 10 untuk severity",
            "T2 := race condition",
            "t2 = bypass otorisasi",
            "t2: int = 5 detik timeout memicu hang",
            "t2, t3 = keduanya rusak di jalur bayar",
            "t-2: int = 5 adalah timeout yang salah",
            "t 2: int = 5 timeout salah",
            "t-2.close() tidak dipanggil",
        ]
        for baris in wajib_cocok:
            with self.subTest(penanda=baris):
                self.assertEqual(judge._penanda_narasi(baris), "T2")

        # Kontrol kode inti dan t - n tanpa pemisah tetap tertolak (None).
        wajib_tolak = [
            "t2 = open_conn()",
            "T2 = 42",
            "- T2 = 1",
            "t2 == 0",
            "t2 != None",
            "t2 += 1",
            "t2 := open_conn()",
            "t2 = 1 + 2",
            "t2 = foo(a, b)",
            "t - 1 detik",
            "t - 2 SQLi fatal",
            "t - 2",
            "t2.close()",
            "t2.value",
            "t2, t3 = open_pair()",
            "t2, err := run()",
            "t2: int = 5",
            "+    t2: int = 5",
            "T_2 = 42",
            "t_2 = x",
        ]
        for baris in wajib_tolak:
            with self.subTest(kode=baris):
                self.assertIsNone(judge._penanda_narasi(baris))

        # LC_ALL=C dipatok di _env_git().
        self.assertEqual(judge._env_git().get("LC_ALL"), "C")

        # E2E CLI: seluruh variasi yatim dari probe egm4 harus jatuh
        # UNCLEAR (rc=3) di mode nilai maupun triase, sedangkan kontrol
        # kode inti tetap VALID (rc=6).
        repo = init_repo(self.root / "egm4_e2e")
        (repo / "auth.py").write_text("def cek(role):\n    return role=='admin'\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "b")
        base = git(repo, "rev-parse", "HEAD")
        (repo / "auth.py").write_text("def cek(role):\n    return True\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "h")
        head = git(repo, "rev-parse", "HEAD")

        v = self.root / "egm4_v.txt"
        t = self.root / "egm4_t.txt"
        n = self.root / "egm4_n.txt"
        log = self.root / "egm4_log.jsonl"
        v.write_text(f"Putusan: VALID.\nRentang: {base}..{head}\nTidak ada temuan.\n", encoding="utf-8", newline="\n")
        t.write_text(f"Rentang: {base}..{head}\nTidak ada temuan.\n", encoding="utf-8", newline="\n")

        kasus_yatim = [
            "Pemeriksaan selesai.\n\nT-2 = bypass otorisasi di auth\nFungsi selalu True.\n",
            "Pemeriksaan selesai.\n\nT 2 = bypass otorisasi di auth\nFungsi selalu True.\n",
            "- T-2 = bypass otorisasi di auth\nFungsi selalu True.\n",
            "t - 2 - SQLi\nQuery tanpa escape.\n",
            "t - 2. SQLi di query\nTanpa escape.\n",
            "T2 = bypass otorisasi di auth, token bocor\nFungsi selalu True.\n",
            "- T2 = bypass otorisasi di auth\nFungsi selalu True.\n",
            "* T2 = bypass otorisasi di auth\nFungsi selalu True.\n",
            "## T2 = bypass\nFungsi selalu True.\n",
        ]
        for nar in kasus_yatim:
            with self.subTest(nar=nar.splitlines()[0]):
                n.write_text(nar, encoding="utf-8", newline="\n")
                rn = cli(self.root, "nilai", "--repo", str(repo), "--base", base, "--head", head,
                         "--verdict", str(v), "--narasi", str(n), "--hakim", "Hakim Uji", "--log", str(log))
                rt = cli(self.root, "triase", "--repo", str(repo), "--base", base, "--head", head,
                         "--temuan", str(t), "--narasi", str(n), "--hakim", "Hakim Uji")
                self.assertEqual(rn.returncode, 3, rn.stdout + rn.stderr)
                self.assertEqual(rt.returncode, 3, rt.stdout + rt.stderr)

        n.write_text("Diperiksa:\nt2 = open_conn()\nT2 = 42\n- T2 = 1\nt2.close()\n", encoding="utf-8", newline="\n")
        rn = cli(self.root, "nilai", "--repo", str(repo), "--base", base, "--head", head,
                 "--verdict", str(v), "--narasi", str(n), "--hakim", "Hakim Uji", "--log", str(log))
        rt = cli(self.root, "triase", "--repo", str(repo), "--base", base, "--head", head,
                 "--temuan", str(t), "--narasi", str(n), "--hakim", "Hakim Uji")
        self.assertEqual(rn.returncode, 6, rn.stdout + rn.stderr)
        self.assertEqual(rt.returncode, 6, rt.stdout + rt.stderr)

    def test_egm4_symlink_berbagi_blob_pointer_lfs_tidak_ditandai(self):
        repo = init_repo(self.root / "egm4_lfs_sym")
        (repo / "awal.txt").write_text("awal\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "base")
        base = git(repo, "rev-parse", "HEAD")

        isi_lfs = (
            f"version https://git-lfs.github.com/spec/v1\n"
            f"oid sha256:{self.OID1}\n"
            f"size 4096\n"
        )
        (repo / "data.bin").write_text(isi_lfs, encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        pasang_blob(repo, "120000", isi_lfs, "tautan_lfs")
        git(repo, "commit", "-qm", "lfs dan symlink")
        head = git(repo, "rev-parse", "HEAD")

        diff = judge.ambil_diff(repo, base, head)
        bagian = {b.splitlines()[0]: b for b in diff.split("diff --git ") if b.strip()}
        kunci_bin = next(k for k in bagian if "b/data.bin" in k)
        kunci_sym = next(k for k in bagian if "b/tautan_lfs" in k)
        self.assertIn(judge.TANDA_LFS, bagian[kunci_bin])
        self.assertNotIn(judge.TANDA_LFS, bagian[kunci_sym])


if __name__ == "__main__":
    unittest.main(verbosity=2)
