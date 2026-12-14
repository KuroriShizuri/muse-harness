#!/usr/bin/env python3
"""Akselerator pencarian opsional (Konoha) — hemat token bukti.

Konoha OPSIONAL: bukan bagian clone ini, tidak wajib untuk memasang
atau menjalankan harness, dan tidak ada unduhan eksternal yang
dibutuhkan. Bila operator mengonfigurasikannya secara eksplisit lewat env,
`token_efficient_grep` mengembalikan hanya baris yang cocok,
bukan ribuan baris mentah. Tanpanya, grep
mentah / baca berkas biasa adalah jalur normal dan snapshot savings
dilewati tercatat oleh pemanggil (field angka null + konoha_error),
tidak pernah dipalsukan jadi nol. Memanggil modul ini secara
eksplisit tetap gagal keras (KonohaError) bila CLI/helper tidak ada
atau outputnya tidak bisa diurai.

Modul ini (stdlib saja) menyediakan tiga fungsi:
  savings_snapshot()  — baca penghitung hemat CLI Konoha (BUKAN nol
                        diam-diam bila gagal: raise KonohaError).
  grep(pattern, dir)  — panggil helper MCP token_efficient_grep.
  check_calls_grew()  — True bila today_calls naik antar dua snapshot.

Konfigurasi lewat environment (tanpa path lokal operator):
  KONOHA_CLI         — executable CLI Konoha; tanpa ini tidak ada
                       auto-discovery (opsional eksplisit-saja).
  KONOHA_MCP_HELPER  — skrip helper MCP; tanpa ini grep() raise
                       KonohaError tidak-terkonfigurasi.

Keluaran savings_snapshot(): dict
  {"today_calls": int, "today_tokens": int, "today_pct": int|None,
   "last7_calls": int, "last7_tokens": int, "last7_pct": int|None,
   "all_calls": int, "all_tokens": int, "all_pct": int|None}
Token "~52.3k" diurai jadi 52300, "~3.61M" jadi 3610000, "~0" jadi 0.
Baris "no data" -> tokens 0, pct None.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

def _cli_default():
    # Eksplisit-env-saja: tanpa KONOHA_CLI tidak ada auto-discovery
    # PATH/npm-global, supaya "opsional hanya bila disebut eksplisit"
    # benar di kode, bukan hanya di dokumen.
    env = os.environ.get("KONOHA_CLI")
    return Path(env) if env else None


KONOHA_CLI = _cli_default()
_env_helper = os.environ.get("KONOHA_MCP_HELPER")
KONOHA_MCP_HELPER = Path(_env_helper) if _env_helper else None

_SAVINGS_LINE_RE = re.compile(
    r"(Today|Last 7 Days|All Time):\s+(\d+)\s+calls\s+~([\d.,]+[kKmM]?)\s+tokens\s+(\d+%|no data)")
_GREP_ENTRY_RE = re.compile(r"^\[([^:\]]+):(\d+)\]\s?(.*)$")
_GREP_SHOWING_RE = re.compile(r"^Showing\s+(\d+)\s+of\s+(\d+)\s+matches")


class KonohaError(RuntimeError):
    """Konoha tidak bisa dipakai / outputnya tidak bisa diurai.

    Sengaja gagal keras: mengembalikan nol diam-diam akan membuat
    laporan hemat tampak benar padahal tidak ada panggilan Konoha
    sama sekali.
    """


def _tokens_to_int(raw):
    suffix = ""
    if raw and raw[-1] in "kKmM":
        suffix = raw[-1].lower()
        raw = raw[:-1]
    raw = raw.replace(",", ".")
    try:
        value = float(raw)
    except ValueError:
        raise KonohaError("angka token tidak bisa diurai: %r" % raw)
    if suffix == "k":
        value *= 1000
    elif suffix == "m":
        value *= 1_000_000
    return int(round(value))


def parse_savings_output(text):
    """Urai output `konoha savings` jadi dict snapshot.

    Raise KonohaError bila tidak satu pun baris Total Savings yang
    ditemukan (format CLI berubah / output bukan dari `konoha savings`).
    """
    found = {}
    for line in text.splitlines():
        m = _SAVINGS_LINE_RE.search(line)
        if not m:
            continue
        label, calls, tokens, pct = m.groups()
        key = {"Today": "today", "Last 7 Days": "last7",
               "All Time": "all"}[label]
        found[key + "_calls"] = int(calls)
        found[key + "_tokens"] = _tokens_to_int(tokens)
        found[key + "_pct"] = None if pct == "no data" else int(pct.rstrip("%"))
    for key in ("today", "last7", "all"):
        if key + "_calls" not in found:
            raise KonohaError(
                "baris %r tidak ditemukan di output `konoha savings` "
                "(format CLI berubah?)" % key)
    return found


def savings_snapshot(cli=None):
    """Jalankan CLI `konoha savings` (full path) dan uraikan hasilnya.

    Raise KonohaError bila CLI tidak ada, gagal dijalankan, atau
    outputnya tidak bisa diurai. TIDAK PERNAH mengembalikan nol
    diam-diam.
    """
    cli = Path(cli) if cli is not None else KONOHA_CLI
    if cli is None:
        raise KonohaError("CLI Konoha tidak terkonfigurasi — "
                          "set env KONOHA_CLI bila ingin memakainya")
    if not cli.exists():
        raise KonohaError(
            "CLI Konoha tidak ditemukan di %s — Konoha opsional; set "
            "env KONOHA_CLI ke executable-nya bila ingin memakainya" % cli)
    try:
        proc = subprocess.run([str(cli), "savings"], capture_output=True,
                              text=True, timeout=120,
                              cwd=str(Path.home()))
    except (OSError, subprocess.TimeoutExpired) as e:
        raise KonohaError("gagal menjalankan %s: %s" % (cli, e))
    if proc.returncode != 0:
        raise KonohaError(
            "`konoha savings` exit %d: %s" % (proc.returncode,
                                              proc.stderr.strip()[:300]))
    return parse_savings_output(proc.stdout)


def _content_text(result):
    """Gabung semua item text dari result.content (payload MCP)."""
    if not isinstance(result, dict):
        return ""
    text = ""
    for item in result.get("content") or []:
        if isinstance(item, dict) and item.get("type") == "text":
            text += item.get("text") or ""
    return text


def _unwrap_error_text(text):
    """Bila teks adalah JSON {"error": "..."}, kembalikan nilai error-nya.

    Helper menulis penyebab sebenarnya ke result.content dalam bentuk
    itu, sementara stderr hanya berisi baris init.
    """
    try:
        inner = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return text
    if isinstance(inner, dict) and inner.get("error"):
        return str(inner["error"])
    return text


def _parse_grep_result_text(text):
    """Urai teks hasil token_efficient_grep jadi {"matches", "total"}.

    Raise KonohaError bila teks non-kosong tetapi tidak mengandung satu
    pun baris entri `[berkas:baris] teks` dan tidak ada baris
    "Showing N of M matches" — itu berarti format output helper
    berubah, bukan "pola tidak ada" (hasil tanpa cocok yang sah
    mengembalikan teks KOSONG).
    """
    matches = []
    total = None
    for line in text.splitlines():
        m = _GREP_SHOWING_RE.match(line)
        if m:
            total = int(m.group(2))
            continue
        m = _GREP_ENTRY_RE.match(line)
        if m:
            matches.append({"file": m.group(1), "line": int(m.group(2)),
                            "text": m.group(3)})
    if total is None and not matches and text.strip():
        raise KonohaError(
            "format output helper berubah: teks non-kosong tanpa baris "
            "entri dan tanpa baris 'Showing N of M': %r" % text[:300])
    if total is None:
        total = len(matches)
    return {"matches": matches, "shown": len(matches), "total": total}


def grep(pattern, directory, max_matches=5, helper=None):
    """Panggil helper MCP token_efficient_grep; kembalikan cocok saja.

    Return: {"matches": [{"file", "line", "text"}], "shown": int,
             "total": int}. Pola tidak cocok -> 0 match, bukan error.
    Helper gagal (exit bukan 0 / JSON rusak / isError / payload tanpa
    'result' / format berubah) -> KonohaError. Pesan error menyertakan
    penyebab sebenarnya dari payload helper, bukan hanya baris init
    di stderr.
    """
    helper = Path(helper) if helper is not None else KONOHA_MCP_HELPER
    if helper is None:
        raise KonohaError(
            "helper MCP Konoha tidak terkonfigurasi — Konoha opsional; "
            "set env KONOHA_MCP_HELPER bila ingin memakainya")
    if not helper.exists():
        raise KonohaError("helper MCP Konoha tidak ditemukan di %s" % helper)
    args = json.dumps({"pattern": pattern, "dir": str(directory),
                       "max_matches": int(max_matches)}, ensure_ascii=False)
    try:
        proc = subprocess.run(
            [sys.executable, str(helper), "call-tool",
             "--name", "token_efficient_grep", "--arguments", args],
            capture_output=True, text=True, timeout=180,
            cwd=str(Path.home()))
    except (OSError, subprocess.TimeoutExpired) as e:
        raise KonohaError("gagal menjalankan helper MCP: %s" % e)
    if proc.returncode != 0:
        # Penyebab sebenarnya ada di payload JSON stdout
        # (result.content), bukan di stderr (hanya baris init).
        detail = ""
        try:
            payload = json.loads(proc.stdout)
            if isinstance(payload, dict):
                detail = _unwrap_error_text(
                    _content_text(payload.get("result")))
        except (json.JSONDecodeError, TypeError):
            detail = ""
        if not detail:
            detail = proc.stderr.strip()[:300]
        raise KonohaError("helper MCP exit %d: %s"
                          % (proc.returncode, detail))
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise KonohaError("output helper MCP bukan JSON: %r"
                          % proc.stdout[:300])
    if not isinstance(payload, dict) or "result" not in payload:
        raise KonohaError("payload helper MCP tanpa kunci 'result' "
                          "(format berubah?): %r" % proc.stdout[:300])
    result = payload.get("result") or {}
    if result.get("isError"):
        detail = _unwrap_error_text(_content_text(result))
        raise KonohaError("token_efficient_grep isError: %s"
                          % (detail or "tanpa pesan")[:300])
    return _parse_grep_result_text(_content_text(result))


def check_calls_grew(before, after):
    """True bila today_calls naik dari `before` ke `after`.

    Kedua snapshot harus punya kunci "today_calls" (int) — bila tidak,
    ValueError, bukan False diam-diam.
    """
    for name, snap in (("before", before), ("after", after)):
        if not isinstance(snap, dict) or "today_calls" not in snap:
            raise ValueError("snapshot %s tidak punya today_calls" % name)
    return after["today_calls"] > before["today_calls"]


# Output contoh `konoha savings` 29 Nov 2026 (untuk self-test V1).
_SAMPLE_SAVINGS = """    Tiktoken Accuracy (cl100k_base): 4.078 bytes/token

    Total Savings

    Total Savings Metric
    Today:           2 calls   ~52.3k   tokens   100%
    Last 7 Days:     5 calls   ~134.5k  tokens   100%
    All Time:      262 calls   ~3.61M   tokens   94%
"""

_SAMPLE_NODATA = """    Total Savings Metric
    Today:           0 calls   ~0       tokens   no data
    Last 7 Days:     0 calls   ~0       tokens   no data
    All Time:        0 calls   ~0       tokens   no data
"""


def self_test():
    # V1: parse output contoh 29 Nov 2026 — angka persis.
    s = parse_savings_output(_SAMPLE_SAVINGS)
    assert s["today_calls"] == 2 and s["today_tokens"] == 52300, s
    assert s["today_pct"] == 100, s
    assert s["last7_calls"] == 5 and s["last7_tokens"] == 134500, s
    assert s["all_calls"] == 262 and s["all_tokens"] == 3610000, s
    assert s["all_pct"] == 94, s
    # V2: varian "no data" -> token 0, pct None.
    n = parse_savings_output(_SAMPLE_NODATA)
    assert n["today_calls"] == 0 and n["today_tokens"] == 0, n
    assert n["today_pct"] is None and n["all_pct"] is None, n
    # V3: output sampah -> KonohaError, bukan nol diam-diam.
    try:
        parse_savings_output("tidak ada angka di sini\n")
    except KonohaError:
        pass
    else:
        raise AssertionError("V3: output sampah harus raise KonohaError")
    # V4/V5/V8 grep nyata + V7 snapshot live hanya bila Konoha
    # terkonfigurasi di lingkungan ini (opsional, bukan bagian
    # clone): tanpa konfigurasi bagian live dilewati tercatat,
    # vektor palsu V10 tetap menutup jalur grep() ujung ke ujung.
    canvas = Path(__file__).resolve().parent.parent
    helper_live = (KONOHA_MCP_HELPER is not None
                   and KONOHA_MCP_HELPER.exists())
    if helper_live:
        # V4: grep nyata atas kanvas, pola yang ADA.
        r4 = grep("REKOMENDASI", canvas / "references", max_matches=5)
        assert r4["total"] >= 1 and r4["shown"] >= 1, r4
        assert r4["total"] >= r4["shown"], r4
        assert all(set(m) == {"file", "line", "text"}
                   for m in r4["matches"]), r4
        # V5: grep nyata, pola yang TIDAK ADA -> 0 match, bukan error.
        # (Pola dirakit dari potongan supaya string utuhnya tidak
        # muncul di berkas ini sendiri dan membuat V5 menemukan
        # dirinya.)
        absent = "zz-tidak-ada-" + "pola-" + "ini-zzq"
        r5 = grep(absent, canvas, max_matches=5)
        assert r5["total"] == 0 and r5["matches"] == [], r5
    elif KONOHA_MCP_HELPER is None:
        print("self-test: grep live dilewati (KONOHA_MCP_HELPER "
              "tidak terkonfigurasi; Konoha opsional)")
    else:
        print("self-test: grep live dilewati (KONOHA_MCP_HELPER=%s "
              "tidak ada; Konoha opsional)" % KONOHA_MCP_HELPER)
    # V6: check_calls_grew kedua arah + tanpa kunci -> ValueError.
    assert check_calls_grew({"today_calls": 2}, {"today_calls": 3}) is True
    assert check_calls_grew({"today_calls": 3}, {"today_calls": 3}) is False
    assert check_calls_grew({"today_calls": 3}, {"today_calls": 2}) is False
    try:
        check_calls_grew({}, {"today_calls": 1})
    except ValueError:
        pass
    else:
        raise AssertionError("V6: snapshot tanpa today_calls harus ValueError")
    # V7: snapshot live dari CLI — hanya sanity struktural, tanpa
    # angka persis (angka bergerak setiap kali ada panggilan
    # Konoha); dilewati tercatat bila CLI tidak ada (opsional).
    live = None
    if KONOHA_CLI is not None and KONOHA_CLI.exists():
        live = savings_snapshot()
        for key in ("today_calls", "today_tokens", "last7_calls",
                    "last7_tokens", "all_calls", "all_tokens"):
            assert isinstance(live[key], int) and live[key] >= 0, (key, live)
        for key in ("today_pct", "last7_pct", "all_pct"):
            assert live[key] is None or 0 <= live[key] <= 100, (key, live)
    else:
        print("self-test: snapshot live dilewati (CLI Konoha tidak "
              "ada; Konoha opsional)")
    # V8: grep() bebas-cwd — panggil dari /tmp (F-J13D-1). Subprocess
    # helper kini memakai cwd eksplisit (home), jadi cwd pemanggil
    # tidak boleh memengaruhi hasil.
    if helper_live:
        prev_cwd = os.getcwd()
        try:
            os.chdir("/tmp")
            r8 = grep("REKOMENDASI", canvas / "references",
                      max_matches=5)
        finally:
            os.chdir(prev_cwd)
        assert r8["total"] >= 1 and r8["shown"] >= 1, r8
    # V9: _parse_grep_result_text — teks kosong -> 0 match (hasil sah
    # tanpa cocok); entri + Showing -> angka benar; teks acak
    # non-kosong -> KonohaError (F-J13D-2).
    p9a = _parse_grep_result_text("")
    assert p9a == {"matches": [], "shown": 0, "total": 0}, p9a
    p9b = _parse_grep_result_text("[f.md:3] satu\nShowing 1 of 1 matches.")
    assert p9b["total"] == 1 and len(p9b["matches"]) == 1, p9b
    assert p9b["matches"][0] == {"file": "f.md", "line": 3,
                                 "text": "satu"}, p9b
    try:
        _parse_grep_result_text("teks acak tanpa format\nbaris lain\n")
    except KonohaError as e:
        assert "format output helper berubah" in str(e), e
    else:
        raise AssertionError("V9: teks acak harus raise KonohaError")
    # V10: helper palsu — (a) payload tanpa kunci 'result' -> raise;
    # (b) teks non-kosong tanpa format -> raise (F-J13D-2, ujung ke
    # ujung); (c) isError berisi {"error": ...} -> pesan memuat
    # penyebab sebenarnya (F-J13D-3); (d) exit 1 + payload JSON error
    # -> pesan memuat penyebabnya, bukan hanya stderr (F-J13D-3).
    import shutil
    import tempfile
    fake_dir = tempfile.mkdtemp(prefix="konoha-fake-")
    try:
        fake = Path(fake_dir) / "fake_helper.py"
        fake.write_text(
            "import json, os, sys\n"
            "sys.stdout.write(os.environ.get('FAKE_PAYLOAD', ''))\n"
            "sys.exit(int(os.environ.get('FAKE_EXIT', '0')))\n")

        def _grep_fake(payload, exit_code=0):
            os.environ["FAKE_PAYLOAD"] = payload
            os.environ["FAKE_EXIT"] = str(exit_code)
            try:
                return grep("apa-saja", canvas, helper=fake)
            finally:
                os.environ.pop("FAKE_PAYLOAD", None)
                os.environ.pop("FAKE_EXIT", None)

        def _expect_konoha(fragment, payload, exit_code=0):
            try:
                _grep_fake(payload, exit_code)
            except KonohaError as e:
                assert fragment in str(e), e
            else:
                raise AssertionError(
                    "V10: harus raise KonohaError berisi %r" % fragment)

        _expect_konoha("tanpa kunci 'result'",
                       '{"jsonrpc": "2.0", "id": 1}')
        _expect_konoha("format output helper berubah",
                       '{"jsonrpc": "2.0", "id": 1, "result": '
                       '{"content": [{"type": "text", "text": '
                       '"teks acak tanpa format\\n"}], "isError": false}}')
        err_json = json.dumps({"error": "Path outside workspace: /tmp/x"})
        _expect_konoha("Path outside workspace: /tmp/x",
                       json.dumps({"jsonrpc": "2.0", "id": 1, "result": {
                           "content": [{"type": "text", "text": err_json}],
                           "isError": True}}))
        _expect_konoha("Path outside workspace: /tmp/x",
                       json.dumps({"jsonrpc": "2.0", "id": 1, "result": {
                           "content": [{"type": "text", "text": err_json}],
                           "isError": True}}), exit_code=1)
    finally:
        shutil.rmtree(fake_dir, ignore_errors=True)
    # V11: tanpa konfigurasi, grep() eksplisit gagal keras dengan
    # alasan opsional (bukan nol diam-diam, bukan path lokal).
    if KONOHA_MCP_HELPER is None:
        try:
            grep("apa-saja", canvas)
        except KonohaError as e:
            assert "tidak terkonfigurasi" in str(e), e
            assert "KONOHA_MCP_HELPER" in str(e), e
        else:
            raise AssertionError(
                "V11: grep tanpa helper harus raise KonohaError")
    print("self-test: OK (konoha_usage: parse contoh + no-data + sampah "
          "raise + grep ada/tidak-ada/bebas-cwd bila terkonfigurasi + "
          "check_calls_grew + snapshot live bila ada + "
          "format-berubah raise + pesan error asli + "
          "tanpa-konfigurasi raise)")
    if live is not None:
        print("snapshot live: today %d calls ~%d token, all %d calls "
              "~%d token (%s%%)" % (live["today_calls"],
                                    live["today_tokens"],
                                    live["all_calls"],
                                    live["all_tokens"],
                                    live["all_pct"]))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--snapshot", action="store_true",
                    help="cetak snapshot savings JSON")
    ap.add_argument("--grep", metavar="POLA",
                    help="pola regex untuk token_efficient_grep")
    ap.add_argument("--dir", default=".", help="direktori grep")
    ap.add_argument("--max-matches", type=int, default=5)
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if args.snapshot:
        print(json.dumps(savings_snapshot(), ensure_ascii=False, indent=2))
        return 0
    if args.grep:
        print(json.dumps(grep(args.grep, args.dir, args.max_matches),
                         ensure_ascii=False, indent=2))
        return 0
    ap.error("butuh salah satu: --self-test, --snapshot, atau --grep POLA")


if __name__ == "__main__":
    raise SystemExit(main())
