"""Uji API DS OnlyOffice bersama di cmspanel (folder tenant TIRUAN, docker/skrip di-stub):  python3 scripts/panel_office_test.py"""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
td = tempfile.mkdtemp()
os.environ["CMS_TENANTS_DIR"] = td; os.environ["PANEL_PASSWORD"] = "x"
from cmspanel import panel  # noqa: E402

N = [0, 0]
def ok(c, n):
    N[0 if c else 1] += 1; print(("  ok   " if c else "  GAGAL ") + n)

calls = []
state = {"exists": True}
def fake_sh(args, timeout=60, cwd=None, env=None):
    calls.append((args, (env or {}).get("BASE")))
    if args[:3] == ["docker", "inspect", "office-shared"]:
        return (0, "running\tbridge cms-uji_net ") if state["exists"] else (1, "")
    return 0, "[OK] fake"
panel.sh = fake_sh
for slug, extra in (("uji", "CMS_MODULES=office_edit\nCMS_OFFICE_JWT_SECRET=rahasia\nCMS_OFFICE_MAX=6\nCMS_OFFICE_URL=https://office.example\n"), ("dua", "CMS_MODULES=none\n")):
    os.makedirs(os.path.join(td, slug)); open(os.path.join(td, slug, ".env"), "w").write(f"TENANT={slug}\nTENANT_PORT=8999\n{extra}")
    open(os.path.join(td, slug, "compose.yml"), "w").write("services: {}\n")
for shared in ("_hub", "_shared"):                     # folder bersama di BASE bukan tenant (bug nyata di server: 400 slug tidak valid)
    os.makedirs(os.path.join(td, shared)); open(os.path.join(td, shared, ".env"), "w").write("X=1\n")
cl = panel.app.test_client(); H = {"X-PANEL": "1"}
ok(cl.get("/api/office").status_code == 401, "butuh login")
with cl.session_transaction() as s: s["ok"] = True
j = cl.get("/api/office").get_json()
byslug = {t["slug"]: t for t in j["tenants"]}
ok(j["ds"] == {"exists": True, "status": "running"}, "status DS terbaca")
ok(sorted(byslug) == ["dua", "uji"], f"folder _hub/_shared bukan tenant ({sorted(byslug)})")
ok(byslug["uji"]["attached"] is True and byslug["uji"]["max"] == "6" and byslug["uji"]["module"] is True, "tenant uji: tersambung, batas 6, modul aktif")
ok(byslug["dua"]["attached"] is False and byslug["dua"]["module"] is False, "tenant dua: belum tersambung, modul terkunci")
state["exists"] = False
ok(cl.get("/api/office").get_json()["ds"]["exists"] is False, "DS belum dipasang terdeteksi")
state["exists"] = True
calls.clear()
r = cl.post("/api/tenants/dua/office", json={"action": "attach", "max": 5}, headers=H)
ok(r.status_code == 200 and any(a[0][:5] == ["bash", os.path.join(panel.REPO, "scripts", "office-ds.sh"), "attach", "dua", "5"][:5] and a[0][2:5] == ["attach", "dua", "5"] for a in calls), "attach memanggil office-ds.sh attach dua 5")
ok(calls and calls[-1][1] is not None or any(c[1] == td for c in calls), "BASE tenant diteruskan ke skrip")
for bad in ({"action": "attach", "max": 0}, {"action": "attach", "max": 99}, {"action": "attach", "max": "x"}, {"action": "hapus"}, {}):
    ok(cl.post("/api/tenants/dua/office", json=bad, headers=H).status_code == 400, f"ditolak 400: {bad}")
ok(cl.post("/api/tenants/..%2Fetc/office", json={"action": "detach"}, headers=H).status_code in (400, 404), "slug tak valid ditolak")
calls.clear()
r = cl.post("/api/tenants/uji/office", json={"action": "detach"}, headers=H)
ok(r.status_code == 200 and any(a[0][2:4] == ["detach", "uji"] for a in calls), "detach memanggil office-ds.sh detach uji")
ok(cl.post("/api/tenants/dua/office", json={"action": "detach"}).status_code == 403, "tanpa header X-PANEL ditolak")
calls.clear()
r = cl.post("/api/office/up", headers=H); ok(r.status_code == 200 and any(a[0][2:3] == ["up"] for a in calls), "office/up memanggil office-ds.sh up")
html = cl.get("/modules").get_data(as_text=True)
ok("Office online" in html and "api/office" in html, "halaman Fitur & modul memuat kartu Office online")
print(f"\n{N[0]} lulus, {N[1]} gagal"); sys.exit(1 if N[1] else 0)
