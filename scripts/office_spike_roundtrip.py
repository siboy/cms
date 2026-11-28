"""Fase 0(a) rencana Office-hybrid: ukur kehilangan saat bagian (subtree H1/H2) diekspor -> diimpor lagi.

Pakai:  python scripts/office_spike_roundtrip.py <file.docx> [<file2.docx> ...] [--out DIR] [--minblocks N]
Per dokumen: impor ke SQLite sementara, untuk tiap heading level 1-2 ambil subtree, build_docx(subtree) ->
docx_blocks.extract(fragmen) -> sejajarkan (difflib) dgn kunci (kind, level, teks polos ternormalisasi).
Laporan: sama / diubah / baru / hilang per bagian dan agregat. Tanpa Office: round-trip murni mesin kita.
"""
import argparse
import difflib
import hashlib
import json
import os
import re
import sys
import tempfile
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import blockstore, docx_blocks, docx_build  # noqa: E402

NUM_PREFIX = re.compile(r"^\s*(?:BAB\s+[IVXLC]+\.?|\d+(?:\.\d+)*\.?|[A-Z]\.|[ivx]+\.)\s+", re.I)


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", docx_blocks.plain(s or "")).strip().lower()


def key(b: dict, strip_num: bool = False):
    k = b["kind"]
    if k == "table":
        rows = b["data"]["rows"]
        cells = "|".join(norm(" ".join(x["text"] if "text" in x else
                                       " ".join(bb.get("text", "") for bb in x.get("blocks", [])) for x in r["cells"]))
                         for r in rows)
        return ("table", len(rows), b["data"].get("ncols"), hashlib.sha1(cells.encode()).hexdigest()[:10])
    if k == "image":
        return ("image", b["data"].get("asset", ""))
    t = norm(b.get("text", ""))
    if strip_num and k in ("heading", "caption"):
        t = NUM_PREFIX.sub("", t)
    return (k, b.get("level", 0) if k == "heading" else 0, t)


def similar(a, b):
    return a[0] == b[0] and a[0] in ("heading", "paragraph", "list_item", "caption", "note") \
        and difflib.SequenceMatcher(None, a[2], b[2]).ratio() >= 0.6


def compare(base, got):
    kb = [key(b) for b in base]
    kg = [key(b, strip_num=True) for b in got]
    kb2 = [(x[0], x[1], NUM_PREFIX.sub("", x[2])) if x[0] in ("heading", "caption") else x for x in kb]
    sm = difflib.SequenceMatcher(None, kb2, kg, autojunk=False)
    same = chg = new = gone = 0
    examples = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            same += i2 - i1
        elif op == "delete":
            gone += i2 - i1
            examples += [("hilang", kb[i][0], str(kb[i][-1])[:60]) for i in range(i1, i2)]
        elif op == "insert":
            new += j2 - j1
            examples += [("baru", kg[j][0], str(kg[j][-1])[:60]) for j in range(j1, j2)]
        else:  # replace: pasangkan yg mirip
            n = min(i2 - i1, j2 - j1)
            for t in range(n):
                if similar(kb2[i1 + t], kg[j1 + t]):
                    chg += 1
                    examples.append(("diubah", kb[i1 + t][0], str(kb2[i1 + t][-1])[:50] + " => " + str(kg[j1 + t][-1])[:50]))
                else:
                    gone += 1
                    new += 1
                    examples.append(("ganti", kb[i1 + t][0], str(kb2[i1 + t][-1])[:50] + " => " + str(kg[j1 + t][-1])[:50]))
            gone += (i2 - i1) - n
            new += (j2 - j1) - n
    return same, chg, new, gone, examples


def subtrees(blocks, maxlvl=2):
    out = []
    for i, b in enumerate(blocks):
        if b["kind"] == "heading" and b["level"] <= maxlvl:
            j = i + 1
            while j < len(blocks) and not (blocks[j]["kind"] == "heading" and blocks[j]["level"] <= b["level"]):
                j += 1
            out.append((b, blocks[i:j]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", default=None)
    ap.add_argument("--minblocks", type=int, default=5)
    ap.add_argument("--show", type=int, default=6, help="contoh selisih per dokumen")
    a = ap.parse_args()
    tot = Counter()
    for f in a.files:
        work = a.out or tempfile.mkdtemp(prefix="spike_")
        wd = os.path.join(work, re.sub(r"\W+", "_", os.path.basename(f))[:40])
        os.makedirs(wd, exist_ok=True)
        res = docx_blocks.extract(f, os.path.join(wd, "media"))
        st = blockstore.open_sqlite(os.path.join(wd, "d.db"))
        doc = st.import_result(res, os.path.join(wd, "media"), "spike", f)
        d = st.load_document(doc)
        blocks = [b for b in d["blocks"] if b["part"] == "body"] or d["blocks"]
        sec = [(h, sb) for h, sb in subtrees(blocks) if len(sb) >= a.minblocks]
        agg = Counter()
        ex = []
        lost_fmt = Counter()
        for h, sb in sec:
            frag = os.path.join(wd, f"frag_{h['id']}.docx")
            try:
                docx_build.build_docx(sb, d["assets"], dict(d["meta"], fragment=True), frag, d["media_dir"])
                got = docx_blocks.extract(frag, os.path.join(wd, "media2"))["blocks"]
            except Exception as e:  # noqa
                agg["galat"] += 1
                ex.append(("GALAT", h["text"][:30], repr(e)[:80]))
                continue
            s, c, n, g, e = compare(sb, got)
            agg.update(sama=s, diubah=c, baru=n, hilang=g, bagian=1)
            if c + n + g:
                agg["bagian_berubah"] += 1
            ex += [(h["text"][:25],) + x for x in e]
        tot.update(agg)
        print(f"\n== {os.path.basename(f)}: {len(blocks)} blok, {len(sec)} bagian H1/H2 (>= {a.minblocks} blok)")
        print("  ", dict(agg))
        for x in ex[:a.show]:
            print("   -", x)
    print("\nTOTAL", dict(tot))


if __name__ == "__main__":
    main()
