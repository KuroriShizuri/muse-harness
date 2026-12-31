#!/usr/bin/env python3
"""P-1R2: citation fragment line dilacak through line diff utuhnya.

Vonis Opus above v5b shows pelacakan P-1R still
menormalisasi potongannya own, becomes fragment short,
berprefiks -/+/spasi, plus fragment comment alternatively heading Markdown
dilacak without ever can matches: penahannya lepas walau line
no changed, bahkan more longgar daripada key old 2e01407
purpose citation that exactly same. Citation "x < 0" plus "- 1"
sendirian indeed at below MIN_CITATION plus rejected, becomes form
that correct-correct can enter loop is fragment that like
one line citation multi-line that tetangganya kemudian
changed; test loop at here use form that what is, plus
fragment telanjangnya dikunci at test unit resolusi. Sisanya
citation ambiguous, key old, plus M-4: each code 0 that has
riwayat hold meninggalkan warning, including judge none.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_check_loop  # noqa: E402

import judge  # noqa: E402

# one() default no can cite multi-line: evidence at prompt
# berprefiks "| " per line, becomes citation verbatimnya no present
# at there plus ev() failed. Jangkarnya one fragment that indeed
# visible, citations written raw using escape \n.
PENOLONG = (
    'def one_raw(severity, jangkar, raw, text, criteria):\n'
    '    open(findings, "w", encoding="utf-8").write(\n'
    '        f"Range: {range}\\nT1 — [{criteria}] "\n'
    '        f"[{ev(jangkar)}] {severity} "\n'
    '        \'citation: "\' + raw + \'"\\n\')\n'
    '    open(narrative, "w", encoding="utf-8").write(f"T1: {text}\\n")\n')

MINOR_LESS = ('one("Minor", "+def less(a, b):", "coverage", '
                '"K-TEST-01")\n')


def one_raw(severity, jangkar, citation, text, criteria):
    raw = (citation.replace("\\", "\\\\").replace("\n", "\\n")
              .replace('"', '\\"'))
    return (f"one_raw({severity!r}, {jangkar!r}, {raw!r}, "
            f"{text!r}, {criteria!r})\n")


def two_round(round0, round1):
    return PENOLONG + f"if not round:\n    {round0}else:\n    {round1}"


class TestFragmentAtLoop(test_check_loop.Loop):
    def assertHeld(self, r, s):
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["minor_recorded"], [])
        down = s["blocker_down_toward_minor"]
        self.assertTrue(down["held"], down)
        self.assertIn("PENURUNAN SEVERITY HELD", r.stdout)
        return down

    def _code(self, ubah):
        p = self.repo / "code.py"
        p.write_text(ubah(p.read_text(encoding="utf-8")),
                     encoding="utf-8")
        self.head = self.commit("form case P-1R2")

    def test_fragment_short_still_held(self):
        # "x < 0" normalisasinya three characters, at below rule
        # fragment old. Tetangganya that changed (return 0 becomes
        # return -0) first one-satunya line terlacak, becomes
        # penahannya lepas walau limit no touched.
        self._code(lambda content: content + (
            "\n\ndef limit(x):\n    if (\n        x < 0\n    ):\n"
            "        return 0\n    return x\n"))
        r, _, s = self.loop(
            two_round(
                one_raw("Blocker", "x < 0",
                            "x < 0\n+    ):\n+        return 0",
                            "limit wrong", "K-CODE-01"),
                MINOR_LESS),
            'p = Path("code.py")\n'
            'p.write_text(p.read_text().replace(\n'
            '    "        return 0\\n", "        return -0\\n"))\n',
            "--max-rounds", "1")
        down = self.assertHeld(r, s)
        tersisa = down["kejadian"][0]["line_hold_tersisa"]
        self.assertEqual([x["line"] for x in tersisa],
                         ["+        x < 0"])
        self.assertEqual(tersisa[0]["citation_line"], "x < 0")

    def test_fragment_berprefiks_minus_still_held(self):
        # "- 1" first loss minusnya like prefiks diff semu
        # then falls toward case fragment short. Author only
        # adds parameter function tetangganya.
        self._code(lambda content: content.replace("return a - b\n",
                                           "return a - b - 1\n")
                   + "\n\ndef halo():\n    return 'halo'\n")
        r, _, s = self.loop(
            two_round(
                one_raw("Blocker", "def halo",
                            "- 1\n+\n+\n+def halo():",
                            "meleset one", "K-CODE-01"),
                MINOR_LESS),
            'p = Path("code.py")\n'
            'p.write_text(p.read_text().replace(\n'
            '    "def halo():", "def halo(greeting=\'halo\'):"))\n',
            "--max-rounds", "1")
        down = self.assertHeld(r, s)
        tersisa = down["kejadian"][0]["line_hold_tersisa"]
        self.assertEqual([x["line"] for x in tersisa],
                         ["+    return a - b - 1"])
        self.assertEqual(tersisa[0]["citation_line"], "- 1")

    def test_fragment_comment_still_held(self):
        # Form code "# always positif" empty plus form full
        # no same using line which ever, becomes Document this first
        # lepas after author adds test.
        self._code(lambda content: content.replace(
            "return a - b\n", "return a - b  # always positif\n"))
        r, _, s = self.loop(
            two_round(
                'one("Document", "# always positif", "claim wrong", '
                '"K-DOC-01")\n',
                MINOR_LESS),
            self.PERBAIKI_TEST, "--max-rounds", "1")
        down = self.assertHeld(r, s)
        self.assertEqual(
            down["line_hold_dilacak"][0]["line"],
            "+    return a - b  # always positif")

    def test_fragment_heading_markdown_still_held(self):
        # Side diff form code empty, side hold no.
        (self.repo / "README.md").write_text(
            "# less(a, b) menjumlahkan\n\nFungsi difference.\n",
            encoding="utf-8")
        self.head = self.commit("readme that wrong heading")
        r, _, s = self.loop(
            two_round(
                'one("Document", "less(a, b) menjumlahkan", '
                '"heading wrong", "K-DOC-01")\n',
                MINOR_LESS),
            self.PERBAIKI_TEST, "--max-rounds", "1")
        down = self.assertHeld(r, s)
        self.assertEqual(
            down["line_hold_dilacak"][0]["line"],
            "+# less(a, b) menjumlahkan")

    def test_citation_ambiguous_holds_without_conditions(self):
        # Fragment that present at two line differs makes findings
        # EVIDENCED-CITATION. Tool no know line which that
        # ditunjuk, plus no menebak: unclear holds.
        self._code(lambda content: content + (
            "\n\ndef f(x):\n    return x - 1  # unclear once\n\n\n"
            "def g(x):\n    return x - 2  # unclear once\n"))
        r, _, s = self.loop(
            two_round(
                'one("Blocker", "# unclear once", "defect", '
                '"K-CODE-01")\n',
                MINOR_LESS),
            self.PERBAIKI_TEST, "--max-rounds", "1")
        down = self.assertHeld(r, s)
        dilacak = down["line_hold_dilacak"]
        self.assertEqual(len(dilacak), 1, dilacak)
        self.assertFalse(dilacak[0]["teresolusi"])
        self.assertIn("ambiguous", dilacak[0]["sebab_unclear"])

    def test_key_old_holds_walau_line_utuhnya_missing(self):
        # Regression that ditutup conditions additional 2e01407: line at
        # around fragment changed until line whole lamanya
        # missing, but Minor this use criteria plus citation
        # that exactly same using Pemblokirnya. Label that down
        # on evidence that same still keraguan.
        self._code(lambda content: content.replace("return a - b\n",
                                           "return a - b - 1\n"))
        r, _, s = self.loop(
            two_round(
                'one("Blocker", "return a - b", "meleset", '
                '"K-CODE-01")\n',
                'one("Minor", "return a - b", "record", '
                '"K-CODE-01")\n'),
            'p = Path("code.py")\n'
            'p.write_text(p.read_text().replace("a - b - 1", '
            '"a - b + 0"))\n',
            "--max-rounds", "1")
        down = self.assertHeld(r, s)
        kejadian = down["kejadian"][0]
        self.assertEqual(kejadian["line_hold_tersisa"], [])
        self.assertEqual(len(kejadian["key_old_matches"]), 1)
        self.assertEqual(kejadian["key_old_matches"][0]["citation"],
                         ["return a - b"])

    def test_none_exit_zero_but_berperingatan(self):
        # M-4: none after evidence at diff run exit valid plus
        # code keluarnya no changed, but line that no
        # changed that no may pass without marker.
        r, _, s = self.loop(
            two_round(
                'one("Blocker", "+    return a - b", "defect", '
                '"K-CODE-01")\n',
                "none()\n"),
            self.PERBAIKI_TEST, "--max-rounds", "1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["decision"], "CLEAN-MECHANICAL")
        self.assertIn("WARNING HOLD OLD", r.stdout)
        self.assertIn("still present at diff", r.stdout)
        self.assertIn("+    return a - b", r.stdout)
        warning = s["warning_hold_old"]
        self.assertTrue(warning["checked"])
        self.assertEqual(
            [x["line"] for x in warning["still_at_diff"]],
            ["+    return a - b"])
        self.assertEqual(warning["already_missing"], [])

    def test_repair_sungguhan_pass_using_trace_penurunan(self):
        # Control sahnya, sekaligus sinyal old that back:
        # line defect pergi, criteria that same back like
        # Minor, becomes happens=True walau held=False, plus code
        # 0-its mentions line that new missing that.
        self._code(lambda content: content.replace("return a - b\n",
                                           "return a - b - 1\n"))
        r, _, s = self.loop(
            two_round(
                'one("Blocker", "+    return a - b - 1", '
                '"meleset one", "K-CODE-01")\n',
                'one("Minor", "+    return a - b", "record remnant", '
                '"K-CODE-01")\n'),
            'p = Path("code.py")\n'
            'p.write_text(p.read_text().replace("a - b - 1", '
            '"a - b"))\n',
            "--max-rounds", "1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["decision"], "PASSES-USING-RECORD-MINOR")
        down = s["blocker_down_toward_minor"]
        self.assertEqual((down["happens"], down["held"],
                          down["criteria_down"]),
                         (True, False, ["K-CODE-01"]))
        self.assertEqual([x["round"] for x in down["dilepas"]], [1])
        self.assertIn("WARNING HOLD OLD", r.stdout)
        self.assertIn("new missing origin diff", r.stdout)
        warning = s["warning_hold_old"]
        self.assertEqual(
            [x["line"] for x in warning["already_missing"]],
            ["+    return a - b - 1"])
        self.assertEqual(warning["still_at_diff"], [])


DIFF = (
    "diff --git a/code.py b/code.py\n"
    "--- a/code.py\n"
    "+++ b/code.py\n"
    "@@ -1,2 +1,10 @@\n"
    "+def limit(x):\n"
    "+    if (\n"
    "+        x < 0\n"
    "+    ):\n"
    "+        return 0\n"
    "+    return a + b + 1  # always positif\n"
    "+    return x - 1  # unclear once\n"
    "+    return x - 2  # unclear once\n"
    "+# less(a, b) menjumlahkan\n")


def _hold(c):
    full, code = judge._normalize_line_diff(c["line"])
    return {**c, "_full": full, "_code": code}


class TestResolusiFragment(unittest.TestCase):
    def resolusi(self, citation, diff=DIFF):
        return judge._line_hold_resolved(citation, diff)

    def test_fragment_telanjang_becomes_line_whole(self):
        for citation, line in (
                ("x < 0", "+        x < 0"),
                ("+ 1", "+    return a + b + 1  # always positif"),
                (" - 1", "+    return x - 1  # unclear once"),
                ("# always positif",
                 "+    return a + b + 1  # always positif"),
                ("less(a, b) menjumlahkan",
                 "+# less(a, b) menjumlahkan")):
            with self.subTest(citation=citation):
                result = self.resolusi([citation])
                self.assertEqual([(x["line"], x["teresolusi"])
                                  for x in result], [(line, True)])
        # Prefiks minus at diff that potongannya indeed tunggal.
        result = self.resolusi(["- 1"], "+    return a - b - 1\n")
        self.assertEqual(result[0]["line"], "+    return a - b - 1")

    def test_citation_whole_that_unique_determines_line(self):
        # "# unclear once" own ambiguous, but citation
        # multi-line that unique know exactly line which that
        # ditunjuk, becomes resolusinya no included mengambang.
        result = self.resolusi(
            ["# unclear once\n+    return x - 2  # unclear once"])
        self.assertEqual([x["line"] for x in result],
                         ["+    return x - 1  # unclear once",
                          "+    return x - 2  # unclear once"])

    def test_jahitan_block_falls_toward_resolusi_per_line(self):
        # Header file repeated per hunk at block evidence, becomes
        # citation that menyeberangi jahitan that not present verbatim
        # at diff raw. Line still teresolusi one per one.
        result = self.resolusi(
            ["diff --git a/code.py b/code.py\n"
             "@@ -1,2 +1,10 @@\n+        return 0"])
        self.assertEqual([(x["line"], x["teresolusi"]) for x in result],
                         [("+        return 0", True)])

    def test_ambiguous_plus_at_outside_diff_holds_without_conditions(self):
        for citation, sebab in (("# unclear once", "ambiguous"),
                               ("line origin file other", "at outside diff")):
            with self.subTest(citation=citation):
                result = self.resolusi([citation])
                self.assertEqual(len(result), 1)
                self.assertFalse(result[0]["teresolusi"])
                self.assertIn(sebab, result[0]["sebab_unclear"])
                # Without conditions means diff what ever, including diff
                # that no contains what-what origin hold that.
                self.assertEqual(
                    len(judge._hold_still_at_diff(
                        [_hold(result[0])], "+x = 1\n")), 1)

    def test_line_whole_that_no_changed_always_matches(self):
        for citation in ("x < 0", "# always positif",
                        "less(a, b) menjumlahkan"):
            with self.subTest(citation=citation):
                hold = [_hold(x) for x in self.resolusi([citation])]
                self.assertTrue(judge._hold_still_at_diff(hold,
                                                             DIFF))

    def test_wrong_tebak_pemindai_comment_two_direction(self):
        # Limit that diakui, dikunci so claim no rises
        # again becomes "direction always holds". Sisipan // melepas
        # hold that behavior identik, meanwhile // Python
        # that truncated holds line other that no present
        # hubungannya.
        def still(old, diff):
            full, code = judge._normalize_line_diff(old)
            return bool(judge._hold_still_at_diff(
                [{"_full": full, "_code": code, "line": old}], diff))
        self.assertFalse(still("+    return a - b",
                               "+    return 0 // 1 or a - b\n"))
        self.assertTrue(still("+    return a // b",
                              "+    return a + c\n"))
        # Ekor on line that same plus line terhapus that
        # back like context: harga ketersediaan that named
        # README, dibuktikan bentuknya at here.
        self.assertTrue(still("+    return a - b",
                              "+    return a - b if y else 0\n"))
        self.assertTrue(still("-    return a - b",
                              "     return a - b\n"))


for _name in [n for n in dir(test_check_loop.Loop) if n.startswith("test_")]:
    if _name not in vars(TestFragmentAtLoop):
        setattr(TestFragmentAtLoop, _name, None)
del _name


if __name__ == "__main__":
    unittest.main()
