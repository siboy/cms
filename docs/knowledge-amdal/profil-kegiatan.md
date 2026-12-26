# Profil laporan: sektor kegiatan & wilayah (dibaca oleh semua skill ta-*, rona-awal, penyusun-pertek, integrator-matriks)

Dibuat 2026-12-24. Tujuan: skill tidak menulis satu pola untuk semua laporan; ia lebih dulu menetapkan PROFIL (sektor + wilayah + jenis dokumen) lalu menyesuaikan komponen, aturan, metode, dan contoh. Data dihitung dari korpus ANDAL (hp-kb): persentase dokumen yang sub-bab rona-nya memuat kata kunci (batas BAWAH: judul bervariasi). Sektor korpus (n dokumen ANDAL): lainnya 251, industri 110, pertambangan 86, properti 68, kehutanan 50, perkebunan 39, kesehatan_pendidikan 35 (RS), ketenagalistrikan 32, migas 30, jalan_transportasi 28, limbah_sampah 19, sumber_daya_air 15. Perikanan, pariwisata, pelabuhan_bandara <15 dok -> TIDAK ada matriks (pakai aturan & contoh seadanya, beri tahu pengguna).

## 1. Langkah 0 untuk setiap permintaan (WAJIB sebelum menulis)
Tetapkan dan TULISKAN dulu "profil laporan" (tanya pengguna bila tak jelas; ambil dari dokumen/proyek yang diberikan):
1. **Jenis dokumen:** KA / ANDAL / RKL-RPL / UKL-UPL / Addendum / Pertek / Andalalin / ESIA (pendanaan lembaga multilateral: tambahan standar pemberi dana) / DELH-DPLH.
2. **Sektor** (cocokkan filter `hp-kb --kegiatan`): industri, pertambangan, migas, kehutanan, perkebunan, perikanan, pariwisata, properti, kesehatan_pendidikan (RS), ketenagalistrikan, pelabuhan_bandara, jalan_transportasi, sumber_daya_air, limbah_sampah, telekomunikasi, peternakan_pertanian, perdagangan_jasa, lainnya. Skala/ukuran & tahap (pra-konstruksi/konstruksi/operasi/pasca).
3. **Wilayah & setting:** provinsi, kab/kota; lingkungan dominan (darat urban / pesisir / pulau kecil / lepas pantai / pegunungan-hutan / DAS-waduk / lahan gambut-rawa / kawasan sensitif-lindung); iklim-musim (hujan-kemarau; barat-timur; utara-selatan untuk laut).
4. **Kewenangan & instansi:** pusat / provinsi / kab-kota (Permen LH/BPLH 22/2025), DLH penilai, tim uji; format & kebiasaan daerah (minta contoh dokumen daerah yang sama).
5. **Aturan daerah & kawasan:** RTRW/RDTR/RZWP3K, peruntukan & **kelas air badan air oleh daerah**, baku mutu daerah (bila ada Perda/Pergub lebih ketat), kawasan lindung/ KSP / hutan lindung / adat. = isian pengguna (korpus tak memuat Perda).
6. **Pemberi dana/lembaga lain:** (mis. lembaga multilateral: ESIA/standar kinerja) -> tambahan checklist.
Keluarkan tabel profil 6 baris; gunakan sebagai konteks seluruh pekerjaan; bila pengguna mengganti sektor -> ulangi.
7. **Setelah profil: KELUARKAN daftar permintaan data ke pemrakarsa** dari permintaan-data-pemrakarsa.md (bagian A semua proyek + bagian bidang yang terlibat + bagian sektor), tandai [W]/[B], supaya data dan hal penting yang perlu dikonfirmasi langsung diminta. Catatan keterbatasan skill dan hal yang belum terverifikasi: catatan-sesi-skill-ta.md.

## 2. Cara menyesuaikan (aturan umum)
- Komponen rona/prakiraan, aturan sektor, dan DPH khas diambil dari bagian 3 untuk sektor terkait; hal yang tidak ada di tabel = tanyakan.
- `hp-kb` dengan filter sektor: `hp-kb cari "<topik>" --keluarga andal --kegiatan <sektor> --jalur`, `hp-kb regulasi --keluarga andal --kegiatan <sektor>`, `hp-kb bakumutu/sampling ... --kegiatan <sektor>`. Beri label n dokumen; sektor n<15 = bukti tipis, katakan.
- Wilayah: jangan menyalin angka/kondisi daerah lain. Data dasar (hujan, kelas air, kawasan, sosek) HARUS dari wilayah proyek; dokumen contoh hanya untuk pola.
- Contoh bab di skill (contoh-bab.md) mewakili SEKTOR TERTENTU (disebut di judulnya); untuk sektor lain, cari contoh sektor itu dengan hp-kb dan baca bagian "Perbandingan sektor".

## 3. Matriks komponen rona per sektor (% dokumen ANDAL korpus; n di atas)
Kolom: lainnya | industri | tambang | properti | kehutanan | perkebunan | RS | listrik | migas | jalan | limbah | SDA
- udara ambien: 43|49|55|32|26|44|34|41|53|39|79|60
- kebisingan: 42|49|55|28|22|44|37|41|53|39|74|60
- getaran: 9|10|19|9|0|15|17|16|7|25|0|13
- kebauan: 5|6|5|3|0|15|0|3|13|0|37|0
- iklim: 42|48|55|24|28|41|20|41|53|29|47|60
- air permukaan: 30|31|43|13|20|41|20|28|30|32|42|60
- air laut/oseanografi: 12|15|22|6|2|3|0|12|33|7|0|0
- sedimen: 12|12|35|3|8|5|0|22|27|11|5|40
- hidrologi/banjir: 32|39|50|24|28|33|17|31|27|32|63|60
- air tanah/hidrogeologi: 29|42|44|19|14|33|20|28|37|25|63|27
- geologi/tanah: 43|52|57|28|30|41|29|41|47|32|74|67
- flora: 37|40|47|24|26|41|29|34|37|39|68|67
- fauna darat: 37|38|48|22|24|38|29|34|43|39|53|67
- biota perairan: 36|40|48|10|24|44|23|31|57|39|42|67
- mangrove/lamun/karang: 6|7|6|1|0|0|0|3|23|0|0|7
- sosek: 74|80|69|68|50|69|66|75|73|64|79|67
- kesmas: 69|75|67|54|44|64|63|62|67|61|79|73
- lalu lintas: 41|55|47|28|26|23|31|44|60|39|74|53
- B3/limbah: 9|15|20|7|2|3|9|6|17|7|21|20
- kegiatan lain sekitar: 36|48|38|37|20|33|37|44|47|18|42|33
Baca: angka tinggi = praktik umum sektor itu (bukan kewajiban). Yang menonjol: migas -> air laut 33, sedimen 27, mangrove/lamun/karang 23, biota perairan 57; tambang -> sedimen 35, getaran 19; limbah_sampah -> kebauan 37, udara 79; SDA(bendungan) -> sedimen 40, air permukaan 60; kehutanan -> sosek dan komponen fisik lebih rendah, flora-fauna fokus; RS -> udara/kebisingan/sosek-kesmas, air laut 0.

## 4. Catatan sektor (aturan sering dikutip di korpus + DPH khas)
Catatan: bagian "DPH khas/fokus" per sektor = pengetahuan umum penyusun + pola di dokumen contoh [inferensi - verifikasi ke KA proyek]; yang bertanda [dok n/N] adalah hitungan korpus.
"[dok n/N]" = jumlah dokumen ANDAL sektor itu yang mengutip (praktik, BUKAN kewajiban). Aturan yang belum terindeks ditandai (tt) -> verifikasi ke teks resmi.
- **Pertambangan (86):** dikutip Kepmen ESDM 1827 [56/86] (tt), Permenkes 2/2023 [40/86] (tt), Permen LHK 6/2021 B3, 4/2021. DPH khas: bentang alam, erosi-sedimentasi, air asam tambang, debu/bising angkut, peledakan (getaran), reklamasi-pascatambang. Aturan terindeks: Permen LH/BPLH 20/2025 (kerusakan lahan), Permen LHK 5/2022, Permen LH 5/2014 (cek). -> `ta-geologi-tanah-tambang`, `ta-fiskim-air`, `ta-fiskim-udara`.
- **Migas (30) & kegiatan laut/lepas pantai:** dikutip Kepmen LH 48/1996 [26/30], Permenkes 2/2023 [16/30], Permen LHK 6/2021, 5/2021. Rona laut: mutu air laut (PP 22/2021 Lamp. VIII, hal. 670-673 - cek), sedimen laut (rujukan internasional ANZECC ISQG dipakai karena baku sedimen nasional tak ditemukan di korpus [dokumen contoh]), oseanografi (arus, pasut, gelombang), biota laut, nelayan, dua musim. Pembuangan limbah ke laut: Permen LHK 20/2020. Lihat contoh: ta-fiskim-air/contoh-bab.md bagian B.
- **Kesehatan/RS (35):** dikutip Permen LHK 6/2021 [25/35], 5/2021 [21/35], Permen LHK 11/2021 emisi genset [19/35], UU 18/2008 sampah. B3 medis & infeksius: P.56/2015 (terindeks), alkes merkuri 27/2020 diubah 13/2025; IPAL domestik/medis: Permen LH/BPLH 11/2025; lalin tinggi (Andalalin), radiasi/radiologi (peraturan tenaga nuklir tt), rawan banjir/air bersih. -> `ta-b3-limbah`, `ta-lalin`, `ta-kesmas`.
- **Kehutanan (50):** dikutip Permen LHK 8/2021 tata hutan [38/50] (tt), PP 23/2021 [31/50] (tt), UU 13/2003 [32/50]. Fokus: flora-fauna (satwa dilindungi P.20/2018 & P.106/2018), hidrologi DAS, masyarakat sekitar hutan/adat, jalan angkut, HCV-HCS (tt). -> `ta-biologi`, `ta-hidrologi-hidrogeologi`, `ta-sosek-sosbud`.
- **Perikanan/budidaya & kelautan (n<15):** tambak udang Permen LH/BPLH 1/2025; pakan ternak-akuakultur 2/2026; mangrove inventarisasi 26/2025; mutu air laut Lamp. VIII; biota & nelayan; musim. Bukti korpus tipis.
- **Pariwisata (n<15) & properti (68):** domestik (11/2025), sampah, air bersih, kebisingan, satwa dilindungi, lanskap-budaya, pesisir/ sempadan; batas daerah (Permendagri 76/2012 dikutip, tt); SNI 03-7065-2005 (tt, plambing).
- **Pelabuhan/bandara (n<15):** Kepmen LH 48/1996 [12/12 dok], Permen LHK 6/2021, Permen LHK 14/2020 ISPU; air laut, sedimen (pengerukan), lalin laut/darat, kebisingan bandara.
- **Ketenagalistrikan (32):** Permen ESDM 13/2021 ruang bebas transmisi [16/32] (tt), satwa dilindungi; PLTU: emisi, air bahang, abu (B3); PLTS: tutupan lahan, perairan/waduk (contoh 1857 di ta-fiskim-udara/contoh-bab.md), SUTET: medan elektromagnetik (tt).
- **Perkebunan (39):** UU 13/2003 [25/39]; pabrik CPO (POME, boiler, kebauan - kebauan 15%), pestisida/pupuk, lahan gambut (tt), flora-fauna & HCV.
- **Limbah/sampah (19):** Kepmen LH 50/1996 kebauan [14/19], P.59/2016 lindi, P.70/2016 emisi termal, UU 18/2008, PP 81/2012; udara/kebauan paling menonjol.
- **Jalan/transportasi (28), SDA/bendungan (15):** kebisingan-getaran-lalin; pembebasan lahan PP 19/2021 (tt); bendungan: sedimentasi, hidrologi, biota, relokasi (Permen LH 12/2010 dikutip, tt).
- **Industri (110):** peruntukan kawasan industri; air limbah sektoral (Permen LH 5/2014 + perubahannya & 11/2025, 12/2025 tekstil, 2/2026 pakan); udara cerobong; B3.

## 5. Dimensi wilayah (tanyakan/isi; korpus tidak menyimpan wilayah per dokumen)
- Kewenangan dan alur: Permen LH/BPLH 22/2025, PP 28/2025; baca sebelum menyebut instansi penilai.
- Baku mutu/kelas air daerah (SK/Perda), tata ruang (RTRW/RDTR/RZWP3K), kawasan lindung & rawan bencana lokal, pola iklim/musim (stasiun BMKG terdekat), kondisi adat & budaya lokal, kebiasaan format DLH daerah (contoh dokumen daerah yang sama).
- Bila proyek di pesisir/pulau kecil: tambah komponen laut (lihat matriks migas) & mangrove (Permen LH/BPLH 26/2025); di hutan/ DAS: hidrologi-biologi; di perkotaan: kebisingan-lalin-sosek-kesmas.

## 6. Batas
Korpus dokumen contoh = dokumen yang DIAJUKAN; matriks adalah pola praktik, bukan kewajiban hukum dan bukan jaminan diterima penilai. Perlakuan tiap komponen tetap ditentukan DPH proyek (KA) + aturan berlaku (ta-aturan-berlaku.md).

## 5. Sektor peternakan dan rumah potong (peternakan_pertanian) - ditambah 2026-12-24
Evidensi: korpus 133 UKL-UPL, 17 KA, 3 ANDAL, 3 RKL-RPL -> **matriks persentase komponen rona TIDAK dibuat (ANDAL < 15)**; gunakan contoh UKL-UPL (hp-kb dengan `--keluarga ukl_upl --kegiatan peternakan_pertanian`). Cara menulis baris matriks: ukl-upl-matriks.md.
- **Jenis usaha di sektor:** budidaya babi/unggas/sapi, pakan ternak dan pakan ikan, rumah potong hewan (bukan unggas) dan rumah potong unggas, pertanian tanaman; pilih contoh yang sejenis.
- **Dampak khas (dari baris matriks korpus):** kebauan (NH3 indikator; titik upwind-downwind), vektor lalat, air limbah (IPAL, kotoran dan darah/air cucian rumah potong), kotoran dan limbah padat (kompos/pupuk organik, digester biogas), muka air tanah (sumur pantau), debu dan emisi kendaraan, kebisingan, B3 (oli, kemasan obat/disinfektan), sosial (keluhan masyarakat).
- **Aturan yang relevan (cek status via ta-aturan-berlaku.md dan hp-kb sebelum dikutip):** Permen LHK 4/2021 Lampiran I (daftar wajib; rumah potong bukan unggas KBLI 10110 dan unggas 10120, hal. 244-245: skala "mengikuti aturan multisektor" = Lampiran II A Multisektor hal. 305-306: UKL-UPL bila luas lahan terbangun 1-5 ha dan/atau luas bangunan 5.000-10.000 m2, Amdal bila >= 5 ha dan/atau >= 10.000 m2, SPPL di bawahnya; butir Multisektor lain: pengambilan air tanah komersil >= 50 l/dtk Amdal, 1-50 UKL-UPL, < 1 SPPL (ukl-upl-matriks.md); definisi "Kategori C" tidak ditemukan; budidaya ternak per jumlah ternak hal. 246-249; rincian di ukl-upl-matriks.md bagian D); PP 22/2021 Lampiran III (format UKL-UPL; ada contoh komponen kegiatan Peternakan); baku mutu air limbah usaha peternakan/rumah potong: Permen LH 5/2014 (lampiran rumah potong belum terbaca; pakan ternak/akuakultur diatur Permen LH/BPLH 2/2026); kebauan Kepmen LH 50/1996 dan kebisingan 48/1996 (status terhadap Permen LH/BPLH 5/2026 belum dipastikan); Persetujuan Teknis air limbah bila ada pembuangan atau pemanfaatan (Permen LHK 5/2021 - baca teks; penapisan mandiri wajib).
- **Pertanyaan Langkah 0 khusus:** jenis dan jumlah ternak/kapasitas harian; sumber air dan debit; air limbah (dibuang ke mana, dimanfaatkan kembali?); ada boiler/genset/digester biogas/insinerator bangkai; jarak ke permukiman dan arah angin dominan; kepemilikan lahan dan PKKPR; kebijakan pemerintah daerah soal kawasan peternakan dan bau.
- **Kesalahan umum teramati:** menyatakan "tidak menghasilkan emisi" padahal ada digester biogas, boiler air panas, atau genset; membuang efluen lalu menyebut "dipakai kembali" untuk lolos Pertek; kebauan hanya muncul di matriks tanpa uraian di Bab 2; besaran dampak tanpa angka.

## 6. Kegiatan di darat dengan rona pesisir/laut (mis. wisata pantai, "kegiatan di laut ditiadakan")
Ditambahkan dari uji 2026-12-24 (belum ada contoh bab). Rona laut/pantai tetap WAJIB bila ada di wilayah studi walau sumber dampak di darat: air laut (PP 22/2021 Lamp. VIII, cek judul), ekosistem pantai (mangrove, vegetasi pantai, lamun, karang, penyu), abrasi/sempadan. Kriteria baku kerusakan mangrove/lamun/karang: PP 22/2021 Pasal 232 [aturan resmi, nilai ambang belum dibaca]. Tanyakan ke pemrakarsa: batas fasilitas terhadap garis pantai/mangrove (jarak), ada/tidak bangunan di atas air, sumber air bersih, pembuangan air limbah, data survei laut yang sudah ada dan musimnya. Contoh korpus pariwisata pesisir: lihat catatan-sesi-skill-ta.md bagian 10 (doc 17128, 7805).

## 7. Kawasan industri (lalu lintas)
Dari uji 2026-12-24 (catatan-sesi bagian 11): kawasan industri bangkitan lalu lintasnya terdiri dari karyawan, logistik/angkutan barang (kendaraan, TEU), dan konstruksi; moda angkut (darat/laut) menentukan bangkitan darat. Penentuan skala Andalalin: PM 17/2021 Pasal 3(1)c dan Pasal 5 (luas lantai bangunan ATAU luas lahan) + Lampiran I butir industri/pergudangan (industri tinggi > 10.000 m2 lantai; dibaca dari gambar hal. 45). TIDAK ada butir "kawasan industri" (hal. 45-49 diperiksa) -> [inferensi] jumlahkan luas lantai bangunan rencana; konfirmasi instansi penilai. Tanyakan: status Andalalin (terbit/proses, nomor, penerbit), status jalan akses, rencana moda angkut, jumlah tenaga kerja, jam kerja shift.

## 8. Kewenangan penerbitan persetujuan lingkungan (Permen LH/BPLH 22/2025, dibaca 2026-12-24)
Sumber: `hp-kb pasal x --reg permen-lh-bplh-22-2025 --label "Pasal 4"` dst; ditetapkan 22 Okt 2025; teks PDF asli (bukan OCR) - tetap cek PDF sebelum mengutip. Status berlaku belum diverifikasi.
- **Dasar:** kewenangan menurut LOKASI (Pasal 3): lintas provinsi, lintas kabupaten/kota dalam provinsi, satu kabupaten/kota, wilayah Otorita IKN/KPBPB Batam, dan "kegiatan tertentu di lokasi tertentu" (pertimbangan kompleksitas, tingkat pencemaran, sensitivitas lokasi, strategis).
- **Menteri/Kepala (Pasal 4 ayat 1):** tapak lintas provinsi; sungai/danau lintas provinsi; laut > 12 mil dari garis pantai; lintas batas negara; diprakarsai OPD LH provinsi; proyek strategis nasional; pencemar tinggi atau pemanfaat SDA tidak terbarukan berisiko tinggi (daftar Lampiran I). Studi terpadu/kawasan atau banyak kegiatan satu lokasi dengan lebih dari satu kewenangan -> naik ke tingkat tertinggi (Pasal 4 ayat 4-5; Pasal 6 ayat 3-4 untuk provinsi-kabupaten).
- **Lampiran I (pusat), contoh yang relevan:** KBLI 68130 Pembangunan/Pengembangan KAWASAN INDUSTRI; 68120 KAWASAN PARIWISATA; pertambangan batubara dan mineral logam tahap operasi produksi dengan skala wajib Amdal (juga yang diikuti tailing laut, pengolahan-pemurnian, backfilling limbah B3/FABA, terminal khusus); pelabuhan utama/pengumpul; kawasan ekonomi khusus.
- **Gubernur (Pasal 6, Lampiran II):** tapak lintas kabupaten/kota; laut < 12 mil; diprakarsai OPD LH kabupaten/kota; satu kabupaten yang berperan penting bagi provinsi. Lampiran II memuat antara lain: pertambangan batubara/mineral logam operasi produksi skala wajib UKL-UPL; mineral bukan logam dan batuan operasi produksi; Rumah Sakit Tipe A dan B; perkebunan/pertanian/peternakan PEMODALAN ASING; industri PMA di luar kawasan industri dan KEK; pelabuhan pengumpan regional; terminal khusus.
- **Bupati/wali kota (Pasal 8):** satu kabupaten/kota dan lainnya di luar kewenangan di atas (default).
- **Kawasan industri/KEK (Pasal 12):** persetujuan lingkungan untuk kegiatan DI DALAM kawasan industri/KEK = persetujuan RKL-RPL Rinci yang diterbitkan pengelola kawasan (dipersamakan dengan persetujuan PKPLH).
- **Otorita IKN dan KPBPB Batam (Pasal 9-10):** berwenang atas tapak dalam delineasi; tapak sebagian di luar -> Menteri.
- **Pasal 15:** Pasal 56-58 Permen LHK 18/2021 dinyatakan tidak berlaku (bagian kewenangan uji kelayakan). Tim uji kelayakan dibentuk per tingkat (Pasal 5, 7, 8, 9).
- **Pemeriksaan silang proyek chp (tanpa mencatat nama):** kawasan industri (pusat), kawasan pariwisata pesisir (pusat), kawasan industri dengan instansi pusat -> sesuai Lampiran I; perkebunan tebu dengan instansi provinsi = sesuai bila PMA (Lampiran II hanya mencantumkan perkebunan PMA; non-PMA = default bupati/wali kota atau provinsi bila lintas kabupaten) [inferensi; cek status modal dan lintas wilayah]; AMDAL rumah sakit: tipe A/B -> provinsi, tipe C/D -> kabupaten/kota (Lampiran II hanya tipe A dan B).
