# Interface plugin preflight (round 6 Q6 — Opus 5.5, 29 Nov 2026) [Recommendation]

Design, not yet implemented and not yet is tested.

## Contract

```python
@dataclass(frozen=True)
class ObservasiPreflight:
    criterion_id: str
    status: Literal["matching", "menyimpang", "not_proven"]
    locus: str                       # "data/vocab/n3.tsv:L118" or "EV-xx"
    evidence: str                       # potongan raw, <= 600 character
    description: str                   # netral, without word assessment
    tindakan: Literal["block", "send_to_judge", "record"]

class Plugin(Protocol):
    name: str
    version: str
    criterion_ids: list[str]          # only may write observation for criterion this
    requires: list[str]              # name plugin other that must done first
    critical: bool                     # fail -> verdict must not VALID
    timeout_s: int

    def check(self, packet: PaketView) -> list[ObservasiPreflight]: ...
```

`PaketView` bersifat read-only: CHG, EV, diff, and access read to workspace
at commit packet through `packet.read(path)`, `packet.glob(pattern)`,
`packet.diff_paths()`. No access network or LLM.

## Rule

- **Deterministic.** Input that same must produce output that same.
  Harness can memverifikasinya with run plugin two times at CI.
- `tindakan: "block"` only is allowed for criterion class critical that can
  is decided mechanically (e.g.. entry duplicate with level different without
  flag contested). Observation block that menunjuk criterion non-critical
  is lowered harness become `send_to_judge`.
- Observation `send_to_judge` dimasukkan to packet as entry
  `EV-PRE-<plugin>-NN` and line in section HASIL_PREFLIGHT (see Q9).
- Plugin must not write observation for criterion outside `criterion_ids`.
  Observation like that discarded and recorded as violation contract.

## Registrasi and sequence execution

Plugin is registered through `preflight_plugins` in profile.yaml with format
`path:Class`. Harness load all plugin, then calculating
`preflight_hash = sha256(hash content all file plugin + version)`.
Preflight generic always run more first (arithmetic test, hash,
total/skip, map change→test, pemindaian injection). Plugin is sorted
in a way topologis based on `requires`; that equivalent is sorted based on
name. Siklus dependensi is error configuration — harness reject proceed.

## Failure plugin

That including failure: exception, timeout, output not valid, or
violation contract.

| Plugin | Consequence |
|---|---|
| critical: true | Verdict most good UNCLEAR (exit 2), reason "plugin X fail". |
| critical: false | Harness make observation not_proven for every criterion_ids plugin that, then meneruskannya to judge. |

In second case, failure recorded in runs.jsonl, including traceback that
cut. Plugin never skipped silent-silent.

## Example plugin JLPT: JlptReadingAndDupes

Assumption: column TSV `id, surface, reading, level, contested, sources`;
file `data/vocab/n{1..5}.tsv`. `criterion_ids = ["K-DATA-01", "K-DATA-02",
"K-DATA-03"]`, `requires = []`, `critical = True`, `timeout_s = 60`.

That checked (structural only):

- **K-DATA-03:** surface/reading must in form NFC (normalization
  Unicode).
- **K-DATA-01:** reading only hiragana (and ー); okurigana in final surface
  must become akhiran reading; count mora minimal equal to count kanji.
- **K-DATA-02:** entry same (surface, reading) in level different → "matching"
  if ALL appearance ber-flag contested with sources, "deviate" if
  not; tindakan "block" if deviate, "record" if matching.

**Limit that need is realized:** inspection bacaan above only structural
(type character, okurigana, long). Plugin this Cannot prove that
学校 read がっこう. Inspection semacam that need kamus bacaan kanji, and
even with kamus also rendaku and jukujikun (e.g.. 今日 read きょう)
make its result cannot dipastikan. If kamus is added, its result
preferably `send_to_judge`, do not `block`.
