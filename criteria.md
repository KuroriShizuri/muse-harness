# criteria.md — pilot verify.sh di muse-harness

Ditulis sebelum kode disentuh (workflow baru 2026-12-31).
Klaim repo tidak berubah: alat triase/cek satu operator, bukan
gerbang produksi; angka pengukuran lama tidak diwarisi diam-diam.
`arsip/` tetap advisory terisolasi, tidak masuk build/tes/lint.

| crit_id | Kriteria penerimaan | Peta perubahan -> tes/bukti |
|---|---|---|
| CRIT-BUILD | `judge.py`, `tests/`, `contoh/` ter-compile dari source | verify.sh CRIT-BUILD |
| CRIT-STALE-BINARY | `__pycache__/judge.cpython-*.pyc` tidak lebih tua dari `judge.py` sesudah build | checks/check_stale_binary.py |
| CRIT-TESTS | Baterai penuh hijau: `python3 -m unittest discover -s tests -v` | verify.sh CRIT-TESTS |
| CRIT-LINT | `ruff check judge.py tests contoh` bersih; tool absen = skipped tercatat, CI tetap menjalankan | verify.sh CRIT-LINT |
| CRIT-DIFF-HYGIENE | Tidak ada `__pycache__`/`target/`/artefak build/`evidence/` di git status | checks/check_diff_hygiene.py |
| CRIT-SECRETS | Tidak ada pola secret di pohon kerja; satu-satunya pengecualian fixture self-test arsip persis file:baris:pola di `checks/secrets-allowlist.txt` dengan bukti tertulis, `arsip/` tidak dikecualikan utuh | checks/check_secrets.py |
| CRIT-PLAIN-DOCX | Opt-in org-plain saja; repo ini tanpa docx organisasi = skipped | checks/check_plain_docx.py |
| CRIT-CANVAS-IMMUTABILITY | `judge-runs.jsonl` tidak tercipta/berubah selama verify | checks/check_canvas_immutability.py |

Satu crit gagal = veto, tidak naik ke EGM. Ledger bukti di
`evidence/<task>/<crit_id>.json`; parent membandingkan
`ledger_hash` di `summary.json` sesudah merge kanvas.
