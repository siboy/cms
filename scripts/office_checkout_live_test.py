"""Uji LIVE check-out Office + merge terhadap tenant yang berjalan (MySQL + Redis + login sungguhan). Jalankan DI container app tenant:
    docker exec -i -e CMS_LIVE_TEST=1 cms-cms-app python - < scripts/office_checkout_live_test.py
Perlu modul `office_edit` aktif di tenant (CMS_MODULES). Membuat dokumen "ZZ uji office" + pengguna zz_uji_mgr/zz_uji_pic/zz_uji_lain (sandi
acak, tak dicetak), menguji lewat HTTP 127.0.0.1:8879, lalu MENGHAPUS semuanya. Tanpa CMS_LIVE_TEST=1 menolak jalan.
Yang diuji khusus MySQL: DDL cms_section_checkout, kunci rentang, merge atomik, jurnal office_merge + urungkan, event realtime."""
import os, sys
if os.environ.get("CMS_LIVE_TEST") != "1":
    sys.exit("menulis data uji ke DB tenant (lalu menghapusnya): set CMS_LIVE_TEST=1 untuk melanjutkan")
import io, secrets, tempfile, requests
sys.path.insert(0, "/app")
from docx import Document
from cmsapp import auth, create_app
BASE = "http://127.0.0.1:8879/api"
H = {"X-CMS": "1"}
N = [0, 0]
def ok(c, name, extra=""):
    N[0 if c else 1] += 1
    print(("  ok    " if c else "  GAGAL ") + name + (f"  [{extra}]" if (extra and not c) else ""))

app = create_app()
pw = {u: secrets.token_urlsafe(12) for u in ("zz_uji_mgr", "zz_uji_pic", "zz_uji_lain")}
doc = None
with app.app_context():
    s = auth.store()
    try:
        auth.create_user("zz_uji_mgr", pw["zz_uji_mgr"], "ZZ uji mgr", "admin")
        auth.create_user("zz_uji_pic", pw["zz_uji_pic"], "ZZ uji pic", "editor")
        auth.create_user("zz_uji_lain", pw["zz_uji_lain"], "ZZ uji lain", "editor")
        with s._tx() as c:
            uid = {r["username"]: r["id"] for r in s._all(c, "SELECT id, username FROM cms_users WHERE username LIKE 'zz\\_uji\\_%'")}
        doc = s.create_document_from_outline("ZZ uji office", [{"l": 1, "t": "BAB A"}, {"l": 1, "t": "BAB B"}, {"l": 2, "t": "B.1"}, {"l": 1, "t": "BAB C"}], user="zz_uji_mgr")
        bl = {b["text"]: b["id"] for b in s.list_blocks(doc)}
        I = {"hA": bl["BAB A"], "hB": bl["BAB B"], "hB1": bl["B.1"], "hC": bl["BAB C"]}
        I["a1"] = s.insert_block(doc, I["hA"], "paragraph", "isi bab A", user="zz_uji_mgr")
        I["b1"] = s.insert_block(doc, I["hB"], "paragraph", "Paragraf pertama metode survei lapangan.", user="zz_uji_mgr")
        I["li"] = s.insert_block(doc, I["b1"], "list_item", "butir satu", data={"ordered": False}, user="zz_uji_mgr")
        I["b11"] = s.insert_block(doc, I["hB1"], "paragraph", "Lokasi studi berada di Kabupaten Contoh.", user="zz_uji_mgr")
        I["c1"] = s.insert_block(doc, I["hC"], "paragraph", "isi bab C", user="zz_uji_mgr")
        auth.assign(doc, uid["zz_uji_pic"], f"heading:{I['hB']}")
        print("setup ok: doc", doc)

        def login(u):
            se = requests.Session(); se.headers.update(H)
            r = se.post(f"{BASE}/login", json={"username": u, "password": pw[u]}); assert r.status_code == 200, (u, r.status_code)
            se.headers["Cookie"] = "; ".join(f"{c.name}={c.value}" for c in se.cookies)
            return se
        mgr, pic, lain = login("zz_uji_mgr"), login("zz_uji_pic"), login("zz_uji_lain")
        blocks = lambda se=None: {b["id"]: b for b in (se or mgr).get(f"{BASE}/docs/{doc}/blocks").json()["blocks"]}
        txt = lambda k: blocks()[I[k]]["text"]

        print("1. status & izin")
        st = pic.get(f"{BASE}/docs/{doc}/checkouts").json()
        ok(st.get("enabled") is True, "modul office_edit aktif di tenant", st)
        if not st.get("enabled"):
            raise SystemExit("modul office_edit belum aktif: set CMS_MODULES di .env tenant")
        r = lain.post(f"{BASE}/docs/{doc}/checkouts", json={"root_id": I["hB"]}); ok(r.status_code in (403, 404), "bukan PIC -> ditolak", r.status_code)
        r = pic.post(f"{BASE}/docs/{doc}/checkouts", json={"root_id": I["hB1"] + 0}); CO1 = r.json().get("checkout", {}).get("id") if r.status_code == 201 else None
        ok(r.status_code == 201, "PIC check-out sub-bagian B.1 (H2)", r.text[:100])
        if CO1: ok(mgr.delete(f"{BASE}/checkouts/{CO1}").json()["checkout"]["status"] == "taken_over", "admin ambil alih -> taken_over")
        r = pic.post(f"{BASE}/docs/{doc}/checkouts", json={"root_id": I["hB"]}); ok(r.status_code == 201, "PIC check-out BAB B", r.text[:100])
        CO = r.json()["checkout"]["id"]

        print("2. kunci rentang di MySQL")
        r = pic.patch(f"{BASE}/blocks/{I['b1']}", json={"text": "x", "version": blocks()[I["b1"]]["version"]})
        ok(r.status_code == 423 and r.json().get("code") == "checkout", "edit di dalam bagian -> 423 checkout", f"{r.status_code} {r.text[:80]}")
        r = mgr.patch(f"{BASE}/blocks/{I['b1']}", json={"text": "x", "version": blocks()[I["b1"]]["version"]}); ok(r.status_code == 423, "admin pun ditolak")
        r = mgr.post(f"{BASE}/docs/{doc}/blocks", json={"after_id": I["b1"], "kind": "paragraph", "text": "sisip"}); ok(r.status_code == 423, "sisip di dalam bagian -> 423")
        r = mgr.patch(f"{BASE}/blocks/{I['a1']}", json={"text": "isi bab A diubah", "version": blocks()[I["a1"]]["version"]}); ok(r.status_code == 200, "BAB A bebas", r.status_code)
        r = mgr.patch(f"{BASE}/blocks/{I['c1']}", json={"text": "isi bab C diubah", "version": blocks()[I["c1"]]["version"]}); ok(r.status_code == 200, "BAB C bebas", r.status_code)
        b = blocks()
        ok(b[I["b11"]]["can_edit"] is False and b[I["b11"]].get("checkout", {}).get("by") == "zz_uji_pic", "GET /blocks menandai checkout + can_edit=false")
        r = mgr.post(f"{BASE}/docs/{doc}/checkouts", json={"root_id": I["hB"]}); ok(r.status_code == 423, "check-out ganda -> 423", r.status_code)

        print("3. unduh -> sunting -> pratinjau -> unggah -> urungkan")
        r = pic.get(f"{BASE}/checkouts/{CO}/download"); ok(r.status_code == 200 and r.content[:2] == b"PK", "unduh fragmen .docx", r.status_code)
        d = Document(io.BytesIO(r.content))
        p = next(p for p in d.paragraphs if p.text.startswith("Paragraf pertama"))
        for x in p.runs[1:]: x._r.getparent().remove(x._r)
        p.runs[0].text = "Paragraf pertama metode survei lapangan rumah tangga."
        p2 = next(p for p in d.paragraphs if p.text.startswith("Lokasi studi"))
        newp = d.add_paragraph("Paragraf baru dari Office.", style=p2.style); p2._p.addnext(newp._p)
        buf = io.BytesIO(); d.save(buf)
        up = lambda se, q="": se.post(f"{BASE}/checkouts/{CO}/upload{q}", files={"file": ("b.docx", buf.getvalue())})
        ok(up(lain).status_code in (403, 404), "bukan pemilik tak bisa mengunggah")
        r = up(pic, "?preview=1"); j = r.json()
        ok(r.status_code == 200 and j["report"]["diubah"] == 1 and j["report"]["baru"] == 1, "pratinjau: 1 diubah, 1 baru", j)
        ok(txt("b1") == "Paragraf pertama metode survei lapangan.", "pratinjau tak mengubah dokumen")
        v_b11 = blocks()[I["b11"]]["version"]
        r = up(pic); j = r.json()
        ok(r.status_code == 200 and j["journal"] and j["journal"]["kind"] == "office_merge", "unggah: digabung + jurnal", r.text[:120])
        b = blocks()
        ok(b[I["b1"]]["text"].endswith("rumah tangga."), "paragraf diubah")
        ok(b[I["b11"]]["version"] == v_b11, "blok yang tak diubah tak disentuh (versi sama)")
        order = [x["text"] for x in sorted(b.values(), key=lambda x: x["seq"])]
        ok(order[order.index("Lokasi studi berada di Kabupaten Contoh.") + 1] == "Paragraf baru dari Office.", "blok baru tepat setelah acuannya", order)
        co = mgr.get(f"{BASE}/docs/{doc}/checkouts").json()
        ok(not co["checkouts"], "check-out selesai (kunci lepas)")
        r = pic.patch(f"{BASE}/blocks/{I['b1']}", json={"text": "bebas", "version": b[I["b1"]]["version"]}); ok(r.status_code == 200, "setelah merge: edit blok boleh")
        pic.patch(f"{BASE}/blocks/{I['b1']}", json={"text": b[I["b1"]]["text"], "version": b[I["b1"]]["version"] + 1})
        r = pic.post(f"{BASE}/docs/{doc}/journal/undo", json={"upto": j["journal"]["id"]})
        ok(r.status_code in (200, 409), "urungkan lewat jurnal (aksi lebih baru diurungkan dulu)", f"{r.status_code} {r.text[:100]}")

        print("4. Office belum dikonfigurasi (DS) -> pesan jelas")
        r = pic.post(f"{BASE}/docs/{doc}/checkouts", json={"root_id": I["hB"]}); CO2 = r.json()["checkout"]["id"]
        r = pic.get(f"{BASE}/checkouts/{CO2}/office-config")
        ok(r.status_code in (200, 503), "office-config: 200 (DS terkonfigurasi) atau 503 office_unconfigured", f"{r.status_code} {r.text[:100]}")
        r = pic.delete(f"{BASE}/checkouts/{CO2}"); ok(r.status_code == 200, "lepas check-out")

        print("5. skema MySQL")
        with s._tx() as c:
            cols = {x["Field"] for x in s._all(c, "SHOW COLUMNS FROM cms_section_checkout")}
        ok({"rev", "mrev", "seen_at", "last_error", "last_merge_at", "base"} <= cols, "kolom tabel lengkap", cols)
    finally:
        if doc:
            for t in ("cms_block_history", "cms_comments", "cms_assign_status", "cms_assign", "cms_doc_journal", "cms_share_links", "cms_notifications", "cms_activity_log", "cms_section_checkout"):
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
