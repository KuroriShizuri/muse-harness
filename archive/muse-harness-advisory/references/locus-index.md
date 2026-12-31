# Index Locus Line + Verification Locus Finding

**Kejujuran source:** this design itself that made at batch6
antrean fix harness. Not standar from paper which also, not
adopsi kerangka external, and not yet teruji at data production —
number self-test in `scripts/locus_index.py --self-test` only
prove behavior its mechanical at case buatan itself.
Its specific all threshold numeriknya — width span max 50 line
or 10% file, budget total 50.000 line / 4.000.000
character per verify — is **heuristic buatan itself that
not yet teruji/is calibrated at data real**: number round that
elected from reasoning orde-large (locus must specific; work
verify must limited), not result measurement distribusi
finding/file sungguhan. Threshold that wrong calibration can
lower finding valid to triage (direction safe, load human)
or membiarkan span width pass saringan lexical.

## Problem that is solved

Judge that quote locus ("file X line Y") from packet text free
can fabricate locus: file/line that no, span empty, or
span that its content not related with criterion that claimed
violated. Without inspection mechanical, finding BLOCKER berlocus karangan
remain is calculated to verdict derived.

## How it works

1. **Index** (`locus_index.py index`): each file is given ID `F1`,
   `F2`, ... and each line label `L001|`, `L002|`, ... at output
   terindeks that is seen judge. Header file write path as
   string JSON ter-escape (`ensure_ascii` + escape spoof), **not
   raw**: name file that pregnant U+2028/NEL/ZWSP/NBSP +
   `=== F9`/`L001|` cannot disguise become header/label new
   (separator unicode appear as `\uXXXX` literal, pattern ASCII-nya
   ter-escape; path original recover via `json.loads(unescape_line(...))`).
   Manifest JSON noting `file_id`, `path` relative toward root,
   `total_lines`, and `sha256` file raw — manifest is
   otoritas path, header only tampilan for judge.
2. **Anti-spoof:** pattern `L<number>|` in content original in-escape become
   `L<number>[|]` and `=== F<number>` become `===[=] F<number>` **in
   which also its second appear**, not only in early line visual —
   become indentasi space unicode (NBSP, U+2003, U+3000, etc.., also
   as separator `===` and `F<number>`), separator unicode/control/
   ANSI (U+2028, U+2029, VT, FF, NEL, C0/C1), content OSC/DCS/APC, and
   CSI not complete before pattern its all closed. Character
   format/zero-width/blank that disisipkan in middle pattern
   (`=\u200b== F9`, `L\u200b001|`, `L001\u200b|`) also dikenali
   as spoof. Class formatnya **not list hand** (list
   hand melewatkan character tag U+E0020, Mongolian free
   variation selector U+180B, and blank U+2800/U+3164): category
   Unicode `Cf` via `unicodedata.category` (ZWSP, word joiner,
   bidi, soft hyphen, arabic letter mark, BOM, character tag
   U+E0001/U+E0020..U+E007F, etc..) plus explicit non-Cf —
   FVS U+180B..U+180D/U+180F, variation selector other,
   blank/filler U+2800/U+3164/U+115F/U+1160/U+FFA0, and
   range default-ignorable (DICP) that not yet teralokasi
   so that its category `Cn`, not `Cf`: U+2065,
   U+FFF0..U+FFF8, U+E0000..U+E0FFF (Cn outside range DICP
   that not format). Gap
   `===`–`F<number>` using category `Zs` for space unicode.
   Category `Cf` follow basis data Unicode Python runtime;
   FVS/blank explicit so that case that already known not
   depend at version Unicode. Escape is performed **one
   lintasan scanner linear** (not regex — regex old quadratic,
   8-10 second at line parenthesis 32 thousand character; scanner done
   in milidetik and is tested with vector timing): marker literal
   that already exists in content (`L1[|]`, `===[[=]]`, `[|]`, level
   parenthesis how many also, including variant berformat among its token)
   its parenthesis is added one level in lintasan that same,
   so that escape injektif — `escape("===[[=]]")` and
   `escape("===[[[=]]]")` different — and `unescape_line` flip
   exactly, including for entire line source module this itself
   (is tested in self-test, plus fuzz token ber-seed). Content not
   discarded — its marker visible. Judge that quote label from
   content file will quote form ter-escape, that mismatch
   with label original which also.
   **Spoof overturned bidi + backspace neutralized:** mengenali
   bidi as format in middle pattern not enough, because
   embedding/override U+202A..U+202E (LRE/RLE/PDF/LRO/RLO) and
   isolate U+2066..U+2069 (LRI/RLI/FSI/PDI) can flip sequence
   appear one run: content logis RLO + `|100L` dirender `L001|` and
   RLO + `9F ===` dirender `=== F9`, even though sequence logisnya
   mismatch pattern spoof which also. Kesembilan character that
   therefore **never appear raw** in output
   terindeks (content or header path): after layer parenthesis,
   each character raw replaced token visible shaped
   backslash + `u` + code hex-nya (e.g.. RLO become token
   u202e berawalan backslash), and token literal that already exists
   in content level `u`-nya is added one (token u202e literal
   become uu202e, level how many also) — become netralisasi
   injektif and `unescape_line` flip exactly, including
   context pengapit like backslash exact before RLO.
   Backslash that not form token exactly not touched,
   become code contains escape ordinary/path/regex not change.
   **Decision explicit backspace:** U+0008 neutralized with
   way that same (token u0008), not accepted as residu —
   in render terminal backspace menggerakkan kursor backward,
   become content that diawali backspace beruntun can overwrite label
   `Lnnn|` original or mark parenthesis escape. Name file that
   pregnant backspace remain rejected fail-closed as
   character control. (Mark bidi semula not neutralized
   with reason not flip run; decision that dibalik
   at separator paragraph below.)
   **ESC/ANSI raw neutralized menyeluruh:** mark pattern
   spoof after sekuens ANSI not enough, because sekuensnya
   itself can delete/overwrite label *original* in render
   terminal — CSI kursor backward/rise (`ESC[6D`, `ESC[1A`)
   overwrite label or line previous, CSI delete (`ESC[2K`,
   `ESC[K`, `ESC[2J`, `ESC[H`) delete label/header, SGR
   conceal (`ESC[8m`) hide text, OSC 8 menyamarkan
   text as link, OSC 0/2/52/777 change
   title/clipboard/notifikasi, and string DCS/APC/PM/SOS
   menelan text its after. C1 is form one character
   from function that same (CSI U+009B, OSC U+009D, DCS U+0090,
   APC U+009F, ST U+009C, NEL U+0085, RI U+008D, etc..), and
   C0 other menggerakkan kursor (CR/VT/FF) or replace
   charset (SO/THE). Its rule therefore not list sekuens:
   **all control C0 except tab, DEL U+007F, and all C1
   U+0080..U+009F** replaced token visible that same
   (e.g.. ESC become token u001b, so that `ESC[6D` appear
   as text `[6D` berawalan token, not command kursor),
   token literal that already exists dibump level `u`-nya, become
   injektif and `unescape_line` flip exactly. **Tab
   U+0009 the only exception:** it only memajukan
   kursor, cannot backward/delete/hide, and
   mempertahankannya keeping indentasi code setia; token
   literal u0009 not dibump. Name file ber-ESC/control C0
   rejected fail-closed; DEL/C1 in name file become token
   literal `ensure_ascii` then dibump like bidi. Report
   `verify` also printed `ensure_ascii`, become message finding
   ber-C1/ESC/bidi not tercetak raw to terminal/file
   report (JSON equivalent exactly, `json.loads` memulihkan).
   **Separator paragraph + mark bidi neutralized:** U+2028
   (line separator) and U+2029 (paragraph separator) beginning
   paragraph bidi *new* in middle one line fisik, and direction
   paragraph new that is determined character strong first
   its after — not again label `Lnnn|` original that locking
   LTR. Become content `x` + U+2028 + RLM + `false ` + RLM + `|L001`
   dirender as line visual new `L001| false`, and
   variant `F9 ===` become header `=== F9 false`, even though
   sequence logisnya mismatch pattern spoof which also (class
   spoof overturned that same, mediumnya paragraph new).
   Menetralkan mark only not enough: word strong-RTL ordinary
   (Ibrani/Arab) after separator giving direction paragraph RTL
   that same without mark any. Therefore **its separator
   itself** that replaced token visible that same
   (U+2028 become token u2028, U+2029 become u2029);
   separator line visual other already closed more first
   (VT/FF/CR/LF in C0, NEL U+0085 in C1), become its second remainder
   last class separator paragraph/line Unicode. Mark
   LRM U+200E / RLM U+200F / ALM U+061C follow neutralized
   token that same as lapis second — they character
   strong first that establish direction paragraph — and
   because its mechanism same, injektivitas + roundtrip
   exactly terjaga: content valid ber-separator/mark appear as
   token visible and recover exactly via `unescape_line`;
   in header path token `ensure_ascii`-nya dibump level
   `u`-nya and path recover via
   `json.loads(unescape_line(...))`. Text strong-RTL that
   itself **not** neutralized (content valid Ibrani/Arab remain
   appear as is): its protection is paragraph
   terindeks always berjangkar LTR (label/header original) and
   no separator paragraph, override/isolate, or mark
   raw that can opening paragraph/direction new — renderer
   that ignore anchor that or memaksakan direction RTL
   global be located outside model this (see Limit other).
   **Mark strong last + annotation interlinear
   neutralized:** U+070F SYRIAC ABBREVIATION MARK is
   character `Cf` strong AL — the only `Cf` strong R/AL
   besides RLM/ALM — and semula pass raw, become after
   separator paragraph it remain strong first that establish
   direction (content `x` + U+2028 + U+070F + `false` + U+070F +
   `|L001` lose its separator become token, but
   U+070F-nya raw). It now replaced token visible that
   same, so that **all** `Cf` strong R/AL plus LRM not
   ever raw (is tested mechanical on entire range
   Unicode runtime). `Cf` strong L other (e.g.. U+110BD,
   U+13430..U+1343F) remain raw: its direction L, equal to
   anchor label/header, and cannot opening direction RTL.
   Annotation interlinear U+FFF9 (anchor) / U+FFFA (separator)
   / U+FFFB (terminator) also replaced token that same:
   renderer that menaatinya hide text annotation in
   between separator and terminator, become `L001` + anchor +
   separator + `[` + terminator + `|` + anchor + separator
   + `]` + terminator appear as label `L001|` (parenthesis
   escape-nya hidden in annotation) although sequence logisnya
   not pattern spoof. Its third `Cf`, become already dikenali
   format in middle pattern and not visible for span
   empty; menetralkannya not damaging path valid — content
   Syriac/annotation that valid appear as token visible
   and recover exactly via `unescape_line`, in header path
   token `ensure_ascii`-nya dibump and path recover via
   `json.loads(unescape_line(...))`.
3. **Verify** (`locus_index.py verify`): findings JSON judge
   (`criterion_id`, `file_id`, `start_line`, `end_line`, `severity`,
   `span_sha256_prefix` optional, `message`/`title` optional)
   checked toward manifest and content file in disk:
   - `criterion_id` must from enum: list `--criteria` and/or
     file rubric (`--rubric`, default `references/rubric_v1.2.yaml`).
     If `--rubric` and `--criteria` given simultaneously enumnya
     **combined (union)** — `--criteria` not replace enum rubric
     silent-silent. String empty explicit (`--criteria ""` /
     `--rubric ""`) is input broken exit 2, not "not
     given" that falling to rubric default — including if flag
     pasangannya valid; without flag at all remain using
     rubric default.
   - **Anti-amplifikasi:** count findings limited
     `MAX_FINDINGS = 1000` (more = input broken exit 2, not
     cut silent-silent), form all finding is validated first,
     then finding **is grouped per locus before hash/tokenize**:
     span that same in-hash/in-tokenize once for all
     duplicate/its variant (token message in-cache per
     `(message, title)`; span not in-tokenize if not exists
     criterion in its group that have keyword), and token
     span discarded after its group done. Locus **different**
     — including span shift one line selebar limit
     (`1..10000`, `2..10001`, ...), that not caught dedup
     or cache — limited **budget total per verify**:
     `MAX_TOTAL_SPAN_LINES = 50.000` line and
     `MAX_TOTAL_SPAN_CHARS = 4.000.000` character canonical
     (**heuristic buatan itself, not yet teruji/is calibrated
     at data real** — elected from orde-large work
     tokenize/hash, not distribusi finding sungguhan),
     is calculated per group locus that pass check keberadaan/
     limit/width (duplicate exactly berbagi one group; span
     too width/outside limit/file bermasalah not
     mengonsumsi budget because not is worked on; group
     eligible that ternyata empty/hash not match/lexical fail
     remain mengonsumsi because its work already dikeluarkan).
     Group that will melampaui wrong one budget **not
     in-hash, not in-tokenize, not dipindai** at all:
     `span_sha256` `null`, reason only
     `budget_span_terlampaui`, `span_sha256_prefix` not
     checked, and its finding fall fail-closed (BLOCKER to
     triage, non-BLOCKER to `INVALID_LOCUS`) — not VALID,
     not discarded, and not exit 2 for entire verify.
     Sequence konsumsi is sequence appearance first group;
     group that rejected not mengonsumsi budget, become
     locus small its after still can using remainder budget.
     Count character using prefix-sum long line per file
     (O(1) per group), become rejection repeatedly not
     return amplifikasi through pemindaian count.
     Usage reported as `span_lines_used`/
     `span_chars_used` in summary. Konsekuensi valid that recorded:
     finding valid that coming after budget exhausted — or span
     single > 4 million character, e.g.. line minified giant —
     follow fall to triage human (direction safe). Findings small
     contains duplicate or span shift giant no longer
     mengamplifikasi work verify.
   - Finding duplicate didedup: key (criterion, locus, severity
     normalized) that same is finding that same, rumusan
     message that different not its make become finding new and not
     menggandakan count blocker. Representative that retained is
     appearance `VALID` first if exists, besides that appearance
     first; count that discarded reported as
     `duplicates_removed` in summary. **Minor that recorded:** span
     that shift (e.g.. `1..50` then `2..51`) berkunci different, become
     not terdedup and remain is calculated as finding separate —
     dedup this only arrest locus exactly same (work span
     shift that limited budget total above).
   - `file_id` exists in manifest; file exists in disk and hash-nya still
     equal to when index (file change = locus not proven).
   - `1 <= start_line <= end_line <= total_lines`; span not
     empty — span that only contains whitespace (including space
     unicode), format/zero-width/blank/DICP, or control not
     visible is `span_empty`, same like line empty
     (locus to line not visible cannot VALID, including
     if criterion not have keyword).
   - Width span reasonable: **max 50 line or 10% file** (dibulatkan
     to on), which that more large (**heuristic buatan
     itself, not yet teruji/is calibrated at data real** —
     not yet exists measurement width locus finding valid sungguhan
     that justify 50/10% exactly). Span more width — e.g..
     entire file `1..1000` — is lowered with reason
     `span_too_width` (BLOCKER to triage, non-BLOCKER to
     `INVALID_LOCUS`): locus must menunjuk place specific, and in
     in span selebar file keyword criterion almost certain exists
     in a place so that overlap lexical not prove
     what-what. Finding valid on function/block that indeed > limit will
     follow fall to triage human — direction safe, not missing. Span
     too width **not in-hash, not in-tokenize, and not
     dipindai kekosongannya** (its width itself already decide
     invalid): `span_sha256` in output `null`, reason only
     `span_too_width`, and `span_sha256_prefix` not
     checked for span like that.
   - `span_sha256_prefix` if given must match with sha256
     span canonical (line merged `\n` + `\n` penutup, UTF-8).
     `locus_index.py span-hash` its calculating. `span-hash`
     reject manifest that `total_lines`-nya mismatch with
     file real (although sha256-nya correct) as manifest
     not consistent exit 2 — its entire, including span that
     kebetulan inside file real — not meng-hash span
     empty/truncated silent-silent with exit 0; consistent with
     verify that mark file like that change since
     index. Manifest match berperilaku exactly like
     previous (span outside limit remain exit 2).
   - Relevansi lexical minimal (see limit below).
4. **Nasib finding berlocus invalid:** BLOCKER is lowered become
   `NEEDS_HUMAN_TRIAGE` — not discarded (throw away blocker karangan
   silent-silent that direction permisif: verdict can become VALID because
   its finding missing) and not remain BLOCKER (locus-nya not
   proven). Human that decide. Non-BLOCKER marked
   `INVALID_LOCUS` and remain recorded. Finding valid not changed same
   once; BLOCKER valid remain BLOCKER.
5. **Fail-closed:** input broken — JSON not valid, key JSON
   duplicate, surrogate yatim, type wrong (including `true` as
   number line or as `version` manifest; `1.0` also not
   version valid), criterion/severity outside enum, path traversal
   (`..`, absolute outside root, symlink exit root, backslash),
   alias duplicate for file fisik that same (`./a.py` vs `a.py`,
   symlink, hardlink — in index or manifest), findings
   exceed cap `MAX_FINDINGS`, file binary/non-UTF-8 — rejected
   exit 2 with message one line, without
   traceback and without output result. Verify that succeed
   memproses: exit 0 all valid, exit 1 exists triage/invalid.
6. **Output not overwrite input or file arbitrary:** only path new (directory parent must already exists, not made silent-silent), file empty, or output sejenis previous; symlink/non-regular/executable/.git/path system rejected. Bacaan input also anti-hang: FIFO/device/socket rejected before is opened and size limited cap. Rincian old: `--out`/`--manifest` index
   and `--out` verify rejected (exit 2) if its file equal to
   input which also — file source, manifest, findings, rubric —
   including through hardlink/symlink (comparison inode, not
   only path). Penulisan output in-stage to file temporary
   then in-replace one per one: failure staging not change
   output which also and content one file never written
   separuh. **Limit honest:** pair its file not transaksional
   — failure/crash among two replace can leaving one
   file new and pasangannya old, and without fsync power tahan
   toward dead electricity not dijamin.

## Limit inspection lexical (honest)

Relevansi lexical in here very minimal: span is considered relevan if
exists **one** token word (≥3 letter, outside stopword) that overlap
overlap between span and (keyword criterion from text rubric +
sinonim Inggris per prefix criterion) or between span and message
finding. If criterion not have keyword, enough span non-empty.

Konsekuensinya:

- **Pass false easy.** Limit width span (50 line/10% —
  heuristic not yet teruji data real, see above) only
  cut case extreme selebar file; span 100 line from file
  1000 line that load keyword in line that not related
  remain pass. Span that load word generic like
  `input`, `test`, or `total` can pass for criterion that
  actually not related. Judge that write message contains word
  from span that dikutipnya also always pass path message. Inspection
  this only arrest locus that *clear-clear* not related
  (span empty, span random without any word terkait), not
  prove finding correct.
- **Fail false maybe.** Finding valid on code berbahasa/istilah that
  not overlap overlap with text rubric Indonesia + sinonim that
  dikurasi hand will is lowered to `NEEDS_HUMAN_TRIAGE`. That direction
  safe (human check, finding not missing), but adding load
  triage. List sinonim in `SYNONYMS` is heuristic rough buatan
  itself, not taksonomi teruji.
- Tokenization only splitting camelCase and throw away number/line below;
  no stemming, no pemahaman semantic, no check
  that span *violating* criterion — only that span *mention* word
  terkait.

Inspection that correct-correct strong in module this is that mechanical
exactly: keberadaan file, limit line, hash file and span, and
anti-spoof label. Lexical is saringan rough additional, not
gate correctness.

## Limit other

- Anti-spoof pattern parenthesis only pattern exactly `===` + gap +
  `F<number>` and `L<number>|` (with format Cf/FVS/blank/DICP
  may among its token), is added netralisasi menyeluruh
  bidi embedding/override/isolate + mark LRM/RLM/ALM +
  U+070F (all `Cf` strong R/AL + LRM; `Cf` strong L other
  remain raw, its direction equal to anchor) + annotation
  interlinear U+FFF9..U+FFFB + separator paragraph
  U+2028/U+2029 + all C0 except tab +
  DEL + all C1 above (spoof overturned — including through
  paragraph bidi new after U+2028/U+2029 that its direction
  is set mark/word strong-RTL first — overwrite/delete
  terminal, and sekuens ANSI in middle pattern — `===` + ESC[0m
  + ` F9` lose ESC-nya become token visible — closed
  in layer that; tab retained because only memajukan
  kursor). Text strong-RTL (Ibrani/Arab) that itself not
  neutralized: claim its closed depend at paragraph
  terindeks that berjangkar LTR by label/header original and
  not its exists separator paragraph/override/mark strong R/AL
  raw;
  renderer that ignore anchor that or memaksakan direction
  RTL global outside model this. Form similar other not
  in-escape: `=== f1` letter small, `F1` plain,
  homoglyph/fullwidth (`Ｌ001｜`). `file_id` remain
  is verified toward manifest, become form other not
  can fabricate file — only can menyesatkan bacaan
  judge.
- Only file text UTF-8; binary and encoding other rejected, not
  guessed.
- Number line mengacu at pemecahan line canonical (CRLF/CR
  normalized to LF). File that change after index make
  all locus-nya not proven — index repeat, do not paksa.
- `span_sha256_prefix` optional because judge LLM cannot
  calculating hash; its value berguna if findings is produced/checked
  harness, not as requirement judge.
- Residu amplifikasi verify after cap+cache+budget: work
  hash/tokenize/scan span total limited budget
  (50.000 line / 4.000.000 character per verify — heuristic
  not yet teruji data real, same like limit width span
  50 line/10%), how many also
  locus different/shift that diajukan. That tersisa comparable
  size input that itself, not amplifikasi: load file
  manifest from disk, prefix-sum long line file that
  dirujuk, and tokenize message finding (in-cache per
  `(message, title)`; message giant mean findings JSON-nya
  itself giant).
- Not yet terintegrasi to `run_judge.py`/`parse_verdict.py`: module this
  stand itself (CLI + function), penyambungan to pipeline verdict
  is decision separate.
