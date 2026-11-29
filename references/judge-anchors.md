# Contoh Jangkar Severity — dari training ronde 4, sesi harness (Opus 5.5)

## Ciri jangkar yang baik

Sebuah contoh menjadi jangkar, bukan sekadar opini, kalau ia memuat:

- ID kriteria yang dilanggar, atau keterangan bahwa tidak ada kriteria
  yang dilanggar.
- Bukti dalam bentuk yang sama dengan paket asli (diff, output tes,
  kutipan dokumen).
- Skenario konsekuensi yang bisa diperiksa: input apa, hasilnya apa,
  siapa yang terkena.
- Batas: kondisi yang akan menaikkan atau menurunkan tingkatnya. Bagian
  ini paling sering dilupakan, padahal di sinilah judge belajar letak
  garisnya.

Aturan tambahan:

- Tulis jangkar dengan bahasa netral, tanpa kata seperti "jelas fatal".
- Gunakan format yang sama dengan output.
- Ambil area yang berbeda untuk tiap tingkat agar judge tidak menyamakan
  area dengan severity.
- Jangan ambil dari set kalibrasi.

## PEMBLOKIR

CONTOH JANGKAR: PEMBLOKIR
Bukti (EV-A1, diff config/loader.py):
-    with open(path) as f:
-        return yaml.safe_load(f)
+    try:
+        with open(path) as f:
+            return yaml.safe_load(f)
+    except FileNotFoundError:
+        return {}
Kriteria: K-ERR-01 (kelas kritis): kegagalan memuat input wajib harus
menghasilkan error eksplisit.
Skenario: jika path config salah ketik, loader mengembalikan {} dan
sistem berjalan dengan nilai default (misalnya ambang 0.0), sehingga
semua item lolos penyaringan tanpa peringatan.
Severity: PEMBLOKIR.
Batas: jika loader melempar error atau mencatat peringatan lalu berhenti,
ini bukan temuan. Mendokumentasikan perilaku ini di README tidak
menurunkan severity, karena kegagalannya tetap diam-diam.

Alasannya tepat sebagai jangkar: konsekuensinya bisa ditelusuri dari diff
ke hasil yang salah tanpa interpretasi. Contoh ini juga mengajarkan dua
aturan yang sering salah diterapkan, yaitu bahwa kegagalan diam-diam
selalu kesalahan, dan bahwa dokumentasi tidak bisa menyelamatkannya.

## DOKUMEN

CONTOH JANGKAR: DOKUMEN
Bukti (EV-B1, README.md): "--limit N  jumlah hasil maksimum (default 100)"
Bukti (EV-B2, diff cli.py): parser.add_argument("--limit", default=50)
Kriteria: K-DOC-01: README menyebut opsi dan default yang sama dengan kode.
Skenario: pengguna yang tidak memberi --limit mendapat 50 hasil, bukan
100. Jumlah hasil tercetak di output, jadi selisihnya terlihat. Tidak ada
data yang salah atau hilang.
Severity: DOKUMEN.
Alasan bukan PEMBLOKIR: hasilnya benar dan perbedaannya terlihat oleh
pengguna.
Batas: jika README menulis "--dry-run tidak menulis apa pun" padahal kode
menulis ke berkas, severity-nya PEMBLOKIR, karena pengguna akan
mengandalkan dokumen itu untuk keselamatan data.

Alasannya tepat sebagai jangkar: contoh ini menunjukkan bahwa perilaku
yang tidak sesuai dokumen tidak otomatis menjadi pemblokir. Penentunya
adalah apakah selisih itu terlihat dan apakah ada kerugian. Kontras
--dry-run menunjukkan aturan eskalasi dengan situasi yang bentuknya sama.

## MINOR

CONTOH JANGKAR: MINOR
Bukti (EV-C1, diff utils/text.py): fungsi baru bernama proc_str(s),
sedangkan fungsi lain di modul yang sama memakai pola normalize_*.
Kriteria: K-STYLE-02: nama fungsi mengikuti konvensi modul.
Skenario: tidak ada perubahan perilaku atau output. Pembaca kode perlu
membuka fungsi untuk tahu kegunaannya.
Severity: MINOR.
Alasan bukan DOKUMEN: tidak ada dokumentasi pengguna yang salah, dan
fungsi ini bukan API publik.
Batas: jika proc_str diekspor sebagai API publik dan disebut di dokumen
dengan nama lain, severity-nya DOKUMEN.

Alasannya tepat sebagai jangkar: ada kriteria yang benar-benar dilanggar,
sehingga ini temuan dan bukan selera, tetapi konsekuensinya hanya menimpa
pembaca kode. Batasnya menunjukkan kapan masalah gaya mulai menyentuh
pengguna.

## BUKAN TEMUAN

CONTOH JANGKAR: BUKAN TEMUAN
Bukti (EV-D1, diff report.py): hasil dikumpulkan dengan for-loop dan
list.append, bukan list comprehension. Tes report lolos (EV-D2).
Kriteria: tidak ada kriteria di rubrik yang mengatur bentuk iterasi.
Skenario: tidak ada. Output identik, dan tidak ada syarat kinerja untuk
modul ini.
Severity: bukan temuan. Catat sebagai observasi "sesuai" jika perlu.
Batas: jika rubrik memuat kriteria kinerja untuk modul ini dan EV
menunjukkan pelanggaran, ini menjadi temuan pada kriteria tersebut.

Alasannya tepat sebagai jangkar: contoh ini melatih judge menahan diri
pada hal yang tidak ia sukai tetapi tidak dilarang. Kalibrasi terhadap
sikap terlalu keras paling banyak bergantung pada contoh jenis ini, dan
contoh ini paling sering tidak disertakan.
