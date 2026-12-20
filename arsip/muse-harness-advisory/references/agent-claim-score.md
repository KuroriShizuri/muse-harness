# Skor kepercayaan agen (agent claim score) — §17.6

Distilasi Q6 ronde 8 (Opus 5.5, 29 Nov 2026). Status: [SEBAGIAN] —
laju verdict judge sudah [ADA] di `monitor.py` (jendela 30 hari,
peringatan sampel kecil, tren bulanan); `monitor.py --agent` +
`--agent-add` + `--agent-close` (presisi + Wilson + celah atas
klaim verifikasi): [REKOMENDASI] Opus yang kini diimplementasikan
sebagai KERANGKA — ambang DITUNDA sampai ada riwayat klaim.

## Masalah (K-6): verifikasi parent tidak punya skor

Bukti (introspeksi 29 Nov 2026):

- Verifikasi parent 29 Nov menemukan 3 temuan yang Opus bantah
  (T-25, T-31, dan satu lagi) — tapi tidak ada yang mencatat
  presisi verifikasi parent dari waktu ke waktu.
- Tanpa skor, tidak ada yang tahu apakah verifikasi parent membaik
  atau memburuk.

## Definisi (Q6(a), verbatim maknanya)

Satu klaim verifikasi = satu pernyataan "HIJAU" atau "LOLOS" yang
dibuat agen atas artefak tertentu, dengan cakupan yang dideklarasikan.
Contoh: "fix4 HIJAU (self-test run_judge 257, kalibrasi 102 kasus,
bukan isi dokumen)". Klaim tanpa cakupan ditolak saat ditulis.

Status penutupan (ditulis oleh EGM atau parent yang menerima temuan,
BUKAN oleh agen yang membuat klaim):

- `BERTAHAN` — klaim benar saat dinilai ulang;
- `DIBANTAH` — klaim salah, dengan jenis bantahan
  (`pohon-salah`, `hijau-palsu`, atau lain);
- `CELAH_CAKUPAN` — temuan di luar cakupan yang dideklarasikan
  (bukan bantahan — dicatat di metrik terpisah);
- `TIDAK_TERUJI` — klaim belum pernah dinilai ulang (tidak masuk
  penyebut presisi).

## Metrik (Q6(b))

- presisi = BERTAHAN / (BERTAHAN + DIBANTAH), atas 20 klaim tertutup
  terakhir;
- batas bawah Wilson 95% atas presisi itu;
- celah = CELAH_CAKUPAN dalam 20 klaim tertutup terakhir / jumlah
  klaim dalam jendela 20 itu (D-6 fix1 — dokumen awal menulis
  "CELAH_CAKUPAN / klaim tertutup" tanpa jendela, sedangkan kode
  `monitor.py` menghitung `celah_n / len(jendela)` dengan jendela =
  20 klaim tertutup terakhir; yang benar adalah rumusan kode ini);
- 5 bantahan terakhir (dengan jenis bantahan).

Implementasi: `scripts/monitor.py --agent [--claims
runs/agent_claims.jsonl]`, `wilson_lower(k, n)`,
`agent_report()`, `agent_add()`, `agent_close()`. Jejak klaim
terpisah dari runs.jsonl: `runs/agent_claims.jsonl`.

## Ambang — DITUNDA (Q6(c), verbatim maknanya)

Ambang 0,80 dan jendela 20 klaim adalah titik awal yang belum
dikalibrasi — tidak ada riwayat klaim. Ambang DITUNDA sampai riwayat
klaim diisi ulang (manual 29 Nov) dan ambang ditetapkan dari data
itu. `agent_report()` menghitung + melaporkan, tetapi TIDAK
menegakkan ambang sebagai gerbang. Peringatan yang dilaporkan
(kerangka):

- <10 klaim tertutup → "Data kurang. Pakai aturan paling ketat
  (EGM wajib)."
- batas bawah Wilson < 0,80 → "Verifikasi parent tidak boleh menjadi
  satu-satunya dasar pengiriman ke Opus. EGM wajib lebih dulu."
- ≥1 DIBANTAH jenis pohon-salah/hijau-palsu dalam 10 klaim terakhir
  → peringatan yang sama.
- celah > 0,5 dalam 20 klaim terakhir → "Blind self-review (Q9)
  wajib, dengan lensa cakupan."

Contoh Opus (Q6(c)): bila presisi 0,75 atas 20 klaim (15 BERTAHAN,
5 DIBANTAH), batas bawah Wilson ≈ 0,53 — jauh di bawah 0,80, jadi
verifikasi parent tidak boleh menjadi satu-satunya dasar pengiriman
ke Opus; EGM wajib lebih dulu.

## Self-test

- `monitor.py --self-test` (§17.6): vektor Wilson (20/20 → 0,839;
  16/20 → 0,584; 0/10 → 0,0; 0/0 → None) + laporan (presisi 8/10,
  celah 1/11, wilson bawah < 0,80) + tutup klaim + tolak tambah
  tanpa cakupan / id duplikat / status penutupan salah.
