# Hunk accounting — uncovered = 0 sebelum judge menilai

`scripts/hunk_accounting.py` (stdlib saja, Python 3.10+).

## Masalah

Paket judge terpotong / partisi paralel kehilangan hunk ⇒ verdict dibaca
seolah menilai semua perubahan padahal subset. Akuntansi ini membuat
cakupan mekanis, bukan klaim.

## Kontrak

- `verify --diff D --prompt P [--manifest M] [--strict-extra] [--out J]`:
  parse unified diff (anjuran `-U0`; konteks diterima, tidak dihitung
  berubah) → `L_diff`: identitas `("+", path_baru, baris_baru)` /
  `("-", path_lama, baris_lama)` per berkas. Biner/rename/mode/berkas-kosong-create/delete/index-only = unit
  meta wajib tercakup, tidak hilang diam-diam (blok tanpa baris
  berubah tidak pernah lolos uncovered=0).
- Paket terindeks → `L_prompt`. Label hanya di awal baris:
  `F<n>:L<nnn>|`, `F<n>:L<nnn>:+|`, `F<n>:L<nnn>:-|`,
  `F<n>:META:<binary|rename|mode|create|delete|index>|`, atau indeks locus
  (`=== F<n> "<path>" lines=N sha256=...` + `L<nnn>|` / `L<nnn>:-|`).
  Label di tengah isi / ter-escape `L001[|]` / berindentasi bukan label
  (anti-spoof). Pemetaan F→path: manifest locus > header > urutan diff;
  konflik manifest/header = exit 2. Label `-` pada rename resolve ke
  path lama, `+` ke path baru; rename+recreate path lama dan
  delete+create path sama sah dan terbedakan lewat peran sisi/meta.
  Resolusi label O(1) lewat indeks path.
- `uncovered = L_diff - L_prompt`. Bukan nol ⇒ exit 1 + daftar
  uncovered (cap daftar 500, hitungan selalu persis). Label ekstra
  dilaporkan; fatal hanya `--strict-extra`. Input rusak (hitungan hunk
  bohong, identitas duplikat, diff gabungan/copy, cap terlampaui,
  FIFO/non-reguler) ⇒ exit 2 fail-closed.
- `partition --diff D --budget-lines N [--budget-tokens T]
  [--partitions k] [--out J]`: bin-pack unit utuh (hunk/meta tidak
  pernah dipecah/dipotong), first-fit-decreasing kunci kanonis penuh
  (tie-breaker path lama/baru/indeks/token; bobot Fraction eksak) ⇒
  permutasi urutan berkas menghasilkan partisi identik. Pencarian bin
  pertama via segment tree sisa budget (near-linear, bukan pindai
  semua bin per unit). Estimasi token menghitung baris konteks.
  Unit melebihi budget sendirian = partisi sendiri bertanda
  `oversize`. `--partitions k` tak muat ⇒ exit 1, bukan truncasi.
  Manifest: `changed_lines_total` / `judged` / `uncovered` /
  `partition_count`.
- Cap global anti-DoS/amplifikasi: hunk & unit partisi dihitung
  lintas berkas (bukan per-berkas), path ≤4096 char, angka input
  ≤18 digit, manifest keluaran ≤128MB (diestimasi sebelum ditulis;
  terlampaui ⇒ exit 2, tidak dipotong).

## Caveat jujur

- Membuktikan cakupan **label**, bukan isi sesudah label sama dengan
  diff (hash locus / paste-integrity tugas lain), dan bukan judge
  benar-benar membaca tiap baris.
- Token = estimasi deterministik `ceil(chars/4)`, bukan tokenizer
  model; budget token adalah pagar kasar, budget baris yang persis.
- Diff yang diberikan pemanggil dipercaya sebagai diff yang benar;
  modul tidak menjalankan git dan tidak membuktikan diff setia repo.
- Path ber-spasi tanpa C-quoting di `diff --git` ambigu; header
  `---`/`+++`/rename yang otoritatif — hasilkan diff standar git.
- Keluaran `--out` dijaga guard_output: tidak menimpa input/berkas
  arbitrer; hanya path baru/kosong/manifest sejenis.
- Tanpa `--manifest`, header locus di paket dipercaya sebagai
  pemetaan F→path; ikat dengan manifest locus bila atribusi berkas
  harus anti-tukar.
