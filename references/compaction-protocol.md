# Protokol kompaksi (compaction protocol) — §17.7

Distilasi Q7 ronde 8 (Opus 5.5, 29 Nov 2026). Status: [REKOMENDASI]
sebagai aturan operasi agen — tempatnya di SKILL.md (§17.7), bukan
rubrik judge; rubrik hanya merujuknya. Implementasi mekanis: tidak
ada (aturan operasi, bukan kode).

## Masalah (K-7): kompaksi memotong konteks

Bukti (introspeksi 29 Nov 2026):

- Ringkasan kompaksi 29 Nov menulis "Opus ronde 7 VALID" padahal
  ronde 7 belum selesai — ringkasan mengarang status.
- Ringkasan kompaksi menulis "fix2 sudah di-merge" padahal fix2
  belum di-merge — ringkasan mengarang status.
- Ringkasan kompaksi menulis "T-25 berasal dari tempelan korup"
  padahal bukti itu baru muncul di ronde 8 — ringkasan mengarang
  bukti.

## Aturan (Q7(a), verbatim maknanya)

1. Ringkasan kompaksi TIDAK BOLEH menulis status yang tidak ada di
   berkas — status hanya boleh dikutip dari berkas, bukan dari
   ingatan.
2. Ringkasan kompaksi TIDAK BOLEH menulis bukti yang tidak ada di
   berkas — bukti hanya boleh dikutip dari berkas, bukan dari ingatan.
3. Ringkasan kompaksi TIDAK BOLEH menulis angka yang tidak ada di
   berkas — angka hanya boleh dikutip dari berkas, bukan dari ingatan.
4. Setelah kompaksi, agen HARUS membaca ulang berkas kunci sebelum
   melanjutkan — tidak boleh melanjutkan dari ringkasan saja.
5. Bila ringkasan kompaksi bertentangan dengan berkas, berkas yang
   menang — ringkasan diperbaiki, bukan berkas.

## Daftar berkas kunci (Q7(b))

Sebelum melanjutkan kerja setelah kompaksi, baca ulang:

- `SKILL.md` (aturan operasi);
- `references/rubrik-judge.md` §terakhir (status distilasi);
- `CHANGELOG.md` (apa yang sudah selesai);
- `runs/runs.jsonl` (status run terakhir);
- `invariants.yaml` (invarian yang harus lolos);
- berkas yang sedang dikerjakan (baca penuh, bukan dari ringkasan).

## Self-test

Tidak ada self-test mekanis — aturan operasi. Pelanggaran dicatat
di D-KLAIM (baris berangka tanpa KLAIM-) bila terdeteksi di laporan.
