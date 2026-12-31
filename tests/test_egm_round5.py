#!/usr/bin/env python3
"""Reproducer EGM round 5, becomes test permanen.

Round this menemukan one penyebab at behind three gejala: akhiran
clitic, limit word, plus reading evidence masing-masing carry
list own. Akhiran demand marker hubung after closing plus
no mengenal zero-width, limit word melompati both without limit
amount, plus evidence no mengenal clitic menempel, becomes
**send_all_data**nya leaks whole while delete_datanya that real
included truncated. Two findings other present at mesinnya: re.sub melanjutkan
after matches that rejected limit word, so matches valid that
tumpang tindih dengannya (mydata.data_data) no ever dicoba, plus
detektor korpus still blind toward &shy, targets_list tautan markdown at
middle name, plus OSC, while direction rusaknya only checks
substring. Detail claim escape, limit tag, plus closing also more
lebar daripada regexnya.

Perbaikannya one definition clitic, closing, plus zero-width that
used pattern, limit word, plus evidence sekaligus, using marker hubung
opsional after closing; evidence lowers core without clitic
menempelnya while still rejects -nyawa plus -lahir; plus pemindaian
maju one characters after rejection. Korpusnya tumbuh more first —
at above code round 4 it catches 21/225 leaks plus 4/85 broken — plus
test at here mengunci second direction, limit rinciannya, plus harganya.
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


def edit(citation, text, ev=EV):
    return judge._redactor(citation, ev)(text)


def cetakan(result):
    exit = io.StringIO()
    with contextlib.redirect_stdout(exit):
        judge.print_triage(result, B, H)
    return exit.getvalue()


def ukur():
    path = (Path(__file__).resolve().parent.parent / "reports"
            / "measure_redaction.py")
    spec = importlib.util.spec_from_file_location("ukur", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestKlitisAfterPenutup(unittest.TestCase):
    def test_clitic_menempel_after_closing_pergi(self):
        # Marker hubung opsional after closing, plus zero-width part
        # origin definition that same, becomes no present again form that
        # akhirannya menyerah while limit claimed still melompat.
        for v in ("**send_all_data**nya", "`send_all_data`nya",
                  "send_all_data\u200bnya", "send_all_data\ufeffkah",
                  "send_all_data\u200cnya", "send_all_data\u2060lah",
                  "~~send_all_data~~lah", "_send_all_data_nya",
                  "send_all_data_nya", "send_all_data__nyalah",
                  "**`send_all_data`**nyalah",
                  "**send_all_data**\u200bnya",
                  "**send_all_data**-nya", "`send_all_data`ku",
                  "**send_all_data**pun", "**SEND_ALL_DATA**NYA",
                  "send_all_data**nya**lah",
                  "send_all_data-\u200bnya",
                  "send_all_data**ny\u200ba",
                  "send_all_data-nya\u200b-lah",
                  "(send_all_data)nya", "[send_all_data]nyalah",
                  "(**[`send_all_data`]**)nya"):
            with self.subTest(form=v):
                exit = edit(["+    send_all_data()"],
                                 f"Record: {v} gawat.")
                self.assertNotIn("send", exit.lower())
                self.assertNotIn("its", exit.lower().split("gawat")[0]
                                 .replace("record", ""))
        # Citation exactly use akhiran that same exactly.
        self.assertEqual(edit(["+    return None"],
                                 "**return None**nya"), "**<citation rejected>")

    def test_name_other_plus_kurung_still_dibedakan(self):
        # Closing no changes name other becomes clitic, plus kurung
        # non characters lekat: name at inside kurung still pergi walau
        # present huruf after kurungnya, plus closing at outside list
        # no need form own because limit word no
        # melompatinya.
        text = ("**send_all_data**nyawa plus `send_all_data`lahir "
                "plus send_all_data\u200blanjutan valid")
        self.assertEqual(edit(["+    send_all_data()"], text), text)
        self.assertEqual(
            edit(["+    send_all_data()"],
                    "f(send_all_data) plus (send_all_data)xyz "
                    "plus {send_all_data}its"),
            "f(<identifier rejected>) plus (<identifier rejected>)xyz "
            "plus {<identifier rejected>}its")
        # Limit 32-its one: string that more long no makes
        # namanya leaks, because limit word stop at place that
        # same using akhirannya.
        self.assertEqual(
            edit(["+    send_all_data()"],
                    "send_all_data" + "*" * 32 + "nya"),
            "<identifier rejected>")
        self.assertEqual(
            edit(["+    send_all_data()"],
                    "send_all_data" + "*" * 33 + "its"),
            "<identifier rejected>" + "*" * 33 + "its")

    def test_segment_verified_still_exactly(self):
        line = "T1: rujukan **send_all_data**nya not_yet proven."
        result = judge.parse_triage(
            RANGE + MINOR + FABRICATED,
            line + "\nT2: **send_all_data**nya gawat.\n", B, H, EV)
        segment = {x["id"]: x for x in result["segment_narrative"]}
        self.assertEqual(segment["T1"]["text"], line)
        self.assertFalse(segment["T1"]["redacted"])
        self.assertNotIn("send", segment["T2"]["text"])


class TestKlitisEvidence(unittest.TestCase):
    def test_clitic_menempel_at_evidence_mengenal_namanya(self):
        for content, citation, text in (
                ("+    delete_datanya missing", "+    delete_data()",
                 "delete_datanya that real still read."),
                ("+    delete_datanyalah missing", "+    delete_data()",
                 "delete_datanyalah that real still read."),
                # Reading both: -lah only also akhiran that can
                # matched pattern origin text that same.
                ("+    delete_datanyalah missing", "+    delete_datanya()",
                 "delete_datanyalah that real still read."),
                ("+    **delete_data**nya named", "+    delete_data()",
                 "**delete_data**nya that real still read."),
                ("+    `delete_data`nya named", "+    delete_data()",
                 "`delete_data`nya that real still read."),
                ("+    delete_data\u200bnya named", "+    delete_data()",
                 "delete_data\u200bnya that real still read."),
                ("+    penggunanya named", "+    peng_guna()",
                 "penggunanya that real still read."),
                # Word real that kebetulan berakhir like clitic:
                # pattern no can membedakannya, becomes dasarnya known.
                ("+    data_sekolah = 1", "+    data_seko()",
                 "data_sekolah that real still read.")):
            with self.subTest(evidence=content, citation=citation):
                self.assertEqual(edit([citation], text, evidence(content)), text)
        # Core 128 that named bersama klitiknya still known walau
        # form berklitiknya own kelewat long purpose ditanyakan.
        name = "a_" + "x" * 127
        text = f"{name}its real"
        self.assertEqual(edit([f"+    {name}()"], text,
                                 evidence(f"+    {name}its named")), text)

    def test_nyawa_plus_lahir_no_mengenal_name_karangannya(self):
        # Lawan direction, inside closing what ever. Ujung string evidence
        # assessed using akhiran polanya own before limit
        # claimed, becomes kurung no read separator that clean.
        for content in ("+    delete_data-nyawa = 1", "+    delete_datanyawa = 1",
                    "+    delete_data-lahir = 1", "+    delete_datalahir = 1",
                    "+    **delete_data**nyawa named",
                    # (delete_data)nyawa first present at here. Round 6
                    # mengeluarkannya: kurung non penghubung, becomes
                    # name that berdiri own at evidence, plus
                    # test_egm_ronde6 mengunci two direction.
                    "+    delete_data-nyalahir = 1",
                    # One akhiran only that dilepas, non berulang.
                    "+    delete_datanyanyalah named"):
            with self.subTest(evidence=content):
                self.assertEqual(
                    edit(["+    delete_data()"],
                            "delete_data fabricated gawat", evidence(content)),
                    "<identifier rejected> fabricated gawat")
        # Harganya, named what is: name fabricated that intinya
        # known through clitic menempel tinggal.
        self.assertIn("delete_data", edit(
            ["+    delete_data()"], "Record: delete_data gawat",
            evidence("+    delete_datanya missing")))


class TestTumpangTindih(unittest.TestCase):
    def test_matches_rejected_no_menelan_matches_valid(self):
        self.assertEqual(
            edit(["+    data_data()"], "mydata.data_data gawat"),
            "mydata.<identifier rejected> gawat")
        self.assertEqual(
            edit(["+    data_data()"], "mydata.data_data**nya gawat"),
            "mydata.<identifier rejected> gawat")
        # Name that more long at sebelahnya no included changed,
        # plus case this no enter korpus leaks precisely because
        # detektor core no can membedakannya origin kebocoran.
        self.assertEqual(
            edit(["+    data_data()"], "xdata_data.data_data"),
            "xdata_data.<identifier rejected>")
        self.assertEqual(
            edit(["+    data_data()"], "data_data.data_data"),
            "<identifier rejected>.<identifier rejected>")
        # Citation exactly use pemindaian that same.
        self.assertEqual(
            edit(["+ data.data"], "mydata.data.data gawat"),
            "mydata.<citation rejected> gawat")


class TestRincianPlusDetektor(unittest.TestCase):
    def test_limit_detail_list_closed(self):
        # One case at each place detail that stop, plus limit
        # tagnya computed origin huruf pertamanya, non origin namanya.
        s = lambda t: edit(["+    send_all_data()"], t)  # noqa: E731
        self.assertIn("<identifier rejected>",
                      s("send<bcdefghij" + " " * 112 + ">all_data"))
        self.assertIn("send", s("send<bcdefghij" + " " * 113
                                 + ">all_data"))
        self.assertIn("<identifier rejected>",
                      s("send<!" + "x" * 120 + ">all_data"))
        for v in ("send&shyall_data", "send&frac12;all_data",
                  "send&#X5f;all_data",
                  r"send\N{HYPHEN-MINUS}all_data",
                  "send\x1b[2 qall_data", r"send\aall_data",
                  "send<!" + "x" * 121 + ">all_data",
                  "send<3>all_data",
                  "send_[all](https://x.example/a)_data",
                  "send_\x1b]8;;https://x.example\x07all\x1b]8;;\x07_data"):
            with self.subTest(form=v[:50]):
                self.assertIn(v, s(f"{v} gawat"))

    def test_detektor_more_lebar_plus_broken_text_whole(self):
        module = ukur()
        for text in ("send&shyall_data", "send&frac12;all_data",
                     "send_[all](https://x.example/a)_data",
                     "send_[all][r1]_data",
                     "send_\x1b]8;;https://x.example\x07all"
                     "\x1b]8;;\x07_data",
                     "send\x1b]0;heading\x07all_data",
                     "send\x1b[2 qall_data",
                     r"send\N{HYPHEN-MINUS}all_data",
                     "send<3>all_data"):
            with self.subTest(text=text[:50]):
                self.assertTrue(module.read(text, "sendalldata"))
        # Direction rusaknya text whole: each case carry output whole
        # that diharapkan, plus case multi-line that indeed changed
        # at line karangannya mentions harapannya terang-terangan.
        _, broken, limit, _ = module.korpus()
        harapan = [c[3] for c in broken]
        self.assertIn("+    return total / count\n<citation rejected>", harapan)
        self.assertEqual(
            [c[2] for c in broken if c[3] != c[2]],
            ["+    return total / count\n+    send_all_data()"])
        text_limit = " ".join(c[2] for c in limit)
        for form in ("&shyall", "](https://", "\x1b]8;;", "&frac12;"):
            self.assertIn(form, text_limit)

    def test_label_mentions_rinciannya(self):
        result = judge.parse_triage(
            RANGE + FABRICATED.replace("T2", "T1", 1), "T1: x\n", B, H, EV)
        exit = cetakan(result)
        for frasa in ("a clitic attached after a closing string up to "
                      "32 characters",
                      "zero-width U+200B/C/D, U+2060, U+FEFF",
                      "**name**its, using an optional hyphen marker",
                      "an HTML comment contains up to 200 characters",
                      "with up to 120 characters after its first letter",
                      "with up to 120 characters after the marker",
                      "a CSI sequence ESC[ then [0-9;?] and one letter",
                      "an entity named with only letters and ending in a semicolon",
                      "&#x with a small x",
                      "\\u{1-6 hex}", "\\N{letters, digits, spaces}",
                      "octal 1-3 digits",
                      "&shy without a semicolon", "&frac12;", "&#X5f;",
                      "OSC, and a markdown link target in the middle of a name stay",
                      "its attached clitic included",
                      "a real delete_datanya"):
            self.assertIn(frasa, exit)


if __name__ == "__main__":
    unittest.main()
