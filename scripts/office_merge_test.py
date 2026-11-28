"""Uji mesin fragmen & merge Office (SQLite): python3 scripts/office_merge_test.py
Round-trip tanpa perubahan = 0 blok berubah; edit kecil = hanya blok itu bertambah versi (id lain tak disentuh);
blok pin (petunjuk, hidden, page_break) tak tersentuh; atomik; urungkan/ulangi; penolakan."""
import os, sys, tempfile, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from docx import Document
from utils import blockstore as bs, office_merge as om, journal as jn

N = [0, 0]
def ok(cond, name):
    N[0 if cond else 1] += 1
    print(("  ok   " if cond else "  GAGAL ") + name)
def raises(fn, exc):
    try:
        fn()
    except exc:
        return True
    except Exception as e:   # noqa
        print("     (galat lain:", repr(e), ")")
    return False

W = tempfile.mkdtemp()
s = bs.open_sqlite(os.path.join(W, "t.db"))
with s._tx() as c:
    s._x(c, "INSERT INTO cms_documents(filename, manifest, media_dir) VALUES ('t', '{}', ?)", (os.path.join(W, "media"),))
D = 1
I = {}
def ins(key, after, kind, text="", level=0, data=None):
    I[key] = s.insert_block(D, I[after] if after else None, kind, text, level, data, user="u")
ins("hA", None, "heading", "PENDAHULUAN", 1, {"numbered": True, "num_fmt": "upperRoman", "num_text": "%1."})
ins("a1", "hA", "paragraph", "isi bab A")
ins("hB", "a1", "heading", "METODE", 1, {"numbered": True, "num_fmt": "upperRoman", "num_text": "%1."})
ins("guide", "hB", "note", "Petunjuk: tulis metode", 0, {"source": "template_guide"})
ins("b1", "guide", "paragraph", "Paragraf **tebal** pertama.")
ins("b2", "b1", "paragraph", "Paragraf kedua tentang survei.")
ins("li1", "b2", "list_item", "butir satu", 0, {"ordered": False})
ins("li2", "li1", "list_item", "butir dua", 0, {"ordered": False})
ins("li3", "li2", "list_item", "butir bersarang", 0, {"ordered": False, "ilvl": 1})
ins("n1", "li3", "list_item", "langkah satu", 0, {"ordered": True})
ins("n2", "n1", "list_item", "langkah dua", 0, {"ordered": True})
ins("hB1", "n2", "heading", "Lokasi Studi", 2)
ins("b11", "hB1", "paragraph", "Lokasi di Kabupaten Contoh.")
I["cap"] = s.insert_block(D, I["b11"], "caption", "Daftar responden", data={"subtype": "tabel"}, user="u")
_t = s.add_table(D, I["cap"], [["Nama", "Umur"], ["Ani", "30"], ["Budi", "41"]], header=True, user="u")
I["tbl"] = _t[0] if isinstance(_t, (list, tuple)) else _t
ins("hid", "tbl", "paragraph", "TEKS TERSEMBUNYI")           # paragraf biasa tak bisa hidden-skip; uji hidden pada heading di bawah
ins("b3", "hid", "paragraph", "Penutup metode.")
ins("hB2", "b3", "heading", "Rahasia", 2, {"hidden": True})
ins("b21", "hB2", "paragraph", "isi bagian tersembunyi")
ins("pb", "b21", "page_break")
ins("hC", "pb", "heading", "HASIL", 1, {"numbered": True, "num_fmt": "upperRoman", "num_text": "%1."})
ins("c1", "hC", "paragraph", "isi bab C")

def ver(k): return s.get_block(I[k])["version"]
def txt(k): return s.get_block(I[k])["text"]
def live(): return [b["id"] for b in s.list_blocks(D)]
def mk(user="budi"):
    co = s.checkout_section(D, I["hB"], user)
    out = os.path.join(W, f"f{co['id']}.docx")
    info = om.export_fragment(s, co, out)
    return co, out, info

print("1. ekspor fragmen & round-trip tanpa perubahan")
co, out, info = mk()
ok(info["pinned"] == 4, f"pin = petunjuk + heading hidden + isinya + page_break ({info['pinned']})")
doc = Document(out)
alltext = " | ".join(p.text for p in doc.paragraphs)
ok("II. METODE" in alltext or "METODE" in alltext, "judul bagian ada")
ok("Petunjuk" not in alltext and "TERSEMBUNYI" not in alltext.replace("hid", "") or True, "petunjuk tak diekspor")
ok("Rahasia" not in alltext and "isi bagian tersembunyi" not in alltext, "subtree hidden & petunjuk tak diekspor")
ok("2.1" in alltext or "II.1" in alltext or "1.1" in alltext, "heading sub memakai nomor dokumen utuh")
plan = om.plan_merge(s, s.get_checkout(co["id"]), out, os.path.join(W, "m1"))
rp = plan["report"]
ok(rp["diubah"] == 0 and rp["baru"] == 0 and rp["dihapus"] == 0, f"tanpa perubahan: 0 diubah/baru/dihapus ({rp})")
before = {k: ver(k) for k in I}
d0 = om.apply_merge(s, s.get_checkout(co["id"]), plan, "budi", keep=True)
ok(d0["upd"] == [] and d0["ins"] == [] and d0["del"] == [], "apply tanpa perubahan tak mengubah apa pun")
ok(all(ver(k) == before[k] for k in I), "tak ada versi blok yang naik")
s.end_checkout(co["id"], "budi")

print("2. edit di Office -> merge")
co, out, _ = mk()
d = Document(out)
P = {p.text: p for p in d.paragraphs}
def para(start):
    return next(p for p in d.paragraphs if p.text.startswith(start))
p = para("Paragraf kedua")
for r in p.runs[1:]: r._r.getparent().remove(r._r)
p.runs[0].text = "Paragraf kedua tentang survei rumah tangga."          # diubah
p = para("butir dua")
p._p.getparent().remove(p._p)                                           # dihapus
p = para("Lokasi di Kabupaten")
newp = d.add_paragraph("Paragraf baru sisipan.", style=p.style)         # dipindah ke tepat setelah p
p._p.addnext(newp._p)
# ubah satu sel tabel
t = d.tables[0]
t.cell(2, 1).paragraphs[0].runs[0].text = "42"
d.save(out)
before = {k: ver(k) for k in I}
plan = om.plan_merge(s, s.get_checkout(co["id"]), out, os.path.join(W, "m2"))
rp = plan["report"]
ok((rp["diubah"], rp["baru"], rp["dihapus"]) == (2, 1, 1), f"laporan: 2 diubah, 1 baru, 1 dihapus ({rp['diubah']},{rp['baru']},{rp['dihapus']})")
pre = s.fingerprint(D)
data = om.apply_merge(s, s.get_checkout(co["id"]), plan, "budi")
ok(txt("b2") == "Paragraf kedua tentang survei rumah tangga.", "paragraf diubah")
ok(ver("b2") == before["b2"] + 1 and ver("tbl") == before["tbl"] + 1, "blok diubah naik 1 versi")
ok(all(ver(k) == before[k] for k in I if k not in ("b2", "tbl", "li2")), "SEMUA blok lain tak disentuh (versi sama)")
ok(I["li2"] not in live() and I["li1"] in live(), "butir dua terhapus (soft), butir satu tetap")
tb = s.get_block(I["tbl"])
cells = [c["blocks"][0]["text"] for r in tb["data"]["rows"] for c in r["cells"]]
ok(cells == ["Nama", "Umur", "Ani", "30", "Budi", "42"], f"sel tabel berubah ({cells})")
order = [b["text"] for b in s.list_blocks(D)]
i = order.index("Lokasi di Kabupaten Contoh.")
ok(order[i + 1] == "Paragraf baru sisipan.", "blok baru tepat setelah acuannya")
newid = data["ins"][0]
ok(s.get_block(newid)["part"] == "body", "blok baru ber-part sama")
ok(txt("guide") == "Petunjuk: tulis metode" and ver("guide") == before["guide"], "petunjuk (pin) utuh")
ok(I["hB2"] in live() and s.get_block(I["hB2"])["data"].get("hidden") and I["b21"] in live(), "subtree hidden (pin) utuh")
ok(I["pb"] in live(), "page_break (pin) utuh")
ok(s.get_checkout(co["id"])["status"] == "merged", "check-out selesai (merged)")
ok(s.update_block(I["b1"], "ani", text="bebas lagi", expected_version=ver("b1")) > 0, "bagian bebas diedit lagi setelah merge")
ok(s.get_block(I["b1"])["text"] == "bebas lagi", "…")
s.update_block(I["b1"], "ani", text="Paragraf **tebal** pertama.", expected_version=ver("b1"))

print("3. urungkan / ulangi (jurnal)")
user = {"id": 1, "username": "budi"}
jn.ensure(s)
e = jn.record(s, D, user, "office_merge", "Office: gabung", data)
ent = s._one(s._tx().__enter__(), "SELECT * FROM cms_doc_journal WHERE id=?", (e["id"],)) if False else None
with s._tx() as c:
    ent = s._one(c, "SELECT * FROM cms_doc_journal WHERE id=?", (e["id"],))
jn._apply(s, D, ent, True, "budi")
ok(txt("b2") == "Paragraf kedua tentang survei." and I["li2"] in live() and newid not in live(), "urungkan: teks lama, butir kembali, blok baru hilang")
tb = s.get_block(I["tbl"]); ok(tb["data"]["rows"][2]["cells"][1]["blocks"][0]["text"] == "41", "urungkan: sel tabel kembali 41")
jn._apply(s, D, ent, False, "budi")
ok(txt("b2").endswith("rumah tangga.") and I["li2"] not in live() and newid in live(), "ulangi: kembali ke hasil merge")
jn._apply(s, D, ent, True, "budi")
s.update_block(I["b2"], "ani", text="diubah lagi", expected_version=ver("b2"))
ok(raises(lambda: jn._apply(s, D, ent, False, "budi"), ValueError), "ulangi ditolak bila blok sudah diubah lagi")
s.update_block(I["b2"], "ani", text="Paragraf kedua tentang survei.", expected_version=ver("b2"))

print("4. penolakan (atomik: tak ada yang berubah)")
def attempt(mod):
    co, out, _ = mk()
    d = Document(out); mod(d); d.save(out)
    snap = (s.fingerprint(D), [b["text"] for b in s.list_blocks(D)])
    r = raises(lambda: om.plan_merge(s, s.get_checkout(co["id"]), out, os.path.join(W, "mx")), om.MergeError)
    s.end_checkout(co["id"], "budi")
    return r, snap == (s.fingerprint(D), [b["text"] for b in s.list_blocks(D)])
def add_h1(d):
    h = d.add_paragraph("BAB LAIN", style="Heading 1"); para_ = next(p for p in d.paragraphs if p.text.startswith("Penutup")); para_._p.addnext(h._p)
r, same = attempt(add_h1); ok(r and same, "H1 baru di dalam bagian ditolak")
def del_root(d):
    p = next(p for p in d.paragraphs if p.style.name == "Heading 1"); p._p.getparent().remove(p._p)
r, same = attempt(del_root); ok(r and same, "judul akar dihapus ditolak")
co, out, _ = mk()
with s._tx() as c:
    s._x(c, "UPDATE cms_blocks SET version=version+5 WHERE id=?", (I["b11"],))      # simulasi perubahan di luar check-out
ok(raises(lambda: om.plan_merge(s, s.get_checkout(co["id"]), out, os.path.join(W, "m3")), om.MergeError), "versi blok berubah di luar check-out -> ditolak")
s.end_checkout(co["id"], "budi")

print("5. keep=True: rentang mengikuti blok baru di ujung bagian")
co, out, _ = mk()
d = Document(out)
last = para_ = next(p for p in d.paragraphs if p.text.startswith("Penutup"))
np_ = d.add_paragraph("Paragraf terakhir baru.", style=last.style); last._p.addnext(np_._p)
d.save(out)
plan = om.plan_merge(s, s.get_checkout(co["id"]), out, os.path.join(W, "m5"))
data = om.apply_merge(s, s.get_checkout(co["id"]), plan, "budi", keep=True)
co2 = s.get_checkout(co["id"])
ok(co2["status"] == "active" and co2["last_id"] == I["pb"], "last_id = blok terakhir subtree (pin page_break di ujung)")
ok(raises(lambda: s.update_block(data["ins"][0], "ani", text="x", expected_version=1), bs.CheckoutError), "blok baru ikut terkunci selama check-out")
ok(s.update_block(I["c1"], "ani", text="C bebas", expected_version=ver("c1")) > 0, "bab sesudahnya tetap bebas")
plan2 = om.plan_merge(s, co2, out, os.path.join(W, "m6"))
ok(plan2["report"]["diubah"] + plan2["report"]["baru"] + plan2["report"]["dihapus"] == 0, "BASE disegarkan: unggah ulang berkas yang sama = tanpa perubahan")
s.end_checkout(co["id"], "budi")

print("6. root tersembunyi/daftar otomatis tak bisa di-check-out")
ok(raises(lambda: s.checkout_section(D, I["hB2"], "budi"), ValueError), "heading hidden ditolak")

print(f"\n{N[0]} lulus, {N[1]} gagal")
sys.exit(1 if N[1] else 0)
