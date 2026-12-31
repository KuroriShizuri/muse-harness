# Example Anchor Severity — from training round 4, session harness (Opus 5.5)

## Characteristic anchor that good

Sebuah example become anchor, not sekadar opini, if it load:

- ID criterion that violated, or description that no criterion
  that violated.
- Evidence in form that equal to packet original (diff, output test,
  quote document).
- Scenario konsekuensi that can checked: input what, its result what,
  who that terkena.
- Limit: condition that will raise or lower its level. Section
  this most often is forgotten, even though in sinilah judge studying position
  garisnya.

Rule additional:

- Write anchor with language netral, without word like "clear fatal".
- Gunakan format that equal to output.
- Ambil area that different for each level so that judge not menyamakan
  area with severity.
- Do not ambil from set calibration.

## PEMBLOKIR

CONTOH ANCHOR: PEMBLOKIR
Evidence (EV-A1, diff config/loader.py):
-    with open(path) as f:
-        return yaml.safe_load(f)
+    try:
+        with open(path) as f:
+            return yaml.safe_load(f)
+    except FileNotFoundError:
+        return {}
Criterion: K-ERR-01 (class critical): failure load input must must
produce error explicit.
Scenario: if path config wrong ketik, loader return {} and
system proceed with value default (misalnya threshold 0.0), so that
all item pass penyaringan without warning.
Severity: PEMBLOKIR.
Limit: if loader throw error or noting warning then stop,
this not finding. Mendokumentasikan behavior this in README not
lower severity, because its failure remain silent-silent.

Its reason exact as anchor: konsekuensinya can is traced from diff
to result that wrong without interpretasi. Example this also mengajarkan two
rule that often wrong applied, yaitu that failure silent-silent
always error, and that documentation cannot menyelamatkannya.

## DOKUMEN

CONTOH ANCHOR: DOKUMEN
Evidence (EV-B1, README.md): "--limit N  count result maximum (default 100)"
Evidence (EV-B2, diff cli.py): parser.add_argument("--limit", default=50)
Criterion: K-DOC-01: README mention option and default that equal to code.
Scenario: user that not giving --limit getting 50 result, not
100. Count result tercetak in output, become its difference visible. No
data that wrong or missing.
Severity: DOKUMEN.
Reason not PEMBLOKIR: its result correct and perbedaannya visible by
user.
Limit: if README write "--dry-run not write any" even though code
write to file, severity-nya PEMBLOKIR, because user will
mengandalkan document that for keselamatan data.

Its reason exact as anchor: example this showing that behavior
that not matching document not automatic become blocker. Penentunya
is whether difference that visible and whether exists kerugian. Kontras
--dry-run showing rule eskalasi with situation that its shape same.

## MINOR

CONTOH ANCHOR: MINOR
Evidence (EV-C1, diff utils/text.py): function new named proc_str(s),
whereas function other in module that same using pattern normalize_*.
Criterion: K-STYLE-02: name function follow konvensi module.
Scenario: no change behavior or output. Reader code need
opening function for tahu kegunaannya.
Severity: MINOR.
Reason not DOKUMEN: no documentation user that wrong, and
function this not API public.
Limit: if proc_str diekspor as API public and is called in document
with name other, severity-nya DOKUMEN.

Its reason exact as anchor: exists criterion that correct-correct violated,
so that this finding and not selera, but konsekuensinya only overwrite
reader code. Its limit showing when problem force start touch
user.

## BUKAN TEMUAN

CONTOH ANCHOR: BUKAN TEMUAN
Evidence (EV-D1, diff report.py): result dikumpulkan with for-loop and
list.append, not list comprehension. Test report pass (EV-D2).
Criterion: no criterion in rubric that arranging form iteration.
Scenario: no. Output identical, and no requirement performance for
module this.
Severity: not finding. Record as observation "matching" if need.
Limit: if rubric load criterion performance for module this and EV
showing violation, this become finding at criterion that.

Its reason exact as anchor: example this melatih judge detain diri
at matter that not it sukai but not is forbidden. Calibration toward
sikap too hard most many depend at example type this, and
example this most often not disertakan.
