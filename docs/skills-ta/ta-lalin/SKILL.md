---
name: ta-lalin
description: Tenaga ahli lalu lintas/transportasi untuk dokumen Amdal/UKL-UPL dan Andalalin - rona lalu lintas (volume, kapasitas jalan, V/C, tingkat pelayanan), bangkitan & tarikan perjalanan, distribusi, dampak kinerja jaringan jalan, rekomendasi manajemen rekayasa lalu lintas, dokumen/rekomendasi/standar Andalalin, pemantauan RKL-RPL lalu lintas. Pakai bila user minta bab lalu lintas, perhitungan bangkitan, survei traffic counting, atau menyusun dokumen Andalalin.
---

# TA Lalu Lintas (Andalalin)

Aturan berlaku: baca dulu ~/.claude/knowledge/amdal/ta-aturan-berlaku.md (peta aturan diperiksa 2026-12-24: induk, yang DICABUT, per bidang, yang BELUM terindeks). Teks pasal/lampiran: `hp-kb pasal ... --reg <slug> [--label ...]` (ultra nyala: /root/wake-ultra; baca ~/.claude/knowledge/amdal/amdal-kb-tanya-jawab.md). Label wajib **[aturan resmi]** / **[dokumen contoh n dari Y]** / **[inferensi atau pengetahuan umum - verifikasi]**. Angka, pasal, baku mutu TIDAK dari ingatan; status berlaku yang tak ada di korpus = "belum diverifikasi".

## Langkah 0 - Profil laporan (sebelum menulis apa pun)
Baca ~/.claude/knowledge/amdal/profil-kegiatan.md lalu TULISKAN profil: jenis dokumen, sektor (cocok dengan `hp-kb --kegiatan`), wilayah & setting (darat urban / pesisir / lepas pantai / hutan-DAS / waduk), kewenangan-instansi, aturan & kelas air daerah, pemberi dana. Tanyakan yang belum jelas; jangan memakai pola sektor lain tanpa menyebutnya. Sesuaikan bidang ini menurut sektor:
- RS/properti/pariwisata/pusat perdagangan/jalan/pelabuhan-bandara = bangkitan tinggi, Andalalin penting; tambang/kehutanan/perkebunan/migas = lalin angkut material/hasil (jalan umum vs jalan khusus/hauling), jarak ke jalan negara/provinsi; pelabuhan: lalin darat + laut (alur pelayaran, tt).
- Wilayah: status jalan (nasional/provinsi/kab) menentukan instansi pemberi persetujuan; musim tanam/hari pasar/ pariwisata memengaruhi volume (jam & hari survei). Matriks: lalu lintas hadir di 23-74% dokumen tergantung sektor.
Setelah profil, KELUARKAN daftar permintaan data ke pemrakarsa: ~/.claude/knowledge/amdal/permintaan-data-pemrakarsa.md (bagian A + bagian bidang skill ini + bagian sektor), tandai [W]/[B]; data yang belum ada = tulis "belum ada data", jangan dikarang. Keterbatasan skill dan yang belum terverifikasi: ~/.claude/knowledge/amdal/catatan-sesi-skill-ta.md.

## Aturan khusus bidang (WAJIB baca juga ~/.claude/knowledge/amdal/amdal-andalalin.md)
- **Andalalin:** Permenhub PM 17/2021 (penyelenggaraan analisis dampak lalu lintas; mencabut PM 75/2015 - Pasal 59; Lampiran I-VI berupa gambar -> OCR, tabel diverifikasi manual), PP 30/2021 (dasar), UU 22/2009 (salinan tanpa perubahan UU 11/2020 dst) - **status berlaku diverifikasi 2026-12-26 di halaman BPK: PM 17/2021 (Details/284234) Berlaku, mencabut PM 75/2015, PM 46/2016, PM 75/2016, PM 11/2017; PM 96/2015 (Details/103494) Berlaku, mencabut KM 14/2006; belum ada pengubah/pencabut**. Untuk UU 22/2009 dan PP 30/2021 status belum dicek. Tingkat bangkitan: dokumen Andalalin (tinggi), rekomendasi teknis (sedang), standar teknis (rendah) - lihat outline `utils/tpl_andalalin.py` di repo cms.
- **Belum terindeks:** trip rate nasional & standar teknis andalalin Menteri, pedoman kapasitas jalan (PKJI), SNI.
- RKL-RPL memuat "Pengelolaan Dampak Lalu Lintas" (outline PP 22/2021; `utils/tpl_aturan.py`).
- Praktik tim [pengalaman]: Andalalin berjalan paralel dengan ANDAL & ditagih ke pemrakarsa; surat permohonan persetujuan Andalalin & pengantar disiapkan admin.

## Bagian per dokumen
- KA/ANDAL: rona lalu lintas (jaringan jalan, volume per ruas & jam puncak, kapasitas, V/C, LOS), bila DPH lalu lintas; Bab 5: bangkitan konstruksi (kendaraan material) & operasi, distribusi, kinerja ruas/simpang tanpa & dengan proyek; kebisingan/debu terkait -> `ta-fiskim-udara`.
- Andalalin: gambaran umum, kondisi eksisting, bangkitan-tarikan, analisis kinerja, rekomendasi (rambu, geometrik, manajemen), tanggung jawab & pemantauan, surat pernyataan.
- RKL-RPL: manajemen lalu lintas, jam operasi kendaraan berat, penjaga lalu lintas; pemantauan volume/V-C.

## Andalalin vs ANDAL (jangan dicampur)
- Dasar: PM 17/2021 Pasal 2(3) dan PP 30/2021 Pasal 2(2): dokumen Andalalin "terintegrasi dengan" Amdal atau UKL-UPL [aturan resmi]. PP 30/2021 Pasal 5(3): hasil Andalalin = bagian dokumen yang terintegrasi dengan Amdal/UKL-UPL. PM 17/2021 Pasal 15(3): penyampaian lewat sistem elektronik yang terintegrasi dengan perizinan berusaha lingkungan hidup. Pasal 17: persetujuan Andalalin = persyaratan perizinan pendirian bangunan DAN persyaratan pengajuan penilaian dokumen lingkungan hidup. [inferensi] persetujuan Andalalin lebih dulu/bersamaan, bukan menyusul; praktik contoh bervariasi, tanyakan status (nomor, tanggal, penerbit).
- Dokumennya BEDA: Andalalin disusun tenaga ahli bersertifikat (Pasal 11(2) a-b), disetujui menurut status jalan (Pasal 15: Menteri jalan nasional, gubernur provinsi, bupati kab/desa, wali kota kota; Pasal 16 lintas status jalan); skala tinggi lewat Tim Evaluasi Penilai + pembahasan berita acara (Pasal 20). Persetujuan lalin tidak menggantikan persetujuan lingkungan.
- Isi Andalalin penuh (Pasal 12(1) a-k): metodologi, eksisting, bangkitan-tarikan (trip rate nasional), distribusi, pemilihan moda, pembebanan, simulasi kinerja, rekomendasi+implementasi, pembagian tanggung jawab, pemantauan-evaluasi, gambaran umum lokasi; periode analisis minimal 5 tahun (Pasal 12(2)g). Bab lalin di KA/ANDAL = RINGKASAN angka yang sama (rona, bangkitan konstruksi & operasi, kinerja tanpa vs dengan proyek, arahan RKL-RPL) + rujukan persetujuan Andalalin; jangan menyalin seluruh Andalalin; volume, bangkitan, V/C, LoS wajib identik. [inferensi dari Pasal 12 + praktik contoh]
- Fokus: Andalalin = keamanan, keselamatan, ketertiban, kelancaran lalu lintas (Pasal 2(1)); ANDAL = dampak penting terhadap komponen lingkungan/sosial (bising, debu, keluhan -> ta-fiskim-udara/ta-kesmas/ta-sosek-sosbud). Rekomendasi Andalalin -> RKL; pemantauan V/C/LoS -> RPL.

## LoS menurut PM 96/2015 (Lampiran I Bab II) [aturan resmi]
| LoS | RUAS kecepatan km/jam (sekurang-kurangnya) | PERSIMPANGAN tundaan detik/kendaraan |
| A | >= 80 | < 5 |
| B | >= 70 | > 5 s.d. 15 |
| C | >= 60 | > 15 s.d. 25 |
| D | >= 50 | > 25 s.d. 40 |
| E | >= 30 antar kota; >= 10 perkotaan | > 40 s.d. 60 |
| F | < 30 | > 60 |
- Minimum: arteri/kolektor primer B, lokal primer C, tol B; arteri/kolektor sekunder C, lokal sekunder D, lingkungan D (ditetapkan Dirjen/Gubernur/Bupati/Wali kota sesuai kewenangan). Judul OCR "Penetapan Tingkat Pelayanan Pada Persimpangan" mendahului daftar ini padahal isinya ruas per fungsi jalan: cek gambar halaman bila dikutip persis.
- Indikator (9): rasio V/C, kecepatan batas atas-bawah, waktu perjalanan, kebebasan bergerak, keamanan, keselamatan, ketertiban, kelancaran, penilaian pengemudi. V/C hanya satu indikator; PM 96/2015 TIDAK memberi pita V/C per LoS.
- [dokumen contoh] LoS dari pita V/C (sumber KM 14/2006, dicabut PM 96/2015 Pasal 7) atau PKJI/MKJI: tulis sebagai metode PKJI/MKJI (cek edisi), bukan bunyi PM 96/2015; tampilkan V/C dan kecepatan, nyatakan mana yang menentukan. Metode hitung tundaan simpang = PKJI/MKJI [inferensi - verifikasi edisi].

## Ambang skala PM 17/2021
- Pasal 4(2) [aturan resmi]: tinggi > 1.500 perjalanan/jam; sedang 500-1.500; rendah 100-499.
- Ukuran (Pasal 5-7): pusat kegiatan = luas lantai ATAU luas lahan (pendidikan: siswa; pelayanan umum: tempat tidur/luas lantai; SPBU/hotel/restoran: dispenser/kamar/tempat duduk/luas lantai); permukiman = unit; infrastruktur = volume menurut hierarki/tipe/kelas atau kapasitas. Pemicu: pengembangan > 30% (pusat kegiatan/permukiman), > 50% fasilitas utama (infrastruktur) (Pasal 8); perubahan fungsi (Pasal 9); akses ke jalan eksisting wajib, penghubung jalan baru tidak (Pasal 7(4)-(5)).
- Lampiran I (DICOCOKKAN ke gambar PDF hal. 45-48 pada 2026-12-26: semua angka di bawah sesuai; hal. 49 tidak dibuka; hal. 45 = PDF hal. 45 Berita Negara 2021 No. 528): perdagangan & bank tinggi > 3.000 m2 lantai, sedang 1.001-3.000, rendah 500-1.000; perkantoran > 10.000 / 4.001-10.000 / 1.000-4.000; industri > 10.000 / 5.001-10.000 / 2.500-5.000; pergudangan > 500.000 / 170.001-500.000 / 40.000-170.000; tempat wisata > 10 ha / 5-10 / 1-5 (kawasan pariwisata wajib tinggi); sekolah/universitas > 1.500 siswa / 500-1.500; RS > 700 TT / 201-700 / 75-200; perumahan sederhana > 1.000 unit / 401-1.000 / 150-400; menengah-atas > 500 / 301-500 / 100-300; apartemen > 500 / 301-500 / 50-300; hotel > 300 kamar / 121-300 / 75-120; SPBU > 6 dispenser / 3-6 / 1-2; gedung pertemuan > 3.000 m2 / 1.000-3.000; restoran sedang > 300 kursi / rendah 100-300; olahraga > 20.000 / 5.001-20.000 / 1.000-5.000; parkir umum > 300 SRP / 100-300; akses tol, pelabuhan utama/pengumpul, terminal A/barang/peti kemas, stasiun besar = wajib tinggi.
- Kejanggalan (terkonfirmasi di gambar, bukan salah OCR): tempat wisata 5,0 ha ada di dua pita (sedang 5,0-10,0 dan rendah 1,0-5,0); rusun sederhana hanya > 800 unit = SEDANG (tanpa pita tinggi) dan 150-800 = rendah; sekolah/universitas tanpa pita rendah. Tambahan dari gambar: rusun/apartemen, bank (sama dengan perdagangan), pelabuhan khusus > 100.000 m2 tinggi, bandar udara pengumpul primer/sekunder tinggi, terminal tipe A tinggi, TOD wajib tinggi, asrama > 700 kamar sedang. Kode cms utils/andalalin.py cocok dengan tabel, termasuk RS sedang (dikodekan (200,700) dengan pita rendah 75-200, hasilnya x>200 = 201-700 untuk tempat tidur bulat; beda penulisan saja, dicek 2026-12-26). Status berlaku [aturan resmi, halaman BPK 2026-12-26]: PM 17/2021 (peraturan.bpk.go.id/Details/284234) Berlaku, mencabut PM 75/2015 dan tiga perubahannya (PM 46/2016, 75/2016, 11/2017); PM 96/2015 (Details/103494) Berlaku, mencabut KM 14/2006; tidak ada peraturan yang mengubah/mencabut keduanya di halaman BPK.

## Contoh bab nyata
Baca `contoh-bab.md` (satu folder): A jalan layang perkotaan (pemodelan 4 tahap, rekayasa konstruksi), B kampus/RS (kapasitas, V/C, skala dampak), C tambang (jalan umum menuju tapak), perbandingan sektor, catatan kualitas, kerangka teks. Alat hitung di CMS (kalkulator bangkitan, LHR proyeksi, arus smp, kapasitas, derajat jenuh dst) dan penapisan jenis dokumen Andalalin: lihat amdal-andalalin.md (utils/andalalin.py di repo cms; jangan menyalin ambang dari ingatan).

Jalan angkut batubara (spesifikasi geometrik, perlintasan sebidang/tak sebidang, emergency stop): lihat `ta-fiskim-udara/contoh-hauling-stockyard-batubara.md` bagian 4.

## Cara kerja
Survei traffic counting (jam puncak, klasifikasi kendaraan, tanggal survei), peta jaringan (`ta-gis-peta`), data kegiatan (volume angkut, shift) dari pemrakarsa; hitung bangkitan memakai tabel rate yang disebut sumbernya (isian pengguna bila nasional belum terindeks); simulasi/analisis (mis. PKJI) = isian pengguna.

## Pemeriksaan
Tingkat bangkitan menentukan jenis dokumen/rekomendasi (cek PM 17/2021 Lampiran I secara manual); jumlah kendaraan sama dengan Bab 2 & ta-fiskim-udara; nama ruas jalan & status jalan (nasional/provinsi/kab) benar.

## Serah-terima
Dari: `rona-awal`, `ta-gis-peta`. Ke: `ta-fiskim-udara`, `ta-sosek-sosbud`, `integrator-matriks`.

## Catatan uji kawasan industri
(Ringkasan: LoS dan ambang skala yang berlaku ada di bagian "LoS menurut PM 96/2015" dan "Ambang skala PM 17/2021" di atas; pita V/C di bawah = praktik dokumen contoh, bukan bunyi PM 96/2015.)
PM 96/2015 (PDF lengkap 45 hal, Lampiran I hal. 15-17 dibaca): LoS RUAS didefinisikan menurut kecepatan (A>=80, B>=70, C>=60, D>=50, E>=30 antar kota/>=10 kota km/jam) dan LoS PERSIMPANGAN menurut tundaan (A<5, B 5-15, C 15-25, D 25-40, E 40-60, F>60 dtk); TIDAK ada pita V/C. LoS minimum: arteri/kolektor primer B, lokal primer C, tol B; arteri/kolektor sekunder C, lokal sekunder dan lingkungan D. Pita V/C di dokumen contoh = praktik (PKJI/MKJI), beri label. KM 14/2006 dicabut (Pasal 7).
Contoh nyata kawasan industri: `contoh-kawasan-industri.md` (satu folder).
Urutan Andalalin vs ANDAL bervariasi (ada yang terbit sebelum ANDAL, ada yang menyusul SKKLH): tanyakan dan tulis status (nomor, tanggal, penerbit) di bab lalin. Kawasan industri: PM 17/2021 Pasal 3 ayat (1) huruf c ("kegiatan industri dan pergudangan" = pusat kegiatan berupa BANGUNAN) dan Pasal 5 (kategori dihitung dari luas lantai bangunan ATAU luas lahan); Lampiran I (dibaca dari gambar hal. 45): industri tinggi > 10.000 m2 luas lantai (Dokumen Andalalin), sedang 5.001-10.000 (Rekomendasi Teknis), rendah 2.500-5.000 (Standar Teknis); pergudangan tinggi > 500.000, sedang 170.001-500.000, rendah 40.000-170.000 m2. TIDAK ada butir "kawasan industri" tersendiri (Lampiran I hal. 45-48 diperiksa; hal. 49 belum dibuka: ada kawasan pariwisata, kawasan TOD, akses tol, dst). Penentuan skala kawasan industri = [inferensi]: jumlahkan luas lantai bangunan rencana (atau luas lahan) lalu pakai butir industri/pergudangan; hampir pasti "tinggi" untuk kawasan besar; konfirmasi instansi penilai. Lihat profil-kegiatan.md bagian 7 dan catatan-sesi-skill-ta.md bagian 11.

## Batas
Korpus dokumen contoh = dokumen yang DIAJUKAN (bermutu campuran; bukan bukti diterima penilai). Data hasil lab/survei yang belum ada = isian pengguna, jangan dikarang. Pola kerja tim dari arsip WA hanya dipakai sebagai proses (tanpa nama/nomor/isi pesan). Kerangka bab rona & konsistensi lintas bab: skill `rona-awal`; konsistensi DPH/matriks: `integrator-matriks`.
