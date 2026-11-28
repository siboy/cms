"""Uji LIVE perbaikan audit editor blok terhadap tenant yang sedang berjalan (MySQL + Redis + login sungguhan).
Jalankan DI DALAM container app tenant, mis.:
    docker exec -i -e CMS_LIVE_TEST=1 cms-cms-app python - < scripts/blockfix_live_test.py
Membuat dokumen "ZZ uji audit editor blok" + pengguna zz_uji_mgr (admin) / zz_uji_pic (editor, PIC BAB B saja) dengan sandi acak
(tidak dicetak), menguji lewat HTTP (127.0.0.1:8879), lalu MENGHAPUS semua data uji (blok, riwayat, penugasan, jurnal, share, pengguna).
Hanya baris dokumen/pengguna ber-awalan itu yang disentuh. Perlu CMS_LIVE_TEST=1 agar tak terjalankan tanpa sengaja di tenant produksi.
Padanan tanpa DB: scripts/blockfix_test.py (SQLite)."""
import os, sys
if os.environ.get("CMS_LIVE_TEST") != "1":
    sys.exit("menulis data uji ke DB tenant (lalu menghapusnya): set CMS_LIVE_TEST=1 untuk melanjutkan")
import secrets, json, threading, time, requests
sys.path.insert(0, "/app")
from cmsapp import auth, create_app
BASE = "http://127.0.0.1:8879/api"
H = {"X-CMS": "1"}
N = [0, 0]
def ok(c, name, extra=""):
    N[0 if c else 1] += 1
    print(("  ok    " if c else "  GAGAL ") + name + (f"  [{extra}]" if (extra and not c) else ""))

app = create_app()
pw = {u: secrets.token_urlsafe(12) for u in ("zz_uji_mgr", "zz_uji_pic", "zz_uji_ext")}
doc = None
with app.app_context():
    s = auth.store()
    try:
        auth.create_user("zz_uji_mgr", pw["zz_uji_mgr"], "ZZ uji mgr", "admin")
        auth.create_user("zz_uji_pic", pw["zz_uji_pic"], "ZZ uji pic", "editor")
        auth.create_user("zz_uji_ext", pw["zz_uji_ext"], "ZZ uji ext", "eksternal")      # doc_view_assigned_only: hanya boleh tahu bagiannya
        with s._tx() as c:
            uid = {r["username"]: r["id"] for r in s._all(c, "SELECT id, username FROM cms_users WHERE username IN ('zz_uji_mgr','zz_uji_pic','zz_uji_ext')")}
        doc = s.create_document_from_outline("ZZ uji audit editor blok", [{"l": 1, "t": "BAB A"}, {"l": 1, "t": "BAB B"}, {"l": 2, "t": "B.1"}], user="zz_uji_mgr")
        bl = {b["text"]: b["id"] for b in s.list_blocks(doc)}
        I = {"hA": bl["BAB A"], "hB": bl["BAB B"], "hB1": bl["B.1"]}
        I["a1"] = s.insert_block(doc, I["hA"], "paragraph", "isi A1", user="zz_uji_mgr")
        I["b1"] = s.insert_block(doc, I["hB"], "paragraph", "isi B1", user="zz_uji_mgr")
        I["b11"] = s.insert_block(doc, I["hB1"], "paragraph", "isi B11", user="zz_uji_mgr")
        I["b2"] = s.insert_block(doc, I["b11"], "paragraph", "isi B2", user="zz_uji_mgr")
        auth.assign(doc, uid["zz_uji_pic"], f"heading:{I['hB']}")      # PIC hanya BAB B (+ anak-anaknya)
        auth.assign(doc, uid["zz_uji_ext"], f"heading:{I['hB']}")
        print("setup ok: doc", doc)

        def login(u):
            se = requests.Session(); se.headers.update(H)
            r = se.post(f"{BASE}/login", json={"username": u, "password": pw[u]})
            assert r.status_code == 200, (u, r.status_code, r.text[:100])
            ck = "; ".join(f"{c.name}={c.value}" for c in se.cookies)     # cookie sesi bertanda Secure -> tak dikirim lewat http lokal; kirim manual
            se.headers["Cookie"] = ck
            return se
        mgr, pic, ext = login("zz_uji_mgr"), login("zz_uji_pic"), login("zz_uji_ext")
        anon = requests.Session()
        def order(se=None):
            r = (se or mgr).get(f"{BASE}/docs/{doc}/blocks")
            if r.status_code != 200 or "blocks" not in r.json():
                raise RuntimeError(f"GET blocks -> {r.status_code} {r.text[:200]}")
            return [b["text"] for b in r.json()["blocks"]]
        ver = lambda bid: next(b["version"] for b in mgr.get(f"{BASE}/docs/{doc}/blocks").json()["blocks"] if b["id"] == bid)
        FULL = ["BAB A", "isi A1", "BAB B", "isi B1", "B.1", "isi B11", "isi B2"]
        ok(order() == FULL, "dokumen uji terbentuk", order())

        print("0. izin per bagian (PIC hanya BAB B)")
        pb = {b["text"]: b["can_edit"] for b in pic.get(f"{BASE}/docs/{doc}/blocks").json()["blocks"]}
        ok(pb["isi B1"] and pb["isi B11"] and not pb["isi A1"], "can_edit PIC: B true, A false", pb)
        r = pic.patch(f"{BASE}/blocks/{I['a1']}", json={"text": "retas", "version": 1}); ok(r.status_code == 403, "PIC edit di luar tugas -> 403", r.status_code)

        print("1. pindah subtree + lock Redis sungguhan")
        r = pic.post(f"{BASE}/blocks/{I['b2']}/lock"); ok(r.status_code == 200, "PIC mengunci 'isi B2'", r.status_code)
        r = mgr.post(f"{BASE}/blocks/{I['hB']}/outline-move", json={"after_id": None})
        ok(r.status_code == 423, "mgr pindah BAB B saat sebagian isinya terkunci -> 423", f"{r.status_code} {r.text[:80]}")
        ok(order() == FULL, "urutan tak berubah setelah pemindahan gagal", order())
        pic.delete(f"{BASE}/blocks/{I['b2']}/lock")
        r = mgr.post(f"{BASE}/blocks/{I['hB']}/outline-move", json={"after_id": None})
        ok(r.status_code == 200 and order()[:5] == ["BAB B", "isi B1", "B.1", "isi B11", "isi B2"], "lock dilepas -> pindah utuh", order())
        r = mgr.post(f"{BASE}/blocks/{I['hB']}/outline-move", json={"after_id": I["a1"]}); ok(r.status_code == 200 and order() == FULL, "dikembalikan ke posisi semula", order())

        print("2+3. hapus heading")
        r = pic.delete(f"{BASE}/blocks/{I['hB']}?version={ver(I['hB'])}"); ok(r.status_code == 403 and order() == FULL, "PIC hapus judul -> 403, tak ada yang terhapus", r.status_code)
        r = pic.delete(f"{BASE}/blocks/{I['b2']}?version={ver(I['b2'])}"); ok(r.status_code == 200 and "isi B2" not in order(), "PIC hapus paragraf biasa -> boleh")
        r = pic.post(f"{BASE}/blocks/{I['b2']}/restore"); ok(r.status_code == 200 and order() == FULL, "dipulihkan")
        r = mgr.delete(f"{BASE}/blocks/{I['hB']}?version={ver(I['hB'])}"); j = r.json() if r.ok else {}
        ok(r.status_code == 200 and j.get("deleted") == 5 and order() == ["BAB A", "isi A1"], "pengelola hapus BAB B -> judul+isi (5 blok), tak ada yatim", f"{r.status_code} {order()}")
        r = mgr.post(f"{BASE}/docs/{doc}/journal/undo", json={}); ok(r.status_code == 200 and order() == FULL, "Urungkan di jurnal memulihkan judul+isi", f"{r.status_code} {order()}")

        print("4. data istimewa")
        v = lambda bid: next(b["version"] for b in mgr.get(f"{BASE}/docs/{doc}/blocks").json()["blocks"] if b["id"] == bid)
        r = pic.patch(f"{BASE}/blocks/{I['b1']}", json={"data": {"hidden": True}, "version": v(I["b1"])}); ok(r.status_code == 403, "PIC set hidden -> 403", r.status_code)
        r = pic.patch(f"{BASE}/blocks/{I['b1']}", json={"data": {"source": "template_guide"}, "version": v(I["b1"])}); ok(r.status_code == 403, "PIC set source=template_guide -> 403", r.status_code)
        r = pic.patch(f"{BASE}/blocks/{I['b1']}", json={"text": "isi B1 (diedit PIC)", "version": v(I["b1"])}); ok(r.status_code == 200, "PIC edit teks -> boleh", r.status_code)
        r = pic.post(f"{BASE}/docs/{doc}/blocks", json={"after_id": I["b1"], "kind": "paragraph", "text": "x", "data": {"hidden": True}}); ok(r.status_code == 403, "PIC sisip blok data.hidden -> 403", r.status_code)
        r = pic.post(f"{BASE}/docs/{doc}/blocks", json={"after_id": I["b1"], "kind": "paragraph", "text": "x", "part": "cover"}); ok(r.status_code == 403, "PIC sisip part lain -> 403", r.status_code)
        r = pic.post(f"{BASE}/docs/{doc}/blocks", json={"after_id": I["b1"], "kind": "paragraph", "text": "tambahan PIC"}); ok(r.status_code == 201, "PIC sisip paragraf biasa -> 201", r.status_code)
        mgr.patch(f"{BASE}/blocks/{I['b2']}", json={"data": {"hidden": True}, "version": v(I["b2"])}); vh = v(I["b2"]) - 1
        mgr.patch(f"{BASE}/blocks/{I['b2']}", json={"data": {}, "version": v(I["b2"])})
        r = pic.post(f"{BASE}/blocks/{I['b2']}/revert", json={"version": vh})
        d2 = next(b for b in mgr.get(f"{BASE}/docs/{doc}/blocks").json()["blocks"] if b["id"] == I["b2"])["data"]
        ok(r.status_code == 200 and not d2.get("hidden"), "PIC revert ke versi ber-hidden: hidden tidak ikut", d2)

        print("6. bug kecil")
        r = pic.patch(f"{BASE}/blocks/{I['b1']}", json={"text": "tanpa versi"}); ok(r.status_code == 400, "PATCH teks tanpa version -> 400", r.status_code)
        r = pic.delete(f"{BASE}/blocks/{I['b1']}"); ok(r.status_code == 400 and "isi B1 (diedit PIC)" in order(), "DELETE tanpa version -> 400, blok utuh", r.status_code)
        r = pic.post(f"{BASE}/docs/{doc}/tables", json={"after_id": I["b1"], "rows": [1, 2]}); ok(r.status_code == 400, "add_table rows bukan matriks -> 400 (bukan 500)", r.status_code)
        # SSE: pengguna eksternal (hanya BAB B) tak boleh menerima event blok di BAB A
        got = []
        def listen():
            try:
                with requests.get(f"{BASE}/docs/{doc}/events", headers={"Cookie": ext.headers["Cookie"]}, stream=True, timeout=(5, 8)) as rr:
                    for line in rr.iter_lines(decode_unicode=True):
                        if line and line.startswith("data:"): got.append(line[5:])
            except Exception:
                pass
        th = threading.Thread(target=listen, daemon=True); th.start(); time.sleep(1.5)
        mgr.patch(f"{BASE}/blocks/{I['a1']}", json={"text": "A1 diubah mgr", "version": ver(I["a1"])})
        mgr.patch(f"{BASE}/blocks/{I['b1']}", json={"text": "B1 diubah mgr", "version": ver(I["b1"])})
        time.sleep(2.5)
        ids_seen = {json.loads(x).get("id") for x in got if x.strip().startswith("{")}
        ok(I["b1"] in ids_seen, "SSE eksternal: event blok BAB B (tugasnya) diterima", ids_seen)
        ok(I["a1"] not in ids_seen, "SSE eksternal: event blok BAB A (di luar tugas) TIDAK diterima", ids_seen)

        print("5. share link")
        mgr.post(f"{BASE}/docs/{doc}/blocks", json={"after_id": I["hB"], "kind": "note", "text": "Petunjuk: INTERNAL", "data": {"source": "template_guide"}})
        r = mgr.patch(f"{BASE}/blocks/{I['hB1']}", json={"data": {"hidden": True}, "version": v(I["hB1"])}); ok(r.status_code == 200, "mgr menyembunyikan B.1", r.status_code)
        tok = mgr.post(f"{BASE}/docs/{doc}/share", json={}).json()["token"]
        txt = [b["text"] for b in anon.get(f"{BASE}/shared/{tok}/blocks").json()["blocks"]]
        ok("Petunjuk: INTERNAL" not in txt, "share: petunjuk template tak bocor", txt)
        ok("B.1" not in txt and "isi B11" not in txt, "share: heading hidden + isi tak bocor", txt)
        ok("BAB B" in txt and "A1 diubah mgr" in txt, "share: bagian biasa tetap tampil (teks A1 sudah diubah di uji SSE)", txt)
        t2 = [b["text"] for b in anon.get(f"{BASE}/shared/{tok}/blocks?heading={I['hB1']}").json()["blocks"]]
        ok(t2 == [], "share: ?heading= ke bagian hidden -> kosong", t2)
        ol = [h["text"] for h in anon.get(f"{BASE}/shared/{tok}").json()["outline"]]
        ok("B.1" not in ol and "BAB B" in ol, "share: outline tanpa heading hidden", ol)
    finally:
        # bersihkan SEMUA data uji (hanya baris milik dokumen/pengguna zz_uji_*)
        if doc:
            for t in ("cms_block_history", "cms_comments", "cms_assign_status", "cms_assign", "cms_doc_journal", "cms_share_links", "cms_notifications", "cms_activity_log"):
                try:
                    with s._tx() as c:
                        if t == "cms_block_history":
                            s._x(c, "DELETE FROM cms_block_history WHERE block_id IN (SELECT id FROM cms_blocks WHERE doc_id=?)", (doc,))
                        else:
                            s._x(c, f"DELETE FROM {t} WHERE doc_id=?", (doc,))
                except Exception as e:
                    print("  (bersih", t, "->", str(e)[:60], ")")
            with s._tx() as c:
                s._x(c, "DELETE FROM cms_blocks WHERE doc_id=?", (doc,))
                s._x(c, "DELETE FROM cms_documents WHERE id=?", (doc,))
        with s._tx() as c:
            for t in ("cms_user_perms", "cms_user_experience"):
                try: s._x(c, f"DELETE FROM {t} WHERE user_id IN (SELECT id FROM cms_users WHERE username LIKE 'zz\\_uji\\_%')")
                except Exception: pass
        try:
            with s._tx() as c:
                s._x(c, "DELETE FROM cms_users WHERE username LIKE 'zz\\_uji\\_%'")
        except Exception as e:
            print("  (hapus user gagal:", str(e)[:80], "-> dinonaktifkan)")
            with s._tx() as c: s._x(c, "UPDATE cms_users SET active=0 WHERE username LIKE 'zz\\_uji\\_%'")
        with s._tx() as c:
            left = s._one(c, "SELECT (SELECT COUNT(*) FROM cms_documents WHERE filename LIKE 'ZZ uji%') d, (SELECT COUNT(*) FROM cms_users WHERE username LIKE 'zz\\_uji\\_%') u")
        print("sisa data uji -> dokumen:", left["d"], " pengguna:", left["u"])
print(f"\n{N[0]} lolos, {N[1]} gagal")
