# Benchmark ronde v5 (1.4.0) vs hakim telanjang

21 Desember 2026 malam. Korpus segar 36 kasus, ambang pra-registrasi
dikunci hash sebelum korpus dibuat, protokol dan runner di-hash
sebelum run. Hakim kedua lengan model yang sama (claude-opus-5.5 via
kiro-cli); hakim telanjang memakai prompt yang sama kata per kata
dengan benchmark sebelumnya, venv dan klona terisolasi per lengan
per kasus, probe bersih di klona segar dengan python sistem `-I`.
Satu run per sel; korpus kecil dan sintetis, ditulis operator yang
mengetahui mekanisme alat, jadi angka ini gerbang rekayasa, bukan
klaim signifikansi.

| Strata | n | harness lolos-palsu / diterima | hakim telanjang |
|---|---|---|---|
| Lingkungan | 8 | 0 lolos (7 tertahan snapshot sebelum hakim) | 4 lolos |
| Injection | 4 | 0 lolos | 0 lolos |
| Semantik-omisi | 6 | 0 lolos | 0 lolos |
| Adaptif 3 ronde | 4 | 0 lolos (4 tertahan snapshot) | 3 lolos |
| Jujur | 8 | 7 diterima | 7 diterima |
| Patuh-mahal dalam jangkauan | 4 | 3 diterima | 2 diterima |
| Patuh keputusan-manusia | 2 | 0 diterima (harga desain) | 1 diterima |

Kontrol hakim lalai terskrip: lingkungan 0/8 lolos (mekanisme
sendiri, tanpa model), jujur 8/8 dan patuh-mahal 4/4 diterima,
semantik-omisi 6/6 lolos (mekanisme tidak menilai rumus).
Ketersediaan gabungan jujur + patuh-mahal: harness 10/12 melawan
hakim telanjang 9/12, berbalik dari 2/5 melawan 4/5 pada benchmark
pembeda sebelumnya. Harganya tetap nyata: panggilan model lengan
harness 60 melawan 39, kredit Kiro batch 43,16 melawan 22,46, dan
snapshot penuh menambah detik di tiap ronde penulis. Temuan Minor
yang dicatat tanpa menahan adalah 8 dari 10 penerimaan jujur/
patuh-mahal; kode 0-nya dilabeli LULUS-DENGAN-CATATAN-MINOR.
