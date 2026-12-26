# QC manual (dipakai berhasil 2026-12-26 untuk Q07 run 3, Q08/Q09/Q13 run 2)

Dipakai bila pekerjaan dikerjakan sesi user (bukan agen malam) dan QC perlu dijalankan manual. Biaya ~USD 0,2-0,3 per job (sonnet, batas USD 1).

Prasyarat: `progress.json` + `run-NN.md` sudah ditulis sesuai protokol; `python qc_cek.py <ID> <NN>` (di /root/dash-malam, env `JOB=<ID>`) menghasilkan `masalah: []` (atau masalah yang dipahami).

1. Buat prompt dan model QC (jalankan di /root/dash-malam):

    /root/venv/bin/python - <<'PY'
    import sys; sys.path.insert(0,'/root/dash-malam')
    import jobs
    for jid,run in (('Q07',3),):          # ubah daftar (ID, nomor run)
        b='/root/dash-malam/kerja-malam/sesi/%s-r%02d'%(jid,run)
        open(b+'.qc.prompt','w',encoding='utf-8').write(jobs.prompt_qc(jid,run))
        open(b+'.qcmodel','w').write(jobs.AGEN_MODEL['sonnet'][0])
    PY

2. Ubah daftar `for P in "Q07 3" ...` di `qc_multi.sh` sesuai job, lalu jalankan di tmux (berjalan beberapa menit):

    tmux new-session -d -s qc-multi "/root/dash-malam/manual/qc_multi.sh > /root/dash-malam/kerja-malam/sesi/qc-multi.log 2>&1; sleep 5"

   Skrip membuka `claude -p` per job (izin tulis terbatas ke catatan, hp-kb, aglog) dan memanggil `app.py --qc-selesai ID RUN RC` yang memperbarui antrean (status, qc, ulang, biaya).
3. Baca `catatan/<ID>/qc-NN.md` (baris pertama VERDICT) dan `kerja-malam/sesi/qc-multi.log`.

Catatan: QC tidak bisa menjalankan perintah Bash di luar daftar izin (mis. uji skrip), jadi hasil uji skrip hanya klaim agen kerja. Verifikasi temuan QC ke sumber sebelum menerapkannya (pernah keliru soal nomor pasal).
