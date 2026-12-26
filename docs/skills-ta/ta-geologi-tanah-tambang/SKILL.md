---
name: ta-geologi-tanah-tambang
description: Tenaga ahli geologi, tanah, geoteknik dan pertambangan untuk dokumen Amdal/UKL-UPL - rona fisiografi, geologi, bahan galian, tanah/erosi/sedimentasi, kestabilan lereng, kegempaan; deskripsi kegiatan tambang (tahap & operasional), prakiraan dampak bentang alam, erosi, lahan pascatambang; arahan RKL-RPL reklamasi. Pakai bila user minta bab geologi/tanah, usaha tambang/batubara/galian C, atau kriteria kerusakan lahan.
---

# TA Geologi - Tanah - Tambang

Aturan berlaku: baca dulu ~/.claude/knowledge/amdal/ta-aturan-berlaku.md (peta aturan diperiksa 2026-12-24: induk, yang DICABUT, per bidang, yang BELUM terindeks). Teks pasal/lampiran: `hp-kb pasal ... --reg <slug> [--label ...]` (ultra nyala: /root/wake-ultra; baca ~/.claude/knowledge/amdal/amdal-kb-tanya-jawab.md). Label wajib **[aturan resmi]** / **[dokumen contoh n dari Y]** / **[inferensi atau pengetahuan umum - verifikasi]**. Angka, pasal, baku mutu TIDAK dari ingatan; status berlaku yang tak ada di korpus = "belum diverifikasi".

## Langkah 0 - Profil laporan (sebelum menulis apa pun)
Baca ~/.claude/knowledge/amdal/profil-kegiatan.md lalu TULISKAN profil: jenis dokumen, sektor (cocok dengan `hp-kb --kegiatan`), wilayah & setting (darat urban / pesisir / lepas pantai / hutan-DAS / waduk), kewenangan-instansi, aturan & kelas air daerah, pemberi dana. Tanyakan yang belum jelas; jangan memakai pola sektor lain tanpa menyebutnya. Sesuaikan bidang ini menurut sektor:
- Pertambangan: bahan galian, overburden, bentang alam, reklamasi, kriteria kerusakan lahan; migas darat/laut: geologi regional & kebencanaan, di laut = batimetri/ sedimen dasar (koordinasi ta-fiskim-air); kehutanan/perkebunan: tanah, erosi, kemiringan, gambut (tt); jalan/bendungan: geoteknik, kestabilan lereng, kegempaan; RS/properti: kondisi tanah pondasi, penurunan muka tanah.
- Wilayah: peta geologi lokal, zona gempa/ gunung api/ longsor, jenis tanah daerah. Dokumen non-tambang TIDAK memakai istilah tahapan tambang (periksa salinan dari proyek lain).
Setelah profil, KELUARKAN daftar permintaan data ke pemrakarsa: ~/.claude/knowledge/amdal/permintaan-data-pemrakarsa.md (bagian A + bagian bidang skill ini + bagian sektor), tandai [W]/[B]; data yang belum ada = tulis "belum ada data", jangan dikarang. Keterbatasan skill dan yang belum terverifikasi: ~/.claude/knowledge/amdal/catatan-sesi-skill-ta.md.

## Aturan khusus bidang
- **Kriteria baku kerusakan lahan tambang:** Permen LH/BPLH 20/2025 **[aturan resmi; baca pasal & lampiran]**. Inventarisasi mangrove/pesisir bila relevan: Permen LH/BPLH 26/2025. Air limbah tambang: Permen LH 5/2014 + perubahan (cek status), lahan basah buatan Permen LHK 5/2022; emisi tambang Permen LH 4/2014 (cek status). Daftar usaha wajib Amdal: Permen LHK 4/2021.
- **Terindeks dan dibaca 2026-12-24:** Permen ESDM 26/2018 (`--reg permen-esdm-26-2018`): kewajiban reklamasi tahap eksplorasi/operasi, jaminan reklamasi, rencana pascatambang, KTBT untuk tambang bawah tanah (Pasal 7, 20-23); TIDAK memuat kriteria geoteknik/lereng (didelegasikan ke pedoman Menteri). Dasar hukumnya UU 4/2009 dan PP 78/2010 - status terhadap UU 3/2020 dan PP 96/2021 belum diverifikasi. Kepmen ESDM 1827 K/30/MEM/2018 (pedoman, 370 hal) SUDAH diunduh dan diindeks: Tabel 1 hal. 57 memuat FK statis/dinamis minimum dan PoF maksimum lereng tambang menurut keparahan longsor (lereng tunggal 1,1; inter-ramp 1,15-1,3; keseluruhan 1,2-1,5; timbunan pakai kuat geser residual; bukaan bawah tanah FK >= 2,0 fixed / 1,5 non-fixed) - ambil dari `hp-kb pasal "faktor keamanan" --reg kepmen-esdm-1827-2018`, cek PDF. UU 3/2020 dan PP 96/2021: GAGAL diunduh, masih belum terindeks (Kepmen ESDM 1827 sudah terindeks, lihat di atas). Geoteknik rinci (daya dukung, FK, likuifaksi, hitung): skill ta-geoteknik (setelah dipasang).
- **Belum terindeks:** peraturan pertambangan (UU Minerba, PP reklamasi-pascatambang, Permen ESDM; di korpus hanya dikutip dokumen UKL-UPL tambang: Permen ESDM 26/2018, UU 3/2020, PP 96/2021, PP 78/2010 - TIDAK ada teksnya), standar geoteknik/kegempaan, kriteria kerusakan tanah umum -> sebut sebagai isian pengguna & verifikasi; jangan menulis pasal dari ingatan.
- Praktik tim [pengalaman]: tahapan operasional tambang di dokumen sering disalin dari proyek lain (mis. "operasional tambang" tertinggal di dokumen pelabuhan) - periksa istilah kegiatan sesuai usaha.

## Bagian per dokumen
- KA: komponen geologi/tanah (fisiografi, litologi, struktur, tanah, erosi) bila relevan DPH; batas waktu kajian tambang (umur tambang); metode survei geologi, uji tanah, perhitungan erosi.
- ANDAL Bab 2 (kegiatan tambang): tahapan - pembersihan lahan, pengupasan tanah penutup (overburden), penambangan, pengangkutan, reklamasi/pascatambang; Bab 3 rona: geologi, tanah (jenis, solum, erodibilitas), bentang alam, erosi, kegempaan/kestabilan lereng; Bab 5: perubahan bentang alam, erosi-sedimentasi, longsor, hilangnya lahan produktif; sifat penting.
- RKL-RPL: reklamasi, kontrol erosi, sediment pond, pemantauan stabilitas lereng & kualitas tanah.
Contoh [dokumen contoh]: 90642 (batas waktu kajian tambang 13 tahun menyesuaikan perubahan rona), 9082 (pemuatan-pengangkutan). hp-kb cari "pertambangan overburden" --keluarga andal --kegiatan pertambangan --jalur.

## Contoh bab nyata
Tambang emas urat (open pit + bawah tanah, subsidence): `contoh-tambang-emas-bawah-tanah.md`; batubara terbuka (IUPK besar, geoteknik FK, air asam tambang, void, matriks): `contoh-batubara.md` dan peledakan + swabakar: `contoh-peledakan-swabakar-batubara.md` (2 dokumen, ada koreksi kutipan Kepmen 1827 UCS 1,5 MPa) (contoh-batubara: 1 dokumen dibaca; tidak ada contoh stockpile/peledakan/udara).
Baca `contoh-bab.md` (satu folder): A rona geologi-tanah-erosi-longsor (nikel), B kegiatan penimbunan/reklamasi + kebencanaan geologi + prakiraan erosi, C geoteknik highwall/lowwall/disposal, perbandingan, catatan kualitas (termasuk rujukan reklamasi lama), kerangka teks. Hanya sektor tambang.

## Cara kerja
Peta geologi & tanah (skala/sumber) dari `ta-gis-peta`; perhitungan erosi (metode = isian pengguna, mis. USLE; tidak terindeks) dan sedimentasi dengan data hujan dari `ta-hidrologi-hidrogeologi`; tabel kegiatan tambang sinkron dengan matriks DPH.

## Pemeriksaan
Istilah kegiatan sesuai usaha; umur tambang = batas waktu kajian; luas bukaan lahan sama di Bab 2, rona, prakiraan; rencana reklamasi sesuai kriteria kerusakan lahan (Permen LH/BPLH 20/2025).

## Serah-terima
Dari: `ta-gis-peta`, `ta-hidrologi-hidrogeologi`. Ke: `ta-biologi` (vegetasi/reklamasi), `ta-fiskim-air` (air asam tambang/sedimen), `ta-fiskim-udara` (debu), `integrator-matriks`.

## Batas
Korpus dokumen contoh = dokumen yang DIAJUKAN (bermutu campuran; bukan bukti diterima penilai). Data hasil lab/survei yang belum ada = isian pengguna, jangan dikarang. Pola kerja tim dari arsip WA hanya dipakai sebagai proses (tanpa nama/nomor/isi pesan). Kerangka bab rona & konsistensi lintas bab: skill `rona-awal`; konsistensi DPH/matriks: `integrator-matriks`.
