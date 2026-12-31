# Integrity tempelan (paste integrity) — §17.1

Distillation Q1 round 8 (Opus 5.5, 29 Nov 2026, answer 4.75 credit, session
1801b364). Status: [SEBAGIAN] — inspection quote on packet already
[EXISTS] for reference fictitious; echo VERIFICATION_ID already [EXISTS] and used
repeat as pattern; sentinel, manifest, classification KORUPSI_TEMPELAN,
and refute mechanical: [Recommendation] Opus that now implemented in
`scripts/build_packet.py` + `scripts/run_judge.py` (see §17.1).

## Problem (K-1): I percaya tempelan — 5 korupsi in 1 day

Evidence (introspeksi 29 Nov 2026, from session work day that itself):

- B1: ", kaiwa N3" missing from tempelan → Opus tuduh golden contradiction
  (GUGUR).
- P1: line log "Same 19.2=19.2" change become "MCP=25.6 CLI=19.2" in
  tempelan → Opus tuduh P1 blocker (GUGUR).
- P2: ok-tenin-006 "change silent-silent" + 5 conflict stem↔subType — not
  exists in file (GUGUR).
- Item (c): value missing when tempel.
- T-31: line `hb.get("count_file_references"))` vanished between-chunk →
  Opus tuduh T-28.
- T-25: tempelan fix1 showing 3 separator even though file fix1 already 5
  (grep fix1: drift:37, error-taxonomy:24, jlpt-preflight:14). Correction
  Opus round 8 on evidence this: atribusi T-25 now accepted — grep on
  fix1 showing 5 separator. Artinya finding T-25 originate from tempelan
  that corrupt, not from file. Opus: "I wrong because not ask for
  evidence file before write finding that."

Impact: Opus judge file that Never EXISTS. Two round validation
(v2.0.3 #1, compare) hangus partial because this. Antidot old (log
raw in packet + line RINGKASAN double + sha256/git diff, T-31) reaktif
and manual — each packet must is remembered for menerapkannya.

## Limit design (Opus Q1, verbatim maknanya)

LLM cannot calculating sha256 or calculating line with andal.
Therefore, checksum per section only berguna for harness. If judge
is requested "menggemakan checksum", it will menyalin number from text, and
that not prove any soal integrity tempelan. Two detection that
andal: sentinel that only need copied judge, and inspection quote
mechanically after verdict accepted. Fix structural that
most effective is menghilangkan step tempel, misalnya through
lampiran file or otomatisasi backend; until when that, use
protokol this.

## (a) Format packet that check dirinya itself

Implementation: `scripts/build_packet.py` (`build_with_manifest`,
`insert_sentinels`, `write_manifest`; opt-in through spec
`"sentinels": true` or flag `--sentinels`).

- Header: `=== Packet {paket_id} | build {build_sha} | section 7 | chunk 1/3 ===`
- Sentinel: `@@S0001 k7q@@`, `@@S0002 m2x@@` — one every 40 line
  non-empty, is added in early/final each section and chunk.
- Footer: `=== Final CHUNK 1/3 | sentinel last S0014 ===`
- Every sentinel load number urut and 3 character random; its value from
  HMAC on block 40 line previous, key = `build_sha`. (In
  implementation: 3 character heksa first HMAC-SHA256 on block line
  since sentinel previous — block in limit section may less than 40
  line; `build_sha` = sha256 packet Before sentinel disisipkan.
  `package_id` default `pkt-<8 heksa sha packet raw>`.)
- Harness store `packet_manifest.json` beside packet: list
  sentinel, sha256 per section, count line per block, list line critical
  (line that load number, separator table, line summary runner, and
  side +/- from diff).
- Judge must opening output with
  `GEMA_SENTINEL: S0001 k7q, S0002 m2x, ..., S0041 p9a`.
- `run_judge.py` comparing echo with manifest: sentinel
  missing/sequentially wrong → packet corrupt in block that, exit 2, stage
  "packet-corrupt", block that terdampak is called, verdict not used; tag
  wrong but number exists → judge wrong copy, ulangi once, if wrong
  again maka M-OUTPUT.
- Sentinel not arrest change value inside one block, misalnya
  P1 ("19.2" → "25.6"); that that is caught by (c).

Note implementation (deviate from example Opus if need):

- Sentinel opt-in, not default: packet without sentinel byte-identical
  with build old — parity Rust (`diff_test.py`) and packet calibration
  102 case not change.
- Manifest bound to its package through `packet_sha256`: `load_manifest`
  reject manifest that sha-nya mismatch with file packet (two
  packet in one directory must not saling using manifest).
  Found when self-test: manifest packet sentinel had time read for
  packet ordinary in directory temp that same and triggering packet-corrupt false.
  If spec ask for sentinel but manifest missing / broken / without
  sentinel / sha-nya mismatch (M-2 fix1): fail-Hard — exit 2,
  verdict UNCLEAR, stage "packet-corrupt" + line kind "integrity"
  (sentinel_expected None if manifest not exists), not warning.
- Example Opus using chunk 1/3; implementation currently chunk 1/1
  (packet single, without pemecahan chunk). Pemecahan chunk remain become
  work continuation — see (b) item (3).

## (b) When diff-only is forbidden

Validation full not subtracting risk korupsi; packet that more large
precisely more berisiko. That must is set is origin diff. Diff-only
is forbidden in four condition (Opus Q1(b), verbatim):

1. diff not made from git (`git diff <sha>..<sha>`), misalnya from
   backup in /tmp (see T-15);
2. round previous have finding KORUPSI_TEMPELAN that not yet closed
   on file that same;
3. packet need more than 3 chunk — must dipecah per file become
   beberapa validation, because connection between-chunk is point korupsi
   that proven (T-31);
4. finding that closed depend at one line that only exists in
   tempelan.

Item-item this [Recommendation] as inspection mechanical — not yet exists
script that menegakkannya; §6 rubric (requirement diff-only) remain valid
and item (2) recorded manual in packet until exists penegakan.

## (c) Procedure refute mechanical

Run `run_judge.py` after parsing, before verdict is lowered
(N=1; N=3: classification + lampiran to prompt terfokus — see below):

1. for every quote in every finding, search in file packet original,
   not in text tempelan;
2. quote not found exactly but exists line with distance edit
   to substring line that ≤15% long quote (floor 1 edit for
   quote short — M-1 fix1) → KORUPSI_TEMPELAN, simpan line that
   correct along with number its line;
3. quote not found and no line similar → RUJUKAN_FIKTIF
   (mechanism already exists);
4. for finding KORUPSI_TEMPELAN: send one call Verification contains
   quote judge, text file that correct, path, line, sha;
   its instruction: "Quote You mismatch with file. Pertahankan
   finding only with evidence other that exists in text file below, or
   tarik."; agent not write argument — content refutation only text file;
5. if finding ditarik, delete; if retained with evidence other,
   finding stand with reference new.

Implementation: `classification_quote` (distance Levenshtein to substring
line best, threshold 15% long quote + floor 1 edit for
quote short; Match if verbatim substring — M-1 fix1),
`check_quote`, `wake up_prompt_refute`, `parse_refute` in
`run_judge.py`; point decision gugur/its stand finding is
branch fail-closed in `run_flow` (function that same that
run refute), not `wake up_prompt_refute` that only
building prompt. Vector self-test DITARIK/DIPERTAHANKAN exists;
vector specific refute-not-valid not yet exists. Answer refute: line first `REFUTE: DITARIK` or
`REFUTE: DIPERTAHANKAN`; if retained, line
`KUTIPAN_BARU: "<quote verbatim from text file>"`. Refute that not
terurai or quote its new no in packet → finding gugur
(fail-closed). Without answer refute, runner stop exit 3, stage
"waiting-refute" (without line log — like waiting-verdict).

Behavior N=3: finding corrupt 1/3 NOT discarded as fictitious
(`is_fictitious` diperhalus) — it enter verification targeted with note
korupsi dilampirkan to prompt terfokus (`Warning MECHANICAL (Q1(c))`).
Refute mechanical N=3 not yet implemented — recorded as
work continuation in manifest distillation.

Schema log (line `kind: "integrity"` in runs.jsonl, verbatim Opus):

```json
{"kind":"integrity","run_id":"…","packet_sha256":"…","build_sha":"…","sentinel_expected":41,"sentinel_echoed":40,"sentinel_missing":["S0023"],"quote_total":12,"quote_match":10,"korupsi":[{"temuan":"T-31","kutipan":"…","berkas":"scripts/x.py","baris":412,"teks_berkas":"…","jarak_edit":0.07,"sanggah":"ditarik"}],"fictitious":[],"decision":"continue|packet-corrupt"}
```

Note: field `file` in example Opus (path source claim) not always
known harness — entry korupsi implementation using `finding`,
`quote`, `status`, `line`, `text_file`, `jarak_edit`, plus
`refute` after answer refute. `sentinel_echoed` diisi count
sentinel that digemakan (None if manifest no).

Example (Opus Q1(c)): T-31 — sentinel in block connection chunk will
missing, become packet marked corrupt before is judged.

Kualifikasi limit rule (M-1/D-5 fix1 — example below Cannot
direproduksi as is by rule that implemented, and
document this no longer mengklaimnya can):

- T-25 — quote `|---|---|---|` vs file `|---|---|---|---|---|`:
  quote that is verbatim substring from line file, become
  statusnya Match (not KORUPSI_TEMPELAN). Rule deliberately
  mempertahankan Match for substring verbatim (behavior pra-§17)
  so that quote partial that valid not regression; separator table that
  truncated cannot is distinguished from quote partial that valid.
  Fakta historisnya remain: finding T-25 originate from tempelan that
  corrupt (file already 5 separator, tempelan showing 3) — only only
  detection its mechanical not through classification quote this, but rather
  through sentinel/echo and inspection manual.
- P1 — value "25.6" no in file, whereas "19.2=19.2" exists:
  quote `25.6` not have window similar in threshold (distance 3 from
  4 character, far above floor 1 edit for quote short), become
  statusnya RUJUKAN_FIKTIF — not KORUPSI_TEMPELAN. Statusnya
  different from claim document early, but in conclusion same:
  quote that not is believed and finding that bersandar its at not
  stand as is. KORUPSI_TEMPELAN only for quote that
  near with one line file (e.g.. `golden 7/8` vs `golden 7/7`,
  1 edit).

Assumption kepercayaan (C-11): `run_judge` comparing echo with tag
in manifest Without calculating repeat HMAC from content packet; manifest
is believed full. That consistent with threat korupsi-tempel that
not-adversarial (operator/judge that wrong copy, not penyerang
that memalsukan manifest) — but need recorded as assumption.

## That cannot Opus putuskan

Distance sentinel 40 line and threshold distance edit 15% is point early
that not yet is tested; not known whether UI Kiro itself change text
or process tempel manual — if UI that its change, path "lampiran
file" need diselidiki first.

## Self-test

- `build_packet.py --self-test`: packet without sentinel byte-identical
  with build old; sentinel HMAC verified per block; sentinel
  block-40 appear exact after 40 line non-empty; package_id not valid
  rejected; `[From-RINGKASAN]` rejected in field evidence (battery,
  battery_file, evidence content/source — EGM-B-1; change_test_map
  change/tests/note — EGM-B2-1; matching normalized
  case/zero-width/fullwidth — EGM-B2-2) but pass in
  context/sections/questions (quote diff berpenanda literal)
  and conflicts/open_items (conflict open that must decided
  judge, not evidence).
- `run_judge.py --self-test` (§17): echo complete → VALID; one sentinel
  missing → exit 2 packet-corrupt + line integrity; tag wrong → exit 3
  (ulangi once) then M-OUTPUT; quote "golden 7/8" vs file
  "golden 7/7" → waiting-refute; DITARIK → finding gugur;
  DIPERTAHANKAN + quote new verbatim → finding stand; quote without
  line similar → RUJUKAN_FIKTIF, verdict way. M-1 fix1: quote short
  "7/8" vs "golden 7/7" → KORUPSI_TEMPELAN; quote in middle line
  long (1 character change) → KORUPSI_TEMPELAN; T-25 (separator
  truncated, substring verbatim) → Match; P1 ("25.6" vs "Same
  19.2=19.2") → RUJUKAN_FIKTIF. M-2 fix1: manifest missing or
  packet_sha256 mismatch → exit 2 packet-corrupt + line integrity
  (sentinel_expected None), not warning.
