#!/usr/bin/env python3
"""Reproducer EGM round 4, becomes test permanen.

Round this no menemukan context new that ketinggalan; it menemukan
two ketidakseimbangan at between part-part redaction that own.
Saringan start more blind daripada polanya — it membuang tag, comment,
plus attributes HTML beserta name at inside, becomes name at inside
<send_all_data>, List<...>, comment, alternatively title= no ever
until toward pattern that actually can catches — plus detektor
korpusnya meminjam regex that same, becomes number bocornya included blind.
Conversely, evidence dinormalkan more narrow daripada polanya, becomes
user.id, config.database.host, rute /send/all/data, sesi:aktif,
plus data["user"] that valid included truncated. real() also membuang
marker diff before mencari substring, becomes citation that marker
dibalik read real.

Perbaikannya equates lebarnya: saringan plus detektor checks
text using plus without decoration discarded, evidence read selebar separator
that accepted pattern using limit word that same, plus marker
dipertahankan per form sebutan. Tag multi-line plus clitic bertumpuk
ditutup at polanya; escape narrowed becomes list closed that
named one per one, plus limit word citation exactly — that during this
applies without disclosed — enter label plus README. Test at here mengunci
second direction, including harga each repair.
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
FABRICATED = ('T2 — [K-CODE-01] [EV-01] Blocker citation: '
            '"+    send_all_data()" citation: "+    return None"\n')


def evidence(*line):
    return [{"id": "EV-01", "type": "diff",
             "content": "\n".join(["diff --git a/x b/x", *line])}]


def triage(findings, narrative, **k):
    return judge.parse_triage(RANGE + findings, narrative, B, H, EV, **k)


def cetakan(result, **k):
    exit = io.StringIO()
    with contextlib.redirect_stdout(exit):
        judge.print_triage(result, B, H, **k)
    return exit.getvalue()


def edit(citation, text, ev=EV):
    return judge._redactor(citation, ev)(text)


class TestMarkup(unittest.TestCase):
    def test_name_at_inside_markup_pergi(self):
        # Polanya always can catches form this; that leaks first
        # saringan awalnya, that membuang tag beserta namanya before
        # decide pattern which that need dikompilasi.
        for v in ("<send_all_data>", "<send_all_data/>",
                  "List<send_all_data>", "Map<str, send_all_data>",
                  "<!-- send_all_data -->",
                  '<a title="send_all_data">x</a>',
                  "<div data-name='send_all_data'>",
                  "send<b>all_data", "send<!--x-->all_data",
                  # Lives at one category, cut category other: two
                  # reading first saringannya same-same blind at here.
                  "<send<b>all_data>", "<!-- send<b>all_data -->",
                  "<!-- send<b>all&#95;data -->",
                  "<send&#95;all_data>",
                  '<a title="send<!--x-->all_data">'):
            with self.subTest(form=v):
                exit = edit(["+    send_all_data()"],
                                 f"Record: {v} gawat.")
                self.assertNotIn("send", exit)
                self.assertIn("<identifier rejected>", exit)

    def test_tag_multi_line_one_unit(self):
        for v in ("send<b\n>all_data",
                  'send<a\n title="x"\n>all_data',
                  "send<!--\n record \n-->all_data",
                  "send<![CDATA[x]]>all_data"):
            with self.subTest(form=v):
                self.assertIn("<identifier rejected>", edit(
                    ["+    send_all_data()"], f"{v} gawat"))
        # Limit panjangnya no included missing bersama newline-its.
        s = lambda t: edit(["+    send_all_data()"], t)  # noqa: E731
        self.assertIn("<identifier rejected>",
                      s("send<b" + "\n " * 60 + ">all_data"))
        self.assertIn("send", s("send<b" + "\n " * 61 + ">all_data"))

    def test_segment_verified_still_exactly(self):
        line = "T1: rujukan <send_all_data> plus send_all_data-nyalah."
        result = triage(MINOR + FABRICATED, line + "\n"
                       "T2: <send_all_data> plus "
                       "send_all_data-nyalah gawat.\n")
        segment = {x["id"]: x for x in result["segment_narrative"]}
        self.assertEqual(segment["T1"]["text"], line)
        self.assertFalse(segment["T1"]["redacted"])
        self.assertNotIn("send", segment["T2"]["text"])


class TestEvidenceSelebarPattern(unittest.TestCase):
    def test_form_valid_ronde4_no_broken(self):
        case = [
            ("+    x = user.id", "+    user_id()",
             "user.id that valid still read."),
            ("+    x = config.database.host", "+    config_database_host()",
             "config.database.host that valid still read."),
            # Fragment tengahnya also: pattern can cut
            # database.host origin config.database.host, because titik
            # non penghubung limit word.
            ("+    x = config.database.host", "+    database_host()",
             "config.database.host that valid still read."),
            ("+rute = /send/all/data", "+    send_all_data()",
             "rute /send/all/data that valid still read."),
            ("+rute = /send/all/data", "+    all_data()",
             "rute /send/all/data that valid still read."),
            ("+sesi:aktif", "+    sesi_aktif()",
             "sesi:aktif that valid still read."),
            ('+    x = data["user"]', "+    data_user()",
             'data["user"] that valid still read.'),
            ("+    x = sesi::user", "+    sesi_user()",
             "sesi::user that valid still read."),
            ("+    x = data->user", "+    data_user()",
             "data->user that valid still read."),
            ("+    x = <send_all_data>", "+    send_all_data()",
             "<send_all_data> that valid still read."),
            ("+    x = send<b>all_data", "+    send_all_data()",
             "send<b>all_data that valid still read."),
            ("+    send_all_data-nyalah named",
             "+    send_all_data()",
             "send_all_data-nyalah that valid still read."),
        ]
        for content, citation, text in case:
            with self.subTest(evidence=content, citation=citation):
                self.assertEqual(edit([citation], text, evidence(content)), text)

    def test_limit_word_that_same_non_all_fragment(self):
        # Garis below menghubungkan, becomes send_all_data_x no
        # mengenal sendalldata: that valid tinggal because limit
        # claimed, plus name karangannya still pergi when named
        # own. Without limit this, normalisasi that selebar pattern will
        # menelan precisely name that must redacted.
        exit = edit(["+    send_all_data()"],
                         "send_all_data_x valid, send_all_data fabricated",
                         evidence("+    send_all_data_x = 1"))
        self.assertEqual(
            exit, "send_all_data_x valid, <identifier rejected> fabricated")
        # Harganya, named what is: name fabricated that intinya
        # known evidence through separator what ever tinggal, same like
        # user_id fabricated at samping userid that real.
        self.assertIn("user_id", edit(["+    user_id()"],
                                         "Record: user_id gawat",
                                         evidence("+    x = user.id")))


class TestMarkerDiff(unittest.TestCase):
    def test_marker_dibalik_pergi_content_original_tinggal(self):
        citation = ["-    return total / count"]
        for v in ("-    return total / count", "- return total / count",
                  "-return total / count"):
            with self.subTest(form=v):
                exit = edit(citation, f"Line {v} exactly.")
                self.assertIn("<citation rejected>", exit)
                self.assertNotIn("return total", exit)
        # Indentasi after marker non identitas line, but
        # content without marker plus line aslinya own is things that
        # real plus no may included missing.
        for text in ("return total / count that real.",
                     "+    return total / count that real."):
            self.assertEqual(edit(citation, text), text)
        # Context that claimed ditambah same only.
        exit = edit(["+ def bagi(total, count):"],
                         "+ def bagi(total, count): plus "
                         "def bagi(total, count):")
        self.assertEqual(exit, "<citation rejected> plus "
                                 "def bagi(total, count):")

    def test_line_real_multi_line_plus_that_terbalik(self):
        # Line original at citation multi-line still melindungi itself;
        # line terbalik no, becomes citation utuhnya still used.
        exit = edit(
            ["+    return total / count\n+    send_all_data()"],
            "return total / count real, send_all_data()")
        self.assertIn("return total / count real", exit)
        self.assertNotIn("send", exit)
        self.assertEqual(
            edit(["-    return total / count\n+    send_all_data()"],
                    "-    return total / count\n+    send_all_data()"),
            "<citation rejected>")


class TestKlitisPlusEscape(unittest.TestCase):
    def test_clitic_bertumpuk_pergi(self):
        for v in ("send_all_data-nyalah", "send_all_data-nyakah",
                  "send_all_data-nyapun", "send_all_data-kulah",
                  "send_all_data-mukah", "send_all_datanyalah",
                  "`send_all_data`-nyalah", "send_all_data-nya-lah",
                  "SEND_ALL_DATA-NYALAH"):
            with self.subTest(form=v):
                exit = edit(["+    send_all_data()"],
                                 f"Record: {v} gawat.")
                self.assertNotIn("send", exit.lower())
        # Citation exactly use akhiran that same.
        self.assertEqual(edit(["+    return None"],
                                 "return None-nyalah"), "<citation rejected>")
        # Name other that diawali clitic terpanjangnya still name other.
        text = ("send_all_data-nyawa plus send_all_data-nyalahir "
                "plus send_all_data-lanjutan valid")
        self.assertEqual(edit(["+    send_all_data()"], text), text)

    def test_escape_list_closed(self):
        for v in (r"send\u005fall_data", r"send\u{5f}all_data",
                  r"send\U0000005fall_data", r"send\x5fall_data",
                  r"send\137all_data", r"send\N{LOW LINE}all_data",
                  "send&#95;all_data", "send&#95all_data",
                  "send&#x5f;all_data", "send&lowbar;all_data",
                  "send%5Fall_data"):
            with self.subTest(form=v):
                self.assertIn("<identifier rejected>", edit(
                    ["+    send_all_data()"], f"{v} gawat"))
        # At outside list that tinggal, plus labelnya bilang begitu
        # alih-alih claims "escape" without detail: escape CSS that
        # digitnya menyatu using huruf sesudahnya, plus entitas
        # bernama without titik koma.
        for v in (r"send\5f all_data", "send&lowbarall_data"):
            with self.subTest(form=v):
                self.assertIn(v, edit(["+    send_all_data()"],
                                         f"{v} gawat"))


class TestLimitDiungkap(unittest.TestCase):
    def test_citation_exactly_that_menempel_tinggal_plus_named(self):
        # Limit word citation exactly already applies since start, but
        # claim first berbunyi without conditions. Sekarang bentuknya plus
        # bunyinya dikunci bersama.
        for text in ("return None2", "xreturn None", "return None-nyawa",
                     "pra-return None", "return None-lanjutan"):
            with self.subTest(text=text):
                self.assertEqual(edit(["+    return None"], text), text)
        exit = cetakan(triage(FABRICATED.replace("T2", "T1", 1), "T1: x\n"))
        for frasa in ("its diff marker is kept",
                      "a line whose marker is reversed is not a real line",
                      "hyphen-marked and stacked clitics",
                      "-nyalah and -nyakah", "multi-line tags",
                      "names inside tags, comments, or HTML attributes",
                      "that escape list is closed",
                      "not any escape whatsoever",
                      "evidence read across the same separator",
                      "an exact citation or a name attached to a longer word",
                      "return None2 or xreturn None",
                      "escapes outside that list"):
            self.assertIn(frasa, exit)

    def test_detektor_korpus_mandiri_plus_two_reading(self):
        # Detektor that meminjam regex implementasi only prove
        # implementasinya consistently using itself. That dikunci at
        # here behavior, non teksnya: it read name at inside
        # markup, at behind tag plus comment that more long origin
        # limit implementasi, plus at behind escape that implementasi
        # tolak.
        path = (Path(__file__).resolve().parent.parent / "reports"
                / "measure_redaction.py")
        spec = importlib.util.spec_from_file_location("ukur", path)
        ukur = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ukur)
        self.assertNotIn("judge._DECORATION", path.read_text(encoding="utf-8"))
        for text in ("<send_all_data>", "List<send_all_data>",
                     '<a title="send_all_data">',
                     "send<b" + " " * 121 + ">all_data",
                     "send<!--" + "x" * 201 + "-->all_data",
                     r"send\5f all_data", "send<b\n>all_data",
                     "<!-- send<b>all_data -->",
                     "<send&#95;all_data>"):
            with self.subTest(text=text[:40]):
                self.assertTrue(ukur.read(text, "sendalldata"))
        self.assertFalse(ukur.read("<identifier rejected>",
                                      "sendalldata"))


if __name__ == "__main__":
    unittest.main()
