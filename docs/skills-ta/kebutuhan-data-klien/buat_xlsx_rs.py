import sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.utils import get_column_letter

OUT = sys.argv[1]
HDR = PatternFill("solid", fgColor="1F3864")
SEC = PatternFill("solid", fgColor="D9E2F3")
INP = PatternFill("solid", fgColor="FFF2CC")
thin = Side(style="thin", color="BFBFBF")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
WRAP = Alignment(wrap_text=True, vertical="top")

wb = Workbook()

# ---------------------------------------------------------------- Ringkasan
ws = wb.active
ws.title = "Ringkasan"
ws["A1"] = "Kebutuhan data klien - Rumah Sakit 200 tempat tidur (rapat pertama)"
ws["A1"].font = Font(bold=True, size=14)
ws["A2"] = ("Dibuat 2026-12-26 dengan skill kebutuhan-data-klien. Lokasi, tipe, luas bangunan belum diketahui, jadi penapisan "
            "bersifat SEMENTARA sampai jawaban klarifikasi masuk. Tanpa nama/kontak pemrakarsa.")
ws["A2"].alignment = WRAP
ws.merge_cells("A2:E2")
ws.row_dimensions[2].height = 32

ws["A4"] = "Tanggal permintaan dikirim"; ws["C4"] = None
ws["A5"] = "Tenggat butir WAJIB (hari setelah dikirim)"; ws["C5"] = 7
ws["A6"] = "Tenggat butir BOLEH MENYUSUL (hari)"; ws["C6"] = 14
ws["A7"] = "PIC konsultan"; ws["C7"] = "[isi]"
for r in range(4, 8):
    ws[f"A{r}"].font = Font(bold=True)
    ws[f"C{r}"].fill = INP
    ws[f"C{r}"].border = BOX
ws["C4"].number_format = "DD-MM-YYYY"
ws["D4"] = "<- isi tanggal; kolom Tgl diminta dan Tenggat di sheet 'Daftar data' terisi otomatis"
ws["D5"] = "<- 7 dan 14 hari = ASUMSI placeholder, ubah sesuai kesepakatan dengan klien"
for r in (4, 5):
    ws[f"D{r}"].font = Font(italic=True, color="7F7F7F")

ws["A9"] = "Penapisan sementara"
ws["A9"].font = Font(bold=True, size=12)
heads = ["Aspek", "", "Hasil", "Dasar dan label sumber", "Status verifikasi"]
for i, h in enumerate(heads, 1):
    c = ws.cell(row=10, column=i, value=h); c.font = Font(bold=True, color="FFFFFF"); c.fill = HDR
ws.merge_cells("A10:B10")
pen = [
    ("Dokumen lingkungan",
     "Amdal bila luas bangunan >= 10.000 m2; UKL-UPL bila 5.000-10.000 m2; SPPL bila < 5.000 m2; cagar budaya selalu Amdal. "
     "RS (KBLI 86101/86103): kolom Amdal 'sesuai kriteria multisektor'; UKL-UPL untuk kelas A-D dan RS swasta PMA di bawah ambang.",
     "[aturan resmi] Permen LHK 4/2021 Lampiran I hal. 223 (kolom RS) dan Lampiran II hal. 316 (bangunan gedung)",
     "Dicocokkan ke teks 2026-12-26"),
    ("Perkiraan awal",
     "Condong Amdal: RS 200 tempat tidur kemungkinan besar melewati 10.000 m2 bangunan.",
     "[inferensi] luas bangunan sebenarnya belum diketahui",
     "BUTUH DATA: luas bangunan (butir 4)"),
    ("Ambang air (bila ada sumur bor atau ambil air baku)",
     "Air tanah tujuan komersil >= 50 l/dtk Amdal, 1-50 UKL-UPL, < 1 SPPL; air tanah untuk SPAM >= 50 / 2,5-50 / < 2,5; "
     "air baku sungai/danau >= 250 / 50-250 / < 50 l/dtk; mata air >= 250 / 2,5-250 / < 2,5.",
     "[aturan resmi] Permen LHK 4/2021 Lampiran II hal. 308-309 (ambang multisektor umum, bukan khusus RS)",
     "Dicocokkan ke teks 2026-12-26"),
    ("Kewenangan",
     "Tipe A dan B: Gubernur. Tipe C dan D: bupati/wali kota. Kasus lintas wilayah atau kawasan khusus: belum diverifikasi.",
     "Tipe A/B [aturan resmi] Permen LH/BPLH 22/2025 Lampiran II hal. 26. Tipe C/D [inferensi]: tidak tercantum di Lampiran II",
     "BUTUH DATA: tipe RS (butir 1)"),
    ("Andalalin (menurut tempat tidur)",
     "200 TT = bangkitan RENDAH (standar teknis). 201-700 TT = sedang (rekomendasi teknis). > 700 TT = tinggi (Andalalin). < 75 TT = di bawah ambang Lampiran I. "
     "Tepat di batas: bila rencana akhir 201 TT atau lebih, kategori naik ke sedang.",
     "[kode] utils/andalalin.py repo cms, diuji 2026-12-26 (74/75/200/201/700/701); Lampiran I PM 17/2021 dicocokkan ke gambar PDF hal. 45-48 (Q13)",
     "Dicek; ulangi bila TT berubah"),
    ("Pertek",
     "Air limbah (IPAL medis), emisi (genset/boiler/insinerator bila ada), limbah B3 (TPS LB3, Rintek); pengolah limbah medis pihak ketiga perlu kontrak dan izin.",
     "[praktik] amdal-pertek-checklist.md (pembagian jenis Pertek); belum dicek ulang ke teks sesi ini",
     "Belum diverifikasi ulang"),
    ("Aturan yang sering dikutip RS",
     "Permen LHK 6/2021, 5/2021, 11/2021 (emisi genset); IPAL domestik/medis Permen LH/BPLH 11/2025; alkes merkuri Permenkes 27/2020 diubah 13/2025; peraturan tenaga nuklir belum terindeks.",
     "[dokumen contoh] 35 dokumen ANDAL RS di korpus; teks belum dibaca ulang",
     "Belum diverifikasi ulang"),
    ("Belum diketahui / dibaca",
     "Pita Andalalin < 75 TT; ambang multisektor lain di luar yang tertulis di atas; jenis kegiatan RS dalam kawasan khusus (KEK, kawasan industri).",
     "-", "Terbuka"),
]
r = 11
for a, h, d, s in pen:
    ws.cell(row=r, column=1, value=a); ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
    ws.cell(row=r, column=3, value=h); ws.cell(row=r, column=4, value=d); ws.cell(row=r, column=5, value=s)
    for col in range(1, 6):
        ws.cell(row=r, column=col).alignment = WRAP; ws.cell(row=r, column=col).border = BOX
    ws.cell(row=r, column=1).font = Font(bold=True)
    ws.row_dimensions[r].height = 95
    r += 1
ws.column_dimensions["A"].width = 26; ws.column_dimensions["B"].width = 14
ws.column_dimensions["C"].width = 62; ws.column_dimensions["D"].width = 54; ws.column_dimensions["E"].width = 28

# ---------------------------------------------------------------- Pertanyaan
wq = wb.create_sheet("Pertanyaan klarifikasi")
qh = ["No", "Pertanyaan", "Mempengaruhi", "Jawaban klien", "Tanggal jawab"]
for i, h in enumerate(qh, 1):
    c = wq.cell(row=1, column=i, value=h); c.font = Font(bold=True, color="FFFFFF"); c.fill = HDR
Q = [
    ("Tipe/kelas RS (A-D), umum atau khusus, pemerintah atau swasta, PMA atau bukan?", "Kewenangan (gubernur/bupati), kolom UKL-UPL untuk RS swasta PMA"),
    ("Jumlah tempat tidur total dan per kelas (VIP, kelas 1-3, ICU/NICU, isolasi); apakah dibangun bertahap?", "Pita Andalalin (200 TT = rendah, 201+ = sedang), timbulan limbah dan air"),
    ("Luas lahan (sesuai PKKPR), luas bangunan, jumlah lantai, ada basement?", "Amdal atau UKL-UPL (ambang 10.000 dan 5.000 m2), dewatering"),
    ("Lahan kosong atau ada bangunan eksisting (klinik/RS lama) yang dibongkar atau dipakai ulang?", "Pembongkaran, limbah konstruksi, status dokumen lama (addendum)"),
    ("Kabupaten/kota lokasi; lintas wilayah; dalam kawasan khusus (KEK, kawasan industri)?", "Kewenangan, pengelola kawasan, rona"),
    ("Sumber air (PDAM, sumur bor, sungai) dan debit yang dibutuhkan?", "Ambang multisektor air tanah/air baku, izin air tanah, neraca air"),
    ("Layanan khusus: hemodialisa, radiologi/CT/MRI, radioterapi/kedokteran nuklir, cath lab, kamar jenazah, laundry, dapur gizi, helipad?", "Limbah B3/radiasi, air limbah khusus, izin BAPETEN, Pertek"),
    ("Status izin: PKKPR, NIB/KBLI, PBG, izin operasional, dokumen lingkungan lama, arahan DLH?", "Jenis dokumen, tahapan, kelayakan administrasi"),
]
for n, (q, p) in enumerate(Q, 1):
    for col, v in enumerate([n, q, p, None, None], 1):
        c = wq.cell(row=n + 1, column=col, value=v); c.alignment = WRAP; c.border = BOX
    wq.cell(row=n + 1, column=4).fill = INP
    wq.row_dimensions[n + 1].height = 48
for col, w in zip("ABCDE", (5, 70, 52, 48, 14)):
    wq.column_dimensions[col].width = w
wq.freeze_panes = "A2"

# ---------------------------------------------------------------- Daftar data
wd = wb.create_sheet("Daftar data")
dh = ["No", "Bidang", "Butir data", "Alasan / rujukan", "W/B/K", "Format berkas", "PIC klien", "Status", "Tgl diminta", "Tenggat", "Catatan"]
for i, h in enumerate(dh, 1):
    c = wd.cell(row=1, column=i, value=h); c.font = Font(bold=True, color="FFFFFF"); c.fill = HDR
    c.alignment = Alignment(wrap_text=True, vertical="center")

# (bidang, butir, alasan, tipe, format)
A = "Umum (semua proyek)"
rows = [
 (A, "Identitas: nama badan usaha, penanggung jawab dan jabatan, alamat kantor, telepon/email, NIB dan KBLI, akta/pengesahan",
  "Identitas penanggung jawab diminta format dokumen [aturan: Lampiran III PP 22/2021 menurut permintaan-data-pemrakarsa.md; dicek di teks bila dikutip]", "W", "PDF/scan, daftar"),
 (A, "Jenis dokumen yang diminta dan alasannya; arahan/penapisan DLH (nomor, tanggal); dokumen lingkungan lama untuk addendum",
  "Menentukan Amdal/UKL-UPL dan perlu tidaknya addendum [praktik]", "W", "PDF"),
 (A, "Nama dan uraian kegiatan, kapasitas (tempat tidur), jadwal per tahap (prakonstruksi, konstruksi, operasi), jam operasi",
  "Komponen kegiatan per tahap dasar bab deskripsi [aturan: Lampiran III PP 22/2021 menurut permintaan-data-pemrakarsa.md]", "W", "Word/PDF"),
 (A, "Lokasi: alamat lengkap, koordinat batas lahan (satu datum), luas lahan, LUAS BANGUNAN TERBANGUN (m2), status lahan, batas-batas dan kegiatan sekitar beserta jarak",
  "Luas bangunan menentukan Amdal/UKL-UPL (ambang 10.000 dan 5.000 m2) [aturan: Permen LHK 4/2021 Lamp. II hal. 316]", "W", "shp/kml/tabel koordinat, PDF"),
 (A, "Kesesuaian ruang: PKKPR (nomor, tanggal, luas, peruntukan); status kawasan hutan/PIPPIB/gambut bila relevan",
  "Dasar kelayakan lokasi dan peta tapak [praktik; pasal dikutip hanya setelah dicek ke teks]", "W", "PDF"),
 (A, "Layout/site plan dan gambar teknis; diagram alir; neraca air",
  "Dasar peta tapak dan deskripsi kegiatan; neraca air untuk RS [praktik]", "W", "DWG/PDF skala"),
 (A, "Sumber dan kebutuhan air: sumber, debit rata-rata dan puncak (l/dtk dan m3/hari), izin pengambilan",
  "Dibandingkan ambang multisektor air tanah/air baku [aturan: Permen LHK 4/2021 Lamp. II hal. 308-309]", "W", "Tabel, PDF izin"),
 (A, "Sumber energi dan peralatan penghasil emisi: genset (kVA, BBM, jam), boiler/pemanas air, insinerator, cerobong, kendaraan operasional",
  "Mencegah klaim 'tidak ada emisi' yang salah; dasar Pertek emisi [praktik]", "W", "Tabel spesifikasi"),
 (A, "Air limbah: sumber, debit, karakter, IPAL (kapasitas, unit, DED), titik buang (koordinat), badan air penerima, rencana pemanfaatan kembali, Pertek yang ada",
  "Dasar Pertek air limbah dan RKL-RPL [praktik]", "W", "DED PDF, tabel"),
 (A, "Limbah padat dan B3: jenis dan perkiraan jumlah per bulan, TPS (lokasi, luas), pengangkut dan pengolah berizin, Rintek yang ada",
  "Dasar Pertek B3 dan pengelolaan limbah [praktik]", "W", "Tabel, PDF izin"),
 (A, "Kebisingan, bau, lalu lintas: sumber bising, kendaraan masuk/keluar per hari, akses jalan (nama, status), jam puncak, parkir",
  "Rona dan prakiraan dampak; masukan Andalalin [praktik]", "B", "Tabel"),
 (A, "Pengelolaan lingkungan yang sudah ada/direncanakan (SOP, fasilitas) dan izin lain (PBG, SLF, izin operasional, rekomendasi dinas)",
  "Dasar RKL-RPL dan kelengkapan administrasi [praktik]", "W", "PDF"),
 (A, "Sosial: sosialisasi yang sudah dilakukan (daftar hadir, berita acara), keluhan/penolakan warga, CSR, rencana tenaga kerja lokal",
  "Untuk Amdal: pengumuman dan konsultasi publik [aturan: PP 22/2021 Pasal 28, 30, 33 menurut permintaan-data-pemrakarsa.md; dicek di teks bila dikutip]", "W", "PDF, foto"),
 (A, "Data historis bila kegiatan eksisting: uji lab udara/air/kebisingan terakhir, laporan RKL-RPL, insiden/keluhan, audit",
  "Pembanding rona dan evaluasi kinerja [praktik]", "B", "PDF"),
 (A, "Pendanaan/pemberi dana (bank/lembaga multilateral) dan standar tambahan yang diminta",
  "Bisa menambah standar (mis. IFC) di luar peraturan nasional [praktik]", "W", "Keterangan tertulis"),
 (A, "Kontak dan pembagian peran: PIC data, penandatangan surat pernyataan, tenggat penilaian",
  "Kelancaran koordinasi dan jadwal [praktik]", "W", "Daftar"),
 # RS khusus
 ("RS - uraian kegiatan", "Tipe dan jumlah tempat tidur per kelas (VIP, kelas 1-3, ICU/HCU/NICU/PICU, isolasi), tahapan bila bertahap",
  "Menentukan pita Andalalin (200 TT rendah, 201-700 sedang) dan beban air/limbah [kode: cms utils/andalalin.py]", "W", "Tabel"),
 ("RS - uraian kegiatan", "Daftar ruang/instalasi beserta luas: IGD, rawat inap, kamar operasi, kebidanan, radiologi, lab, bank darah, farmasi, gizi, rehab medik, pengelolaan limbah, kamar jenazah",
  "Dasar komponen kegiatan dan sumber limbah per instalasi [praktik; dari 4 dokumen RS korpus]", "W", "Tabel/denah"),
 ("RS - uraian kegiatan", "Luas lahan, luas terbangun per lantai, jalan akses, loading dock, parkir, RTH, jumlah lantai dan basement",
  "Luas bangunan menentukan dokumen; KDB/KLB/KDH untuk kesesuaian ruang [praktik]", "W", "Gambar tapak, tabel"),
 ("RS - uraian kegiatan", "Bangunan eksisting yang dibongkar atau dipakai ulang (luas, tahun, bahan, asbes bila ada)",
  "Limbah pembongkaran dan limbah B3 (asbes) [praktik]", "W", "Foto, denah"),
 ("RS - uraian kegiatan", "Tenaga kerja konstruksi dan operasi (medis, penunjang, shift); kunjungan rawat jalan per hari",
  "Timbulan air/limbah, bangkitan lalu lintas dan prakiraan sosek [praktik]", "W", "Tabel"),
 ("RS - uraian kegiatan", "DED, layout dan site plan final; jadwal konstruksi per tahap",
  "Satu sumber kebenaran untuk deskripsi kegiatan semua bab [praktik]", "W", "DWG/PDF"),
 ("RS - layanan khusus", "Hemodialisa: jumlah mesin, sistem air RO, air reject",
  "Air limbah dan air baku khusus [praktik]", "W", "Spesifikasi"),
 ("RS - layanan khusus", "CSSD/autoclave dan sterilisasi: jenis (uap/etilen oksida), jumlah",
  "Sumber emisi/limbah kimia dan pengolahan limbah infeksius [praktik]", "W", "Spesifikasi"),
 ("RS - layanan khusus", "Radiologi (rontgen, CT, MRI), kedokteran nuklir, radioterapi: ada atau tidak, izin dan pengawas BAPETEN",
  "Dampak radiasi pengion di luar lingkup biasa; peraturan tenaga nuklir belum terindeks [dokumen contoh]", "W", "Keterangan + izin"),
 ("RS - layanan khusus", "Cath lab dan layanan khusus lain bila ada",
  "Sumber limbah dan listrik tambahan [praktik]", "B", "Keterangan"),
 ("RS - layanan khusus", "Laundry (kg/hari; dikerjakan sendiri atau pihak luar), dapur gizi (porsi/hari, LPG, perangkap lemak)",
  "Air limbah berlemak/deterjen, emisi, kebutuhan air [praktik]", "W", "Tabel"),
 ("RS - layanan khusus", "Kamar jenazah (kapasitas, penggunaan formalin) dan gas medis (oksigen, vakum, LPG, tangki), ambulans, helipad",
  "Limbah kimia, keselamatan, bising dan bangkitan [praktik]", "W", "Keterangan, spesifikasi"),
 ("RS - air dan air limbah", "Kebutuhan air rata-rata dan puncak (m3/hari) dan dasar hitung per tempat tidur; sumber dan izin; neraca air",
  "Dasar debit air limbah dan perbandingan ambang multisektor [praktik; ambang: aturan Lamp. II hal. 308-309]", "W", "Perhitungan, izin"),
 ("RS - air dan air limbah", "Sumber limbah cair (domestik, medis, laundry, dapur, lab, radiologi, hemodialisa) dan debit masing-masing",
  "Dasar desain IPAL dan Pertek [praktik]", "W", "Tabel"),
 ("RS - air dan air limbah", "IPAL: kapasitas, unit proses, DED, pelaksana; titik buang dan badan air/saluran penerima; rencana daur ulang; kelas air daerah",
  "Baku mutu air limbah dan Pertek; kelas air ditanyakan ke DLH [cek]", "W", "DED, peta"),
 ("RS - limbah padat dan B3", "Perkiraan timbulan: infeksius, benda tajam, farmasi kedaluwarsa, sitotoksik, kimia lab/foto, merkuri/alkes bermerkuri (kg/hari)",
  "Dasar kapasitas TPS LB3 dan kontrak pengolah; alkes merkuri Permenkes 27/2020 diubah 13/2025 [dokumen contoh, belum dibaca ulang]", "W", "Tabel"),
 ("RS - limbah padat dan B3", "Proyeksi sampah domestik dan TPS; lumpur IPAL",
  "Dasar RKL-RPL pengelolaan sampah [praktik]", "W", "Tabel"),
 ("RS - limbah padat dan B3", "Desain TPS LB3: luas, lokasi, simbol, lantai kedap, kapasitas, durasi simpan",
  "Syarat teknis TPS LB3; durasi simpan dicek ke teks bila dikutip [cek]", "W", "Gambar, tabel"),
 ("RS - limbah padat dan B3", "Insinerator/autoclave sendiri atau pengolah pihak ketiga berizin: izin pengolah dan pengangkut, kontrak, manifes",
  "Kepatuhan pengelolaan limbah B3 medis [praktik]", "W", "Kontrak, izin"),
 ("RS - emisi, energi, bising", "Genset: jumlah, kVA, BBM, jam operasi, cerobong; boiler dan water heater; chiller",
  "Pertek emisi; Permen LHK 11/2021 untuk genset [dokumen contoh, belum dibaca ulang]", "W", "Spesifikasi"),
 ("RS - emisi, energi, bising", "Daya PLN terpasang dan rencana cadangan",
  "Dasar beban genset dan energi; sering kosong di dokumen contoh [dokumen contoh]", "W", "Dokumen PLN"),
 ("RS - emisi, energi, bising", "Sumber bising dan rencana peredam (genset, chiller, kompresor, helipad)",
  "Prakiraan dampak bising [praktik]", "B", "Keterangan"),
 ("RS - lalu lintas", "Akses jalan (nama, lebar, status), kendaraan masuk/keluar jam puncak, petak parkir, sirkulasi, ambulans",
  "Masukan kajian lalu lintas; 200 TT masuk pita rendah (standar teknis) [kode cms]", "W", "Tabel, gambar"),
 ("RS - lalu lintas", "Status Andalalin / rekomendasi teknis / standar teknis (nomor, tanggal, penerbit); rambu dan perlengkapan jalan tahap operasi",
  "Kelengkapan persetujuan lalu lintas; urutan terhadap ANDAL ditanyakan [praktik]", "W", "PDF"),
 ("RS - hidrologi dan sekitar", "Riwayat banjir/genangan, drainase eksisting/rencana, sumur resapan/biopori/kolam retensi, muka air tanah, curah hujan stasiun terdekat",
  "Dasar rona hidrologi dan pengelolaan limpasan [praktik]", "W", "Peta, data"),
 ("RS - hidrologi dan sekitar", "Status/sertifikat lahan; jarak ke permukiman, sekolah, RS lain, sungai; RTH (KDB/KLB/KDH sesuai tata ruang)",
  "Penerima dampak sensitif dan kesesuaian ruang [praktik]", "W", "Sertifikat, peta"),
 ("RS - kesmas dan sosial", "Puskesmas wilayah dan 10 besar penyakit 3 tahun (dinkes/puskesmas); program PPI/HAIs",
  "Rona kesehatan masyarakat [praktik]", "B", "Data dinkes"),
 ("RS - kesmas dan sosial", "Sumber air warga sekitar; hasil sosialisasi (daftar hadir, berita acara), tanggapan warga; rencana tenaga kerja lokal",
  "Untuk Amdal: pengumuman dan konsultasi publik [aturan: PP 22/2021 Pasal 28-33 menurut permintaan-data-pemrakarsa.md]", "B", "PDF, foto"),
 ("RS - izin pendukung", "PKKPR, PBG/SLF (atau IMB lama), izin operasional (bila eksisting), izin air tanah, izin pengelola limbah, izin radiologi",
  "Kelengkapan administrasi dan dasar kesesuaian [praktik]", "W", "PDF"),
 ("RS - uji lab rona", "Udara ambien, kebisingan, air bersih/tanah/permukaan oleh lab terakreditasi (klien hanya memberi akses lokasi)",
  "Disusun konsultan, JANGAN diminta dari klien [praktik]", "K", "-"),
]

r = 2
for n, (bid, butir, alasan, tipe, fmt) in enumerate(rows, 1):
    vals = [n, bid, butir, alasan, tipe, fmt, "[isi]" if tipe != "K" else "-",
            "belum" if tipe != "K" else "tidak diminta",
            '=IF(Ringkasan!$C$4="","",Ringkasan!$C$4)' if tipe != "K" else None,
            f'=IF(OR(I{r}="",E{r}="K"),"",I{r}+IF(E{r}="W",Ringkasan!$C$5,Ringkasan!$C$6))',
            None]
    for col, v in enumerate(vals, 1):
        c = wd.cell(row=r, column=col, value=v); c.alignment = WRAP; c.border = BOX
    wd.cell(row=r, column=9).number_format = "DD-MM-YYYY"
    wd.cell(row=r, column=10).number_format = "DD-MM-YYYY"
    wd.row_dimensions[r].height = 62
    r += 1
last = r - 1
for col, w in zip("ABCDEFGHIJK", (5, 22, 62, 58, 8, 18, 14, 14, 13, 13, 28)):
    wd.column_dimensions[col].width = w
wd.freeze_panes = "D2"
wd.auto_filter.ref = f"A1:K{last}"
dv = DataValidation(type="list", formula1='"belum,diterima,sebagian,tidak ada,tidak diminta"', allow_blank=False)
dv2 = DataValidation(type="list", formula1='"W,B,K"', allow_blank=False)
wd.add_data_validation(dv); wd.add_data_validation(dv2)
dv.add(f"H2:H{last}"); dv2.add(f"E2:E{last}")
green = PatternFill("solid", bgColor="C6EFCE", fgColor="C6EFCE")
yellow = PatternFill("solid", bgColor="FFEB9C", fgColor="FFEB9C")
grey = PatternFill("solid", bgColor="EDEDED", fgColor="EDEDED")
red = PatternFill("solid", bgColor="FFC7CE", fgColor="FFC7CE")
rng = f"H2:H{last}"
wd.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"diterima"'], fill=green))
wd.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"sebagian"'], fill=yellow))
wd.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"tidak ada"'], fill=red))
wd.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"tidak diminta"'], fill=grey))
wd.conditional_formatting.add(f"E2:E{last}", CellIsRule(operator="equal", formula=['"W"'], font=Font(bold=True, color="C00000")))

# ---------------------------------------------------------------- Rekap
wr = wb.create_sheet("Rekap status")
wr["A1"] = "Rekap status (otomatis dari sheet 'Daftar data')"; wr["A1"].font = Font(bold=True, size=12)
for i, h in enumerate(["Status", "Jumlah butir", "Dari butir W"], 1):
    c = wr.cell(row=3, column=i, value=h); c.font = Font(bold=True, color="FFFFFF"); c.fill = HDR
for k, s in enumerate(["belum", "diterima", "sebagian", "tidak ada", "tidak diminta"], 4):
    wr.cell(row=k, column=1, value=s)
    wr.cell(row=k, column=2, value=f"=COUNTIF('Daftar data'!$H$2:$H${last},A{k})")
    wr.cell(row=k, column=3, value=f"=COUNTIFS('Daftar data'!$H$2:$H${last},A{k},'Daftar data'!$E$2:$E${last},\"W\")")
wr["A9"] = "Total"; wr["B9"] = "=SUM(B4:B8)"; wr["C9"] = "=SUM(C4:C8)"
wr["A9"].font = Font(bold=True)
wr["A11"] = "Butir W yang sudah diterima (persen dari seluruh W):"
wr["C11"] = '=IF(C9=0,"",C5/C9)'; wr["C11"].number_format = "0%"
wr.column_dimensions["A"].width = 52; wr.column_dimensions["B"].width = 16; wr.column_dimensions["C"].width = 16

# ---------------------------------------------------------------- Pesan
wp = wb.create_sheet("Pesan klien")
pesan = [
 "Selamat pagi Bapak/Ibu, terima kasih atas waktunya pada rapat pertama.",
 "Untuk menyiapkan dokumen lingkungan rumah sakit (Amdal atau UKL-UPL, ditentukan setelah luas bangunan, tempat tidur, dan debit air dipastikan), mohon dikirim data berikut paling lambat [tenggat butir wajib] kepada [PIC konsultan]. Bila belum ada, tulis 'belum ada' - kami tidak mengisi angka sendiri.",
 "",
 "PRIORITAS MINGGU INI",
 "1. Tipe/kelas RS (A-D), umum atau khusus, pemerintah atau swasta, PMA atau bukan.",
 "2. Jumlah tempat tidur total dan per kelas (VIP, kelas 1-3, ICU/NICU, isolasi), dan tahapan bila bertahap.",
 "3. Luas lahan (sesuai PKKPR), luas bangunan, jumlah lantai, basement; apakah ada bangunan eksisting yang dibongkar atau dipakai ulang.",
 "4. Daftar ruang/instalasi beserta luasnya, dan layanan khusus (hemodialisa, CT/MRI, kedokteran nuklir, laundry, dapur gizi, kamar jenazah).",
 "5. Sumber dan kebutuhan air (PDAM/sumur/sungai, m3/hari atau l/detik) dan rencana IPAL.",
 "6. Rencana pengelolaan limbah medis (sendiri atau pihak ketiga berizin), kapasitas genset, dan daya PLN.",
 "7. Akses jalan, jumlah parkir, serta status Andalalin/rekomendasi teknis bila sudah ada.",
 "",
 "DOKUMEN PENDUKUNG: PKKPR, sertifikat/status lahan, gambar tapak dan denah, PBG/SLF atau IMB (bila ada), izin operasional (bila eksisting), izin air tanah, izin pengelola limbah.",
 "",
 "BOLEH MENYUSUL: 10 besar penyakit 3 tahun (dinkes/puskesmas), hasil sosialisasi warga, riwayat banjir, data uji lab terdahulu.",
 "",
 "Pengambilan sampel udara, kebisingan, dan air dilakukan oleh kami lewat laboratorium terakreditasi; mohon dibantu akses lokasi.",
 "Daftar lengkap beserta status ada di lembar kerja terlampir (sheet 'Daftar data'). Terima kasih.",
]
wp["A1"] = "Pesan siap kirim (WhatsApp/email) - ganti isian dalam [ ]"; wp["A1"].font = Font(bold=True, size=12)
for i, t in enumerate(pesan, 3):
    c = wp.cell(row=i, column=1, value=t); c.alignment = WRAP
    if t.isupper() or t.startswith("PRIORITAS") or t.startswith("DOKUMEN") or t.startswith("BOLEH"):
        pass
wp.column_dimensions["A"].width = 120

wb.save(OUT)
print("OK", OUT, "baris data:", len(rows), "W:", sum(1 for x in rows if x[3] == "W"), "B:", sum(1 for x in rows if x[3] == "B"), "K:", sum(1 for x in rows if x[3] == "K"))
