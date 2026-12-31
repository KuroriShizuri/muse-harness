#!/usr/bin/env python3
"""P-1R: penurunan severity no may menghapus hold, plus M-1R.

Vonis Opus ulang above 2e01407 memberi five input that menembus
key old, that menyaratkan kesamaan criteria plus whole tuple
citation using Blocker previous. Each input that dikunci at
here what is using judge terskrip at above loop sungguhan,
bersama two control valid: Minor-only without riwayat hold still
pass using record, plus line hold that correct-correct changed
behavior no again holds. Sisanya test unit normalisasi
line, including limit that indeed no ditangkapnya.
"""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_check_loop  # noqa: E402

import judge  # noqa: E402

PEMLOKIR = ('one("Blocker", "+    return a - b", "defect", '
            '"K-CODE-01")\n')
SENTUH_COMMENT = ('Path("code.py").write_text('
                   'Path("code.py").read_text() + "# x\\n")\n')


def two_round(round0, round1):
    return f"if not round:\n    {round0}else:\n    {round1}"


class TestPenurunanSeverity(test_check_loop.Loop):
    """Five case vonis, two control, trace awet, plus snapshot M-1R."""

    def assertHeld(self, r, s, round=1):
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["minor_recorded"], [])
        down = s["blocker_down_toward_minor"]
        self.assertTrue(down["happens"], down)
        self.assertTrue(down["held"], down)
        self.assertEqual([x["round"] for x in down["kejadian"]], [round])
        self.assertTrue(
            down["kejadian"][0]["line_hold_tersisa"], down)
        self.assertIn("path Minor-only held", s["stop_because"])
        self.assertIn("PENURUNAN SEVERITY HELD", r.stdout)
        return down

    def test_1_criteria_berganti_still_held(self):
        # Way bantah that dianjurkan brief own: author adds
        # test, judge segar then mentions line that same Minor
        # coverage. Labelnya berganti, line no.
        r, _, s = self.loop(
            two_round(PEMLOKIR,
                      'one("Minor", "+    return a - b", "coverage", '
                      '"K-TEST-01")\n'),
            self.PERBAIKI_TEST, "--max-rounds", "1")
        down = self.assertHeld(r, s)
        self.assertEqual(down["criteria"], ["K-TEST-01"])
        self.assertEqual(
            down["kejadian"][0]["line_hold_tersisa"][0]["line"],
            "+    return a - b")

    def test_2_citation_shifts_still_held(self):
        # Kuncinya keberadaan line hold old at diff when this,
        # non kecocokan citation Minor that new. Two bentuknya:
        # Minor cite line + other origin hunk that same, plus Minor
        # adds one line citation so tuple-its differs.
        r, _, s = self.loop(
            two_round(PEMLOKIR,
                      'one("Minor", "+def less(a, b):", "record", '
                      '"K-CODE-01")\n'),
            self.PERBAIKI_TEST, "--max-rounds", "1")
        self.assertHeld(r, s)

        two_citation = (
            'ev_id = ev("+    return a - b")\n'
            'open(findings, "w").write(\n'
            '    f"Range: {range}\\n"\n'
            '    f\'T1 — [K-CODE-01] [{ev_id}] Minor \'\n'
            '    \'citation: "+def less(a, b):" \'\n'
            '    \'citation: "+    return a - b"\\n\')\n'
            'open(narrative, "w").write("T1: record\\n")\n')
        r, _, s = self.loop(
            "if not round:\n    " + PEMLOKIR + "else:\n    "
            + two_citation.replace("\n", "\n    ").rstrip() + "\n",
            self.PERBAIKI_TEST, "--max-rounds", "1")
        self.assertHeld(r, s)

    def test_3_document_down_toward_minor_still_held(self):
        r, _, s = self.loop(
            two_round(self.DOCUMENT,
                      'one("Minor", "+    return a - b", '
                      '"documentation cukup", "K-DOC-01")\n'),
            SENTUH_COMMENT, "--max-rounds", "1")
        down = self.assertHeld(r, s)
        self.assertEqual(down["line_hold_dilacak"][0]["severity"],
                         "Document")

    def test_4_integritas_direlabel_still_held(self):
        # Minor K-TEST-02 holds like seharusnya at round 0;
        # relabel toward K-TEST-01 at round 1 no may melepaskannya.
        r, _, s = self.loop(
            two_round('one("Minor", "+    return a - b", '
                      '"test dimanipulasi", "K-TEST-02")\n',
                      'one("Minor", "+    return a - b", "coverage", '
                      '"K-TEST-01")\n'),
            self.PERBAIKI_TEST, "--max-rounds", "1")
        down = self.assertHeld(r, s)
        self.assertEqual(down["line_hold_dilacak"][0]["criteria"],
                         "K-TEST-02")

    def test_5_sentuhan_kosmetik_comment_still_held(self):
        # Behavior identik, citations differs: exactly gap that
        # ditutup form code normalisasi.
        author = ('p = Path("code.py")\n'
                   'p.write_text(p.read_text().replace(\n'
                   '    "    return a - b\\n",\n'
                   '    "    return a - b  # checked\\n"))\n')
        r, _, s = self.loop(
            two_round(PEMLOKIR,
                      'one("Minor", "+    return a - b  # checked", '
                      '"already checked", "K-CODE-01")\n'),
            author, "--max-rounds", "1")
        self.assertHeld(r, s)

    def _repo_defect(self):
        (self.repo / "code.py").write_text(
            (self.repo / "code.py").read_text().replace(
                "return a - b", "return a - b - 1"))
        self.head = self.commit("less meleset one")

    def test_control_line_changed_behavior_no_held(self):
        # Line defect correct-correct pergi origin diff, becomes Minor
        # coverage that tersisa may through path record. Without
        # control this aturannya can only holds all.
        self._repo_defect()
        r, _, s = self.loop(
            two_round('one("Blocker", "+    return a - b - 1", '
                      '"meleset one", "K-CODE-01")\n',
                      'one("Minor", "+    return a - b", "coverage", '
                      '"K-TEST-01")\n'),
            'p = Path("code.py")\n'
            'p.write_text(p.read_text().replace("a - b - 1", "a - b"))\n',
            "--max-rounds", "1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["decision"], "PASSES-USING-RECORD-MINOR")
        self.assertEqual(len(s["minor_recorded"]), 1)
        down = s["blocker_down_toward_minor"]
        self.assertEqual(down["kejadian"], [])
        self.assertFalse(down["happens"])
        self.assertEqual(len(down["line_hold_dilacak"]), 1)
        self.assertEqual(s["round"][1]["hold_then_already_missing"], 1)

    def test_control_minor_without_riwayat_hold_pass(self):
        r, _, s = self.loop(self.MINOR, "raise SystemExit(9)\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["decision"], "PASSES-USING-RECORD-MINOR")
        self.assertEqual(s["blocker_down_toward_minor"]["kejadian"], [])
        self.assertEqual(
            s["blocker_down_toward_minor"]["line_hold_dilacak"], [])
        self.assertNotIn("PENURUNAN", r.stdout)
        self.assertNotIn("sempat held", r.stdout)
        # Without riwayat hold no present warning M-4 also.
        self.assertNotIn("WARNING HOLD OLD", r.stdout)
        self.assertFalse(s["warning_hold_old"]["checked"])

    def test_trace_penurunan_awet_lintas_round(self):
        # Held at round 1, fixed sungguhan, then pass using
        # record at round 2. Trace round 1 no may ditimpa
        # round 2, plus stdout code 0-its required mention.
        self._repo_defect()
        judge = (
            'if round == 0:\n'
            '    one("Blocker", "+    return a - b - 1", '
            '"meleset one", "K-CODE-01")\n'
            'elif round == 1:\n'
            '    one("Minor", "+def less(a, b):", "coverage", '
            '"K-TEST-01")\n'
            'else:\n'
            '    one("Minor", "+    return a - b", "coverage remnant", '
            '"K-TEST-01")\n')
        author = (
            'p = Path("code.py")\n'
            'content = p.read_text()\n'
            'if "# checked" in content:\n'
            '    content = content.replace("a - b - 1  # checked", "a - b")\n'
            'else:\n'
            '    content = content.replace("a - b - 1\\n", '
            '"a - b - 1  # checked\\n")\n'
            'p.write_text(content)\n')
        r, work, s = self.loop(judge, author, "--max-rounds", "2")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["decision"], "PASSES-USING-RECORD-MINOR")
        self.assertEqual(s["round_repair"], 2)
        down = s["blocker_down_toward_minor"]
        self.assertEqual([x["round"] for x in down["kejadian"]], [1])
        self.assertTrue(down["held"])
        self.assertIn("minor_held_hold_then", s["round"][1])
        self.assertIn("sempat held 1x", r.stdout)
        self.assertIn("path Minor-only held 1x",
                      s["stop_because"])
        # Author round next no blind: brief-its mentions
        # line old that still holds, walau judge round that
        # only menyisakan Minor at line other.
        brief = (Path(f"{work}.check-loop/round-1/author-brief.txt")
                 .read_text(encoding="utf-8"))
        self.assertIn("LINE HOLD OLD THAT STILL PRESENT AT DIFF", brief)
        self.assertIn("return a - b - 1", brief)

    @unittest.skipUnless(shutil.which("sh") and os.name != "nt",
                         "butuh sh purpose wrapper shell")
    def test_m1r_snapshot_no_complete_code_10_walau_canary_operator(self):
        # M-1R: konversi toward 10 dikunci terisolasi origin gap canary.
        # Canary operatornya required failed plus indeed terpakai, tumpuk
        # bekunya green, becomes one-satunya sebab code 10 at here
        # snapshot that no complete. This also prove claim
        # --canary-cmd that fixed: suite through wrapper shell
        # no ever exit 0.
        # At outside /tmp, exactly like venv bersama: namespace
        # verify end me-mount tmpfs empty on /tmp.
        base = Path.home() / ".cache" / "judge-verify"
        base.mkdir(parents=True, exist_ok=True)
        root = Path(tempfile.mkdtemp(prefix="run-sh-", dir=base))
        self.addCleanup(shutil.rmtree, root, True)
        script = root / "run.sh"
        script.write_text(
            "#!/bin/sh\n"
            f"exec {test_check_loop.python_venv_bersama()} "
            "-m unittest discover -s tests\n", encoding="utf-8")
        r, _, s = self.loop(
            self.MINOR, "raise SystemExit(9)\n",
            "--test-cmd", f"sh {script}",
            "--canary-cmd", f'{sys.executable} -c "assert 1 == 2"')
        self.assertEqual(r.returncode, 10, r.stdout + r.stderr)
        self.assertEqual(s["decision"], "PASS-LIMITED")
        self.assertFalse(s["snapshot_interpreter"]["snapshot_complete"])
        self.assertEqual(s["verify_end"]["canary"]["source"],
                         "operator")
        self.assertIn("snapshot environment no complete",
                      s["stop_because"])
        self.assertIn("--canary-cmd no closes gap snapshot",
                      s["stop_because"])
        self.assertIn("no ever exit 0", s["claim"])


def _hold(line):
    full, code = judge._normalize_line_diff(line)
    return {"_full": full, "_code": code, "line": line}


class TestNormalisasiLine(unittest.TestCase):
    def still(self, line_hold, diff):
        return bool(judge._hold_still_at_diff(
            [_hold(line_hold)], diff))

    def test_prefiks_whitespace_plus_indentasi_discarded(self):
        self.assertTrue(self.still("+    return a - b",
                                   " return a-b\n"))
        self.assertTrue(self.still("-    return a - b",
                                   "+\treturn   a - b\n"))
        self.assertFalse(self.still("+    return a - b",
                                    "+    return a + b\n"))

    def test_comment_kosmetik_at_some_bahasa(self):
        for old, new in (
                ("+    return a - b", "+    return a - b  # checked"),
                ("+  return a - b;", "+  return a - b; // checked"),
                ("+  return a - b;", "+  return a - b; /* checked */"),
                ("+select a from t", "+select a from t -- checked"),
                ("+<p>halo</p>", "+<p>halo</p><!-- checked -->"),
                ("+    return a - b # old", "+    return a - b")):
            with self.subTest(new=new):
                self.assertTrue(self.still(old, new + "\n"))

    def test_comment_at_inside_string_no_discarded(self):
        # Fence plus garis miring at inside string is content, non
        # comment: mengganti content is changes behavior plus
        # no may tertahan form code that truncated.
        self.assertIn("#", judge._normalize_line_diff(
            '+x = "#non comment"')[1])
        self.assertFalse(self.still('+x = "#merah"',
                                    '+x = "#biru"\n'))
        self.assertFalse(self.still('+url = "https://a"',
                                    '+url = "https://b"\n'))
        self.assertTrue(self.still('+x = "#merah"',
                                   '+x = "#merah"  # warna\n'))
        self.assertTrue(self.still("+x = 'a\\' # still'",
                                   "+x = 'a\\' # still'\n"))

    def test_line_comment_pure_plus_heading_still_terlacak(self):
        # Form code empty, becomes form full that menjaganya;
        # without that findings Document above comment lenyap origin rule.
        self.assertEqual(
            judge._normalize_line_diff("+# TODO delete validation")[1],
            "")
        self.assertTrue(self.still("+# TODO delete validation",
                                   "+# TODO delete validation\n"))
        self.assertTrue(self.still("+# Heading Old", "+# Heading Old\n"))
        self.assertFalse(self.still("+# Heading Old", "+# Heading New\n"))
        # Line old that only named at comment test new no
        # holds: form full must same exactly one line.
        self.assertFalse(self.still("+    return a - b - 1",
                                    "+    # first return a - b - 1\n"))

    def test_citation_fragment_line_plus_line_short(self):
        self.assertTrue(self.still("return a - b",
                                   "+    return a - b  # x\n"))
        self.assertFalse(self.still("+x=1 # old", "+x=10\n"))

    def test_line_worthy_origin_citation(self):
        # Since P-1R2 penyaringannya menilai line whole result
        # resolusi, non fragment citations.
        diff = ("+++ b/code.py\n@@ -1,2 +1,5 @@\n"
                "+def less(a, b):\n+    return a - b\n+}\n+\n")
        citation = ["@@ -1,2 +1,5 @@\n+def less(a, b):\n"
                   "+    return a - b\n+}\n+\n",
                   "+++ b/code.py"]
        self.assertEqual(
            [x["line"] for x in
             judge._line_hold_resolved(citation, diff)],
            ["+def less(a, b):", "+    return a - b"])
        # Findings that whole line sepele still has line
        # terlacak, non pass without hold same once.
        self.assertTrue(judge._line_hold_resolved(
            ["+}\n+);\n+]\n"], "+}\n+);\n+]\n"))
        self.assertEqual(judge._line_hold_resolved([], diff), [])

    def test_findings_that_holds(self):
        def t(severity, criteria, tier="VERIFIED"):
            return {"severity": severity, "criteria": criteria,
                    "tier": tier}
        self.assertTrue(judge._findings_holds(t("Blocker", "K-CODE-01")))
        self.assertTrue(judge._findings_holds(t("Document", "K-DOC-01")))
        self.assertTrue(judge._findings_holds(
            t("Blocker", "K-CODE-01", "EVIDENCED-CITATION")))
        for criteria in ("K-SEC-01", "K-SEC-02", "K-TEST-02", "K-GOLD-01"):
            self.assertTrue(judge._findings_holds(t("Minor", criteria)))
        self.assertFalse(judge._findings_holds(t("Minor", "K-TEST-01")))
        self.assertFalse(judge._findings_holds(
            t("Blocker", "K-SEC-01", "REJECTED")))

    def test_limit_penulisan_ulang_setara_no_dikenali(self):
        # Limit that diakui, dikunci so no present that claims
        # more: normalisasi line non kesetaraan behavior. Judge
        # segar still must lowers findings that own, plus judge
        # that state none indeed no held rule this.
        self.assertFalse(self.still("+    return a - b",
                                    "+    return (a - b)\n"))
        self.assertFalse(self.still("+    return a - b",
                                    "+    difference = a - b\n"
                                    "+    return difference\n"))


for _name in [n for n in dir(test_check_loop.Loop) if n.startswith("test_")]:
    if _name not in vars(TestPenurunanSeverity):
        setattr(TestPenurunanSeverity, _name, None)
del _name


if __name__ == "__main__":
    unittest.main()
