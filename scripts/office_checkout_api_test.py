"""Uji API check-out ke Office (SQLite + pengguna palsu): python3 scripts/office_checkout_api_test.py"""
import os, sys, tempfile, io, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from flask import Flask
from cmsapp import api, auth, realtime, journal_api
from utils import blockstore as bs

N = [0, 0]
def ok(cond, name):
    N[0 if cond else 1] += 1
    print(("  ok   " if cond else "  GAGAL ") + name)

s = bs.open_sqlite(os.path.join(tempfile.mkdtemp(), "t.db"))
with s._tx() as c:
    s._x(c, "INSERT INTO cms_documents(filename, manifest) VALUES ('t', '{}')")
D = 1
I = {}
I["hA"] = s.insert_block(D, None, "heading", "BAB A", 1, part="body", user="u")
I["a1"] = s.insert_block(D, I["hA"], "paragraph", "isi A1", user="u")
I["hB"] = s.insert_block(D, I["a1"], "heading", "BAB B", 1, user="u")
I["b1"] = s.insert_block(D, I["hB"], "paragraph", "isi B1", user="u")
I["hB1"] = s.insert_block(D, I["b1"], "heading", "B.1", 2, user="u")
I["b11"] = s.insert_block(D, I["hB1"], "paragraph", "isi B11", user="u")
I["hB11"] = s.insert_block(D, I["b11"], "heading", "B.1.1", 3, user="u")
I["hC"] = s.insert_block(D, I["hB11"], "heading", "BAB C", 1, user="u")
I["c1"] = s.insert_block(D, I["hC"], "paragraph", "isi C1", user="u")

app = Flask(__name__); app.config.update(SECRET_KEY="x", TESTING=True, BASE_URL="http://t")
app.register_blueprint(api.bp)
app.register_blueprint(journal_api.bp)
class Locks:
    def holders(self, ids): return {}
app.extensions["cms_locks"] = Locks()
USERS = {
 1: {"id": 1, "username": "mgr", "active": 1, "is_super": 0, "perms": ["block_edit_all", "outline_manage", "doc_view_all"]},
 2: {"id": 2, "username": "pic", "active": 1, "is_super": 0, "perms": ["block_edit_assigned", "doc_view_all"]},
 3: {"id": 3, "username": "lain", "active": 1, "is_super": 0, "perms": ["block_edit_assigned", "doc_view_all"]},
}
auth._load_user = lambda uid: USERS.get(uid)
auth.store = api.S = journal_api.S = (lambda: s)
auth.rds = api.R = (lambda: None)
EV = []
realtime.publish = lambda r, doc, etype, payload: EV.append((etype, payload.get("co"))) or 1
api.realtime.publish = realtime.publish
s.effective_pic = lambda doc_id, bid: ([{"user_id": 2, "username": "pic", "scope": "x"}], "x")   # hanya 'pic' PIC
LOGS = []
s.log_activity = lambda *a, **k: LOGS.append((a, k))
s.pic_map = lambda doc_id: {}
def cli(uid):
    c = app.test_client()
    with c.session_transaction() as ss: ss["uid"] = uid
    return c
H = {"X-CMS": "1"}
mgr, pic, lain = cli(1), cli(2), cli(3)

print("1. modul terkunci bawaan")
os.environ.pop("CMS_MODULES", None)
r = pic.post(f"/api/docs/{D}/checkouts", json={"root_id": I["hB"]}, headers=H)
ok(r.status_code == 403 and r.get_json().get("code") == "module_locked", f"check-out ditolak saat modul terkunci ({r.status_code})")
r = pic.get(f"/api/docs/{D}/checkouts"); ok(r.status_code == 200 and r.get_json()["enabled"] is False, "GET status: enabled=false")
r = mgr.patch(f"/api/docs/{D}/meta", json={"edit_mode": "hybrid"}, headers=H); ok(r.status_code == 403, "edit_mode=hybrid ditolak saat modul terkunci")
r = mgr.patch(f"/api/docs/{D}/meta", json={"edit_mode": "office"}, headers=H); ok(r.status_code == 400, "edit_mode=office belum diaktifkan (400)")

print("2. modul dibuka")
os.environ["CMS_MODULES"] = "office_edit"
r = mgr.patch(f"/api/docs/{D}/meta", json={"edit_mode": "hybrid"}, headers=H); ok(r.status_code == 200 and r.get_json()["meta"]["edit_mode"] == "hybrid", "edit_mode=hybrid tersimpan")
r = lain.post(f"/api/docs/{D}/checkouts", json={"root_id": I["hB"]}, headers=H)
ok(r.status_code == 403, f"bukan PIC -> ditolak ({r.status_code})")
r = pic.post(f"/api/docs/{D}/checkouts", json={"root_id": I["hB11"]}, headers=H); ok(r.status_code == 400, "H3 -> 400")
r = pic.post(f"/api/docs/{D}/checkouts", json={"root_id": I["hB"]}, headers=H)
ok(r.status_code == 201 and r.get_json()["blocks"] == 5, f"PIC check-out BAB B: 5 blok ({r.status_code})")
CO = r.get_json()["checkout"]["id"]
ok(("checkout", CO) in EV, "event realtime 'checkout' disiarkan")

print("3. efek ke editor blok")
r = pic.patch(f"/api/blocks/{I['b1']}", json={"text": "x", "version": 1}, headers=H)
ok(r.status_code == 423 and r.get_json().get("code") == "checkout", f"PATCH di dalam bagian -> 423 code=checkout ({r.status_code})")
r = mgr.patch(f"/api/blocks/{I['b1']}", json={"text": "x", "version": 1}, headers=H)
ok(r.status_code == 423, "admin pun tak bisa lewat editor blok")
r = mgr.patch(f"/api/blocks/{I['a1']}", json={"text": "A1 ok", "version": 1}, headers=H); ok(r.status_code == 200, "BAB A tetap bisa diedit")
bl = {b["id"]: b for b in mgr.get(f"/api/docs/{D}/blocks").get_json()["blocks"]}
ok(bl[I["b1"]]["can_edit"] is False and bl[I["b1"]]["checkout"]["by"] == "pic", "GET /blocks: can_edit=false + checkout.by")
ok(bl[I["a1"]]["can_edit"] is True and "checkout" not in bl[I["a1"]], "blok di luar bagian tak ditandai")
ok(bl[I["hC"]]["can_edit"] is True, "BAB C bebas")
r = mgr.post(f"/api/docs/{D}/blocks", json={"after_id": I["b1"], "kind": "paragraph", "text": "sisip"}, headers=H)
ok(r.status_code == 423, f"sisip di dalam bagian -> 423 ({r.status_code})")

print("4. daftar, unduh, heartbeat")
r = lain.get(f"/api/docs/{D}/checkouts"); j = r.get_json()
ok(j["enabled"] and len(j["checkouts"]) == 1 and j["checkouts"][0]["created_by"] == "pic" and j["edit_mode"] == "hybrid", "GET checkouts menampilkan pemegang")
r = lain.get(f"/api/checkouts/{CO}/download", headers=H); ok(r.status_code == 403, "orang lain tak bisa mengunduh")
r = pic.get(f"/api/checkouts/{CO}/download", headers=H)
ok(r.status_code == 200 and zipfile.is_zipfile(io.BytesIO(r.data)), f"pemilik mengunduh .docx ({r.status_code}, {len(r.data)} B)")
if r.status_code == 200:
    from docx import Document
    t = " ".join(p.text for p in Document(io.BytesIO(r.data)).paragraphs)
    ok("isi B1" in t and "isi B11" in t and "isi A1" not in t and "isi C1" not in t, "fragmen berisi persis bagian B")
r = pic.post(f"/api/checkouts/{CO}/heartbeat", headers=H); ok(r.status_code == 200 and "expires_at" in r.get_json(), "heartbeat")
r = lain.post(f"/api/checkouts/{CO}/heartbeat", headers=H); ok(r.status_code == 403, "heartbeat orang lain ditolak")
r = mgr.post(f"/api/docs/{D}/checkouts", json={"root_id": I["hB1"]}, headers=H); ok(r.status_code == 423, f"check-out bertumpuk -> 423 ({r.status_code})")

print("5. lepas & ambil alih")
r = lain.delete(f"/api/checkouts/{CO}", headers=H); ok(r.status_code == 403, "orang lain tak bisa melepas")
r = mgr.delete(f"/api/checkouts/{CO}", headers=H)
ok(r.status_code == 200 and r.get_json()["checkout"]["status"] == "taken_over", "admin mengambil alih -> taken_over")
r = pic.patch(f"/api/blocks/{I['b1']}", json={"text": "B1 bebas", "version": 1}, headers=H); ok(r.status_code == 200, "setelah diambil alih: edit blok boleh")
r = pic.post(f"/api/docs/{D}/checkouts", json={"root_id": I["hB"]}, headers=H); CO2 = r.get_json()["checkout"]["id"]
r = pic.delete(f"/api/checkouts/{CO2}", headers=H)
ok(r.status_code == 200 and r.get_json()["checkout"]["status"] == "released", "pemilik melepas -> released")
r = pic.delete(f"/api/checkouts/{CO2}", headers=H); ok(r.status_code == 404, "lepas dua kali -> 404")

print("6. CMS_EDIT_BLOCKS=0 (siap office-only)")
os.environ["CMS_EDIT_BLOCKS"] = "0"
r = mgr.patch(f"/api/blocks/{I['c1']}", json={"text": "x", "version": 1}, headers=H); ok(r.status_code == 403, f"editor blok dimatikan -> 403 ({r.status_code})")
os.environ.pop("CMS_EDIT_BLOCKS")
r = mgr.patch(f"/api/blocks/{I['c1']}", json={"text": "x", "version": 1}, headers=H); ok(r.status_code == 200, "dinyalakan lagi")
os.environ["CMS_EDIT_OFFICE"] = "0"
r = pic.post(f"/api/docs/{D}/checkouts", json={"root_id": I["hB"]}, headers=H); ok(r.status_code == 403, "CMS_EDIT_OFFICE=0 mematikan fitur walau modul aktif")

print("7. unggah-balik + merge + urungkan")
from docx import Document
os.environ.pop("CMS_EDIT_OFFICE", None)
for k in list(os.environ):
    if k == "CMS_EDIT_BLOCKS": os.environ.pop(k)
r = pic.post(f"/api/docs/{D}/checkouts", json={"root_id": I["hB"]}, headers=H); CO3 = r.get_json()["checkout"]["id"]
r = pic.get(f"/api/checkouts/{CO3}/download", headers=H)
src = os.path.join(tempfile.mkdtemp(), "b.docx"); open(src, "wb").write(r.data)
d = Document(src)
ORIG = s.get_block(I["b1"])["text"]
p = next(p for p in d.paragraphs if p.text.startswith(ORIG))
p.runs[0].text = "B1 bebas disunting di Office"
for x in p.runs[1:]: x._r.getparent().remove(x._r)
d.save(src)
def up(client, qs=""):
    return client.post(f"/api/checkouts/{CO3}/upload{qs}", data={"file": (open(src, "rb"), "b.docx")}, headers=H, content_type="multipart/form-data")
r = up(lain); ok(r.status_code == 403, "bukan pemilik tak bisa mengunggah")
r = up(pic, "?preview=1"); j = r.get_json()
ok(r.status_code == 200 and j["preview"] and j["report"]["diubah"] == 1, f"preview: 1 diubah, tak menerapkan ({r.status_code})")
ok(s.get_block(I["b1"])["text"] == ORIG, "preview tak mengubah dokumen")
bad = os.path.join(tempfile.mkdtemp(), "x.docx"); open(bad, "wb").write(b"bukan docx")
r = pic.post(f"/api/checkouts/{CO3}/upload", data={"file": (open(bad, "rb"), "x.docx")}, headers=H, content_type="multipart/form-data")
ok(r.status_code == 400 and r.get_json()["code"] == "bad_docx", "berkas rusak -> 400 bad_docx")
r = pic.post(f"/api/checkouts/{CO3}/upload", data={"file": (open(bad, "rb"), "x.txt")}, headers=H, content_type="multipart/form-data")
ok(r.status_code == 400, "bukan .docx -> 400")
r = up(pic); j = r.get_json()
ok(r.status_code == 200 and j["report"]["diubah"] == 1 and j["journal"] and j["journal"]["kind"] == "office_merge", f"upload: diterapkan + jurnal ({r.status_code})")
ok(s.get_block(I["b1"])["text"] == "B1 bebas disunting di Office", "isi dokumen berubah")
ok(s.get_checkout(CO3)["status"] == "merged", "check-out selesai")
ms = s.list_office_merges(D)
ok(ms and ms[0]["authors"] == ["pic"] and ms[0]["via"] == "upload", f"jalur unggah: pelaku = pengunggah ({ms[0]['authors'] if ms else None})")
with s._tx() as c: _ub = s._one(c, "SELECT updated_by FROM cms_blocks WHERE id=?", (I["b1"],))["updated_by"]
ok(_ub == "pic", f"blok yang diubah atas nama pengunggah: {_ub}")
r = pic.post(f"/api/docs/{D}/journal/undo", json={}, headers=H)
ok(r.status_code == 200 and s.get_block(I["b1"])["text"] == ORIG, f"urungkan merge lewat jurnal ({r.status_code})")
r = up(pic); ok(r.status_code == 404, "check-out sudah selesai -> 404")

print("8. audit log aktivitas")
acts = [a[1] if len(a) > 1 else k.get("action") for a, k in LOGS]
ok("doc.checkout" in acts, f"check-out/lepas tercatat di log aktivitas ({sorted(set(x for x in acts if x))[:6]})")
ok("doc.office_merge" in acts, "gabung hasil Office tercatat di log aktivitas")

print(f"\n{N[0]} lulus, {N[1]} gagal")
sys.exit(1 if N[1] else 0)
