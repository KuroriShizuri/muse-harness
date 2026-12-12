# Indeks Locus Baris + Verifikasi Locus Temuan

**Kejujuran sumber:** ini desain sendiri yang dibuat pada batch6
antrean perbaikan harness. Bukan standar dari paper mana pun, bukan
adopsi kerangka eksternal, dan belum teruji pada data produksi —
angka self-test di `scripts/locus_index.py --self-test` hanya
membuktikan perilaku mekanisnya pada kasus buatan sendiri.
Khususnya semua ambang numeriknya — lebar span maks 50 baris
atau 10% berkas, anggaran total 50.000 baris / 4.000.000
karakter per verify — adalah **heuristik buatan sendiri yang
belum teruji/dikalibrasi pada data nyata**: angka bulat yang
dipilih dari penalaran orde-besar (locus harus spesifik; kerja
verify harus terbatas), bukan hasil pengukuran distribusi
temuan/berkas sungguhan. Ambang yang salah kalibrasi bisa
menurunkan temuan sah ke triage (arah aman, beban manusia)
atau membiarkan span lebar lolos saringan leksikal.

## Masalah yang diselesaikan

Judge yang mengutip locus ("berkas X baris Y") dari paket teks bebas
bisa mengarang locus: berkas/baris yang tidak ada, span kosong, atau
span yang isinya tidak berhubungan dengan kriteria yang diklaim
dilanggar. Tanpa pemeriksaan mekanis, temuan BLOCKER berlocus karangan
tetap dihitung ke verdict turunan.

## Cara kerja

1. **Index** (`locus_index.py index`): tiap berkas diberi ID `F1`,
   `F2`, ... dan tiap baris label `L001|`, `L002|`, ... pada keluaran
   terindeks yang dilihat judge. Header berkas menulis path sebagai
   string JSON ter-escape (`ensure_ascii` + escape spoof), **bukan
   mentah**: nama berkas yang mengandung U+2028/NEL/ZWSP/NBSP +
   `=== F9`/`L001|` tidak bisa menyamar jadi header/label baru
   (pemisah unicode tampil sebagai `\uXXXX` literal, pola ASCII-nya
   ter-escape; path asli pulih via `json.loads(unescape_line(...))`).
   Manifest JSON mencatat `file_id`, `path` relatif terhadap root,
   `total_lines`, dan `sha256` berkas mentah — manifest adalah
   otoritas path, header hanya tampilan untuk judge.
2. **Anti-spoof:** pola `L<angka>|` di isi asli di-escape menjadi
   `L<angka>[|]` dan `=== F<angka>` menjadi `===[=] F<angka>` **di
   mana pun keduanya muncul**, bukan hanya di awal baris visual —
   jadi indentasi spasi unicode (NBSP, U+2003, U+3000, dst., juga
   sebagai pemisah `===` dan `F<angka>`), pemisah unicode/kontrol/
   ANSI (U+2028, U+2029, VT, FF, NEL, C0/C1), isi OSC/DCS/APC, dan
   CSI tak lengkap sebelum pola semuanya tertutup. Karakter
   format/zero-width/blank yang disisipkan di tengah pola
   (`=\u200b== F9`, `L\u200b001|`, `L001\u200b|`) juga dikenali
   sebagai spoof. Kelas formatnya **bukan daftar tangan** (daftar
   tangan melewatkan karakter tag U+E0020, Mongolian free
   variation selector U+180B, dan blank U+2800/U+3164): kategori
   Unicode `Cf` via `unicodedata.category` (ZWSP, word joiner,
   bidi, soft hyphen, arabic letter mark, BOM, karakter tag
   U+E0001/U+E0020..U+E007F, dst.) plus eksplisit non-Cf —
   FVS U+180B..U+180D/U+180F, variation selector lain,
   blank/filler U+2800/U+3164/U+115F/U+1160/U+FFA0, dan
   rentang default-ignorable (DICP) yang belum teralokasi
   sehingga kategorinya `Cn`, bukan `Cf`: U+2065,
   U+FFF0..U+FFF8, U+E0000..U+E0FFF (Cn di luar rentang DICP
   itu bukan format). Gap
   `===`–`F<angka>` memakai kategori `Zs` untuk spasi unicode.
   Kategori `Cf` mengikuti basis data Unicode Python runtime;
   FVS/blank eksplisit supaya kasus yang sudah diketahui tidak
   bergantung pada versi Unicode. Escape dilakukan **satu
   lintasan scanner linear** (bukan regex — regex lama kuadratik,
   8-10 detik pada baris kurung 32 ribu karakter; scanner selesai
   dalam milidetik dan diuji dengan vektor timing): penanda literal
   yang sudah ada di isi (`L1[|]`, `===[[=]]`, `[|]`, tingkat
   kurung berapa pun, termasuk varian berformat di antara tokennya)
   kurungnya ditambah satu tingkat dalam lintasan yang sama,
   sehingga escape injektif — `escape("===[[=]]")` dan
   `escape("===[[[=]]]")` berbeda — dan `unescape_line` membalik
   persis, termasuk untuk seluruh baris sumber modul ini sendiri
   (diuji di self-test, plus fuzz token ber-seed). Isi tidak
   dibuang — penandanya terlihat. Judge yang mengutip label dari
   isi berkas akan mengutip bentuk ter-escape, yang tidak cocok
   dengan label asli mana pun.
   **Spoof terbalik bidi + backspace dinetralkan:** mengenali
   bidi sebagai format di tengah pola tidak cukup, karena
   embedding/override U+202A..U+202E (LRE/RLE/PDF/LRO/RLO) dan
   isolate U+2066..U+2069 (LRI/RLI/FSI/PDI) bisa membalik urutan
   tampil satu run: isi logis RLO + `|100L` dirender `L001|` dan
   RLO + `9F ===` dirender `=== F9`, padahal urutan logisnya
   tidak cocok pola spoof mana pun. Kesembilan karakter itu
   karena itu **tidak pernah tampil mentah** di keluaran
   terindeks (isi maupun header path): sesudah lapisan kurung,
   tiap karakter mentah diganti token terlihat berbentuk
   backslash + `u` + kode hex-nya (mis. RLO menjadi token
   u202e berawalan backslash), dan token literal yang sudah ada
   di isi tingkat `u`-nya ditambah satu (token u202e literal
   menjadi uu202e, tingkat berapa pun) — jadi netralisasi
   injektif dan `unescape_line` membalik persis, termasuk
   konteks pengapit seperti backslash tepat sebelum RLO.
   Backslash yang tidak membentuk token persis tidak disentuh,
   jadi kode berisi escape biasa/path/regex tidak berubah.
   **Keputusan eksplisit backspace:** U+0008 dinetralkan dengan
   cara yang sama (token u0008), bukan diterima sebagai residu —
   di render terminal backspace menggerakkan kursor mundur,
   jadi isi yang diawali backspace beruntun bisa menimpa label
   `Lnnn|` asli atau tanda kurung escape. Nama berkas yang
   mengandung backspace tetap ditolak fail-closed sebagai
   karakter kontrol. (Marka bidi semula tidak dinetralkan
   dengan alasan tidak membalik run; keputusan itu dibalik
   pada pemisah paragraf di bawah.)
   **ESC/ANSI mentah dinetralkan menyeluruh:** menandai pola
   spoof sesudah sekuens ANSI tidak cukup, karena sekuensnya
   sendiri bisa menghapus/menimpa label *asli* di render
   terminal — CSI kursor mundur/naik (`ESC[6D`, `ESC[1A`)
   menimpa label atau baris sebelumnya, CSI hapus (`ESC[2K`,
   `ESC[K`, `ESC[2J`, `ESC[H`) menghapus label/header, SGR
   conceal (`ESC[8m`) menyembunyikan teks, OSC 8 menyamarkan
   teks sebagai tautan, OSC 0/2/52/777 mengubah
   judul/clipboard/notifikasi, dan string DCS/APC/PM/SOS
   menelan teks sesudahnya. C1 adalah bentuk satu karakter
   dari fungsi yang sama (CSI U+009B, OSC U+009D, DCS U+0090,
   APC U+009F, ST U+009C, NEL U+0085, RI U+008D, dst.), dan
   C0 lain menggerakkan kursor (CR/VT/FF) atau mengganti
   charset (SO/SI). Aturannya karena itu bukan daftar sekuens:
   **semua kontrol C0 kecuali tab, DEL U+007F, dan semua C1
   U+0080..U+009F** diganti token terlihat yang sama
   (mis. ESC menjadi token u001b, sehingga `ESC[6D` tampil
   sebagai teks `[6D` berawalan token, bukan perintah kursor),
   token literal yang sudah ada dibump tingkat `u`-nya, jadi
   injektif dan `unescape_line` membalik persis. **Tab
   U+0009 satu-satunya pengecualian:** ia hanya memajukan
   kursor, tidak bisa mundur/menghapus/menyembunyikan, dan
   mempertahankannya menjaga indentasi kode setia; token
   literal u0009 tidak dibump. Nama berkas ber-ESC/kontrol C0
   ditolak fail-closed; DEL/C1 di nama berkas menjadi token
   literal `ensure_ascii` lalu dibump seperti bidi. Laporan
   `verify` juga dicetak `ensure_ascii`, jadi pesan temuan
   ber-C1/ESC/bidi tidak tercetak mentah ke terminal/file
   laporan (JSON setara persis, `json.loads` memulihkan).
   **Pemisah paragraf + marka bidi dinetralkan:** U+2028
   (line separator) dan U+2029 (paragraph separator) memulai
   paragraf bidi *baru* di tengah satu baris fisik, dan arah
   paragraf baru itu ditentukan karakter strong pertama
   sesudahnya — bukan lagi label `Lnnn|` asli yang mengunci
   LTR. Jadi isi `x` + U+2028 + RLM + `palsu ` + RLM + `|L001`
   dirender sebagai baris visual baru `L001| palsu`, dan
   varian `F9 ===` menjadi header `=== F9 palsu`, padahal
   urutan logisnya tidak cocok pola spoof mana pun (kelas
   spoof terbalik yang sama, mediumnya paragraf baru).
   Menetralkan marka saja tidak cukup: kata strong-RTL biasa
   (Ibrani/Arab) sesudah pemisah memberi arah paragraf RTL
   yang sama tanpa marka apa pun. Karena itu **pemisahnya
   sendiri** yang diganti token terlihat yang sama
   (U+2028 menjadi token u2028, U+2029 menjadi u2029);
   pemisah baris visual lain sudah tertutup lebih dulu
   (VT/FF/CR/LF di C0, NEL U+0085 di C1), jadi keduanya sisa
   terakhir kelas pemisah paragraf/baris Unicode. Marka
   LRM U+200E / RLM U+200F / ALM U+061C ikut dinetralkan
   token yang sama sebagai lapis kedua — mereka karakter
   strong pertama yang menetapkan arah paragraf — dan
   karena mekanismenya sama, injektivitas + roundtrip
   persis terjaga: isi sah ber-pemisah/marka tampil sebagai
   token terlihat dan pulih persis via `unescape_line`;
   di header path token `ensure_ascii`-nya dibump tingkat
   `u`-nya dan path pulih via
   `json.loads(unescape_line(...))`. Teks strong-RTL itu
   sendiri **tidak** dinetralkan (isi sah Ibrani/Arab tetap
   tampil apa adanya): perlindungannya adalah paragraf
   terindeks selalu berjangkar LTR (label/header asli) dan
   tidak ada pemisah paragraf, override/isolate, atau marka
   mentah yang bisa membuka paragraf/arah baru — renderer
   yang mengabaikan jangkar itu atau memaksakan arah RTL
   global berada di luar model ini (lihat Batas lain).
   **Marka strong terakhir + anotasi interlinear
   dinetralkan:** U+070F SYRIAC ABBREVIATION MARK adalah
   karakter `Cf` strong AL — satu-satunya `Cf` strong R/AL
   selain RLM/ALM — dan semula lolos mentah, jadi sesudah
   pemisah paragraf ia tetap strong pertama yang menetapkan
   arah (isi `x` + U+2028 + U+070F + `palsu` + U+070F +
   `|L001` kehilangan pemisahnya jadi token, tetapi
   U+070F-nya mentah). Ia kini diganti token terlihat yang
   sama, sehingga **semua** `Cf` strong R/AL plus LRM tidak
   pernah mentah (diuji mekanis atas seluruh rentang
   Unicode runtime). `Cf` strong L lain (mis. U+110BD,
   U+13430..U+1343F) tetap mentah: arahnya L, sama dengan
   jangkar label/header, dan tidak bisa membuka arah RTL.
   Anotasi interlinear U+FFF9 (anchor) / U+FFFA (separator)
   / U+FFFB (terminator) juga diganti token yang sama:
   renderer yang menaatinya menyembunyikan teks anotasi di
   antara separator dan terminator, jadi `L001` + anchor +
   separator + `[` + terminator + `|` + anchor + separator
   + `]` + terminator tampil sebagai label `L001|` (kurung
   escape-nya tersembunyi di anotasi) walau urutan logisnya
   bukan pola spoof. Ketiganya `Cf`, jadi sudah dikenali
   format di tengah pola dan tak terlihat untuk span
   kosong; menetralkannya tidak merusak jalur sah — isi
   Syriac/anotasi yang sah tampil sebagai token terlihat
   dan pulih persis via `unescape_line`, di header path
   token `ensure_ascii`-nya dibump dan path pulih via
   `json.loads(unescape_line(...))`.
3. **Verify** (`locus_index.py verify`): findings JSON judge
   (`criterion_id`, `file_id`, `start_line`, `end_line`, `severity`,
   `span_sha256_prefix` opsional, `message`/`title` opsional)
   diperiksa terhadap manifest dan isi berkas di disk:
   - `criterion_id` harus dari enum: daftar `--criteria` dan/atau
     berkas rubrik (`--rubric`, bawaan `references/rubric_v1.2.yaml`).
     Bila `--rubric` dan `--criteria` diberikan bersamaan enumnya
     **gabungan (union)** — `--criteria` tidak mengganti enum rubrik
     diam-diam. String kosong eksplisit (`--criteria ""` /
     `--rubric ""`) adalah input rusak exit 2, bukan "tidak
     diberikan" yang jatuh ke rubrik bawaan — termasuk bila flag
     pasangannya sah; tanpa flag sama sekali tetap memakai
     rubrik bawaan.
   - **Anti-amplifikasi:** jumlah findings dibatasi
     `MAX_FINDINGS = 1000` (lebih = input rusak exit 2, tidak
     dipotong diam-diam), bentuk semua temuan divalidasi dulu,
     lalu temuan **dikelompokkan per locus sebelum hash/tokenize**:
     span yang sama di-hash/di-tokenize sekali untuk semua
     duplikat/variannya (token pesan di-cache per
     `(message, title)`; span tidak di-tokenize bila tak ada
     kriteria di kelompoknya yang punya kata kunci), dan token
     span dibuang sesudah kelompoknya selesai. Locus **berbeda**
     — termasuk span bergeser satu baris selebar batas
     (`1..10000`, `2..10001`, ...), yang tidak tertangkap dedup
     maupun cache — dibatasi **anggaran total per verify**:
     `MAX_TOTAL_SPAN_LINES = 50.000` baris dan
     `MAX_TOTAL_SPAN_CHARS = 4.000.000` karakter kanonis
     (**heuristik buatan sendiri, belum teruji/dikalibrasi
     pada data nyata** — dipilih dari orde-besar kerja
     tokenize/hash, bukan distribusi temuan sungguhan),
     dihitung per kelompok locus yang lolos cek keberadaan/
     batas/lebar (duplikat persis berbagi satu kelompok; span
     terlalu lebar/di luar batas/berkas bermasalah tidak
     mengonsumsi anggaran karena tidak dikerjakan; kelompok
     layak yang ternyata kosong/hash tak cocok/leksikal gagal
     tetap mengonsumsi karena kerjanya sudah dikeluarkan).
     Kelompok yang akan melampaui salah satu anggaran **tidak
     di-hash, tidak di-tokenize, tidak dipindai** sama sekali:
     `span_sha256` `null`, alasan hanya
     `anggaran_span_terlampaui`, `span_sha256_prefix` tidak
     diperiksa, dan temuannya turun fail-closed (BLOCKER ke
     triage, non-BLOCKER ke `INVALID_LOCUS`) — bukan VALID,
     bukan dibuang, dan bukan exit 2 untuk seluruh verify.
     Urutan konsumsi adalah urutan kemunculan pertama kelompok;
     kelompok yang ditolak tidak mengonsumsi anggaran, jadi
     locus kecil sesudahnya masih bisa memakai sisa anggaran.
     Hitung karakter memakai prefix-sum panjang baris per berkas
     (O(1) per kelompok), jadi penolakan berulang tidak
     mengembalikan amplifikasi lewat pemindaian hitung.
     Pemakaian dilaporkan sebagai `span_lines_used`/
     `span_chars_used` di summary. Konsekuensi sah yang dicatat:
     temuan sah yang datang sesudah anggaran habis — atau span
     tunggal > 4 juta karakter, mis. baris minified raksasa —
     ikut turun ke triage manusia (arah aman). Findings kecil
     berisi duplikat maupun span bergeser raksasa tidak lagi
     mengamplifikasi kerja verify.
   - Temuan duplikat didedup: kunci (kriteria, locus, severity
     ternormalisasi) yang sama adalah temuan yang sama, rumusan
     pesan yang berbeda tidak membuatnya jadi temuan baru dan tidak
     menggandakan hitungan blocker. Wakil yang dipertahankan adalah
     kemunculan `VALID` pertama bila ada, selain itu kemunculan
     pertama; jumlah yang dibuang dilaporkan sebagai
     `duplicates_removed` di summary. **Minor yang dicatat:** span
     yang bergeser (mis. `1..50` lalu `2..51`) berkunci beda, jadi
     tidak terdedup dan tetap dihitung sebagai temuan terpisah —
     dedup ini hanya menangkap locus persis sama (kerja span
     bergeser itu dibatasi anggaran total di atas).
   - `file_id` ada di manifest; berkas ada di disk dan hash-nya masih
     sama dengan saat index (berkas berubah = locus tidak terbukti).
   - `1 <= start_line <= end_line <= total_lines`; span tidak
     kosong — span yang hanya berisi whitespace (termasuk spasi
     unicode), format/zero-width/blank/DICP, atau kontrol tak
     terlihat adalah `span_kosong`, sama seperti baris kosong
     (locus ke baris tak terlihat tidak bisa VALID, termasuk
     bila kriteria tidak punya kata kunci).
   - Lebar span wajar: **maks 50 baris atau 10% berkas** (dibulatkan
     ke atas), mana yang lebih besar (**heuristik buatan
     sendiri, belum teruji/dikalibrasi pada data nyata** —
     belum ada pengukuran lebar locus temuan sah sungguhan
     yang membenarkan 50/10% persis). Span lebih lebar — mis.
     seluruh berkas `1..1000` — diturunkan dengan alasan
     `span_terlalu_lebar` (BLOCKER ke triage, non-BLOCKER ke
     `INVALID_LOCUS`): locus harus menunjuk tempat spesifik, dan di
     dalam span selebar berkas kata kunci kriteria hampir pasti ada
     di suatu tempat sehingga overlap leksikal tidak membuktikan
     apa-apa. Temuan sah atas fungsi/blok yang memang > batas akan
     ikut turun ke triage manusia — arah aman, bukan hilang. Span
     terlalu lebar **tidak di-hash, tidak di-tokenize, dan tidak
     dipindai kekosongannya** (lebarnya sendiri sudah memutuskan
     invalid): `span_sha256` di keluaran `null`, alasan hanya
     `span_terlalu_lebar`, dan `span_sha256_prefix` tidak
     diperiksa untuk span seperti itu.
   - `span_sha256_prefix` bila diberikan harus cocok dengan sha256
     span kanonis (baris digabung `\n` + `\n` penutup, UTF-8).
     `locus_index.py span-hash` menghitungnya. `span-hash`
     menolak manifest yang `total_lines`-nya tidak cocok dengan
     berkas nyata (walau sha256-nya benar) sebagai manifest
     tidak konsisten exit 2 — seluruhnya, termasuk span yang
     kebetulan di dalam berkas nyata — bukan meng-hash span
     kosong/terpotong diam-diam dengan exit 0; konsisten dengan
     verify yang menandai berkas seperti itu berubah sejak
     index. Manifest cocok berperilaku persis seperti
     sebelumnya (span di luar batas tetap exit 2).
   - Relevansi leksikal minimal (lihat batas di bawah).
4. **Nasib temuan berlocus invalid:** BLOCKER diturunkan menjadi
   `NEEDS_HUMAN_TRIAGE` — tidak dibuang (membuang blocker karangan
   diam-diam itu arah permisif: verdict bisa jadi VALID karena
   temuannya hilang) dan tidak tetap BLOCKER (locus-nya tidak
   terbukti). Manusia yang memutuskan. Non-BLOCKER ditandai
   `INVALID_LOCUS` dan tetap dicatat. Temuan valid tidak diubah sama
   sekali; BLOCKER valid tetap BLOCKER.
5. **Fail-closed:** input rusak — JSON tidak valid, kunci JSON
   duplikat, surrogate yatim, tipe salah (termasuk `true` sebagai
   nomor baris atau sebagai `version` manifest; `1.0` juga bukan
   version sah), criterion/severity di luar enum, path traversal
   (`..`, absolut di luar root, symlink keluar root, backslash),
   alias duplikat untuk berkas fisik yang sama (`./a.py` vs `a.py`,
   symlink, hardlink — di index maupun manifest), findings
   melebihi cap `MAX_FINDINGS`, berkas biner/non-UTF-8 — ditolak
   exit 2 dengan pesan satu baris, tanpa
   traceback dan tanpa keluaran hasil. Verify yang berhasil
   memproses: exit 0 semua valid, exit 1 ada triage/invalid.
6. **Keluaran tidak menimpa masukan maupun berkas arbitrer:** hanya path baru (direktori induk harus sudah ada, tidak dibuat diam-diam), berkas kosong, atau keluaran sejenis sebelumnya; symlink/non-reguler/executable/.git/path sistem ditolak. Bacaan masukan juga anti-hang: FIFO/device/socket ditolak sebelum dibuka dan ukuran dibatasi cap. Rincian lama: `--out`/`--manifest` index
   dan `--out` verify ditolak (exit 2) bila berkasnya sama dengan
   masukan mana pun — berkas sumber, manifest, findings, rubrik —
   termasuk lewat hardlink/symlink (perbandingan inode, bukan
   hanya path). Penulisan keluaran di-stage ke berkas sementara
   lalu di-replace satu per satu: kegagalan staging tidak mengubah
   keluaran mana pun dan isi satu berkas tidak pernah tertulis
   separuh. **Batas jujur:** pasangan berkasnya tidak transaksional
   — kegagalan/crash di antara dua replace bisa meninggalkan satu
   berkas baru dan pasangannya lama, dan tanpa fsync daya tahan
   terhadap mati listrik tidak dijamin.

## Batas pemeriksaan leksikal (jujur)

Relevansi leksikal di sini sangat minimal: span dianggap relevan bila
ada **satu** token kata (≥3 huruf, di luar stopword) yang tumpang
tindih antara span dan (kata kunci kriteria dari teks rubrik +
sinonim Inggris per awalan kriteria) atau antara span dan pesan
temuan. Bila kriteria tidak punya kata kunci, cukup span non-kosong.

Konsekuensinya:

- **Lolos palsu mudah.** Batas lebar span (50 baris/10% —
  heuristik belum teruji data nyata, lihat di atas) hanya
  memotong kasus ekstrem selebar berkas; span 100 baris dari berkas
  1000 baris yang memuat kata kunci di baris yang tidak berhubungan
  tetap lolos. Span yang memuat kata generik seperti
  `input`, `test`, atau `total` bisa lolos untuk kriteria yang
  sebenarnya tidak berhubungan. Judge yang menulis pesan berisi kata
  dari span yang dikutipnya juga selalu lolos jalur pesan. Pemeriksaan
  ini hanya menangkap locus yang *jelas-jelas* tidak berhubungan
  (span kosong, span acak tanpa satu pun kata terkait), bukan
  membuktikan temuan benar.
- **Gagal palsu mungkin.** Temuan sah atas kode berbahasa/istilah yang
  tidak tumpang tindih dengan teks rubrik Indonesia + sinonim yang
  dikurasi tangan akan diturunkan ke `NEEDS_HUMAN_TRIAGE`. Itu arah
  aman (manusia memeriksa, temuan tidak hilang), tapi menambah beban
  triage. Daftar sinonim di `SYNONYMS` adalah heuristik kasar buatan
  sendiri, bukan taksonomi teruji.
- Tokenisasi hanya memecah camelCase dan membuang angka/garis bawah;
  tidak ada stemming, tidak ada pemahaman semantik, tidak ada cek
  bahwa span *melanggar* kriteria — hanya bahwa span *menyebut* kata
  terkait.

Pemeriksaan yang benar-benar kuat di modul ini adalah yang mekanis
persis: keberadaan berkas, batas baris, hash berkas dan span, dan
anti-spoof label. Leksikal adalah saringan kasar tambahan, bukan
gerbang kebenaran.

## Batas lain

- Anti-spoof pola kurung hanya pola persis `===` + gap +
  `F<angka>` dan `L<angka>|` (dengan format Cf/FVS/blank/DICP
  boleh di antara tokennya), ditambah netralisasi menyeluruh
  bidi embedding/override/isolate + marka LRM/RLM/ALM +
  U+070F (semua `Cf` strong R/AL + LRM; `Cf` strong L lain
  tetap mentah, arahnya sama dengan jangkar) + anotasi
  interlinear U+FFF9..U+FFFB + pemisah paragraf
  U+2028/U+2029 + semua C0 kecuali tab +
  DEL + semua C1 di atas (spoof terbalik — termasuk lewat
  paragraf bidi baru sesudah U+2028/U+2029 yang arahnya
  ditetapkan marka/kata strong-RTL pertama — overwrite/hapus
  terminal, dan sekuens ANSI di tengah pola — `===` + ESC[0m
  + ` F9` kehilangan ESC-nya jadi token terlihat — tertutup
  di lapisan itu; tab dipertahankan karena hanya memajukan
  kursor). Teks strong-RTL (Ibrani/Arab) itu sendiri tidak
  dinetralkan: klaim tertutupnya bergantung pada paragraf
  terindeks yang berjangkar LTR oleh label/header asli dan
  tidak adanya pemisah paragraf/override/marka strong R/AL
  mentah;
  renderer yang mengabaikan jangkar itu atau memaksakan arah
  RTL global di luar model ini. Bentuk mirip lain tidak
  di-escape: `=== f1` huruf kecil, `F1` polos,
  homoglyph/fullwidth (`Ｌ001｜`). `file_id` tetap
  diverifikasi terhadap manifest, jadi bentuk lain tidak
  bisa mengarang berkas — hanya bisa menyesatkan bacaan
  judge.
- Hanya berkas teks UTF-8; biner dan encoding lain ditolak, bukan
  ditebak.
- Nomor baris mengacu pada pemecahan baris kanonis (CRLF/CR
  dinormalisasi ke LF). Berkas yang berubah sesudah index membuat
  semua locus-nya tidak terbukti — index ulang, jangan paksa.
- `span_sha256_prefix` opsional karena judge LLM tidak bisa
  menghitung hash; nilainya berguna bila findings dihasilkan/diperiksa
  harness, bukan sebagai syarat judge.
- Residu amplifikasi verify sesudah cap+cache+anggaran: kerja
  hash/tokenize/pindai span total dibatasi anggaran
  (50.000 baris / 4.000.000 karakter per verify — heuristik
  belum teruji data nyata, sama seperti batas lebar span
  50 baris/10%), berapa pun
  locus berbeda/bergeser yang diajukan. Yang tersisa sebanding
  ukuran masukan itu sendiri, bukan amplifikasi: memuat berkas
  manifest dari disk, prefix-sum panjang baris berkas yang
  dirujuk, dan tokenize pesan temuan (di-cache per
  `(message, title)`; pesan raksasa berarti findings JSON-nya
  sendiri raksasa).
- Belum terintegrasi ke `run_judge.py`/`parse_verdict.py`: modul ini
  berdiri sendiri (CLI + fungsi), penyambungan ke pipeline verdict
  adalah keputusan terpisah.
