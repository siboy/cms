# Rencana: mode penulisan hybrid — Blok ⇄ Office online (OnlyOffice) per bagian

Status: **Fase 0-3 selesai & terpasang di tenant cms (2026-11-28); DS bersama `office-shared` + rute `office.sdrive.team`; uji browser/WebSocket belum — daftar TODO terkini di PROGRESS.md §8** — lihat bagian 11. Semula rencana tanpa kode. Disusun 2026-11-28 dari pembacaan kode komit `a7ef85b`. Kerangka editor saat ini: lihat `docs/penulisan-blok.md`.

## 1. Jawaban singkat: bisa, dengan satu syarat
- **Bisa**: satu orang menyunting lewat editor blok (bab lain), orang lain menyunting **satu bagian (H1 atau heading mana pun + seluruh sub-heading di bawahnya)** lewat OnlyOffice. Kedua cara bekerja di dokumen yang sama dan hasilnya tetap blok di database (komentar, PIC, riwayat, ekspor DOCX tetap jalan).
- **Syarat**: satu bagian hanya dipegang **satu mesin pada satu waktu** ("check-out" per bagian). Bagian yang sedang di Office terkunci utk editor blok (baca-saja), dan sebaliknya. Di dalam satu bagian yang di-check-out, beberapa orang **boleh menyunting bersamaan lewat OnlyOffice sendiri** (co-editing bawaan OnlyOffice).
- **Tidak aman tanpa syarat itu**: menyunting bagian yang SAMA di dua mesin sekaligus butuh penggabungan 3 arah (base/Office/blok) — bisa, tapi rumit dan berisiko; ditaruh sebagai fase opsional (§8, Fase 4).
- Ini **tidak membatalkan** keputusan lama di `PROGRESS.md` (OnlyOffice ditolak sebagai mesin utama karena batas koneksi + hilangnya model blok/AI). Di sini blok tetap **sumber kebenaran**; Office hanya "lensa sementara" atas satu bagian.

## 2. Parameter yang bisa di-switch
| Lapis | Nama | Nilai | Fungsi |
|---|---|---|---|
| Platform/tenant | env `CMS_EDIT_BLOCKS` | `1` (bawaan) / `0` | editor blok boleh dipakai di tenant ini |
| Platform/tenant | env `CMS_EDIT_OFFICE` + modul `office_edit` (`utils/modules.py`, terkunci bawaan, dibuka operator di cmspanel) | `0` (bawaan) / `1` | fitur Office tersedia |
| Platform/tenant | `CMS_OFFICE_URL`, `CMS_OFFICE_JWT_SECRET` | alamat Document Server (jaringan internal), rahasia JWT | koneksi OnlyOffice |
| Dokumen | meta `edit_mode` (via `PATCH /docs/<id>/meta`, izin `outline_manage`; tambah ke daftar kunci di `api.py:361`) | `blocks` (bawaan) / `hybrid` / `office` | mode per laporan |

Kombinasi:
| Blok | Office | Perilaku |
|---|---|---|
| 1 | 0 | **Seperti sekarang** (tanpa perubahan) |
| 1 | 1 | **Hybrid**: tombol "✏️ Edit di Office" muncul per heading; blok tetap bisa |
| 0 | 1 | **Office-only**: tombol edit blok disembunyikan/ditolak server; menulis HANYA lewat check-out Office. Outline, PIC, DONE, komentar, jurnal, ekspor tetap jalan |
| 0 | 0 | tidak valid (ditolak saat menyimpan setelan) |
Titik gating tunggal: `auth.can_edit()` (sudah dipakai semua rute tulis lewat `guard()`) + flag `can_edit` di `GET /blocks`. Satu fungsi baru `edit_engine_allows_blocks(doc)` dipanggil di sana.

## 3. Arsitektur
```
 Editor blok (UI sekarang)            Check-out per bagian               OnlyOffice Document Server
 ───────────────────────────          ─────────────────────────          ──────────────────────────
 edit blok bab lain  ─────┐           POST /sections/<heading>/checkout
                          │             1. cek izin: can_edit SEMUA blok subtree (PIC/berhak)
 blok DB (kebenaran) ◄────┼──────────   2. cek tak ada lock blok lain / check-out bertumpuk
                          │             3. kunci RENTANG seq (Redis) -> blok subtree baca-saja
                          │             4. simpan BASE (id, versi, hash tiap blok)
                          │             5. bangun fragmen .docx (docx_build.build_docx)  ──►  buka di editor
                          │                                                                    (co-editing bawaan)
                          │           callback DS (status 2/6, JWT)  ◄───────────────────  simpan
                          │             6. unduh .docx -> docx_blocks.extract
                          └──────────   7. MERGE ATOMIK: sejajarkan dgn BASE, pertahankan id blok,
                                           1 transaksi + jurnal + riwayat + event realtime
                                        8. lepas kunci rentang (atau tetap, bila user lanjut)
```
Titik sambung di kode yang ada:
- Ekspor parsial: `docx_build.build_docx(blocks, assets, meta, out_path)` sudah menerima **daftar blok** → cukup beri subtree. Perlu opsi baru: offset penomoran heading/caption (`compute_labels` menghitung dari awal daftar), tanpa sampul/TOC, tata letak halaman sama.
- Impor: `docx_blocks.extract(path, media)` sudah ada (menerima tracked changes, kotak teks, tabel merge, gambar dedup sha1). Perlu mode "fragmen": paksa semua blok ke `part` bagian itu (sekarang `_postprocess` menebak cover/front/body dari heading bernomor pertama).
- Kunci: `BlockStore._check_lock` hanya cek lock per-blok; tambah pemeriksaan **rentang seq** (satu key Redis per check-out: `{doc, seq_from, seq_to, user}`) di `_mutate_in`, `_move_in`, `insert_block`, `delete_blocks`. Rentang, bukan 1 key per blok → murah utk ribuan blok dan sekaligus menutup celah "sisip blok di dalam bagian terkunci" (insert sekarang tak memeriksa lock).
- Atomik: pola `_mutate_in` + satu `_tx` (sama dgn perbaikan `_move_many`/`delete_blocks`).
- Realtime/jurnal: `emit(... force_global=True)`, `jn.record` (jenis baru `office_merge`).

## 4. Algoritma merge (inti risiko)
Input: BASE (blok subtree saat check-out), HASIL (blok hasil `extract` fragmen). Tujuan: **id blok yang tak berubah tetap sama** supaya komentar, penugasan PIC pada heading/tabel/gambar, status DONE, dan riwayat tidak hilang.
1. Kunci kesamaan per blok: `(kind, level, plain-text ternormalisasi)`; tabel: bentuk (baris×kolom) + hash sel; gambar: sha1 aset.
2. `difflib.SequenceMatcher` atas urutan kunci → blok **sama** = id dipertahankan (tanpa versi baru); **diganti** (teks mirip ≥ ~0,6) = blok yang sama diedit (`_mutate_in` + snapshot riwayat "office"); **baru** = `insert` blok baru; **hilang** = `delete` (soft, bisa dipulihkan).
3. Blok yang tak punya padanan di Office dan harus bertahan: `data.hidden`, blok `note` petunjuk (`template_guide`), blok yang disembunyikan ekspor → **dipin**: tak disentuh dan dipasang kembali tepat setelah pendahulunya yang masih ada.
4. Atribut CMS (`data.section_done`, `tools`, `tbl`, `orig_label`, `numbered`) dibawa dari blok BASE yang cocok; nomor heading/caption otomatis dibuang (dihitung ulang oleh builder).
5. Tabel "mode form" (long-form): bentuk tak berubah → pertahankan `data.long`; berubah → turun ke grid (diberi catatan di laporan merge).
6. Semua langkah 2–5 dalam **satu transaksi**; gagal di tengah = tak ada yang berubah (check-out tetap, unduhan hasil tersedia).
7. Keluaran: laporan ringkas (n sama / n diubah / n baru / n dihapus / peringatan) → muncul ke pengguna + jurnal; **Urungkan** satu klik = pulihkan semuanya (pakai riwayat blok + daftar id).

## 5. Fidelity — apa yang hilang bila disunting di Office
Model blok hanya mengenal: tebal, miring, garis-bawah, superskrip, subskrip, tautan; tabel grid; gambar; daftar. Maka di Office:
- Gaya lain (font/warna/ukuran khusus, kotak teks, footnote, bidang kompleks) **dinormalkan/hilang** saat merge. Dicegah sebisanya lewat konfigurasi editor: `permissions.review=false` (tanpa track-changes), `customization.comments=false` (komentar Word tak dipakai; komentar tetap di CMS), toolbar disederhanakan.
- Pengguna diberi tahu di dialog check-out ("Format lanjutan tidak dipertahankan").
- **Fase 0 mengukur ini pada dokumen nyata sebelum investasi besar.**

## 6. Hal teknis OnlyOffice
- **Document Server Community**: self-host (AGPL), Docker, kira-kira 2–4 GB RAM; batas **~20 koneksi sunting bersamaan** per server (alasan ditolak sebagai mesin utama; di hybrid hanya penyunting Office yang menghitung, bukan pembaca/penulis blok). Verifikasi angka & lisensi pada versi yang dipasang.
- Jalur data: browser ⇄ DS (WebSocket, lewat nginx/Cloudflare Tunnel: pastikan WS lolos) ; DS ⇄ app (unduh fragmen & callback) lewat jaringan Docker internal, tertandatangani **JWT** (rahasia hanya di env app & DS). `document.key` unik per check-out + revisi.
- Callback status: 1 (sedang diedit), 2 (siap simpan, semua tutup), 6 (force-save), 4 (tutup tanpa perubahan), 3/7 (galat) → hanya 2/6 memicu merge. Tombol "Simpan ke dokumen" = perintah *forcesave* ke Command Service lalu merge.
- Isolasi multi-tenant: DS berada di jaringan internal; tiap tenant memberi token JWT per-dokumen; berkas fragmen di `/data/office/<doc>/<checkout>.docx` (ikut backup restic yang ada). Mulai dgn **satu DS bersama** di ultra-WSL; pisah per tenant bila perlu.
- Seluler (APK): tetap editor blok (Office web di WebView belum diandalkan).
- DS mati/tak terjangkau → modul "office_edit" otomatis tak aktif utk dokumen baru; check-out yang berjalan tetap bisa diselesaikan lewat unduh/unggah (jalur manual di Fase 1).

## 7. Skenario konkret
1. **Ani** (PIC BAB 3) menulis lewat blok; **Budi** (PIC BAB 4) klik "Edit di Office" pada H1 BAB 4 → BAB 4 + semua sub-headingnya jadi satu berkas, bab lain tetap bebas. Ani dan Budi tak saling mengganggu. ✔
2. **Budi + Cici** membuka BAB 4 bersamaan di OnlyOffice → co-editing bawaan OnlyOffice. ✔
3. **Dedi** (editor blok) mencoba mengubah paragraf di BAB 4 → ditolak: "Bagian ini sedang diedit di Office oleh Budi, Cici" (read-only di UI, 423 di API). ✔
4. Budi klik **Simpan ke dokumen** → merge → BAB 4 di editor blok ter-update real-time (event global), komentar yang menempel di paragraf yang tak berubah tetap ada, jurnal mencatat "Office: 12 diubah, 3 baru, 1 dihapus" + bisa Urungkan. ✔
5. Admin ingin menyunting BAB 4 padahal di-check-out → bisa "ambil alih" (membatalkan check-out; hasil Office terakhir diselamatkan sebagai berkas unduhan). ✔

## 8. Fase pengerjaan (estimasi kasar, 1 orang)
| Fase | Isi | Estimasi | Bukti selesai |
|---|---|---|---|
| **0 — Spike** | (a) *Round-trip tanpa Office*: ekspor subtree → `extract` → sejajarkan → ukur kehilangan pada 20–30 dokumen/bab nyata; (b) pasang DS uji, buka fragmen, terima callback JWT, ukur RAM, uji WS lewat tunnel | 1–2 hari | laporan fidelity + putusan go/no-go |
| **1 — Pondasi** | flag & meta `edit_mode`, modul `office_edit`, tabel `cms_section_checkout`, kunci rentang seq (+uji SQLite), API check-out/status/lepas/ambil-alih, banner & tombol di UI, event realtime. **Jalur manual**: "Unduh bagian → edit di Word → Unggah kembali" memakai mesin merge yang sama | 3–4 hari | uji SQLite: bagian terkunci menolak edit/sisip/pindah/hapus; mode `office`-only menolak edit blok |
| **2 — Mesin fragmen & merge** | ekspor parsial (offset penomoran), `extract` mode fragmen, aligner + terapan atomik, blok pin (hidden/petunjuk), tabel long, aset gambar, jurnal `office_merge` + urungkan | 4–5 hari | uji: round-trip tanpa perubahan = 0 blok berubah; edit kecil = hanya blok itu bertambah versi; komentar/PIC tetap |
| **3 — Integrasi OnlyOffice** | compose DS (jaringan internal, JWT), halaman editor `/office/<checkout>`, konfigurasi izin/kustomisasi, handler callback (status 1/2/3/4/6/7), forcesave, TTL & pembersihan check-out menggantung, peringatan fidelity | 3–4 hari | uji live di tenant demo: 2 penyunting Office + 1 penyunting blok di bab lain |
| **4 — Opsional** | sunting bersamaan di bagian yang SAMA: merge 3 arah (BASE/Office/blok sekarang) + daftar konflik; komentar Word → komentar CMS | 4–6 hari | hanya bila Fase 0–3 terbukti dipakai & dibutuhkan |
| **5 — Pengerasan** | uji beban (≥10 check-out), backup `/data/office`, dokumen/knowledge, rilis per tenant lewat modul | 2 hari | `blockfix`-style test suite + uji live bersih data |

Total inti (Fase 0–3 + 5): **± 2–3 minggu**.

## 9. Risiko & mitigasi
| Risiko | Mitigasi |
|---|---|
| Format Word hilang saat merge | Fase 0 mengukur; peringatan di UI; batasi fitur di editor; tampilkan laporan merge + Urungkan |
| Blok kehilangan identitas (komentar/PIC putus) | aligner mempertahankan id; heading dipasangkan dulu dgn teks+level; uji dgn komentar & PIC |
| Merge setengah jadi merusak dokumen | satu transaksi; gagal = tak berubah; berkas hasil tetap tersimpan |
| Check-out menggantung (user lupa) | TTL + heartbeat DS; kedaluwarsa → forcesave+merge jika berubah, atau lepas; admin bisa ambil alih |
| Batas ±20 koneksi CE | hanya penyunting Office yang dihitung; tampilkan sisa kuota; antre/ tolak sopan |
| Rahasia JWT/URL fragmen bocor | JWT wajib, URL fragmen sekali-pakai berumur pendek, DS tak terbuka ke internet langsung |
| Pembaruan struktur oleh Office (heading level diubah, bab baru) | merge mengizinkan heading di dalam subtree; heading yang naik ke level ≤ akar ditolak dgn pesan |
| Kompleksitas UI (dua cara menyunting) | satu tanda jelas "Sedang di Office oleh …"; default tetap blok; fitur tak muncul bila modul mati |

## 10. Keputusan (diputuskan user 2026-11-28: "setuju semua" = ikut saran)
1. **Sunting bersamaan di bagian yang SAMA (blok + Office): TIDAK dulu.** Check-out eksklusif per bagian; merge 3 arah (Fase 4) hanya bila kelak terbukti dibutuhkan.
2. **Normalisasi format Word: DITERIMA.** Hanya tebal/miring/garis-bawah/sup/sub/tautan/tabel/gambar/daftar yang dipertahankan; peringatan ditampilkan di dialog check-out.
3. **Level check-out: H1 dan H2.** (H3+ tidak ditawarkan tombol Office.)
4. **Hosting Document Server: ultra-WSL** (satu DS bersama, jaringan internal, JWT). Pisah per tenant bila perlu nanti.
5. **Mode office-only: nanti.** Mulai dengan hybrid; parameter `edit_mode=office` dan `CMS_EDIT_BLOCKS=0` disiapkan di model data tetapi tidak diaktifkan dulu.

Langkah berikutnya: mulai **Fase 0** (spike round-trip + DS uji), lalu laporkan hasil ukur fidelity sebelum lanjut Fase 1.

## 11. Status pengerjaan
**Fase 0 (selesai).** `scripts/office_spike_roundtrip.py`: 2 dokumen UKL-UPL nyata -> bagian H1/H2 diekspor lalu diimpor lagi: teks/tabel/gambar/judul identik; hilang hanya `page_break` di ujung bagian, dan item daftar bullet kembali sbg paragraf (extractor tak membaca `numPr` dari STYLE "List Bullet" -> perbaiki di Fase 2). DS OnlyOffice di ultra-WSL (`ds-test`, 127.0.0.1:8088, JWT): healthcheck OK, RAM idle ±650 MB, unduh fragmen + konversi OK dgn JWT, tanpa JWT ditolak. Belum teruji (butuh browser): WebSocket lewat Cloudflare Tunnel, callback status 2/6, forcesave.

**Fase 1 (selesai; tanpa OnlyOffice & tanpa merge).**
- `utils/blockstore.py`: tabel `cms_section_checkout` (juga di `scripts/init_schema.sql`; dibuat otomatis `CREATE IF NOT EXISTS` saat pertama dipakai, jadi tenant lama tak perlu migrasi manual); rentang disimpan sbg **id blok pertama/terakhir** (bukan seq, krn `_renumber` mengubah seq); `_check_range` dipanggil di `_mutate_in` (edit/hapus/pulihkan/atribut), `_move_in` (sumber) dan `_next_seq` (tujuan: sisip/pindah/gambar/tabel/page-break) -> semua jalur tulis tertutup, termasuk celah lama "sisip di bagian terkunci". `CheckoutError` (subclass `LockedError`) -> HTTP 423 `code:"checkout"`. `checkout_bypass(id)` (contextvar) disiapkan bagi mesin merge Fase 2. Hanya H1/H2; tumpang-tindih ditolak; kedaluwarsa (`expires_at`, 12 jam, `heartbeat`) otomatis tak mengunci.
- API (`cmsapp/api.py`): `GET/POST /docs/<id>/checkouts`, `DELETE /checkouts/<id>` (pemilik = `released`; `outline_manage` = `taken_over`), `POST /checkouts/<id>/heartbeat`, `GET /checkouts/<id>/download` (fragmen .docx; penomoran mulai dari 1 — offset = Fase 2); `PATCH /docs/<id>/meta {edit_mode: blocks|hybrid}` ('office' ditolak 400); `GET /blocks` menandai `checkout{id,by,title}` + `can_edit=false`. Event realtime `checkout` (global). Pembuat harus berhak mengedit semua heading/tabel/gambar/caption di subtree (PIC).
- Saklar: modul `office_edit` (terkunci bawaan, dibuka operator via `CMS_MODULES`), `CMS_EDIT_OFFICE` (bawaan `1`, hanya saklar darurat — **menyimpang dari rencana awal (bawaan 0)**: dua gerbang default-mati dianggap berlebihan), `CMS_EDIT_BLOCKS=0` mematikan editor blok lewat `auth.can_edit` (siap utk office-only; belum dipakai).
- UI (`cmsapp/ui/index.html`): tombol "✏️ Edit di Office…" di heading H1/H2 (bila modul aktif & berhak), dialog peringatan format, banner kuning + tombol "📂 Bagian di Office…" (unduh .docx / lepas / ambil alih), blok di rentang jadi baca-saja. **UI baru dicek sintaks saja, belum diuji di browser.**
- Uji: `scripts/office_checkout_test.py` (SQLite, 34 cek: edit/sisip/pindah/hapus ditolak di dalam, bebas di luar, tumpang-tindih, bypass, tahan renumber, lepas, kedaluwarsa) dan `scripts/office_checkout_api_test.py` (31 cek: modul terkunci, PIC, 423, can_edit, unduh, heartbeat, ambil alih, `CMS_EDIT_BLOCKS=0`). Uji lama `blockfix_test`, `journal_test`, `tablemodel_test`, `license_test` tetap lulus; `modules_test` (templates) & `panel_test` (katalog modul: grup 'Premium') gagal SEBELUM perubahan ini juga.

**Fase 2 (selesai; manual unduh -> sunting di Word -> unggah; OnlyOffice online = Fase 3).** Modul baru `utils/office_merge.py`:
- *Ekspor parsial* `export_fragment`: subtree check-out -> .docx; nomor heading/caption dihitung dari SELURUH dokumen (`docx_build.build_docx(..., label_blocks=)`), jadi "2.1" di Office = "2.1" di dokumen. **Blok pin** tak ikut diekspor & tak pernah disentuh merge: heading/blok hidden (+subtree), petunjuk template, penanda daftar otomatis/`skip_build`, `page_break` dan jenis lain di luar paragraf/heading/butir/caption/tabel/gambar/catatan.
- *Impor fragmen* `docx_blocks.extract(..., fragment=True)`: tanpa tebakan cover/front/body, section_break dibuang, butir bersarang dipulihkan dari indent. Perbaikan di extractor (juga berlaku impor biasa): daftar dikenali dari style "List Bullet/Number" (bukan hanya numPr paragraf), paragraf style `Caption` dikenali sbg caption.
- *Aligner* `plan_merge`: `difflib` atas kunci halus (jenis, level, teks bermarkup ternormalisasi; tabel = isi sel dgn padding baris pendek & header tak dibedakan tebalnya; gambar = sha1) -> sama / diubah / baru / hapus; blok yg diganti dipasangkan lewat DP kemiripan (>= 0,6, atau teks pendek yang utuh termuat dalam yang baru). Id blok yg sama TIDAK disentuh (versi tak naik; komentar/PIC/DONE/riwayat aman); atribut milik CMS (section_done, tools, tbl, orig_label, numbered, ...) dibawa dari blok lama. Menolak (422, tak ada yang berubah): heading akar hilang/ada isi di atasnya, heading selevel/lebih tinggi dari akar dibuat di dalam bagian, versi blok berubah di luar check-out.
- *Terapkan* `apply_merge`: SATU transaksi + `checkout_bypass`; blok baru disisipkan tepat setelah pendahulunya (di depan pin); hapus = soft; gambar baru lewat `_ingest_image_asset`; rentang/BASE check-out disegarkan (`keep=True` = check-out tetap jalan). Jurnal `office_merge` (`journal._apply` -> `BlockStore.office_revert`): urungkan/ulangi atomik, ditolak bila blok sudah diubah lagi atau bagian sedang di-check-out.
- API: `GET /checkouts/<id>/download` (fragmen baru), `POST /checkouts/<id>/upload` (multipart `file`; `?preview=1` = laporan saja; `?keep=1` = tetap check-out; pemilik saja). UI: dialog "Bagian di Office" kini punya "⬆ Unggah hasil…" (pratinjau jumlah sama/diubah/baru/dihapus -> gabungkan & selesai / tetap check-out). **UI masih hanya dicek sintaks, belum diuji di browser.**
- Terukur pada 2 dokumen UKL-UPL nyata (NAS): ekspor lalu gabung TANPA edit = 0 blok berubah/baru/dihapus (383 blok, 31 pin). Uji: `scripts/office_merge_test.py` (34 cek), `office_checkout_api_test.py` kini 41 cek.
- Batas yang diketahui: blok yang dipindah urutan di Office dianggap hapus+baru (id hilang); teks yang ditulis ulang total (<~60% mirip) = blok baru + blok lama dihapus (komentar blok lama tak ikut); format Word di luar tebal/miring/garis-bawah/sup/sub/tautan hilang; nomor otomatis heading dibuang berdasar label builder; caption diberi nomor ulang oleh Word saat field diperbarui (tak berpengaruh ke isi).
- Gagal sebelum perubahan ini juga: `modules_test`, `panel_test`, `tpl_extra_test` (katalog template/grup modul di lingkungan uji).

**Fase 3 (selesai di kode; uji sesi edit nyata butuh browser).**
- `utils/office_ds.py` (tanpa dependensi): JWT HS256, token tautan (terikat check-out+tujuan, berumur pendek), konfigurasi `DocsAPI.DocEditor` bertanda tangan JWT (review/komentar Word/chat dimatikan, forcesave aktif), Command Service (forcesave, drop), unduh hasil dgn host dikunci ke DS internal (anti-SSRF: hanya path+query dari `url` callback yang dipakai).
- `cmsapp/office_api.py`: `GET /api/checkouts/<id>/office-config` (pemilik/pengelola/PIC bagian; kuota `CMS_OFFICE_MAX`, bawaan 20), `GET /api/office/file/<id>?t=` (DS mengunduh fragmen; tanpa sesi login, dijaga token + JWT DS bila ada), `POST /api/office/callback/<id>?t=` (JWT DS wajib; status 1 = seen, **6 forcesave & 2 sesi ditutup = merge** lalu check-out TETAP aktif, 4 = tutup tanpa perubahan, 3/7 = galat dicatat; selalu dijawab `{error:0}` agar DS tak mengulang), `POST /checkouts/<id>/save` (forcesave + tunggu merge), `POST /checkouts/<id>/finish` (forcesave -> merge -> drop sesi -> status merged; 409 bila ada galat gabung kecuali `force`), `GET /checkouts/<id>/rescue` (berkas Office terakhir yang gagal digabung: DISELAMATKAN di `CMS_OFFICE_DIR/rescue`), penyapu `sweep()` dipanggil `cmsapp/worker.py` tiap 5 menit (kedaluwarsa: forcesave+merge dulu, drop, lalu `expired`).
- Kolom baru `cms_section_checkout`: `rev` (nomor sesi -> `document.key = co<id>-s<rev>`; naik tiap sesi ditutup), `mrev` (kendali konkurensi merge: callback ganda yg merencanakan dari BASE sama -> yg kedua dibatalkan), `seen_at`, `last_error`, `last_merge_at`.
- Halaman `/office/<id>` (`cmsapp/ui/office.html`; CSP khusus mengizinkan skrip/iframe/WebSocket ke `CMS_OFFICE_URL` saja): editor, Simpan ke dokumen, Selesai & lepas, heartbeat 2 mnt, forcesave otomatis tiap 5 mnt bila ada perubahan. Dialog "Bagian di Office" di editor blok punya tombol "🌐 Buka di OnlyOffice" bila `office_ready`.
- Konfigurasi per tenant (env): `CMS_OFFICE_URL` (alamat DS utk browser), `CMS_OFFICE_INTERNAL` (alamat DS dari app; bawaan = URL), `CMS_OFFICE_APP_URL` (alamat app dari DS), `CMS_OFFICE_JWT_SECRET` (sama dgn `JWT_SECRET` DS), `CMS_OFFICE_MAX`, `CMS_OFFICE_DIR`. Modul `office_edit` + `CMS_EDIT_OFFICE` tetap gerbangnya. DS: `docker run -e JWT_ENABLED=true -e JWT_SECRET=... onlyoffice/documentserver` (di jaringan yang sama dgn app tenant; bila DS menolak host privat tambahkan `ALLOW_PRIVATE_IP_ADDRESS=true`).
- Uji: `scripts/office_ds_test.py` (54 cek, DS TIRUAN lokal: JWT, token, kuota, semua status callback, SSRF, konkurensi, cadangan, simpan/selesai, ambil alih, penyapu). **Uji langsung ke DS asli** `scripts/office_ds_live_test.py` (dijalankan di jaringan docker ultra-WSL, 5 cek lulus): DS menarik fragmen dari rute `/api/office/file` memakai token + JWT (token salah -> DS gagal `-4`), hasil konversi terunduh via `office_ds.download`, Command Service menerima perintah bertanda tangan kita (forcesave kunci tak dikenal -> error 1, bukan error token).
- **Belum teruji (butuh browser/jaringan nyata):** sesi edit sungguhan (WebSocket lewat Cloudflare Tunnel/nginx), callback status 1/2/6 DARI DS ASLI, perilaku `drop` (DS membalas error 0 utk kunci tak dikenal — belum jelas apakah tanpa daftar `users` benar-benar mengeluarkan penyunting), tampilan halaman `/office/<id>` & dialog baru, penghitungan koneksi DS riil (batas CE ±20), RAM saat banyak penyunting, CSP `frame-ancestors` DS terhadap iframe dari origin tenant.
