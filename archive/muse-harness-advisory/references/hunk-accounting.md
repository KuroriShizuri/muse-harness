# Hunk accounting — uncovered = 0 before judge judge

`scripts/hunk_accounting.py` (stdlib only, Python 3.10+).

## Problem

Packet judge truncated / partisi parallel lose hunk ⇒ verdict read
seolah judge all change even though subset. Akuntansi this make
coverage mechanical, not claim.

## Contract

- `verify --diff D --prompt P [--manifest M] [--strict-extra] [--out J]`:
  parse unified diff (anjuran `-U0`; context accepted, not is calculated
  change) → `L_diff`: identity `("+", path_new, line_new)` /
  `("-", path_old, line_old)` per file. Binary/rename/mode/file-empty-create/delete/index-only = unit
  meta must covered, not missing silent-silent (block without line
  change never pass uncovered=0).
- Packet terindeks → `L_prompt`. Label only in early line:
  `F<n>:L<nnn>|`, `F<n>:L<nnn>:+|`, `F<n>:L<nnn>:-|`,
  `F<n>:META:<binary|rename|mode|create|delete|index>|`, or index locus
  (`=== F<n> "<path>" lines=N sha256=...` + `L<nnn>|` / `L<nnn>:-|`).
  Label in middle content / ter-escape `L001[|]` / berindentasi not label
  (anti-spoof). Mapping F→path: manifest locus > header > sequence diff;
  conflict manifest/header = exit 2. Label `-` at rename resolve to
  path old, `+` to path new; rename+recreate path old and
  delete+create path same valid and terbedakan through role side/meta.
  Resolusi label O(1) through index path.
- `uncovered = L_diff - L_prompt`. Not zero ⇒ exit 1 + list
  uncovered (cap list 500, count always exactly). Label extra
  reported; fatal only `--strict-extra`. Input broken (count hunk
  lying, identity duplicate, diff combined/copy, cap terlampaui,
  FIFO/non-regular) ⇒ exit 2 fail-closed.
- `partition --diff D --budget-lines N [--budget-tokens T]
  [--partitions k] [--out J]`: bin-pack unit intact (hunk/meta not
  ever dipecah/cut), first-fit-decreasing key canonical full
  (tie-breaker path old/new/index/token; weight Fraction exact) ⇒
  permutation sequence file produce partisi identical. Pencarian bin
  first via segment tree remainder budget (near-linear, not scan
  all bin per unit). Estimate token calculating line context.
  Unit exceed budget alone = partisi itself bertanda
  `oversize`. `--partitions k` not load ⇒ exit 1, not truncasi.
  Manifest: `changed_lines_total` / `judged` / `uncovered` /
  `partition_count`.
- Cap global anti-DoS/amplifikasi: hunk & unit partisi is calculated
  cross file (not per-file), path ≤4096 char, number input
  ≤18 digit, manifest output ≤128MB (diestimasi before written;
  terlampaui ⇒ exit 2, not cut).

## Caveat honest

- Prove coverage **label**, not content after label equal to
  diff (hash locus / paste-integrity task other), and not judge
  correct-correct read each line.
- Token = estimate deterministic `ceil(chars/4)`, not tokenizer
  model; budget token is pagar rough, budget line that exactly.
- Diff that given caller is believed as diff that correct;
  module not run git and not prove diff setia repo.
- Path ber-space without C-quoting in `diff --git` ambiguous; header
  `---`/`+++`/rename that otoritatif — hasilkan diff standar git.
- Output `--out` is guarded guard_output: not overwrite input/file
  arbitrary; only path new/empty/manifest sejenis.
- Without `--manifest`, header locus in packet is believed as
  mapping F→path; ikat with manifest locus if atribusi file
  must anti-tukar.
