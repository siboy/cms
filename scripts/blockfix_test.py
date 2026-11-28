"""Uji perbaikan audit editor blok (SQLite, tanpa MySQL/Redis): python3 scripts/blockfix_test.py
1 move_subtree atomik · 2 hapus heading = hapus isi (+undo) · 3 hapus heading butuh outline_manage ·
4 data istimewa (hidden/generated/source) dijaga di PATCH/sisip/revert · 5 share link menyaring hidden & petunjuk."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from flask import Flask
from cmsapp import api, auth, realtime
from utils import blockstore as bs
from utils import journal as jn

N = [0, 0]
def ok(cond, name):
    N[0 if cond else 1] += 1
    print(("  ok   " if cond else "  GAGAL ") + name)

d = tempfile.mkdtemp()
s = bs.open_sqlite(os.path.join(d, "t.db"))
with s._tx() as c:
    s._x(c, "INSERT INTO cms_documents(filename) VALUES ('t')")
DOC = 1
def build():
    """A: h1 + a1 ; B: h1 + b1 + (H2 'B.1' + b11) + b2"""
    ids = {}
    ids["hA"] = s.insert_block(DOC, None, "heading", "BAB A", 1, part="body", user="u")
    ids["a1"] = s.insert_block(DOC, ids["hA"], "paragraph", "isi A1", user="u")
    ids["hB"] = s.insert_block(DOC, ids["a1"], "heading", "BAB B", 1, user="u")
    ids["b1"] = s.insert_block(DOC, ids["hB"], "paragraph", "isi B1", user="u")
    ids["hB1"] = s.insert_block(DOC, ids["b1"], "heading", "B.1", 2, user="u")
    ids["b11"] = s.insert_block(DOC, ids["hB1"], "paragraph", "isi B11", user="u")
    ids["b2"] = s.insert_block(DOC, ids["b11"], "paragraph", "isi B2", user="u")
    return ids
I = build()
order = lambda: [b["text"] for b in s.list_blocks(DOC)]
FULL = ["BAB A", "isi A1", "BAB B", "isi B1", "B.1", "isi B11", "isi B2"]
ok(order() == FULL, "data uji terbentuk")

print("1. move_subtree atomik")
s.lock_block(I["b2"], "lain")
try:
    s.move_subtree(I["hB"], None, "u"); raised = False
except bs.LockedError:
    raised = True
ok(raised, "terkunci -> LockedError")
ok(order() == FULL, "urutan TIDAK berubah setelah gagal (dulu: B2 tertinggal di bawah BAB A)")
ok(s.get_block(I["b1"])["version"] == 1, "versi blok tak naik pada pemindahan gagal")
s.unlock_block(I["b2"], "lain")
n = s.move_subtree(I["hB"], None, "u")
ok(n == 5 and order() == ["BAB B", "isi B1", "B.1", "isi B11", "isi B2", "BAB A", "isi A1"], "tanpa lock: subtree pindah utuh ke awal")
s.move_blocks_after([I["hB"], I["b1"], I["hB1"], I["b11"], I["b2"]], I["a1"], "u")
ok(order() == ["BAB A", "isi A1", "BAB B", "isi B1", "B.1", "isi B11", "isi B2"], "move_blocks_after (urungkan pindah) memulihkan urutan")

print("2. hapus heading = hapus isi + bisa dipulihkan")
ids = s.delete_subtree(I["hB"], "u")
ok(len(ids) == 5 and order() == ["BAB A", "isi A1"], "judul + 4 blok isi terhapus; tak ada yatim")
s.restore_blocks(ids, "u")
ok(order() == FULL, "restore_blocks memulihkan semuanya")
s.lock_block(I["b11"], "lain")
try:
    s.delete_subtree(I["hB"], "u")
except bs.LockedError:
    pass
ok(order() == FULL, "hapus gagal karena lock -> tak ada yang terhapus separuh")
s.unlock_block(I["b11"], "lain")
try:
    s.delete_subtree(I["hB"], "u", expected_version=99); raised = False
except bs.ConflictError:
    raised = True
ok(raised and order() == FULL, "versi judul salah -> 409, tak ada yang terhapus")

print("   journal undo/redo hapus judul")
jn.ensure(s)
user = {"id": 1, "username": "u"}
e = {"id": 1, "kind": "delete", "undoable": 1, "data": '{"id": %d, "ids": %s}' % (I["hB"], ids)}
jn._apply(s, DOC, e, False, "u"); ok(order() == ["BAB A", "isi A1"], "redo/ulangi menghapus judul+isi")
jn._apply(s, DOC, e, True, "u"); ok(order() == FULL, "undo memulihkan judul+isi")

print("API (SQLite + pengguna palsu)")
app = Flask(__name__); app.config.update(SECRET_KEY="x", TESTING=True, BASE_URL="http://t")
app.register_blueprint(api.bp)
class Locks:                                    # lock sederhana utk rute yg butuh extensions
    def holders(self, ids): return {}
app.extensions["cms_locks"] = Locks()
USERS = {
 1: {"id": 1, "username": "mgr", "active": 1, "is_super": 0, "perms": ["block_edit_all", "outline_manage", "doc_view_all", "chapter_create"]},
 2: {"id": 2, "username": "pic", "active": 1, "is_super": 0, "perms": ["block_edit_assigned", "doc_view_all"]},
}
auth._load_user = lambda uid: USERS.get(uid)
auth.store = api.S = (lambda: s)
auth.rds = api.R = (lambda: None)
realtime.publish = lambda *a, **k: 1
api.realtime.publish = realtime.publish
s.effective_pic = lambda doc_id, bid: ([{"user_id": 2, "username": "pic", "scope": "x"}], "x")   # pic = PIC di mana-mana
s.log_activity = lambda *a, **k: None
s.pic_map = lambda doc_id: {}
def cli(uid):
    c = app.test_client()
    with c.session_transaction() as ss: ss["uid"] = uid
    return c
H = {"X-CMS": "1"}
mgr, pic = cli(1), cli(2)
def delv(c, bid, path="blocks"):
    return c.delete(f"/api/{path}/{bid}?version={s.get_block(bid)['version']}", headers=H)
EVENTS = []
api.emit_orig = api.emit
realtime.publish = lambda r, doc, etype, payload: EVENTS.append((etype, payload.get("id"))) or 1
api.realtime.publish = realtime.publish

print("3. hapus heading butuh outline_manage")
r = delv(pic, I["hB"])
ok(r.status_code == 403 and len(s.list_blocks(DOC)) == 7, f"PIC hapus heading -> 403 ({r.status_code}), tak ada yang terhapus")
r = delv(pic, I["b2"])
ok(r.status_code == 200, "PIC tetap boleh hapus paragraf biasa")
r = mgr.post(f"/api/blocks/{I['b2']}/restore", headers=H); ok(r.status_code == 200 and "isi B2" in order(), "restore paragraf")
r = delv(mgr, I["hB"])
ok(r.status_code == 200 and r.get_json().get("deleted") == 5 and order() == ["BAB A", "isi A1"], "pengelola outline hapus heading -> judul+isi (5 blok)")
s.restore_blocks(ids, "u")

print("4. data istimewa dijaga")
def patch(c, bid, **kw):
    b = s.get_block(bid); kw.setdefault("version", b["version"])
    return c.patch(f"/api/blocks/{bid}", json=kw, headers=H)
r = patch(pic, I["b1"], data={"hidden": True}); ok(r.status_code == 403, f"PIC set data.hidden -> {r.status_code}")
r = patch(pic, I["b1"], data={"source": "template_guide"}); ok(r.status_code == 403, f"PIC set data.source=template_guide -> {r.status_code}")
r = patch(pic, I["hB"], data={"generated": "toc"}); ok(r.status_code == 403, f"PIC set data.generated -> {r.status_code}")
r = patch(pic, I["b1"], data={"layout": "x"}); ok(r.status_code == 200, "PIC ubah data biasa (layout) tetap boleh")
r = patch(pic, I["b1"], text="isi B1 baru"); ok(r.status_code == 200, "PIC ubah teks tetap boleh")
r = patch(mgr, I["b1"], data={"hidden": True}); ok(r.status_code == 200 and s.get_block(I["b1"])["data"].get("hidden"), "pengelola outline boleh set hidden")
r = patch(pic, I["b1"], data={"layout": "y"}); ok(r.status_code == 403, "PIC tak boleh MENGHAPUS hidden lewat PATCH data (kunci ikut tak ada)")
patch(mgr, I["b1"], data={})
r = pic.post(f"/api/docs/{DOC}/blocks", json={"after_id": I["a1"], "kind": "paragraph", "text": "x", "data": {"hidden": True}}, headers=H)
ok(r.status_code == 403, f"PIC sisip blok ber-data.hidden -> {r.status_code}")
r = pic.post(f"/api/docs/{DOC}/blocks", json={"after_id": I["a1"], "kind": "paragraph", "text": "x", "part": "cover"}, headers=H)
ok(r.status_code == 403, f"PIC sisip dgn part berbeda dari acuan -> {r.status_code}")
r = pic.post(f"/api/docs/{DOC}/blocks", json={"after_id": I["a1"], "kind": "paragraph", "text": "ok", "part": "body"}, headers=H)
ok(r.status_code == 201, "PIC sisip biasa (part sama) tetap boleh")
# revert tak boleh membawa kunci istimewa lama
patch(mgr, I["b2"], data={"hidden": True}); v_hidden = s.get_block(I["b2"])["version"]
patch(mgr, I["b2"], data={}); 
r = pic.post(f"/api/blocks/{I['b2']}/revert", json={"version": v_hidden}, headers=H)
ok(r.status_code == 200 and not s.get_block(I["b2"])["data"].get("hidden"), "PIC revert ke versi ber-hidden: hidden TIDAK ikut kembali")
r = mgr.post(f"/api/blocks/{I['b2']}/revert", json={"version": v_hidden}, headers=H)
ok(r.status_code == 200 and s.get_block(I["b2"])["data"].get("hidden"), "pengelola outline: revert membawa hidden (perilaku lama)")
patch(mgr, I["b2"], data={})

print("6a. versi wajib utk ubah teks/isi & hapus")
r = pic.patch(f"/api/blocks/{I['b1']}", json={"text": "tanpa versi"}, headers=H); ok(r.status_code == 400, f"PATCH teks tanpa version -> 400 ({r.status_code})")
r = pic.patch(f"/api/blocks/{I['b1']}", json={"data": {"layout": "z"}}, headers=H); ok(r.status_code == 400, f"PATCH data tanpa version -> 400 ({r.status_code})")
r = pic.delete(f"/api/blocks/{I['b1']}", headers=H); ok(r.status_code == 400 and "isi B1 (diedit PIC)" not in [] and I["b1"] in [b["id"] for b in s.list_blocks(DOC)], f"DELETE tanpa version -> 400, blok utuh ({r.status_code})")
r = mgr.delete(f"/api/outline/{I['hB1']}", headers=H); ok(r.status_code == 400 and len(s.list_blocks(DOC)) >= 7, f"DELETE /outline tanpa version -> 400 ({r.status_code})")
r = pic.patch(f"/api/blocks/{I['b1']}", json={"status": "review"}, headers=H); ok(r.status_code == 200, "ubah status tanpa version tetap boleh (atribut)")
r = pic.patch(f"/api/blocks/{I['b1']}", json={"text": "salah versi", "version": 1}, headers=H); ok(r.status_code == 409, f"versi usang -> 409 ({r.status_code})")

print("6b. add_table dgn rows bukan matriks -> 400, bukan 500")
for bad in ([1, 2], ["ab", "cd"], [["a"], 3], "x"):
    r = pic.post(f"/api/docs/{DOC}/tables", json={"after_id": I["b1"], "rows": bad}, headers=H)
    ok(r.status_code == 400, f"rows={bad!r} -> {r.status_code}")
r = pic.post(f"/api/docs/{DOC}/tables", json={"after_id": I["b1"], "rows": [["a", "b"], ["c", "d"]]}, headers=H); ok(r.status_code == 201, "rows valid -> 201")

print("6c. unlock hanya menyiarkan bila benar-benar melepas")
ok(s.unlock_block(I["b1"], "pic") is False, "unlock saat tak ada lock -> False")
s.lock_block(I["b1"], "pic"); ok(s.unlock_block(I["b1"], "mgr") is False, "unlock oleh non-pemegang -> False (lock tetap)")
ok(s.unlock_block(I["b1"], "pic") is True, "unlock oleh pemegang -> True")
EVENTS.clear()
r = mgr.delete(f"/api/blocks/{I['b1']}/lock", headers=H); ok(r.status_code == 200 and ("unlock", I["b1"]) not in EVENTS, "DELETE /lock non-pemegang: 200 tapi tanpa event unlock")
s.lock_block(I["b1"], "pic"); EVENTS.clear()
r = pic.delete(f"/api/blocks/{I['b1']}/lock", headers=H); ok(r.status_code == 200 and ("unlock", I["b1"]) in EVENTS, "DELETE /lock pemegang: event unlock disiarkan")

print("6d. SSE disaring utk pengguna doc_view_assigned_only")
mine, other = I["b11"], I["a1"]
vis = {mine: True}
s.effective_pic = lambda doc_id, bid: ([{"user_id": 2, "username": "pic", "scope": "x"}], "x") if bid in (I["b1"], I["b11"], I["hB"], I["hB1"]) else ([], None)
s.visible_headings_for_user = lambda doc_id, uid: {I["hB"], I["hB1"]}
sf = api._SseFilter(DOC, 2)
ok(sf.allow("block", {"id": I["b11"], "by": "x"}), "event blok miliknya -> lolos")
ok(not sf.allow("block", {"id": I["a1"], "by": "mgr"}), "event blok di luar tugas -> dibuang (id & pelaku tak bocor)")
ok(not sf.allow("lock", {"id": I["a1"]}) and not sf.allow("comment", {"id": I["a1"], "cid": 1}), "lock/komentar di luar tugas -> dibuang")
ok(sf.allow("insert", {"ids": [I["a1"], I["b1"]]}), "insert campuran (ada yang miliknya) -> lolos")
ok(not sf.allow("delete", {"id": 99999}), "id tak dikenal -> dibuang")
ok(sf.allow("resync", {}) and sf.allow("move", {}), "event tanpa id (resync) -> lolos")
ok(sf.allow("pic", {"id": I["hA"], "user_id": 2}), "event penugasan utk dirinya -> lolos (agar outline dimuat ulang)")
ok(not sf.allow("pic", {"id": I["hA"], "user_id": 1}), "penugasan orang lain di luar tugas -> dibuang")
fr = realtime.frame("7\tblock\t" + '{"id":%d,"by":"mgr"}' % I["a1"]); ok(not sf.ok_frame(fr), "frame SSE (bentuk kirim) disaring sama")
fr = realtime.frame("8\tblock\t" + '{"id":%d,"by":"mgr"}' % I["b1"]); ok(sf.ok_frame(fr), "frame SSE blok miliknya lolos")
ok(not sf.ok_frame("sampah"), "frame rusak -> tidak diteruskan")
ok(sf.ok_msg("9\tblock\t" + '{"id":%d}' % I["b1"]) and not sf.ok_msg("9\tblock\t" + '{"id":%d}' % I["a1"]), "pesan replay disaring sama")

print("5. share link menyaring hidden & petunjuk")
tok = s.create_share_link(DOC, "u")["token"]
guide = s.insert_block(DOC, I["hB"], "note", "Petunjuk: rahasia", data={"source": "template_guide"}, user="u")
patch(mgr, I["hB1"], data={"hidden": True})            # sub-bab B.1 disembunyikan (+ isinya)
c = app.test_client()
txt = [b["text"] for b in c.get(f"/api/shared/{tok}/blocks").get_json()["blocks"]]
ok("Petunjuk: rahasia" not in txt, "blok petunjuk tidak muncul")
ok("B.1" not in txt and "isi B11" not in txt, "heading hidden + isinya tidak muncul")
ok("BAB B" in txt and "isi A1" in txt, "bagian lain tetap muncul")
txt = [b["text"] for b in c.get(f"/api/shared/{tok}/blocks?heading={I['hB1']}").get_json()["blocks"]]
ok(txt == [], "minta langsung potongan heading hidden (?heading=) -> kosong, tak bocor")
ol = [h["text"] for h in c.get(f"/api/shared/{tok}").get_json()["outline"]]
ok("B.1" not in ol and "BAB B" in ol, "outline share juga tak memuat heading hidden")

print(f"\n{N[0]} lolos, {N[1]} gagal")
sys.exit(1 if N[1] else 0)
