"""Uji LANGSUNG ke Document Server asli (jalankan di jaringan docker yang sama dgn DS; lihat docs/rencana-office-hybrid.md bagian 11):
  env: DS_IP=<ip container DS> DS_SECRET=<rahasia JWT DS> [APP_IP=<ip sendiri>]   python scripts/office_ds_live_test.py
Membuktikan: DS bisa mengunduh fragmen dari /api/office/file (JWT di header diverifikasi), Command Service menerima perintah
bertanda tangan kita (forcesave/drop), dan hasil konversi bisa diunduh lewat office_ds.download (host diganti ke DS internal).
TIDAK menguji sesi edit/WebSocket/callback sungguhan (butuh browser)."""
import json, os, socket, sys, tempfile, threading, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from flask import Flask
from werkzeug.serving import make_server
from cmsapp import api, auth, realtime, office_api
from utils import blockstore as bs, office_ds as ods

N = [0, 0]
def ok(c, n):
    N[0 if c else 1] += 1
    print(("  ok   " if c else "  GAGAL ") + n)

DS_IP, SECRET = os.environ["DS_IP"], os.environ["DS_SECRET"]
APP_IP = os.environ.get("APP_IP") or socket.gethostbyname(socket.gethostname())
PORT = 8099
os.environ.update(CMS_MODULES="office_edit", CMS_OFFICE_URL=f"http://{DS_IP}", CMS_OFFICE_INTERNAL=f"http://{DS_IP}",
                  CMS_OFFICE_APP_URL=f"http://{APP_IP}:{PORT}", CMS_OFFICE_JWT_SECRET=SECRET)
W = tempfile.mkdtemp()
s = bs.open_sqlite(os.path.join(W, "t.db"))
with s._tx() as c:
    s._x(c, "INSERT INTO cms_documents(filename, manifest, media_dir) VALUES ('t', '{}', ?)", (os.path.join(W, "media"),))
h = s.insert_block(1, None, "heading", "METODE", 1, user="u", data={"numbered": True, "num_fmt": "upperRoman", "num_text": "%1."})
p1 = s.insert_block(1, h, "paragraph", "Paragraf **tebal** pertama.", user="u")
s.insert_block(1, p1, "list_item", "butir satu", user="u")
app = Flask(__name__); app.config.update(SECRET_KEY="x", TESTING=True, DATA_DIR=W)
app.register_blueprint(api.bp); app.register_blueprint(office_api.bp)
class L:
    def holders(self, ids): return {}
app.extensions["cms_locks"] = L()
USERS = {1: {"id": 1, "username": "mgr", "active": 1, "is_super": 0, "perms": ["block_edit_all", "outline_manage", "doc_view_all"]}}
auth._load_user = lambda uid: USERS.get(uid)
auth.store = api.S = office_api.S = (lambda: s); auth.rds = api.R = (lambda: None)
realtime.publish = lambda *a, **k: 1; api.realtime.publish = realtime.publish
s.log_activity = lambda *a, **k: None; s.pic_map = lambda d: {}
srv = make_server("0.0.0.0", PORT, app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start()
c = app.test_client()
with c.session_transaction() as ss: ss["uid"] = 1
HD = {"X-CMS": "1"}
co = c.post("/api/docs/1/checkouts", json={"root_id": h}, headers=HD).get_json()["checkout"]
cfg = c.get(f"/api/checkouts/{co['id']}/office-config").get_json()
file_url = cfg["config"]["document"]["url"]
print("URL berkas untuk DS:", file_url.split("?")[0], "(token disembunyikan)")

print("1. DS mengunduh fragmen dari rute kita (konversi docx -> pdf)")
body = {"async": False, "filetype": "docx", "key": f"live{int(time.time())}", "outputtype": "pdf", "title": "bagian.docx", "url": file_url}
req = urllib.request.Request(f"http://{DS_IP}/ConvertService.ashx", data=json.dumps(dict(body, token=ods.jwt_encode(body, SECRET))).encode(),
                             headers={"Content-Type": "application/json", "Accept": "application/json", "Authorization": "Bearer " + ods.jwt_encode(body, SECRET)})
r = json.loads(urllib.request.urlopen(req, timeout=120).read().decode())
ok(r.get("endConvert") is True and r.get("fileUrl"), f"konversi selesai (DS menarik fragmen dgn token & JWT): {str(r)[:90]}")
bad = dict(body, key=f"live{int(time.time())}b", url=file_url.split("?")[0] + "?t=salah")
req = urllib.request.Request(f"http://{DS_IP}/ConvertService.ashx", data=json.dumps(dict(bad, token=ods.jwt_encode(bad, SECRET))).encode(),
                             headers={"Content-Type": "application/json", "Accept": "application/json"})
r2 = json.loads(urllib.request.urlopen(req, timeout=120).read().decode())
ok(not r2.get("endConvert"), f"token berkas salah -> DS gagal mengunduh ({str(r2)[:70]})")

print("2. unduh hasil lewat office_ds.download (host diganti ke DS internal)")
data = ods.download(r["fileUrl"])
ok(data[:4] == b"%PDF", f"hasil terunduh ({len(data)} B, %PDF)")

print("3. Command Service dgn tanda tangan kita")
fs = ods.forcesave({"id": 999, "rev": 0})
ok(fs.get("error") in (0, 1, 4), f"forcesave kunci tak dikenal -> {fs} (bukan error token 5/-8)")
dr = ods.drop_session({"id": 999, "rev": 0})
print("   drop tanpa users ->", dr)
dr2 = ods.command({"c": "drop", "key": "co999-s0", "users": ["1"]})
print("   drop dgn users   ->", dr2)
info = ods.command({"c": "info", "key": "co999-s0"})
print("   info             ->", info)
ok(fs.get("error") != 5 and dr.get("error") != 5 and info.get("error") != 5, "tanda tangan perintah diterima DS (bukan error 5)")
print(f"\n{N[0]} lulus, {N[1]} gagal")
srv.shutdown(); sys.exit(1 if N[1] else 0)
