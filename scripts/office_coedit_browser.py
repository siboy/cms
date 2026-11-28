"""Uji co-editing NYATA: beberapa browser (Chromium headless) membuka check-out SAMA lewat https://<tenant> + https://office.<domain>,
mengetik bersamaan, menyimpan bersamaan, lalu memeriksa hasil gabung di database lewat API.
Jalankan di container Playwright (lihat docs/rencana-office-hybrid.md): data uji dari scripts/office_coedit_setup.py (/data/setup.json)."""
import asyncio, json, os, sys, time
from playwright.async_api import async_playwright

BASE = os.environ.get("BASE", "https://cms.sdrive.team")
D = "/data"
S = json.load(open(f"{D}/setup.json"))
DOC, I, PW = S["doc"], S["ids"], S["pw"]
H = {"X-CMS": "1", "Content-Type": "application/json"}
RES = []
def ok(c, name, extra=""):
    RES.append(bool(c)); print(("  ok    " if c else "  GAGAL ") + name + (f"  [{extra}]" if extra and not c else ""), flush=True)
def t0(): return time.strftime("%H:%M:%S")

import re
async def wait_text(p, rx, timeout=60):
    """Tunggu teks #st cocok regex (polling; wait_for_function memakai eval yang diblokir CSP halaman /office)."""
    t = time.time()
    while time.time() - t < timeout:
        try: x = (await p.inner_text("#st")).strip()
        except Exception: x = ""
        if re.search(rx, x, re.I): return x
        await asyncio.sleep(0.4)
    raise TimeoutError(f"#st tidak cocok /{rx}/ : {x[:80]}")

async def api(ctx, m, path, body=None):
    r = await getattr(ctx.request, m)(BASE + "/api" + path, data=json.dumps(body) if body is not None else None, headers=H)
    try: j = await r.json()
    except Exception: j = {}
    return r.status, j

async def texts(ctx):
    st, j = await api(ctx, "get", f"/docs/{DOC}/blocks")
    return {b["id"]: b for b in j.get("blocks", [])}, st

async def main():
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=["--no-sandbox"])
        ctxs, pages = {}, {}
        for u in ("a", "b", "c", "d", "mgr"):
            ctx = await br.new_context(viewport={"width": 1280, "height": 800}, locale="id-ID")
            st, _ = await api(ctx, "post", "/login", {"username": f"zz_uji_{u}", "password": PW[f"zz_uji_{u}"]})
            assert st == 200, (u, st)
            ctxs[u] = ctx
        print("== 0. check-out oleh A", flush=True)
        st, j = await api(ctxs["a"], "post", f"/docs/{DOC}/checkouts", {"root_id": I["hB"]})
        ok(st == 201, "A check-out BAB B", f"{st} {j}")
        CO = j["checkout"]["id"]
        before, _ = await texts(ctxs["mgr"])
        ver0 = {k: b["version"] for k, b in before.items()}
        print("== 1. 4 penyunting membuka editor Office bersamaan", flush=True)
        for u in ("a", "b", "c", "d"):
            p = await ctxs[u].new_page()
            p.on("dialog", lambda d: asyncio.create_task(d.accept()))
            p.on("console", lambda m, u=u: print(f"   [{u}] console:", m.text[:120], flush=True) if m.type == "error" else None)
            pages[u] = p
        async def open_ed(u):
            p = pages[u]
            await p.goto(f"{BASE}/office/{CO}", wait_until="domcontentloaded")
            await p.wait_for_selector('iframe[name="frameEditor"]', timeout=90000)
            fr = p.frame_locator('iframe[name="frameEditor"]')
            await fr.locator("#id_viewer_overlay").wait_for(state="visible", timeout=120000)
            await wait_text(p, r"Siap|Tersimpan", 120)
            return u
        t = time.time()
        done = await asyncio.gather(*[open_ed(u) for u in "abcd"], return_exceptions=True)
        for u, r in zip("abcd", done):
            ok(r == u, f"editor {u.upper()} termuat ({time.time() - t:.0f} dtk)", repr(r)[:200])
        if not all(r in "abcd" for r in done if isinstance(r, str)) or any(isinstance(r, Exception) for r in done):
            for u in "abcd":
                try: await pages[u].screenshot(path=f"{D}/out/gagal_{u}.png")
                except Exception: pass
            await br.close(); return
        await asyncio.sleep(3)
        for u in "ab": await pages[u].screenshot(path=f"{D}/out/1_awal_{u}.png")
        fr = {u: pages[u].frame_locator('iframe[name="frameEditor"]') for u in "abcd"}
        async def focus(u):
            await fr[u].locator("#id_viewer_overlay").click(position={"x": 400, "y": 250}); await asyncio.sleep(0.3)
        K = lambda u: pages[u].keyboard
        async def act_a():   # tambah teks di AKHIR dokumen (paragraf P5)
            await focus("a"); await K("a").press("Control+End"); await K("a").type(" zA-akhir", delay=60)
        async def act_b():   # edit P1
            await focus("b"); await K("b").press("Control+Home"); await K("b").press("ArrowDown"); await K("b").press("End"); await K("b").type(" zB-p1", delay=60)
        async def act_c():   # hapus isi P3
            await focus("c"); await K("c").press("Control+Home")
            for _ in range(3): await K("c").press("ArrowDown")
            await K("c").press("Home"); await K("c").press("Shift+End"); await K("c").press("Delete")
        async def act_d():   # sisip paragraf baru sesudah P2
            await focus("d"); await K("d").press("Control+Home")
            for _ in range(2): await K("d").press("ArrowDown")
            await K("d").press("End"); await K("d").press("Enter"); await asyncio.sleep(0.6); await K("d").type("zD-paragraf-baru", delay=60)
        print(f"== 2. ketik bersamaan (A tambah akhir, B edit P1, C hapus P3, D sisip paragraf) {t0()}", flush=True)
        await asyncio.gather(act_a(), act_b(), act_c(), act_d())
        await asyncio.sleep(5)
        for u in "ac": await pages[u].screenshot(path=f"{D}/out/2_sesudah_{u}.png")
        print("== 3. dua orang mengetik di PARAGRAF YANG SAMA (posisi beda) bersamaan", flush=True)
        async def same_a():
            await focus("a"); await K("a").press("Control+End"); await K("a").press("Home"); await K("a").type("zA2-", delay=70)
        async def same_b():
            await focus("b"); await K("b").press("Control+End"); await K("b").press("End"); await K("b").type("-zB2", delay=70)
        await asyncio.gather(same_a(), same_b())
        await asyncio.sleep(5)
        print(f"== 4. A, B, C menekan 'Simpan ke dokumen' BERSAMAAN {t0()}", flush=True)
        async def save(u):
            await pages[u].click("#bsave")
            return await wait_text(pages[u], r"Tersimpan|Tidak ada perubahan|gagal|ditolak|galat", 60)
        sv = await asyncio.gather(*[save(u) for u in "abc"], return_exceptions=True)
        print("   status:", [str(x)[:80] for x in sv], flush=True)
        await asyncio.sleep(3)
        cur, st = await texts(ctxs["mgr"])
        T = {k: b["text"] for k, b in cur.items()}
        order = [b["text"] for b in sorted(cur.values(), key=lambda b: b["seq"])]
        print("   isi BAB B di database:", order, flush=True)
        ok(any("zB-p1" in x for x in order), "edit B (P1) tergabung")
        ok(any("paragraf-baru" in x for x in order), "paragraf baru D tergabung")
        ok(not any(x.startswith("Paragraf P3") for x in order), "hapus isi P3 oleh C tergabung (P3 hilang)")
        p5 = next((x for x in order if "P5" in x), "")
        ok("zA-akhir" in p5 and "zA2-" in p5 and "zB2" in p5, "P5: tiga edit (A akhir, A2 awal, B2 akhir) semuanya ada", p5)
        ok(all(any(m in x for x in order) for m in ("P1", "P2", "P4", "P5", "paragraf-baru")), "semua paragraf lain masih ada (P1,P2,P4,P5, baru)")
        T0 = {k: b["text"] for k, b in cur.items()}
        ok(any("Paragraf P4 awal" in x for x in order), "P4 utuh (sebelum skenario 4b)")
        ok(all(cur[I[k]]["version"] == ver0[I[k]] for k in ("a1", "c1", "hA", "hC") if I[k] in cur), "blok di BAB lain tak tersentuh")
        co = (await api(ctxs["mgr"], "get", f"/docs/{DOC}/checkouts"))[1]["checkouts"]
        ok(len(co) == 1 and not co[0].get("last_error"), "check-out masih aktif & tanpa galat gabung", str(co)[:200])
        print("== 4b. SAMA PERSIS: A & B mengetik di posisi yang sama (awal P2); C menghapus teks P4 sementara D mengetik di P4 (navigasi dari ujung dokumen)", flush=True)
        async def at_p(u, key, up):   # dari AKHIR dokumen naik `up` paragraf, lalu Home/End
            await focus(u); await K(u).press("Control+End")
            for _ in range(up): await K(u).press("ArrowUp")
            await K(u).press(key)
        async def top_p2(u, text):
            await focus(u); await K(u).press("Control+Home"); await K(u).press("ArrowDown"); await K(u).press("ArrowDown"); await K(u).press("Home")
            await K(u).type(text, delay=90)
        async def del_c():
            await at_p("c", "Home", 1); await asyncio.sleep(0.5); await K("c").press("Shift+End"); await asyncio.sleep(1.5); await K("c").press("Delete")
        async def type_d():
            await at_p("d", "End", 1); await asyncio.sleep(0.5); await K("d").type("-ddd-", delay=350)
        await asyncio.gather(top_p2("a", "QQQQ"), top_p2("b", "WWWW"), del_c(), type_d())
        await asyncio.sleep(5)
        await pages["a"].screenshot(path=f"{D}/out/4b_a.png"); await pages["c"].screenshot(path=f"{D}/out/4b_c.png")
        sv2 = await asyncio.gather(*[save(u) for u in "ab"], return_exceptions=True)
        print("   status:", [str(x)[:60] for x in sv2], flush=True)
        await asyncio.sleep(3)
        cur, _ = await texts(ctxs["mgr"])
        order = [b["text"] for b in sorted(cur.values(), key=lambda b: b["seq"])]
        print("   isi BAB B di database:", order, flush=True)
        p2 = next((x for x in order if "P2" in x), "")
        print("   P2:", repr(p2), flush=True)
        ok(p2.count("Q") == 4 and p2.count("W") == 4, "P2: ketikan A (QQQQ) dan B (WWWW) di posisi SAMA PERSIS: semua 8 karakter ada, tak ada yang hilang", p2)
        ddd = [x for x in order if "ddd" in x]
        print("   P4 (C hapus teks vs D mengetik):", ddd or "(teks P4 terhapus seluruhnya)", flush=True)
        ok(len(ddd) <= 1 and (not ddd or ddd[0].count("ddd") == 1), "P4: hasil konsisten (D tidak ganda/korup) -- yang tersisa ditentukan OnlyOffice")
        ok(any("P1" in x for x in order) and any("P5" in x for x in order) and p2 != "", "paragraf lain (P1, P2, P5) utuh")
        co = (await api(ctxs["mgr"], "get", f"/docs/{DOC}/checkouts"))[1]["checkouts"]
        ok(len(co) == 1 and not co[0].get("last_error"), "masih tanpa galat gabung", str(co)[:200])
        print("== 5. editor blok di bab LAIN saat sesi Office berjalan", flush=True)
        st, j = await api(ctxs["mgr"], "patch", f"/blocks/{I['c1']}", {"text": "isi bab C diubah mgr saat Office aktif", "version": cur[I["c1"]]["version"]})
        ok(st == 200, "mgr edit BAB C lewat editor blok -> 200", f"{st}")
        st, j = await api(ctxs["mgr"], "patch", f"/blocks/{I['p2']}", {"text": "coba tabrak", "version": cur[I["p2"]]["version"]})
        ok(st == 423, "mgr edit di BAB B (sedang di Office) -> 423", f"{st} {j}")
        st, j = await api(ctxs["mgr"], "post", f"/docs/{DOC}/blocks", {"after_id": I["p2"], "kind": "paragraph", "text": "sisip tabrak"})
        ok(st == 423, "mgr sisip blok di BAB B -> 423", f"{st}")
        print("== 6. edit lanjutan setelah simpan, lalu A menekan Selesai", flush=True)
        async def more_d():
            await focus("d"); await K("d").press("Control+Home"); await K("d").press("ArrowDown"); await K("d").press("End"); await K("d").type(" zD-lanjut", delay=60)
        await more_d(); await asyncio.sleep(4)
        await pages["a"].click("#bfin")
        try:
            await pages["a"].wait_for_url("**/?doc=*", timeout=90000); fin = "selesai"
        except Exception as e:
            fin = "gagal: " + (await pages["a"].inner_text("#st")).strip()[:150]
        ok(fin == "selesai", "A: Selesai & lepas", fin)
        await asyncio.sleep(3)
        cur2, _ = await texts(ctxs["mgr"])
        order2 = [b["text"] for b in sorted(cur2.values(), key=lambda b: b["seq"])]
        print("   isi akhir:", order2, flush=True)
        ok(any("zD-lanjut" in x for x in order2), "edit D yang dibuat setelah simpan terakhir ikut tergabung saat Selesai")
        print("   (semua penyunting telah dikeluarkan dari sesi saat Selesai)", flush=True)
        co = (await api(ctxs["mgr"], "get", f"/docs/{DOC}/checkouts"))[1]["checkouts"]
        ok(co == [], "kunci lepas")
        st, j = await api(ctxs["mgr"], "patch", f"/blocks/{I['p2']}", {"text": "bebas lagi", "version": cur2[I["p2"]]["version"]})
        ok(st == 200, "setelah selesai, BAB B bisa diedit lewat editor blok", f"{st}")
        await br.close()
    print(f"\n{sum(RES)} lolos, {len(RES) - sum(RES)} gagal", flush=True)

asyncio.run(main())
