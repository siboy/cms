# Penulisan laporan per blok (editor kolaboratif)

Disusun 2026-11-28 dari pembacaan kode, diperbarui setelah audit (komit 4b5908a; lihat Status audit). Diagram: ![alur edit](img/alur-edit-blok.svg) ![izin](img/alur-izin-blok.svg)

## Model
- `cms_blocks`: kind = heading(level 1-4) | paragraph | list_item | table | image | caption | note; urutan = `seq` DOUBLE (sisip = titik tengah, tanpa renumber).
- Outline = blok heading terurut (bukan struktur terpisah). Isi bagian = blok sampai heading berikutnya (`blocks_range`, `?chapter=`/`?heading=` di GET /docs/<id>/blocks, maks 500).
- Hapus = soft delete (`deleted_at`); hapus HEADING = hapus seluruh subtree (`delete_subtree`, satu transaksi). Riwayat tiap perubahan di `cms_block_history`. Teks = inline-markup `**b** __i__ ++u++ ^^sup^^ ~~sub~~ [t](url)`.
- Kode: `utils/blockstore.py` (BlockStore), `cmsapp/api.py` (REST+SSE), `cmsapp/auth.py` (izin), `cmsapp/realtime.py` (lock/Hub/presence), UI `cmsapp/ui/index.html` (`view()`, `edit()`, `subscribe()`).

## Alur edit satu blok
1. UI `POST /blocks/<id>/lock` -> `RedisLocks.acquire` (SET NX EX, TTL 15 mnt; heartbeat UI memperpanjang). Dipegang orang lain -> LockedError -> 423.
2. Editor contentEditable (atau teks mentah); draf localStorage tiap 3 dtk (`cmsdraft:`), dipangkas 7 hari. Ctrl+Enter simpan.
3. `PATCH /blocks/<id>` {text, version}; wajib header `X-CMS: 1` utk semua non-GET.
4. Server: login aktif -> `_doc_guard` (dokumen tak terlihat = 404, bukan 403) -> `auth.can_edit` (403) -> `BlockStore._mutate`: cek lock, cek versi (409 ConflictError), snapshot history, `version+1` (UPDATE ... WHERE version=?).
5. `emit()` publish Redis (log 500 event utk replay `Last-Event-ID`), catat activity + jurnal undo/redo (`jrec`/`jattr`).
6. Klien lain: SSE event block/lock/unlock/insert/delete/move/pic -> `refreshBlock` / `loadOutline` / `reloadSoon`.
7. `DELETE /blocks/<id>/lock`. Saat 409, draf lokal dipertahankan.

## Izin (dua lapis)
1. Izin fitur per grup, override per pengguna, grup `is_super` bypass (`auth.PERMISSIONS`): `block_edit_all`, `block_edit_assigned`, `doc_view_assigned_only`, `doc_view_all`,
   `chapter_create` (H1), `outline_manage` (endpoint /outline, /outline-move, /hidden, /generated; juga DELETE blok bertipe heading), `pic_assign`, `comment_write`, `doc_export`, `doc_share`, `template_use`, dst.
2. PIC per scope (`cms_assign`): scope `block:<id>` | `heading:<id>` | `h1:<id>` | `part:<x>`. `effective_pic` menelusuri kandidat berurutan (blok -> heading terdekat -> naik tiap level -> part);
   yang PERTAMA ada penugasan menang (override, bukan gabungan). Paragraf mewarisi dari heading terbuka terdekat. `pic_map` menghitung sekali per dokumen (bukan query per blok) -> field `can_edit` di GET /blocks.
   Status PIC `in_progress`/`done` (`cms_assign_status`); admin (`outline_manage`) boleh mengembalikan status PIC lain, tak boleh menandai done untuk orang lain.
- Data istimewa `hidden`/`generated`/`source` (`PROTECTED_DATA_KEYS`) hanya boleh diubah pemegang `outline_manage`: `api.check_protected_data` di PATCH & sisip (juga `part` sisip harus = part blok acuan), `restore_version(keep_protected=True)` di revert.
- Saklar `open_edit` (meta dokumen): pemegang `block_edit_assigned` boleh edit SEMUA blok dokumen itu.
- `doc_view_assigned_only`: heading/blok di luar tugas dibuang dari respons (`visible_headings_for_user`), galeri 403.
- Isolasi divisi: `can_view_doc` + `visible_doc_ids` (pengunggah / PIC / proyek yang diikuti).

## Fitur di sekitar blok
- Heading DONE (`data.section_done`, POST /blocks/<id>/section-done): `chapter_fill_progress` = % bab utk Gantt; bagian penuh bila DONE atau isi >= 1500 karakter, selain itu chars/1500.
- Hidden (`data.hidden`) = tak diekspor; utk heading seluruh subtree. Blok `note` dgn `data.source=template_guide` ("Petunjuk") tak diekspor kecuali opsi `export_guide`.
- Komentar per blok + bot panduan (`utils/blockbot.py`): pencarian deterministik tanpa LLM; pemicu '?', kata tanya, `@panduan`; `#manual` = diam; antrean Redis `cms:panduan:q` -> `cmsapp/worker.py`.
- Tombol 🧮 (`utils/tpl_tools.py`, pola judul -> alat; `GET /api/kd/tools`) -> `/data-desa?tool=&doc=&after=` -> sisip via API blok biasa (izin edit tetap berlaku). Modul terkunci (`CMS_MODULES`) menyembunyikan alat.
- Template `/templates` -> `create_document_from_outline`: heading kosong + petunjuk + tabel isian; izin `template_use`.
- Ekspor DOCX: `export.py` + `worker.py` (antrean), builder `utils/docx_build.py`, cache per fingerprint.

## Status audit 2026-11-28 (komit 4b5908a, deploy chp/cms/utama; uji live ca3078a)
DIPERBAIKI: (1) `move_subtree`/`move_blocks_after` atomik (`_move_many`, satu transaksi, lock diperiksa dulu; dulu bisa menyisakan blok di bab lain); (2) hapus heading ikut menghapus isinya, jurnal `delete` memuat `ids` (undo/redo satu transaksi); (3) DELETE heading butuh `outline_manage`, tombol Hapus heading di UI hanya utk pengelola outline + peringatan di dialog; (4) data istimewa dijaga (di atas); (5) `/shared/*` (blok + outline) disaring `filter_public` (hidden + petunjuk template) atas dokumen utuh.
BELUM (bug kecil): PATCH/DELETE tanpa `version` melewati cek konflik; `add_table` 500 bila `rows` berisi non-list; `DELETE /lock` selalu menyiarkan `unlock`; SSE tak disaring utk `doc_view_assigned_only` (id blok & nama pelaku, bukan isi).
Uji: `scripts/blockfix_test.py` (SQLite, 33 cek, jalan di mana saja) dan `scripts/blockfix_live_test.py` (26 cek di container tenant, `CMS_LIVE_TEST=1`, membersihkan data uji). Tanpa perbaikan, kode lama gagal di uji 1.

## Jebakan
- Lock disimpan di Redis, bukan DB (kolom locked_by hanya fallback SQLite). Redis mati = tak bisa edit.
- `_mutate_in(c, ...)` = satu blok di dalam transaksi pemanggil; operasi multi-blok WAJIB pakai itu (satu `_tx`), jangan memanggil `_mutate`/`move_block` berulang (tidak atomik).
- `can_edit` di UI hanyalah petunjuk; penegakan sebenarnya di `patch_block` dll. (cek `auth.can_edit` per rute).
- `doc_id` dari body (bukan path) tak dijangkau `_doc_guard` -> rute seperti `/admin/assign` harus cek `can_view_doc` sendiri.
- MySQL: `%` literal di SQL harus di-escape (`BlockStore._x`), sudah pernah jadi bug.
