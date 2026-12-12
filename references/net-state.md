# Net-state — keadaan HEAD mekanis, prosa tidak bisa membersihkan defect

`scripts/net_state.py` (stdlib saja, Python 3.10+).

## Masalah

Riwayat panjang menipu judge tiga cara: defect zombie (masuk lalu
revert, net nol tapi tetap diblokir), skema basi tersupersede dinilai
seolah aktif, fake-retraction (prosa "sudah fix" padahal defect HEAD
masih ada). Net-state mematerialisasi keadaan akhir secara mekanis dan
mengurung prosa di blok `UNTRUSTED_INTENT_HISTORY`.

## Kontrak

- Input terstruktur JSON `{"commits":[...]}` atau JSONL — **bukan** git
  log mentah (ditolak). Commit: `id` unik, `message` prosa opsional,
  `changes[]` ber-op ketat: `upsert` (snapshot `lines` xor `sha256`,
  `defects[]`), `patch` (`add`/`remove` baris terurut, `defects`
  opsional), `delete`, `rename` (`from`/`to`), `schema`
  (`name`/`version`/`definition`), `schema_delete`. Kunci/op asing,
  tipe salah, cap terlampaui ⇒ exit 2 fail-closed.
- Lifecycle: berkas `ACTIVE`; `delete` ⇒ tombstone `DELETED`;
  `rename` ⇒ tombstone `RENAMED -> target` (rantai A→B→C tercatat);
  delete-lalu-recreate ⇒ `ACTIVE` incarnation naik, defect lama tidak
  bangkit. Rename/delete/patch atas berkas tak aktif, rename menimpa
  aktif, `remove` baris absen ⇒ exit 2.
- Defect melekat pada keadaan berkas. `defects` pada
  upsert/patch/rename mengganti set utuh; tanpa `defects` set lama
  bertahan (menghilangkan defect wajib eksplisit `defects: []`). Zombie
  (introduce lalu revert) net-nol: tidak masuk `head_defects`.
- Skema: hanya versi aktif terakhir; yang tersupersede dibuang. Versi
  sama definisi beda ⇒ exit 2 (ambigu) di mana pun dalam riwayat —
  termasuk non-berurutan (v1 A → v2 B → v1 C) dan sesudah
  `schema_delete` (v1 A → delete → v1 B): semua pasangan
  (versi, definisi) yang pernah terlihat dibandingkan (tombstone
  definisi). Rollback ke versi lebih rendah dengan definisi persis
  sama menang sebagai keadaan terakhir dan ditandai `rollback`.
- Prosa `message` tidak pernah dibaca mesin keadaan; hanya disalin ke
  `UNTRUSTED_INTENT_HISTORY`. `--render`: keadaan HEAD dulu, prosa
  berpagar sesudahnya, baris prosa yang menyamar header/pagar/label
  di-escape — prosa tidak bisa menutup pagarnya sendiri. Semua
  pemisah baris Unicode (U+2028/U+2029, VT, FF, NEL, FS/GS/RS)
  di-escape di semua field render (path, isi baris, defect, skema,
  id commit, prosa).
- Parse JSON dan JSONL sama-sama ketat: kunci duplikat, konstanta
  NaN/Infinity, float, dan angka >18 digit ditolak di kedua format
  (duplicate-key tidak bisa membersihkan defect). Patch
  add/remove near-linear (linked-list + indeks; sha dihitung sekali
  di akhir). Cap global: total baris aktif, pasangan versi skema,
  dan keluaran JSON/render ≤128MB (terlampaui ⇒ exit 2).

## Caveat jujur

- Kebenaran net-state = kebenaran input terstruktur. Modul tidak
  membaca repo/git; ekstraksi riwayat nyata ke input ini di luar scope
  dan harus diverifikasi pemanggil.
- Defect hanya yang dicatat terstruktur; defect tak tercatat tidak
  muncul. Ini akuntansi keadaan, bukan pendeteksi defect.
- Berkas `sha256`-only tidak dimaterialisasi barisnya dan tidak bisa
  di-`patch` (isi tak diketahui ⇒ fail-closed).
- `head_defects` adalah satu-satunya daftar yang boleh memblokir;
  judge tetap harus menilai isi HEAD — net-state menghilangkan
  kebisingan riwayat, bukan menggantikan penilaian.
