#!/usr/bin/env python3
"""Reproducer EGM round 3, becomes test permanen.

Round this menemukan redaction leaks plus merusak sekaligus again, plus
perbaikannya times this non form new but coverage that more
small. Clitic marked hubung leaks whole; pemindai comment read
// floor division, selector CSS #, heading markdown, plus #define
like comment; plus spasi like decoration menghapus frasa warning
valid origin segment verified, begitu also ZeroDivisionError plus
"seharusnya return None" that kebetulan present at citation fabricated
segment sebelah.

Keputusannya konvergen, non additional lapisan: segment verified
plus evidenced no redacted same once, pemindai language discarded,
plus spasi stop becomes decoration. Test at here mengunci second direction,
including prose valid that same claimed using name fabricated plus form
at outside jaminan that indeed tinggal, so label keluarannya can
dipercaya plus non only suntingannya.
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
MINOR = 'T1 — [K-CODE-01] [EV-01] Minor citation: "+    return total / count"\n'
CONTEXT = 'T1 — [K-CODE-01] [EV-01] Minor citation: " def bagi(total, count):"\n'
# One findings rejected that citations contains exactly word warning
# valid at segment sebelah: identifier dont_merge, CamelCase
# ZeroDivisionError, line exactly return None, plus name fabricated
# that referred silang.
FABRICATED = ('T2 — [K-CODE-01] [EV-01] Blocker citation: "+    dont_merge()" '
            'citation: "+    raise ZeroDivisionError" '
            'citation: "+    return None" '
            'citation: "+    send_all_data()"\n')
WARNING = ("count zero, dont merge; ZeroDivisionError that real, "
              "seharusnya return None. Rujukan send_all_data-nya "
              "not_yet proven.")


def triage(findings, narrative, **k):
    return judge.parse_triage(RANGE + findings, narrative, B, H, EV, **k)


def cetakan(result, **k):
    exit = io.StringIO()
    with contextlib.redirect_stdout(exit):
        judge.print_triage(result, B, H, **k)
    return exit.getvalue()


class TestCakupanSegment(unittest.TestCase):
    def test_verified_plus_evidenced_exactly_like_written(self):
        for slot, tier in ((MINOR, "VERIFIED"),
                              (CONTEXT, "EVIDENCED-CITATION")):
            with self.subTest(tier=tier):
                line = f"T1: {WARNING}"
                result = triage(slot + FABRICATED,
                               line + "\nT2: send_all_data-nya gawat, "
                               "dont merge.\n")
                segment = {x["id"]: x for x in result["segment_narrative"]}
                self.assertEqual(segment["T1"]["tier"], tier)
                # Exactly, non sekadar contains: identifier, citation
                # exactly, plus rujukan silangnya all tinggal.
                self.assertEqual(segment["T1"]["text"], line)
                self.assertFalse(segment["T1"]["redacted"])
                self.assertEqual(result["findings"][0]["narrative"], line)
                self.assertIn("not redacted", segment["T1"]["label"])
                # Segment ditolaknya still redacted, plus frasa
                # peringatannya no included missing at there.
                self.assertTrue(segment["T2"]["redacted"])
                self.assertNotIn("send", segment["T2"]["text"])
                self.assertIn("dont merge", segment["T2"]["text"])
                exit = cetakan(result)
                self.assertIn(WARNING, exit)
                self.assertIn("a valid warning inside it is "
                              "worth more than hiding a cross-reference "
                              "to a rejected finding", exit)
                self.assertIn("not evidence", exit)

    def test_only_four_category_segment_that_redacted(self):
        result = triage(MINOR + FABRICATED,
                       "Opening send_all_data-nya.\n"
                       f"T1: {WARNING}\n"
                       "T2: send_all_data-ku gawat.\n"
                       "T9: yatim send_all_data-lah.\n")
        self.assertEqual(
            [(x["id"], x["attachment"], x["redacted"])
             for x in result["segment_narrative"]],
            [(None, "without marker", True), ("T1", "tertempel", False),
             ("T2", "tertempel", True),
             ("T9", "without findings at slot", True)])
        for x in result["segment_narrative"]:
            if x["redacted"]:
                self.assertNotIn("send", x["text"], x)
        # Attachment held redacted walau slot ber-id-its
        # verified, because segment no dipastikan milik
        # slot that. Frasa ber-spasinya still selamat at there.
        for findings in (MINOR + FABRICATED,                      # T2 without marker
                       MINOR + FABRICATED.replace("T2", "T1", 1)):  # id double
            with self.subTest(findings=findings[:40]):
                result = triage(findings, "T1: send_all_data-nya named, "
                                       "dont merge.\n")
                self.assertTrue(result["narrative_held"])
                (segment,) = result["segment_narrative"]
                self.assertEqual(segment["attachment"], "held")
                self.assertTrue(segment["redacted"])
                self.assertNotIn("send", segment["text"])
                self.assertIn("dont merge", segment["text"])

    def test_citation_exactly_also_only_at_segment_tersunting(self):
        result = triage(MINOR + FABRICATED,
                       "T1: seharusnya return None when count zero.\n"
                       "T2: line return None exactly.\n")
        segment = {x["id"]: x for x in result["segment_narrative"]}
        self.assertIn("seharusnya return None", segment["T1"]["text"])
        self.assertIn("<citation rejected>", segment["T2"]["text"])
        self.assertNotIn("return None", segment["T2"]["text"])
        # Clitic after line exactly still line that same.
        s = judge._redactor(["+    return None", "+    send_all_data()"], EV)
        self.assertNotIn("return None", s("return None-nya gawat"))
        self.assertNotIn("send", s("send_all_data()-its gawat"))
        self.assertIn("return None-nyawa", s("return None-nyawa valid"))

    def test_show_rejected_mematikan_all_redaction(self):
        result = triage(MINOR + FABRICATED,
                       "Opening send_all_data-nya.\nT1: small.\n"
                       "T2: send_all_data-ku.\nT9: send_all_data-lah.\n",
                       show_rejected=True)
        self.assertEqual([x["redacted"] for x in result["segment_narrative"]],
                         [False] * 4)
        self.assertIn("without redaction", cetakan(result, show_rejected=True))


class TestRedactionAtSegmentTersunting(unittest.TestCase):
    def edit(self, citation, text):
        return judge._redactor(citation, EV)(text)

    def test_clitic_marked_hubung_plus_that_menempel_pergi(self):
        form = [f"send_all_data-{k}" for k in
                  ("nya", "ku", "mu", "lah", "kah", "pun")]
        form += ["send_all_datanya", "send_all_dataku",
                   "`send_all_data`-nya", "**send_all_data**-kah",
                   "(send_all_data)-nya", "_send_all_data_-nya",
                   "SEND_ALL_DATA-NYA", "send-**all**-data-nya"]
        for v in form:
            with self.subTest(form=v):
                exit = self.edit(["+    send_all_data()"],
                                      f"Record: {v} gawat.")
                self.assertNotIn("send", exit.lower())
                self.assertIn("<identifier rejected>", exit)
        # Name other that kebetulan diawali clitic is name that
        # differs, same like -lanjutan.
        text = ("send_all_data-nyawa plus send_all_data-lahir plus "
                "send_all_data-lanjutan plus pra-send_all_data valid")
        self.assertEqual(self.edit(["+    send_all_data()"], text), text)

    def test_no_present_guess_bahasa_again(self):
        # Four reproducer round 3, then comment plus string that
        # sungguhan: all read same, because alatnya no know
        # language plus no again berpura-pura know.
        case = [
            ("+    remnant = total // count_x", "count_x"),        # floor division
            ("+#panel_secret { display: none }", "panel_secret"),  # CSS
            ("+## send_all_data", "send_all_data"),       # heading markdown
            ("+#define send_all_data 1", "send_all_data"),
            ("+    # data_payment missing", "data_payment"),
            ("+    // log_payment dibersihkan", "log_payment"),
            ('+    message = "failed_payment total"', "failed_payment"),
            ("+    /* token_sesi old */", "token_sesi"),
            ("+    <!-- send_all_data -->", "send_all_data"),
            ("+    -- delete_log_audit first", "delete_log_audit"),
        ]
        for citation, name in case:
            with self.subTest(citation=citation):
                self.assertNotIn(name, self.edit(
                    [citation], f"Record: {name} gawat."))

    def test_spasi_non_decoration_frasa_valid_tinggal(self):
        # Prose valid that same claimed using name fabricated, at
        # segment that indeed redacted. Membatasi spasi toward that
        # berdampingan using marker read no will menolong three
        # line tengahnya, becomes limit tegas.
        case = [
            ("+    dont_merge()", "count zero, dont merge first"),
            ("+    total_count()", "total / count not_yet dijaga"),
            ("+    data_user()", "data, user plus sesi missing"),
            ("+    dont_merge()", "Dont. Merge later only"),
            ("+    dont_merge()", "count zero, dont\nmerge first"),
            ("+    dont_merge()", "dont\u00a0merge plus dont\tmerge"),
            ("+    raise ZeroDivisionError", "Zero Division Error real"),
            ("+    return_None()", "seharusnya return None"),
            ("+    data_payment()", "data payment user missing"),
        ]
        for citation, text in case:
            with self.subTest(text=text):
                self.assertEqual(self.edit([citation], text), text)
        # Harganya, named what is: name that written ber-spasi
        # bentuknya exactly frasa that, becomes it tinggal also.
        for v in ("send all data", "send\u00a0all\u00a0data",
                  "send - all - data", "send\nall\ndata",
                  "SEND all-DATA", "k i r i m_all_data",
                  "send_all_da\nta"):
            with self.subTest(form=v):
                self.assertIn(v, self.edit(["+    send_all_data()"],
                                              f"Record: {v} gawat."))
        # One-satunya exception spasi: sambungan line that
        # digantung _ alternatively - exactly before newline, indentasinya
        # including. Prose terlipat no menggantungkan claimed.
        for v in ("send_all_\n    data", "send-\n  all-data",
                  "send_all_\r\n    data", "send_all_  \n\tdata"):
            with self.subTest(form=v):
                self.assertNotIn("send", self.edit(
                    ["+    send_all_data()"], f"{v} gawat"))

    def test_limit_decoration_disclosed_plus_indeed_limit(self):
        s = lambda t: self.edit(["+    send_all_data()"], t)  # noqa: E731
        self.assertIn("<identifier rejected>",
                      s("send" + "_" * 32 + "all_data"))
        self.assertIn("send", s("send" + "_" * 33 + "all_data"))
        self.assertIn("<identifier rejected>", s(f"send<b{' ' * 120}>all_data"))
        self.assertIn("send", s(f"send<b{' ' * 121}>all_data"))
        self.assertIn("<identifier rejected>",
                      s(f"send<!--{'x' * 200}-->all_data"))
        self.assertIn("send", s(f"send<!--{'x' * 201}-->all_data"))
        exit = cetakan(triage(FABRICATED.replace("T2", "T1", 1), "T1: x\n"))
        for frasa in ("32 units between core letters",
                      "decoration longer than the limit",
                      "bare spaces are not decoration",
                      "does not guess the language",
                      "hyphen-marked"):
            self.assertIn(frasa, exit)


class TestRecordSmall(unittest.TestCase):
    def test_id_present_non_dijelaskan(self):
        # Sebutan id without explanation what ever pass syaratnya, becomes
        # reason plus README no may claims penjelasannya
        # checked.
        result = triage(MINOR, "Record T1 only.\n")
        self.assertEqual(result["findings"][0]["tier"], "VERIFIED")
        result = triage(MINOR, "No present what-what.\n")
        self.assertEqual(result["findings"][0]["reason"],
                         ["T1 no present at narrative"])

    def test_help_show_rejected_mentions_error(self):
        exit = io.StringIO()
        with contextlib.redirect_stdout(exit), \
                self.assertRaises(SystemExit) as e:
            judge.main(["triage", "--help"])
        self.assertEqual(e.exception.code, 0)
        help = " ".join(exit.getvalue().split())
        self.assertIn("full error", help)
        self.assertIn("errors are named by type only", help)
        self.assertIn("disable narrative redaction", help)


if __name__ == "__main__":
    unittest.main()
