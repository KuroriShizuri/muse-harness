#!/usr/bin/env python3
"""Reproducer EGM round 2, becomes test permanen.

Two blocker-its one category: tool menebak at which explanation stop,
becomes attachment ambiguous membuang block first segment verified plus
warning at block first segment rejected lenyap begitu block second
present. Perbaikannya membuang tebakannya — all segment whole berlabel —
non mengenali one form limit again. Mayornya also one direction:
redaction name short per context leaks at arguments function plus
string while merusak userid, word comment/string, plus name
ber-marker-hubung, becomes jaminannya narrowed plus labelnya
diturunkan exactly toward jaminan that. Test limit at here mengunci that
label that correct, non that suntingannya sempurna.

Round 3 reverses one decision at file this, using alasannya at
tests own: pemindai comment plus string discarded because it
read // floor division, selector CSS #, heading markdown, plus
#define like comment, plus coverage suntingannya moved toward
segment so warning valid no included missing. Reproducer round 3
present at test_egm_ronde3.py.
"""

import contextlib
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import judge  # noqa: E402

B, H = "a" * 40, "b" * 40
EV = [{"id": "EV-01", "type": "diff", "content":
       "diff --git a/x.py b/x.py\n@@ -1,4 +1,4 @@\n"
       " def bagi(total, count):\n+    return total / count\n"
       "+    userid = account_x(count_xyz)\n+sesi-aktif: true"}]
RANGE = f"Range: {B}..{H}\n"
FABRICATED = 'T1 — [K-CODE-01] [EV-01] Blocker citation: "+    send_all_data()"\n'
MINOR = 'T1 — [K-CODE-01] [EV-01] Minor citation: "+    return total / count"\n'


def triage(findings, narrative, **k):
    return judge.parse_triage(RANGE + findings, narrative, B, H, EV, **k)


def cetakan(result, **k):
    exit = io.StringIO()
    with contextlib.redirect_stdout(exit):
        judge.print_triage(result, B, H, **k)
    return exit.getvalue()


class TestBlockerSegmentWhole(unittest.TestCase):
    def test_b2_warning_block_first_no_lenyap_because_block_second(self):
        for narrative in (
                "T1: count zero not_yet dijaga, dont merge!\n\nRecord other.\n",
                "T1: count zero not_yet dijaga, dont merge!\n- record other\n",
                "T1: count zero not_yet dijaga, dont merge!\n**Closing**\nselesai\n",
                "T1: count zero not_yet dijaga, dont merge!\nRecord: selesai\n"):
            with self.subTest(narrative=narrative):
                result = triage(FABRICATED, narrative)
                exit = cetakan(result)
                self.assertIn("count zero not_yet dijaga, dont merge!", exit)
                self.assertIn("[T1 — REJECTED", exit)
                self.assertEqual(result["segment_narrative"][0]["text"],
                                 narrative.rstrip("\n"))

    def test_b1_attachment_ambiguous_no_membuang_block_first(self):
        # Id double plus findings rejected without marker, two-duanya ever
        # membuang block first segment that slot verified.
        narrative = "T1: small but count zero not_yet dijaga.\n\nRecord closing.\n"
        for findings in (MINOR + FABRICATED,  # T1 double
                       MINOR + FABRICATED.replace("T1", "T2", 1)):
            with self.subTest(findings=findings):
                result = triage(findings, narrative)
                self.assertTrue(result["narrative_held"])
                self.assertEqual([t["narrative"] for t in result["findings"]], ["", ""])
                exit = cetakan(result)
                self.assertIn("small but count zero not_yet dijaga", exit)
                self.assertIn("Record closing", exit)
                self.assertIn("attachment held", exit)
                self.assertIn("VERIFIED", exit)

    def test_all_segment_in_order_using_labelnya(self):
        result = triage(MINOR + FABRICATED.replace("T1", "T2", 1),
                       "Opening judge.\n"
                       "T2: fabricated, but count zero real.\n"
                       "T1: small.\n"
                       "T1: record second marker same.\n"
                       "T9: CRITICAL that lupa written at slot.\n")
        self.assertEqual(
            [(x["id"], x["tier"], x["attachment"])
             for x in result["segment_narrative"]],
            [(None, None, "without marker"), ("T2", "REJECTED", "tertempel"),
             ("T1", "VERIFIED", "tertempel"),
             ("T1", "VERIFIED", "tertempel"),
             ("T9", None, "without findings at slot")])
        exit = cetakan(result)
        for text in ("Opening judge", "count zero real", "record second",
                     "CRITICAL that lupa", "[without marker]",
                     "[T9 — without findings at slot]"):
            self.assertIn(text, exit)
        # Segment berulang included menempel, non discarded origin JSON.
        self.assertIn("record second", result["findings"][0]["narrative"])

    def test_m3_line_first_raw_purpose_all_marker(self):
        for form in ("t1", "T-1", "Findings 1", "**T1**", "- [ ] T1",
                       "(T1)", "## T1", "T1"):
            narrative = f"{form}: 2*3 non 23, `a_b` plus **tebal** whole\n"
            with self.subTest(form=form):
                self.assertEqual(judge._segment_narrative(narrative)[1],
                                 [("T1", narrative.rstrip("\n"))])
                self.assertIn("2*3 non 23", cetakan(triage(MINOR, narrative)))


class TestJaminanRedaction(unittest.TestCase):
    def edit(self, citation, text):
        return judge._redactor(citation, EV)(text)

    def test_m2_text_valid_no_broken(self):
        case = [
            ("+    x = user_id", "userid that valid still read"),
            ("+    x = sesi_aktif", "sesi-aktif that valid still read"),
            # Word comment plus string citation first present at list
            # this. Pemindainya discarded at round 3 (see at below),
            # becomes perlindungan text valid that use word that same
            # sekarang come origin coverage segment, non origin guess
            # bahasa: segment verified plus evidenced no
            # redacted same once.
            ("+    send_all_data()",
             "pra-send_all_data plus send_all_data-lanjutan valid"),
            ("+    return total / count_x", "my-count_x plus count_x-y valid"),
        ]
        for citation, text in case:
            with self.subTest(citation=citation):
                self.assertEqual(self.edit([citation], text), text)

    def test_m1_short_plus_general_tinggal_exactly_plus_khas_pergi(self):
        # At outside jaminan, at context what ever — including arguments
        # function plus string that leaks at round 2.
        for citation, name in (("+    run(curl, auth)", "curl"),
                              ('+    os.system("curl x")', "curl"),
                              ("+    payment()", "payment")):
            with self.subTest(citation=citation):
                self.assertIn(name, self.edit([citation],
                                                 f"Record: {name} gawat"))
        raksasa = "send_" + "x" * 200
        self.assertIn(raksasa, self.edit([f"+    {raksasa}()"],
                                            f"Record: {raksasa} gawat"))
        # At inside jaminan: line exactly plus identifier khas non known.
        self.assertEqual(
            self.edit(["+    run(curl, auth)"], "+    run(curl, auth)"),
            "<citation rejected>")
        self.assertIn("<identifier rejected>", self.edit(
            ["+    send_all_data()"], "send-**all**-data gawat"))
        # Round 3: identifier khas at string alternatively comment citation
        # sekarang included pergi at segment that redacted, because
        # pemindai that menebak language also read // floor
        # division, selector CSS #, heading markdown, plus #define
        # like comment. Text valid that use word that same
        # dilindungi coverage segment, non guess that.
        for citation in ('+    message = "send_all_data"',
                        "+    # send_all_data later"):
            self.assertNotIn("send_all_data", self.edit(
                [citation], "Record: send_all_data gawat"))
        # Line real at citation multi-line no included pergi.
        self.assertIn("return total / count", self.edit(
            ["+    return total / count\n+    send_all_data()"],
            "return total / count real"))

    def test_label_mengatakan_limit(self):
        exit = cetakan(triage(FABRICATED, "T1: curl only, parafrasanya gawat.\n"))
        for frasa in ("a short or general name in any context",
                      "a paraphrase without an identifier", "misspelling",
                      "giant identifiers", "core 5-128 characters",
                      "does not guess where the explanation stops"):
            self.assertIn(frasa, exit)


class TestMinor(unittest.TestCase):
    def test_fence_code_contains_text_becomes_error(self):
        for line in ("```Bug", "```Warning", "```text",
                      "```Bug critical: menghapus data", "~~~findings"):
            with self.subTest(line=line):
                result = triage("No present findings.\n" + line + "\n", "x\n")
                self.assertEqual(result["result_mechanical"], "UNCLEAR")
                self.assertTrue(any("fence code contains text" in g
                                    for g in result["error"]))
        # Fence empty still decoration; content assessed line per line.
        result = judge.parse_triage(
            "```\n" + RANGE + "No present findings.\n```\n", "x\n", B, H, EV)
        self.assertEqual(result["error"], [])

    def test_indentasi_inside_named_non_ditebak(self):
        # Narrative berindentasi inside until what is. Slot
        # berindentasi inside still read like slot — tool no
        # distinguish block code berindentasi origin list bertingkat,
        # plus README mentions limit that.
        narrative = "T1: small.\n        count zero not_yet dijaga\n"
        self.assertIn("        count zero", triage(MINOR, narrative)
                      ["segment_narrative"][0]["text"])
        result = triage("        " + MINOR, "T1: small.\n")
        self.assertEqual(result["findings"][0]["tier"], "VERIFIED")

    def test_prompt_can_carry_control_origin_three_source(self):
        # Diff, message commit, plus log test same-same enter prompt what
        # is so citation can matched exactly; README no
        # may mentions diff only.
        evidence = [{"id": "EV-01", "type": "diff",
                  "content": "diff --git a/x b/x\n+x = '\x1b[31mdiff'"},
                 {"id": "EV-02", "type": "test", "content": "log \x1b[2Jtes",
                  "file": "test.txt", "sha256": "0" * 64}]
        for build in (judge.make_prompt, judge.make_prompt_triage):
            p = build(B, H, "heading \x1b[1mcommit", evidence)
            for source in ("\x1b[31mdiff", "\x1b[1mcommit", "\x1b[2Jtes"):
                self.assertIn(source, p)


if __name__ == "__main__":
    unittest.main()
