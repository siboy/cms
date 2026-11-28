"""Siapkan / bersihkan data uji co-editing Office di tenant (jalankan DI container app; menulis JSON ke stdout, sandi TIDAK dicetak ke layar bila diarahkan ke berkas):
    docker exec -i -e CMS_LIVE_TEST=1 -e MODE=setup   cms-cms-app python - < scripts/office_coedit_setup.py > /root/coedit/setup.json
    docker exec -i -e CMS_LIVE_TEST=1 -e MODE=cleanup cms-cms-app python - < scripts/office_coedit_setup.py
Membuat dokumen "ZZ uji coedit" (BAB A, BAB B [5 paragraf pendek satu baris], BAB C), pengguna zz_uji_{mgr,a,b,c,d} (a-d editor + PIC BAB B).
Hanya baris ber-awalan zz_uji_/ZZ uji yang disentuh."""
import os, sys, json
if os.environ.get("CMS_LIVE_TEST") != "1":
    sys.exit("set CMS_LIVE_TEST=1")
import secrets
sys.path.insert(0, "/app")
from cmsapp import auth, create_app
app = create_app()
MODE = os.environ.get("MODE", "setup")
NAMES = ["zz_uji_mgr", "zz_uji_a", "zz_uji_b", "zz_uji_c", "zz_uji_d"]

def cleanup(s):
    with s._tx() as c:
        docs = [r["id"] for r in s._all(c, "SELECT id FROM cms_documents WHERE filename LIKE 'ZZ uji coedit%'")]
    for doc in docs:
        for t in ("cms_block_history", "cms_comments", "cms_assign_status", "cms_assign", "cms_doc_journal", "cms_share_links", "cms_notifications", "cms_activity_log", "cms_section_checkout"):
            try:
                with s._tx() as c:
                    if t == "cms_block_history":
                        s._x(c, "DELETE FROM cms_block_history WHERE block_id IN (SELECT id FROM cms_blocks WHERE doc_id=?)", (doc,))
                    else:
                        s._x(c, f"DELETE FROM {t} WHERE doc_id=?", (doc,))
            except Exception as e:
                print("(bersih", t, str(e)[:50], ")", file=sys.stderr)
        with s._tx() as c:
            s._x(c, "DELETE FROM cms_blocks WHERE doc_id=?", (doc,))
            s._x(c, "DELETE FROM cms_documents WHERE id=?", (doc,))
    with s._tx() as c:
        for t in ("cms_user_perms", "cms_user_experience"):
            try: s._x(c, f"DELETE FROM {t} WHERE user_id IN (SELECT id FROM cms_users WHERE username LIKE 'zz\\_uji\\_%')")
            except Exception: pass
    try:
        with s._tx() as c: s._x(c, "DELETE FROM cms_users WHERE username LIKE 'zz\\_uji\\_%'")
    except Exception as e:
        with s._tx() as c: s._x(c, "UPDATE cms_users SET active=0 WHERE username LIKE 'zz\\_uji\\_%'")
    with s._tx() as c:
        left = s._one(c, "SELECT (SELECT COUNT(*) FROM cms_documents WHERE filename LIKE 'ZZ uji%') d, (SELECT COUNT(*) FROM cms_users WHERE username LIKE 'zz\\_uji\\_%') u")
    print("sisa data uji -> dokumen:", left["d"], " pengguna:", left["u"], file=sys.stderr)

with app.app_context():
    s = auth.store()
    if MODE == "cleanup":
        cleanup(s); sys.exit(0)
    cleanup(s)
    NU = int(os.environ.get("NU", "0"))
    if NU and os.environ.get("SAME") == "1":     # skenario "banyak penyunting di SATU bagian": NU pengguna, semuanya PIC BAB 1 (NU paragraf, satu per orang)
        names = ["zz_uji_mgr"] + [f"zz_uji_u{k}" for k in range(1, NU + 1)]
        pw = {u: secrets.token_urlsafe(12) for u in names}
        auth.create_user("zz_uji_mgr", pw["zz_uji_mgr"], "ZZ uji mgr", "admin")
        for u in names[1:]:
            auth.create_user(u, pw[u], "ZZ " + u, "editor")
        with s._tx() as c:
            uid = {r["username"]: r["id"] for r in s._all(c, "SELECT id, username FROM cms_users WHERE username LIKE 'zz\\_uji\\_%'")}
        doc = s.create_document_from_outline("ZZ uji coedit satu bagian", [{"l": 1, "t": "BAB 1"}, {"l": 1, "t": "BAB 2"}], user="zz_uji_mgr")
        bl = {b["text"]: b["id"] for b in s.list_blocks(doc)}
        h = bl["BAB 1"]; prev = h; ps = []
        for j in range(1, NU + 1):
            prev = s.insert_block(doc, prev, "paragraph", f"Paragraf {j} awal", user="zz_uji_mgr"); ps.append(prev)
        for u in names[1:]:
            auth.assign(doc, uid[u], f"heading:{h}")
        print(json.dumps({"doc": doc, "same": {"h": h, "p": ps}, "users": names[1:], "chapters": [], "pw": pw, "uid": uid}))
        sys.exit(0)
    if NU:                                       # skenario beban: NU bab, NU pengguna (u1..uN), tiap pengguna PIC bab miliknya
        names = ["zz_uji_mgr"] + [f"zz_uji_u{k}" for k in range(1, NU + 1)]
        pw = {u: secrets.token_urlsafe(12) for u in names}
        auth.create_user("zz_uji_mgr", pw["zz_uji_mgr"], "ZZ uji mgr", "admin")
        for u in names[1:]:
            auth.create_user(u, pw[u], "ZZ " + u, "editor")
        with s._tx() as c:
            uid = {r["username"]: r["id"] for r in s._all(c, "SELECT id, username FROM cms_users WHERE username LIKE 'zz\\_uji\\_%'")}
        doc = s.create_document_from_outline("ZZ uji coedit beban", [{"l": 1, "t": f"BAB {k}"} for k in range(1, NU + 1)], user="zz_uji_mgr")
        bl = {b["text"]: b["id"] for b in s.list_blocks(doc)}
        chapters = []
        for k in range(1, NU + 1):
            h = bl[f"BAB {k}"]; prev = h; ps = []
            for j in range(1, 4):
                prev = s.insert_block(doc, prev, "paragraph", f"Bab {k} paragraf {j} awal", user="zz_uji_mgr"); ps.append(prev)
            auth.assign(doc, uid[f"zz_uji_u{k}"], f"heading:{h}")
            chapters.append({"user": f"zz_uji_u{k}", "h": h, "p": ps})
        print(json.dumps({"doc": doc, "chapters": chapters, "pw": pw, "uid": uid}))
        sys.exit(0)
    pw = {u: secrets.token_urlsafe(12) for u in NAMES}
    auth.create_user("zz_uji_mgr", pw["zz_uji_mgr"], "ZZ uji mgr", "admin")
    for u in NAMES[1:]:
        auth.create_user(u, pw[u], "ZZ " + u, "editor")
    with s._tx() as c:
        uid = {r["username"]: r["id"] for r in s._all(c, "SELECT id, username FROM cms_users WHERE username LIKE 'zz\\_uji\\_%'")}
    doc = s.create_document_from_outline("ZZ uji coedit", [{"l": 1, "t": "BAB A"}, {"l": 1, "t": "BAB B"}, {"l": 1, "t": "BAB C"}], user="zz_uji_mgr")
    bl = {b["text"]: b["id"] for b in s.list_blocks(doc)}
    I = {"hA": bl["BAB A"], "hB": bl["BAB B"], "hC": bl["BAB C"]}
    I["a1"] = s.insert_block(doc, I["hA"], "paragraph", "isi bab A satu baris", user="zz_uji_mgr")
    prev = I["hB"]
    for k in range(1, 6):
        I[f"p{k}"] = s.insert_block(doc, prev, "paragraph", f"Paragraf P{k} awal", user="zz_uji_mgr"); prev = I[f"p{k}"]
    I["c1"] = s.insert_block(doc, I["hC"], "paragraph", "isi bab C satu baris", user="zz_uji_mgr")
    for u in NAMES[1:]:
        auth.assign(doc, uid[u], f"heading:{I['hB']}")
    print(json.dumps({"doc": doc, "ids": I, "pw": pw, "uid": uid}))
