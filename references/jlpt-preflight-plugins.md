# Set plugin preflight domain JLPT (ronde 7 Q4 — Opus 5.5, 29 Nov 2026) [REKOMENDASI]

Rancangan, belum diimplementasikan dan belum diuji. Set ini melengkapi
interface plugin di `references/preflight-plugin-interface.md` (kontrak
`ObservasiPreflight`, aturan blokir, registrasi lewat `preflight_plugins`
di profile.yaml). Plugin-plugin di sini adalah isi domain JLPT dari
interface itu; kriteria yang dirujuk adalah kriteria domain JLPT
(K-DATA-*, K-SRC-*, K-TEST-*, K-GOLD-*, K-ROUTE-*, K-FMT-*, K-MCP-*,
K-DOC-*, K-NAT-*).

## Tabel 10 plugin (prioritas = urutan pengerjaan)

| Prioritas | Plugin | Kriteria | Blokir hanya untuk | Selain itu |
|---|---|---|---|---|
| 1 | jlpt_schema | K-DATA-04: header, jumlah kolom, tipe, format ID, ID unik, nilai level dalam {N1…N5}, level di kolom yang benar (mis. n3.tsv berisi N3) | Semua pelanggaran ini, karena sepenuhnya mekanis | - |
| 2 | jlpt_reading_dupes (ronde 6) | K-DATA-01, 02, 03 | Duplikat lintas level tanpa contested | Pelanggaran bacaan dan NFC: kirim_ke_judge |
| 3 | jlpt_source_trace | K-SRC-01 (kritis): setiap entri yang level-nya berubah atau baru mencantumkan sources, ID sumbernya ada di sources.yaml, dan entri contested punya minimal 2 sumber | Sumber kosong atau ID sumber tidak ada | Sumber hanya bertingkat 4 (inferensi): kirim_ke_judge |
| 4 | test_weakening (per suite: consistency, golden, routing, false-positive, naturalness, MCP) | K-TEST-03, K-TEST-05: kasus dihapus, asersi dilonggarkan, skip/xfail ditambah, korpus false-positive dikurangi | assert True, atau skip ditambah di area yang berubah | Penghapusan atau perubahan kasus: kirim_ke_judge, karena alasan perubahannya butuh penilaian |
| 5 | golden_parity | K-GOLD-01: jumlah golden tetap 7, perubahan golden punya EV alasan tipe GOLDEN_CHANGE yang menunjuk perubahan spesifikasi, dan golden baru tidak identik dengan output kode yang juga berubah | Golden berubah tanpa entri GOLDEN_CHANGE | Golden berubah dengan alasan: kirim_ke_judge |
| 6 | routing_config | K-ROUTE-01, 02: trigger menunjuk skill atau tool yang ada, tidak ada skill yang tidak terjangkau, trigger tumpang tindih antar-skill (diuji dengan korpus contoh permintaan), dan setiap trigger yang berubah punya tes routing yang menyentuhnya | Referensi ke skill atau tool yang tidak ada | Tumpang tindih dan trigger tanpa tes: kirim_ke_judge, karena tumpang tindih bisa disengaja lewat prioritas |
| 7 | consistency_extra | K-DATA-03, K-FMT-01: NFC di semua berkas, lebar penuh vs setengah di kolom yang dideklarasikan, newline, BOM, dan format ID lintas berkas di luar 42 pola | NFC dilanggar di kolom yang ditandai kunci di skema, karena merusak pencocokan | Sisanya: kirim_ke_judge |
| 8 | mcp_manifest | K-MCP-01: tool di manifest MCP cocok dengan 19 kasus smoke, dan perubahan skema input tool disertai perubahan smoke | Tool dipakai di routing atau smoke tetapi tidak ada di manifest | Perubahan skema tanpa perubahan smoke: kirim_ke_judge |
| 9 | doc_claims | K-DOC-01, 02: angka di README dan tabel cakupan (jumlah entri per level, level yang didukung) dibandingkan dengan data | Tidak ada | Selisih: kirim_ke_judge. Judge yang menentukan apakah selisih itu naik menjadi pemblokir |
| 10 | naturalness_coverage | K-NAT-01: setiap contoh kalimat yang berubah atau baru punya field register dan tersentuh suite naturalness atau antrean tinjauan | Tidak ada | kirim_ke_judge |

Plugin naturalness tidak menilai kenaturalan. Ia hanya memeriksa
cakupan. Heuristik keigo berbasis pola sengaja tidak dimasukkan ke
preflight, karena akan menghasilkan false-blocker.

## Urutan eksekusi lewat requires

- jlpt_schema dijalankan pertama, karena semua plugin data membaca TSV
  yang skemanya sudah tervalidasi.
- jlpt_reading_dupes, jlpt_source_trace, dan consistency_extra bergantung
  pada jlpt_schema.
- routing_config dijalankan sebelum mcp_manifest.
- test_weakening, golden_parity, doc_claims, dan naturalness_coverage
  independen.
- Prioritas di tabel adalah urutan pengerjaan: plugin yang paling banyak
  menutup kesalahan berkorelasi dengan kepastian mekanis tertinggi
  dikerjakan lebih dulu.

## Aturan blokir

Aturan blokir tetap sama dengan ronde 6: hanya untuk kriteria kelas
kritis yang bisa diputuskan secara mekanis. Kalau plugin menulis blokir
untuk kriteria yang tidak kritis, harness menurunkannya. K-DATA-04, K-SRC-01, K-GOLD-01, dan K-ROUTE-01 harus ditandai kelas: kritis di kriteria.yaml — kriteria kritis dibaca dari field kelas di kriteria.yaml. Kalau tidak, harness akan menurunkan blokir menjadi kirim_ke_judge.
