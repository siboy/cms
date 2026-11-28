"""Mesin fragmen & merge check-out Office (docs/rencana-office-hybrid.md, Fase 2).

  export_fragment(store, co, out_path)   bagian (subtree check-out) -> .docx fragmen (penomoran heading/caption mengikuti dokumen utuh)
  plan_merge(store, co, docx_path, tmp)  fragmen hasil sunting -> rencana (tanpa mengubah apa pun) + laporan
  apply_merge(store, co, plan, user)     terapkan SATU transaksi (id blok yang tak berubah dipertahankan); return data jurnal

Prinsip: blok di database tetap sumber kebenaran; id blok yang tak berubah TIDAK disentuh (komentar, PIC, DONE, riwayat tetap).
Blok yang tak bisa dinyatakan di Word ("pin": tersembunyi, petunjuk template, daftar otomatis, page break/tata letak) tidak ikut
diekspor dan tak pernah disentuh merge — tetap di tempatnya.
"""
from __future__ import annotations

import difflib
import json
import re
from typing import Any, Optional

from . import docx_blocks, docx_build
from .docx_blocks import plain

GUIDE_SOURCES = {"template_guide"}
TEXT_FAMILY = {"paragraph", "note", "list_item", "heading"}
PIN_KINDS_NOT = {"heading", "paragraph", "list_item", "caption", "note", "table", "image"}   # selain ini = pin
# kunci data milik CMS (bukan Word): dibawa dari blok lama saat blok diubah lewat Office
OWNED = ("section_done", "tools", "tbl", "orig_label", "orig_number", "hidden", "generated", "source", "skip_build", "layout",
         "numbered", "num_fmt", "num_text", "role", "restart", "long_edit")
TEXT_TAKE = ("align", "ordered", "ilvl", "subtype")
SIM_MIN = 0.6
LABEL_RE = re.compile(r"^\s*(?:BAB\s+[IVXLC]+\.?|[IVXLC]+\.|\d+(?:\.\d+)*\.?)\s+(?=\S)", re.I)
_MARK_PAIR = re.compile(r"(\*\*|__|\+\+|\^\^|~~)(\1)")


class MergeError(ValueError):
    """Hasil Office tak bisa digabung (pesan bahasa manusia); tak ada yang diubah."""


# ------------------------------------------------------------------ pin & ekspor
def is_pinned(b: dict) -> bool:
    d = b.get("data") or {}
    return bool(b["kind"] not in PIN_KINDS_NOT or d.get("skip_build") or d.get("generated")
                or d.get("source") in GUIDE_SOURCES)


def split_blocks(blocks: list[dict]) -> tuple[list[dict], list[dict]]:
    """(visible, pinned). visible = persis blok yang diekspor ke fragmen (urutan dokumen)."""
    shown = docx_build._filter_hidden(blocks)
    vis = [b for b in shown if not is_pinned(b)]
    ids = {b["id"] for b in vis}
    return vis, [b for b in blocks if b["id"] not in ids]


def subtree_blocks(store, co: dict) -> list[dict]:
    d = store.load_document(co["doc_id"])
    ids = set(store.subtree_ids(co["root_id"]))
    return [b for b in d["blocks"] if b["id"] in ids], d


def export_fragment(store, co: dict, out_path: str) -> dict:
    sub, d = subtree_blocks(store, co)
    vis, pinned = split_blocks(sub)
    stats = docx_build.build_docx(vis, d["assets"], dict(d["meta"], fragment=True), out_path, d.get("media_dir", ""),
                                  label_blocks=[b for b in d["blocks"] if not (b["data"] or {}).get("skip_build")])
    return dict(stats, pinned=len(pinned), exported=len(vis))


# ------------------------------------------------------------------ kunci kesamaan
def _norm(s: str) -> str:
    s = re.sub(r"\s+", " ", s or "").strip()
    s = re.sub(r"\s*(\*\*|__|\+\+|\^\^|~~)\s*", r"\1", s)      # spasi di tepi tanda format ("**X **") tak dianggap perubahan
    prev = None
    while prev != s:                       # **a****b** (run bersebelahan) == **ab**
        prev, s = s, _MARK_PAIR.sub("", s)
    return s


def _cell_text(c: dict) -> str:
    return " ¶ ".join(_norm(b.get("text", "") or ("[img]" + str(b["data"].get("asset", ""))[:8] if b["kind"] == "image" else ""))
                      for b in c.get("blocks", []))


def _table_cells(b: dict) -> list[str]:
    """Sel tabel urut baris, baris pendek dipadatkan sel kosong sampai ncols (builder selalu menulis grid penuh, sedangkan
    docx asal boleh punya baris yang lebih pendek), memperhitungkan sel rowspan dari baris di atasnya."""
    ncols = int(b["data"].get("ncols") or 0)
    out, carry = [], {}                       # carry: kolom -> sisa baris yang masih ditempati rowspan
    for r in b["data"]["rows"]:
        used = {c for c, n in carry.items() if n > 0}
        carry = {c: n - 1 for c, n in carry.items() if n > 1}
        for c in r["cells"]:
            ct = _cell_text(c)
            if r.get("header"):
                ct = ct.replace("**", "")           # builder menebalkan sel header; tebal di header bukan pembeda
            out.append(f'{c.get("colspan", 1)}x{c.get("rowspan", 1)}:{ct}')
            for k in range(c.get("colspan", 1)):
                used.add(c["col"] + k)
                if c.get("rowspan", 1) > 1:
                    carry[c["col"] + k] = c["rowspan"] - 1
        out += ["1x1:"] * max(0, ncols - len(used))
    return out


def _strip_label(text: str, labelset) -> str:
    """Buang nomor otomatis builder ("I.", "2.1") dari depan teks heading — HANYA bila persis salah satu label yang
    memang dihasilkan builder utk bagian ini (judul yang kebetulan diawali angka tak ikut terpotong)."""
    t = plain(text or "").strip()
    for lab in sorted(labelset, key=len, reverse=True):
        if lab and t.startswith(lab + " "):
            return t[len(lab) + 1:].strip()
    return t


def _unwrap_italic(t: str) -> str:
    return t[2:-2] if len(t) > 4 and t.startswith("__") and t.endswith("__") and "__" not in t[2:-2] else t


def fkey(b: dict, base: bool = False) -> tuple:
    """Kunci halus: sama = blok tak berubah (id dipertahankan, tidak disentuh). base=True: blok dari database —
    catatan (`note`) diekspor builder sebagai paragraf miring, jadi dibandingkan dalam bentuk miring."""
    k = b["kind"]
    if k == "table":
        return ("table", b["data"].get("ncols"), tuple(_table_cells(b)))
    if k == "image":
        return ("image", b["data"].get("asset", ""))
    if k == "caption":
        return ("caption", b["data"].get("subtype", "tabel"), _norm(b.get("text", "")))
    if k == "heading":
        return ("heading", b["level"], _norm(plain(b.get("text", ""))))
    fam = "li" if k == "list_item" else "p"
    if base and k == "note":
        return (fam, _norm("__" + (b.get("text", "") or "") + "__"))
    extra = (bool(b["data"].get("ordered")), int(b["data"].get("ilvl") or 0)) if k == "list_item" else ()
    return (fam, _norm(b.get("text", "")), *extra)


def _ptext(b: dict) -> str:
    if b["kind"] == "table":
        return " | ".join(_table_cells(b))
    return plain(b.get("text", "") or "").strip().lower()


def similar(a: dict, b: dict) -> float:
    """0 = tak boleh dipasangkan; selain itu skor kemiripan (>= SIM_MIN)."""
    ka, kb = a["kind"], b["kind"]
    if ka == "table" and kb == "table":
        r = difflib.SequenceMatcher(None, _ptext(a), _ptext(b), autojunk=False).ratio()
        return r if r >= 0.5 else 0.0
    if ka == "caption" and kb == "caption" and a["data"].get("subtype") == b["data"].get("subtype"):
        pass
    elif ka in TEXT_FAMILY and kb in TEXT_FAMILY:
        pass
    else:
        return 0.0
    ta, tb = _ptext(a), _ptext(b)
    if not ta or not tb:
        return 0.0
    sm = difflib.SequenceMatcher(None, ta, tb, autojunk=False)
    r = sm.ratio()
    lo = min(len(ta), len(tb))
    if lo >= 6 and r < SIM_MIN:                 # teks pendek diperpanjang/ditambah kalimat: yang lama tetap utuh di dalam yang baru
        cover = r * (len(ta) + len(tb)) / 2 / lo
        if cover >= 0.9:
            r = SIM_MIN
    return r if r >= SIM_MIN else 0.0


def _pair(A: list[dict], B: list[dict]) -> list[tuple[Optional[int], Optional[int]]]:
    """Pasangan berurutan (i, j) | (i, None)=hapus | (None, j)=baru, memaksimalkan total kemiripan (DP)."""
    n, m = len(A), len(B)
    if n * m > 250000:                      # sangat besar: pasangkan posisional
        out = [(i, i) if i < m and similar(A[i], B[i]) else None for i in range(n)]
        res, used = [], set()
        for i in range(n):
            if out[i]:
                used.add(i)
        return ([(i, i) if i in used else (i, None) for i in range(n)] + [(None, j) for j in range(m) if j not in used])
    S = [[similar(A[i], B[j]) for j in range(m)] for i in range(n)]
    D = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            D[i][j] = max(D[i + 1][j], D[i][j + 1], (S[i][j] + D[i + 1][j + 1]) if S[i][j] else 0.0)
    i = j = 0
    res: list[tuple[Optional[int], Optional[int]]] = []
    while i < n and j < m:
        if S[i][j] and abs(D[i][j] - (S[i][j] + D[i + 1][j + 1])) < 1e-9:
            res.append((i, j)); i += 1; j += 1
        elif D[i][j] == D[i + 1][j]:
            res.append((i, None)); i += 1
        else:
            res.append((None, j)); j += 1
    res += [(k, None) for k in range(i, n)] + [(None, k) for k in range(j, m)]
    return res


# ------------------------------------------------------------------ rencana
def _new_data(base_d: Optional[dict], got: dict) -> dict:
    gd = dict(got.get("data") or {})
    for k in ("section_no", "gap", "skip_build", "orig_label", "orig_number", "size", "orig_style", "long_error"):
        gd.pop(k, None)
    kind = got["kind"]
    if kind == "table":
        for r in gd.get("rows", []):                        # tebal otomatis sel header (dari builder) tak disimpan sbg format
            if r.get("header"):
                for c in r["cells"]:
                    for cb in c.get("blocks", []):
                        t = cb.get("text", "")
                        if t.startswith("**") and t.endswith("**") and t.count("**") == 2:
                            cb["text"] = t[2:-2]
    if kind in ("table", "image"):
        new = gd
    else:
        new = {k: gd[k] for k in TEXT_TAKE if k in gd}
    if base_d:
        for k in OWNED:
            if k in base_d:
                new[k] = base_d[k]
        if kind not in ("table", "image") and "ordered" not in new:
            new.pop("ordered", None)
    return new


def plan_merge(store, co: dict, docx_path: str, media_dir: str) -> dict:
    """Bandingkan fragmen hasil sunting dengan bagian di database -> rencana (belum mengubah apa pun)."""
    sub, d = subtree_blocks(store, co)
    cur = {b["id"]: b for b in sub}
    base_rows = co.get("base") or []
    for r in base_rows:                                     # bagian tak boleh berubah di luar check-out
        b = cur.get(r["id"])
        if b is None or b["version"] != r["version"]:
            raise MergeError("isi bagian ini berubah di luar check-out (versi blok tak cocok) — gabung dibatalkan; "
                             "lepas check-out lalu ulangi")
    root = cur[co["root_id"]]
    vis, pinned = split_blocks(sub)
    labels, _ = docx_build.compute_labels(
        docx_build._filter_hidden([b for b in d["blocks"] if not (b["data"] or {}).get("skip_build")]),
        per_chapter_captions=d["meta"].get("caption_numbering") == "per_chapter")
    res = docx_blocks.extract(docx_path, media_dir, fragment=True)
    got = [b for b in res["blocks"] if b["kind"] not in ("page_break", "section_break")]
    labset = {labels[b["seq"]] for b in vis if b["kind"] == "heading" and b["seq"] in labels}
    for g in got:                                           # buang nomor otomatis "2.1 " di depan heading
        if g["kind"] == "heading":
            g["text"] = docx_blocks.esc(_strip_label(g["text"], labset))
    kb = [fkey(b, True) for b in vis]
    kg = [fkey(b) for b in got]
    ops: list[tuple[str, Optional[dict], Optional[dict]]] = []     # (op, base, got)
    sm = difflib.SequenceMatcher(None, kb, kg, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            ops += [("keep", vis[i1 + t], got[j1 + t]) for t in range(i2 - i1)]
        elif tag == "delete":
            ops += [("del", vis[i], None) for i in range(i1, i2)]
        elif tag == "insert":
            ops += [("ins", None, got[j]) for j in range(j1, j2)]
        else:
            for pi, pj in _pair(vis[i1:i2], got[j1:j2]):
                if pi is not None and pj is not None:
                    ops.append(("upd", vis[i1 + pi], got[j1 + pj]))
                elif pi is not None:
                    ops.append(("del", vis[i1 + pi], None))
                else:
                    ops.append(("ins", None, got[j1 + pj]))
    # --- validasi
    if not ops or ops[0][0] not in ("keep", "upd") or ops[0][1]["id"] != root["id"]:
        raise MergeError("judul bagian (heading akar) hilang atau ada isi di atasnya di berkas Office — gabung dibatalkan")
    for op, bb, gg in ops[1:]:
        if gg is not None and gg["kind"] == "heading" and gg["level"] <= root["level"]:
            raise MergeError(f"ada judul level {gg['level']} (\"{plain(gg['text'])[:40]}\") di dalam bagian level {root['level']}: "
                             f"judul sejajar/lebih tinggi dari akar tak boleh dibuat di Office")
        if op == "upd" and gg["kind"] == "heading" and gg["level"] <= root["level"]:
            raise MergeError("sebuah blok diubah menjadi judul selevel/di atas akar bagian — ditolak")
    if ops[0][0] == "upd" and (ops[0][2]["kind"] != "heading" or ops[0][2]["level"] != root["level"]):
        raise MergeError("judul akar bagian tak boleh diubah jenis/level-nya di Office")
    cnt = {"keep": 0, "upd": 0, "ins": 0, "del": 0}
    for op, _, _ in ops:
        cnt[op] += 1
    warn = []
    if any(op == "upd" and bb["kind"] == "table" and "long" in (bb["data"] or {}) for op, bb, _ in ops):
        warn.append("tabel yang diubah di Office: tampilan form (long-form) dibuat ulang dari isi tabel")
    new_assets = [a for a in res["assets"] if a["sha1"] not in {x["sha1"] for x in d["assets"]}]
    return {"ops": ops, "root_id": root["id"], "assets": new_assets, "pinned": len(pinned), "warnings": warn,
            "report": {"sama": cnt["keep"], "diubah": cnt["upd"], "baru": cnt["ins"], "dihapus": cnt["del"], "pin": len(pinned),
                       "peringatan": warn}}


# ------------------------------------------------------------------ terapkan
def _snap(b: dict) -> dict:
    return {"text": b["text"], "data": b["data"], "kind": b["kind"], "level": b["level"]}


def _brief(b: dict, limit: int = 4000) -> str:
    """Teks polos ringkas utk panel perubahan: paragraf/judul = teks tanpa markup; tabel = isi sel dipisah ' | '; gambar = [gambar]."""
    k = b["kind"]
    if k == "table":
        t = " | ".join(x.split(":", 1)[1] if ":" in x else x for x in _table_cells(b))
        t = re.sub(r"(\| )+$", "", t).strip(" |")
        return ("[tabel] " + t)[:limit]
    if k == "image":
        return "[gambar] " + str((b.get("data") or {}).get("alt") or "")[:200]
    return plain(b.get("text", "") or "").strip()[:limit]


def apply_merge(store, co: dict, plan: dict, user: str, keep: bool = False, expect_mrev: Optional[int] = None,
                authors: Optional[list] = None, via: str = "office", chg_total: Optional[int] = None) -> dict:
    """Terapkan rencana dalam SATU transaksi. keep=False: check-out selesai (status merged); keep=True: tetap berjalan (BASE disegarkan).
    `user` = pemilik check-out (cek lock, jurnal). `authors` = penyunting yang punya perubahan di interval ini (dari DS history.changes,
    atau pengunggah utk jalur manual): jadi pelaku yang dicatat di updated_by/riwayat blok (satu nama = tepat; beberapa = gabungan,
    ditulis 'A, B'). `chg_total` = jumlah history.changes DS yang kini sudah diatribusikan.
    Return data jurnal {co, upd:[{id,old,new}], ins:[ids], del:[ids], authors, merge_id}."""
    doc_id = co["doc_id"]
    authors = [a for a in (authors or []) if a] or [user]
    actor = ", ".join(authors)[:100]
    for a in plan["assets"]:                                 # gambar baru dari Office -> aset dokumen (di luar transaksi: butuh tx sendiri)
        store._ingest_image_asset(doc_id, a["path"])
    upd, ins, dele = [], [], []
    d_upd, d_ins, d_del = [], [], []
    with store.checkout_bypass(co["id"]), store._tx() as c:
        prev: Optional[int] = None
        for op, bb, gg in plan["ops"]:
            if op == "keep":
                prev = bb["id"]
            elif op == "del":
                store._mutate_in(c, bb["id"], user, None, {"deleted_at": _now()}, "office: hapus", by=actor)
                dele.append(bb["id"])
                d_del.append({"id": bb["id"], "kind": bb["kind"], "text": _brief(bb)})
            elif op == "upd":
                data = _new_data(bb["data"], gg)
                text = "" if gg["kind"] in ("table", "image") else gg["text"]
                if bb["kind"] == "note":
                    text = _unwrap_italic(text)
                kind = gg["kind"] if (bb["kind"] in TEXT_FAMILY and gg["kind"] in TEXT_FAMILY) else bb["kind"]
                level = gg["level"] if kind == "heading" else 0
                if kind == "heading" and bb["kind"] == "heading" and bb["id"] == plan["root_id"]:
                    level = bb["level"]
                if bb["kind"] == "note" and kind in ("paragraph", "note"):
                    kind = "note"
                sets = {"text": text, "plain": plain(text), "data": json.dumps(data, ensure_ascii=False),
                        "kind": kind, "level": level}
                store._mutate_in(c, bb["id"], user, None, sets, "office", by=actor)
                upd.append({"id": bb["id"], "old": _snap(bb),
                            "new": {"text": text, "data": data, "kind": kind, "level": level}})
                newb = {"kind": kind, "text": text, "data": data}
                d_upd.append({"id": bb["id"], "kind": kind, "old": _brief(bb), "new": _brief(newb)})
                prev = bb["id"]
            else:                                            # ins
                if prev is None:
                    raise MergeError("blok baru tanpa posisi acuan")
                data = _new_data(None, gg)
                text = "" if gg["kind"] in ("table", "image") else gg["text"]
                nid = store._insert_in(c, doc_id, prev, gg["kind"], text, gg["level"] if gg["kind"] == "heading" else 0,
                                       data, None, actor)
                ins.append(nid)
                d_ins.append({"id": nid, "kind": gg["kind"], "text": _brief({"kind": gg["kind"], "text": text, "data": data})})
                prev = nid
        # rentang check-out harus mengikuti subtree baru (blok baru di ujung bagian jatuh di luar rentang lama)
        rows = store._all(c, "SELECT id, kind, level, version, text, data, seq FROM cms_blocks WHERE doc_id=? AND deleted_at IS NULL "
                             "ORDER BY seq, id", (doc_id,))
        ids = _subtree(rows, co["root_id"])
        base = [{"id": r["id"], "version": r["version"], "kind": r["kind"], "level": r["level"],
                 "hash": _h((r["text"] or "") + "\x00" + (r["data"] or ""))} for r in rows if r["id"] in set(ids)]
        status = "active" if keep else "merged"
        # mrev = kendali konkurensi: dua callback/unggahan bersamaan yang merencanakan dari BASE yang sama -> yang kedua gagal & dibatalkan
        cur = store._x(c, "UPDATE cms_section_checkout SET first_id=?, last_id=?, base=?, status=?, ended_by=?, ended_at=?, "
                          "mrev=mrev+1, last_merge_at=?, last_error=NULL" + (", chg_seen=?" if chg_total is not None else "")
                          + " WHERE id=?" + (" AND mrev=?" if expect_mrev is not None else ""),
                       (ids[0], ids[-1], json.dumps(base), status, None if keep else user, None if keep else _now(), _now())
                       + ((chg_total,) if chg_total is not None else ()) + (co["id"],)
                       + ((expect_mrev,) if expect_mrev is not None else ()))
        if cur.rowcount == 0:
            raise MergeError("penggabungan lain sedang/baru saja berjalan untuk check-out ini — dibatalkan, coba lagi")
        merge_id = None
        if upd or ins or dele:                               # riwayat utk panel 'Lihat perubahan' (atomik bersama gabungannya)
            rp = plan["report"]
            merge_id = store.office_merge_log(c, doc_id, co, authors, via, user,
                                              {"sama": rp["sama"], "diubah": rp["diubah"], "baru": rp["baru"], "dihapus": rp["dihapus"]},
                                              {"upd": d_upd, "ins": d_ins, "del": d_del})
    return {"co": co["id"], "upd": upd, "ins": ins, "del": dele, "authors": authors, "merge_id": merge_id}


def _now() -> str:
    from .blockstore import _now as n
    return n()


def _h(s: str) -> str:
    import hashlib
    return hashlib.sha1(s.encode()).hexdigest()[:12]


def _subtree(rows: list[dict], root_id: int) -> list[int]:
    idx = next(i for i, r in enumerate(rows) if r["id"] == root_id)
    lv = rows[idx]["level"]
    out = [root_id]
    for r in rows[idx + 1:]:
        if r["kind"] == "heading" and r["level"] <= lv:
            break
        out.append(r["id"])
    return out
