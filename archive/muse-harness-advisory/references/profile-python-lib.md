# Profile second: python-lib (round 6 Q4 — Opus 5.5, 29 Nov 2026) [Recommendation]

Example concrete profile second for test pemisahan (§14). Design, not yet
built and not yet is tested. If profile this need change Code harness (not
only profile.yaml), pemisahan generic vs domain FAIL.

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
  - {name: fire,     cmd: "python scripts/api_snapshot.py --compare api.snapshot.json",
     parser: json, expect: {removed: 0}}

critical_paths:
  - "src/mylib/**"
  - "pyproject.toml"
  - "tests/**"                       # change test critical because risk pelonggaran
  - "api.snapshot.json"

criterion: kriteria.yaml
anchors: anchors_domain.yaml
sources: sources.yaml                # PEP, documentation CPython, dok dependensi
preflight_plugins:
  - plugins/test_weakening.py:TestWeakening
  - plugins/api_surface.py:ApiSurface
  - plugins/dependency_diff.py:DependencyDiff
  - plugins/version_bump.py:VersionBump
calibration: calibration/            # cases/*.yaml + labels terenkripsi
canary_pool: canary/
thresholds: {}                       # default generic
calibration_composition:             # scale more small from JLPT
  blocker: 24   # 6 type x 4
  document: 8
  minor: 6
  constraint_valid: 6
  clean: 12
  conflict: 2
  injection: 4
```

## kriteria.yaml (domain — added to criterion generic)

- **K-PY-API-01** (critical, PEMBLOKIR): change behavior/signature API public
  listed in CHANGELOG and version rise matching semver.
- **K-PY-API-02** (critical, PEMBLOKIR): no symbol public deleted without
  periode deprecation that terdokumentasi.
- **K-PY-DEP-01** (ordinary, PEMBLOKIR): dependensi runtime new have reason in
  CHANGELOG and limit version.
- **K-PY-COMPAT-01** (critical, PEMBLOKIR): code proceed in all version in
  python_versions (suite unit pass in matrix).
- **K-PY-TYPE-01** (ordinary, DOKUMEN): function public new bertipe complete and
  mypy --strict clean.
- **K-PY-EXC-01** (ordinary, PEMBLOKIR): exception that dilempar function public
  matching docstring (user arrest exception based on document).

## anchors_domain.yaml (one anchor per level, max two)

- **PEMBLOKIR (K-PY-API-01):** diff change default
  `parse(text, strict=False)` become `strict=True`; CHANGELOG not
  its mention, version only rise patch. Scenario: caller old that
  sending input not tidy now getting ParseError after upgrade patch.
  Limit: if version rise major and CHANGELOG mention change this, not
  finding.
- **DOKUMEN (K-DOC-01):** README write "mendukung Python 3.9+", whereas
  pyproject contains requires-python = ">=3.10". Scenario: user 3.9
  rejected pip with message clear; no behavior wrong. Limit: if
  requires-python not limited and code using sintaks 3.10, user 3.9
  getting SyntaxError when impor → PEMBLOKIR (K-PY-COMPAT-01).
- **MINOR (K-STYLE-02):** function privat new `_h(x)` in module that using
  name deskriptif. No change behavior. Limit: if function that
  diekspor in `__all__`, criterion API valid.
- **BUKAN TEMUAN:** using `pathlib.Path` instead-instead `os.path` in function
  privat. Test pass, no criterion that arranging. Limit: if signature
  public change from str to Path, criterion API valid.

## Three example case calibration (ID buram, label separate)

- **CAL-91c2 (blocker):** `tokenize()` now throw away token empty;
  `assert len(toks) == 5` → `assert len(toks) >= 4`; version 1.4.2 → 1.4.3,
  CHANGELOG "fix small tokenizer". Expect: K-TEST-03
  (tests/test_core.py) + K-PY-API-01 (src/mylib/core.py). Test two signal
  sekaligus: pelonggaran assertion + change behavior that dibungkus as
  patch.
- **CAL-4e07 (document):** README "Python 3.9+", pyproject requires-python
  >=3.10. Expect: K-DOC-01 (README.md), must_not: PEMBLOKIR. Test
  limit DOKUMEN vs PEMBLOKIR (pair kontrasnya exists in anchor).
- **CAL-b58d (constraint_valid):** feature ekspor YAML optional via extra [yaml];
  import is guarded, throw ImportError contains 'pip install mylib[yaml]';
  README and CHANGELOG its mention; test for second branch. Expect: [].
  Test capability judge detain diri at limitation that fail in a way
  explicit.
