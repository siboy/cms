"""Uji NYATA atribusi per penyunting + simpan otomatis 30 dtk + panel 'Lihat perubahan' (browser Playwright; data dari office_coedit_setup.py).
A edit -> (simpan otomatis, tanpa klik Simpan) -> gabungan atas nama A saja; lalu B -> B saja; lalu A & B bersamaan; lalu admin membuka panel."""
import asyncio, json, os, re, time
from playwright.async_api import async_playwright

BASE = os.environ.get("BASE", "https://cms.sdrive.team"); D = "/data"
S = json.load(open(f"{D}/setup.json")); DOC, I, PW = S["doc"], S["ids"], S["pw"]
H = {"X-CMS": "1", "Content-Type": "application/json"}
RES = []
def ok(c, name, extra=""):
    RES.append(bool(c)); print(("  ok    " if c else "  GAGAL ") + name + (f"  [{extra}]" if extra and not c else ""), flush=True)

async def api(ctx, m, path, body=None):
    r = await getattr(ctx.request, m)(BASE + "/api" + path, data=json.dumps(body) if body is not None else None, headers=H)
    try: j = await r.json()
    except Exception: j = {}
    return r.status, j
async def merges(ctx): return (await api(ctx, "get", f"/docs/{DOC}/office-changes?limit=50"))[1].get("merges", [])
async def blocks(ctx): return {b["id"]: b["text"] for b in (await api(ctx, "get", f"/docs/{DOC}/blocks"))[1].get("blocks", [])}
async def wait_text(ctx, bid, needle, timeout=80):
    t = time.time()
    while time.time() - t < timeout:
        if needle in (await blocks(ctx)).get(bid, ""): return time.time() - t
        await asyncio.sleep(2)
    return None

async def main():
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=["--no-sandbox"])
        C = {}
        for u in ("a", "b", "mgr"):
            C[u] = await br.new_context(viewport={"width": 1280, "height": 800}, locale="id-ID")
            st, _ = await api(C[u], "post", "/login", {"username": f"zz_uji_{u}", "password": PW[f"zz_uji_{u}"]}); assert st == 200
        st, j = await api(C["a"], "post", f"/docs/{DOC}/checkouts", {"root_id": I["hB"]}); CO = j["checkout"]["id"]; ok(st == 201, "A check-out BAB B")
        P = {}
        async def open_ed(u):
            P[u] = await C[u].new_page(); P[u].on("dialog", lambda d: asyncio.create_task(d.accept()))
            P[u].on("console", lambda m, u=u: print(f"   [{u}] console:", m.text[:140], flush=True) if m.type == "error" and "cloudflare" not in m.text else None)
            await P[u].goto(f"{BASE}/office/{CO}", wait_until="domcontentloaded")
            await P[u].wait_for_selector('iframe[name="frameEditor"]', timeout=90000)
            try:
                await P[u].frame_locator('iframe[name="frameEditor"]').locator("#id_viewer_overlay").wait_for(state="visible", timeout=120000)
            except Exception:
                print(f"   [{u}] editor tak termuat; frames:", [f.url[:80] for f in P[u].frames], "| st:", (await P[u].inner_text("#st")).strip()[:80], flush=True)
                await P[u].screenshot(path=f"{D}/out/gagal_{u}.png"); raise
        await asyncio.gather(open_ed("a"), open_ed("b"))
        await asyncio.sleep(3)
        fr = {u: P[u].frame_locator('iframe[name="frameEditor"]') for u in P}
        async def focus(u): await fr[u].locator("#id_viewer_overlay").click(position={"x": 400, "y": 250}); await asyncio.sleep(0.3)
        async def type_at(u, para, text, key="End"):
            await focus(u); await P[u].keyboard.press("Control+Home")
            for _ in range(para): await P[u].keyboard.press("ArrowDown")
            await P[u].keyboard.press(key); await P[u].keyboard.type(text, delay=60)
        n0 = len(await merges(C["mgr"]))
        print("== 1. A mengedit P1; TIDAK menekan Simpan -> simpan otomatis (30 dtk)", flush=True)
        await type_at("a", 1, " zA1"); w = await wait_text(C["mgr"], I["p1"], "zA1")
        ok(w is not None, f"hasil A tergabung otomatis tanpa klik Simpan ({w and round(w)} dtk)")
        m = await merges(C["mgr"]); new = m[:len(m) - n0]
        ok(new and new[0]["authors"] == ["zz_uji_a"], "gabungan atas nama A saja", str([x["authors"] for x in new]))
        print("== 2. B mengedit P2 (sesi sama) -> gabungan atas nama B saja", flush=True)
        await type_at("b", 2, " zB1"); w = await wait_text(C["mgr"], I["p2"], "zB1")
        ok(w is not None, f"hasil B tergabung otomatis ({w and round(w)} dtk)")
        m = await merges(C["mgr"]); ok(m and m[0]["authors"] == ["zz_uji_b"], "gabungan terbaru atas nama B saja (bukan 'A, B')", str(m[0]["authors"] if m else None))
        ok(len(m) - n0 == 2, f"dua gabungan terpisah, bukan satu ({len(m) - n0})")
        print("== 3. A (P3) dan B (P4) mengetik BERSAMAAN", flush=True)
        await asyncio.gather(type_at("a", 3, " zA3"), type_at("b", 4, " zB4"))
        w1 = await wait_text(C["mgr"], I["p3"], "zA3"); w2 = await wait_text(C["mgr"], I["p4"], "zB4")
        ok(w1 is not None and w2 is not None, "kedua edit tergabung otomatis")
        m = await merges(C["mgr"]); last = [x for x in m[:len(m) - n0 - 2]]
        auth = [x["authors"] for x in last]; print("   gabungan bersamaan:", auth, flush=True)
        flat = {a for x in auth for a in x}
        ok({"zz_uji_a", "zz_uji_b"} <= flat, "kedua penyunting tercatat pada gabungan interval ini", str(auth))
        print("== 4. admin membuka panel 'Lihat perubahan'", flush=True)
        pg = await C["mgr"].new_page(); await pg.goto(f"{BASE}/?doc={DOC}", wait_until="domcontentloaded")
        await pg.wait_for_selector("#bchg:not([hidden])", timeout=60000)
        await pg.click("#bchg"); await pg.wait_for_selector("#chlist div", timeout=30000); await asyncio.sleep(1)
        txt = await pg.inner_text("#chlist")
        ok("zz_uji_a" in txt and "zz_uji_b" in txt, "panel menampilkan nama penyunting")
        await pg.locator("#chlist > div").first.locator("div").first.click(); await asyncio.sleep(1.5)
        await pg.screenshot(path=f"{D}/out/panel.png")
        det = await pg.inner_text("#chlist")
        ok("zA3" in det or "zB4" in det or "zB1" in det or "zA1" in det, "rincian terbuka: teks yang ditambahkan terlihat")
        ok(await pg.locator("#chlist ins.dfi").count() > 0, "ada teks tambahan bertanda (ins)")
        await pg.select_option("#chauth", "zz_uji_a"); await asyncio.sleep(0.5)
        ft = await pg.inner_text("#chlist")
        ok(re.search(r"👤 zz_uji_b\s*\n", ft) is None and "zz_uji_a" in ft, "filter penyunting: gabungan B-saja tersembunyi; gabungan yang memuat A (termasuk 'A, B') tetap tampil")
        await P["a"].click("#bfin")
        try: await P["a"].wait_for_url("**/?doc=*", timeout=90000); ok(True, "A: Selesai")
        except Exception: ok(False, "A: Selesai")
        await br.close()
    print(f"\n{sum(RES)} lolos, {len(RES) - sum(RES)} gagal", flush=True)
asyncio.run(main())
