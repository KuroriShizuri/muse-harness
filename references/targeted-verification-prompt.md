# Prompt Verifikasi Tertarget + Skema Log — dari training ronde 4, sesi "Harness Training — N=3 Verification" (Opus 5.5)

Dipakai untuk pemblokir yang muncul di 1 dari 3 run judge. Pengaturan
panggilan: model judge yang sama atau lebih kuat, temperature 0, konteks
bersih tanpa transkrip run asli. Jangan sertakan informasi bahwa dua run
lain tidak menemukannya selain kalimat "1 dari 3" di atas, supaya
verifikator tidak terdorong untuk ikut menolak.

## Prompt verifikasi tertarget (teks lengkap)

Placeholder ditulis dalam `{{...}}`. Selebihnya dikirim apa adanya.

```
Anda adalah verifikator independen. Tugas Anda adalah memeriksa SATU temuan pemblokir yang dilaporkan oleh evaluator sebelumnya. Temuan ini hanya muncul di 1 dari 3 run evaluasi independen, jadi ada kemungkinan nyata bahwa temuan ini keliru. Jangan berasumsi temuan ini benar. Jangan pula berasumsi temuan ini salah. Periksa sendiri terhadap artefak.

=== KRITERIA ===
ID kriteria: {{criterion_id}}
Teks kriteria (persis):
"""
{{criterion_text}}
"""

=== TEMUAN YANG DIPERIKSA ===
ID temuan: {{finding_id}}
Tingkat keparahan yang diklaim: BLOCKER
Deskripsi temuan:
"""
{{finding_description}}
"""
Bukti kutipan yang diajukan evaluator (diklaim berasal dari artefak):
"""
{{quoted_evidence}}
"""
Lokasi yang diklaim: {{claimed_location}}

=== ARTEFAK ===
"""
{{artifact_content}}
"""

=== INSTRUKSI ===
Kerjakan langkah-langkah berikut secara berurutan.

1. CEK KUTIPAN. Cari bukti kutipan di dalam artefak. Laporkan apakah kutipan itu muncul secara verbatim, muncul dengan perbedaan (jelaskan perbedaannya), atau tidak ditemukan. Jika tidak ditemukan atau maknanya berubah, temuan tidak boleh dikonfirmasi berdasarkan kutipan tersebut.

2. CEK MITIGASI. Cari bagian lain dari artefak yang mungkin mencegah masalah tersebut, misalnya validasi di tempat lain, guard, middleware, default, penanganan error, atau dokumentasi yang mengubah persyaratan. Kutip setiap mitigasi yang Anda temukan.

3. BUKTIKAN DENGAN SKENARIO KONKRET ATAU TARIK KEMBALI TEMUAN ITU. Susun satu skenario konkret yang menunjukkan bahwa kriteria dilanggar:
- input atau kondisi awal yang spesifik (nilai nyata, bukan "input tertentu"),
- langkah eksekusi atau penalaran yang dapat dilacak ke baris/kalimat dalam artefak,
- hasil yang teramati menurut artefak,
- hasil yang diwajibkan oleh kriteria,
- kata atau frasa mana dalam teks kriteria yang dilanggar.
Jika Anda tidak dapat menyusun skenario seperti itu hanya dari isi artefak dan teks kriteria, Anda WAJIB menarik kembali temuan itu (RETRACTED). Kemungkinan, kecurigaan, atau "praktik yang kurang baik" tidak cukup.

4. AMBIGU hanya boleh dipilih jika skenario bergantung pada SATU fakta spesifik yang tidak ada dalam artefak (misalnya konfigurasi, versi, ukuran data), atau jika teks kriteria secara wajar memiliki dua tafsiran yang menghasilkan putusan berbeda. Sebutkan fakta atau tafsiran itu secara eksplisit, dan sebutkan apa yang akan menyelesaikannya. AMBIGU tidak boleh dipakai untuk menghindari keputusan.

5. NILAI ULANG KEPARAHAN. Jika pelanggaran nyata tetapi tidak memenuhi definisi pemblokir (tidak menggagalkan kriteria secara keseluruhan), konfirmasi temuan dengan keparahan yang diturunkan dan jelaskan alasannya.

=== FORMAT KELUARAN ===
Balas HANYA dengan JSON berikut, tanpa teks lain:
{
  "finding_id": "{{finding_id}}",
  "quote_check": {
    "status": "VERBATIM" | "ALTERED" | "NOT_FOUND",
    "located_at": "<lokasi aktual atau null>",
    "difference": "<jelaskan jika ALTERED, selain itu null>"
  },
  "mitigations_found": [
    {"quote": "<kutipan verbatim>", "location": "<lokasi>", "neutralizes_finding": true | false}
  ],
  "scenario": {
    "input_or_precondition": "<nilai konkret>",
    "steps": ["<langkah 1 + rujukan lokasi>", "..."],
    "observed_result": "<...>",
    "required_result": "<...>",
    "violated_criterion_phrase": "<frasa persis dari teks kriteria>"
  } | null,
  "verdict": "CONFIRMED" | "RETRACTED" | "AMBIGUOUS",
  "severity_after": "BLOCKER" | "MAJOR" | "MINOR" | null,
  "missing_fact_or_interpretation": "<wajib jika AMBIGUOUS, selain itu null>",
  "resolution_needed": "<wajib jika AMBIGUOUS: apa yang akan memutuskannya>",
  "rationale": "<maksimal 5 kalimat>"
}

Aturan konsistensi:
- CONFIRMED mensyaratkan quote_check.status = VERBATIM (atau ALTERED tanpa perubahan makna), scenario tidak null, dan tidak ada mitigasi dengan neutralizes_finding = true.
- RETRACTED mensyaratkan scenario = null ATAU ada mitigasi yang menetralkan ATAU quote_check.status = NOT_FOUND.
- AMBIGUOUS mensyaratkan missing_fact_or_interpretation tidak null.
```

## Standar bukti per hasil

| Hasil | Syarat yang harus terpenuhi semua |
|---|---|
| Mengonfirmasi | Kutipan ditemukan verbatim di lokasi yang bisa ditunjuk. Ada skenario dengan input konkret yang jalur eksekusinya dapat dilacak ke artefak. Hasilnya melanggar frasa tertentu di kriteria. Tidak ada mitigasi di bagian lain artefak. |
| Menolak | Cukup satu dari ini: kutipan tidak ada atau maknanya berubah, ada mitigasi yang menetralkan masalah, kriteria sebenarnya tidak mewajibkan hal itu, atau skenario konkret tidak bisa disusun. |
| Ambigu | Kutipan valid dan skenario masuk akal, tetapi putusannya bergantung pada satu fakta yang disebutkan secara eksplisit dan berada di luar artefak, atau pada dua tafsiran kriteria yang sama-sama wajar. |

Contoh mengonfirmasi. Kriterianya: "Semua endpoint /admin/* wajib menolak request tanpa autentikasi." Kutipan router.get('/admin/export', exportCsv) ditemukan verbatim di routes.js:42. Middleware requireAuth hanya dipasang pada /api/* (app.js:15), dan tidak ada guard di dalam exportCsv. Skenarionya: GET /admin/export tanpa header Authorization akan menjalankan exportCsv dan mengembalikan 200 berisi CSV. Ini melanggar frasa "wajib menolak request tanpa autentikasi".

Contoh menolak. Temuannya: "SQL injection di fungsi search." Kutipan yang diajukan adalah query = f"SELECT ... WHERE name = '{term}'". Di artefak, baris itu hanya ada di tests/fixtures/legacy_example.py. Kode produksi search.py:18 memakai cursor.execute(sql, (term,)), yang sudah diparameterisasi. Skenario injeksi terhadap kode produksi tidak bisa disusun, sehingga temuan ditarik kembali.

Contoh ambigu. Kriterianya: "Halaman daftar pesanan harus dimuat di bawah 500 ms." Temuannya adalah pola N+1 query di orders.py:30, dan kutipan itu valid. Skenario pelanggaran hanya terjadi jika pengguna memiliki lebih dari sekitar 200 pesanan, sementara artefak tidak menyebutkan ukuran data atau pagination. Fakta yang hilang adalah batas jumlah pesanan per halaman atau ukuran data realistis. Hal itu bisa diselesaikan dengan konfigurasi pagination atau data produksi.

Kebijakan disposisi (pilih satu dan catat di log):

- CONFIRMED: pemblokir tetap berlaku meskipun hanya muncul di 1 dari 3 run.
- RETRACTED: temuan dibuang dari hasil agregat. Catatannya tetap disimpan.
- AMBIGUOUS: dieskalasi ke manusia. Secara default temuan ini tidak memblokir otomatis. Untuk kriteria keamanan atau kehilangan data, fail-closed, yaitu tetap memblokir sampai manusia memutuskan.

## Pencatatan di run log

Prinsipnya: log bersifat append-only. Baris run N=3 tidak pernah diubah.
Verifikasi dicatat sebagai record tersendiri yang merujuk ke baris run
tersebut, lalu hasil agregat merujuk ke keduanya.

Field wajib pada record verifikasi:

| Kelompok | Field |
|---|---|
| Identitas | verification_id, eval_id (induk batch N=3), timestamp |
| Asal temuan | finding_id, source_run_id (run yang memunculkannya), finding_fingerprint (hash dari criterion_id + lokasi + kutipan yang dinormalisasi) |
| Konkordansi | concordance (misalnya "1/3"), other_runs (status di run lain: absent atau present_lower_severity beserta finding_id padanannya), match_method (cara mencocokkan temuan antar run) |
| Reproduksibilitas | artifact_hash, criterion_id, criterion_text_hash, prompt_template_version, prompt_hash (prompt yang sudah dirender), model, temperature, seed jika ada |
| Hasil | quote_check.status, quote_check.located_at, mitigations_found, scenario, verdict, severity_before, severity_after, missing_fact_or_interpretation, rationale |
| Validasi | schema_valid, consistency_rules_passed (aturan konsistensi dari prompt di atas), retry_count |
| Disposisi | disposition_policy_version, final_disposition (BLOCKS / DROPPED / ESCALATED / DOWNGRADED), resolved_by (auto / human:<id>), human_decision dan human_rationale jika dieskalasi |
| Bahan mentah | raw_response_ref (path atau ID blob respons lengkap), tokens_in, tokens_out, cost |

Hubungan dengan baris run N=3 (contoh):

```
{"type":"judge_run","eval_id":"ev-0412","run_id":"ev-0412-r1","run_index":1,"artifact_hash":"sha256:ab12…","prompt_template_version":"judge-v7","model":"…","findings":[{"finding_id":"f-r1-03","fingerprint":"fp-9c1e","severity":"BLOCKER","criterion_id":"C4"}]}
{"type":"judge_run","eval_id":"ev-0412","run_id":"ev-0412-r2","run_index":2,"artifact_hash":"sha256:ab12…","findings":[]}
{"type":"judge_run","eval_id":"ev-0412","run_id":"ev-0412-r3","run_index":3,"artifact_hash":"sha256:ab12…","findings":[{"finding_id":"f-r3-01","fingerprint":"fp-77aa","severity":"MINOR","criterion_id":"C2"}]}
{"type":"targeted_verification","verification_id":"tv-0412-01","eval_id":"ev-0412","finding_id":"f-r1-03","source_run_id":"ev-0412-r1","finding_fingerprint":"fp-9c1e","concordance":"1/3","other_runs":[{"run_id":"ev-0412-r2","status":"absent"},{"run_id":"ev-0412-r3","status":"absent"}],"match_method":"fingerprint_exact+criterion_id","artifact_hash":"sha256:ab12…","prompt_template_version":"tverify-v2","prompt_hash":"sha256:5f0d…","model":"…","temperature":0,"quote_check":{"status":"VERBATIM","located_at":"routes.js:42"},"mitigations_found":[],"scenario":{"input_or_precondition":"GET /admin/export tanpa header Authorization","steps":["…"],"observed_result":"200 + CSV","required_result":"401/403","violated_criterion_phrase":"wajib menolak request tanpa autentikasi"},"verdict":"CONFIRMED","severity_before":"BLOCKER","severity_after":"BLOCKER","schema_valid":true,"consistency_rules_passed":true,"disposition_policy_version":"disp-v1","final_disposition":"BLOCKS","resolved_by":"auto","raw_response_ref":"blobs/tv-0412-01.json","timestamp":"2026-11-29T10:14:02Z"}
{"type":"aggregate","eval_id":"ev-0412","run_ids":["ev-0412-r1","ev-0412-r2","ev-0412-r3"],"verification_ids":["tv-0412-01"],"blockers":[{"fingerprint":"fp-9c1e","basis":"targeted_verification","verification_id":"tv-0412-01"}],"final_verdict":"FAIL"}
```

Aturan agar jejak audit lengkap:

- Setiap pemblokir di record aggregate harus punya basis, yaitu majority (2/3 atau 3/3) atau targeted_verification dengan verification_id. Pemblokir tanpa basis berarti log rusak.
- Setiap temuan pemblokir 1/3 di baris judge_run harus punya tepat satu record targeted_verification dengan finding_id yang sama. Jika verifikasi diulang karena gagal schema, catat sebagai record baru yang menunjuk ke record sebelumnya lewat supersedes. Record lama jangan ditimpa.
- artifact_hash di record verifikasi harus sama dengan hash di ketiga baris run. Jika berbeda, verifikasi itu tidak sah karena memeriksa artefak yang berbeda.
- Keputusan manusia untuk kasus AMBIGUOUS ditambahkan sebagai record human_resolution yang merujuk ke verification_id, lalu record aggregate baru diterbitkan dengan supersedes yang menunjuk ke agregat sebelumnya.

Dengan susunan ini, auditor bisa menelusuri satu jalur: putusan akhir,
lalu basis pemblokir, lalu record verifikasi (prompt, model, skenario,
bukti), lalu baris run asal dan status temuan itu di dua run lainnya.
