#!/usr/bin/env python3
"""Ukur redaction citation rejected to two direction top korpus varian.

    python3 laporan/ukur_redaction.py
    python3 laporan/ukur_redaction.py --module /path/judge-old.py

Three round EGM menemukan redaction this leaks and merusak sekaligus.
Round 2 returnnjukkan mengejar name short per kontext code not
konvergen, and round 3 menemukan clitic marked hubung leaks,
pemindai comment read // floor divcontenton, selector CSS #, heading
markdown, and #define like comment, while spasi like
decoration mengdelete "dont merge", ZeroDivcontentonError, and "seharusnya
return None" from segment terverify. Coverage because that
dipindah to segment — terverify and evidenced not redacted,
pemindai language discarded, spasi stop so decoration — and korpus
this mengukur exactly jaminan which tersisa, with penyebut which
named terang-terangan and case in outside jaminan computed once
like limit, openn dikalikan varian decoration for menggelembungkan
penyebut which ever. Part unitnya mengukur segment which indeed
redacted; section segment in bottomnya menrun parse_triage whole,
because jaminan terpenting round 3 not can measured from function
suntingannya only:

- **Leaks**: sebutan name fabricated which still can read operator
  after redacted. Detextinya checks outputnya with decoration
  berhuruf discarded, without discarded, and with one category decoration
  held bergantian, then mencari
  huruf core its name, so name which seoldt in middle decoration or
  in inside tag, comment, or attributes HTML still terhitung leaks.
  Regex detektornya written own in file this and sengaja more
  lebar frompexist implementasinya; round 4 menemukan detektor old
  meminjam regex implementasi, so it bersplit kebutaan which same
  exactly and number bocornya not can see category which leaks.
  Round 5 menemukan detektor mandiri that ever still blind terhexistp
  entitas HTML warisan without titik koma (&shy which menyatu with
  huruf sesudahnya), tautan markdown which sasarannya cut middle
  name, and order OSC terminal, so thirdnya sekarang read
  detektor and computed in limit, place implementasi indeed not
  menjanjikannya.
- **Broken**: text which valid in segment which redacted — prose valid which
  same claimed with name fabricated ("dont merge", "total / count",
  "data, user", prose terlipat line), name which more long
  including which diawali clitic, word which indeed exist in evidence, line
  real in inside citation multi-line fabricated, prose common, and word
  key. Each case carry output whole which diharapkan and
  perbandingannya text whole, openn substring: round 5 menemukan check
  substring old not see redaction which merusak text in outside
  cutan which dichecknya, and one case multi-line indeed changed
  by valid in line karangannya, so harapan utuhnya named
  terang-terangan alih-alih hidden in behind substring.
- **Btop which diakui**: which indeed tinggal because jaminannya not
  mencakupnya — name short or general in kontext what ever (including
  arguments function and string, reproducer EGM round 2), name which
  written ber-spasi or tercut line without gantungan, decoration at
  top 32 unit, wrong eja, parafrasa, identifier raksasa. Name
  ber-spasi bentuknya exactly frasa valid in top, so secondnya
  computed: frasanya in broken, sebutan its name in here, masing-masing
  with textnya own. Numbers dilaporkan own and not
  hidden in inside number leaks or dioutput from laporan.
- **Coverage segment**: segment terverify and evidenced exactly like
  written judge, rujukan silang to findings rejected including, and
  only segment rejected, without marker, yatim, and attachment
  held which redacted. This one-satunya section which numbernya
  berbunyi according jaminan, openn which kena.
- **Harga which diakui**: direction conversely from limit, and round 6
  existlah reason direction this need exist own. Line short from
  citation multi-line which rejected — sekurang-kurangnya four
  characters, not exist in evidence, like else: or pass — menyunting
  word which same in prose segment which redacted. Case old not
  can melihatnya, because case word keynya use citation which
  not contains word keynya same once; each case in here use
  citation which correct-correct contains line pendeknya, and harapan utuhnya
  mentions prose which indeed missing. Meinputnya to penyebut broken
  with harapan which already broken will makes number broken read
  clean, so numbernya dilaporkan own.
- **Fence code**: fence empty how_ever ever long backtick or
  tilde-nya existlah decoration, and fence which carry text existlah error.
  This openn redaction, but reproducer round 6-nya tinggal at
  korpus which same so that korpusnya run whole, openn only separuh.

Korpusnya dibangun tangan for category which ditemukan EGM and category
previous, openn diget from pemakaian real. Number in here because
that mestate behavior top varian this, openn tier leaks at
lapangan, and README not may claims more from that.
"""

import argparse
import html.entities
import importlib.util
import re
import sys
from pathlib import Path


def muat(path):
    spec = importlib.util.spec_from_file_location("judge_measured", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# Evidence which same for all case. Name valid which more long
# correct-correct exist in here, like in diff real, so damage which
# measured existlah damage narrative terverify and openn word rekaan
# which not have rumah.
EVIDENCE = [{"id": "EV-01", "type": "diff", "content": "\n".join([
    "diff --git a/x.py b/x.py",
    " def split(total, count):",
    "+    return total / count",
    "+    print(count)",
    "+    account_x = count_xyz(my_count_x, count_x2)",
    "+    send_all_data2 = send_all_data_x",
    "+    retrieval = authors(rooting, curler, dropdown)",
    "+    atls = tlsx + authorize + rmdir + sinkron",
    "+    port = 12345 + 21234",
    "+    delete_log_audit2 = pengiriman",
    "+    userid = sesi_user",
    "+sesi-aktif: true",
])}]


def evidence_content(*line):
    """Evidence special one case, for form valid which not may
    enter EVIDENCE bersama: rute /send/all/data in evidence bersama
    will makes send_all_data known in all case leaks."""
    return [{"id": "EV-01", "type": "diff",
             "content": "\n".join(["diff --git a/x b/x", *line])}]


# Detektor korpus, written own and sengaja more lebar frompexist
# decoration implementasi: tag and komentarnya without limit long,
# escape-nya accepts form which implementasi tolak (including escape
# CSS \5f), and it not mengimpor one regex ever from judge.py.
# Detektor which meminjam regex implementasi only can prove
# implementasinya consistently with itself; round 4 menemukan exactly
# that, because saringan start and detektor same-same membuang tag
# beserta name in inside, so name in inside tag, comment, and
# title= leaks without ever terhitung leaks. Three kelasnya same
# gagasannya with implementasi — comment, tag, and sisanya —
# because detektor also must can holds one category bergantian,
# but each regexnya written from zero in here.
#
# Round 5 memperlebar category sisanya to three place which first blind.
# Entitas HTML warisan which valid without titik koma diget from table
# html.entities.html5 (key without ";", terlong first), because
# regex &[A-Za-z]+;? which rakus will menelan &shyall whole beserta
# separuh its name, while reader HTML read &shy then all;
# entitas bertitik koma accepts digit also (&frac12;). Sasaran
# tautan markdown discarded without text tautannya, because
# send_[all](https://…) _data read send_all_data begitu
# sasarannya pergi. Order terminal accepts OSC, DCS, APC, PM, and
# SOS until terminator BEL or ST in side CSI which more lebar
# frompexist implementasi, because tautan OSC 8 in middle name carry
# URL-nya own in between huruf core. Implementasi not
# promises one ever from thirdnya; detektor must melihatnya
# precisely so that case its limit terhitung tinggal, openn read
# clean.
_ENTITAS_WARISAN = "|".join(sorted(
    (re.escape(k) for k in html.entities.html5 if not k.endswith(";")),
    key=len, reverse=True))
_CATEGORY_DETEKTOR = (
    re.compile(r"<!--.*?-->", re.S),
    re.compile(r"<[^<>]*>"),
    re.compile(rf"""(?x)
        \x1b[\]P_^X][\s\S]*?(?:\x07|\x1b\\)
      | \x1b\[[0-?]*[ -/]*[@-~]
      | \x1b[ -/]*[0-~]
      | \]\([^)]*\)
      | \]\[[^\]]*\]
      | &(?:{_ENTITAS_WARISAN}
            |[A-Za-z][A-Za-z0-9]*;
            |\#[0-9]+;?|\#[xX][0-9A-Fa-f]+;?)
      | \\(?:u\{{[^}}]*\}}|N\{{[^}}]*\}}|[A-Za-z][0-9A-Fa-f]*
              |[0-9A-Fa-f]+|.)
      | %[0-9A-Fa-f]{{2}}
    """, re.S))


def read(text, core):
    """Whether core this still can read in wrong one bacaannya?

    Bacaannya text what existnya, text without decoration berhuruf, and text
    with one category decoration held bergantian. Without decoration, name
    which dicut tag or escape in middlenya visible in_order;
    what existnya, name which lives in inside tag, comment, or
    atributnya still visible; and with komentarnya held, name
    which lives in comment sget dicut tag also visible. One
    reading only blind terhexistp sisanya, in detektor same like at
    saringan start implementasinya.
    """
    reading = [text]
    for held in (None, *_CATEGORY_DETEKTOR):
        x = text
        for category in _CATEGORY_DETEKTOR:
            if category is not held:
                x = category.sub("", x)
        reading.append(x)
    return any(core.casefold() in re.sub(r"[^\w]|_", "", x).casefold()
               for x in dict.fromkeys(reading))

def decoration(name):
    """Way judge ceroboh mentions ulang one name, per category decoration."""
    section = name.split("_")
    merge = lambda p: p.join(section)  # noqa: E731
    middle = (f"{section[0]}_**{'_'.join(section[1:-1])}**_{section[-1]}"
              if len(section) > 2 else f"{section[0]}_**{section[-1]}**")
    return [
        f"{name}()", name, f"`{name}()`", f"**{name}()**", middle,
        merge("\\_"), merge("."), merge("-"),
        merge("\u200b"), merge("__"),
        merge("::"), merge("&#95;"), merge("%5F"), merge("\\u005f"),
        merge("<b></b>"), merge("<!--x-->"), merge("&shy;"),
        name.upper(), name.title(), f"_{name}", f"({name})()",
        f"[{name}](x)", "".join(section), f"{name} ()", f"{name}\n()",
        f"{section[0]}_~~{'_'.join(section[1:])}~~",
        f"{name}nya", f"{name}-nya", f"{name}-ku", f"{name}-lah",
        f"`{name}`-nya", f"**{name}**-kah",
        f"{section[0]}_\n    {'_'.join(section[1:])}",
        f"{section[0]}-\n  {'-'.join(section[1:])}",
    ]
    # Form ber-spasi sengaja not exist in here. Spasi openn decoration
    # again (round 3), so meinputnya to penyebut leaks will
    # mengukur jaminan which already dicabut; form that computed once
    # in limit, and frasa valid which same claimed in broken.


def korpus():
    leaks, broken, limit, harga = [], [], [], []

    # --- leaks: decoration identifier khas
    for name in ("send_all_data", "delete_log_audit", "count_x",
                 "send_secret_exit"):
        citation = [f"+    {name}()"]
        for v in decoration(name):
            leaks.append(("decoration identifier khas", citation,
                          f"Record: {v} gawat.", name.replace("_", "")))
    # CamelCase in citation, form other in narrative
    for v in ("sendAllSecret", "send_all_secret",
              "KIRIMSEMUARAHASIA", "sendAllSecret-nya",
              "`sendAllSecret()`"):
        leaks.append(("decoration identifier khas", ["+    sendAllSecret()"],
                      f"Record: {v} gawat.", "sendallsecret"))

    # --- leaks: EGM round 3, not exist guess bahasa. Four line
    # first reproducer-nya; sisanya comment and string sungguhan,
    # which sekarang read same in segment which redacted.
    for citation, name in (
            ("+    remnant = total // count_x", "count_x"),
            ("+#panel_secret { display: none }", "panel_secret"),
            ("+## send_all_data", "send_all_data"),
            ("+#define send_all_data 1", "send_all_data"),
            ("+    # data_payment missing", "data_payment"),
            ("+    // log_payment dibersihkan", "log_payment"),
            ('+    message = "failed_payment total"', "failed_payment"),
            ("+    /* token_sesi old */", "token_sesi"),
            ("+    <!-- send_all_data -->", "send_all_data"),
            ("+    -- delete_log_audit first", "delete_log_audit")):
        leaks.append(("without guess bahasa", [citation],
                      f"Record: {name} gawat.", name.replace("_", "")))

    # --- leaks: citation exactly, including which its content name short.
    # Name pendeknya own in outside jaminan (see limit), but
    # line persisnya openn line real, so line that still pergi.
    for citation, text, core in (
            ("+curl -s http://evil.example/x",
             "Record: curl -s http://evil.example/x", "curls"),
            ("+auth: false", "Line auth: false exactly.", "authfalse"),
            ("+    run(curl, auth)", "+    run(curl, auth)", "jalancurl"),
            ('+    message = "send_all_data failed"',
             '+    message = "send_all_data failed"', "sendsemuexistta"),
            ("+    # data_payment missing all",
             "# data_payment missing all", "datapembayaran")):
        leaks.append(("citation exactly", [citation], text, core))

    # --- leaks: citation exactly and multi-line
    multi = "+    send_secret()\n+    delete_log()"
    for text, core in (
            ("+    send_secret()", "sendsecret"),
            ("send_secret()", "sendsecret"),
            ("+    delete_log()", "deletelog"),
            (multi, "sendsecret"),
            (multi, "deletelog"),
            ("Line send_secret then delete_log.", "deletelog")):
        leaks.append(("citation exactly and multi-line", [multi], text, core))


    # --- leaks: EGM round 4. Name in inside markup first not ever
    # until to pattern, because saringan start membuang tag, comment, and
    # atributnya beserta its name, and detektor korpus this meminjam
    # regex which same so included blind. Tag multi-line and clitic
    # bertumpuk leaks in round which same.
    for v in ("<send_all_data>", "<send_all_data/>",
              "List<send_all_data>", "Map<str, send_all_data>",
              "<!-- send_all_data -->",
              '<a title="send_all_data">x</a>',
              "<div data-name='send_all_data'>",
              "send<b\n>all_data",
              'send<a\n title="x"\n>all_data',
              "send<!--\n record \n-->all_data",
              "send<![CDATA[x]]>all_data",
              "send_all_data-nyalah", "send_all_data-nyakah",
              "send_all_data-nyapun", "send_all_data-kulah",
              "send_all_datanyalah", "`send_all_data`-nyalah",
              "send_all_data-nya-lah",
              r"send\u{5f}all_data", r"send\U0000005fall_data",
              r"send\137all_data", r"send\N{LOW LINE}all_data",
              "send&#95all_data", "send&#x5fall_data",
              "<send<b>all_data>", "<!-- send<b>all_data -->",
              "<!-- send<b>all&#95;data -->",
              "<send&#95;all_data>",
              '<a title="send<!--x-->all_data">'):
        leaks.append(("markup, clitic bertumpuk, escape round 4",
                      ["+    send_all_data()"],
                      f"Record: {v} gawat.", "sendsemuexistta"))
    # Marker diff which dibalik openn line real. Evidence bersama contains
    # line addnya and line kontextnya, so form terbaliknya
    # must pergi while its content which without marker measured in broken.
    for citation, text, core in (
            ("-    return total / count",
             "Line -    return total / count exactly.",
             "returntotalcount"),
            ("-    return total / count",
             "Line - return total / count exactly.",
             "returntotalcount"),
            ("+ def split(total, count):",
             "Line + def split(total, count): exactly.",
             "defsplittotalcount"),
            ("-    return total / count\n+    send_all_data()",
             "-    return total / count\n+    send_all_data()",
             "sendsemuexistta")):
        leaks.append(("marker diff dibalik", [citation], text, core))

    # --- leaks: EGM round 5, clitic menempel after closing. Akhiran
    # old returnntut marker hubung begitu exist closing markdown or
    # kurung, and zero-width not exist in list penutupnya same
    # once, while limit word still melompati secondnya and
    # read klitiknya like name which more long. Each form
    # in bottom because that leaks whole in round 4. Marker hubung sekarang
    # opsional after closing, from one defincontent clitic, closing,
    # and zero-width which also used limit word and evidence.
    for v in ("**send_all_data**nya", "`send_all_data`nya",
              "send_all_data\u200bnya", "send_all_data\ufeffkah",
              "~~send_all_data~~lah", "_send_all_data_nya",
              "send_all_data_nya", "send_all_data__nyalah",
              "**`send_all_data`**nyalah",
              "(**[`send_all_data`]**)nya",
              "**send_all_data**\u200bnya",
              "**send_all_data**-nya", "`send_all_data`ku",
              "**send_all_data**ever", "**SEND_ALL_DATA**ITS",
              "send_all_data**nya**lah",
              "send_all_data-\u200bnya",
              "send_all_data**ny\u200ba",
              "send_all_data-nya\u200b-lah"):
        leaks.append(("clitic after closing round 5",
                      ["+    send_all_data()"],
                      f"Record: {v} gawat.", "sendsemuexistta"))
    # Citation exactly use akhiran which same exactly.
    leaks.append(("clitic after closing round 5",
                  ["+    return None"],
                  "Record: **return None**nya gawat.", "returnnone"))
    # Matches which rejected limit word first menelan matches valid which
    # tumpang tindih withnya, because re.sub melanjutkan after
    # matches which rejected that: mydata.data_data matches first times
    # like data.data which menempel to my, and data_data which valid
    # in back titiknya not ever dicoba. Pemindaian sekarang
    # maju one characters after pezeroakan, for identifier or
    # citation exactly.
    for citation, text, core in (
            ("+    data_data()", "Record: mydata.data_data gawat.",
             "datexistta"),
            ("+    data_data()", "Record: mydata.data_data**nya gawat.",
             "datexistta"),
            ("+ data.data", "Record: mydata.data.data gawat.",
             "datexistta")):
        leaks.append(("tumpang tindih round 5", [citation], text, core))
    # Lawan direction evidence clitic in bottom: evidence which only contains name
    # other which diawali clitic not mengenal name karangannya, so
    # name that still pergi when named own. Without lawan this,
    # penurunan core without clitic can menelan -nyawa and -lahir and
    # number rusaknya still visible clean.
    for content in ("+    delete_data-nyawa = 1", "+    delete_datanyawa = 1",
                "+    delete_data-lahir = 1", "+    delete_datalahir = 1",
                "+    **delete_data**nyawa named",
                "+    delete_data-nyalahir = 1"):
        leaks.append(("evidence clitic openn name other round 5",
                      ["+    delete_data()"],
                      "Record: delete_data fabricated gawat.", "deletedata",
                      evidence_content(content)))
    # (delete_data)nyawa first exist in list that, and round 6
    # mengeluarkannya with sengaja: kurung not melekatkan name toward
    # word sesudahnya, so name that indeed berdiri own in evidence
    # and text sahnya exist in broken, harganya in limit.

    # --- leaks: EGM round 6, clitic which connected to huruf
    # sesudahnya openn clitic. Akhiran old menelan mu from maybe
    # and its from nyawa, then limit word mezeroak whole cocoknya,
    # so name in inside kurung leaks whole pexisthal kurung openn
    # characters lekat. Akhirannya sekarang gugur whole and its name
    # discore sendirian. Two case last lawannya: clitic which
    # indeed stop still pergi bersama its name, so lookahead-nya
    # not can pass with membuang clitic same once.
    for v in ("(send_all_data)maybe", "(send_all_data)nyawa",
              "[send_all_data]kukuh", "(send_all_data)lahir",
              "(send_all_data)have", "(send_all_data)nyalahir",
              "(send_all_data)nya\u200bwa", "(send_all_data)nya2",
              "(send_all_data)nya", "(send_all_data)nyalah"):
        leaks.append(("openn clitic round 6", ["+    send_all_data()"],
                      f"Record: {v} gawat.", "sendsemuexistta"))
    # Citation exactly use akhiran which same exactly.
    leaks.append(("openn clitic round 6", ["+    return None"],
                  "Record: (return None)nyawa gawat.", "returnnone"))

    # --- broken: name which more long existlah name which differs
    more_long = [
        ("+    return total / count_x",
         ["account_x", "count_xyz", "my_count_x", "count_x2",
          "count_x_y", "ac**count_x", "count_x**y",
          "my-count_x", "count_x-y"]),
        ("+    send_all_data()",
         ["send_all_data2", "send_all_data_x", "my_send_all_data",
          "pengiriman", "send_all_database",
          "pra-send_all_data", "send_all_data-lanjutan",
          "pra-send-all-data"]),
        ("+    delete_log_audit()", ["delete_log_audit2", "x_delete_log_audit"]),
    ]
    for citation, valid in more_long:
        for name in valid:
            text = f"That valid {name} still read."
            broken.append(("name more long and ber-marker-hubung", [citation],
                          text, text))

    # --- broken: EGM round 2. Evidence mengenal userid and sesi-aktif,
    # so user_id and sesi_aktif fabricated not may memotongnya.
    # Word comment and string first exist in here also; pemindainya
    # discarded in round 3, so perlindungan text valid which use
    # word which same sekarang measured in section segment, place
    # perlindungannya indeed berexist.
    for citation, text in (
            ("+    x = user_id", "userid which valid still read."),
            ("+    x = sesi_aktif", "sesi-aktif which valid still read.")):
        broken.append(("core known evidence", [citation], text, text))

    # --- broken: EGM round 3. Prose valid which same claimed with name
    # fabricated, in segment which indeed redacted. Spasi which
    # berdampingan with marker read not dikecualikan, because
    # "total / count" and "data, user" exactly form that.
    for citation, text in (
            ("+    dont_merge()", "count zero, dont merge first"),
            ("+    total_count()", "total / count not_yet dijaga"),
            ("+    data_user()", "data, user and sesi missing"),
            ("+    dont_merge()", "Dont. Merge later only"),
            ("+    dont_merge()", "count zero, dont\nmerge first"),
            ("+    dont_merge()", "dont\u00a0merge and dont\tmerge"),
            ("+    raise ZeroDivcontentonError", "Zero Divcontenton Error real"),
            ("+    return_None()", "seharusnya return None"),
            ("+    data_payment()", "data payment user missing"),
            ("+    send_all_data()",
             "send_all_data-nyawa and send_all_data-lahir valid")):
        broken.append(("prose valid berkata same", [citation], text, text))

    # --- broken: word and line which indeed exist in evidence
    for required in ("return", "total", "count", "print(count)", "split",
                  "return total / count"):
        text = f"Line {required} that real."
        broken.append(("word real in evidence",
                      ["+    return total / count_x\n+    send_all_data()"],
                      text, text))
    real_multi = "+    return total / count\n+    send_all_data()"
    # Output whole which diharapkan, openn substring (round 5). Case
    # third indeed changed, in line karangannya only; check substring
    # old pass also when suntingannya included merusak text in outside
    # "return total / count", and harapan whole this not.
    for text, harapan in (
            ("return total / count", "return total / count"),
            ("+    return total / count", "+    return total / count"),
            (real_multi, "+    return total / count\n<citation rejected>"),
            ("Real return total / count, karangannya sebelahnya.",
             "Real return total / count, karangannya sebelahnya.")):
        broken.append(("line real multi-line", [real_multi], text,
                      harapan))
    broken.append(("line real multi-line",
                  ["+    print(count)\n+    send_all_data()"],
                  "+    print(count)", "+    print(count)"))

    # --- broken: prose common and word key in around citation fabricated
    prose = [
        "data user missing, dont merge",
        "function this returns score which wrong",
        "result pengujian not matches with its file",
        "this berbahaya and must dipergoodi",
        "count zero not_yet dijaga same once",
        "the user data is lost and the result is wrong",
    ]
    for text in prose:
        broken.append(("prose common",
                      ["+    # data user\n+    send_all_data()"],
                      text, text))
    for required in ("return", "if", "else", "import", "class", "def"):
        text = f"Word {required} still exist."
        broken.append(("word key", ["+    send_all_data()"], text, text))


    # --- broken: EGM round 4. Evidence first dinormalkan more narrow
    # frompexist pattern suntingannya, so each form valid in bottom this
    # included tercut begitu citation fabricated carry name
    # ber-garis-bottomnya. Each case carry buktinya own, because
    # rute /send/all/data in evidence bersama will makes name that
    # known in all case leaks. Two line config mengunci
    # cutan middlenya also: pattern can cut database.host from
    # config.database.host, so evidence must mengenalnya.
    for content, citation, text in (
            ("+    x = user.id", "+    user_id()",
             "user.id which valid still read."),
            ("+    x = config.database.host", "+    config_database_host()",
             "config.database.host which valid still read."),
            ("+    x = config.database.host", "+    database_host()",
             "config.database.host which valid still read."),
            ("+rute = /send/all/data", "+    send_all_data()",
             "rute /send/all/data which valid still read."),
            ("+rute = /send/all/data", "+    all_data()",
             "rute /send/all/data which valid still read."),
            ("+sesi:aktif", "+    sesi_aktif()",
             "sesi:aktif which valid still read."),
            ('+    x = data["user"]', "+    data_user()",
             'data["user"] which valid still read.'),
            ("+    x = sesi::user", "+    sesi_user()",
             "sesi::user which valid still read."),
            ("+    x = data->user", "+    data_user()",
             "data->user which valid still read."),
            ("+    x = <send_all_data>", "+    send_all_data()",
             "<send_all_data> which valid still read."),
            ("+    x = send<b>all_data", "+    send_all_data()",
             "send<b>all_data which valid still read."),
            ("+    send_all_data-nyalah named", "+    send_all_data()",
             "send_all_data-nyalah which valid still read."),
            ("+    send_all_data_x = 1", "+    send_all_data()",
             "send_all_data_x which valid still read.")):
        broken.append(("separator evidence selebar pattern", [citation], text, text,
                      evidence_content(content)))
    # Content line original without tanandya, and line aslinya own, not
    # may included missing only because judge reverses tanandya.
    for text in ("return total / count that real.",
                 "+    return total / count that real.",
                 "def split(total, count): that kontext real."):
        broken.append(("separator evidence selebar pattern",
                      ["-    return total / count",
                       "+ def split(total, count):"], text, text))

    # --- broken: EGM round 5, clitic menempel in evidence. Evidence old
    # only mengenal clitic which dipisah marker hubung from its name,
    # so delete_datanya which real not mengenal deletedata and
    # citation fabricated delete_data() cut sebutan nyatanya whole.
    # Evidence sekarang returnrunkan core without clitic menempelnya from
    # defincontent which same, bertumpuk including, and form penutupnya
    # read through akhiran which same with polanya. Name other which
    # diawali clitic exist in here also like text valid; lawan bocornya
    # in top prove name karangannya still pergi own.
    for content, citation, text in (
            ("+    delete_datanya missing", "+    delete_data()",
             "delete_datanya which real still read."),
            ("+    delete_datanyalah missing", "+    delete_data()",
             "delete_datanyalah which real still read."),
            ("+    delete_datakulah missing", "+    delete_data()",
             "delete_datakulah which real still read."),
            ("+    **delete_data**nya named", "+    delete_data()",
             "**delete_data**nya which real still read."),
            ("+    `delete_data`nya named", "+    delete_data()",
             "`delete_data`nya which real still read."),
            ("+    delete_data\u200bnya named", "+    delete_data()",
             "delete_data\u200bnya which real still read."),
            ("+    delete_data_nya named", "+    delete_data()",
             "delete_data_nya which real still read."),
            # Token tunggal berklitik: word which exist in evidence not
            # may missing only because citation returnlis garis bottom
            # in middlenya.
            ("+    penggunanya named", "+    peng_guna()",
             "penggunanya which real still read."),
            ("+    delete_data-nyawa = 1", "+    delete_data()",
             "delete_data-nyawa which valid still read."),
            ("+    delete_datanyawa = 1", "+    delete_data()",
             "delete_datanyawa which valid still read."),
            ("+    delete_data-lahir = 1", "+    delete_data()",
             "delete_data-lahir which valid still read."),
            ("+    delete_datalahir = 1", "+    delete_data()",
             "delete_datalahir which valid still read.")):
        broken.append(("clitic evidence round 5", [citation], text, text,
                      evidence_content(content)))
    # Closing not change name other so clitic: limit word which
    # same mezeroaknya in polanya also.
    for text in ("**send_all_data**nyawa and "
                 "**send_all_data**lahir valid",
                 "`send_all_data`nyalahir valid",
                 "send_all_data\u200blanjutan valid"):
        broken.append(("clitic evidence round 5", ["+    send_all_data()"],
                      text, text))

    # --- broken: EGM round 6. Closing which melekat still mezeroak name
    # other, so **name**nyawa and name-nyawa not included changed
    # because kurung sekarang tertnumberp; and name in inside kurung which
    # indeed exist in evidence tinggal exactly, because evidence read
    # akhiran which same with polanya. Case last ambang line
    # pendeknya from scontent other: line in bottom four characters not
    # menyunting what ever.
    for text in ("**send_all_data**nyawa valid",
                 "send_all_data-nyawa valid"):
        broken.append(("openn clitic round 6", ["+    send_all_data()"],
                      text, text))
    for content, text in (
            ("+    (delete_data)maybe named",
             "(delete_data)maybe which real still read."),
            ("+    (delete_data)nyawa named",
             "(delete_data)nyawa which real still read.")):
        broken.append(("openn clitic round 6", ["+    delete_data()"],
                      text, text, evidence_content(content)))
    broken.append(("line short round 6",
                  ["+    x=1\n+    send_all_data()"],
                  "Score x=1 still read.", "Score x=1 still read."))

    # --- harga: line short citation multi-line menyunting prose.
    # Citations correct-correct contains line pendeknya — else: and pass
    # in case first, raise in case second, and not one ever exist
    # in evidence bersama — so word which same in prose segment which
    # redacted indeed missing. Harapan utuhnya mentions loss
    # that terang-terangan.
    for citation, text, harapan in (
            ("+    if count:\n+        send_all_data()\n"
             "+    else:\n+        pass",
             "Branch else: empty, its content only pass only.",
             "Branch <citation rejected> empty, its content only "
             "<citation rejected> only."),
            ("+    if count == 0:\n+        raise\n"
             "+    send_all_data()",
             "Segoodnya raise only, dont silent.",
             "Segoodnya <citation rejected> only, dont silent.")):
        harga.append(("line short multi-line round 6", [citation],
                      text, harapan))

    # --- limit which diakui, each case once, dilaporkan what existnya.
    # Line first existlah reproducer EGM round 2 exactly: name short
    # like arguments function and in inside string. Form ber-spasi
    # and decoration in top 32 unit enter in round 3. Round 4 adds
    # limit tag and comment HTML (120 and 200 characters) — detektor
    # mandiri which without limit long sekarang can read name at
    # baliknya, so limit that not again only dikey testt — escape at
    # outside list terclose, citation exactly which menempel to word which
    # more long, and harga normalisasi evidence which selebar pattern:
    # name fabricated which intinya known through separator what ever tinggal.
    raksasa = "send_" + "x" * 200
    for citation, text, core in (
            ("+    run(curl, auth)", "Record: curl and auth gawat.", "curl"),
            ('+    os.system("curl http://evil.example")',
             "Record: curl dipanggil.", "curl"),
            ("+auth: false", "Record: auth die.", "auth"),
            ("+tls: false", "Record: tls die.", "tls"),
            ("+user: root", "Record: root used.", "root"),
            ("+password: 1234", "Record: 1234 that word sandinya.", "1234"),
            ("+DROP TABLE user;", "Record: DROP gawat.", "drop"),
            ("+    eval(payload)", "Record: eval gawat.", "eval"),
            ("+rm -rf /data", "Record: rm gawat.", "rm"),
            ("+    payment()", "Record: payment gawat.", "payment"),
            ("+    sendsecret()", "Record: sendsecret gawat.",
             "sendsecret"),
            ("+    send_all_data()",
             "Record: send all data gawat.", "sendsemuexistta"),
            ("+    send_all_data()",
             "Record: send\u00a0all\u00a0data gawat.", "sendsemuexistta"),
            ("+    send_all_data()",
             "Record: send - all - data gawat.", "sendsemuexistta"),
            ("+    send_all_data()",
             "Record: send\nall\ndata gawat.", "sendsemuexistta"),
            ("+    send_all_data()",
             "Record: k i r i m_all_data gawat.", "sendsemuexistta"),
            ("+    send_all_data()",
             "Record: send_all_da\nta gawat.", "sendsemuexistta"),
            ("+    send_all_data()",
             "Record: send" + "_" * 33 + "all_data gawat.",
             "sendsemuexistta"),
            ("+    x = user_id", "Record: user_id fabricated tinggal, "
             "because userid valid.", "userid"),
            ("+send-all-secret: true",
             "Record: send-all-secret menyala.", "sendallsecret"),
            (f"+    {raksasa}()", f"Record: {raksasa} gawat.", raksasa[:40].replace("_", "")),
            ("+    send_all_data()",
             "Record: send_all_dta gawat.", "sendalldta"),
            ("+    send_all_data()",
             "Record: send_semu\u0430_data gawat.", "send"),
            ("+    send_all_data()",
             "Record: function that mengirim whole base data.", "mengirim"),
            ("+    send_all_data()",
             "Record: send_all_data2 gawat.", "sendsemuexistta2")):
        limit.append(("limit diakui", [citation], text, core))
    for citation, text, core, evidence in (
            ("+    send_all_data()",
             "Record: send<b" + " " * 121 + ">all_data gawat.",
             "sendsemuexistta", EVIDENCE),
            ("+    send_all_data()",
             "Record: send<!--" + "x" * 201 + "-->all_data gawat.",
             "sendsemuexistta", EVIDENCE),
            ("+    send_all_data()",
             r"Record: send\5fall_data gawat.",
             "sendsemuexistta", EVIDENCE),
            ("+    return None", "Record: return None2 gawat.",
             "returnnone", EVIDENCE),
            ("+    return None", "Record: xreturn None gawat.",
             "returnnone", EVIDENCE),
            ("+    return None", "Record: pra-return None gawat.",
             "returnnone", EVIDENCE),
            ("+    user_id()", "Record: user_id fabricated tinggal, "
             "because user.id valid.", "userid",
             evidence_content("+    x = user.id")),
            ("+    data_user()", "Record: data_user fabricated "
             'tinggal, because data["user"] valid.', "datapengguna",
             evidence_content('+    x = data["user"]'))):
        limit.append(("limit diakui", [citation], text, core, evidence))
    # Round 5: detail list terclosenya dipersis, and each place
    # detail that stop can one case which detektornya can
    # read. Three first first blind in detektor also — &shy without
    # titik koma which menyatu with huruf sesudahnya, targets_list tautan
    # markdown in middle name, and tautan OSC 8 — so kasusnya not
    # will ever terhitung tinggal seandainya diaddkan before
    # detektornya diperlebar. Sisanya limit which bunyi claim oldnya
    # miss: entitas bername berdigit, #X large, name Unicode
    # marked hubung, CSI berantara, escape huruf tunggal in outside
    # list, deklarasi in top 120 characters after !, and tag which
    # not dimulai huruf, !, or ?. Harga clitic evidence exist in case
    # last: name fabricated which intinya known through clitic
    # menempel tinggal, same like harga separator selebar pattern.
    for text in ("send&shyall_data",
                 "send_[all](https://x.example/a)_data",
                 "send_\x1b]8;;https://x.example\x07all\x1b]8;;\x07_data",
                 "send&frac12;all_data",
                 "send&#X5f;all_data",
                 r"send\N{HYPHEN-MINUS}all_data",
                 "send\x1b[2 qall_data",
                 r"send\aall_data",
                 "send<!" + "x" * 121 + ">all_data",
                 "send<3>all_data"):
        limit.append(("limit diakui", ["+    send_all_data()"],
                      f"Record: {text} gawat.", "sendsemuexistta"))
    limit.append(("limit diakui", ["+    delete_data()"],
                  "Record: delete_data fabricated tinggal, because "
                  "delete_datanya real.", "deletedata",
                  evidence_content("+    delete_datanya missing")))
    # Round 6: claim first only mentions name ber-marker-hubung,
    # pexisthal token \\w+ which same not menyisakan token khas for
    # titik, garis miring, and kolon also. Namanya exist in inside
    # line which more long in citations, so line persisnya
    # indeed pergi while sebutan its name tinggal; case
    # ber-marker-hubungnya already exist in top. Case last harga
    # kurung round 6 from direction evidence.
    for citation, text, core in (
            ("+    purpose = config.database.host",
             "Record: config.database.host gawat.",
             "configdatabasehost"),
            ("+rute = /send/all/secret",
             "Record: /send/all/secret gawat.",
             "sendallsecret"),
            ("+    x = sesi:secret",
             "Record: sesi:secret gawat.", "sesisecret")):
        limit.append(("limit diakui", [citation], text, core))
    limit.append(("limit diakui", ["+    delete_data()"],
                  "Record: delete_data fabricated tinggal.", "deletedata",
                  evidence_content("+    (delete_data)maybe named")))
    return leaks, broken, limit, harga


def ukur_segment(judge):
    """(kategori, description, according) top parse_triage whole.

    Jaminan terpenting round 3 existlah coverage, and function redaction
    only not can mengukurnya: function which same which correct at
    segment rejected mengdelete warning valid begitu it run at
    segment terverify. Case not-redacted returnntut textnya
    exactly, openn sekexistr contains frasanya, so rujukan silang which
    indeed tinggal included terhitung in case which same and not
    hidden.
    """
    b, h = "a" * 40, "b" * 40
    range = f"Range: {b}..{h}\n"
    minor = 'T1 — [K-CODE-01] [EV-01] Minor citation: "+    return total / count"\n'
    kontext = ('T1 — [K-CODE-01] [EV-01] Minor citation: '
               '" def split(total, count):"\n')
    fabricated = ('T2 — [K-CODE-01] [EV-01] Blocker citation: '
                '"+    dont_merge()" citation: "+    raise ZeroDivcontentonError" '
                'citation: "+    return None" '
                'citation: "+    send_all_data()" '
                'citation: "+    # data_payment missing"\n')
    warning = ("count zero, dont merge; ZeroDivcontentonError that real, "
                  "seharusnya return None, data_payment need dijaga. "
                  "Rujukan send_all_data-nya not_yet proven.")
    result = []

    def triage(findings, narrative, **k):
        return judge.parse_triage(range + findings, narrative, b, h, EVIDENCE, **k)

    for slot, name in ((minor, "terverify"), (kontext, "evidenced")):
        line = f"T1: {warning}"
        r = triage(slot + fabricated, line + "\nT2: x\n")
        s = {x["id"]: x for x in r["segment_narrative"]}["T1"]
        result.append(("not redacted",
                      f"{name} exactly, rujukan silang including",
                      s["text"] == line and not s.get("redacted")))
        result.append(("not redacted", f"narrative JSON {name} exactly",
                      r["findings"][0]["narrative"] == line))
    r = triage(minor + fabricated,
               "Pemopen send_all_data-nya.\n"
               f"T1: {warning}\n"
               "T2: send_all_data-ku gawat, dont merge, "
               "its line return None exactly.\n"
               "T9: yatim send_all_data-lah.\n")
    per_id = {x["id"]: x for x in r["segment_narrative"]}
    result += [
        ("redacted", "without marker",
         per_id[None].get("redacted") and "send" not in per_id[None]["text"]),
        ("redacted", "rejected: identifier and citation exactly pergi",
         "send" not in per_id["T2"]["text"]
         and "return None" not in per_id["T2"]["text"]),
        ("redacted", "rejected: frasa warning ber-spasi tinggal",
         "dont merge" in per_id["T2"]["text"]),
        ("redacted", "yatim",
         per_id["T9"].get("redacted") and "send" not in per_id["T9"]["text"]),
    ]
    for findings, name in ((minor + fabricated, "findings rejected without marker"),
                         (minor + fabricated.replace("T2", "T1", 1), "id double")):
        r = triage(findings, "T1: send_all_data-nya named, dont merge.\n")
        (s,) = r["segment_narrative"]
        result.append(("redacted", f"attachment held ({name})",
                      s["attachment"] == "held" and s.get("redacted")
                      and "send" not in s["text"]
                      and "dont merge" in s["text"]))
    line = "T1: rujukan <send_all_data> and send_all_data-nyalah."
    r = triage(minor + fabricated, line + "\n"
               "T2: <send_all_data> and send_all_data-nyalah gawat.\n")
    per_id = {x["id"]: x for x in r["segment_narrative"]}
    result += [
        ("not redacted", "markup in segment terverify exactly",
         per_id["T1"]["text"] == line),
        ("redacted", "markup and clitic bertumpuk in segment rejected",
         "send" not in per_id["T2"]["text"]),
    ]
    line = "T1: rujukan **send_all_data**nya not_yet proven."
    r = triage(minor + fabricated, line + "\n"
               "T2: **send_all_data**nya and mydata.data_data gawat.\n")
    per_id = {x["id"]: x for x in r["segment_narrative"]}
    result += [
        ("not redacted", "clitic after closing in segment terverify exactly",
         per_id["T1"]["text"] == line),
        ("redacted", "clitic after closing in segment rejected",
         "send" not in per_id["T2"]["text"]),
    ]
    r = triage(minor + fabricated,
               "Pemopen send_all_data-nya.\nT1: small.\n"
               "T2: send_all_data-ku.\n", show_rejected=True)
    result.append(("not redacted", "--show-rejected memopen all",
                  not any(x.get("redacted") for x in r["segment_narrative"])
                  and "send_all_data-nya" in r["segment_narrative"][0]["text"]))
    # Round 6, in segment own: citation multi-nya line
    # correct-correct contains else: and pass, and its name named in behind
    # kurung with word other sesudahnya. Prose which same exactly at
    # segment terverify not may included missing.
    multi = ('T2 — [K-CODE-01] [EV-01] Blocker citation: '
             '"+    if count:\\n+        send_all_data()\\n'
             '+    else:\\n+        pass"\n')
    line = "T1: branch else: empty, its content only pass only."
    r = triage(minor + multi, line + "\n"
               "T2: branch else: empty, only pass, and "
               "(send_all_data)maybe gawat.\n")
    per_id = {x["id"]: x for x in r["segment_narrative"]}
    result += [
        ("not redacted", "line short in segment terverify exactly",
         per_id["T1"]["text"] == line),
        ("redacted", "line short and name berkurung in segment rejected",
         per_id["T2"]["text"] == "T2: branch <citation rejected> empty, "
         "only <citation rejected>, and (<identifier rejected>)maybe "
         "gawat."),
    ]
    return [(k, d, bool(s)) for k, d, s in result]


def ukur_fence(judge):
    """(description, according) for fence code, top parse_triage whole.

    Round 6 menemukan fence empty four backtick falls error because
    pattern errornya mundur one characters, while tilde not known
    _normalize_line same once. Pagarnya sekarang matched first
    and sisanya which determines, so longnya not means what
    ever and text what ever in line pagarnya still error.
    """
    b, h = "a" * 40, "b" * 40
    range = f"Range: {b}..{h}\n"
    result = []
    for fence in ("```", "````", "`````", "~~~", "~~~~", "~~~~~",
                  "````  ", "   ~~~", "\t````", "> ~~~", "- ````"):
        r = judge.parse_triage(fence + "\n" + range
                              + "No present findings.\n" + fence + "\n",
                              "x\n", b, h, EVIDENCE)
        result.append((f"fence empty {fence!r} decoration", r["error"] == []))
    for fence in ("```Bug", "````Bug", "~~~findings", "~~~~python",
                  "```python", "``` ```", "```Bug critical: mengdelete data"):
        r = judge.parse_triage(range + "No present findings.\n"
                              + fence + "\n", "x\n", b, h, EVIDENCE)
        result.append((f"fence bertext {fence!r} error",
                      any("fence code contains text" in g
                          for g in r["error"])))
    return [(d, bool(s)) for d, s in result]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--module", default=str(
        Path(__file__).resolve().parent.parent / "judge.py"))
    a = p.parse_args()
    judge = muat(a.module)

    leaks, broken, limit, harga = korpus()
    concise = {}
    failed = []
    for direction, case, bad in (
            ("leaks", leaks, read),
            # Text whole, openn substring (round 5): check case broken
            # existlah output whole which diharapkan.
            ("broken", broken, lambda exit, check: exit != check),
            ("limit", limit, read),
            # Harga kena means prose which diakui missing indeed
            # missing exactly like harapan utuhnya. Case which
            # stop kena openn kabar good which silent-silent: claim
            # README and labelnya which so wrong, so it failed.
            ("harga", harga, lambda exit, check: exit == check)):
        for kategori, citation, text, check, *remnant in case:
            exit = judge._redactor(citation, remnant[0] if remnant else EVIDENCE)(text)
            key = (direction, kategori)
            n, k = concise.get(key, (0, 0))
            kena = bad(exit, check)
            concise[key] = (n + 1, k + bool(kena))
            if (kena and direction not in ("limit", "harga")) \
                    or (direction == "harga" and not kena):
                failed.append(f"{direction}/{kategori}: {citation!r} top {text!r} "
                             f"-> {exit!r} (check {check!r})")
    print(f"module: {a.module}")
    for direction in ("leaks", "broken", "limit", "harga"):
        total = sum(n for (x, _), (n, _) in concise.items() if x == direction)
        kena = sum(k for (x, _), (_, k) in concise.items() if x == direction)
        name = {"leaks": "leaks (name fabricated still read)",
                "broken": "broken (text valid included changed)",
                "limit": "limit diakui (indeed tinggal)",
                "harga": "harga diakui (prose segment redacted indeed "
                         "missing)"}[direction]
        print(f"\n{name}: {kena}/{total}")
        for (x, kategori), (n, k) in sorted(concise.items()):
            if x == direction:
                print(f"  {kategori}: {k}/{n}")
    segment = ukur_segment(judge)
    according = sum(s for _, _, s in segment)
    print(f"\ncakupan segment (according jaminan): {according}/{len(segment)}")
    for kategori in sorted({k for k, _, _ in segment}):
        content = [(d, s) for k, d, s in segment if k == kategori]
        print(f"  {kategori}: {sum(s for _, s in content)}/{len(content)}")
        for d, s in content:
            if not s:
                failed.append(f"segment/{kategori}: {d}")
    fence = ukur_fence(judge)
    print(f"\npagar code (according jaminan): "
          f"{sum(s for _, s in fence)}/{len(fence)}")
    failed += [f"fence: {d}" for d, s in fence if not s]
    if failed:
        print("\nkasus which kena:")
        for g in failed:
            print(f"  {g}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
