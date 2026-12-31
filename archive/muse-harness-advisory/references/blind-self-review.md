# Blind self-review T4b — §17.8

Distillation Q9 round 8 (Opus 5.5, 29 Nov 2026). Status: [SEBAGIAN] —
self-review already [EXISTS] as praktik (agent check result
itself before send); gate T4b (blind self-review with
pemutusan automatic): [Recommendation] Opus that now implemented
as KERANGKA in `run_judge.py` (flag `--self-review`).

## Problem (Q9, kerangka T4b): agent judge dirinya itself without buta

(K-8 in rubric §17.0 is notifikasi; blind self-review not
wrong one K-1..K-8 — it kerangka Q9 for judge diri itself.)

Evidence (introspeksi 29 Nov 2026):

- Agent write "already verification full" then sending — no
  that check whether verification correct-correct full.
- Agent write "already read file" then sending — no that
  check whether file correct-correct read.

## Gate T4b (Q9(a), verbatim maknanya)

Before packet is sent to judge, agent MUST run blind
self-review on its package itself:

1. Agent receive packet Without narasi — only diff + criterion
   acceptance. Narasi agent, identity author, result review
   previous, result test agent NOT is sent.
2. Agent check packet with lens adversarial narrow — one lens
   per run (correctness data, security, consistency, naturalness).
   Each lens only lapor finding in its lens, each finding must
   sertakan scenario failure.
3. Result: `LOLOS`, `BANGUN_ULANG`, or `TAMBAH_VERIFIKASI`.

Pemutusan automatic (Q9(b)):

- `BANGUN_ULANG` → packet discarded, wake up repeat from early, exit 3,
  stage "packet-wake up-repeat", without line log.
- `TAMBAH_VERIFIKASI` → cap verdict to UNCLEAR (not TIDAK VALID).
- `LOLOS` → continue.

Implementation: `run_judge.py --self-review <berkas.json>`
(`_load_self_review`). File self-review must load
`packet_sha` that match with sha packet that built and `result`
(LOLOS/BANGUN_ULANG/TAMBAH_VERIFIKASI). If `packet_sha` Mismatch
(M-6 fix1): fail-Hard — `ValueError`, CLI memetakan to exit 3
stage=config, without verdict and without line log (code retained;
document early that menjanjikan "ignored with warning" already
diselaraskan to fail-hard in here, in SKILL.md §17.8, and in rubric
§17.8 — self-review stale that not deliberately diteruskan membunuh one
run, but that more safe than using review for packet other).
Cap T4b applied before summary; field `self_review` dibawa in
line log `n3-summary` if exists.

## Self-test

- `run_judge.py --self-test` (§17): T4b wake up-repeat → exit 3
  packet-wake up-repeat; T4b add-verification → UNCLEAR; T4b pass →
  continue; M-6 fix1: T4b packet_sha not match → fail-hard (exit 3
  stage=config).
