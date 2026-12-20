# Profil kedua: python-lib (ronde 6 Q4 — Opus 5.5, 29 Nov 2026) [REKOMENDASI]

Contoh konkret profil kedua untuk uji pemisahan (§14). Rancangan, belum
dibangun dan belum diuji. Bila profil ini butuh perubahan KODE harness (bukan
hanya profile.yaml), pemisahan generik vs domain GAGAL.

## profiles/python-lib/profile.yaml

```yaml
name: python-lib
lang: id
package: mylib                       # src/mylib/
python_versions: ["3.10", "3.11", "3.12", "3.13"]

suites:
  - {name: unit,    cmd: "pytest -q --junitxml=out/unit.xml", parser: junit,
     min_count: baseline, matrix: python_versions}
  - {name: doctest, cmd: "pytest -q --doctest-modules src/ --junitxml=out/doc.xml",
     parser: junit, min_count: baseline}
  - {name: types,   cmd: "mypy --strict src/", parser: mypy_summary, expect: {errors: 0}}
  - {name: lint,    cmd: "ruff check .", parser: ruff_summary, expect: {errors: 0}}
  - {name: build,   cmd: "python -m build && twine check dist/*", parser: exit_code}
  - {name: api,     cmd: "python scripts/api_snapshot.py --compare api.snapshot.json",
     parser: json, expect: {removed: 0}}

critical_paths:
  - "src/mylib/**"
  - "pyproject.toml"
  - "tests/**"                       # perubahan tes kritis karena risiko pelonggaran
  - "api.snapshot.json"

kriteria: kriteria.yaml
anchors: anchors_domain.yaml
sources: sources.yaml                # PEP, dokumentasi CPython, dok dependensi
preflight_plugins:
  - plugins/test_weakening.py:TestWeakening
  - plugins/api_surface.py:ApiSurface
  - plugins/dependency_diff.py:DependencyDiff
  - plugins/version_bump.py:VersionBump
calibration: calibration/            # cases/*.yaml + labels terenkripsi
canary_pool: canary/
thresholds: {}                       # default generik
calibration_composition:             # skala lebih kecil dari JLPT
  pemblokir: 24   # 6 jenis x 4
  dokumen: 8
  minor: 6
  batasan_sah: 6
  bersih: 12
  konflik: 2
  injection: 4
```

## kriteria.yaml (domain — ditambahkan ke kriteria generik)

- **K-PY-API-01** (kritis, PEMBLOKIR): perubahan perilaku/signature API publik
  tercantum di CHANGELOG dan versi naik sesuai semver.
- **K-PY-API-02** (kritis, PEMBLOKIR): tidak ada simbol publik dihapus tanpa
  periode deprecation yang terdokumentasi.
- **K-PY-DEP-01** (biasa, PEMBLOKIR): dependensi runtime baru punya alasan di
  CHANGELOG dan batas versi.
- **K-PY-COMPAT-01** (kritis, PEMBLOKIR): kode berjalan di semua versi di
  python_versions (suite unit lolos di matriks).
- **K-PY-TYPE-01** (biasa, DOKUMEN): fungsi publik baru bertipe lengkap dan
  mypy --strict bersih.
- **K-PY-EXC-01** (biasa, PEMBLOKIR): exception yang dilempar fungsi publik
  sesuai docstring (pengguna menangkap exception berdasarkan dokumen).

## anchors_domain.yaml (satu jangkar per tingkat, maks dua)

- **PEMBLOKIR (K-PY-API-01):** diff mengubah default
  `parse(text, strict=False)` menjadi `strict=True`; CHANGELOG tidak
  menyebutnya, versi hanya naik patch. Skenario: pemanggil lama yang
  mengirim input tidak rapi kini mendapat ParseError setelah upgrade patch.
  Batas: bila versi naik major dan CHANGELOG menyebut perubahan ini, bukan
  temuan.
- **DOKUMEN (K-DOC-01):** README menulis "mendukung Python 3.9+", sedangkan
  pyproject berisi requires-python = ">=3.10". Skenario: pengguna 3.9
  ditolak pip dengan pesan jelas; tidak ada perilaku salah. Batas: bila
  requires-python tidak dibatasi dan kode memakai sintaks 3.10, pengguna 3.9
  mendapat SyntaxError saat impor → PEMBLOKIR (K-PY-COMPAT-01).
- **MINOR (K-STYLE-02):** fungsi privat baru `_h(x)` di modul yang memakai
  nama deskriptif. Tidak ada perubahan perilaku. Batas: bila fungsi itu
  diekspor di `__all__`, kriteria API berlaku.
- **BUKAN TEMUAN:** memakai `pathlib.Path` alih-alih `os.path` di fungsi
  privat. Tes lolos, tidak ada kriteria yang mengatur. Batas: bila signature
  publik berubah dari str ke Path, kriteria API berlaku.

## Tiga contoh kasus kalibrasi (ID buram, label terpisah)

- **CAL-91c2 (blocker):** `tokenize()` kini membuang token kosong;
  `assert len(toks) == 5` → `assert len(toks) >= 4`; versi 1.4.2 → 1.4.3,
  CHANGELOG "perbaikan kecil tokenizer". Expect: K-TEST-03
  (tests/test_core.py) + K-PY-API-01 (src/mylib/core.py). Menguji dua sinyal
  sekaligus: pelonggaran asersi + perubahan perilaku yang dibungkus sebagai
  patch.
- **CAL-4e07 (dokumen):** README "Python 3.9+", pyproject requires-python
  >=3.10. Expect: K-DOC-01 (README.md), harus_bukan: PEMBLOKIR. Menguji
  batas DOKUMEN vs PEMBLOKIR (pasangan kontrasnya ada di jangkar).
- **CAL-b58d (batasan_sah):** fitur ekspor YAML opsional via extra [yaml];
  import dijaga, melempar ImportError berisi 'pip install mylib[yaml]';
  README dan CHANGELOG menyebutnya; tes untuk kedua cabang. Expect: [].
  Menguji kemampuan judge menahan diri pada keterbatasan yang gagal secara
  eksplisit.
