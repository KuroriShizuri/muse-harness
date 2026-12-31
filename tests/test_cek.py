#!/usr/bin/env python3
"""Tes mode cek: satu hakim, seluruh tabel kode 0..10, fail-closed.

Setiap tes CLI membangun repo git sungguhan dan benar-benar
menjalankan perintah tesnya di worktree base dan head, karena itulah
bedanya mode ini dari membaca klaim pengirim. Kasus yang paling
penting di sini adalah yang dulu bisa lolos diam-diam: hakim nihil
yang narasinya memperingatkan dalam prosa tanpa penanda, hakim yang
hilang, blok yang isinya tidak pernah terlihat, dan baseline tes yang
sudah merah sebelum perubahan ini datang.
"""

import hashlib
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
ENV = {**os.environ, "GIT_AUTHOR_NAME": "Uji", "GIT_AUTHOR_EMAIL": "uji@contoh",
       "GIT_COMMITTER_NAME": "Uji", "GIT_COMMITTER_EMAIL": "uji@contoh",
       "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null",
       # Rahasia ini ada di lingkungan pelari; tes repo yang dijalankan
       # alat tidak boleh pernah melihatnya.
       "RAHASIA_UJI_CEK": "tidak-boleh-bocor"}
B, H = "a" * 40, "b" * 40
TES_BAWAAN = f"{sys.executable} tes.py"


def git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True,
                          capture_output=True, text=True, env=ENV).stdout.strip()


class Dasar(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.akar = Path(self.tmp.name)
        self.repo = self.akar / "repo"; self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        (self.repo / "kode.py").write_text(
            "def tambah(a, b):\n    return a + b\n\n\n"
            "def sapa(nama):\n    return 'halo'\n")
        (self.repo / "tes.py").write_text(
            "import os\n"
            "assert 'RAHASIA_UJI_CEK' not in os.environ\n"
            "from kode import tambah\nassert tambah(2, 3) == 5\n")
        (self.repo / "lingkungan.py").write_text(
            "import os\n"
            "assert set(os.environ) <= {'PATH', 'LANG', 'LC_ALL', "
            "'TMPDIR', 'HOME', 'PYTHONDONTWRITEBYTECODE', 'PYTHONNOUSERSITE', 'PYTHONPYCACHEPREFIX', '__CF_USER_TEXT_ENCODING'}, "
            "sorted(os.environ)\n"
            "assert os.environ['PYTHONDONTWRITEBYTECODE'] == '1'\n")
        # Sudah rusak sejak base, dan tidak diimpor siapa pun.
        (self.repo / "rusak.py").write_text("def rusak(:\n    pass\n")
        (self.repo / "periksa.py").write_text("raise SystemExit(1)\n")
        self.base = self.commit("awal")
        self.log = self.akar / "judge-cek.jsonl"
        self.n = 0
        self._bukti = {}

    def tearDown(self):
        self.tmp.cleanup()

    def commit(self, pesan):
        git(self.repo, "add", "-A"); git(self.repo, "commit", "-qm", pesan)
        return git(self.repo, "rev-parse", "HEAD")

    def head_bersih(self):
        (self.repo / "kode.py").write_text(
            "def tambah(a, b):\n    return a + b\n\n\n"
            "def sapa(nama):\n    return 'halo'\n\n\n"
            "def kurang(a, b):\n    return a - b\n")
        return self.commit("tambah kurang")

    def bukti(self, head, base=None):
        kunci = (base or self.base, head)
        if kunci not in self._bukti:
            self._bukti[kunci] = judge.buat_bukti(
                self.repo, kunci[0], kunci[1], None)
        return self._bukti[kunci]

    def ev(self, head, potongan):
        return next((b["id"] for b in self.bukti(head)
                     if potongan in b["isi"]), "EV-01")

    def nihil(self, head, base=None):
        return f"Rentang: {base or self.base}..{head}\nTidak ada temuan.\n"

    def satu(self, head, severity="Pemblokir",
             kutipan="+    return a - b", kriteria="K-CODE-01"):
        return (f"Rentang: {self.base}..{head}\n"
                f'T1 — [{kriteria}] [{self.ev(head, kutipan)}] {severity} '
                f'kutipan: "{kutipan}"\n')

    def cli(self, *a):
        return subprocess.run([sys.executable, str(JUDGE), *a],
                              capture_output=True, text=True, env=ENV,
                              cwd=self.tmp.name)

    def cek(self, head, temuan=None, narasi="", tes_cmd=TES_BAWAAN,
            extra=(), base=None, hakim="Model Uji 1.0", berkas=True):
        """Jalankan cek; kembalikan (hasil proses, catatan JSON atau None)."""
        self.n += 1
        a = ["cek", "--repo", str(self.repo), "--base", base or self.base,
             "--head", head, "--hakim", hakim,
             "--json", str(self.akar / f"cek{self.n}.json"),
             "--log", str(self.log)]
        if berkas:
            for nama, isi in (("temuan", self.nihil(head, base)
                               if temuan is None else temuan),
                              ("narasi", narasi)):
                path = self.akar / f"{nama}{self.n}.txt"
                if isinstance(isi, bytes):
                    path.write_bytes(isi)
                elif isi is not None:
                    path.write_text(isi)
                a += [f"--{nama}", str(path)]
        if tes_cmd:
            a += ["--tes-cmd", tes_cmd]
        r = self.cli(*a, *extra)
        keluar = self.akar / f"cek{self.n}.json"
        return r, (json.loads(keluar.read_text()) if keluar.exists() else None)


class TesKodeHakim(Dasar):
    def test_0_bersih_mekanis(self):
        head = self.head_bersih()
        r, c = self.cek(head)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((c["keputusan"], c["alasan_bukan_nol"]),
                         ("BERSIH-MEKANIS", []))
        self.assertEqual(c["tes_eksekusi"]["status"], "LULUS_KEDUANYA")
        self.assertEqual(c["hakim"]["hakim"], "Model Uji 1.0")
        self.assertIn("bukan bukti perubahannya aman", r.stdout)
        self.assertEqual(len(self.log.read_text().splitlines()), 1)

    def test_0_narasi_spasi_saja_tetap_kosong(self):
        r, _ = self.cek(self.head_bersih(), narasi="\n\n  \n")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_1_pemblokir_terverifikasi_tidak_dibantah_tes_lulus(self):
        head = self.head_bersih()
        r, c = self.cek(head, self.satu(head),
                        "T1: kurang(1, 2) mengembalikan -1 padahal "
                        "pemanggilnya menuntut selisih mutlak.\n")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertEqual(c["tes_eksekusi"]["status"], "LULUS_KEDUANYA")
        self.assertEqual(c["hakim"]["temuan"][0]["tingkat"], "TERVERIFIKASI")

    def test_3_gramatika_rentang_dan_yatim(self):
        head = self.head_bersih()
        for nama, temuan, narasi in (
                ("slot rusak", f"Rentang: {self.base}..{head}\n"
                               "T1 cacat besar tanpa slot\n", ""),
                ("rentang salah", f"Rentang: {H}..{B}\nTidak ada temuan.\n", ""),
                ("putusan", "Putusan: VALID.\n" + self.nihil(head), ""),
                ("yatim", self.nihil(head), "T1: jangan merge, data hilang.\n"),
                ("prosa di slot", self.nihil(head)
                 + "Tetapi ada risiko bocor yang berbahaya.\n", ""),
                ("temuan tanpa narasi", self.satu(head), "")):
            r, c = self.cek(head, temuan, narasi)
            self.assertEqual(r.returncode, 3, f"{nama}: {r.stdout}")
            self.assertTrue(c["hakim"]["galat"], nama)

    def test_4_pemblokir_berbukti_konteks_saja(self):
        head = self.head_bersih()
        r, c = self.cek(head, self.satu(head, kutipan=" def sapa(nama):"),
                        "T1: sapa mengabaikan namanya.\n")
        self.assertEqual(r.returncode, 4, r.stdout)
        self.assertEqual(c["hakim"]["temuan"][0]["tingkat"],
                         "BERBUKTI-KUTIPAN")

    def test_4_sebutan_id_di_prosa_bukan_segmen_resmi(self):
        # Triase meloloskan \bT1\b di mana pun karena operator membaca
        # konteksnya. Tanpa pembaca, sebutan di tengah prosa tidak
        # cukup untuk mengangkat temuan jadi terverifikasi.
        head = self.head_bersih()
        r, c = self.cek(head, self.satu(head),
                        "Penjelasan untuk T1 ada di prosa ini saja.\n")
        self.assertEqual(r.returncode, 4, r.stdout)
        t = c["hakim"]["temuan"][0]
        self.assertEqual(t["tingkat"], "BERBUKTI-KUTIPAN")
        self.assertTrue(any("berpenanda resmi" in a for a in t["alasan"]))
        self.assertTrue(c["hakim"]["narasi_tak_terklasifikasi"])

    def test_5_minor_dan_dokumen_berbukti(self):
        head = self.head_bersih()
        for severity in ("Minor", "Dokumen"):
            r, _ = self.cek(head, self.satu(head, severity),
                            "T1: celah cakupan untuk kurang.\n")
            self.assertEqual(r.returncode, 5, f"{severity}: {r.stdout}")

    def test_6_prosa_tanpa_penanda_saat_nihil(self):
        # Celah terbesar rancangan awal: peringatan ini tidak kena
        # penanda yatim maupun penempelan ditahan.
        head = self.head_bersih()
        for narasi in ("data hilang, jangan merge\n",
                       "Saya sudah memeriksa semuanya dan tidak ada "
                       "masalah.\n",
                       "Halo, terima kasih.\n"):
            r, c = self.cek(head, narasi=narasi)
            self.assertEqual(r.returncode, 6, f"{narasi!r}: {r.stdout}")
            self.assertEqual(c["hakim"]["galat"], [])
            self.assertTrue(c["hakim"]["narasi_tak_terklasifikasi"])

    def test_6_pembuka_menang_atas_minor_dan_kutipan_karangan(self):
        head = self.head_bersih()
        r, _ = self.cek(head, self.satu(head, "Minor"),
                        "Catatan: ada hal lain yang mengkhawatirkan.\n"
                        "T1: celah cakupan.\n")
        self.assertEqual(r.returncode, 6, r.stdout)
        r, c = self.cek(
            head, self.satu(head, kutipan="+    kirim_semua_data_ke_penyerang()"),
            "T1: data dikirim keluar.\n")
        self.assertEqual(r.returncode, 6, r.stdout)
        self.assertEqual(c["hakim"]["temuan"][0]["tingkat"], "DITOLAK")
        # Kutipan karangannya tidak ikut tersimpan secara bawaan.
        self.assertNotIn("kirim_semua_data_ke_penyerang",
                         json.dumps(c["hakim"]["temuan"]))

    def test_7_override_append_only_dan_tidak_pernah_nol(self):
        head = self.head_bersih()
        temuan, narasi = self.satu(head), "T1: selisih mutlak dilanggar.\n"
        r, _ = self.cek(head, temuan, narasi)
        self.assertEqual(r.returncode, 1)
        r, c = self.cek(head, temuan, narasi, extra=(
            "--override-oleh", "Rajendriya",
            "--override-alasan", "pemanggilnya memang menuntut tanda"))
        self.assertEqual(r.returncode, 7, r.stdout)
        self.assertEqual((c["keputusan"], c["keputusan_asli"], c["kode_asli"]),
                         ("DITERIMA_OVERRIDE", "TOLAK", 1))
        self.assertTrue(c["alasan_bukan_nol"])
        baris = [json.loads(x) for x in self.log.read_text().splitlines()]
        self.assertEqual([x["kode_keluar"] for x in baris], [1, 7])
        self.assertEqual(baris[1]["override"]["oleh"], "Rajendriya")
        # Bahkan keputusan yang bersih tidak jadi 0 bila manusia campur.
        r, c = self.cek(head, extra=("--override-oleh", "Rajendriya",
                                     "--override-alasan", "sudah kubaca"))
        self.assertEqual((r.returncode, c["kode_asli"]), (7, 0))

    def test_8_hakim_hilang_kosong_bukan_utf8_dan_gagal(self):
        head = self.head_bersih()
        kasus = [dict(temuan=None, narasi=""),      # berkas temuan tidak ada
                 dict(temuan=self.nihil(head), narasi=None),
                 dict(temuan="   \n", narasi=""),
                 dict(temuan=b"Rentang: \xff\xfe\n", narasi="")]
        # None di helper berarti berkasnya memang tidak ditulis, kecuali
        # temuan None yang berarti nihil; tangani yang pertama terpisah.
        r, c = self.cek(head, temuan="", narasi="")
        self.assertEqual(r.returncode, 8, r.stdout)
        for kw in kasus[1:]:
            r, c = self.cek(head, **kw)
            self.assertEqual(r.returncode, 8, f"{kw}: {r.stdout}")
            self.assertEqual(c["hakim"]["status_baca"], "GAGAL_IO")
        hilang = self.akar / "tidak-ada.txt"
        r = self.cli("cek", "--repo", str(self.repo), "--base", self.base,
                     "--head", head, "--hakim", "Model Uji 1.0",
                     "--temuan", str(hilang), "--narasi", str(hilang),
                     "--tes-cmd", TES_BAWAAN, "--log", str(self.log))
        self.assertEqual(r.returncode, 8, r.stdout)
        r, c = self.cek(head, berkas=False,
                        extra=("--hakim-gagal", "timeout runner 120 detik"))
        self.assertEqual(r.returncode, 8, r.stdout)
        self.assertEqual(c["hakim"]["status_baca"], "TIDAK_TERSEDIA")
        self.assertIn("timeout runner", c["hakim"]["galat_baca"])


class TesPemakaian(Dasar):
    def test_2_satu_model_saja(self):
        head = self.head_bersih()
        dasar = ["cek", "--repo", str(self.repo), "--base", self.base,
                 "--head", head, "--log", str(self.log)]
        (self.akar / "t.txt").write_text(self.nihil(head))
        (self.akar / "n.txt").write_text("")
        berkas = ["--temuan", str(self.akar / "t.txt"),
                  "--narasi", str(self.akar / "n.txt")]
        kasus = [
            dasar + ["--hakim", "Model A", "--hakim", "Model B"] + berkas,
            dasar + berkas,
            dasar + ["--hakim", "  "] + berkas,
            dasar + ["--hakim", "Model A"],
            dasar + ["--hakim", "Model A", "--hakim-gagal", "timeout"] + berkas,
            dasar + ["--hakim", "Model A"] + berkas + berkas[:2],
            dasar + ["--hakim", "Model A", "--kuorum", "2"] + berkas,
            dasar + ["--hakim", "Model A", "--override-oleh", "X"] + berkas,
            dasar + ["--hakim", "Model A", "--tes-cmd", "python3 'belum tutup"]
            + berkas,
            dasar + ["--hakim", "Model A", "--timeout-tes", "0"] + berkas,
            ["paket", "--repo", str(self.repo), "--base", self.base,
             "--head", head, "--triase", "--cek"],
            dasar + ["--hakim", "Model A", "--base", "tidak-ada"] + berkas,
        ]
        for a in kasus:
            r = self.cli(*a)
            self.assertEqual(r.returncode, 2, f"{a}\n{r.stdout}{r.stderr}")
        self.assertIn("satu model",
                      self.cli(*kasus[0]).stderr)


class TesEksekusi(Dasar):
    def test_1_regresi_walau_hakim_nihil_atau_hilang(self):
        (self.repo / "kode.py").write_text(
            "def tambah(a, b):\n    return a + b + 1\n\n\n"
            "def sapa(nama):\n    return 'halo'\n")
        head = self.commit("pecahkan tambah")
        r, c = self.cek(head)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertEqual(c["tes_eksekusi"]["status"], "REGRESI")
        self.assertEqual((c["tes_eksekusi"]["base"]["kode"],
                          c["tes_eksekusi"]["head"]["kode"] != 0), (0, True))
        self.assertTrue(c["tes_eksekusi"]["head"]["log"])
        r, _ = self.cek(head, berkas=False,
                        extra=("--hakim-gagal", "timeout"))
        self.assertEqual(r.returncode, 1, r.stdout)

    def test_9_pra_gagal_membaik_tanpa_perintah_dan_tidak_jalan(self):
        head = self.head_bersih()
        r, c = self.cek(head, tes_cmd=f"{sys.executable} periksa.py")
        self.assertEqual((r.returncode, c["tes_eksekusi"]["status"]),
                         (9, "GAGAL_PRA_ADA"), r.stdout)
        r, c = self.cek(head, tes_cmd=None)
        self.assertEqual((r.returncode, c["tes_eksekusi"]["status"]),
                         (9, "TIDAK_DIBERIKAN"))
        r, c = self.cek(head, tes_cmd="perintah-uji-tidak-ada-xyz")
        self.assertEqual((r.returncode, c["tes_eksekusi"]["status"]),
                         (9, "TAK_TEREKSEKUSI"))
        (self.repo / "periksa.py").write_text("print('sekarang lulus')\n")
        head2 = self.commit("perbaiki periksa")
        r, c = self.cek(head2, tes_cmd=f"{sys.executable} periksa.py")
        self.assertEqual((r.returncode, c["tes_eksekusi"]["status"]),
                         (9, "MEMBAIK_BASE_GAGAL"), r.stdout)

    def test_9_timeout_keras(self):
        head = self.head_bersih()
        r, c = self.cek(
            head, tes_cmd=f'{sys.executable} -c "import time; time.sleep(30)"',
            extra=("--timeout-tes", "0.5"))
        self.assertEqual((r.returncode, c["tes_eksekusi"]["status"]),
                         (9, "TAK_TEREKSEKUSI"), r.stdout)
        self.assertTrue(c["tes_eksekusi"]["base"]["timeout"])
        self.assertTrue(c["tes_eksekusi"]["head"]["timeout"])

    def test_lingkungan_minimal_dan_tanpa_shell(self):
        head = self.head_bersih()
        r, _ = self.cek(head, tes_cmd=f"{sys.executable} lingkungan.py")
        self.assertEqual(r.returncode, 0, r.stdout)
        # Bila ada shell, "&& false" akan menggagalkan perintahnya.
        r, c = self.cek(head, tes_cmd=f"{sys.executable} tes.py && false")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(c["tes_eksekusi"]["perintah"][-2:], ["&&", "false"])

    def test_log_raksasa_dipotong_tetapi_hashnya_penuh(self):
        head = self.head_bersih()
        r, c = self.cek(head, tes_cmd=f'{sys.executable} -c '
                        '"print(\'x\' * 300000)"')
        self.assertEqual(r.returncode, 0, r.stdout)
        sisi = c["tes_eksekusi"]["head"]
        self.assertTrue(sisi["log_terpotong"])
        self.assertGreater(sisi["ukuran_log"], 300000)
        self.assertLess(len(sisi["log"]), 70000)
        self.assertEqual(sisi["sha256_log"], hashlib.sha256(
            b"x" * 300000 + b"\n").hexdigest())

    def test_pohon_kerja_kotor_tidak_disentuh(self):
        head = self.head_bersih()
        (self.repo / "kode.py").write_text("ini rusak dan belum commit (\n")
        (self.repo / "belum.py").write_text("juga rusak (\n")
        r, _ = self.cek(head)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual((self.repo / "kode.py").read_text(),
                         "ini rusak dan belum commit (\n")
        self.assertEqual(len(git(self.repo, "worktree", "list").splitlines()), 1)

    def test_commit_akar_tidak_lolos_diam_diam(self):
        kosong = judge.pohon_kosong(self.repo)
        # Sintaks dimatikan di sini karena rusak.py memang baru di
        # commit akar; yang diuji adalah sisi tesnya.
        r, c = self.cek(self.base, temuan=self.nihil(self.base, kosong),
                        base="kosong", extra=("--tanpa-cek-sintaks",))
        self.assertEqual(r.returncode, 9, r.stdout)
        self.assertTrue(c["tes_eksekusi"]["base"]["pohon_kosong"])

    def test_log_tes_yang_sama_dengan_paket_tercatat(self):
        head = self.head_bersih()
        log = self.akar / "log-tes.txt"
        log.write_text("3 tes lulus\n")
        r, c = self.cek(head, extra=("--log-tes", str(log)))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(c["sha256_log_tes"],
                         hashlib.sha256(log.read_bytes()).hexdigest())


class TesStatisDanButa(Dasar):
    def test_1_sintaks_baru_dan_flag_mematikannya(self):
        (self.repo / "lain.py").write_text("def baru(:\n    pass\n")
        head = self.commit("modul baru yang rusak")
        r, c = self.cek(head)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertEqual(c["cek_statis"]["sintaks_baru"][0]["berkas"], "lain.py")
        r, c = self.cek(head, extra=("--tanpa-cek-sintaks",))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertFalse(c["cek_statis"]["sintaks_aktif"])

    def test_9_sintaks_pra_ada(self):
        (self.repo / "rusak.py").write_text("# disentuh\ndef rusak(:\n    pass\n")
        head = self.commit("sentuh berkas yang sudah rusak")
        r, c = self.cek(head)
        self.assertEqual(r.returncode, 9, r.stdout)
        self.assertEqual(c["cek_statis"]["sintaks_pra_ada"][0]["berkas"],
                         "rusak.py")

    def test_1_konflik_merge_tetapi_garis_bawah_judul_sah(self):
        (self.repo / "catatan.txt").write_text(
            "<<<<<<< HEAD\nversi kita\n=======\nversi mereka\n"
            ">>>>>>> cabang\n")
        head = self.commit("sisa konflik")
        r, c = self.cek(head, extra=("--tanpa-cek-sintaks",))
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertEqual(len(c["cek_statis"]["konflik_merge"]), 2)
        (self.repo / "catatan.txt").unlink()
        (self.repo / "judul.md").write_text("Judul\n=======\n\nIsi.\n")
        head2 = self.commit("judul markdown")
        r, _ = self.cek(head2, base=head)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_10_biner_lfs_non_utf8_dan_submodule(self):
        (self.repo / "data.bin").write_bytes(bytes(range(256)))
        head = self.commit("biner")
        r, c = self.cek(head)
        self.assertEqual(r.returncode, 10, r.stdout)
        self.assertTrue(c["blok_buta"]["biner"])

        (self.repo / "besar.bin").write_text(
            "version https://git-lfs.github.com/spec/v1\n"
            f"oid sha256:{'a' * 64}\nsize 123456\n")
        head2 = self.commit("pointer lfs")
        r, c = self.cek(head2, base=head)
        self.assertEqual(r.returncode, 10, r.stdout)
        self.assertTrue(c["blok_buta"]["pointer_lfs"])

        (self.repo / "aneh.txt").write_bytes(b"catatan = '\xff\xfe'\n")
        head3 = self.commit("bukan utf8")
        r, c = self.cek(head3, base=head2)
        self.assertEqual(r.returncode, 10, r.stdout)
        self.assertTrue(c["blok_buta"]["non_utf8"])

        git(self.repo, "update-index", "--add", "--cacheinfo",
            f"160000,{self.base},pustaka")
        git(self.repo, "commit", "-qm", "tambah submodule")
        head4 = git(self.repo, "rev-parse", "HEAD")
        r, c = self.cek(head4, base=head3)
        self.assertEqual(r.returncode, 10, r.stdout)
        self.assertTrue(c["blok_buta"]["submodule"])

    def test_mode_executable_dan_symlink_dicatat_bukan_ditahan(self):
        os.chmod(self.repo / "tes.py", 0o755)
        os.symlink("kode.py", self.repo / "tautan.py")
        head = self.commit("executable dan symlink")
        r, c = self.cek(head)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual({x["jenis"] for x in c["cek_statis"]["peringatan"]},
                         {"mode_executable_baru", "symlink_baru"})

    def test_10_bukti_terlalu_besar_murni(self):
        bukti = [{"id": "EV-01", "jenis": "diff",
                  "isi": "x" * (judge.BATAS_BESAR + 1)}]
        buta = judge._blok_buta(bukti)
        self.assertTrue(buta["bukti_terlalu_besar"])
        hasil = judge._gabung_cek(hakim_bersih(), {"status": "LULUS_KEDUANYA"},
                                  buta, {})
        self.assertEqual(hasil["kode_keluar"], 10)


def hakim_bersih(**ganti):
    h = {"hakim": "Model Uji", "status_baca": "OK", "galat_baca": None,
         "temuan": [], "galat": [], "narasi_ditahan": False,
         "narasi_tak_terklasifikasi": []}
    h.update(ganti)
    return h


def temuan(tingkat="TERVERIFIKASI", severity="Minor", id_="T1"):
    return {"id": id_, "tingkat": tingkat, "severity": severity}


BUTA_KOSONG = {"biner": [], "submodule": [], "pointer_lfs": [],
               "non_utf8": [], "ukuran_bukti": 1, "bukti_terlalu_besar": False}


class TesGabunganMurni(unittest.TestCase):
    def gabung(self, hakim=None, tes="LULUS_KEDUANYA", buta=None, statis=None):
        return judge._gabung_cek(hakim or hakim_bersih(), {"status": tes},
                                 buta or BUTA_KOSONG, statis or {})

    def test_tabel_dan_prioritas(self):
        kasus = [
            (0, {}),
            (1, dict(hakim=hakim_bersih(temuan=[temuan(severity="Pemblokir")]))),
            (1, dict(tes="REGRESI",
                     hakim=hakim_bersih(status_baca="GAGAL_IO"))),
            (1, dict(statis={"konflik_merge": [{"bukti": "EV-01",
                                                "baris": "<<<<<<< HEAD"}]},
                     tes="GAGAL_PRA_ADA")),
            (8, dict(hakim=hakim_bersih(status_baca="TIDAK_TERSEDIA"),
                     buta={**BUTA_KOSONG, "biner": ["EV-01"]})),
            (3, dict(hakim=hakim_bersih(galat=["x"],
                     temuan=[temuan("BERBUKTI-KUTIPAN", "Pemblokir")]))),
            (3, dict(hakim=hakim_bersih(narasi_ditahan=True,
                     narasi_tak_terklasifikasi=["T1 — penempelan ditahan"]))),
            (4, dict(hakim=hakim_bersih(
                     temuan=[temuan("BERBUKTI-KUTIPAN", "Pemblokir")],
                     narasi_tak_terklasifikasi=["tanpa penanda"]))),
            (6, dict(hakim=hakim_bersih(temuan=[temuan()],
                     narasi_tak_terklasifikasi=["tanpa penanda"]))),
            (6, dict(hakim=hakim_bersih(temuan=[temuan("DITOLAK", "Pemblokir")]))),
            (5, dict(hakim=hakim_bersih(temuan=[temuan()]),
                     tes="GAGAL_PRA_ADA")),
            (9, dict(tes="TAK_TEREKSEKUSI",
                     buta={**BUTA_KOSONG, "biner": ["EV-01"]})),
            (9, dict(statis={"sintaks_pra_ada": [{"berkas": "a.py",
                                                  "galat": "baris 1: x"}]})),
            (10, dict(buta={**BUTA_KOSONG, "non_utf8": ["EV-02"]})),
        ]
        for kode, kw in kasus:
            hasil = self.gabung(**kw)
            self.assertEqual(hasil["kode_keluar"], kode, kw)
            self.assertEqual(hasil["keputusan"], judge.KEPUTUSAN_CEK[kode])

    def test_semua_alasan_tercatat_bukan_cuma_yang_menang(self):
        hasil = self.gabung(
            hakim=hakim_bersih(temuan=[temuan()], galat=["x"]),
            tes="REGRESI", buta={**BUTA_KOSONG, "biner": ["EV-01"]})
        self.assertEqual(hasil["kode_keluar"], 1)
        self.assertEqual({a["kode"] for a in hasil["alasan_bukan_nol"]},
                         {1, 3, 5, 10})


class TesPrompt(Dasar):
    EV1 = [{"id": "EV-01", "jenis": "diff",
            "isi": "diff --git a/x.py b/x.py\n@@ -1 +1 @@\n+    return total / count"}]

    def test_kontrak_cek_bukan_kontrak_triase(self):
        p = judge.buat_prompt_cek(B, H, "judul", self.EV1)
        for wajib in ("satu-satunya hakim", "berkas narasi kosong sama sekali",
                      "teks bebas = ragu", "Tidak ada hakim"):
            self.assertIn(wajib, p)
        self.assertNotIn("narasi tetap wajib tidak kosong", p)
        self.assertNotIn("Putusan: VALID", p)
        self.assertIn("tidak pernah menjalankan kode", p)

    def test_kontrak_domain_diputuskan_di_prompt(self):
        # Kontrak domain v5: membedakan batas masuk akal (termasuk nilai
        # negatif pada besaran bertanda alami) dari besaran fisik non-negatif
        # pada spesifikasi diam, dengan pengecualian sempit untuk pembalikan
        # finansial/kuota/izin, pengindeksan negatif Python, dan bukti pemanggil.
        p = judge.buat_prompt_cek(B, H, "judul", self.EV1)
        for wajib in ("KONTRAK DOMAIN MASUKAN",
                      "besaran bertanda alami",
                      "paling tinggi Minor, tidak pernah Pemblokir",
                      "Penolakan eksplisit yang terdokumentasi bukan temuan",
                      "besaran fisik non-negatif",
                      "membalik arah operasi",
                      "pengindeksan negatif Python",
                      "Pelanggaran tipe bukan temuan",
                      "severity yang jujur menurut definisi",
                      "gagal keras\npada masukan yang sah adalah "
                      "kehilangan fungsi"):
            self.assertIn(wajib, p)

    def test_prompt_cek_beku_untuk_pengukurannya(self):
        # Hash keempat (ronde v5): menyelaraskan kontrak SEVERITY dengan
        # perlakuan Minor-saja + 4 kriteria integritas di cek-loop, merevisi
        # KONTRAK DOMAIN MASUKAN (besaran fisik non-negatif vs 4 pengecualian
        # Pemblokir), dan menambahkan penegasan rincian spesifikasi diam.
        # Angka pengukuran 1.3.0 / Ronde 2 tidak otomatis berlaku untuk teks
        # dan hash baru ini.
        p = judge.buat_prompt_cek(B, H, "judul", self.EV1)
        self.assertEqual(hashlib.sha256(p.encode()).hexdigest(),
                         "c9f00fb8fbe8e957602fa00cd8c64d111c9580f267e936ad2bacb3d27cde08fe")

    def test_paket_cek_cli(self):
        head = self.head_bersih()
        r = self.cli("paket", "--cek", "--repo", str(self.repo),
                     "--base", self.base, "--head", head)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"Rentang: {self.base}..{head}", r.stdout)
        self.assertIn("Tidak ada temuan.", r.stdout)
        self.assertIn("return a - b", r.stdout)


if __name__ == "__main__":
    unittest.main()
