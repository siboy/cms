#!/usr/bin/env python3
"""Katalog template v2: outline konsensus + ISI konsensus (paragraf baku, isian, tabel LENGKAP dgn baris) per (jenis dokumen x kegiatan).

    docker run --rm -v /root/cms:/work -v cms-chp_app_data:/data -w /work -e PYTHONPATH=/work \\
        --env-file <(grep '^CMS_NAS_' /root/cms-tenants/chp/.env) cms-collab:dev \\
        python -W ignore scripts/tpl_v2.py all --kind ukl_upl --cat properti

Alur (v1 tidak diubah; hasil v2 ke /data/tpl/v2/):
  select  pilih dokumen PALING LENGKAP dari cache (cakupan bagian, volume isi; dokumen imitasi -- terisi seadanya,
          banyak placeholder/paragraf sangat pendek/duplikat -- dilewati)
  fetch   baca ulang HANYA dokumen terpilih dari NAS (mode full: baris tabel + paragraf panjang), topeng ketat (utils/tpl_mask),
          simpan ke /data/tpl/v2/full_<kind>-<cat>.json (kunci = id proyek, bukan nama berkas/perusahaan)
  build   konsensus isi: paragraf = klaster kemiripan lintas dokumen (wakil = medoid), isian label:nilai, tabel (header + baris
          dari dokumen yang barisnya paling terisi). Bagian tanpa paragraf konsensus dipenuhi dari dokumen terlengkap
          (ditandai src="contoh"). Dokumen yang lolos penyaringan akhir dicatat di "pool".
"""
from __future__ import annotations

import argparse
import io
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils import tpl_catalog as tc  # noqa: E402
from utils.tpl_mask import Masker, build_stats, PH, PERSON_SECTION  # noqa: E402
from utils.tpl_outline import extract_content  # noqa: E402

STATE = Path(os.environ.get("CMS_TPL_STATE_DIR") or "/data/tpl")
V2 = STATE / "v2"
POOL_K = {"ukl_upl": 12, "andal": 8, "rkl_rpl": 10}
IDENTITY = re.compile(r"nama|alamat|telp|telepon|fax|email|e-mail|pimpinan|penanggung jawab|npwp|nib|jabatan|kode pos|kontak|website", re.I)


def toks(t: str) -> frozenset:
    return frozenset(re.findall(r"[a-zà-ÿ]{3,}", re.sub(r"\[[^\]]*\]", "", t.lower())))


def jac(a: frozenset, b: frozenset) -> float:
    u = len(a | b)
    return len(a & b) / u if u else 0.0


def load_state():
    cache = json.load(open(STATE / "content_cache.json"))
    man = json.load(open(STATE / "manifest.json"))["docs"]
    return cache, man


def group_docs(cache, man, kind, cat):
    """cat 'umum' = semua dokumen jenis itu (sama dgn template *-umum v1)."""
    return [n for n, e in man.items() if e["kind"] == kind and e["status"] == "ok" and (cat == "umum" or e["cat"] == cat) and n in cache]


def node_paths(nodes):
    st, out = [], []
    for nd in nodes:
        st = st[:nd["l"] - 1] + [tc.canon_key(nd["t"])]
        out.append(tuple(st))
    return out


def sections(items, keep):
    st, cur, res = [], None, defaultdict(list)
    for it in items:
        if it["k"] == "h":
            st = st[:it["l"] - 1]
            if len(st) < it["l"] - 1:
                cur = None
                continue
            st.append(tc.canon_key(it["t"]))
            cur = tuple(st)
        elif cur in keep:
            res[cur].append(it)
    return res


def quality(items, paths, keep):
    """(skor, cakupan, alasan_imitasi) -- makin tinggi makin lengkap & wajar."""
    secs = sections(items, keep)
    ps = [i["t"] for v in secs.values() for i in v if i["k"] == "p"]
    if not ps:
        return 0.0, 0.0, "tanpa-paragraf"
    cov = sum(1 for p in paths if sum(len(i.get("t", "")) for i in secs.get(p, []) if i["k"] == "p") >= 200) / max(1, len(paths))
    chars = sum(len(t) for t in ps)
    short = sum(1 for t in ps if len(t) < 40) / len(ps)
    plc = sum(1 for t in ps if re.search(r"…|(?<!\[)\.{4,}(?!\])|\bxx+\b|\[\s*\]|\bdiisi\b|\bisi (?:dengan|sesuai)\b", t, re.I)) / len(ps)
    dup = 1 - len(set(ps)) / len(ps)
    tbl_rows = sum(len([r for r in i.get("rows", []) if any(c for c in r)]) for v in secs.values() for i in v if i["k"] == "t")
    why = []
    if short > 0.55:
        why.append("terlalu-banyak-paragraf-pendek")
    if plc > 0.12:
        why.append("banyak-placeholder")
    if dup > 0.3:
        why.append("duplikat-berulang")
    if cov < 0.45:
        why.append("cakupan-bagian-rendah")
    score = cov * 100 + min(chars, 80000) / 1000 - 40 * short - 120 * plc - 60 * dup + min(tbl_rows, 60) / 6
    return score, cov, ",".join(why)


def cmd_select(a):
    cache, man = load_state()
    names = group_docs(cache, man, a.kind, a.cat)
    docs = [cache[n] for n in names]
    nodes = tc.consensus([[(x["l"], x["t"]) for x in d if x["k"] == "h"] for d in docs])
    paths = node_paths(nodes)
    keep = set(paths)
    rows = []
    for n, d in zip(names, docs):
        s, cov, why = quality(d, paths, keep)
        rows.append({"name": n, "pid": man[n]["pid"], "score": round(s, 1), "cov": round(cov, 2), "why": why,
                     "terbit": bool(man[n].get("terbit"))})
    rows.sort(key=lambda r: (r["why"] != "", -(r["score"] + (8 if r["terbit"] else 0))))
    k = a.k or POOL_K[a.kind]
    sel = [r for r in rows if not r["why"]][:k]
    print(f"{a.kind}-{a.cat}: {len(names)} dokumen, {len(nodes)} node; layak {sum(1 for r in rows if not r['why'])}, dipilih {len(sel)};"
          f" ditolak-awal: {Counter(w for r in rows if r['why'] for w in r['why'].split(','))}")
    V2.mkdir(parents=True, exist_ok=True)
    json.dump({"kind": a.kind, "cat": a.cat, "n_group": len(names), "selected": sel, "rejected": [r for r in rows if r["why"]]},
              open(V2 / f"select_{a.kind}-{a.cat}.json", "w"), ensure_ascii=False, indent=1)
    return sel


def masker(cache):
    sp = V2 / "maskstats.json"
    V2.mkdir(parents=True, exist_ok=True)
    if sp.is_file():
        d = json.load(open(sp))
        return Masker(Counter(d["cap"]), Counter(d["low"]), Counter(d["places"]), Counter(d["cap_n"]), Counter(d["low_n"]),
                      Counter(d["bi"]), n_docs=len(cache))
    cap, low, places, cap_n, low_n, bi = build_stats(list(cache.values()))
    json.dump({"cap": cap, "low": low, "places": places, "cap_n": cap_n, "low_n": low_n, "bi": bi}, open(sp, "w"))
    return Masker(cap, low, places, cap_n, low_n, bi, n_docs=len(cache))


def mask_items(items, mk, applicant, title):
    out = []
    ps = False                                                 # sedang di bawah bagian penyusun/tim (nama orang)
    for it in items:
        k = it["k"]
        if k == "h":
            ps = bool(PERSON_SECTION.search(it["t"]))
            out.append(it)
        elif k == "p":
            out.append({"k": "p", "t": mk.mask(it["t"], applicant, title, ps)})
        else:
            d = {"k": k, "n": it.get("n"), "cap": mk.mask(it.get("cap") or "", applicant, title)}
            if k == "t":
                d["h"] = [[mk.mask(c, applicant, title) for c in r] for r in it["h"]]
            else:
                d["labels"] = it["labels"]
            d["rows"] = [[mk.mask(c, applicant, title, ps) for c in r] for r in it.get("rows", [])]
            out.append(d)
    return out


_NAS: list = []


def nas():
    """(SynologyReader, meta proyek) -- dimuat sekali per proses."""
    if not _NAS:
        from utils.kd_nas import SynologyReader
        import tpl_build as tb
        r = SynologyReader()
        _NAS.extend([r, tb.load_meta(r)])
    return _NAS[0], _NAS[1]


def cmd_fetch(a):
    cache, man = load_state()
    sel = json.load(open(V2 / f"select_{a.kind}-{a.cat}.json"))["selected"]
    mk = masker(cache)
    if a.from_cache:                                          # NAS tak terjangkau: pakai isi cache (tanpa baris tabel)
        full = {}
        for s in sel:
            items = []
            for it in cache[s["name"]]:
                if it["k"] == "kv":
                    it = dict(it, rows=[[lb, ":", PH] for lb in it["labels"]])
                items.append(it)
            full[f"{s['pid']}_{a.kind}"] = {"pid": s["pid"], "items": mask_items(items, mk, "", "")}
        json.dump(full, open(V2 / f"fullc_{a.kind}-{a.cat}.json", "w"), ensure_ascii=False)
        print("dari cache:", len(full), "dokumen")
        return
    r, meta = nas()
    import tpl_build as tb
    outp = V2 / f"full_{a.kind}-{a.cat}.json"
    full = json.load(open(outp)) if outp.is_file() else {}
    for s in sel:
        key = f"{s['pid']}_{a.kind}"
        if key in full:
            continue
        e = man[s["name"]]
        mt = meta.get(e["pid"]) or {}
        try:
            raw = r.read_bytes(f"{tb.BASE}/dokumen/{e['folder']}/{e['name']}")
            items = extract_content(io.BytesIO(raw), full=True)
        except Exception as ex:                                # noqa: BLE001
            print("  gagal", s["pid"], ex, file=sys.stderr)
            continue
        full[key] = {"pid": e["pid"], "items": mask_items(items, mk, mt.get("applicant", ""), mt.get("title", ""))}
        print("  baca", key, len(items), "item")
    json.dump(full, open(outp, "w"), ensure_ascii=False)
    print("tersimpan", outp, len(full), "dokumen")


def kv_pairs(it):
    pairs = []
    for r in it.get("rows", []):
        for i, c in enumerate(r):
            if c.strip() == ":" and i > 0:
                lb = r[i - 1].strip()
                if lb and not re.fullmatch(r"[\d.\s]+", lb):
                    val = " ".join(x for x in r[i + 1:] if x).strip()
                    pairs.append((lb, val))
                break
    return pairs


def cmd_build(a):
    cache, man = load_state()
    names = group_docs(cache, man, a.kind, a.cat)
    gdocs = [cache[n] for n in names]
    nodes = tc.consensus([[(x["l"], x["t"]) for x in d if x["k"] == "h"] for d in gdocs])
    paths = node_paths(nodes)
    keep = set(paths)
    pre = "fullc" if a.from_cache else "full"
    full = json.load(open(V2 / f"{pre}_{a.kind}-{a.cat}.json"))
    # penyaringan akhir dgn isi lengkap: buang dokumen imitasi / tidak lengkap
    qs = {k: quality(v["items"], paths, keep) for k, v in full.items()}
    top = max((q[0] for q in qs.values()), default=0)
    used = {k: v for k, v in full.items() if not qs[k][2] and qs[k][0] >= 0.6 * top}
    skipped = {k: (qs[k][2] or "skor-rendah") for k in full if k not in used}
    pool = list(used)
    n = len(pool)
    secs = {k: sections(used[k]["items"], keep) for k in pool}
    need = max(2, math.ceil(0.35 * n))
    best = sorted(pool, key=lambda k: -qs[k][0])
    nfill = ntab = 0
    out = []
    for nd, p in zip(nodes, paths):
        blocks = []
        # ---- paragraf: klaster kemiripan
        cl: list[dict] = []
        for k in pool:
            sect = [i for i in secs[k].get(p, []) if i["k"] == "p"]
            for pos, it in enumerate(sect):
                t = it["t"]
                if len(t) < 20 or len(t) > 1800:
                    continue
                tk = toks(t)
                if len(tk) < 3:
                    continue
                for c in cl:
                    if jac(tk, c["tk"]) >= 0.5:
                        c["m"].append((k, t, tk, pos / max(1, len(sect))))
                        break
                else:
                    cl.append({"tk": tk, "m": [(k, t, tk, pos / max(1, len(sect)))]})
        good = [c for c in cl if len({m[0] for m in c["m"]}) >= need]
        good.sort(key=lambda c: sum(m[3] for m in c["m"]) / len(c["m"]))
        for c in good[:12]:
            med = max(c["m"], key=lambda m: (sum(jac(m[2], o[2]) for o in c["m"]), len(m[1])))
            blocks.append({"k": "p", "t": med[1], "s": round(100 * len({m[0] for m in c["m"]}) / n), "src": "konsensus"})
        if not any(b["k"] == "p" for b in blocks):                 # fallback: dokumen terlengkap yang punya bagian ini
            for k in best:
                sect = [i for i in secs[k].get(p, []) if i["k"] == "p" and 20 <= len(i["t"]) <= 1800]
                if sum(len(i["t"]) for i in sect) >= 150:
                    blocks += [{"k": "p", "t": i["t"], "s": round(100 / n), "src": "contoh"} for i in sect[:6]]
                    break
        # ---- isian label:nilai
        lab: dict = {}
        for k in pool:
            seen = set()
            for pos, it in enumerate(i for i in secs[k].get(p, []) if i["k"] == "kv"):
                for lb, val in kv_pairs(it):
                    kk = tc.norm_key(lb)
                    if kk in seen:
                        continue
                    seen.add(kk)
                    d = lab.setdefault(kk, {"lb": lb, "docs": 0, "pos": [], "vals": []})
                    d["docs"] += 1
                    d["pos"].append(len(lab))
                    d["vals"].append(val)
        rows = []
        for kk, d in sorted(lab.items(), key=lambda x: sum(x[1]["pos"]) / len(x[1]["pos"])):
            if d["docs"] < max(2, math.ceil(0.3 * n)):
                continue
            vals = [v for v in d["vals"] if v and v != PH]
            val = PH if IDENTITY.search(d["lb"]) or not vals else max(vals, key=lambda v: (vals.count(v), len(v)))
            rows.append([d["lb"], val])
        if len(rows) >= 2:
            blocks.append({"k": "kv", "rows": rows, "s": round(100 * min(lab[tc.norm_key(r[0])]["docs"] for r in rows) / n)})
        # ---- tabel: header + baris dari dokumen terisi
        tb: dict = defaultdict(list)
        for k in pool:
            seen = set()
            for pos, it in enumerate(i for i in secs[k].get(p, []) if i["k"] == "t"):
                key = tc.norm_key(" ".join(it["h"][0]))
                if key in seen:
                    continue
                seen.add(key)
                tb[key].append((k, it, pos))
        for key, lst in sorted(tb.items(), key=lambda x: sum(m[2] for m in x[1]) / len(x[1])):
            if len(lst) < max(2, math.ceil(0.2 * n)):
                continue
            hh = Counter(json.dumps(m[1]["h"], ensure_ascii=False) for m in lst).most_common(1)[0][0]
            hdr = json.loads(hh)
            nh = len(hdr)

            def body(it):
                rs = [r for r in it.get("rows", [])[nh:] if sum(1 for c in r if c) >= max(2, len(r) // 2)]
                if rs:
                    modal = Counter(len(r) for r in rs).most_common(1)[0][0]
                    rs = [r for r in rs if len(r) == modal or len(r) <= len(hdr[0])]
                    if len(rs) > 1 and len(rs[0]) > len(hdr[0]):                 # baris sub-header gabungan sel
                        rs = rs[1:]
                hk = {" ".join(c.lower() for c in r) for r in hdr}
                seen_r, clean = set(), []
                for r in rs:                                                   # header yang berulang di tengah tabel & baris kembar
                    k = " ".join(c.lower() for c in (r[1:] if r and re.fullmatch(r"[\d.\s]*", r[0]) else r))      # abaikan nomor urut
                    if " ".join(c.lower() for c in r) in hk or k in seen_r:
                        continue
                    seen_r.add(k)
                    clean.append(r)
                cells = [c for r in clean for c in r]
                useless = sum(1 for c in cells if not re.sub(r"[\d.,\s\[\]\-/:]|\.\.\.\.", "", c))
                return [] if cells and useless / len(cells) > 0.6 else clean
            donor = max(lst, key=lambda m: (len(body(m[1])) > 0, min(len(body(m[1])), 25), len(" ".join(" ".join(r) for r in body(m[1])))))
            br = body(donor[1])[:25]
            b = {"k": "t", "h": hdr, "r": br, "s": round(100 * len(lst) / n)}
            cp = Counter(m[1].get("cap") for m in lst if m[1].get("cap")).most_common(1)
            if cp:
                b["cap"] = cp[0][0]
            blocks.append(b)
            ntab += 1 if br else 0
        n2 = dict(nd)
        if re.search(r"daftar pustaka|referensi|lampiran", nd["t"], re.I):
            blocks = []
        if blocks:
            n2["b"] = blocks
            nfill += 1
        out.append(n2)
    cat_label = tc.CAT_LABEL.get(a.cat, a.cat)
    sel = json.load(open(V2 / f"select_{a.kind}-{a.cat}.json"))
    n_layak = len(sel["selected"]) + sum(1 for r in sel["rejected"] if False)
    tpl = {"id": f"{a.kind}-{a.cat}", "kind": a.kind, "category": a.cat, "category_label": cat_label,
           "sampel_terbatas": n < 5, "n_layak": n_layak,
           "n_docs_group": len(names), "pool": {"dipakai": n, "dilewati": skipped},
           "n_nodes": len(out), "n_nodes_terisi": nfill, "n_tabel_berisi": ntab, "nodes": out}
    outp = V2 / f"{'tplc' if a.from_cache else 'tpl'}_{a.kind}-{a.cat}.json"
    json.dump({"version": 2, "generated": date.today().isoformat(), "template": tpl}, open(outp, "w"), ensure_ascii=False, indent=1)
    print(f"{tpl['id']}: pool {n} (dilewati {len(skipped)}: {Counter(skipped.values())}); node {nfill}/{len(out)} terisi; tabel berisi {ntab}")
    print("tersimpan", outp)


def cmd_batch(a):
    """Semua kelompok (jenis x kegiatan) yang punya >= --min dokumen layak; kelompok yang gagal dicatat, tidak menghentikan."""
    cache, man = load_state()
    groups = sorted({(e["kind"], e["cat"]) for e in man.values() if e["kind"] in POOL_K and e["status"] == "ok"} |
                    {(k, "umum") for k in POOL_K})
    done, bad = [], []
    for kind, cat in groups:
        if a.only and f"{kind}-{cat}" not in a.only.split(","):
            continue
        b = argparse.Namespace(kind=kind, cat=cat, k=0, from_cache=a.from_cache)
        try:
            sel = cmd_select(b)
            if len(sel) < a.min:
                print(f"== lewati {kind}-{cat}: hanya {len(sel)} dokumen layak"); bad.append((kind, cat, f"layak={len(sel)}"))
                continue
            cmd_fetch(b)
            cmd_build(b)
            done.append(f"{kind}-{cat}")
        except Exception as ex:                                # noqa: BLE001
            print(f"== GAGAL {kind}-{cat}: {type(ex).__name__}", file=sys.stderr); bad.append((kind, cat, type(ex).__name__))
    json.dump({"done": done, "skipped": bad}, open(V2 / "batch_ringkas.json", "w"), ensure_ascii=False)
    print("batch selesai:", len(done), "kelompok; dilewati/gagal:", len(bad))


def cmd_sweep(a):
    """Lewatkan ulang masker pada hasil tpl_*.json (tanpa membaca NAS): menangkap sisa nama setelah aturan diperketat."""
    cache, _ = load_state()
    mk = masker(cache)
    for f in sorted(V2.glob("tpl_*.json")):
        d = json.load(open(f))
        n = 0
        for nd in d["template"]["nodes"]:
            for b in nd.get("b", []):
                if b["k"] == "p":
                    t = mk.mask(b["t"]); n += t != b["t"]; b["t"] = t
                elif b["k"] == "kv":
                    b["rows"] = [[mk.mask(c) for c in r] for r in b["rows"]]
                else:
                    b["h"] = [[mk.mask(c) for c in r] for r in b["h"]]
                    b["r"] = [[mk.mask(c) for c in r] for r in b["r"]]
                    if b.get("cap"):
                        b["cap"] = mk.mask(b["cap"])
        json.dump(d, open(f, "w"), ensure_ascii=False, indent=1)
        print("sweep", f.name, "paragraf berubah:", n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["select", "fetch", "build", "all", "batch", "sweep"])
    ap.add_argument("--kind")
    ap.add_argument("--cat")
    ap.add_argument("--min", type=int, default=3)
    ap.add_argument("--only", default="")
    ap.add_argument("--k", type=int, default=0)
    ap.add_argument("--from-cache", action="store_true", help="tanpa NAS: isi dari cache (tabel tanpa baris)")
    a = ap.parse_args()
    if a.cmd == "batch":
        return cmd_batch(a)
    if a.cmd == "sweep":
        return cmd_sweep(a)
    if not (a.kind and a.cat):
        ap.error("--kind dan --cat wajib")
    if a.cmd in ("select", "all"):
        cmd_select(a)
    if a.cmd in ("fetch", "all"):
        cmd_fetch(a)
    if a.cmd in ("build", "all"):
        cmd_build(a)


if __name__ == "__main__":
    main()
