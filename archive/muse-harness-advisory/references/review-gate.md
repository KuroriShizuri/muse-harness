# Gate review bertanda hand (review gate)

`scripts/review_gate.py` (stdlib Python 3.10+, without dependensi):
manifest review JSON that bound context and ditandatangani
HMAC-SHA256, plus command `verify` fail-closed for local/CI.
Self-test: **219 inspection** (`python3 scripts/review_gate.py
--self-test`), registered in `SCRIPTS_SELF_TEST`
`scripts/ci_calibration.py`.

## Problem that is solved — and that not

Without ikatan, result review easy stale or dipalsukan without
detected: PASS for commit old used repeat after head
change, rubric/model berganti silent-silent, or status changed from
BLOCKER become PASS in file. Manifest this tie one verdict
to one context exactly and make change content detected.

That **not** is proven manifest this: that review correct-correct
independent or berkualitas. HMAC bersifat simetris — anyone
that hold key can make manifest PASS that valid. Become
key only may dipegang layanan reviewer / secret CI trusted,
**not** author PR; if author PR hold key, gate this
only evidence integrity + audit, not evidence review independent.
`model_snapshot_id`, `findings`, and aggregate canary is claim
penandatangan, not atestasi penyedia model.

## Manifest

| Field | Content |
|---|---|
| `schema` | `review-gate/1` |
| `head_sha`, `base_sha` | commit that direview and its basis (40 or 64 hex) |
| `rubric_sha256` | sha256 file rubric (64 hex) |
| `model_snapshot_id` | id snapshot model reviewer (string free, must diisi) |
| `status` | `PASS` / `BLOCKER` / `SERVICE_UNAVAILABLE` |
| `findings` | list `{id, severity, resolved, summary}`; severity `blocker`/`major`/`minor`/`info` |
| `canary` | aggregate `{total, passed, failed}`, `passed+failed=total` |
| `created_at` | timestamp ISO-8601 berzona time |
| `signature_alg`, `signature` | `HMAC-SHA256`, hex 64 |

Signature is calculated on JSON canonical (key sorted, separator
dense, UTF-8) from entire field except `signature`. Memformat
repeat or sorting key file not cancelling mark
hand; change content any its cancelling. Field not known
rejected, become no space menyelundupkan field not
bertanda hand.

Key never hardcode. Source, sequentially:
`--key-file` > env `REVIEW_GATE_HMAC_KEY_FILE` > env
`REVIEW_GATE_HMAC_KEY`. Source selected that empty (`--key-file
""`, env terpasang but `""`) rejected exit 2 — configuration
empty explicit not falling silent-silent to source next, and
configuration key break-glass empty not downgrade to key
main (key main only used if no configuration
break-glass at all). Rule empty that same valid for
`--findings-file`, `--break-glass-manifest`, `--audit-out`,
`--out`, `--manifest`, `--created-at`, and `--timestamp`.
Minimal 16 byte; use 32 byte random or
more (e.g.. `openssl rand -hex 32` in secret store, not in repo).
File key read as is except newline in final (key
binary non-UTF-8 from file valid); key from env must UTF-8 valid —
env not UTF-8 is configuration broken (exit 2, audit remain
tercetak). Rotation key cancelling manifest old (no field
id key — manifest old must made repeat; this gap that
known).

All input file (manifest, manifest break-glass, findings,
file key) must **file regular** and read with cap
size: path system (`/dev`, `/proc`, `/sys`) rejected in a way
lexical without touched, then stat first — FIFO/device/socket/
directory rejected exit 2 without is opened (opening FIFO menggantung
waiting author) — then is opened `O_NONBLOCK`, in-`fstat` repeat
(lomba tukar file), and read streaming stop in cap+1
byte. Cap: JSON 1 MiB, file/env key 64 KiB, `--findings-json`
1 MiB. Exceed cap or not regular = exit 2. Symlink input
to file regular valid; symlink to FIFO rejected.

## Command

```bash
# Layanan reviewer after review done:
python3 scripts/review_gate.py create --out review.json \
  --head-sha "$HEAD_SHA" --base-sha "$BASE_SHA" \
  --rubric-sha256 "$(sha256sum references/rubric_v1.2.yaml | cut -d' ' -f1)" \
  --model-snapshot-id "<snapshot model reviewer>" \
  --status PASS --findings-file findings.json \
  --canary-total 3 --canary-passed 3 --canary-failed 0

# CI / local before merge (head/base from context PR, not from manifest):
python3 scripts/review_gate.py verify review.json \
  --head-sha "$HEAD_SHA" --base-sha "$BASE_SHA" \
  --rubric-sha256 "$RUBRIC_SHA256" \
  --model-snapshot-id "<snapshot that is hoped>" \
  --audit-out review-audit.json
```

`create` only check schema then menandatangani — including
kombinasi not consistent like PASS with finding blocker
open. Consistency ditegakkan `verify`, not is believed from
penandatangan (pertahanan berlapis).

`verify` require `--head-sha`, `--base-sha`, `--rubric-sha256`,
and `--model-snapshot-id` — fourth ikatan context cannot
skipped with menghilangkan argument. Umur manifest maximum
**default 7 day**; `--max-age-seconds N` its change in a way
explicit (1 second s.d. 10 year) and no mode without limit
umur — manifest replay very old (e.g.. `created_at` 1970)
rejected exit 1. Abbreviation option (`--head` for `--head-sha`) and
argument duplicate rejected: value last not win silent-silent.
`verify` always print audit JSON to stdout (decision, reason,
status, head/base, limit umur effective, break-glass), including
at input broken class 2 **and at error parse argument**
(argument must missing, not known, type wrong, abbreviation,
duplicate) — parser kustom change error argparse become
audit `BLOCKED` exit 2, not usage stderr without audit; at
error parse audit only to stdout because `--audit-out`
itself not yet tervalidasi. Audit also written to `--audit-out`
if is requested and argument valid. Audit that fail written make
result pass become fail (fail-closed), but not change
code fail that already exists (2 remain 2, 1 remain 1).

Output (`--audit-out`, `--out` at `create`/
`create-break-glass`) must not overwrite file arbitrary or
spesial. That is allowed only path that not yet exists, file regular
empty, or output sejenis previous (JSON with `schema`
same — rerun CI overwrite audit/manifest its old itself). Rejected
exit 2 without changed: target exists that not regular (FIFO/device/
socket/directory), symlink output (including to file regular
or audit old), file executable/script, script `review_gate.py`
itself (including hardlink), file critical repo (`SKILL.md`,
`README.md`, `CHANGELOG.md`, `invariants.yaml`,
`references/review-gate.md`, script in directory that same, dll.),
path inside `.git`, path system (`/dev`, `/proc`, `/sys`,
including through symlink directory parent), file input that
diaudit (manifest/break-glass/key/findings, including hardlink),
and file regular other any that its content not output
sejenis. `--self-test` must not merged sub-command any
(kombinasi = exit 2, with audit if its command `verify`).

### Code exit verify

| Code | Arti |
|---|---|
| 0 | Pass: PASS valid, or `SERVICE_UNAVAILABLE` + manifest break-glass bertanda hand valid + `--audit-out` persisten succeed written |
| 1 | Gate fail: manifest missing, JSON broken/not ter-parse, signature missing/wrong, content ditamper, head/base stale, rubric/model mismatch, `created_at` masa depan / umur exceed limit (default 7 day or `--max-age-seconds` explicit), status `BLOCKER`, finding blocker not yet done, canary fail, PASS without canary (`total` 0), `SERVICE_UNAVAILABLE` without manifest break-glass valid or without `--audit-out`, break-glass not valid (including timestamp masa depan / mendahului manifest review e.g.. 1970) |
| 2 | Input broken schema/usage, without traceback and audit remain tercetak: key JSON duplicate (including nested), type wrong (including bool/float for integer canary), format sha wrong, field missing/not known, enum wrong, key HMAC not available/too short, configuration key/path empty explicit, surrogate lone, nesting JSON > 100 level, integer > 18 digit / canary above limit / float not until, env key not UTF-8, input exceed cap size, input/output not file regular (FIFO/device/socket/directory/symlink output), `--audit-out`/`--out` overwrite file arbitrary/critical/input, error parse argument (must missing/not known/type wrong/abbreviation/duplicate), `--self-test` merged sub-command, path not valid (e.g.. load NUL, path system) |

Pembeda 1 vs 2 disengaja: file missing/not ter-parse is
failure gate (1); JSON ter-parse but its schema wrong is
input broken (2). Inspection schema proceed before mark
hand, become manifest bertipe wrong exit 2 although mark
its hand also will not match. Its second not-zero: no
path pass for input broken.

Kebijakan content (heuristic local, **not** standar paper): finding
`blocker` not yet done block any statusnya; `major`/
`minor`/`info` not yet done not block; canary fail
block; PASS must have canary `total >= 1` (PASS vakum
rejected), whereas `SERVICE_UNAVAILABLE` may `total` 0 because
layanan can dead before canary way. Threshold-threshold this choice
kebijakan repo this, not derived literatur — ubah with sadar,
not because is considered baku.

## Break-glass

`SERVICE_UNAVAILABLE` only pass with manifest break-glass
separate bertanda hand **and** `--audit-out` persisten that
succeed written. No form argument actor/reason: actor
that stated itself by caller `verify` not evidence
authorization maintainer, become `--break-glass-actor` /
`--break-glass-reason` no (argument not known = exit 2).

`create-break-glass --manifest review.json --actor ... --reason
...` reject manifest that mark its hand not valid or
statusnya not `SERVICE_UNAVAILABLE`. Manifest break-glass
load actor + reason + timestamp and bound `head_sha` +
`base_sha` + digest manifest review (sha256 form canonical
including signature), become cannot used repeat for PR
or manifest other. Verification:
`verify ... --break-glass-manifest break-glass.json --audit-out
audit.json`. Without `--audit-out`, path break-glass rejected
(exit 1, decision `BLOCKED`, `used: false`) — stdout only not
evidence persisten. Key break-glass separate recommended
(`--break-glass-key-file` > env
`REVIEW_GATE_BREAK_GLASS_HMAC_KEY_FILE` > env
`REVIEW_GATE_BREAK_GLASS_HMAC_KEY`); only without configuration
break-glass at all key main used — configuration empty
rejected, not downgrade silent-silent.
Timestamp break-glass must not in masa depan (exceed
tolerance hour 300 second) and must not mendahului `created_at`
manifest review exceed tolerance that same (timestamp 1970
rejected): break-glass cannot diterbitkan before review that
diloloskannya. Second check ditegakkan `create-break-glass` (exit 2)
and `verify` (exit 1) for manifest buatan manual.

Break-glass **never** pass: status `BLOCKER`,
finding blocker not yet done, canary fail, manifest
tamper/stale/broken schema, or break-glass that itself not valid
(signature wrong, ikatan head/base/digest different, timestamp
not waras). Break-glass that given always is validated any
status manifestnya — input explicit that broken not ignored
silent-silent; at PASS valid it recorded in audit with `used: false`
and `--audit-out` not must because no override that
occur.

## Design local / CI

- **Local:** reviewer (human or layanan) run `create`
  with key in file outside repo; before merge, `verify`
  with head/base from git when that. Manifest can is stored
  as artifact PR, not in-commit to branch that direview
  (meng-commit manifest change head and membasikannya itself).
- **CI:** job verify take head/base from context event PR
  (not from manifest — manifest that determine head-nya itself
  not prove what-what), rubric sha from file rubric in
  base, model snapshot that is hoped from configuration reviewer
  trusted (not from manifest), and key from secret. For
  path break-glass, `--audit-out` must and file auditnya
  is stored as artifact job. Hati-hati: secret not available
  for workflow PR from fork, and run code PR with
  secret (`pull_request_target` that checkout head PR) is pattern
  dangerous — job verify only run script gate from
  base/branch trusted on manifest as data, never
  mengeksekusi code from head PR. If key not available in
  context that, verify exit 2 (fail-closed), not pass.
- Umur manifest: ikatan head/base is check kebasian main,
  is added umur maximum default 7 day (`--max-age-seconds`
  for its change explicitly; no mode without
  limit, become artifact manifest old cannot in-replay
  silent-silent).

## Ruleset GitHub: repo this NOT memasangnya

Document and script this **not** memasang ruleset or branch
protection any, and not change workflow CI. Gate this
new tie merge if owner memasangnya itself. Step
optional owner:

1. Tambahkan job CI trusted that run `verify` (above)
   and jadikan status check must through ruleset for branch
   main, along with requirement pull request.
2. Simpan key HMAC as secret that only can diakses job
   reviewer/verify trusted; key break-glass separate only
   for maintainer.
3. For way darurat maintainer, daftarkan team maintainer
   as bypass actor at ruleset with mode `pull_request`
   (only can bypass through PR) or `always`. Bypass through mode
   `always`/`pull_request` recorded in audit log GitHub, whereas
   aktor `exempt` dikecualikan from rule and bypass-nya not
   recorded with way that same — for akuntabilitas
   break-glass, hindari `exempt` and use `pull_request`.
   Bypass ruleset GitHub and break-glass manifest is two
   lapis different: that first pass rule platform, that
   second pass status `SERVICE_UNAVAILABLE` in gate this;
   idealnya its second recorded (audit log GitHub + audit JSON).

## Gap that known

- HMAC simetris: pemegang key can memalsukan PASS (see on).
  Signature asimetris (key privat reviewer, key public in
  CI) more strong but outside stdlib pure.
- No id key / list pencabutan: rotation cancelling all
  manifest old sekaligus.
- `created_at` and timestamp break-glass is believed from hour
  penandatangan; verify reject masa depan > 300 second, timestamp
  break-glass that mendahului manifest review, and umur exceed
  limit (default 7 day; caller can memperpanjangnya in a way
  explicit until 10 year, become kebijakan umur remain decision
  caller trusted).
- Check target output and bacaan regular is check moment
  (stat/lstat + fstat + check repeat before rename), not key:
  penyerang local that can menukar directory parent in window
  narrow between check and rename still can mengarahkan tulisan —
  rename itself never write menembus symlink/hardlink
  target. Directory output remain must trusted.
- Aggregate canary without evidence per-canary; findings without evidence
  terlampir. Its second claim penandatangan.
- Actor break-glass is claim pemegang key break-glass;
  without key separate, pemegang key main can menerbitkan
  break-glass itself (audit persisten remain must).
