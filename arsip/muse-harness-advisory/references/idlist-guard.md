# Sufiks daftar-ID + guard teks kanonik (tier opsional)

Tier opsional di atas kepala hemat 1944 karakter: kepala TIDAK diubah;
sufiks berikut ditempel persis sesudah kepala, dan SELURUH keluaran
judge divalidasi `scripts/idlist_guard.py` apa adanya (whole-output,
tanpa ekstraksi potongan dari prosa/fence/JSON; penyimpangan struktural apa pun
UNCLEAR+rejected (baris kosong tepi diterima), exit 2; exit 0 berarti format diterima, BUKAN
berarti VALID — verdict wajib dibaca dari JSON keluaran, TIDAK VALID
juga exit 0). Verdict CLI selalu verdict adapter lokus P53
(`ke_kontrak_live`), bukan verdict format mentah: temuan tanpa data
gate terbukti dibatasi UNCLEAR (lokus fiktif tidak meloloskan VALID
maupun mengonfirmasi TIDAK VALID). Data gate diberikan lewat
`--data-gate gate.json` (`{"berkas_diff": [...], "rentang_hunk":
{"berkas": [[awal, akhir]]}}`); gate rusak/hilang = UNCLEAR+rejected
exit 2. Gate dibaca `O_NOFOLLOW`+fstat (symlink/hardlink/FIFO
ditolak) dan di-parse JSON ketat `safe_io.parse_json_strict`
(kunci duplikat ditolak, bukan last-wins). CLI hanya memvalidasi kanal utama; kanal verdict lama
hanya aman bila pemanggil merutekannya lewat `gabung_kanal` — format
bebas di kanal itu ditolak UNCLEAR oleh fungsi tersebut, kanal lama hanya boleh hadir dalam format ketat
`T<n> K-XXX-NN SEVERITY` yang sepakat ID+severity (fungsi
`gabung_kanal`; kanal lama whitespace-saja ditolak, hanya tidak
hadir/kosong persis yang berarti tanpa kanal lama). Guard ini lapis
penolak format, bukan pengganti
`parse_verdict.py`.

## Sufiks persis (+770 karakter termasuk spasi pemisah awal, bentuk teruji)

```text
ID kriteria hanya persis salah satu: K-CODE-01 K-TEST-01 K-TEST-02 K-TEST-03 K-DATA-01 K-DATA-02 K-DOC-01 K-DOC-02 K-SEC-01 K-SEC-02 K-TRACE-01 K-REPRO-01 K-LIMIT-01 K-CONF-01 K-DIFF-01 K-GOLD-01 K-AGG-01 K-SCOPE-01. Satu akar satu temuan, salinan propagated bukan temuan baru; presedensi K-SEC>K-DATA>K-TEST>K-DOC>K-CODE. Keluaran SELURUHNYA teks persis format ini, tanpa JSON, tanpa fence, tanpa prosa lain: tiap temuan satu baris "TEMUAN T1 K-DATA-01 PEMBLOKIR F01 3 5 | ringkasan singkat" (nomor T berurutan, severity PEMBLOKIR|DOKUMEN|MINOR, berkas dan baris awal-akhir lokus akar); tanpa temuan tulis "TEMUAN NIHIL". Sesudahnya baris konflik: "KONFLIK | sumber A vs sumber B" per konflik setara yang ditahan, atau "KONFLIK NIHIL". Baris terakhir persis "SELESAI".
```

## Bukti dan batas

- Regresi segar label terkunci 448c4567, 36 bundle, GT 42, 72
  penilaian paired: strict F1 0,7765 lawan 0,7654 baseline daftar-ID
  JSON bebas, benar 27/36 lawan 26/36, enum 43/43 lawan 39/39,
  guard-reject 0/36, escape 0/18 dan false-blocker 0/6 kedua lengan,
  diskordan 4-3 McNemar exact p=1,0. Setara, bukan superioritas.
- Bahan aktif atribusi adalah daftar 18 ID; skema JSON kalah dua
  jalur berurutan dan tidak dipakai. Regex enum di parse_verdict
  tidak di-merge; enum ditegakkan struktural di guard ini dan
  self-test menegaskan salinannya identik dengan rubric_v1.2.yaml.
- Caveat: bundle sintetis templat sekeluarga, satu draw per lengan,
  judge Muse tunggal, label konstruksi, presedensi ringkas 5
  keluarga. Menjadikan tier ini default (mengganti instruksi JSON di
  kepala) adalah prompt berbeda dari yang teruji dan wajib regresi
  segar tersendiri sebelum merge.
