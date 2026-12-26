# MULAI DARI SINI (serah-terima antar sesi) - diperbarui 2026-12-26 malam

Dokumen ini untuk sesi Claude baru di HP yang melanjutkan proyek skill TA Amdal + agen malam. Baca ini dulu (5 menit), lalu kerjakan butir di bagian 4. Ringkasan sesi panjang ada di `catatan-sesi-skill-ta.md` bagian 28; todo NAS: `hp-todo baca amdal/skill-ta-tindak-lanjut`.

## 1. Orientasi cepat (urutan baca)
1. Dokumen ini.
2. `hp-todo baca amdal/skill-ta-tindak-lanjut` (bagian "Pembaruan 2026-12-26" dan "Masih terbuka").
3. Dasbor http://localhost:8765 (tab Antrean = status tiap job; Cron = riwayat malam; Logs = log aktivitas). Mati bila proot ditutup: `/root/dash-malam/start.sh` (hanya restart dasbor, penjadwal di tmux `penjadwal` tidak ikut mati).
4. Aturan berlaku: `ta-aturan-berlaku.md`. Jangan mengutip aturan dari ingatan; selalu `hp-kb pasal ...` (butuh ultra nyala: `/root/wake-ultra`, ultra tidur otomatis).
5. Catatan per job: `/root/dash-malam/kerja-malam/catatan/<ID>/` (`progress.json` = status/NEXT; `run-NN.md` = apa yang dikerjakan; `qc-NN.md` = temuan QC). Protokol: `protokol-catatan-agen.md`.

## 2. Keadaan per 2026-12-26 malam
Skill yang SUDAH terpasang di `~/.claude/skills` (dikerjakan sesi user, bukan agen): `ta-ekonomi-kelayakan` (Q07), `ta-geoteknik` (Q08), `kebutuhan-data-klien` (Q09: RS, hotel, apartemen), `ta-lalin` diperbarui (Q13), `ta-geologi-tanah-tambang` diperbaiki. Salinan SKILL.md + skrip ada di repo cms `docs/skills-ta/` (commit bff3443; salinan manual, bisa tertinggal).

| Job | Status dasbor | Inti yang masih terbuka |
|---|---|---|
| Q07 ekonomi-kelayakan | sebagian, QC SEBAGIAN, 69% | diskonto sosial (Bappenas/KPBU) belum dicari; bagian 6-8 SKILL belum diverifikasi ulang; kutipan PP 22/2021 Ps 47 dari OCR belum dicek ke gambar |
| Q08 geoteknik | sebagian, QC SEBAGIAN, 71% | `contoh-bab.md` (properti + bendungan) belum ditulis; SNI butuh berkas dari user; angka 1,6/1,5 Kepmen 1827 dari OCR |
| Q09 kebutuhan-data-klien | sebagian, QC SEBAGIAN, 83% | pita Andalalin RS bawah hanya dari kode cms; xlsx hotel/apartemen belum dibuat; apartemen: ketidakcocokan Lampiran I 41011 vs Lampiran II (lihat bagian 5) |
| Q13 ta-lalin | sebagian, QC SEBAGIAN, 80% | Lampiran I PM 17/2021 hal. 49 belum dibuka; PKJI/MKJI belum terverifikasi |
| Q04 aturan (ATR/BPN, LSD) | sebagian, QC SEBAGIAN, 80% | Kepmen 1589/2021 hal. 8-10; UU 3/2020 Pasal 1 angka 25; Permen pengganti ATR/BPN 2/2024; moratorium. `uu-3-2020.pdf` dan `uu-3-2020-bpk.pdf` di `/root/agen-data/Q04/2026-12-25/` ternyata HTML (valid hanya `uu-3-2020-esdm.pdf`) |
| Q06 Permenkes 2/2023 | sebagian, 55% | MENUNGGU KEPUTUSAN USER: indeks ke kb.sqlite (5,4 GB, rebuild ~2,5 jam, agbackup menolak >200 MB) ya/tidak |
| Q17 agen berita | sebagian, 80% | judul bagian ka-amdal-konsultan; 60 URL redirect Google; bisnis.com 403; indeks putusan MK |
| Q02 Fase 0 | sebagian, TIDAK disetujui | login ulang claude di ultra-wsl (OAuth kedaluwarsa); kuota hanya dari /usage interaktif |
| Q01, Q03, Q05, Q16 | selesai | - |

Semua QC ulang hari ini = SEBAGIAN. Perbaikan isi pasca-QC sudah dilakukan, tetapi QC BELUM diulang setelahnya.

## 3. PERINGATAN: penjadwal otomatis malam hari
Penjadwal (tmux `penjadwal`, 22:00-04:00 WIB, anggaran USD 20 sejak 2026-12-26 atas permintaan user; sebelumnya USD 10) menjalankan semua job `disetujui` berstatus baru/perlu-ulang/sebagian/terputus, berurutan prioritas. Per 2026-12-26 21:20 WIB urutannya: Q07, Q08, Q13, Q17 (P1); Q04, Q11, Q12, Q15, S01, S03, S08, S09, S10 (P2); Q10 (M). **Q06 dan Q09 dicabut persetujuannya 2026-12-26 21:25 WIB atas permintaan user** (Q06 menunggu keputusan indeks Permenkes; Q09 dikerjakan manual); centang ulang di tab Antrean bila ingin agen mengerjakannya. Akibatnya:
- Job sebagian akan diulang oleh agen baru yang MEMBACA catatan terakhir (`progress.json` + `run-NN.md`, NEXT-nya). Catatan sesi user (Q07 run 3; Q08, Q09, Q13 run 2) sudah ditulis agar agen tidak mengulang yang selesai; kolom `kendala` di antrean ringkasannya.
- Q06 dan Q09 SUDAH dicabut persetujuannya (alasan: Q06 hanya akan mengulang "minta keputusan user"; Q09 sasarannya sudah tercapai manual), jadi tidak ikut jalan.
- Anggaran (dulu USD 10) habis terutama oleh job Q (malam 25->26: USD 9,10 untuk 7 job, tak ada yang lulus).
Sebelum jam 22:00, atau pagi setelahnya, cek tab Cron dan `catatan/<ID>/run-NN.md` terbaru; jangan menimpa pekerjaan agen tanpa membaca catatannya. Bila agen sudah mengubah skill, backupnya di `backup-manual/` dan NAS (lihat tab Logs).

## 4. Langkah yang disarankan (urut)
1. Lihat hasil malam: tab Cron -> riwayat; `catatan/<ID>/qc-NN.md` untuk job yang jalan. Catat job mana lulus/sebagian/ulang.
2. Minta user memutuskan: Q06 (indeks Permenkes), apartemen (bagian 5), SNI (berbayar), login ulang claude ultra-wsl (Q02), dan K1-K5/K7-K10 yang masih menggantung (tab Antrean -> Keputusan).
3. Kerjakan sisa job sesuai tabel bagian 2, mulai yang paling berguna untuk laporan nyata: Q13 hal. 49 dan PKJI; Q08 contoh bab; Q07 diskonto sosial.
4. Setelah perbaikan, jalankan QC ulang (bagian 6) dan perbarui antrean (pola di bagian 6) serta `progress.json`/`run-NN.md`.
5. Bila knowledge/skill berubah, salin ulang ke repo cms (`docs/knowledge-amdal/`, `docs/skills-ta/`) dan commit ke main (pola sebelumnya; user setuju) lalu perbarui todo NAS.

## 5. Keputusan/temuan yang jangan terlewat
- **Apartemen:** Lampiran I Permen LHK 4/2021 butir 41011 (Konstruksi Gedung Hunian): > 10.000 m2 Amdal, < 10.000 UKL-UPL, SPPL "-". Lampiran II bangunan gedung: >= 10.000 Amdal, 5.000-10.000 UKL-UPL, < 5.000 SPPL. Bertentangan untuk < 5.000 m2: jangan diputuskan sendiri; tampilkan kedua versi dan tanya DLH.
- **Kewenangan hotel/apartemen** = bupati/wali kota [inferensi]: kata hotel/apartemen/hunian tidak ada di Permen LH/BPLH 22/2025.
- **Data inflasi salah:** `nama_data` 2309 baris 31-12-2026 = 1,86 tidak cocok bulan mana pun; pakai id 16234. Todo: `diskusidata/inflasi-2309-baris-2026`. Jangan mengubah data tanpa backup + jurnal.
- **QC bisa keliru:** hari ini QC menyebut nomor pasal pencabutan KM 14/2006 seharusnya Pasal 8, padahal gambar PDF PM 96/2015 hal. 4 menunjukkan Pasal 7 (urutan teks OCR kacau). Sebaliknya catatan 'batas RS 200 vs 201' adalah temuan agen sendiri yang ternyata bukan bug (setara untuk tempat tidur bulat). Verifikasi temuan (QC maupun agen) ke sumber sebelum mengubah skill.
- **Permen LH 24/2009 dicabut** Permen LH 8/2013 Ps 34 b; padanan PP 22/2021 Ps 47(1).
- Aturan keras skill: angka/pasal hanya dari teks KB/PDF/kode dan berlabel [aturan resmi]/[kode]/[dokumen contoh]/[inferensi]; yang belum dibaca = "belum diverifikasi"; tanpa nama/kontak pemrakarsa.

## 6. Teknis yang sering menjebak
- **ssh:** `ssh tdbscraping` dan `ssh minipc` lewat LAN (192.168.1.43). Jalur Tailscale tidak terjangkau dari HP (26 Des). Kadang "banner exchange timeout" dan pulih sendiri; coba lagi. Query kolom lebar tabel data lambat: ambil kolom sempit, latar belakang.
- **kb.sqlite:** di container `cms-chp-app` di ultra-wsl, baca saja: `ssh ultra-wsl 'docker exec -i cms-chp-app python -' < skrip.py` (path `/data/tpl/kb/kb.sqlite`, buka `mode=ro`). Tabel `docs(id,pid,tipe,keluarga,kegiatan,name,n_chunk)`, `chunks(doc,teks)`.
- **hp-ocr bentrok port 8765** dengan dasbor; baca PNG langsung dengan alat Read.
- **Teks aturan lokal:** `/root/regulasi/txt/<slug>.txt` dan `/root/regulasi/pdf/` (gambar halaman: `fitz` di `/root/venv/bin/python`).
- **aglog:** tiap perubahan file/skill wajib `aglog` dengan env `JOB RUN AGEN ROLE MODEL` (mis. `JOB=Q07 RUN=3 AGEN=sesi-user ROLE=kerja MODEL=sonnet-5-5`), backup dulu ke `backup-manual/`. Tanpa JOB/RUN, `qc_cek.py` menandai "URL tanpa log" / "tak-dikenal".
- **Pola memperbarui antrean:** salin `antrean.json` ke `.bak-...`, ubah lewat python (tulis `.tmp` lalu `os.replace`, `chmod 600`), isi `kendala`, `catatan_user`, `diperbarui_manual`; lalu `aglog`. Jangan mengubah `disetujui` tanpa diminta user.
- **QC manual:** skrip yang berhasil dipakai 2026-12-26 ada di `/root/dash-malam/manual/` (lihat README di sana).
- **xlsx kebutuhan data:** generator `/root/.claude/skills/kebutuhan-data-klien/buat_xlsx_rs.py <keluaran.xlsx>` (RS 200 TT; ubah isi untuk hotel/apartemen). Berkas jadi: `/sdcard/Download/kebutuhan-data-RS-200TT.xlsx`.
- Jangan menjalankan docker/python proyek data-team di HP; jangan menampilkan atau mengirim berkas kredensial HP.
