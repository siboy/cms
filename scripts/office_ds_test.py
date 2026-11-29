"""Uji integrasi OnlyOffice (SQLite + Document Server TIRUAN): python3 scripts/office_ds_test.py
DS tiruan = server HTTP lokal (berkas hasil + /command). Yang diuji: JWT, token berkas/callback, kuota, status callback 1/2/4/6/3,
SSRF (host url callback diabaikan), konkurensi merge, cadangan saat gabung gagal, simpan/selesai, penyapu kedaluwarsa.
Uji langsung ke DS asli: scripts/office_ds_live_test.py (di ultra-WSL)."""
import io, json, os, sys, tempfile, threading, time, zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from docx import Document
from flask import Flask
from cmsapp import api, auth, realtime, office_api, journal_api
from utils import blockstore as bs, office_ds as ods, office_merge as om

N = [0, 0]
def ok(cond, name):
    N[0 if cond else 1] += 1
    print(("  ok   " if cond else "  GAGAL ") + name)

W = tempfile.mkdtemp()
s = bs.open_sqlite(os.path.join(W, "t.db"))
with s._tx() as c:
    s._x(c, "INSERT INTO cms_documents(filename, manifest, media_dir) VALUES ('t', '{}', ?)", (os.path.join(W, "media"),))
D = 1
I = {}
def ins(k, after, kind, text="", level=0, data=None):
    I[k] = s.insert_block(D, I[after] if after else None, kind, text, level, data, user="u")
ins("hA", None, "heading", "PENDAHULUAN", 1, {"numbered": True, "num_fmt": "upperRoman", "num_text": "%1."})
ins("a1", "hA", "paragraph", "isi bab A")
ins("hB", "a1", "heading", "METODE", 1, {"numbered": True, "num_fmt": "upperRoman", "num_text": "%1."})
ins("b1", "hB", "paragraph", "Paragraf pertama metode survei.")
ins("b2", "b1", "paragraph", "Paragraf kedua tentang lokasi studi.")
ins("hC", "b2", "heading", "HASIL", 1, {"numbered": True, "num_fmt": "upperRoman", "num_text": "%1."})
ins("c1", "hC", "paragraph", "isi bab C")

# ---- DS tiruan
SECRET = "rahasia-uji"
STUB = {"files": {"/healthcheck": b"true"}, "cmds": [], "paths": [], "cmd_hook": None, "cmd_reply": {"error": 0}}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        STUB["paths"].append(self.path)
        f = STUB["files"].get(self.path.split("?")[0])
        if f is None:
            self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Length", str(len(f))); self.end_headers(); self.wfile.write(f)
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        b = json.loads(self.rfile.read(n) or b"{}")
        pay = ods.jwt_decode(b["token"], SECRET)                    # DS asli juga memverifikasi
        STUB["cmds"].append(pay)
        if STUB["cmd_hook"]: STUB["cmd_hook"](pay)
        out = json.dumps(STUB["cmd_reply"]).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)
srv = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
PORT = srv.server_address[1]

# ---- app
app = Flask(__name__); app.config.update(SECRET_KEY="x", TESTING=True, BASE_URL="http://t", DATA_DIR=W)
app.register_blueprint(api.bp); app.register_blueprint(office_api.bp); app.register_blueprint(journal_api.bp)
class Locks:
    def holders(self, ids): return {}
app.extensions["cms_locks"] = Locks()
USERS = {
 1: {"id": 1, "username": "mgr", "active": 1, "is_super": 0, "perms": ["block_edit_all", "outline_manage", "doc_view_all"]},
 2: {"id": 2, "username": "pic", "active": 1, "is_super": 0, "perms": ["block_edit_assigned", "doc_view_all"]},
 3: {"id": 3, "username": "lain", "active": 1, "is_super": 0, "perms": ["block_edit_assigned", "doc_view_all"]},
 4: {"id": 4, "username": "cici", "active": 1, "is_super": 0, "perms": ["block_edit_assigned", "doc_view_all"]},
}
PICS = {2, 4}
auth._load_user = lambda uid: USERS.get(uid)
auth.store = api.S = journal_api.S = office_api.S = (lambda: s)
auth.rds = api.R = (lambda: None)
EV = []
realtime.publish = lambda r, doc, etype, payload: EV.append(etype) or 1
api.realtime.publish = realtime.publish
s.effective_pic = lambda doc_id, bid: ([{"user_id": u, "username": USERS[u]["username"], "scope": "x"} for u in PICS], "x")
s.log_activity = lambda *a, **k: None
s.pic_map = lambda doc_id: {}
def cli(uid):
    c = app.test_client()
    if uid:
        with c.session_transaction() as ss: ss["uid"] = uid
    return c
HD = {"X-CMS": "1"}
mgr, pic, lain, cici, anon = cli(1), cli(2), cli(3), cli(4), cli(0)
os.environ["CMS_MODULES"] = "office_edit"
os.environ["CMS_OFFICE_KEY_PREFIX"] = "tenA"
for k in ("CMS_OFFICE_URL", "CMS_OFFICE_INTERNAL", "CMS_OFFICE_APP_URL", "CMS_OFFICE_JWT_SECRET", "CMS_OFFICE_MAX"): os.environ.pop(k, None)
office_api.WAIT_S = 1.5

def edited_docx(co, mutate):
    out = os.path.join(W, f"e{time.time_ns()}.docx")
    om.export_fragment(s, co, out)
    d = Document(out); mutate(d); d.save(out)
    return open(out, "rb").read()
def cb(client, co_id, payload, token=None, sign=True, hdr=True, t=None):
    t = ods.link_token(co_id, "cb", secret=SECRET) if t is None else t
    h = dict(HD)
    body = dict(payload)
    if sign:
        jt = ods.jwt_encode({"payload": payload}, SECRET)
        if hdr: h["Authorization"] = "Bearer " + jt
        else: body["token"] = ods.jwt_encode(payload, SECRET)
    return client.post(f"/api/office/callback/{co_id}?t={t}", json=body, headers=h)

print("1. belum dikonfigurasi")
r = pic.post(f"/api/docs/{D}/checkouts", json={"root_id": I["hB"]}, headers=HD); CO = r.get_json()["checkout"]["id"]
r = pic.get(f"/api/checkouts/{CO}/office-config"); ok(r.status_code == 503 and r.get_json()["code"] == "office_unconfigured", "config tanpa env -> 503 office_unconfigured")
ok(pic.get(f"/api/docs/{D}/checkouts").get_json()["office_ready"] is False, "office_ready=false")
os.environ.update(CMS_OFFICE_URL="http://ds.example", CMS_OFFICE_INTERNAL=f"http://127.0.0.1:{PORT}", CMS_OFFICE_APP_URL="http://app.internal:5000", CMS_OFFICE_JWT_SECRET=SECRET)
ok(pic.get(f"/api/docs/{D}/checkouts").get_json()["office_ready"] is True, "office_ready=true setelah env diisi")

print("1b. awalan key per tenant (DS bersama)")
ok(ods.doc_key({"id": 5, "rev": 2}) == "tenA-co5-s2", "key = <awalan>-co<id>-s<sesi>")
os.environ["CMS_OFFICE_KEY_PREFIX"] = "tenB"
ok(ods.doc_key({"id": 5, "rev": 2}) == "tenB-co5-s2" and ods.doc_key({"id": 5, "rev": 2}) != "tenA-co5-s2", "tenant lain, id sama -> key BERBEDA (tak bertabrakan di DS)")
os.environ["CMS_OFFICE_KEY_PREFIX"] = "te/n C!"
ok(ods.doc_key({"id": 5, "rev": 0}) == "tenC-co5-s0", "awalan disanitasi ke karakter yang diizinkan DS")
os.environ["CMS_OFFICE_KEY_PREFIX"] = "tenA"

print("2. office-config")
r = anon.get(f"/api/checkouts/{CO}/office-config"); ok(r.status_code == 401, "tanpa login 401")
class NoPic: pass
PICS.discard(3)
r = lain.get(f"/api/checkouts/{CO}/office-config"); ok(r.status_code == 403, f"bukan PIC bagian ini 403 ({r.status_code})")
r = pic.get(f"/api/checkouts/{CO}/office-config"); j = r.get_json()
ok(r.status_code == 200 and j["docServer"] == "http://ds.example" and j["is_owner"] and j["can_finish"], "pemilik: 200 + docServer")
conf = j["config"]
dec = ods.jwt_decode(conf["token"], SECRET)
ok(dec["document"]["key"] == f"tenA-co{CO}-s0" and dec["document"]["key"] == conf["document"]["key"], "config bertanda tangan JWT, key = co<id>-s<sesi>")
ok(conf["document"]["permissions"]["review"] is False and conf["editorConfig"]["customization"]["comments"] is False, "track-changes & komentar Word dimatikan")
ok(conf["document"]["url"].startswith("http://app.internal:5000/api/office/file/") and "?t=" in conf["document"]["url"], "URL berkas = alamat internal app + token")
ok(conf["editorConfig"]["callbackUrl"].startswith("http://app.internal:5000/api/office/callback/"), "callbackUrl internal")
r = cici.get(f"/api/checkouts/{CO}/office-config"); j2 = r.get_json()
ok(r.status_code == 200 and not j2["is_owner"] and not j2["can_finish"], "PIC lain boleh membuka (co-editing), tanpa hak selesai")
ok(s.get_checkout(CO)["seen_at"] is not None, "seen_at terisi")
r = cici.post(f"/api/checkouts/{CO}/heartbeat", headers=HD); ok(r.status_code == 200, "heartbeat: PIC lain (co-editor, bukan pemilik) boleh -> halaman Office-nya tetap memperpanjang masa berlaku")
r = lain.post(f"/api/checkouts/{CO}/heartbeat", headers=HD); ok(r.status_code == 403, "heartbeat: non-PIC tetap 403")
os.environ["CMS_OFFICE_MAX"] = "1"
co_b = s.checkout_section(D, I["hC"], "pic")
r = pic.get(f"/api/checkouts/{co_b['id']}/office-config"); ok(r.status_code == 503 and r.get_json()["code"] == "office_quota", "kuota penuh -> 503 office_quota")
s.end_checkout(co_b["id"], "pic"); os.environ.pop("CMS_OFFICE_MAX")
# kuota dihitung per ORANG: 3 orang di SATU bagian = 3 (bukan 1); callback DS status 1 menyetel daftar orang
s.co_seen(CO, users=["101", "102", "103"])
n3, ids3 = s.co_open_people()
ok(n3 == 3 and ids3 == {"101", "102", "103"}, "co_open_people: 3 orang di satu bagian dihitung 3")
os.environ["CMS_OFFICE_MAX"] = "3"
r = pic.get(f"/api/checkouts/{CO}/office-config"); ok(r.status_code == 503 and r.get_json()["code"] == "office_quota", "orang ke-4 (bukan anggota daftar) di bagian yang sama -> 503 office_quota")
os.environ["CMS_OFFICE_MAX"] = "4"
r = pic.get(f"/api/checkouts/{CO}/office-config"); ok(r.status_code == 200, "batas 4: orang ke-4 masuk")
s.co_seen(CO, users=["101"]); ok(s.co_open_people()[0] == 1, "callback DS: satu orang tersisa -> dihitung 1")
os.environ.pop("CMS_OFFICE_MAX")

print("3. unduh berkas oleh DS")
tok = ods.link_token(CO, "file", secret=SECRET)
r = anon.get(f"/api/office/file/{CO}?t={tok}"); ok(r.status_code == 200 and zipfile.is_zipfile(io.BytesIO(r.data)), "token sah -> .docx tanpa sesi login")
r = anon.get(f"/api/office/file/{CO}"); ok(r.status_code == 403, "tanpa token 403")
r = anon.get(f"/api/office/file/{CO}?t={ods.link_token(CO, 'cb', secret=SECRET)}"); ok(r.status_code == 403, "token tujuan lain (cb) ditolak")
r = anon.get(f"/api/office/file/{CO + 99}?t={ods.link_token(CO + 99, 'file', secret=SECRET)}"); ok(r.status_code in (404,), "check-out tak ada 404")
r = anon.get(f"/api/office/file/{CO}?t={ods.jwt_encode({'co': CO, 'p': 'file', 'exp': time.time() - 5}, SECRET)}"); ok(r.status_code == 403, "token kedaluwarsa ditolak")
r = anon.get(f"/api/office/file/{CO}?t={ods.jwt_encode({'co': CO, 'p': 'file', 'exp': time.time() + 99}, 'salah')}"); ok(r.status_code == 403, "token tertanda tangan lain ditolak")
r = anon.get(f"/api/office/file/{CO}?t={tok}", headers={"Authorization": "Bearer abc.def.ghi"}); ok(r.status_code == 403, "JWT DS tak sah di header ditolak")

print("4. callback")
co0 = s.get_checkout(CO)
r = cb(anon, CO, {"status": 1, "key": f"tenA-co{CO}-s0"}, sign=False); ok(r.status_code == 403, "tanpa JWT DS 403")
r = cb(anon, CO, {"status": 1, "key": f"tenA-co{CO}-s0"}, t="ngawur"); ok(r.status_code == 403, "token link ngawur 403")
r = cb(anon, CO, {"status": 1, "key": "tenA-co999-s0"}); ok(r.status_code == 403, "key bukan milik check-out 403")
r = cb(anon, CO, {"status": 1, "key": f"tenB-co{CO}-s0"}); ok(r.status_code == 403, "callback berkey milik TENANT LAIN (id sama) ditolak")
r = cb(anon, CO, {"status": 1, "key": f"co{CO}-s0"}); ok(r.status_code == 403, "callback tanpa awalan tenant ditolak")
r = cb(anon, CO, {"status": 1, "key": f"tenA-co{CO}-s0"}); ok(r.status_code == 200 and r.get_json()["error"] == 0, "status 1 -> {error:0}")
r = cb(anon, CO, {"status": 1, "key": f"tenA-co{CO}-s0"}, hdr=False); ok(r.status_code == 200, "JWT di body (field token) juga diterima")
def mod1(d):
    p = next(p for p in d.paragraphs if p.text.startswith("Paragraf kedua"))
    for x in p.runs[1:]: x._r.getparent().remove(x._r)
    p.runs[0].text = "Paragraf kedua tentang lokasi studi di Kabupaten Contoh."
STUB["files"]["/cache/files/data/r1/output.docx"] = edited_docx(s.get_checkout(CO), mod1)
before = {k: s.get_block(v)["version"] for k, v in I.items()}
r = cb(anon, CO, {"status": 6, "key": f"tenA-co{CO}-s0", "url": "http://evil.example.com:9/cache/files/data/r1/output.docx?md5=x"})
ok(r.status_code == 200 and r.get_json()["error"] == 0, "status 6 diterima")
ok(any(p.startswith("/cache/files/data/r1/output.docx") for p in STUB["paths"]), "SSRF: host pada url diabaikan, diunduh dari DS internal")
ok(s.get_block(I["b2"])["text"].endswith("Kabupaten Contoh."), "forcesave (6) -> blok diubah")
ok(s.get_block(I["b1"])["version"] == before["b1"] and s.get_block(I["c1"])["version"] == before["c1"], "blok lain tak disentuh")
c1 = s.get_checkout(CO)
ok(c1["status"] == "active" and c1["mrev"] == co0["mrev"] + 1 and c1["rev"] == 0 and not c1["last_error"], "check-out tetap aktif, mrev+1, sesi sama")
ok("checkout" in EV, "event realtime disiarkan")
r = cb(anon, CO, {"status": 2, "key": f"tenA-co{CO}-s0", "url": "http://x/cache/files/data/r1/output.docx"})
c2 = s.get_checkout(CO)
ok(c2["rev"] == 1 and c2["status"] == "active" and c2["mrev"] == c1["mrev"] + 1, "status 2: merge + sesi ditutup (rev+1), kunci tetap")
ok(ods.doc_key(c2) == f"tenA-co{CO}-s1", "key sesi berikutnya berganti")
r = cb(anon, CO, {"status": 4, "key": f"tenA-co{CO}-s1"}); ok(s.get_checkout(CO)["rev"] == 2, "status 4 menutup sesi tanpa merge")
STUB["files"]["/cache/bad.docx"] = b"bukan docx"
r = cb(anon, CO, {"status": 2, "key": f"tenA-co{CO}-s2", "url": "http://x/cache/bad.docx"})
c3 = s.get_checkout(CO)
ok(r.status_code == 200 and c3["last_error"] and "gabung gagal" in c3["last_error"], f"gabung gagal -> galat dicatat, DS tetap dijawab {{error:0}}")
ok(os.path.isfile(os.path.join(W, "office", "rescue", f"co{CO}-last.docx")), "berkas Office diselamatkan")
ok(pic.get(f"/api/checkouts/{CO}/rescue").status_code == 200, "pemilik dapat mengunduh cadangan")
ok(lain.get(f"/api/checkouts/{CO}/rescue").status_code in (403, 404), "orang lain tidak")
r = cb(anon, CO, {"status": 7, "key": f"tenA-co{CO}-s3"}); ok("gagal menyimpan" in s.get_checkout(CO)["last_error"], "status 7 -> galat tercatat")

print("5. konkurensi merge")
cur = s.get_checkout(CO)
fp = os.path.join(W, "stale.docx"); open(fp, "wb").write(edited_docx(cur, lambda d: None))
plan = om.plan_merge(s, cur, fp, os.path.join(W, "mm"))
om.apply_merge(s, cur, plan, "pic", keep=True, expect_mrev=cur["mrev"])
try:
    om.apply_merge(s, cur, plan, "pic", keep=True, expect_mrev=cur["mrev"]); stale = False
except om.MergeError:
    stale = True
ok(stale, "rencana basi (mrev lama) ditolak & dibatalkan")

print("6. simpan & selesai")
s.co_set_error(CO, None)
STUB["cmds"].clear()
r = pic.post(f"/api/checkouts/{CO}/save", headers=HD)
ok(r.status_code == 200 and STUB["cmds"] and STUB["cmds"][0]["c"] == "forcesave" and STUB["cmds"][0]["key"] == ods.doc_key(s.get_checkout(CO)), "save -> perintah forcesave bertanda tangan ke DS")
STUB["cmd_reply"] = {"error": 4}
r = pic.post(f"/api/checkouts/{CO}/save", headers=HD); ok(r.get_json().get("unchanged") is True, "DS error 4 = tak ada perubahan")
STUB["cmd_reply"] = {"error": 0}
r = lain.post(f"/api/checkouts/{CO}/save", headers=HD); ok(r.status_code == 403, "bukan PIC tak bisa simpan")
def hook(pay):                                              # DS tiruan: setelah forcesave -> kirim callback status 6 berisi berkas hasil
    if pay.get("c") == "forcesave":
        c = s.get_checkout(CO)
        STUB["files"]["/cache/fin.docx"] = edited_docx(c, lambda d: next(p for p in d.paragraphs if p.text.startswith("Paragraf pertama")).runs.__getitem__(0).__setattr__("text", "Paragraf pertama metode survei rumah tangga."))
        threading.Thread(target=lambda: cb(cli(0), CO, {"status": 6, "key": ods.doc_key(c), "url": "http://x/cache/fin.docx"})).start()
STUB["cmd_hook"] = hook
STUB["cmds"].clear()
r = pic.post(f"/api/checkouts/{CO}/finish", json={}, headers=HD)
ok(r.status_code == 200 and r.get_json()["checkout"]["status"] == "merged", f"finish: forcesave -> merge -> merged ({r.status_code} {r.get_data(as_text=True)[:120]})")
ok(s.get_block(I["b1"])["text"].endswith("rumah tangga."), "perubahan terakhir ikut tergabung sebelum selesai")
ok([c["c"] for c in STUB["cmds"]] == ["forcesave", "drop"], "urutan perintah: forcesave lalu drop sesi")
r = pic.post(f"/api/checkouts/{CO}/finish", json={}, headers=HD); ok(r.status_code == 404, "selesai dua kali 404")
r = cb(anon, CO, {"status": 2, "key": f"tenA-co{CO}-s3", "url": "http://x/cache/fin.docx"}); ok(r.status_code == 200 and r.get_json()["error"] == 0, "callback sesudah selesai diabaikan (error:0)")
STUB["cmd_hook"] = None

print("7. finish ditolak bila ada galat gabung")
co2 = s.checkout_section(D, I["hB"], "pic")
s.co_set_error(co2["id"], "gabung gagal: contoh")
STUB["cmd_reply"] = {"error": 4}
r = pic.post(f"/api/checkouts/{co2['id']}/finish", json={}, headers=HD); ok(r.status_code == 409 and r.get_json()["can_force"], "409 + can_force")
r = pic.post(f"/api/checkouts/{co2['id']}/finish", json={"force": True}, headers=HD); ok(r.status_code == 200 and r.get_json()["checkout"]["status"] == "released", "force -> released")

print("8. ambil alih menjatuhkan sesi DS")
co3 = s.checkout_section(D, I["hB"], "pic"); STUB["cmds"].clear()
r = mgr.delete(f"/api/checkouts/{co3['id']}", headers=HD); ok(r.status_code == 200 and any(c["c"] == "drop" for c in STUB["cmds"]), "ambil alih -> perintah drop")

print("9. penyapu")
co4 = s.checkout_section(D, I["hB"], "pic", ttl_hours=-1)
s.co_seen(co4["id"], ttl_hours=-1)
STUB["cmds"].clear(); STUB["cmd_reply"] = {"error": 0}
done = office_api.sweep(s, wait_s=0.5)
ok(done == [co4["id"]] and s.get_checkout(co4["id"])["status"] == "expired", "kedaluwarsa -> expired")
ok([c["c"] for c in STUB["cmds"]] == ["forcesave", "drop"], "penyapu: forcesave + drop dulu")
ok(s.update_block(I["b2"], "ani", text="bebas lagi", expected_version=s.get_block(I["b2"])["version"]) > 0, "kunci lepas setelah expired")

print("10. callback bersamaan (forcesave + sesi ditutup tiba hampir bersamaan)")
import concurrent.futures as cf
co5 = s.checkout_section(D, I["hB"], "pic")
KEY = ods.doc_key(co5)
def snap(texts):
    def mut(d):
        ps = [p for p in d.paragraphs if p.style.name != "Heading 1" and p.text.strip()]
        for p, t in zip(ps, texts):
            if t is None: continue
            for x in p.runs[1:]: x._r.getparent().remove(x._r)
            p.runs[0].text = t
    return edited_docx(s.get_checkout(co5["id"]), mut)
P1 = s.get_block(I["b1"])["text"]; P2 = s.get_block(I["b2"])["text"]
STUB["files"]["/cache/same.docx"] = snap([P1 + " zS", None])
def post(url, status=6):
    return cb(cli(0), co5["id"], {"status": status, "key": KEY, "url": "http://x" + url}).get_json()
with cf.ThreadPoolExecutor(5) as ex:
    rs = list(ex.map(lambda _: post("/cache/same.docx"), range(5)))
c5 = s.get_checkout(co5["id"])
ok(all(r["error"] == 0 for r in rs) and not c5["last_error"], f"5 callback identik bersamaan: semua sukses, tanpa galat gabung ({c5['last_error']})")
ok(s.get_block(I["b1"])["text"] == P1 + " zS", "isi akhir = snapshot (tak ada teks hilang/ganda)")
STUB["files"]["/cache/a.docx"] = snap([P1 + " zS zA", None])
STUB["files"]["/cache/b.docx"] = snap([P1 + " zS zA", P2 + " zB"])
def slow(url, st, delay):
    time.sleep(delay); return post(url, st)
with cf.ThreadPoolExecutor(2) as ex:
    f1 = ex.submit(slow, "/cache/a.docx", 6, 0.0); f2 = ex.submit(slow, "/cache/b.docx", 2, 0.05)
    r1, r2 = f1.result(), f2.result()
c5 = s.get_checkout(co5["id"])
ok(r1["error"] == 0 and r2["error"] == 0 and not c5["last_error"], f"forcesave + close bersamaan: tanpa galat ({c5['last_error']})")
ok(s.get_block(I["b1"])["text"].endswith("zS zA") and s.get_block(I["b2"])["text"].endswith("zB"), "snapshot terakhir (lengkap) menang; kedua edit ada")
s.end_checkout(co5["id"], "pic")

print("11. atribusi per penyunting (history.changes DS) + riwayat gabungan")
co6 = s.checkout_section(D, I["hB"], "pic")
KEY6 = ods.doc_key(co6)
def snap6(texts):
    def mut(d):
        ps = [p for p in d.paragraphs if p.style.name != "Heading 1" and p.text.strip()]
        for p, t in zip(ps, texts):
            if t is None: continue
            for x in p.runs[1:]: x._r.getparent().remove(x._r)
            p.runs[0].text = t
    return edited_docx(s.get_checkout(co6["id"]), mut)
def chg(*names): return {"serverVersion": "x", "changes": [{"created": "2026-11-28 10:00:0%d" % i, "user": {"id": str(i), "name": n}} for i, n in enumerate(names)]}
def post6(url, status, history=None, key=None):
    payload = {"status": status, "key": key or KEY6, "url": "http://x" + url}
    if history is not None: payload["history"] = history
    return cb(cli(0), co6["id"], payload).get_json()
Q1 = s.get_block(I["b1"])["text"]; Q2 = s.get_block(I["b2"])["text"]
n0 = len(s.list_office_merges(D))
STUB["files"]["/cache/m1.docx"] = snap6([Q1 + " tambahan", None])
r = post6("/cache/m1.docx", 6, chg("pic", "cici", "pic"))
c6 = s.get_checkout(co6["id"])
ok(r["error"] == 0 and not c6["last_error"], f"gabungan pertama diterima ({c6['last_error']})")
ok(s.get_block(I["b1"])["text"].endswith("tambahan") and s.get_block(I["b1"])["version"] > 0, "blok berubah")
with s._tx() as c:
    ub = s._one(c, "SELECT updated_by FROM cms_blocks WHERE id=?", (I["b1"],))["updated_by"]
ok(ub == "pic, cici", f"pelaku blok = penyunting di interval (dua orang -> 'pic, cici'): {ub}")
ms = s.list_office_merges(D)
ok(len(ms) == n0 + 1 and ms[0]["authors"] == ["pic", "cici"] and ms[0]["merged_by"] == "pic" and ms[0]["via"] == "office", "riwayat gabungan: penyunting [pic, cici], pemilik pic")
ok(c6["chg_seen"] == 3, f"chg_seen = 3 ({c6['chg_seen']})")
STUB["files"]["/cache/m2.docx"] = snap6([Q1 + " tambahan", Q2 + " dari cici"])
r = post6("/cache/m2.docx", 6, chg("pic", "cici", "pic", "cici", "cici"))
with s._tx() as c:
    ub2 = s._one(c, "SELECT updated_by FROM cms_blocks WHERE id=?", (I["b2"],))["updated_by"]
    ub1 = s._one(c, "SELECT updated_by FROM cms_blocks WHERE id=?", (I["b1"],))["updated_by"]
ok(ub2 == "cici", f"interval kedua hanya cici -> blok P2 atas nama cici saja: {ub2}")
ok(ub1 == "pic, cici", "blok P1 (tak berubah di interval ini) tetap atas nama pelaku sebelumnya")
ms = s.list_office_merges(D)
ok(ms[0]["authors"] == ["cici"] and len(ms) == n0 + 2 and s.get_checkout(co6["id"])["chg_seen"] == 5, "riwayat kedua: [cici]; chg_seen = 5")
STUB["files"]["/cache/m3.docx"] = snap6([Q1 + " tambahan", Q2 + " dari cici"])
n1 = len(s.list_office_merges(D))
post6("/cache/m3.docx", 2, chg("pic", "cici", "pic", "cici", "cici"))
c6 = s.get_checkout(co6["id"])
ok(len(s.list_office_merges(D)) == n1 and c6["rev"] == 1 and c6["chg_seen"] == 0, "status 2 tanpa selisih: tak ada riwayat baru; sesi ditutup (rev+1, chg_seen=0)")
KEY6b = ods.doc_key(c6)
STUB["files"]["/cache/m4.docx"] = snap6([Q1 + " tambahan lagi", Q2 + " dari cici"])
post6("/cache/m4.docx", 6, chg("pic"), key=KEY6b)
ms = s.list_office_merges(D)
ok(ms[0]["authors"] == ["pic"], f"sesi baru: daftar dimulai lagi dari 0 -> [pic] ({ms[0]['authors']})")
STUB["files"]["/cache/m5.docx"] = snap6([Q1 + " tambahan lagi!", Q2 + " dari cici"])
post6("/cache/m5.docx", 6, None, key=KEY6b)
ms = s.list_office_merges(D)
ok(ms[0]["authors"] == ["pic"] and ms[0]["merged_by"] == "pic", "tanpa history di payload: pelaku = pemilik check-out")
hist = s.history(I["b1"])
ok(any("oleh pic, cici" in (h["note"] or "") for h in hist), "catatan riwayat blok memuat 'office oleh pic, cici'")

print("12. API panel Lihat perubahan")
r = mgr.get(f"/api/docs/{D}/office-changes?limit=10"); j = r.get_json()
ok(r.status_code == 200 and len(j["merges"]) >= 4 and j["merges"][0]["id"] > j["merges"][1]["id"], "daftar: terbaru dulu")
mid = next(m["id"] for m in j["merges"] if m["authors"] == ["pic", "cici"])
r = mgr.get(f"/api/office-changes/{mid}"); d = r.get_json()["merge"]
u = d["detail"]["upd"][0]
ok(r.status_code == 200 and u["old"] != u["new"] and any(x["t"] == "ins" and "tambahan" in x["s"] for x in u["diff"]), "rincian: teks lama/baru + beda per kata (ins 'tambahan')")
ok("".join(x["s"] for x in u["diff"] if x["t"] in ("eq", "ins")) == u["new"] and "".join(x["s"] for x in u["diff"] if x["t"] in ("eq", "del")) == u["old"], "diff dapat disusun ulang persis menjadi lama dan baru")
r = anon.get(f"/api/office-changes/{mid}"); ok(r.status_code == 401, "tanpa login 401")
r = mgr.get(f"/api/office-changes/999999"); ok(r.status_code == 404, "id tak ada 404")
s.end_checkout(co6["id"], "pic")

print("13. kesehatan DS + pesan ramah bila DS mati + pembersihan berkas cadangan")
ods._HEALTH["t"] = 0
co7 = s.checkout_section(D, I["hB"], "pic")
ok(pic.get(f"/api/docs/{D}/checkouts").get_json()["office_ready"] is True, "DS sehat -> office_ready true")
STUB["files"].pop("/healthcheck"); ods._HEALTH["t"] = 0
ok(ods.healthy() is False, "healthcheck 404 -> healthy() false")
j = pic.get(f"/api/docs/{D}/checkouts").get_json()
ok(j["office_ready"] is False and j["enabled"] is True, "DS mati: tombol Office online disembunyikan (office_ready false), fitur tetap enabled (jalur unduh/unggah)")
r = pic.get(f"/api/checkouts/{co7['id']}/office-config")
ok(r.status_code == 503 and r.get_json()["code"] == "office_down" and "Unduh" in r.get_json()["error"], "office-config: 503 office_down + saran jalur unduh/unggah")
STUB["files"]["/healthcheck"] = b"true"; ods._HEALTH["t"] = 0
ok(ods.healthy() is True, "DS pulih -> healthy() true lagi")
ods._HEALTH["t"] = time.time(); STUB["files"].pop("/healthcheck")
ok(ods.healthy() is True, "hasil di-cache (tak memukul DS tiap muat halaman)")
STUB["files"]["/healthcheck"] = b"true"; ods._HEALTH["t"] = 0
s.end_checkout(co7["id"], "pic")
rd = os.path.join(W, "office", "rescue")
os.makedirs(rd, exist_ok=True)
for n, age in (("co9-lama.docx", 45), ("co9-baru.docx", 2)):
    pth = os.path.join(rd, n); open(pth, "w").write("x"); tt = time.time() - age * 86400; os.utime(pth, (tt, tt))
with app.app_context():
    nrm = office_api.prune_rescue(30)
ok(nrm >= 1 and not os.path.exists(os.path.join(rd, "co9-lama.docx")) and os.path.exists(os.path.join(rd, "co9-baru.docx")), "berkas cadangan > 30 hari dihapus, yang baru tetap")

print(f"\n{N[0]} lulus, {N[1]} gagal")
sys.exit(1 if N[1] else 0)
