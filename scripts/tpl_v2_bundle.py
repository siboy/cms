#!/usr/bin/env python3
"""Sisipkan template v2 (hasil scripts/tpl_v2.py) ke bundel katalog sebuah tenant sebagai entri terpisah "<jenis>-<kegiatan>-v2".

    python scripts/tpl_v2_bundle.py --src /data/tpl/v2 --bundle /data/tpl/data/templates.json ukl_upl-properti andal-umum rkl_rpl-umum

v1 tidak disentuh; menjalankan ulang menimpa entri -v2 lama. Cadangkan bundel dulu (skrip tidak membuat cadangan).
"""
import argparse
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import tpl_catalog as tc  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--src", default="/data/tpl/v2")
ap.add_argument("--bundle", required=True)
ap.add_argument("ids", nargs="+", help="mis. ukl_upl-properti")
a = ap.parse_args()
bundle = json.load(open(a.bundle, encoding="utf-8"))
new = []
for i in a.ids:
    t = json.load(open(f"{a.src}/tpl_{i}.json", encoding="utf-8"))["template"]
    e = tc.finalize(f"{i}-v2", t["kind"], t["category"], t["nodes"], t["pool"]["dipakai"], "v2", " (v2 — terisi contoh)")
    e["v2"] = True
    new.append(e)
ids = {e["id"] for e in new}
bundle["templates"] = [x for x in bundle["templates"] if x["id"] not in ids] + new
json.dump(bundle, open(a.bundle, "w", encoding="utf-8"), ensure_ascii=False)
print("bundel:", len(bundle["templates"]), "template; v2 ditambahkan:", sorted(ids))
