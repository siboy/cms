"""Uji check-out bagian ke Office (SQLite, tanpa MySQL/Redis): python3 scripts/office_checkout_test.py
Kunci rentang: edit/sisip/pindah/hapus di dalam bagian ditolak; di luar bagian bebas; tumpang-tindih ditolak;
level>2 ditolak; bypass utk mesin merge; lepas -> bebas lagi; tahan renumber."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import blockstore as bs

N = [0, 0]
def ok(cond, name):
    N[0 if cond else 1] += 1
    print(("  ok   " if cond else "  GAGAL ") + name)
def raises(fn, exc=bs.CheckoutError):
    try:
        fn()
    except exc:
        return True
    except Exception as e:   # noqa
        print("     (galat lain:", repr(e), ")")
    return False

s = bs.open_sqlite(os.path.join(tempfile.mkdtemp(), "t.db"))
with s._tx() as c:
    s._x(c, "INSERT INTO cms_documents(filename) VALUES ('t')")
D = 1
I = {}
I["hA"] = s.insert_block(D, None, "heading", "BAB A", 1, part="body", user="u")
I["a1"] = s.insert_block(D, I["hA"], "paragraph", "isi A1", user="u")
I["hB"] = s.insert_block(D, I["a1"], "heading", "BAB B", 1, user="u")
I["b1"] = s.insert_block(D, I["hB"], "paragraph", "isi B1", user="u")
I["hB1"] = s.insert_block(D, I["b1"], "heading", "B.1", 2, user="u")
I["b11"] = s.insert_block(D, I["hB1"], "paragraph", "isi B11", user="u")
I["hB11"] = s.insert_block(D, I["b11"], "heading", "B.1.1", 3, user="u")
I["b111"] = s.insert_block(D, I["hB11"], "paragraph", "isi B111", user="u")
I["hC"] = s.insert_block(D, I["b111"], "heading", "BAB C", 1, user="u")
I["c1"] = s.insert_block(D, I["hC"], "paragraph", "isi C1", user="u")

print("1. check-out dasar")
ok(raises(lambda: s.checkout_section(D, I["hB11"], "budi"), ValueError), "H3 ditolak (hanya H1/H2)")
ok(raises(lambda: s.checkout_section(D, I["b1"], "budi"), ValueError), "blok non-heading ditolak")
co = s.checkout_section(D, I["hB"], "budi")
ok(co["status"] == "active" and co["first_id"] == I["hB"] and co["last_id"] == I["b111"], "rentang = BAB B s/d akhir subtree")
ok(len(co["base"]) == 6 and all("hash" in b for b in co["base"]), "BASE menyimpan id/versi/hash 6 blok")
ok([x["id"] for x in s.list_checkouts(D)] == [co["id"]], "list_checkouts")

print("2. di dalam rentang: baca-saja")
v = s.get_block(I["b1"])["version"]
ok(raises(lambda: s.update_block(I["b1"], "ani", text="x", expected_version=v)), "edit teks ditolak")
ok(raises(lambda: s.update_block(I["hB"], "budi", text="x", expected_version=1)), "edit heading akar ditolak (juga utk pemegang)")
ok(raises(lambda: s.insert_block(D, I["b1"], "paragraph", "baru", user="ani")), "sisip di tengah ditolak")
ok(raises(lambda: s.insert_block(D, I["hB"], "paragraph", "baru", user="ani")), "sisip tepat setelah heading akar ditolak")
ok(raises(lambda: s.delete_blocks([I["b1"]], "ani")), "hapus ditolak")
ok(raises(lambda: s.move_block(I["b1"], I["a1"], "ani")), "pindah KELUAR dari bagian ditolak")
ok(raises(lambda: s.move_block(I["a1"], I["b1"], "ani")), "pindah MASUK ke bagian ditolak")
ok(raises(lambda: s.move_subtree(I["hB"], None, "ani")), "pindah seluruh subtree ditolak")
ok(raises(lambda: s.delete_subtree(I["hB"], "ani")), "hapus subtree ditolak")
ok(s.get_block(I["b1"])["text"] == "isi B1", "tak ada yang berubah")

print("3. di luar rentang: bebas")
ok(s.update_block(I["a1"], "ani", text="A1 baru", expected_version=1) == 2, "edit BAB A")
ok(s.update_block(I["c1"], "ani", text="C1 baru", expected_version=1) == 2, "edit BAB C")
n = s.insert_block(D, I["a1"], "paragraph", "sisip A", user="ani")
ok(n > 0, "sisip di BAB A")
n2 = s.insert_block(D, I["b111"], "paragraph", "sisip setelah akhir B", user="ani")
ok(n2 > 0, "sisip tepat setelah blok terakhir bagian = di luar rentang")

print("4. tumpang-tindih & lock blok")
ok(raises(lambda: s.checkout_section(D, I["hB1"], "cici")), "H2 di dalam bagian yang di-check-out ditolak")
ok(raises(lambda: s.checkout_section(D, I["hB"], "cici")), "H1 sama ditolak")
co2 = s.checkout_section(D, I["hC"], "cici")
ok(co2["id"] != co["id"], "bagian lain boleh di-check-out orang lain")
s.end_checkout(co2["id"], "cici")

print("5. bypass mesin merge")
with s.checkout_bypass(co["id"]):
    ok(s.update_block(I["b1"], "budi", text="B1 dari Office", expected_version=1) == 2, "bypass utk check-out sendiri boleh")
    ok(s.insert_block(D, I["b1"], "paragraph", "baru Office", user="budi") > 0, "sisip lewat bypass")
ok(raises(lambda: s.update_block(I["b1"], "budi", text="z", expected_version=2)), "di luar bypass tetap terkunci")
with s.checkout_bypass(9999):
    ok(raises(lambda: s.update_block(I["b1"], "budi", text="z", expected_version=2)), "bypass check-out LAIN tak berlaku")

print("6. tahan renumber")
for _ in range(60):      # paksa seq berimpit -> _renumber
    s.insert_block(D, I["a1"], "paragraph", "p", user="ani")
ok(raises(lambda: s.update_block(I["b11"], "ani", text="x", expected_version=1)), "rentang tetap menjaga bagian B setelah renumber")
ok(s.update_block(I["c1"], "ani", text="C1 lagi", expected_version=2) == 3, "bagian C tetap bebas")

print("7. lepas")
ok(s.end_checkout(co["id"], "budi")["status"] == "released", "dilepas")
ok(s.update_block(I["b11"], "ani", text="B11 bebas", expected_version=1) == 2, "setelah lepas: edit boleh")
ok(raises(lambda: s.end_checkout(co["id"], "budi"), KeyError), "lepas dua kali -> 404")
ok(s.list_checkouts(D) == [], "tak ada check-out aktif")

print("8. kedaluwarsa")
co3 = s.checkout_section(D, I["hA"], "budi", ttl_hours=-1)
ok(s.list_checkouts(D) == [], "check-out kedaluwarsa tak mengunci")
ok(s.update_block(I["a1"], "ani", text="A1 kedaluwarsa ok", expected_version=2) == 3, "edit boleh setelah kedaluwarsa")

print("9. migrasi tabel check-out versi lama (tanpa kolom chg_seen)")
import sqlite3
d2 = tempfile.mkdtemp(); db2 = os.path.join(d2, "old.db")
s2 = bs.open_sqlite(db2)
with s2._tx() as c:
    s2._x(c, "INSERT INTO cms_documents(filename) VALUES ('t')")
    s2._x(c, "DROP TABLE IF EXISTS cms_section_checkout")
    s2._x(c, "CREATE TABLE cms_section_checkout (id INTEGER PRIMARY KEY AUTOINCREMENT, doc_id INTEGER NOT NULL, root_id INTEGER NOT NULL, first_id INTEGER NOT NULL, last_id INTEGER NOT NULL, level INTEGER NOT NULL DEFAULT 1, title TEXT, status TEXT NOT NULL DEFAULT 'active', created_by TEXT, created_at TEXT, expires_at TEXT, ended_by TEXT, ended_at TEXT, base TEXT, note TEXT, rev INTEGER NOT NULL DEFAULT 0, mrev INTEGER NOT NULL DEFAULT 0, seen_at TEXT, last_error TEXT, last_merge_at TEXT)")
h2 = s2.insert_block(1, None, "heading", "BAB", 1, part="body", user="u"); s2.insert_block(1, h2, "paragraph", "isi", user="u")
co_old = s2.checkout_section(1, h2, "budi")
ok(co_old["chg_seen"] == 0, "kolom chg_seen ditambahkan otomatis ke tabel lama (ALTER), baris tetap utuh")
with s2._tx() as c:
    ok(s2._one(c, "SELECT COUNT(*) n FROM cms_office_merge")["n"] == 0, "tabel cms_office_merge dibuat otomatis")

print(f"\n{N[0]} lulus, {N[1]} gagal")
sys.exit(1 if N[1] else 0)
