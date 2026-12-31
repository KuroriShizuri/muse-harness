# Schema SQLite canary.py (round 6 Q3 — Opus 5.5, 29 Nov 2026) [Recommendation]

Design, not yet implemented and not yet is tested. One file state:
`state/harness.db` (atomik). Definition canary in `canary/pool/<canary_id>/`
(patch.diff + meta.yaml Without label); label in `canary/labels.yaml` — NOT
may read pembangun packet.

```sql
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

CREATE TABLE freeze (
  id               INTEGER PRIMARY KEY AUTOINCREMENT,
  active            INTEGER NOT NULL CHECK (active IN (0.1)),
  reason           TEXT    NOT NULL,
  trigger_run_id    INTEGER REFERENCES canary_runs(id),
  versi_tersangka  TEXT    NOT NULL,          -- judge_bundle_hash
  limit_below_ts   TEXT    NOT NULL,          -- canary positive PASS last
  made_ts        TEXT    NOT NULL,
  is opened_by      TEXT,
  is opened_ts        TEXT,
  evidence_buka       TEXT,                      -- path report holdout
  CHECK ((active = 1) = (is opened_ts IS NULL))
);
CREATE UNIQUE INDEX ux_freeze_one_active ON freeze(active) WHERE active = 1;

CREATE TABLE validations (
  job_id            TEXT PRIMARY KEY,
  made_ts         TEXT NOT NULL,            -- ISO-8601 UTC
  done_ts        TEXT,
  profile            TEXT NOT NULL,
  type             TEXT NOT NULL CHECK (type IN ('rutin','diff_only','release')),
  bundle_hash       TEXT NOT NULL,
  status            TEXT NOT NULL DEFAULT 'ANTRE'
                    CHECK (status IN ('ANTRE','PROCEED','Done','GAGAL_INFRA',
                                      'DITUNDA_ANGGARAN','VALID-TERCEMAR',
                                      'DIVALIDASI_ULANG')),
  verdict           TEXT CHECK (verdict IN ('VALID','TIDAK_VALID','UNCLEAR')),
  exit_code         INTEGER,
  n_runs            INTEGER,
  template_hash     TEXT,
  rubric_hash       TEXT,
  anchors_hash      TEXT,
  model_id          TEXT,
  judge_bundle_hash TEXT,
  preflight_hash    TEXT,
  verdict_path      TEXT,
  tercemar_by     INTEGER REFERENCES freeze(id),
  digantikan_by   TEXT REFERENCES validations(job_id)
);
CREATE INDEX ix_val_status_ts  ON validations(status, done_ts);
CREATE INDEX ix_val_verdict_ts ON validations(verdict, done_ts);
CREATE INDEX ix_val_bundle     ON validations(judge_bundle_hash);
CREATE INDEX ix_val_profile_ts  ON validations(profile, done_ts);

CREATE TABLE canary_registry (
  job_id         TEXT PRIMARY KEY REFERENCES validations(job_id),
  canary_id      TEXT NOT NULL,
  class          TEXT NOT NULL CHECK (class IN ('positive','negative')),
  pool_versi     TEXT NOT NULL,
  seed           INTEGER NOT NULL,
  disisipkan_ts  TEXT NOT NULL
);
CREATE INDEX ix_reg_canary ON canary_registry(canary_id, disisipkan_ts);
CREATE INDEX ix_reg_class  ON canary_registry(class, disisipkan_ts);

CREATE TABLE canary_runs (
  id                INTEGER PRIMARY KEY AUTOINCREMENT,
  job_id            TEXT NOT NULL REFERENCES canary_registry(job_id),
  type_run         TEXT NOT NULL CHECK (type_run IN ('inline','pool','again_n3')),
  run_ts            TEXT NOT NULL,
  judge_bundle_hash TEXT NOT NULL,
  model_id          TEXT NOT NULL,
  verdict           TEXT CHECK (verdict IN ('VALID','TIDAK_VALID','UNCLEAR')),
  outcome           TEXT CHECK (outcome IN ('PASS','ESCAPE','FALSE_BLOCK',
                                            'WRONG_LOCUS','UNCLEAR')),
  terkonfirmasi     INTEGER NOT NULL DEFAULT 0 CHECK (terkonfirmasi IN (0.1)),
  detail_json       TEXT
);
CREATE INDEX ix_runs_job        ON canary_runs(job_id);
CREATE INDEX ix_runs_outcome_ts ON canary_runs(outcome, run_ts);

CREATE VIEW v_validation_real AS
  SELECT v.* FROM validations v
  LEFT JOIN canary_registry r ON r.job_id = v.job_id
  WHERE r.job_id IS NULL;
```

## Sequence operation and transaksi

Work slow (building packet, call judge) always Outside transaksi.

- **insert:** outside transaksi pilih canary, terapkan patch, wake up packet
  with pipeline original, write file packet. `BEGIN IMMEDIATE` → INSERT
  validations (status='ANTRE') → INSERT canary_registry → INSERT outbox
  (job_id, 'enqueue'; pattern outbox used if antrean outside SQLite; if
  antrean in table that same, directly INSERT to antrean). `COMMIT`. Outside
  transaksi: worker outbox push job to antrean, then delete line
  outbox.
- **run (worker that equal to job real):** `BEGIN IMMEDIATE` →
  UPDATE validations SET status='PROCEED' WHERE job_id=? AND status='ANTRE'
  (changes()=0 → job already claimed worker other, worker this stop).
  `COMMIT`. Outside transaksi: run_judge. `BEGIN IMMEDIATE` → UPDATE
  validations SET status='Done', verdict, exit_code, hash, done_ts;
  if job_id exists in canary_registry: INSERT canary_runs (outcome=NULL).
  `COMMIT`.
- **detect:** read labels.yaml (outside DB, only by process canary).
  `BEGIN IMMEDIATE` → count outcome, UPDATE canary_runs SET outcome=?.
  If ESCAPE and type_run != 'again_n3': INSERT canary_runs
  (type_run='again_n3', outcome=NULL), COMMIT, jadwalkan run N=3. If
  ESCAPE and type_run = 'again_n3': UPDATE terkonfirmasi=1, COMMIT, panggil
  freeze. Besides that: COMMIT.
- **freeze (one transaksi BEGIN IMMEDIATE):** count limit below = MAX
  run_ts canary positive PASS last (if NULL, use time aktivasi version
  judge active from manifest). If already exists freeze active, tambahkan reason
  new to freeze that, do not buat line new (index unique menjamin only one
  freeze active). INSERT freeze + UPDATE validations SET
  status='VALID-TERCEMAR', tercemar_by=:fid WHERE verdict='VALID' AND
  status='Done' AND done_ts > :limit AND job_id NOT IN (SELECT job_id
  FROM canary_registry). COMMIT. Outside transaksi, send notifikasi along with
  count validation that marked.
- **unfreeze:** UPDATE freeze SET active=0, is opened_by, is opened_ts,
  evidence_buka WHERE id=? AND active=1. Validation VALID-TERCEMAR NOT automatic
  back to Done — must run repeat, then line old is given status
  DIVALIDASI_ULANG and digantikan_by diisi job that new.
