#!/usr/bin/env python3
"""Pembuktian claim agent from file, not ingatan (§17.4 / Q4 round 8).

Number inside text claim MUST diekstrak by script from output command
— must not typed. `claim.py` write `runs/claims.jsonl`, and packet
quote ID claim. Format claim (Opus round 8, Q4(a)):

  CLAIM[CLAIM-001]: run_judge self-test = 177
    evidence: scripts/run_judge.py (sha256 1a2b...) | command: python3
    scripts/run_judge.py --self-test | output: "self-test: OK
    (run_judge: 177 inspection ...)" | ts: ... | tree_sha: 9f8e...

Entry double for number that ditranskripsi from source human (e.g..
number in layar/footer): number written two times separately, then
script comparing its second — if different, claim must not used
(e.g.. wrong ketik 0,2109 become 0,2139 will caught in here).

Command:
  claim.py extract --cmd "..." --regex "..." --label "..."
      [--sumber file] [--tree dir] [--claims runs/claims.jsonl]
  claim.py double --label "..." --nilai1 X --nilai2 Y --sumber "..."
  claim.py check --id CLAIM-001 [--tree dir]
  claim.py rebut --id CLAIM-001 --dinilai-sha <sha>
  claim.py list [--claims ...]
  claim.py --self-test

MINTA_BUKTI_VERSI (Q4(c)): claim that blame judge (e.g.. claim
"Opus wrong read" or "finding X gugur") must carry evidence on
version artifact that Equal to that is judged judge when that — sha that
same and canvas that same; evidence on version other not mencabut finding.
`rebut` comparing tree_sha claim with sha artifact that is judged;
if different -> status MINTA_BUKTI_VERSI, exit 2.

Claim without evidence written BELUM_TERVERIFIKASI in packet (Q4(b)): in
verdict, claim that diperlakukan same like TIDAK_TERBUKTI — if
touch criterion class critical: PEMBLOKIR; besides that: note, and
must not become base VALID for claim that bersangkutan.
[Rule Packet — Not yet DIIMPLEMENTASI in claim.py: script this not
write packet and not have status BELUM_TERVERIFIKASI; that written
to claims.jsonl only Match/TIDAK_COCOK (extract/double), temporary
EXPIRED/MINTA_BUKTI_VERSI only dikembalikan check/rebut without
written. Do not read paragraph this as behavior script this.]

Output raw command in evidence cut 500 character first
(evidence["output"] = output[:500]) — not output complete.

Marker [From-RINGKASAN] not accepted as evidence (Q7(d)): extract
and double reject label/value that its load, including variant
case/zero-width/fullwidth (matching normalized, EGM-B2-2).
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CLAIMS = HERE.parent / "runs" / "claims.jsonl"
RINGKASAN_MARKER = "[DARI-RINGKASAN]"
STATUS_COCOK = "COCOK"
STATUS_TIDAK_COCOK = "TIDAK_COCOK"
STATUS_MINTA_BUKTI_VERSI = "MINTA_BUKTI_VERSI"


def _ts():
    return datetime.now(timezone.utc).isoformat()


def _sha_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _tree_sha(tree_dir):
    """sha tree work: hash Content tree (manifest path + sha256 content,
    sorted) — Always from content, never from `git rev-parse HEAD`.

    M-8 fix4: HEAD not mencerminkan change that not yet in-commit,
    become EXPIRED never appear in tree git (canvas that
    menyalin .git its all bernilai sha HEAD that same, so that rebut
    antarkanvas giving Match). Hash content change so one byte
    file change — ter-commit or not yet. Tree without .git berperilaku
    Same (first already hash content; now second path one).
    Ignore .git, __pycache__, target, *.pyc — and ENTIRE
    directory runs/ (M-3 fix1): runs/claims.jsonl written each extract
    and runs/runs.jsonl change each run, become write claim directly
    menginvalidasi claim that itself (check directly EXPIRED in
    tree without .git).
    Note design: two tree with Content same have sha same although
    history git-nya different — that correct for claim this, because evidence
    that is judged is content tree, not its history."""
    d = Path(tree_dir)
    h = hashlib.sha256()
    entri = []
    for p in sorted(d.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(d).as_posix()
        if rel.startswith(".git/") or "__pycache__" in rel \
                or rel.startswith("target/") or rel.endswith(".pyc") \
                or rel.startswith("runs/"):
            continue
        entri.append(f"{rel} {hashlib.sha256(p.read_bytes()).hexdigest()}")
    h.update("\n".join(entri).encode("utf-8"))
    return h.hexdigest()


def _baca_claims(path):
    p = Path(path)
    if not p.is_file():
        return []
    out = []
    for ln in p.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            out.append(json.loads(ln))
    return out


def _tulis_claim(path, entri):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entri, ensure_ascii=False) + "\n")


def _id_berikutnya(claims):
    n = 0
    for c in claims:
        m = re.fullmatch(r"KLAIM-(\d+)", str(c.get("klaim_id", "")))
        if m:
            n = max(n, int(m.group(1)))
    return f"KLAIM-{n + 1:03d}"


# EGM-B2-2 fix4-b3: matching marker normalized same like
# build_packet._load_marker (buang zero-width, fold fullwidth to
# ASCII, lowercase) — variant that readable as marker that same
# not pass gate claim.py only because different encoding.
_PENANDA_ZERO_WIDTH = frozenset(
    "\u200b\u200c\u200d\u2060\ufeff\u00ad")


def _memuat_penanda(teks):
    norm = []
    for ch in str(teks or ""):
        if ch in _PENANDA_ZERO_WIDTH:
            continue
        o = ord(ch)
        if 0xFF01 <= o <= 0xFF5E:
            ch = chr(o - 0xFEE0)
        norm.append(ch)
    return "[dari-ringkasan]" in "".join(norm).lower()


def _tolak_ringakasan(teks, konteks):
    if _memuat_penanda(teks):
        raise ValueError(f"{konteks} load marker {RINGKASAN_MARKER} — "
                         "claim from summary not evidence")


def cmd_extract(cmd, regex, label, sumber=None, tree=".", claims_path=None):
    """Run cmd, ekstrak number through regex (group 1, or entire
    match if without group), write claim. Return entry claim."""
    _tolak_ringakasan(label, "label")
    _tolak_ringakasan(cmd, "perintah")
    try:
        rx = re.compile(regex)
    except re.error as exc:
        raise ValueError(f"regex not valid: {exc}")
    proc = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                          timeout=120)
    output = (proc.stdout + proc.stderr).strip()
    m = rx.search(output)
    if not m:
        raise ValueError(f"regex {regex!r} mismatch with output "
                         f"command (exit {proc.returncode}, "
                         f"output: {output[:200]!r})")
    nilai = m.group(1) if m.lastindex else m.group(0)
    bukti = {"perintah": cmd, "regex": regex, "output": output[:500],
             "ts": _ts(), "tree_sha": _tree_sha(tree),
             "exit_code": proc.returncode}
    if sumber:
        bukti["berkas"] = str(sumber)
        bukti["sha256"] = _sha_file(sumber)
    claims = _baca_claims(claims_path or DEFAULT_CLAIMS)
    kid = _id_berikutnya(claims)
    entri = {"klaim_id": kid, "ts": _ts(),
             "pernyataan": f"{label} = {nilai}", "label": label,
             "nilai": nilai, "bukti": bukti, "status": STATUS_COCOK}
    _tulis_claim(claims_path or DEFAULT_CLAIMS, entri)
    return entri


def cmd_double(label, nilai1, nilai2, sumber, claims_path=None):
    """Entry double for number transkripsi human: two value independent
    is compared. Different -> status TIDAK_COCOK, exit 1 (claim not
    may used); same -> status Match."""
    _tolak_ringakasan(label, "label")
    _tolak_ringakasan(nilai1, "nilai1")
    _tolak_ringakasan(nilai2, "nilai2")
    claims = _baca_claims(claims_path or DEFAULT_CLAIMS)
    kid = _id_berikutnya(claims)
    cocok = str(nilai1) == str(nilai2)
    entri = {"klaim_id": kid, "ts": _ts(),
             "pernyataan": f"{label} = {nilai1}", "label": label,
             "nilai": str(nilai1) if cocok else None,
             "bukti": {"sumber": sumber, "entri_ganda": [str(nilai1),
                                                         str(nilai2)],
                       "ts": _ts()},
             "status": STATUS_COCOK if cocok else STATUS_TIDAK_COCOK}
    _tulis_claim(claims_path or DEFAULT_CLAIMS, entri)
    return entri, cocok


def cmd_check(klaim_id, tree=".", claims_path=None):
    """Verification repeat claim extract: run repeat command, ekstrak
    repeat, bandingkan value + tree_sha. Return (status, detail)."""
    claims = _baca_claims(claims_path or DEFAULT_CLAIMS)
    entri = next((c for c in claims if c.get("klaim_id") == klaim_id), None)
    if entri is None:
        raise ValueError(f"claim not found: {klaim_id}")
    bukti = entri.get("bukti", {})
    if "perintah" not in bukti:
        return STATUS_TIDAK_COCOK, "claim not result extract (without command)"
    proc = subprocess.run(bukti["perintah"], shell=True, capture_output=True,
                          text=True, timeout=120)
    output = (proc.stdout + proc.stderr).strip()
    # Regex origin not is stored separate: ekstrak repeat using pattern
    # that equal to when extract — is stored in evidence["regex"].
    regex = bukti.get("regex")
    if not regex:
        return STATUS_TIDAK_COCOK, "evidence not store regex origin"
    m = re.search(regex, output)
    if not m:
        return STATUS_TIDAK_COCOK, "regex no longer match with output"
    nilai = m.group(1) if m.lastindex else m.group(0)
    if str(nilai) != str(entri.get("nilai")):
        return STATUS_TIDAK_COCOK, (
            f"value change: {entri.get('nilai')} -> {nilai}")
    tree_kini = _tree_sha(tree)
    if tree_kini != bukti.get("tree_sha"):
        return "KEDALUWARSA", (
            f"tree_sha change: {str(bukti.get('tree_sha'))[:12]}… -> "
            f"{tree_kini[:12]}… — claim berumur >1 run, ekstrak repeat")
    return STATUS_COCOK, "value + tree_sha same"


def cmd_rebut(klaim_id, dinilai_sha, claims_path=None):
    """MINTA_BUKTI_VERSI: claim refutation only valid if tree_sha claim
    equal to sha artifact that is judged judge. Return
    (status, detail); status MINTA_BUKTI_VERSI -> exit 2."""
    claims = _baca_claims(claims_path or DEFAULT_CLAIMS)
    entri = next((c for c in claims if c.get("klaim_id") == klaim_id), None)
    if entri is None:
        raise ValueError(f"claim not found: {klaim_id}")
    tree_klaim = entri.get("bukti", {}).get("tree_sha")
    if not tree_klaim:
        return STATUS_MINTA_BUKTI_VERSI, (
            "claim without tree_sha — cannot is proven on version "
            "that equal to that is judged")
    if tree_klaim != dinilai_sha:
        return STATUS_MINTA_BUKTI_VERSI, (
            f"tree_sha claim {str(tree_klaim)[:12]}… != sha artifact that "
            f"judged {str(dinilai_sha)[:12]}… — evidence on version other "
            "not mencabut finding")
    return STATUS_COCOK, "tree_sha claim equal to artifact that is judged"


def self_test():
    import tempfile
    checks = []

    def check(nama, cond, detail=None):
        # EGM-B2-3 fix4-b3: raise explicit, not assert —
        # assert discarded python -O and self-test green without
        # test (green false). All vector through check().
        if not cond:
            raise AssertionError(nama if detail is None
                                 else f"{nama} :: {detail!r}")
        checks.append(nama)

    with tempfile.TemporaryDirectory() as d:
        claims = str(Path(d) / "claims.jsonl")
        tree = Path(d) / "pohon"
        tree.mkdir()
        (tree / "a.txt").write_text("content a\n", encoding="utf-8")
        # extract: number from output command, not ketikan.
        e1 = cmd_extract("echo 'self-test: OK (run_judge: 134 inspection)'",
                         r"run_judge: (\d+)", "run_judge self-test",
                         sumber=str(tree / "a.txt"), tree=str(tree),
                         claims_path=claims)
        check("extract -> CLAIM-001", e1["klaim_id"] == "KLAIM-001")
        check("extract -> value 134", e1["nilai"] == "134")
        check("extract -> evidence exists sha + tree_sha",
              e1["bukti"].get("sha256") == _sha_file(tree / "a.txt")
              and e1["bukti"].get("tree_sha"))
        check("extract -> statement load label + value",
              e1["pernyataan"] == "run_judge self-test = 134")
        # extract: regex mismatch -> ValueError, claim not written.
        try:
            cmd_extract("echo 'no number'", r"(\d+)", "x",
                        tree=str(tree), claims_path=claims)
            check("extract regex not match must fail", False)
        except ValueError:
            check("extract regex not match -> ValueError", True)
        check('claim fail must not written', len(_baca_claims(claims)) == 1)
        # double: same -> Match; different -> TIDAK_COCOK (case 0,2109/0,2139).
        e2, ok2 = cmd_double("credit Kiro round 8", "4,75", "4,75",
                             "footer session 1801b364", claims_path=claims)
        check("double same -> Match", ok2 and e2["status"] == STATUS_COCOK)
        e3, ok3 = cmd_double("credit Kiro round 8", "0,2109", "0,2139",
                             "footer session X", claims_path=claims)
        check("double different -> TIDAK_COCOK", (not ok3)
              and e3["status"] == STATUS_TIDAK_COCOK
              and e3["nilai"] is None)
        # check: run repeat command, ekstrak repeat, bandingkan.
        st, det = cmd_check("KLAIM-001", tree=str(tree), claims_path=claims)
        check("check value + tree same -> Match", st == STATUS_COCOK)
        (tree / "a.txt").write_text("content a change again\n", encoding="utf-8")
        st, det = cmd_check("KLAIM-001", tree=str(tree), claims_path=claims)
        check("check tree change -> EXPIRED", st == "KEDALUWARSA")
        (tree / "a.txt").write_text("content a\n", encoding="utf-8")
        # rebut: tree_sha same -> Match; different -> MINTA_BUKTI_VERSI.
        st, _ = cmd_rebut("KLAIM-001", e1["bukti"]["tree_sha"],
                          claims_path=claims)
        check("rebut version same -> Match", st == STATUS_COCOK)
        st, det = cmd_rebut("KLAIM-001", "0" * 64, claims_path=claims)
        check("rebut version other -> MINTA_BUKTI_VERSI",
              st == STATUS_MINTA_BUKTI_VERSI and "not mencabut" in det)
        # [From-RINGKASAN] rejected as evidence.
        try:
            cmd_double("x", "7 [From-RINGKASAN]", "7", "sumber",
                       claims_path=claims)
            check("double [From-RINGKASAN] must rejected", False)
        except ValueError:
            check("double [From-RINGKASAN] -> ValueError", True)
        try:
            cmd_extract("echo 7", r"(\d+)", "x [From-RINGKASAN]",
                        tree=str(tree), claims_path=claims)
            check("extract [From-RINGKASAN] must rejected", False)
        except ValueError:
            check("extract [From-RINGKASAN] -> ValueError", True)
        # EGM-B2-2 fix4-b3: variant case/zero-width/fullwidth marker
        # also rejected (matching normalized).
        for _var in ("7 [from-summary]", "7 [From-\u200bRINGKASAN]",
                     "7 \uff3bDARI-RINGKASAN\uff3d"):
            try:
                cmd_double("x", _var, "7", "sumber", claims_path=claims)
                check(f"double variant marker {_var!r} must rejected",
                      False)
            except ValueError:
                check(f"double variant marker {_var!r} -> ValueError",
                      True)
        # CATATAN fix5: _load_marker claim = copy third;
        # key kesetaraan with build_packet on list variant
        # (including outside class normalized: NBSP, homoglyph,
        # parenthesis CJK, underscore, en-dash — its second must sepakat).
        import build_packet as _bp
        for _var in ("[DARI-RINGKASAN]", "[dari-ringkasan]",
                     "[DARI-\u200bRINGKASAN]", "\uff3bDARI-RINGKASAN\uff3d",
                     "[DARI\u00a0RINGKASAN]", "[DARI_RINGKASAN]",
                     "[DARI\u2013RINGKASAN]", "\u3010DARI-RINGKASAN\u3011",
                     "[D\u0410RI-RINGK\u0410S\u0410N]",
                     "text ordinary", "", None):
            check(f"parity marker claim/build_packet {_var!r}",
                  _memuat_penanda(_var) == _bp._memuat_penanda(_var or ""))
        # _tree_sha: change if content tree change; stable if same.
        t1 = _tree_sha(str(tree))
        (tree / "a.txt").write_text("content a change\n", encoding="utf-8")
        check("tree_sha change if content change",
              _tree_sha(str(tree)) != t1)
        check("tree_sha stable", _tree_sha(str(tree)) == _tree_sha(str(tree)))
        # M-8 fix4 (repro Opus verbatim): in tree GIT, change that
        # not yet in-commit MUST menginvalidasi claim — first _tree_sha
        # using `git rev-parse HEAD`, become check remain Match.
        # Vector skipped if git no (not fail).
        import shutil as _shutil
        if _shutil.which("git"):
            import os as _os
            _repo = Path(d) / "repo-git"
            _repo.mkdir()
            _env_git = dict(_os.environ, GIT_AUTHOR_NAME="uji",
                            GIT_AUTHOR_EMAIL="uji@uji",
                            GIT_COMMITTER_NAME="uji",
                            GIT_COMMITTER_EMAIL="uji@uji")

            def _git(*a):
                subprocess.run(["git", *a], cwd=str(_repo),
                               capture_output=True, check=True, env=_env_git)

            _git("init", "-q")
            (_repo / "a.txt").write_text("v1\n", encoding="utf-8")
            _git("add", "a.txt")
            _git("commit", "-qm", "c1")
            _claims_git = str(Path(d) / "claims-git.jsonl")
            _eg = cmd_extract(
                "echo 'self-test: OK (run_judge: 177 inspection)'",
                r"run_judge: (\d+)", "run_judge self-test",
                tree=str(_repo), claims_path=_claims_git)
            _st, _ = cmd_check(_eg["klaim_id"], tree=str(_repo),
                               claims_path=_claims_git)
            check("M-8 git without change -> Match", _st == STATUS_COCOK)
            (_repo / "a.txt").write_text("v2 not yet commit\n",
                                         encoding="utf-8")
            _st, _ = cmd_check(_eg["klaim_id"], tree=str(_repo),
                               claims_path=_claims_git)
            check("M-8 git ubah without commit -> EXPIRED",
                  _st == "KEDALUWARSA")
            (_repo / "a.txt").write_text("v1\n", encoding="utf-8")
            # Commit Empty (HEAD change, content same) must not
            # menginvalidasi claim — sha didefinisikan content, not HEAD.
            _git("commit", "-qm", "kosong", "--allow-empty")
            _st, _ = cmd_check(_eg["klaim_id"], tree=str(_repo),
                               claims_path=_claims_git)
            check("M-8 git commit empty (content same) -> remain Match",
                  _st == STATUS_COCOK)
        else:
            print("  (skip vector git M-8: git not found)")
        # M-3 fix1: extract -> check with tree default that same and
        # claim Inside tree (runs/claims.jsonl below tree) — first
        # directly EXPIRED because write claim change hash
        # tree; runs/ now dikecualikan from _tree_sha.
        claims_dalam = str(tree / "runs" / "claims.jsonl")
        e4 = cmd_extract("echo 'self-test: OK (run_judge: 174 inspection)'",
                         r"run_judge: (\d+)", "run_judge self-test",
                         tree=str(tree), claims_path=claims_dalam)
        st, _ = cmd_check(e4["klaim_id"], tree=str(tree),
                          claims_path=claims_dalam)
        check("M-3 extract -> check one tree, claim inside tree -> Match",
              st == STATUS_COCOK)
        # list: 3 claim written (extract 1 + double 2).
        check("list read 3 claim", len(_baca_claims(claims)) == 3)
    print(f"self-test: OK (claim: {len(checks)} inspection — extract, "
          "double, rebut, summary)")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="perintah")
    p_ex = sub.add_parser("extract")
    p_ex.add_argument("--cmd", required=True)
    p_ex.add_argument("--regex", required=True)
    p_ex.add_argument("--label", required=True)
    p_ex.add_argument("--sumber", default=None)
    p_ex.add_argument("--tree", default=".")
    p_ex.add_argument("--claims", default=None)
    p_db = sub.add_parser("double")
    p_db.add_argument("--label", required=True)
    p_db.add_argument("--nilai1", required=True)
    p_db.add_argument("--nilai2", required=True)
    p_db.add_argument("--sumber", required=True)
    p_db.add_argument("--claims", default=None)
    p_ck = sub.add_parser("check")
    p_ck.add_argument("--id", required=True)
    p_ck.add_argument("--tree", default=".")
    p_ck.add_argument("--claims", default=None)
    p_rb = sub.add_parser("rebut")
    p_rb.add_argument("--id", required=True)
    p_rb.add_argument("--dinilai-sha", required=True)
    p_rb.add_argument("--claims", default=None)
    p_ls = sub.add_parser("list")
    p_ls.add_argument("--claims", default=None)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    claims = getattr(args, "claims", None) or str(DEFAULT_CLAIMS)
    if args.perintah == "extract":
        entri = cmd_extract(args.cmd, args.regex, args.label,
                            sumber=args.sumber, tree=args.tree,
                            claims_path=claims)
        print(f"{entri['klaim_id']}: {entri['pernyataan']}")
        return 0
    if args.perintah == "double":
        entri, cocok = cmd_double(args.label, args.nilai1, args.nilai2,
                                  args.sumber, claims_path=claims)
        print(f"{entri['klaim_id']}: {entri['pernyataan']} "
              f"[{entri['status']}]")
        if not cocok:
            print("Entry DOUBLE Mismatch — claim must not used.",
                  file=sys.stderr)
            return 1
        return 0
    if args.perintah == "check":
        status, detail = cmd_check(args.id, tree=args.tree,
                                   claims_path=claims)
        print(f"{args.id}: {status} — {detail}")
        return 0 if status == STATUS_COCOK else 1
    if args.perintah == "rebut":
        status, detail = cmd_rebut(args.id, args.dinilai_sha,
                                   claims_path=claims)
        print(f"{args.id}: {status} — {detail}")
        return 0 if status == STATUS_COCOK else 2
    if args.perintah == "list":
        for c in _baca_claims(claims):
            print(f"{c['klaim_id']}: {c.get('pernyataan')} "
                  f"[{c.get('status')}]")
        return 0
    ap.error("need sub-command (or --self-test)")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
