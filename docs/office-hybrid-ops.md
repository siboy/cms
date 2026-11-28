# Runbook: Edit bagian laporan di Office online (OnlyOffice) — operasional

Rancangan & riwayat: `docs/rencana-office-hybrid.md`. Status/TODO: `PROGRESS.md` §8. Ringkas: satu bagian (H1/H2 + sub-bagian) di-**check-out**: editor blok menguncinya (baca-saja, 423), penyunting bekerja di OnlyOffice (co-editing bawaan DS) atau lewat unduh/unggah `.docx`; hasilnya **digabung atomik** ke blok (id yang tak berubah tak disentuh) dan bisa diurungkan.

## Komponen
| Apa | Di mana |
|---|---|
| DS bersama | container `office-shared` (`onlyoffice/documentserver`), 127.0.0.1:8894, batas RAM 3 GB, restart unless-stopped |
| Rute publik | `https://office.sdrive.team` -> hub nginx (`docker/hub/nginx.conf` blok `server office.*`) -> 127.0.0.1:8894. Wildcard `*.sdrive.team` Cloudflare sudah ke hub; TIDAK perlu Public Hostname. `office` dicadangkan di `utils/accounts.RESERVED` |
| Rahasia JWT | `<tenants>/_shared/office.env` (chmod 600) — **jangan di-cat/echo/commit**; sama dgn `JWT_SECRET` DS; disalin ke `.env` tiap tenant tersambung |
| Kode | `utils/blockstore.py` (check-out, kunci rentang), `utils/office_merge.py` (fragmen+aligner+merge), `utils/office_ds.py` + `cmsapp/office_api.py` (DS: config/file/callback/save/finish/rescue/sweep/perubahan), `cmsapp/ui/office.html` (+ dialog & panel di `index.html`) |
| Tabel | `cms_section_checkout`, `cms_office_merge` (dibuat/dimigrasi otomatis; juga di `scripts/init_schema.sql`) |

## Env per tenant (`.env`, diteruskan `docker/tenant.yml`)
`CMS_MODULES` += `office_edit` (operator) · `CMS_OFFICE_URL=https://office.sdrive.team` · `CMS_OFFICE_INTERNAL=http://onlyoffice` · `CMS_OFFICE_APP_URL=http://cms-<slug>-app:8879` · `CMS_OFFICE_JWT_SECRET` · `CMS_OFFICE_MAX` (batas editor bersamaan TENANT ini; kuota CE ±20 dibagi semua tenant; bawaan 4) · `CMS_OFFICE_KEY_PREFIX=<slug>` (WAJIB unik per tenant: `document.key = <slug>-co<id>-s<sesi>`) · `CMS_EDIT_OFFICE=0` (saklar darurat) · `CMS_EDIT_BLOCKS=0` (mode office-only; belum dipakai) · `TENANT_APP_IP` (IP tetap app, lihat di bawah).

## Operasi (`scripts/office-ds.sh`; juga dari cmspanel > Fitur & modul > kartu "Office online")
```
bash scripts/office-ds.sh up                    # pasang DS + tulis office.env
bash scripts/office-ds.sh attach <slug> [N]     # DS masuk jaringan tenant, env diisi, IP app dibuat tetap, app+worker DIBUAT ULANG
bash scripts/office-ds.sh detach <slug>
bash scripts/office-ds.sh rotate-secret         # rahasia JWT baru: DS dibuat ulang + semua tenant tersambung diperbarui
bash scripts/office-ds.sh status
```
Tenant baru: `add-tenant.sh` menulis `TENANT_APP_IP` dan menampilkan petunjuk `attach`. Setelah `attach`, aktifkan modul `office_edit` (cmspanel).

## Rotasi rahasia JWT (kapan: rahasia terlanjur tercetak/terbagi, pergantian operator, berkala)
Satu rahasia dipakai DS dan semua tenant tersambung, jadi diganti **serentak** oleh satu perintah di host Docker (ultra-WSL):
```
cd /root/cms && git pull --ff-only
bash scripts/office-ds.sh rotate-secret     # tidak mencetak rahasia
bash scripts/office-ds.sh status            # health=200, daftar tenant tersambung
```
Yang dilakukan: (1) cadangan `_shared/office.env.bak-<waktu>`; (2) rahasia acak baru ditulis ke `office.env`; (3) container `office-shared` dihapus dan dibuat ulang dengan rahasia baru (sesi edit yang terbuka terputus; yang sudah tersimpan otomatis aman); (4) tiap tenant tersambung: `.env` diperbarui (`CMS_OFFICE_JWT_SECRET`, cadangan `.env.bak-office-*`), app+worker dibuat ulang. Lama ±1 menit + 25 dtk per tenant. Verifikasi tanpa mencetak rahasia: `docker exec cms-<slug>-app python -c "from utils import office_ds as o; print(o.ready(), o.healthy())"` -> `True True`, dan uji live DS (`docker exec cms-<slug>-app sh -c 'DS_IP=onlyoffice DS_SECRET=$CMS_OFFICE_JWT_SECRET python scripts/office_ds_live_test.py'`, 5 cek). Jika perintah terhenti di tengah: jalankan ulang `office-ds.sh up` lalu `office-ds.sh attach <slug> <batas>` untuk tenant yang belum diperbarui (tenant yang belum diperbarui menolak callback DS: editor tak menyimpan sampai dibereskan). **Jangan** `cat`/`echo` `office.env`, `.env` tenant, atau `local.json` DS.

## Pelajaran penting (jangan terulang)
1. **DS menyimpan cache DNS 5 menit** (`dnscache.ttl=300` di default.json DS). Bila container app dibuat ulang dan IP-nya berubah, DS masih menuju IP lama -> `ECONNREFUSED` pada unduh berkas & callback: editor kosong / ketikan tak tersimpan beberapa menit setelah tiap deploy. **Solusi: IP app tetap** (`TENANT_APP_IP` = `<subnet>.200`, `ipv4_address` di compose; dipasang otomatis oleh `attach`). Terbukti: 8/8 pembukaan editor + 10/10 editor bersamaan tepat setelah recreate. Tenant lama yang di-`attach` ikut dipasangi (compose dicadangkan `compose.yml.bak-ip`).
2. **Key DS harus unik per tenant** (id check-out mulai dari 1 di tiap tenant).
3. **Jangan mencetak konfigurasi DS** (`local.json` memuat rahasia JWT); bila terlanjur -> `rotate-secret`.
4. Saat tenant di-restart, editor Office yang terbuka terputus; hasil yang sudah disimpan otomatis (30 dtk) aman.
5. Backup tenant (`scripts/tenant_backup.sh`) sudah mencakup volume `/data` (termasuk `/data/office/rescue`) dan dump MySQL penuh (kedua tabel Office). DS sendiri tak menyimpan data penting (berkas ada di app tenant).

## Perilaku & batas yang perlu dijelaskan ke pengguna
- Co-editing di satu check-out: edit/sisip/hapus bersamaan di bagian yang sama digabung OnlyOffice; **dua orang mengetik di posisi sama persis** bisa berselang-seling huruf; **menghapus paragraf yang sedang diketik rekan** menghapus ketikan rekan itu.
- Bagian yang di-check-out baca-saja di editor blok (423); bab lain tetap bebas.
- Simpan otomatis 30 dtk dari halaman Office; "Selesai & lepas" menyimpan terakhir lalu melepas kunci; penyunting lain mendapat banner merah (≤15 dtk) dan tombol Simpan dinonaktifkan. Berkas Office yang gagal digabung diselamatkan di `/data/office/rescue` (otomatis dihapus >30 hari oleh worker).
- Pelaku tercatat per gabungan dari `history.changes` DS: satu penyunting = tepat; beberapa dalam satu interval = "A, B" (DS tak memberi tahu blok mana). Panel "🔍 Perubahan" menampilkan beda per kata.
- Format Word di luar tebal/miring/garis-bawah/sup/sub/tautan/tabel/gambar/daftar tidak dipertahankan; blok dipindah urutan di Word = hapus+baru; paragraf ditulis ulang total (<~60% mirip) = blok baru.
- Jika DS mati: tombol Office online disembunyikan (healthcheck, cache 20 dtk) dan `office-config` menjawab 503 `office_down`; jalur unduh/unggah tetap bisa.

## Pemecahan masalah
| Gejala | Periksa |
|---|---|
| Editor kosong / "File tidak bisa diakses" | `docker logs office-shared`/`docservice/out.log`: `ECONNREFUSED <ip>` = IP app berubah (butuh `TENANT_APP_IP`, lalu `docker restart office-shared`); `403` pada `/api/office/file` = token/JWT salah |
| Ketikan tak masuk dokumen | `last_error` di dialog "Bagian di Office"; berkas cadangan (`/checkouts/<id>/rescue`); log app `office callback merge` |
| 503 `office_quota` | terlalu banyak editor terbuka (>`CMS_OFFICE_MAX` tenant); tunggu/ naikkan batas (total ≤ ±20) |
| 503 `office_unconfigured` | env DS tenant belum diisi -> `office-ds.sh attach` |
| 503 `office_down` | `office-ds.sh status`; `docker restart office-shared` |
| Tombol Edit di Office tak muncul | modul `office_edit` terkunci? bukan PIC bagian itu? heading H3+? DS mati? |

## Uji
Tanpa jaringan (jalan di HP/CI): `office_checkout_test` (36), `office_checkout_api_test` (45), `office_merge_test` (34), `office_ds_test` (87; DS tiruan), `panel_office_test` (17). Live MySQL+Redis (di container app, `CMS_LIVE_TEST=1`): `office_checkout_live_test` (26). DS asli: `office_ds_live_test` (5). **Browser nyata** (Playwright di container `mcr.microsoft.com/playwright/python:v1.49.0-noble`, `--network host --memory 3g`; data uji `office_coedit_setup.py`, MODE=setup|cleanup, NU=<n> utk beban): `office_coedit_browser` (24), `office_coedit_attrib` (13), `office_hard_browser` SCEN=reliab|kick|quota|load. Hasil terukur: 10 editor bersamaan — DS puncak ±850 MB RAM / 187% CPU, app ±313 MB; semua ketikan tergabung (≤50 dtk), tak tertukar antar bab.
