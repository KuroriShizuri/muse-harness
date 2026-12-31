# Net-state — state HEAD mechanical, prose cannot cleaning defect

`scripts/net_state.py` (stdlib only, Python 3.10+).

## Problem

History long deceive judge three way: defect zombie (enter then
revert, net zero but remain diblokir), schema stale tersupersede is judged
seolah active, fake-retraction (prose "already fix" even though defect HEAD
still exists). Net-state mematerialisasi state final mechanically and
mengurung prose in block `UNTRUSTED_INTENT_HISTORY`.

## Contract

- Input structured JSON `{"commits":[...]}` or JSONL — **not** git
  log raw (rejected). Commit: `id` unique, `message` prose optional,
  `changes[]` ber-op strict: `upsert` (snapshot `lines` xor `sha256`,
  `defects[]`), `patch` (`add`/`remove` line sorted, `defects`
  optional), `delete`, `rename` (`from`/`to`), `schema`
  (`name`/`version`/`definition`), `schema_delete`. Key/op foreign,
  type wrong, cap terlampaui ⇒ exit 2 fail-closed.
- Lifecycle: file `ACTIVE`; `delete` ⇒ tombstone `DELETED`;
  `rename` ⇒ tombstone `RENAMED -> target` (chain A→B→C recorded);
  delete-then-recreate ⇒ `ACTIVE` incarnation rise, defect old not
  bangkit. Rename/delete/patch on file not active, rename overwrite
  active, `remove` line absent ⇒ exit 2.
- Defect melekat at state file. `defects` at
  upsert/patch/rename replace set intact; without `defects` set old
  endure (menghilangkan defect must explicit `defects: []`). Zombie
  (introduce then revert) net-zero: not enter `head_defects`.
- Schema: only version active last; that tersupersede discarded. Version
  same definition different ⇒ exit 2 (ambiguous) anywhere in history —
  including non-sequentially (v1 A → v2 B → v1 C) and after
  `schema_delete` (v1 A → delete → v1 B): all pair
  (version, definition) that ever visible is compared (tombstone
  definition). Rollback to version more low with definition exactly
  same win as state last and marked `rollback`.
- Prose `message` never read machine state; only copied to
  `UNTRUSTED_INTENT_HISTORY`. `--render`: state HEAD first, prose
  berpagar its after, line prose that disguise header/pagar/label
  in-escape — prose cannot closing pagarnya itself. All
  separator line Unicode (U+2028/U+2029, VT, FF, NEL, FS/GS/RS)
  in-escape in all field render (path, content line, defect, schema,
  id commit, prose).
- Parse JSON and JSONL same-same strict: key duplicate, constant
  NaN/Infinity, float, and number >18 digit rejected in second format
  (duplicate-key cannot cleaning defect). Patch
  add/remove near-linear (linked-list + index; sha is calculated once
  in final). Cap global: total line active, pair version schema,
  and output JSON/render ≤128MB (terlampaui ⇒ exit 2).

## Caveat honest

- Correctness net-state = correctness input structured. Module not
  read repo/git; ekstraksi history real to input this outside scope
  and must is verified caller.
- Defect only that recorded structured; defect not recorded not
  appear. This akuntansi state, not pendeteksi defect.
- File `sha256`-only not dimaterialisasi its line and cannot
  in-`patch` (content not known ⇒ fail-closed).
- `head_defects` is the only list that may block;
  judge remain must judge content HEAD — net-state menghilangkan
  noise history, not replace assessment.
