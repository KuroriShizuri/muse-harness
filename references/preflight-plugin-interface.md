# Interface plugin preflight (ronde 6 Q6 — Opus 5.5, 29 Nov 2026) [REKOMENDASI]

Rancangan, belum diimplementasikan dan belum diuji.

## Kontrak

```python
@dataclass(frozen=True)
class ObservasiPreflight:
    kriteria_id: str
    status: Literal["sesuai", "menyimpang", "tidak_terbukti"]
    locus: str                       # "data/vocab/n3.tsv:L118" atau "EV-xx"
    bukti: str                       # potongan mentah, <= 600 karakter
    deskripsi: str                   # netral, tanpa kata penilaian
    tindakan: Literal["blokir", "kirim_ke_judge", "catat"]

class Plugin(Protocol):
    nama: str
    versi: str
    kriteria_ids: list[str]          # hanya boleh menulis observasi untuk kriteria ini
    requires: list[str]              # nama plugin lain yang harus selesai dulu
    kritis: bool                     # gagal -> verdict tidak boleh VALID
    timeout_s: int

    def check(self, paket: PaketView) -> list[ObservasiPreflight]: ...
```

`PaketView` bersifat read-only: CHG, EV, diff, dan akses baca ke workspace
pada commit paket lewat `paket.read(path)`, `paket.glob(pattern)`,
`paket.diff_paths()`. Tidak ada akses jaringan maupun LLM.

## Aturan

- **Deterministik.** Input yang sama harus menghasilkan output yang sama.
  Harness bisa memverifikasinya dengan menjalankan plugin dua kali pada CI.
- `tindakan: "blokir"` hanya diizinkan untuk kriteria kelas kritis yang bisa
  diputuskan secara mekanis (mis. entri duplikat dengan level berbeda tanpa
  flag contested). Observasi blokir yang menunjuk kriteria non-kritis
  diturunkan harness menjadi `kirim_ke_judge`.
- Observasi `kirim_ke_judge` dimasukkan ke paket sebagai entri
  `EV-PRE-<plugin>-NN` dan baris di bagian HASIL_PREFLIGHT (lihat Q9).
- Plugin tidak boleh menulis observasi untuk kriteria di luar `kriteria_ids`.
  Observasi seperti itu dibuang dan dicatat sebagai pelanggaran kontrak.

## Registrasi dan urutan eksekusi

Plugin didaftarkan lewat `preflight_plugins` di profile.yaml dengan format
`path:Kelas`. Harness memuat semua plugin, lalu menghitung
`preflight_hash = sha256(hash isi semua berkas plugin + versi)`.
Preflight generik selalu dijalankan lebih dulu (aritmetika tes, hash,
total/skip, peta perubahan→tes, pemindaian injection). Plugin diurutkan
secara topologis berdasarkan `requires`; yang setara diurutkan berdasarkan
nama. Siklus dependensi adalah error konfigurasi — harness menolak berjalan.

## Kegagalan plugin

Yang termasuk kegagalan: exception, timeout, output tidak valid, atau
pelanggaran kontrak.

| Plugin | Akibat |
|---|---|
| kritis: true | Verdict paling baik UNCLEAR (exit 2), alasan "plugin X gagal". |
| kritis: false | Harness membuat observasi tidak_terbukti untuk setiap kriteria_ids plugin itu, lalu meneruskannya ke judge. |

Dalam kedua kasus, kegagalan dicatat di runs.jsonl, termasuk traceback yang
dipotong. Plugin tidak pernah dilewati diam-diam.

## Contoh plugin JLPT: JlptReadingAndDupes

Asumsi: kolom TSV `id, surface, reading, level, contested, sources`;
berkas `data/vocab/n{1..5}.tsv`. `kriteria_ids = ["K-DATA-01", "K-DATA-02",
"K-DATA-03"]`, `requires = []`, `kritis = True`, `timeout_s = 60`.

Yang dicek (struktural saja):

- **K-DATA-03:** surface/reading harus dalam bentuk NFC (normalisasi
  Unicode).
- **K-DATA-01:** reading hanya hiragana (dan ー); okurigana di akhir surface
  harus menjadi akhiran reading; jumlah mora minimal sama dengan jumlah kanji.
- **K-DATA-02:** entri sama (surface, reading) di level berbeda → "sesuai"
  bila SEMUA kemunculan ber-flag contested dengan sources, "menyimpang" bila
  tidak; tindakan "blokir" bila menyimpang, "catat" bila sesuai.

**Batas yang perlu disadari:** pemeriksaan bacaan di atas hanya struktural
(jenis karakter, okurigana, panjang). Plugin ini TIDAK bisa membuktikan bahwa
学校 dibaca がっこう. Pemeriksaan semacam itu butuh kamus bacaan kanji, dan
bahkan dengan kamus pun rendaku dan jukujikun (mis. 今日 dibaca きょう)
membuat hasilnya tidak bisa dipastikan. Bila kamus ditambah, hasilnya
sebaiknya `kirim_ke_judge`, jangan `blokir`.
