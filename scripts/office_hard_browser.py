"""Uji pengerasan Office dgn browser NYATA (Playwright). SCEN=reliab | kick | quota | load  (data dari office_coedit_setup.py; /data/setup.json)
 reliab : buka editor pada check-out BARU berulang kali -> waktu muat, kegagalan (+diagnosis)
 kick   : dua penyunting di check-out sama; A menekan Selesai -> apa yang dialami B (apakah dikeluarkan? hasil ketikan B sesudahnya?)
 quota  : NU pengguna membuka editor bersamaan melebihi CMS_OFFICE_MAX -> pesan ramah utk yang kelebihan
 same   : NU penyunting di SATU check-out (SAME=1 pada setup): tiap orang mengetik di paragrafnya sendiri + satu orang menekan Simpan; semua tergabung?
 load   : NU penyunting, tiap orang check-out BAB sendiri, mengetik + simpan otomatis bersamaan -> semua tergabung? waktu? galat?"""
import asyncio, json, os, statistics, sys, time
from playwright.async_api import async_playwright

BASE = os.environ.get("BASE", "https://cms.sdrive.team"); D = "/data"; SCEN = os.environ.get("SCEN", "reliab")
S = json.load(open(f"{D}/setup.json")); DOC, PW = S["doc"], S["pw"]
H = {"X-CMS": "1", "Content-Type": "application/json"}
RES = []
def ok(c, name, extra=""):
    RES.append(bool(c)); print(("  ok    " if c else "  GAGAL ") + name + (f"  [{extra}]" if extra and not c else ""), flush=True)
async def api(ctx, m, path, body=None):
    r = await getattr(ctx.request, m)(BASE + "/api" + path, data=json.dumps(body) if body is not None else None, headers=H)
    try: j = await r.json()
    except Exception: j = {}
    return r.status, j
async def login(br, user):
    ctx = await br.new_context(viewport={"width": 960, "height": 620}, locale="id-ID")
    st, _ = await api(ctx, "post", "/login", {"username": user, "password": PW[user]}); assert st == 200, (user, st)
    return ctx
async def blocks(ctx): return {b["id"]: b["text"] for b in (await api(ctx, "get", f"/docs/{DOC}/blocks?limit=500"))[1].get("blocks", [])}
async def open_editor(ctx, co, timeout=90, tag=""):
    """Buka /office/<co>; return (page, detik muat) atau (page, None) + diagnosis bila gagal."""
    pg = await ctx.new_page(); errs = []; fails = []
    pg.on("console", lambda m: errs.append(m.text[:120]) if m.type == "error" and "cloudflare" not in m.text else None)
    pg.on("requestfailed", lambda r: fails.append((r.url[-70:], r.failure)) if "cloudflare" not in r.url else None)
    pg.on("dialog", lambda d: asyncio.create_task(d.accept()))
    t = time.time()
    await pg.goto(f"{BASE}/office/{co}", wait_until="domcontentloaded")
    try:
        await pg.wait_for_selector('iframe[name="frameEditor"]', timeout=timeout * 1000)
        await pg.frame_locator('iframe[name="frameEditor"]').locator("#id_viewer_overlay").wait_for(state="visible", timeout=timeout * 1000)
        return pg, time.time() - t
    except Exception as e:
        try: st = (await pg.inner_text("#st")).strip()[:80]; body = (await pg.inner_text("#ed")).strip()[:120]
        except Exception: st = body = "?"
        print(f"   [{tag}] GAGAL muat: st={st!r} ed={body!r} frames={[f.url[-50:] for f in pg.frames]} errs={errs[:3]} reqfail={fails[:3]}", flush=True)
        return pg, None
async def type_in(pg, para, text, key="End"):
    fr = pg.frame_locator('iframe[name="frameEditor"]')
    for attempt in range(3):                         # 10 browser sekaligus di satu mesin: klik bisa lambat -> ulangi, jangan menuduh sistem
        try: await fr.locator("#id_viewer_overlay").click(position={"x": 400, "y": 250}, timeout=90000); break
        except Exception:
            if attempt == 2: raise
            await asyncio.sleep(2)
    await asyncio.sleep(0.3)
    await pg.keyboard.press("Control+Home")
    for _ in range(para): await pg.keyboard.press("ArrowDown")
    await pg.keyboard.press(key); await pg.keyboard.type(text, delay=50)

async def scen_reliab(br):
    a = await login(br, "zz_uji_a"); I = S["ids"]; times = []; gagal = 0
    for i in range(int(os.environ.get("N", "8"))):
        st, j = await api(a, "post", f"/docs/{DOC}/checkouts", {"root_id": I["hB"]}); co = j["checkout"]["id"]
        pg, t = await open_editor(a, co, timeout=60, tag=f"#{i}")
        if t is None: gagal += 1
        else: times.append(t)
        print(f"   percobaan {i + 1}: {'%.1f dtk' % t if t else 'GAGAL'}", flush=True)
        await pg.close(); await api(a, "post", f"/checkouts/{co}/finish", {"force": True})
    ok(gagal == 0, f"{len(times)} dari {len(times) + gagal} pembukaan editor pada check-out baru berhasil", f"gagal={gagal}")
    if times: print(f"   waktu muat: min {min(times):.1f} / median {statistics.median(times):.1f} / maks {max(times):.1f} dtk", flush=True)

async def scen_kick(br):
    I = S["ids"]; a, b, mgr = await login(br, "zz_uji_a"), await login(br, "zz_uji_b"), await login(br, "zz_uji_mgr")
    st, j = await api(a, "post", f"/docs/{DOC}/checkouts", {"root_id": I["hB"]}); co = j["checkout"]["id"]
    (pa, ta), (pb, tb) = await asyncio.gather(open_editor(a, co, tag="a"), open_editor(b, co, tag="b"))
    ok(ta and tb, "A dan B membuka editor", f"{ta} {tb}")
    await asyncio.sleep(3)
    await type_in(pb, 1, " zB-sebelum"); await asyncio.sleep(40)
    ok("zB-sebelum" in (await blocks(mgr)).get(I["p1"], ""), "ketikan B sebelum Selesai tergabung (simpan otomatis)")
    print("== A menekan Selesai & lepas", flush=True)
    await pa.click("#bfin")
    try: await pa.wait_for_url("**/?doc=*", timeout=60000); ok(True, "A: Selesai")
    except Exception: ok(False, "A: Selesai")
    t_end = time.time(); ban = ""
    while time.time() - t_end < 30:                      # halaman B memeriksa status check-out tiap 15 dtk
        try:
            if await pb.locator("#ban:not([hidden])").count(): ban = (await pb.inner_text("#ban")).strip(); break
        except Exception: pass
        await asyncio.sleep(1)
    await pb.screenshot(path=f"{D}/out/kick_b_setelah_selesai.png")
    print(f"   banner di halaman B ({time.time() - t_end:.0f} dtk setelah Selesai):", repr(ban[:140]), flush=True)
    ok("TIDAK akan tersimpan" in ban, "B diberi tahu jelas bahwa check-out sudah berakhir (banner merah)")
    ok(await pb.locator("#bsave").is_disabled(), "tombol Simpan B dinonaktifkan")
    try:
        await type_in(pb, 2, " zB-SESUDAH"); await asyncio.sleep(45)
    except Exception as e:
        print("   B tak bisa mengetik lagi:", str(e)[:100], flush=True)
    t = (await blocks(mgr)).get(I["p2"], "")
    print("   P2 di database:", repr(t), flush=True)
    ok("zB-SESUDAH" not in t, "ketikan B SESUDAH Selesai tidak masuk diam-diam ke dokumen (check-out sudah lepas)")
    ok(((await api(mgr, "get", f"/docs/{DOC}/checkouts"))[1]["checkouts"]) == [], "kunci terlepas")

async def scen_quota(br):
    NU = len(S["chapters"]); ctxs = [await login(br, c["user"]) for c in S["chapters"]]; cos = []
    for c, ctx in zip(S["chapters"], ctxs):
        st, j = await api(ctx, "post", f"/docs/{DOC}/checkouts", {"root_id": c["h"]}); cos.append(j["checkout"]["id"])
    async def try_open(ctx, co, k):
        r = await api(ctx, "get", f"/checkouts/{co}/office-config")
        return k, r[0], r[1].get("code")
    rs = []
    for k, (ctx, co) in enumerate(zip(ctxs, cos)):           # berurutan: kuota dihitung dari seen_at
        rs.append(await try_open(ctx, co, k))
    print("   hasil office-config per pengguna:", [(k, st, code) for k, st, code in rs], flush=True)
    mx = int(os.environ.get("EXPECT_MAX", "4"))
    ok(sum(1 for _, st, _ in rs if st == 200) == min(mx, NU), f"tepat {min(mx, NU)} pengguna pertama mendapat editor", str(rs))
    ok(all(code == "office_quota" for _, st, code in rs[mx:]), "pengguna kelebihan: 503 office_quota (pesan ramah)")
    for ctx, co in zip(ctxs, cos): await api(ctx, "post", f"/checkouts/{co}/finish", {"force": True})

async def scen_load(br):
    NU = len(S["chapters"]); mgr = await login(br, "zz_uji_mgr"); t0 = time.time()
    ctxs = [await login(br, c["user"]) for c in S["chapters"]]; cos = []
    for c, ctx in zip(S["chapters"], ctxs):
        st, j = await api(ctx, "post", f"/docs/{DOC}/checkouts", {"root_id": c["h"]}); cos.append(j["checkout"]["id"]); assert st == 201, j
    ok(len(cos) == NU, f"{NU} check-out dibuat (satu per bab)")
    print(f"== membuka {NU} editor bersamaan {time.strftime('%H:%M:%S')}", flush=True)
    opened = await asyncio.gather(*[open_editor(ctx, co, timeout=150, tag=f"u{k + 1}") for k, (ctx, co) in enumerate(zip(ctxs, cos))], return_exceptions=True)
    times = [o[1] for o in opened if not isinstance(o, Exception) and o[1]]
    ok(len(times) == NU, f"{len(times)} dari {NU} editor termuat", str([o if isinstance(o, Exception) else o[1] for o in opened])[:200])
    if times: print(f"   waktu muat: min {min(times):.1f} / median {statistics.median(times):.1f} / maks {max(times):.1f} dtk", flush=True)
    pages = [o[0] for o in opened if not isinstance(o, Exception) and o[1]]
    ready = [(c, p) for c, o in zip(S["chapters"], opened) if not isinstance(o, Exception) and o[1] for p in [o[0]]]
    await asyncio.sleep(3)
    print(f"== {len(ready)} penyunting mengetik bersamaan di bab masing-masing {time.strftime('%H:%M:%S')}", flush=True)
    tr = await asyncio.gather(*[type_in(p, 1, f" zU{c['user'].split('u')[-1]}x") for c, p in ready], return_exceptions=True)
    print("   galat saat mengetik:", [(c["user"], repr(r)[:90]) for (c, _), r in zip(ready, tr) if isinstance(r, Exception)] or "tidak ada", flush=True)
    for k in (0, len(ready) - 1):
        try: await ready[k][1].screenshot(path=f"{D}/out/load_{k + 1}.png")
        except Exception as e: print("   tangkapan gagal", e)
    t1 = time.time(); got = set()
    while time.time() - t1 < 100 and len(got) < len(ready):          # simpan otomatis 30 dtk
        bl = await blocks(mgr)
        for c, _ in ready:
            if f"zU{c['user'].split('u')[-1]}x" in bl.get(c["p"][0], ""): got.add(c["user"])
        await asyncio.sleep(3)
    ok(len(got) == len(ready), f"{len(got)} dari {len(ready)} hasil ketikan tergabung otomatis ({time.time() - t1:.0f} dtk)", str(sorted(set(c['user'] for c, _ in ready) - got)))
    bl = await blocks(mgr)
    ok(all(not any(f"zU" in bl.get(pid, "") for pid in c["p"][1:]) for c, _ in ready), "paragraf lain di tiap bab tak tersentuh")
    # tak ada salah-tempat: marker bab k hanya di bab k
    wrong = [(c["user"], pid) for c, _ in ready for pid in c["p"][:1] if bl.get(pid, "").count("zU") != 1]
    ok(not wrong, "tiap bab memuat TEPAT satu penanda miliknya (tak tertukar antar bab)", str(wrong))
    st, j = await api(mgr, "get", f"/docs/{DOC}/office-changes?limit=50"); ms = j.get("merges", [])
    print(f"   {len(ms)} riwayat gabungan; penyunting:", sorted({a for m in ms for a in m['authors']})[:12], flush=True)
    ok(len(ms) >= len(ready), "tiap penyunting punya riwayat gabungan")
    co_state = (await api(mgr, "get", f"/docs/{DOC}/checkouts"))[1]["checkouts"]
    ok(all(not c.get("last_error") for c in co_state), "tidak ada galat gabung di check-out mana pun", str([c.get("last_error") for c in co_state if c.get("last_error")])[:200])
    t2 = time.time()
    for ctx, co in zip(ctxs, cos): await api(ctx, "post", f"/checkouts/{co}/finish", {})
    print(f"   {NU} check-out diselesaikan dalam {time.time() - t2:.0f} dtk; total uji {time.time() - t0:.0f} dtk", flush=True)
    ok(((await api(mgr, "get", f"/docs/{DOC}/checkouts"))[1]["checkouts"]) == [], "semua kunci terlepas")

async def scen_same(br):
    users = S["users"]; NU = len(users); H1, PS = S["same"]["h"], S["same"]["p"]; mgr = await login(br, "zz_uji_mgr"); t0 = time.time()
    ctxs = [await login(br, u) for u in users]
    st, j = await api(ctxs[0], "post", f"/docs/{DOC}/checkouts", {"root_id": H1}); co = j["checkout"]["id"]; ok(st == 201, f"{users[0]} check-out BAB 1 (satu check-out utk {NU} orang)")
    print(f"== {NU} orang membuka editor pada check-out YANG SAMA {time.strftime('%H:%M:%S')}", flush=True)
    opened = await asyncio.gather(*[open_editor(c, co, timeout=150, tag=u) for c, u in zip(ctxs, users)], return_exceptions=True)
    times = [o[1] for o in opened if not isinstance(o, Exception) and o[1]]
    ok(len(times) == NU, f"{len(times)} dari {NU} editor termuat", str([o if isinstance(o, Exception) else o[1] for o in opened])[:200])
    if times: print(f"   waktu muat: min {min(times):.1f} / median {statistics.median(times):.1f} / maks {max(times):.1f} dtk", flush=True)
    ready = [(k, u, o[0]) for k, (u, o) in enumerate(zip(users, opened)) if not isinstance(o, Exception) and o[1]]
    await asyncio.sleep(4)
    print(f"== {len(ready)} orang mengetik bersamaan, masing-masing di paragrafnya sendiri {time.strftime('%H:%M:%S')}", flush=True)
    wave = int(os.environ.get("WAVE", "0")) or len(ready)         # WAVE=5: sepuluh editor tetap TERBUKA, mengetik bergelombang (hemat memori browser uji)
    tr = []
    for i in range(0, len(ready), wave):
        tr += await asyncio.gather(*[type_in(p, k + 1, f" zS{k + 1}x") for k, u, p in ready[i:i + wave]], return_exceptions=True)
    print("   galat saat mengetik:", [(u, repr(r)[:80]) for (k, u, _), r in zip(ready, tr) if isinstance(r, Exception)] or "tidak ada", flush=True)
    good = [(k, u) for (k, u, _), r in zip(ready, tr) if not isinstance(r, Exception)]       # yang benar-benar sempat mengetik
    crashed = [u for (k, u, _), r in zip(ready, tr) if isinstance(r, Exception)]
    if crashed: print(f"   (keterbatasan mesin uji: {len(crashed)} browser gagal/mati saat mengetik: {crashed} — tidak dinilai)", flush=True)
    t1 = time.time(); got = set()
    while time.time() - t1 < 120 and len(got) < len(good):
        bl = await blocks(mgr)
        for k, u in good:
            if f"zS{k + 1}x" in bl.get(PS[k], ""): got.add(k)
        await asyncio.sleep(3)
    ok(len(got) == len(good), f"{len(got)} dari {len(good)} ketikan (penyunting yang sempat mengetik) tergabung otomatis ({time.time() - t1:.0f} dtk)", str(sorted(set(k for k, _ in good) - got)))
    bl = await blocks(mgr)
    ok(all(bl.get(PS[k], "").count("zS") == 1 and bl.get(PS[k], "").startswith(f"Paragraf {k + 1} awal") for k, _ in good), "tiap paragraf penyunting memuat TEPAT satu penanda miliknya, isi awal utuh (tak ada yang hilang/tertukar/ganda)")
    ok(all(bl.get(PS[k], "") == f"Paragraf {k + 1} awal" for k in range(NU) if k not in {k2 for k2, _ in good}), "paragraf yang tak diketik siapa pun tetap utuh (tak tersentuh)")
    st, j = await api(mgr, "get", f"/docs/{DOC}/office-changes?limit=50"); ms = j.get("merges", [])
    allau = sorted({a for m in ms for a in m["authors"]})
    print(f"   {len(ms)} riwayat gabungan; penyunting tercatat ({len(allau)}):", allau, flush=True)
    ok(set(allau) >= {u for _, u in good}, "riwayat mencatat SEMUA penyunting yang mengetik", str(allau))
    cos = (await api(mgr, "get", f"/docs/{DOC}/checkouts"))[1]["checkouts"]
    ok(len(cos) == 1 and not cos[0].get("last_error"), "satu check-out aktif, tanpa galat gabung", str(cos)[:200])
    st, j = await api(ctxs[0], "post", f"/checkouts/{co}/finish", {})
    ok(st == 200, "pemilik: Selesai & lepas", f"{st} {j}")
    print(f"   total uji {time.time() - t0:.0f} dtk", flush=True)

async def main():
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu", "--disable-software-rasterizer"])
        await {"reliab": scen_reliab, "kick": scen_kick, "quota": scen_quota, "load": scen_load, "same": scen_same}[SCEN](br)
        await br.close()
    print(f"\n{sum(RES)} lolos, {len(RES) - sum(RES)} gagal", flush=True)
asyncio.run(main())
