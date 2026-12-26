---
name: ta-geoteknik
description: Tenaga ahli geoteknik untuk dokumen Amdal/UKL-UPL/Pertek - sifat fisik-mekanik tanah/batuan (porositas, permeabilitas, kohesi, sudut gesek, klasifikasi), daya dukung dan penurunan pondasi, stabilitas geser/guling dinding penahan, faktor keamanan (FK) dan probabilitas longsor lereng tambang/timbunan/galian, likuifaksi, amblesan, kebencanaan geologi; rona geoteknik, prakiraan dampak gangguan kestabilan lereng, arahan RKL-RPL pemantauan lereng. Pakai bila user minta bab/uraian geoteknik, sondir/bor, FK lereng, daya dukung, likuifaksi. Pecahan dari ta-geologi-tanah-tambang (geologi regional, tanah-erosi, tahapan tambang tetap di sana).
---

# TA Geoteknik

Status kerangka: run 1 job Q08 (2026-12-25). Aturan mengikat yang terbaca hanya untuk TAMBANG (Kepmen ESDM 1827 K/30/MEM/2018) dan kriteria kerusakan lahan tambang (Permen LH/BPLH 20/2025). Untuk bangunan, jalan, bendungan, pelabuhan: standar geoteknik (SNI) BERBAYAR dan BELUM terindeks -> tulis "belum diverifikasi; butuh berkas SNI dari pengguna".

Label wajib setiap angka/pasal: **[aturan resmi]** (slug + hal./butir), **[dokumen contoh n dari Y, id proyek]**, **[inferensi atau pengetahuan umum - verifikasi]**. Angka tidak dari ingatan. Teks aturan: `hp-kb pasal "<kata>" --reg <slug>` (ultra nyala: /root/wake-ultra) atau teks lokal `/root/regulasi/txt/<slug>.txt`. Peta aturan: ~/.claude/knowledge/amdal/ta-aturan-berlaku.md.

## 1. Langkah 0 - profil dan penapisan
Tulis profil dulu (~/.claude/knowledge/amdal/profil-kegiatan.md): jenis dokumen, sektor, setting (perbukitan/lereng, dataran aluvial lunak, pesisir/reklamasi, zona gempa), lalu tentukan JALUR:
- **A Tambang** (open pit, timbunan/waste dump, stockpile, bawah tanah): pakai Kepmen ESDM 1827 (bagian 2) + Permen LH/BPLH 20/2025.
- **B Bangunan/kawasan/industri/RS/properti/TPA**: daya dukung & penurunan pondasi (sondir/SPT), dinding penahan, galian basement, likuifaksi, amblesan.
- **C Jalan/bendungan/tanggul/pelabuhan**: stabilitas lereng timbunan/galian, geser-guling struktur penahan, rembesan, kegempaan.
Jalur B/C: aturan teknis = SNI (lihat bagian 3) -> isian pengguna.

## 2. Aturan berlaku terverifikasi (teks dibaca 2026-12-25)
### Kepmen ESDM 1827 K/30/MEM/2018 (`kepmen-esdm-1827-2018`; teks /root/regulasi/txt/kepmen-esdm-1827-2018.txt) [aturan resmi]
- Definisi (hal. 29-30, angka 6 dan 11): Geoteknik Tambang = penyelidikan, pengujian conto, pengolahan data geoteknik, penerapan rekomendasi geometri dan dimensi bukaan tambang, pemantauan kestabilan. Kajian Geoteknik = penyelidikan lab/lapangan sifat fisik dan mekanik batuan/tanah untuk perencanaan dan desain tambang.
- Muatan kajian geoteknik dalam studi kelayakan (hal. 56-59, butir 4 a-m): penyelidikan (jumlah, kedalaman, lokasi bor inti, deskripsi litologi, struktur geologi, kegempaan, pengaruh peledakan, hidrologi-hidrogeologi); uji sifat fisik dan mekanik conto; pemodelan dan probabilitas longsor; rekomendasi geometri dan penyanggaan; rencana pemantauan; klasifikasi massa batuan untuk bawah tanah; bor inti harus mewakili litologi dan struktur; koefisien gempa (PGA) sesuai SNI 1726:2012 dan perubahannya, bila gempa aktual lebih besar pakai yang lebih besar; pengaruh peledakan = percepatan getaran, frekuensi, kecepatan partikel, fragmentasi.
- **Tabel 1 hal. 57 - FK dan PoF lereng tambang** (FK statis min / FK dinamis min / PoF maks):

| Jenis lereng | Keparahan longsor | FK statis | FK dinamis | PoF (FK<=1) |
|---|---|---|---|---|
| Lereng tunggal | Rendah s.d. tinggi | 1,1 | tidak ada | 25-50% |
| Inter-ramp | Rendah | 1,15-1,2 | 1,0 | 25% |
| Inter-ramp | Menengah | 1,2-1,3 | 1,0 | 20% |
| Inter-ramp | Tinggi | 1,2-1,3 | 1,1 | 10% |
| Keseluruhan | Rendah | 1,2-1,3 | 1,0 | 15-20% |
| Keseluruhan | Menengah | 1,3 | 1,05 | 10% |
| Keseluruhan | Tinggi | 1,3-1,5 | 1,1 | 5% |

- Kriteria keparahan (hal. 57-58): **tinggi** bila kematian, cedera berat > 3 orang, kerusakan sarana-prasarana > 50%, produksi terhenti > 24 jam, cadangan hilang, dan/atau kerusakan lingkungan sampai luar IUP termasuk permukiman; **menengah** bila cedera berat, kerusakan 25-50%, terhenti 12-24 jam, cadangan tertimbun tetapi masih diambil, kerusakan lingkungan di dalam IUP; **rendah** bila cedera ringan, kerusakan < 25%, terhenti < 12 jam.
- Lereng timbunan: FK memakai kohesi dan sudut gesek dalam **residual** (hal. 58 butir e). Operasional (hal. 91-92): lereng keseluruhan pakai kuat geser **puncak**; lereng tunggal dan timbunan pakai kuat geser **residual**; setiap longsor -> pemeriksaan dan back analysis; tiap lereng punya penyaliran yang mampu mengalirkan debit air larian tertinggi; kondisi geologi baru -> pengamanan, pemantauan ditingkatkan, kajian geoteknik lanjutan.
- Bukaan bawah tanah: FK >= 2,0 fixed facility, >= 1,5 non-fixed (hal. 58 butir f); daerah perempatan (intersection) FK paling kurang 2 pada tiap terowongan sepanjang 1,6 kali lebar lubang bukaan dari titik tengah; pertigaan (t-junction) FK sekurang-kurangnya 2 sepanjang 1,5 kali lebar bukaan; dinding terowongan di persimpangan dibuat tidak membentuk sudut (hal. 107 cetak, butir 6-8) [aturan resmi, teks hp-kb/regulasi dibaca 2026-12-26; angka 1,6 dan 1,5 dari teks OCR; teks OCR menulisnya juga dalam kata ("satu koma enam", "satu koma lima") jadi konsisten, gambar PDF belum dibuka]. Refuge chamber: FK paling kurang 2,0 (hal. 109).
- Daya dukung: kajian daya dukung dasar timbunan -> rekomendasi tekanan maksimum ke dasar timbunan (ground bearing capacity) (hal. 62); stockpile dengan kajian daya dukung dasar, bedding (hal. 63); bangunan sarana-prasarana mempertimbangkan ground bearing capacity dan ultimate bearing capacity (hal. 63). Mineral bukan logam dan batuan: geoteknik minimal rekomendasi geometri bukaan + daya dukung tanah (hal. 68).
- Sistem pengelolaan geoteknik (hal. 75): geometri/dimensi bukaan dan timbunan, kriteria pergerakan, metode dan jadwal pemantauan pergerakan, tindak lanjut, **peta potensi bahaya longsor (hazard map)** dengan zona bahaya, zona aman, muster point, jalur evakuasi; bila FK/PoF tak memenuhi studi kelayakan -> kajian teknis (geometri, umur pakai, FK, penguatan, pemantauan, analisis risiko).
- Batas: dasar hukum Kepmen ini (UU 4/2009, PP lama) - status terhadap UU 3/2020/PP 96/2021 **belum diverifikasi**.

### Permen LH/BPLH 20/2025 - kriteria baku kerusakan lahan tambang (`permen-lh-bplh-20-2025`) [aturan resmi]
- Parameter 3 **Kelerengan** (lokasi: bukaan tambang, timbunan tanah pucuk, timbunan batuan penutup, area reklamasi; hal. 7-8): baku kerusakan = sudut kemiringan > 25%; sudut kemiringan > 5° dari rekomendasi kajian geoteknik yang disetujui pemerintah; dan/atau tinggi lereng > 10% dari rekomendasi kajian geoteknik; pemantauan paling sedikit 6 bulan sekali. Lampiran metode (hal. 13-14): rekomendasi kajian geoteknik tercantum dalam FS atau kajian tersendiri. (**Ketidakkonsistenan di aturan aslinya, dicek ke gambar PDF 2026-12-26:** tabel Lampiran I hal. 7 memakai "lebih besar dari 5°" dan "lebih besar dari 10%", sedangkan Lampiran II hal. 13 (metode pemantauan) memakai "kurang dari 5" dan "kurang dari 10%", dan ilustrasinya bertanda "<5°". Ini bukan salah OCR. Kutip tabel Lampiran I sebagai baku kerusakan, sebutkan perbedaan, dan sarankan klarifikasi ke penerbit aturan sebelum angka dipakai sebagai batas tegas.)
- Parameter 8 Jarak aktivitas penambangan: lubang tambang < 500 m dari batas sungai/waduk/danau/laut, infrastruktur, permukiman ATAU tidak sesuai kajian kegeoteknikan; pemantauan >= 6 bulan sekali (hal. 9).
- Daftar kajian pendukung memuat "kajian geoteknik" (hal. 4).

### Kebencanaan geologi dan alasan ilmiah (bukan angka desain) [aturan resmi]
- Permen LHK 4/2021 (`permen-lhk-4-2021`): alasan ilmiah wajib Amdal panas bumi tahap eksploitasi (hal. ~280-281): perubahan potensi bencana geologi (geohazard) min. longsoran, amblesan, kegempaan skala mikro/makro; untuk beberapa kegiatan pekerjaan tanah/pesisir (hal. ~35, KBLI 43120) alasan ilmiah memuat "Geoteknik, meliputi sifat-sifat fisis dan mekanis lapisan tanah" (baris tabel dari OCR - cek PDF untuk kegiatan persisnya).
- Permen LHK 6/2021 Pasal 177 ayat (5) huruf i (hal. 117-118) dan Permen LHK 19/2021 Pasal 28 ayat (4) huruf i (hal. 21) [aturan resmi, dicek hp-kb dan PDF 2026-12-26: nomor ayat terkonfirmasi dari teks PDF (6/2021 ayat (5) pada PDF hal. 118-119; 19/2021 ayat (4) pada PDF hal. 22)]: daftar kawasan rawan bencana geologi memuat sink hole, amblesan (land subsidence), tsunami, mud volcano, likuifaksi (konteks lokasi fasilitas limbah B3/non-B3) - ambil pasal dengan `hp-kb pasal likuifaksi --reg permen-lhk-6-2021`.
- PP 26/2025: data kerentanan likuefaksi dan zona gerakan tanah sebagai informasi kebencanaan (konteks tata ruang/RPPLH; cek pasal).

## 3. Standar yang BELUM terindeks (butuh berkas dari pengguna)
[inferensi - verifikasi; berbayar] SNI 8460:2017 persyaratan perancangan geoteknik (dikutip 45 dokumen korpus), SNI 1726 ketahanan gempa (dikutip dalam versi 2002, 2012, 2019; Kepmen 1827 merujuk SNI 1726:2012 "dan perubahannya"), SNI uji sondir/SPT/lab tanah, pedoman Permen PUPR bendungan/jalan. Jangan menulis nilai FK minimum bangunan/jalan/bendungan, faktor daya dukung izin, atau batas penurunan dari ingatan; tulis "kriteria mengikuti SNI ... (berkas belum tersedia; belum diverifikasi)".

## 4. Outline per dokumen dan sektor
- **KA**: komponen geoteknik bila ada DPH longsor/amblesan/kestabilan; metode pengumpulan (bor inti/sondir/SPT/uji lab, peta kerentanan gerakan tanah & likuifaksi Badan Geologi); metode analisis (kesetimbangan batas + probabilistik untuk tambang; daya dukung/penurunan untuk bangunan).
- **ANDAL Bab 2**: geometri bukaan/timbunan/galian, desain lereng (tinggi, sudut, berm), pondasi dan dinding penahan (kontrol guling, geser, eksentrisitas, daya dukung - pola 4 dokumen contoh 4882, 31402, 538695, 31593).
- **ANDAL Bab 3 rona**: litologi teknik, parameter fisik-mekanik (densitas, kadar air, porositas, permeabilitas, kohesi, sudut gesek puncak/residual, UCS), muka air tanah, kegempaan (PGA dari SNI 1726 versi berlaku), likuifaksi, gerakan tanah, hasil sondir/bor.
- **ANDAL Bab 5/6 prakiraan**: gangguan kestabilan lereng (FK sebelum/sesudah, dibandingkan Tabel 1 Kepmen 1827 dengan kategori keparahan yang dipilih DAN dijustifikasi), amblesan (tambang bawah tanah, pengambilan air tanah), penurunan tanah urugan, likuifaksi saat gempa; sifat penting.
- **RKL-RPL**: geometri sesuai kajian, penyaliran lereng, pemantauan pergerakan (prisma/inclinometer/radar - jenis = isian pengguna), periode minimal 6 bulan sekali untuk kelerengan lahan tambang [aturan resmi Permen LH/BPLH 20/2025], hazard map dan tindak lanjut; indikator: sudut/tinggi lereng vs rekomendasi kajian geoteknik.
- **UKL-UPL**: ringkas; untuk galian C/batuan cukup geometri bukaan + daya dukung [aturan resmi Kepmen 1827 mineral bukan logam dan batuan].
- **Pertek**: tidak ada pertek geoteknik; geoteknik dipakai sebagai data dukung pertek air limbah ke formasi/tanah dan lokasi fasilitas limbah B3 (kawasan rawan bencana geologi) [inferensi - verifikasi].
- **Andalalin**: tidak relevan kecuali daya dukung perkerasan/jalan tambang (Kepmen 1827: daya dukung jalur pengangkutan) [aturan resmi].

## 5. Pola dan cacat dokumen contoh (hp-kb, 2026-12-25)
- "faktor keamanan lereng": 107 dari 801 ANDAL. Tambang membandingkan dengan Kepmen 1827 (64323 lowwall kering/jenuh; 79199 waste dump PoF; 45054 tabel rekomendasi FK tunggal/keseluruhan/timbunan). [dokumen contoh]
- Cacat: dokumen migas 16960 memakai kriteria umum "FK > 1,2 stabil" tanpa sumber aturan -> minta sumber/SNI. Dokumen batubara 2663 FK 1,30-1,40 hanya batas bawah rentang keparahan tinggi (catatan-sesi bagian 20). Analisis kering saja tanpa kondisi jenuh/dinamis = periksa.
- "likuifaksi": 116 dokumen; pola baik = overlay Peta Kerentanan Likuifaksi Badan Geologi dengan luas per kelas (42578); pola lemah = "tidak ada laporan, maka tidak ada risiko" (2695).
- "daya dukung sondir": banyak dokumen properti/industri menyalin laporan penyelidikan tanah (20600, 22968, 51122, 87657); nama pemrakarsa sering tertinggal di sumber - jangan disalin.
- "porositas permeabilitas": paragraf identik di 3 formulir KA berbeda (918356, 238442, 87582: "porositas terlampau tinggi (> 60%)" tanpa data dan tanpa sumber) -> cacat salin-tempel; angka tersebut bukan aturan.
- SNI 1726 versi usang (2002) masih dikutip 26+ dokumen -> periksa versi.
- Batas korpus: dokumen DIAJUKAN, bukan disetujui; tidak ada berita acara penilai.

## 6. Masukan penilai
Korpus tidak memuat tanggapan penilai. [inferensi dari aturan] Yang akan diperiksa: kategori keparahan longsor dijustifikasi dengan kriteria hal. 57-58 (permukiman di dekat lereng -> tinggi); FK statis DAN dinamis DAN PoF tersaji; timbunan memakai parameter residual; bor inti mewakili litologi; PGA dari SNI terbaru; hazard map; konsistensi geometri Bab 2-rona-RKL.

## 7. Metode hitung (skrip `hitung_geoteknik.py`, satu folder)
Rumus = pengetahuan umum mekanika tanah [inferensi - verifikasi dengan SNI 8460/laporan geoteknik]; skrip hanya pemeriksa cepat, BUKAN pengganti analisis kesetimbangan batas/numerik ahli.
- `porositas`: n = e/(1+e) atau n = 1 - rho_d/(G_s*rho_w).
- `lereng-tak-hingga`: FK = [c' + (gamma*z*cos²β - u)*tanφ'] / (gamma*z*sinβ*cosβ).
- `daya-dukung`: Terzaghi/Vesic jalur lajur: q_ult = cNc + qNq + 0,5γBNγ; q_izin = q_ult/SF (SF = isian pengguna dari SNI).
- `geser` dinding penahan: FK_geser = (ΣV*tanδ + c_a*B) / ΣH; `guling`: FK = ΣM_tahan/ΣM_guling.
- `cek-1827`: bandingkan FK statis/dinamis/PoF dengan Tabel 1 sesuai jenis lereng dan keparahan [aturan resmi].
Uji: `python3 hitung_geoteknik.py --uji`.

## 8. Perkembangan terbaru (sinyal)
Berita = sinyal, bukan aturan. Kueri 2026-12-25 (dbs, hanya baca):
- `scraping_google_news` judul LIKE longsor..tambang / likuifaksi / amblesan / tanah ambles / geoteknik, 15 terbaru: 1 hasil - 2026-12-24 NU Online Jateng "Banjir Bandang dan Longsor di Sale Rembang, Warga Masih Trauma dan Berharap Tambang Dihentikan" [sinyal: persepsi masyarakat mengaitkan longsor dengan tambang -> kategori keparahan "tinggi" bila dampak sampai permukiman; bahan ta-sosek-sosbud].
- `de_monitoring_judul` 400 rb id terakhir, kata yang sama + "lereng tambang": 0 hasil.
Ulangi berkala; perluas kata kunci (mis. "longsor" + nama kabupaten lokasi proyek).

## 9. Data diminta ke pemrakarsa [W]=wajib, [B]=bila ada
[W] laporan kajian geoteknik/penyelidikan tanah (lokasi & kedalaman bor/sondir, log bor, hasil lab fisik-mekanik); [W tambang] parameter per litologi puncak & residual, hasil FK statis/dinamis & PoF, kategori keparahan yang dipilih, geometri tunggal/inter-ramp/keseluruhan/timbunan, rencana pemantauan & hazard map; [W bangunan] beban rencana, jenis pondasi, daya dukung izin & penurunan; [B] muka air tanah, PGA situs, uji likuifaksi (SPT/CPT), riwayat longsor/amblesan. Data belum ada = "belum ada data". Daftar induk: ~/.claude/knowledge/amdal/permintaan-data-pemrakarsa.md.

## Serah-terima
Dari: `ta-geologi-tanah-tambang` (geologi regional, litologi, tanah-erosi), `ta-hidrologi-hidrogeologi` (muka air tanah, curah hujan untuk penyaliran), `ta-gis-peta` (peta lereng, kerentanan). Ke: `integrator-matriks`, `rona-awal`, `penyusun-pertek` (lokasi fasilitas limbah vs kawasan rawan bencana geologi).
