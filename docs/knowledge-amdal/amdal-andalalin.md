## Andalalin (Analisis Dampak Lalu Lintas): ringkasan, cara bertanya, alat di CMS — disusun 2026-10-28

Dibaca bila user bertanya soal andalalin / analisis dampak lalu lintas / rekomendasi teknis lalu lintas / standar teknis lalu lintas / bangkitan lalu lintas. Jawaban aturan diambil lewat `hp-kb` (ultra harus nyala: `/root/wake-ultra`), bukan dari ingatan; angka ambang Lampiran I baca dari kode (`utils/andalalin.py`), bukan dari teks KB (OCR rancu).

### Peraturan terindeks
- `permenhub-17-2021` PM 17/2021 (BN 528/2021; mencabut PM 75/2015): isi utama. Pasal 4 (kategori), 5-10 (kriteria ukuran), 11 (kewajiban per skala), 12/13/14 (muatan dokumen/rekomendasi/standar), 15-24 (persetujuan, penilaian, surat kesanggupan), 25-50 (kompetensi), 51-56 (pengawasan, sanksi). Lampiran I-VI = gambar (OCR); `hp-kb pasal x --reg permenhub-17-2021 --label "Lampiran I"`.
- `pp-30-2021` PP 30/2021 (BAB II Pasal 2-8 analisis dampak lalu lintas; Penjelasan Pasal 6 hal. 47: trip rate nasional). `uu-22-2009` UU 22/2009 Pasal 99-100.
- Status berlaku (BPK 2026-12-26): PM 17/2021 dan PM 96/2015 Berlaku, tanpa pengubah/pencabut (detail ta-aturan-berlaku.md). UU 22/2009 (mungkin diubah UU 11/2020) dan PP 30/2021: belum diverifikasi. Trip rate nasional dan standar teknis Menteri = ketetapan terpisah, BELUM ada di KB.

### Aturan inti (kutip pasal bila menjawab)
- Tiga skala bangkitan (Pasal 4 ayat 2, per JAM): tinggi > 1.500 perjalanan; sedang 500-1.500; rendah 100-499. Ukuran per jenis kegiatan di Lampiran I (51 jenis di kode: 21 berukuran, 30 "wajib" tetap).
- Dokumen: tinggi = Dokumen Hasil Andalalin (Pasal 12; tenaga ahli bersertifikat; persetujuan teknis Tim Evaluasi Penilai dengan pembahasan, Pasal 20); sedang = Rekomendasi Teknis (Pasal 13; tanpa pembahasan, Pasal 21); rendah = pemenuhan standar teknis Menteri + gambaran umum lokasi (Pasal 14).
- Pemicu lain: pengembangan > 30% pusat kegiatan/permukiman (Pasal 8 ayat 1), > 50% infrastruktur (ayat 2), perubahan fungsi bangunan (Pasal 9), infrastruktur lain akses ke jalan eksisting wajib / penghubung jalan baru tidak (Pasal 7 ayat 4-5). Terintegrasi dengan Amdal/UKL-UPL (Pasal 2 ayat 3).
- Persetujuan: Menteri (jalan nasional; didelegasikan Dirjen, BPTJ untuk Jabodetabek), gubernur (provinsi), bupati (kabupaten/desa), wali kota (kota); jalan gabungan Pasal 16. Maks 3 hari kerja setelah lengkap, PNBP kecuali perumahan MBR (Pasal 18). Surat pernyataan kesanggupan di atas meterai (Pasal 23); sanksi bertingkat (Pasal 54-56).

### Alat di CMS (repo /root/cms di WSL; dideploy chp & utama 28 Okt 2026, commit cccbd68 dan 127b959)
- Penapisan: panel "Penapisan Pertek dan Andalalin" di /templates (jalur Andalalin) = `utils/andalalin.py`; API `/api/templates/andalalin/jenis` dan `/andalalin/tapis`.
- Template "Outline sesuai aturan": `andalalin-dokumen_tinggi`, `andalalin-rekomendasi_sedang`, `andalalin-standar_rendah` (`utils/tpl_andalalin.py`; bab surat permohonan + surat kesanggupan ikut).
- Kalkulator lalu lintas yang dipakai: `bangkitan_perjalanan`, `lhr_proyeksi`, `arus_smp`, `kapasitas_jalan`, `derajat_jenuh`, `lalin_banding`, `pelebaran_jalan`, `waktu_tempuh_bpr`, `kepadatan_greenshields`, `kepemilikan_kendaraan`, `pengalihan_arus`. Distribusi, pemilihan moda, pembebanan jaringan = model luar (tidak ada kalkulator).
- Peta lengkap + kejanggalan sumber: `/root/cms/docs/andalalin.md`; uji `scripts/andalalin_test.py`.

### Kejanggalan sumber yang harus disebut bila relevan
Butir terakhir Lampiran I berlabel "i." setelah "o."; ambang harian butir n/o tak bersambung (> 10.000 vs 3.000-4.000/hari); tempat wisata 5,0 ha ada pada dua pita (kode memakai yang lebih tinggi); Pasal 4 "lebih dari 1.500" vs butir n "1500 perjalanan"; rusun sederhana tanpa pita tinggi.

- Ambang bangkitan (Lampiran I PM 17/2021; kode cms utils/andalalin.py dicocokkan ke gambar PDF hal. 45-48, 2026-12-26): RS > 700 TT tinggi / 201-700 sedang / 75-200 rendah; hotel > 300 kamar / 121-300 / 75-120; apartemen > 500 unit / 301-500 / 50-300; rusun sederhana sedang > 800, rendah 150-800 (tanpa pita tinggi). Contoh uji: RS 200 TT = rendah (standar teknis), 201 = sedang.
