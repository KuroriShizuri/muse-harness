#!/usr/bin/env python3
"""Reproducer EGM round 6, becomes test permanen.

Three findings narrow, plus peninjau closes rondenya at here: fence
empty four backtick falls error because pattern error mundur one
characters, while tilde no known _normalize_line same once;
claim limit only mentions name ber-marker-hubung whereas titik,
garis miring, plus kolon berperilaku same, plus harga line short
citation multi-line no named at which ever; plus clitic that
connected toward huruf sesudahnya still ditelan akhiran, becomes
(send_all_data)maybe leaks whole begitu limit word rejects
whole cocoknya.

Perbaikannya no open category new. Pagarnya matched first then
sisanya checked, origin one definition purpose _extract_slot plus
_normalize_line; name bertitik, bergaris miring, plus berkolon
named like limit at README plus label, sejajar marker hubung,
without category identifier new; plus akhiran clitic ditutup lookahead that
mencerminkan limit claimed, becomes akhiran that non clitic gugur
whole plus namanya assessed sendirian. Korpusnya at
reports/measure_redaction.py contains reproducer that same, plus at above
code round 5 it catches 9/235 leaks and 9/18 fence.
"""

import contextlib
import importlib.util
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
MINOR = 'T1 — [K-CODE-01] [EV-01] Minor citation: "+    return total / count"\n'


def evidence(*line):
    return [{"id": "EV-01", "type": "diff",
             "content": "\n".join(["diff --git a/x b/x", *line])}]


def edit(citation, text, ev=EV):
    return judge._redactor(citation, ev)(text)


def cetakan(result):
    exit = io.StringIO()
    with contextlib.redirect_stdout(exit):
        judge.print_triage(result, B, H)
    return exit.getvalue()


class TestFence(unittest.TestCase):
    def test_fence_empty_decoration_how_ever_ever_panjangnya(self):
        # Four backtick first read contains text, because ```+ mundur
        # so backtick keempat can becomes \S-its; tilde no
        # known _normalize_line, becomes ~~~ falls like line at
        # outside slot. Long pagarnya no means what ever sekarang.
        for fence in ("```", "````", "`````", "~~~", "~~~~", "~~~~~",
                      "````  ", "   ~~~", "\t````", "> ~~~", "- ````"):
            with self.subTest(fence=fence):
                result = judge.parse_triage(
                    fence + "\n" + RANGE + "No present findings.\n"
                    + fence + "\n", "x\n", B, H, EV)
                self.assertEqual(result["error"], [])
                self.assertEqual(judge._normalize_line(fence), ("", False))
        # Content still assessed line per line like text common.
        result = judge.parse_triage(
            "~~~~\n" + RANGE + MINOR + "~~~~\n", "T1: small.\n", B, H, EV)
        self.assertEqual(result["error"], [])
        self.assertEqual(result["findings"][0]["tier"], "VERIFIED")

    def test_fence_berteks_still_error(self):
        # Sisanya that determines, non panjangnya: tag bahasa that
        # benign ever still error, same like before round this.
        for fence in ("```Bug", "````Bug", "~~~findings", "~~~~python",
                      "```python", "``` ```", "```` ````", "```~",
                      "```Bug critical: menghapus data"):
            with self.subTest(fence=fence):
                result = judge.parse_triage(
                    RANGE + "No present findings.\n" + fence + "\n",
                    "x\n", B, H, EV)
                self.assertEqual(result["result_mechanical"], "UNCLEAR")
                self.assertTrue(any("fence code contains text" in g
                                    for g in result["error"]))

    def test_one_definition_fence_purpose_marker(self):
        # _normalize_line menyerahkan remnant pagarnya like line,
        # becomes marker narrative no missing only because pagarnya three
        # backtick, non four.
        for line in ("```T1: defect", "````T1: defect", "~~~T1: defect"):
            with self.subTest(line=line):
                self.assertEqual(judge._marker_narrative(line), "T1")
        for line in ("~~~", "````", "```python"):
            with self.subTest(line=line):
                self.assertIsNone(judge._marker_narrative(line))


class TestNonKlitis(unittest.TestCase):
    def test_name_berkurung_pergi_word_sesudahnya_tinggal(self):
        # mu origin maybe plus its origin nyawa non clitic. Akhirannya
        # gugur whole, then kurung that non characters lekat membiarkan
        # namanya pergi sendirian.
        for word in ("maybe", "nyawa", "lahir", "has", "nyalahir",
                     "its\u200bwa", "nya2", "its_wa", "its-wa", "xyz"):
            with self.subTest(word=word):
                self.assertEqual(
                    edit(["+    send_all_data()"],
                            f"(send_all_data){word} gawat"),
                    f"(<identifier rejected>){word} gawat")
        self.assertEqual(
            edit(["+    send_all_data()"], "[send_all_data]kukuh"),
            "[<identifier rejected>]kukuh")
        # Citation exactly use akhiran that same exactly.
        self.assertEqual(edit(["+    return None"],
                                 "(return None)nyawa gawat"),
                         "(<citation rejected>)nyawa gawat")
        self.assertEqual(edit(["+    return None"],
                                 "(return None)maybe"),
                         "(<citation rejected>)maybe")

    def test_clitic_that_stop_still_pergi_bersama_namanya(self):
        # Lawannya: lookahead-its no may pass using membuang
        # clitic same once.
        for text, harapan in (
                ("(send_all_data)nya gawat", "(<identifier rejected> gawat"),
                ("(send_all_data)nyalah gawat",
                 "(<identifier rejected> gawat"),
                ("(send_all_data)kah?", "(<identifier rejected>?"),
                ("**send_all_data**nya", "**<identifier rejected>"),
                ("send_all_data-nyalah", "<identifier rejected>"),
                ("send_all_data**nya**lah", "<identifier rejected>"),
                ("send_all_data" + "*" * 32 + "nya",
                 "<identifier rejected>")):
            with self.subTest(text=text):
                self.assertEqual(
                    edit(["+    send_all_data()"], text), harapan)

    def test_closing_that_melekat_still_rejects_name_other(self):
        # At behind ** alternatively marker hubung hurufnya indeed menempel, becomes
        # **name**nyawa plus name-nyawa still tinggal.
        text = ("**send_all_data**nyawa plus send_all_data-nyawa "
                "plus send_all_data-lahir plus "
                "`send_all_data`nyalahir plus "
                "send_all_data\u200blanjutan valid")
        self.assertEqual(edit(["+    send_all_data()"], text), text)
        self.assertEqual(edit(["+    return None"], "return None-nyawa"),
                         "return None-nyawa")
        self.assertEqual(edit(["+    return None"], "return None2"),
                         "return None2")

    def test_evidence_berkurung_mengenal_namanya(self):
        # Side evidence origin definition that same. Pattern sekarang cut
        # name at inside kurung, becomes evidence that no mengenalnya
        # will membiarkan text valid that included truncated.
        for content in ("+    (delete_data)maybe named",
                    "+    (delete_data)nyawa named"):
            with self.subTest(evidence=content):
                text = content[5:] + ", that real still read."
                self.assertEqual(
                    edit(["+    delete_data()"], text, evidence(content)), text)
                # Harganya, same like harga clitic menempel.
                self.assertIn("delete_data", edit(
                    ["+    delete_data()"], "delete_data fabricated",
                    evidence(content)))
        # Closing that melekat no changed at side evidence also.
        for content in ("+    **delete_data**nyawa named",
                    "+    delete_data-nyawa = 1"):
            with self.subTest(evidence=content):
                self.assertEqual(
                    edit(["+    delete_data()"], "delete_data fabricated",
                            evidence(content)),
                    "<identifier rejected> fabricated")


class TestLimitPlusHarga(unittest.TestCase):
    def test_titik_garis_miring_kolon_sejajar_marker_hubung(self):
        # Non category identifier new: token \w+ that same no
        # menyisakan token khas purpose four separator that, plus claim
        # sekarang mentions all. Line persisnya still pergi.
        for citation, name in (
                ("+send-all-secret: true", "send-all-secret"),
                ("+    purpose = config.database.host",
                 "config.database.host"),
                ("+rute = /send/all/secret", "/send/all/secret"),
                ("+    x = sesi:secret", "sesi:secret")):
            with self.subTest(name=name):
                self.assertEqual(edit([citation],
                                         f"Record: {name} gawat."),
                                 f"Record: {name} gawat.")
                self.assertEqual(edit([citation], citation),
                                 "<citation rejected>")
        # Token that indeed khas at inside name bertitik still pergi,
        # becomes qualified at claim non decoration.
        self.assertNotIn("database_host", edit(
            ["+    purpose = config.database_host"],
            "Record: config.database_host gawat."))

    def test_line_short_menyunting_prose_segment_rejected(self):
        # Citations correct-correct contains else: plus pass, plus no one
        # ever present at evidence. Prose that same at segment verified
        # no included missing, because segment that no redacted.
        multi = ('T2 — [K-CODE-01] [EV-01] Blocker citation: '
                 '"+    if count:\\n+        send_all_data()\\n'
                 '+    else:\\n+        pass"\n')
        line = "T1: branch else: empty, content only pass only."
        result = judge.parse_triage(
            RANGE + MINOR + multi,
            line + "\nT2: branch else: empty, only pass, plus "
            "(send_all_data)maybe gawat.\n", B, H, EV)
        segment = {x["id"]: x for x in result["segment_narrative"]}
        self.assertEqual(segment["T1"]["text"], line)
        self.assertEqual(
            segment["T2"]["text"],
            "T2: branch <citation rejected> empty, only "
            "<citation rejected>, plus (<identifier rejected>)maybe gawat.")
        # Ambangnya origin side other: at below four characters no
        # menyunting what ever, plus line short that present at evidence
        # dilindungi check nyatanya.
        self.assertEqual(
            edit(["+    x=1\n+    send_all_data()"],
                    "Score x=1 still read."),
            "Score x=1 still read.")
        self.assertEqual(
            edit(["+    return\n+    send_all_data()"],
                    "Word return still present."),
            "Word return still present.")

    def test_label_plus_readme_mentions_limit_plus_harganya(self):
        fabricated = ('T1 — [K-CODE-01] [EV-01] Blocker citation: '
                    '"+    send_all_data()"\n')
        exit = cetakan(judge.parse_triage(RANGE + fabricated, "T1: x\n",
                                           B, H, EV))
        for frasa in ("only joined by a hyphen, dot, slash, or "
                      "colon",
                      "config.database.host", "/take/all/secret",
                      "sesi:secret when its own token is not distinctive",
                      "short line from a rejected multi-line citation, that ",
                      "at least four characters and not present in the ",
                      "can edit the same word in the prose segment "
                      "that was redacted"):
            with self.subTest(frasa=frasa):
                self.assertIn(frasa, exit)
        # README.md now page depan Inggris; frasa limit/harga
        # Indonesia that dijaga test this lives at document full.
        readme = (Path(__file__).resolve().parent.parent
                  / "docs" / "README-full.md").read_text(encoding="utf-8")
        for frasa in ("hyphen, dot, slash, or colon",
                      "session:secret",
                      "short line",
                      "empty fence of"):
            with self.subTest(frasa=frasa):
                self.assertIn(frasa, readme)

    def test_korpus_contains_reproducer_round_6(self):
        path = (Path(__file__).resolve().parent.parent / "reports"
                / "measure_redaction.py")
        spec = importlib.util.spec_from_file_location("ukur6", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        leaks, broken, limit, harga = module.korpus()
        # Each case harga use citation that correct-correct contains
        # line pendeknya, plus line that no present at evidence bersama.
        content_evidence = module.EVIDENCE[0]["content"]
        for _, citation, text, harapan in harga:
            short = [x.strip().lstrip("+-").strip()
                      for x in citation[0].splitlines()]
            short = [x for x in short if 4 <= len(x) <= 6]
            self.assertTrue(short)
            self.assertTrue(any(x in text and x not in content_evidence
                                for x in short))
            self.assertNotEqual(text, harapan)
        self.assertTrue(any("(send_all_data)maybe" in c[2]
                            for c in leaks))
        self.assertTrue(any("(return None)nyawa" in c[2] for c in leaks))
        for name in ("config.database.host", "/send/all/secret",
                     "sesi:secret", "send-all-secret"):
            self.assertTrue(any(name in c[2] for c in limit), name)
        self.assertTrue(all(s for _, s in module.ukur_fence(judge)))
        self.assertTrue(all(s for _, _, s in module.ukur_segment(judge)))


if __name__ == "__main__":
    unittest.main()
