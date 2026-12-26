# Salinan skill tenaga ahli (TA) Amdal

Salinan dari `~/.claude/skills` di HP (sumber asli), disalin 2026-12-26. Bukan sinkron otomatis: ubah di sumber lalu salin ulang.

| Skill | Isi di sini | Catatan |
|---|---|---|
| ta-ekonomi-kelayakan | SKILL.md, hitung_kelayakan.py, contoh_params.json | uji `--uji` 14 baris lulus; QC SEBAGIAN |
| ta-geoteknik | SKILL.md, hitung_geoteknik.py | uji 11/11 lulus; QC SEBAGIAN |
| kebutuhan-data-klien | SKILL.md, xlsx contoh RS (lama dan lengkap 200 TT), pesan klien | RS, hotel, apartemen (bukti apartemen tipis) |
| ta-lalin | SKILL.md saja | contoh-*.md (kutipan korpus) tidak disalin |
| ta-geologi-tanah-tambang | SKILL.md saja | contoh-*.md (kutipan korpus) tidak disalin |

Status: semua SEBAGIAN menurut QC dasbor kerja malam; lihat bagian "Masih terbuka" di todo NAS `amdal/skill-ta-tindak-lanjut`. Aturan berlaku: `docs/knowledge-amdal/ta-aturan-berlaku.md`.

Tambahan: `kebutuhan-data-klien/buat_xlsx_rs.py` (generator xlsx lembar kerja RS; `python buat_xlsx_rs.py keluaran.xlsx`, ubah isi untuk hotel/apartemen) dan `_dasbor-manual/` (skrip dan README QC manual untuk dasbor kerja malam di HP, path `/root/dash-malam/manual/`). Dokumen serah-terima antar sesi: `docs/knowledge-amdal/mulai-dari-sini.md`.
