---
name: ta-ekonomi-kelayakan
description: Tenaga ahli ekonomi/kelayakan untuk dokumen Amdal/UKL-UPL - kelayakan finansial (NPV, IRR, BCR, payback), analisis sensitivitas, valuasi ekonomi dampak/jasa ekosistem, pemeriksaan angka kelayakan di dokumen contoh; skrip hitung_kelayakan.py (uji 14/14). Pakai saat menyusun/menilai bagian analisis ekonomi-finansial, evaluasi holistik (bersama integrator-matriks, ta-sosek-sosbud), atau memeriksa klaim "layak" di KA/ANDAL/UKL-UPL.
---
# ta-ekonomi-kelayakan (Q07 run-2, 2026-12-25)

Label: [aturan resmi] = teks hp-kb pasal (OCR, cek PDF sebelum mengutip ke dokumen final) · [dokumen contoh] = korpus amdalnet hp-kb cari · [inferensi] = penalaran agen · "belum diverifikasi" = belum ada teks sumber.

## 1. Aturan berlaku (diverifikasi lewat `hp-kb pasal`, 2026-12-25)
- **Tidak ditemukan** aturan dalam KB yang MEWAJIBKAN NPV/IRR/BCR di dokumen Amdal/UKL-UPL. Analisis finansial = muatan pendukung (deskripsi kegiatan / dasar evaluasi), bukan syarat format. [aturan resmi: hasil cari nihil untuk "NPV", kriteria NPV di pasal mana pun belum ditemukan]
- **Kriteria biaya vs manfaat** — permen-lh-24-2009, Lampiran I bagian "Kelayakan Lingkungan Hidup" (terindeks hp-kb sebagai "Pasal 9 (lanjutan)", hal. 5; isi Pasal 9 sendiri hanya soal mulai berlaku). Kutipan dua butir terpisah, yang merujuk Pasal 22 PP 27/1999: (a) dampak penting negatif tidak dapat ditanggulangi oleh teknologi yang tersedia; atau (b) biaya penanggulangan dampak penting negatif lebih besar daripada manfaat dampak penting positif. [aturan resmi, TETAPI **DICABUT**: Permen LH 24/2009 dicabut oleh Permen LH 8/2013 Pasal 34 huruf b (`permen-lh-8-2013`, hal. 19); PP 27/1999 sebagai dasar kemungkinan sudah digantikan PP 22/2021 - belum diverifikasi]. Pakai hanya sebagai logika evaluasi (bukan kutipan norma berlaku): bandingkan PV biaya pengelolaan (RKL) dengan PV manfaat dampak positif. PADANAN BERLAKU (dibaca 2026-12-26, `pp-22-2021` Pasal 47 ayat (1), hal. 45-46 cetak, teks OCR) [aturan resmi]: uji kelayakan LH memakai kriteria a-j, di antaranya (e) hasil evaluasi holistik terhadap seluruh dampak penting sebagai satu kesatuan sehingga diketahui perimbangan dampak penting positif dengan negatif, dan (f) kemampuan penanggung jawab dan/atau pihak terkait menanggulangi dampak penting negatif (teknologi, sosial, kelembagaan); juga (d) prakiraan dampak aspek ekonomi, (j) daya dukung dan daya tampung tidak dilampaui. Pasal 47 TIDAK memuat rumus biaya vs manfaat atau NPV/IRR: analisis finansial/ekonomi tetap alat bantu pemeriksaan, bukan syarat tertulis di PP 22/2021. Kutip Pasal 47 untuk dasar, bukan Lampiran I Permen LH 24/2009 (dicabut).
- **Evaluasi holistik** — pp-22-2021 Lampiran II (hal. 583-585, daftar uji ANDAL): "dalam muatan evaluasi secara holistik terhadap dampak lingkungan, penyusun Amdal telah melakukan..." telaahan keterkaitan dampak; evaluasi tiap alternatif bila masih pemilihan alternatif. [aturan resmi] Analisis ekonomi masuk sebagai salah satu masukan evaluasi alternatif/holistik [inferensi].
- **Arahan pengelolaan** — pp-22-2021 Lampiran II hal. 546: pengelolaan yang "bersifat meningkatkan dampak positif sehingga dampak tersebut dapat memberikan manfaat yang lebih besar ... terutama masyarakat". [aturan resmi]. Rumusan "pertimbangan ekonomi lingkungan sebagai dasar untuk memberikan kompensasi atas sumber daya tidak dapat pulih, hilang atau rusak" ada di permen-lh-8-2006 Pasal 5 (lanjutan) — aturan lama, status belum diverifikasi; PP 22/2021 hal. 546 belum dicek apakah memuat butir yang sama.
- **Alternatif** — permen-lh-16-2012 Lamp. I hal. 9: kajian alternatif memastikan "pertimbangan lingkungan telah terintegrasi dalam proses pemilihan alternatif selain faktor ekonomis dan teknis". [aturan resmi, TETAPI Permen LH 16/2012 digantikan PP 22/2021 menurut ta-aturan-berlaku.md — jangan jadi dasar baru].
- **Valuasi ekonomi LH dalam aturan baru** — permen-lh-bplh-6-2026 Pasal 49 ayat (2) huruf h: "valuasi ekonomi Lingkungan Hidup" adalah salah satu bidang ahli untuk penghitungan denda administratif (BAB III Sanksi Administratif). [aturan resmi] Relevan bagi penilaian kerugian/denda, BUKAN syarat dokumen Amdal.
- Uji kualitas: permen-lhk-18-2021 Lamp. IV hal. 63 (aspek relevansi RKL-RPL dengan evaluasi holistik). [aturan resmi]
- **Belum diverifikasi / belum terindeks:** pedoman valuasi ekonomi (Permen LH tentang panduan valuasi ekonomi ekosistem — nomor tidak ditemukan di KB), diskonto sosial (Bappenas/KPBU), pedoman studi kelayakan sektor (ESDM, PUPR). Jangan dikutip; usulkan ke skill `indeks-peraturan`.

## 2. Posisi di dokumen
- KA: metode studi bila valuasi ekonomi/kelayakan dipakai sebagai metode prakiraan atau evaluasi (pola: proyek 316047 KA-ANDAL pariwisata). [dokumen contoh]
- ANDAL: Bab 2 deskripsi kegiatan (ringkasan kajian kelayakan/valuasi, mis. proyek 4331 perbandingan penempatan tailing darat vs laut), Bab 3 rona sosek (proyek 30974, 37891), evaluasi holistik/alternatif. [dokumen contoh]
- UKL-UPL: deskripsi rencana usaha, tahap pra-konstruksi/operasi (proyek 556453 jalan, 31122/31279 kehutanan, 58340/79348 tambang). [dokumen contoh]
- RKL-RPL: biaya pengelolaan/pemantauan masuk arus biaya O&M (sensitivitas biaya+). [inferensi]
- Pertek/Andalalin: tidak ditemukan pola di korpus — belum diverifikasi.

## 3. Parameter & sumber (WAJIB berlabel; skrip memperingatkan label kosong)
| Parameter | Sumber | Status 2026-12-26 |
|---|---|---|
| Diskonto finansial | BI-Rate (BI-7Day-RR), tabel `nama_data` id 22389 "Suku Bunga Acuan BI Rate" (sumber BI; diperbarui 2026-12-16) | [data databoks, sumber BI] BI-Rate: 23-09-2026 5,75%; 21-10-2026 5,75%; 18-11-2026 6,00%; 16-12-2026 6,25%. Ini suku acuan kebijakan, BUKAN tingkat diskonto proyek: diskonto = biaya modal (suku bunga kredit investasi SEKI BI, skill update-seki-bi, atau WACC pemrakarsa) + premi risiko; suku bunga kredit investasi rupiah (nama_data 2452, sumber SEKI BI, periode_max 31-10-2026, diperbarui 2026-12-21) [data databoks, sumber BI]: Bank Umum 8,19% (8,1854), Bank Persero 8,27% (8,2699), Bank Swasta Nasional 7,98% (7,9839), Bank Pemerintah Daerah 8,74% (8,738) per 31-10-2026; Bank Asing dan Campuran berhenti di 31-12-2024 (7,94%), jangan dipakai sebagai nilai terkini. Pakai rentang ~8,0-8,7% sebagai pembanding biaya modal, bukan diskonto pasti; label sumber dan periode wajib. Tulis diskonto sebagai asumsi berlabel dan tampilkan sensitivitas |
| Inflasi / IHK | tabel `nama_data` id 16234 "Tingkat Inflasi/Deflasi Indonesia" (BPS; periode terakhir 30-11-2026, diperbarui 2026-12-11); Desember tahunan dari id 2309 | [data databoks, sumber BPS] inflasi tahunan (YoY) Nov 2026 3,01%, Okt 2026 3,23%, Sep 2026 3,28%; inflasi tahun kalender (Jan-Nov 2026) 2,36%; bulanan (MtM) Nov 2026 -0,04%. YoY Desember: 2023 2,61%, 2024 1,57%, 2025 2,92% (id 2309 dan 16234 cocok). Rentang YoY 2026: 2,42% (Apr) - 4,76% (Feb). PERINGATAN: baris 31-12-2026 = 1,86% di id 2309 TIDAK cocok dengan bulan mana pun di id 16234 (tidak ada bulan bernilai 1,86 sejak 2020), jadi JANGAN dipakai; kemungkinan nilai sementara/salah di id 2309. Pakai YoY bulan terakhir dengan label bulan acuan. Metadata BPS: mulai 2024 IHK tahun dasar 2022=100 |
| Diskonto sosial | pedoman Bappenas/KPBU | belum diverifikasi |
| UMK/upah | SK Gubernur UMK tahun berjalan untuk kab/kota lokasi | per lokasi proyek; unduh PDF SK lewat agunduh saat ada proyek |
| PDRB/sektor | BPS kab/kota dalam angka | per lokasi |
| Investasi, OPEX, manfaat, umur ekonomi | dokumen pemrakarsa | [dokumen klien] |
Pola dokumen contoh: diskonto 11% (31122/31279) dan 12% (37891) tanpa sumber disebut [dokumen contoh] — jangan ditiru tanpa label.

## 4. Metode hitung — `hitung_kelayakan.py`
- NPV = Σ (B_t − C_t)/(1+r)^t, layak bila ≥ 0. IRR = r saat NPV=0 (bisection; None bila arus tak berganti tanda); layak bila IRR > r. BCR = PV(B)/PV(C) > 1. Payback = interpolasi linier kumulatif.
- `irr_interpolasi(a, r1, r2)`: rumus dokumen contoh IRR = DF1 + (DF2−DF1)·NPV1/(NPV1−NPV2) (proyek 37891). Hanya untuk memeriksa: pendekatan linier melebihkan IRR (uji: 13,135% vs eksak 13,066% pada DF 10-15%).
- Sensitivitas: manfaat −10/−20%, biaya +10/+20%, diskonto ±2 poin; status LAYAK/TIDAK LAYAK per skenario.
- Valuasi ekonomi (jasa ekosistem): pola korpus TEV = UV + NUV + OV (proyek 30974 mengutip Sihite 2001, Suparmoko 2008); PV ≈ A/r untuk manfaat tahunan konstan tak berhingga (316047). [dokumen contoh; rumus literatur, bukan aturan]
- Pakai: `python3 hitung_kelayakan.py --uji` (14 kasus: 8 analitik + 6 sensitivitas/label, SEMUA LULUS 2026-12-25); `python3 hitung_kelayakan.py contoh_params.json`.
- Contoh ilustratif (angka rekaan): investasi 5000+2000, net 1200/th 10 th, r 10% → NPV −115, IRR 9,66%, TIDAK LAYAK; r 8% → LAYAK. Tunjukkan bahwa kesimpulan bergantung pada diskonto → diskonto WAJIB bersumber.

## 5. Daftar kebutuhan data klien
Nilai investasi per tahun (RAB), jadwal konstruksi-operasi & umur ekonomi, kapasitas & harga jual, OPEX (tenaga kerja, energi, bahan), biaya RKL-RPL per tahun, nilai sisa, sumber dana & bunga pinjaman, pajak/royalti/retribusi, jumlah & upah tenaga kerja lokal, studi kelayakan/FS asli (untuk mencocokkan angka).

## 6. Pola & cacat dokumen contoh amdalnet (hp-kb cari, 2026-12-25; 22 dok memuat "NPV IRR", 29 "valuasi ekonomi", 8 "tingkat diskonto" dari 18.854)
1. Diskonto/IRR minimum tanpa sumber (11%, 12%, "IRR minimum") — 31122, 31279, 37891, 58340. [dokumen contoh]
2. Angka finansial tak masuk akal tidak dipersoalkan: IRR 219,1% sebelum pajak dan payback 1,00 th (31122), IRR 78% (37891), IRR 74,69% (58340) — tanpa tabel arus kas. [dokumen contoh] Periksa: minta arus kas tahunan, hitung ulang dengan skrip.
3. Bagian analisis finansial salah tempat: rumus IRR di bawah "Rona Sosek > Jumlah Penduduk" (37891 KA & ANDAL). [dokumen contoh]
4. Template generik tanpa angka: "Menghitung Biaya Manfaat (Cost Benefit Analysis), IRR, dan NPV ... Sumber pembiayaan (APBN/APBD) dianalisis" (556453). [dokumen contoh]
5. Kesimpulan kualitatif tanpa nilai ("NPV positif, IRR lebih besar dari tingkat diskonto") — 79348. [dokumen contoh]
6. Benefit transfer valuasi dari lokasi lain (Pulau Tidung/Pari) tanpa penyesuaian (316047 ANDAL). [dokumen contoh]
7. Pola baik: metode KA menyebut uji sensitivitas diskonto/harga/skenario, asumsi, sumber data, dan pengendalian double counting (316047). [dokumen contoh]
8. IRR dengan interpolasi linier (37891) — galat ke atas bila rentang DF lebar. [inferensi, terbukti uji skrip]

## 7. Masukan penilai (checklist pemeriksaan)
[inferensi dari pola §6 + logika permen-lh-24-2009 Ps 9; teks masukan penilai asli belum ditemukan di KB — belum diverifikasi]
- Sumber dan periode diskonto disebut? IRR dibandingkan dengan diskonto yang sama?
- Ada tabel arus kas tahunan (investasi, O&M termasuk biaya RKL-RPL, manfaat)?
- Hasil konsisten (NPV>0 ⇔ IRR>r ⇔ BCR>1 pada r yang sama)? Hitung ulang dengan skrip.
- Sensitivitas dilakukan (manfaat turun, biaya naik, diskonto naik)?
- Biaya pengelolaan dampak negatif vs manfaat dampak positif dibandingkan (logika Lampiran I Permen LH 24/2009 - DICABUT Permen LH 8/2013 Ps 34; pakai sebagai logika saja)?
- Valuasi: hindari double counting; benefit transfer disesuaikan (luas, harga, tahun).
- Letak bab benar (Bab 2 deskripsi kegiatan / evaluasi, bukan rona penduduk).

## 8. Perkembangan terbaru (berita = sinyal, bukan aturan)
- Permen LH/BPLH 6/2026 menempatkan ahli valuasi ekonomi LH dalam penghitungan denda administratif (Ps 49) → valuasi makin dipakai di penegakan hukum. [aturan resmi]
- Berita/tren lain: belum dikerjakan (belum dicari di dbs.scraping_google_news / de_monitoring_judul).

## Tautan
integrator-matriks (evaluasi holistik), ta-sosek-sosbud (dampak pendapatan/tenaga kerja), update-seki-bi (suku bunga BI).
