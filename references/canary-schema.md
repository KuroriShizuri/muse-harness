# Skema SQLite canary.py (ronde 6 Q3 — Opus 5.5, 29 Nov 2026) [REKOMENDASI]

Rancangan, belum diimplementasikan dan belum diuji. Satu berkas state:
`state/harness.db` (atomik). Definisi canary di `canary/pool/<canary_id>/`
(patch.diff + meta.yaml TANPA label); label di `canary/labels.yaml` — TIDAK
boleh dibaca pembangun paket.

```sql
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

CREATE TABLE freeze (
  id               INTEGER PRIMARY KEY AUTOINCREMENT,
  aktif            INTEGER NOT NULL CHECK (aktif IN (0,1)),
  alasan           TEXT    NOT NULL,
  pemicu_run_id    INTEGER REFERENCES canary_runs(id),
  versi_tersangka  TEXT    NOT NULL,          -- judge_bundle_hash
  batas_bawah_ts   TEXT    NOT NULL,          -- canary positif PASS terakhir
  dibuat_ts        TEXT    NOT NULL,
  dibuka_oleh      TEXT,
  dibuka_ts        TEXT,
  bukti_buka       TEXT,                      -- path laporan holdout
  CHECK ((aktif = 1) = (dibuka_ts IS NULL))
);
CREATE UNIQUE INDEX ux_freeze_satu_aktif ON freeze(aktif) WHERE aktif = 1;

CREATE TABLE validations (
  job_id            TEXT PRIMARY KEY,
  dibuat_ts         TEXT NOT NULL,            -- ISO-8601 UTC
  selesai_ts        TEXT,
  profil            TEXT NOT NULL,
  jenis             TEXT NOT NULL CHECK (jenis IN ('rutin','diff_only','rilis')),
  bundle_hash       TEXT NOT NULL,
  status            TEXT NOT NULL DEFAULT 'ANTRE'
                    CHECK (status IN ('ANTRE','BERJALAN','SELESAI','GAGAL_INFRA',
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
  tercemar_oleh     INTEGER REFERENCES freeze(id),
  digantikan_oleh   TEXT REFERENCES validations(job_id)
);
CREATE INDEX ix_val_status_ts  ON validations(status, selesai_ts);
CREATE INDEX ix_val_verdict_ts ON validations(verdict, selesai_ts);
CREATE INDEX ix_val_bundle     ON validations(judge_bundle_hash);
CREATE INDEX ix_val_profil_ts  ON validations(profil, selesai_ts);

CREATE TABLE canary_registry (
  job_id         TEXT PRIMARY KEY REFERENCES validations(job_id),
  canary_id      TEXT NOT NULL,
  kelas          TEXT NOT NULL CHECK (kelas IN ('positif','negatif')),
  pool_versi     TEXT NOT NULL,
  seed           INTEGER NOT NULL,
  disisipkan_ts  TEXT NOT NULL
);
CREATE INDEX ix_reg_canary ON canary_registry(canary_id, disisipkan_ts);
CREATE INDEX ix_reg_kelas  ON canary_registry(kelas, disisipkan_ts);

CREATE TABLE canary_runs (
  id                INTEGER PRIMARY KEY AUTOINCREMENT,
  job_id            TEXT NOT NULL REFERENCES canary_registry(job_id),
  jenis_run         TEXT NOT NULL CHECK (jenis_run IN ('inline','pool','ulang_n3')),
  run_ts            TEXT NOT NULL,
  judge_bundle_hash TEXT NOT NULL,
  model_id          TEXT NOT NULL,
  verdict           TEXT CHECK (verdict IN ('VALID','TIDAK_VALID','UNCLEAR')),
  outcome           TEXT CHECK (outcome IN ('PASS','ESCAPE','FALSE_BLOCK',
                                            'WRONG_LOCUS','UNCLEAR')),
  terkonfirmasi     INTEGER NOT NULL DEFAULT 0 CHECK (terkonfirmasi IN (0,1)),
  detail_json       TEXT
);
CREATE INDEX ix_runs_job        ON canary_runs(job_id);
CREATE INDEX ix_runs_outcome_ts ON canary_runs(outcome, run_ts);

CREATE VIEW v_validasi_nyata AS
  SELECT v.* FROM validations v
  LEFT JOIN canary_registry r ON r.job_id = v.job_id
  WHERE r.job_id IS NULL;
```

## Urutan operasi dan transaksi

Pekerjaan lambat (membangun paket, memanggil judge) selalu DI LUAR transaksi.

- **insert:** di luar transaksi pilih canary, terapkan patch, bangun paket
  dengan pipeline asli, tulis berkas paket. `BEGIN IMMEDIATE` → INSERT
  validations (status='ANTRE') → INSERT canary_registry → INSERT outbox
  (job_id, 'enqueue'; pola outbox dipakai bila antrean di luar SQLite; bila
  antrean di tabel yang sama, langsung INSERT ke antrean). `COMMIT`. Di luar
  transaksi: worker outbox mendorong job ke antrean, lalu menghapus baris
  outbox.
- **run (worker yang sama dengan job nyata):** `BEGIN IMMEDIATE` →
  UPDATE validations SET status='BERJALAN' WHERE job_id=? AND status='ANTRE'
  (changes()=0 → job sudah diklaim worker lain, worker ini berhenti).
  `COMMIT`. Di luar transaksi: run_judge. `BEGIN IMMEDIATE` → UPDATE
  validations SET status='SELESAI', verdict, exit_code, hash, selesai_ts;
  bila job_id ada di canary_registry: INSERT canary_runs (outcome=NULL).
  `COMMIT`.
- **detect:** baca labels.yaml (di luar DB, hanya oleh proses canary).
  `BEGIN IMMEDIATE` → hitung outcome, UPDATE canary_runs SET outcome=?.
  Bila ESCAPE dan jenis_run != 'ulang_n3': INSERT canary_runs
  (jenis_run='ulang_n3', outcome=NULL), COMMIT, jadwalkan run N=3. Bila
  ESCAPE dan jenis_run = 'ulang_n3': UPDATE terkonfirmasi=1, COMMIT, panggil
  freeze. Selain itu: COMMIT.
- **freeze (satu transaksi BEGIN IMMEDIATE):** hitung batas bawah = MAX
  run_ts canary positif PASS terakhir (bila NULL, pakai waktu aktivasi versi
  judge aktif dari manifest). Bila sudah ada freeze aktif, tambahkan alasan
  baru ke freeze itu, jangan buat baris baru (indeks unik menjamin hanya satu
  freeze aktif). INSERT freeze + UPDATE validations SET
  status='VALID-TERCEMAR', tercemar_oleh=:fid WHERE verdict='VALID' AND
  status='SELESAI' AND selesai_ts > :batas AND job_id NOT IN (SELECT job_id
  FROM canary_registry). COMMIT. Di luar transaksi, kirim notifikasi beserta
  jumlah validasi yang ditandai.
- **unfreeze:** UPDATE freeze SET aktif=0, dibuka_oleh, dibuka_ts,
  bukti_buka WHERE id=? AND aktif=1. Validasi VALID-TERCEMAR TIDAK otomatis
  kembali ke SELESAI — harus dijalankan ulang, lalu baris lama diberi status
  DIVALIDASI_ULANG dan digantikan_oleh diisi job yang baru.
