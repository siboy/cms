"""Masker ketat identitas untuk katalog template v2 (isi dokumen contoh disalin utuh, jadi nama/nomor khusus proyek harus hilang).

Lapisan (berurutan):
  1. tpl_catalog.templatize: pemrakarsa/judul proyek/PT-CV/Desa-Kab.
  2. pola nomor: NIB, nomor surat/SK (a/b/c), koordinat, telepon, email, URL, NPWP -> [....]
  3. nama diri: deretan kata berhuruf kapital yang mengandung kata "bernama" (jarang di korpus & hampir tak pernah
     ditulis huruf kecil) -> [....]. Statistik korpus dari cache isi dokumen (Counter kata-kapital per dokumen).
Angka teknis (luas, debit, jumlah unit, tanggal) sengaja DIPERTAHANKAN: itu "nilai contoh" yang diminta.
"""
from __future__ import annotations

import re
from collections import Counter

from . import tpl_catalog as tc

PH = "[....]"
CAP_TOK = re.compile(r"^[A-Z][A-Za-z0-9&\-']{2,}$")
ALLCAP = re.compile(r"^[A-Z]{2,}$")
WORD = re.compile(r"[A-Za-zÀ-ÿ0-9&\-'\[\]\.]+")
GENERIC = {  # kata kapital umum yang bukan nama diri
    "indonesia", "republik", "undang", "peraturan", "menteri", "pemerintah", "lingkungan", "hidup", "kehutanan", "badan",
    "dinas", "kementerian", "direktorat", "jenderal", "nasional", "daerah", "provinsi", "kabupaten", "kota", "kecamatan",
    "desa", "kelurahan", "januari", "februari", "maret", "april", "mei", "juni", "juli", "agustus", "september", "oktober",
    "november", "desember", "senin", "selasa", "rabu", "kamis", "jumat", "sabtu", "minggu", "tabel", "gambar", "peta",
    "bab", "pasal", "ayat", "lampiran", "pulau", "sungai", "laut", "gunung", "danau", "selat", "teluk", "utara",
    "selatan", "barat", "timur", "tengah", "tenggara", "barat", "laut", "jalan", "jl", "analisis", "mengenai", "dampak",
    "usaha", "kegiatan", "rencana", "pembangunan", "persetujuan", "teknis", "izin", "tahun", "nomor", "tentang",
    "wajib", "memiliki", "upaya", "pengelolaan", "pemantauan", "surat", "pernyataan", "kesanggupan", "rumah", "sakit",
    "pusat", "balai", "kantor", "unit", "satuan", "kerja", "perangkat", "pelayanan", "terpadu", "satu", "pintu",
    "penanaman", "modal", "perizinan", "berusaha", "induk", "risiko", "tata", "ruang", "kawasan", "pemanfaatan",
    "konfirmasi", "kesesuaian", "standar", "nasional", "baku", "mutu", "air", "udara", "tanah", "limbah", "bahan",
    "perumahan", "komplek", "kompleks", "apartemen", "hotel", "cluster", "berbahaya", "beracun", "penduduk", "masyarakat", "pekerja", "tenaga", "kesehatan", "keselamatan",
}
HEAD_KEEP = {"pt", "cv", "ud", "ir", "dr", "drs", "dra", "h", "hj", "bapak", "ibu", "sdr", "sdri"}

NUM_PATTERNS = [
    (re.compile(r"\bAHU[-\w.]*(?:\s*TAHUN\s*\d{4})?", re.I), PH),                              # AHU-0031433.A.01.02.TAHUN 2024
    (re.compile(r"\b[A-Z]{1,3}-\d{2,}[\w.\-]*"), PH),                                          # C-499.HT.03.01-Th.2001
    (re.compile(r"\b(?=[0-9A-F]*\d)(?=[0-9A-F]*[A-F])[0-9A-F]{10,}\b"), PH),                    # kode heksa 67DA55102C8D8
    (re.compile(r"-?\d{1,3}[.,]\d{4,}\s*[,;]\s*-?\d{1,3}[.,]\d{4,}"), "[koordinat]"),          # -7.488759,111.045538
    (re.compile(r"\b\d{1,3}\s*°\s*\d{1,2}\s*['′]\s*\d{1,2}(?:[.,]\d+)?\s*(?:\"|″|'')?\s*[NSEWLUBTS]{1,2}\b"), "[koordinat]"),
    (re.compile(r"\b\d{10,}\b"), PH),                                                         # NIB, NPWP, NIK
    (re.compile(r"\b\d{2}\.\d{3}\.\d{3}\.\d-\d{3}\.\d{3}\b"), PH),                           # NPWP berformat
    (re.compile(r"(?<![\w/])\d[\w.\-]*(?:\s?/\s?[\w.\-]+){2,}"), PH),                          # 600.3.3.2/1615/18/2025
    (re.compile(r"(?:\+?62|0)[\s\-]?\d{2,4}[\s\-]?\d{3,4}[\s\-]?\d{3,5}\b"), PH),             # telepon
    (re.compile(r"[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+"), PH),
    (re.compile(r"(?:https?://|www\.)\S+"), PH),
    (re.compile(r"\b(?:SK|KEP|No\.?|Nomor)\s*[:.]?\s*[A-Z]{0,4}[.\-]?\d+[\w./\-]*(?:\s?/\s?[\w.\-]+)+"), PH),
]
DEGREE_RE = re.compile(r"((?:[A-Z][\w'\-]+\.?\s+){0,3}[A-Z][\w'\-]+),\s*(?=(?:S\.|M\.|Dr|Ir|ST\b|MT\b|ME\b|SE\b|SH\b|MM\b|MP\b|C\.EIA|ATPA|KTPA|Ak))")
BRAND_RE = re.compile(r"\b(Perumahan|Komplek|Kompleks|Apartemen|Hotel|Mall|Ruko|Cluster|Pasar|Taman|Villa|Resort|Plaza|Town|Residence|Grand|Kawasan)\s+"
                      r"((?:[A-Z][\w'\-]+)(?:\s+[A-Z][\w'\-]+){0,3})")
PERSON_SECTION = re.compile(r"penyusun|pelaksana studi|tim\b|personil|tenaga ahli|pengesahan|identitas", re.I)
PERSON_RE = re.compile(r"\b(Bapak|Ibu|Sdr\.?|Sdri\.?|Drs\.?|Dra\.?|Ir\.?|Dr\.?|H\.|Hj\.)\s+([A-Z][\w.'\-]+(?:\s+[A-Z][\w.'\-]+){0,3})")


PLACE_AFTER = re.compile(r"\b(?:Bupati|Walikota|Wali\s+Kota|Gubernur|Kabupaten|Kab\.|Kota|Provinsi|Prov\.|Kecamatan|Kec\.|Kelurahan|Desa|Dusun|"
                         r"Kampung|Nagari|Perda|Peraturan\s+Daerah|Peraturan\s+Bupati|Peraturan\s+Walikota|Pemerintah\s+Kabupaten|Pemkab|Pemkot)"
                         r"\s+((?:[A-Z][a-z]+)(?:\s+[A-Z][a-z]+){0,2})")


def build_stats(docs: list[list[dict]]) -> tuple[Counter, Counter, Counter, Counter, Counter, Counter]:
    """(cap_df, low_df, places): jumlah DOKUMEN yang memuat kata berhuruf kapital / huruf kecil, dan kata nama-tempat
    (kata kapital sesudah Kabupaten/Kota/Bupati/Desa/... di >=2 dokumen), dari paragraf cache."""
    cap_df: Counter = Counter()
    low_df: Counter = Counter()
    places: Counter = Counter()
    bi_df: Counter = Counter()                                 # pasangan kata kapital berurutan ("hak asasi") -> jumlah dokumen
    cap_n: Counter = Counter()                                 # jumlah kemunculan berhuruf kapital / kecil (bukan per dokumen)
    low_n: Counter = Counter()
    for items in docs:
        caps, lows, pl, bis = set(), set(), set(), set()
        for it in items:
            if it["k"] != "p":
                continue
            for m in PLACE_AFTER.finditer(it["t"]):
                pl.update(w.lower() for w in m.group(1).split() if w.lower() not in GENERIC and len(w) > 2)
            ws = [x.strip(".") for x in WORD.findall(it["t"])]
            for a, b in zip(ws, ws[1:]):
                if len(a) > 2 and len(b) > 2 and a[0].isupper() and b[0].isupper():
                    bis.add(a.lower() + " " + b.lower())
            for w in WORD.findall(it["t"]):
                w = w.strip(".")
                if len(w) < 3:
                    continue
                (caps if w[0].isupper() else lows).add(w.lower())
                (cap_n if w[0].isupper() else low_n)[w.lower()] += 1
        cap_df.update(caps)
        low_df.update(lows)
        places.update(pl)
        bi_df.update(bis)
    return (cap_df, low_df, Counter({w: c for w, c in places.items() if c >= 2}), cap_n, low_n,
            Counter({k: c for k, c in bi_df.items() if c >= 6}))


class Masker:
    def __init__(self, cap_df: Counter, low_df: Counter, places: Counter | None = None, cap_n: Counter | None = None,
                 low_n: Counter | None = None, bigrams: Counter | None = None, rare: int = 4, common_low: int = 12, n_docs: int = 1700):
        self.cap_df, self.low_df, self.rare, self.common_low = cap_df, low_df, rare, common_low
        self.cap_n, self.low_n, self.n_docs = cap_n or Counter(), low_n or Counter(), n_docs
        self.bigrams = bigrams or Counter()                                         # istilah resmi berpasangan ("Hak Asasi Manusia") dilindungi
        self.places = {w for w in (places or {}) if low_df[w] < 3 * common_low}          # nama tempat yang juga kata biasa tak dimasking

    def ratio(self, lw: str) -> float:
        c, l = self.cap_n[lw], self.low_n[lw]
        return c / (c + l) if c + l else 0.0

    def _is_rare(self, tok: str, prot: bool = False) -> bool:
        lw = tok.lower()
        if lw in GENERIC or lw in HEAD_KEEP or tok.startswith("["):
            return False
        if lw in self.places:
            return True
        if self.cap_df[lw] < self.rare and self.low_df[lw] < self.common_low:
            return True
        # hampir selalu berhuruf kapital & tidak umum di korpus (<8% dokumen) -> nama diri (Palembang, Calesya, ...)
        return (not prot and not ALLCAP.match(tok) and self.ratio(lw) > 0.8 and self.cap_df[lw] < 0.08 * self.n_docs and len(tok) > 3)

    def _is_namelike(self, tok: str, prot: bool = False) -> bool:
        lw = tok.lower()
        if prot or lw in GENERIC or lw in HEAD_KEEP or tok.startswith("[") or ALLCAP.match(tok) and len(tok) <= 5:
            return False
        return bool(CAP_TOK.match(tok)) and (self.low_df[lw] < self.common_low or self.ratio(lw) > 0.7)

    def _brand_tail(self, run: str) -> str:
        """Kata kapital sesudah Perumahan/Taman/Hotel/...: nama diri bila bukan istilah umum."""
        keep = []
        for w in run.split():
            lw = w.lower()
            if lw in GENERIC or lw in HEAD_KEEP or (self.low_df[lw] >= 3 * self.common_low and self.ratio(lw) <= 0.7):
                keep.append(w)
            else:
                keep.append(PH)
        return " ".join(keep)

    def names(self, text: str) -> str:
        toks = re.split(r"(\s+)", text)
        words = [i for i, t in enumerate(toks) if t.strip()]
        core = []
        for i in words:
            m = re.match(r"^([^\w\[]*)(.*?)([^\w\]]*)$", toks[i])
            core.append(m.group(2) if m else toks[i])
        n = len(words)
        low = [c.lower() for c in core]
        prot = [bool(j and (low[j - 1] + " " + low[j]) in self.bigrams or j + 1 < n and (low[j] + " " + low[j + 1]) in self.bigrams)
                for j in range(n)]
        mark = [False] * n
        for j in range(n):
            if core[j] and CAP_TOK.match(core[j]) and self._is_rare(core[j], prot[j]):
                mark[j] = True
        # perluas ke kata kapital bertetangga yang "mirip nama" (kata yang jarang ditulis huruf kecil)
        for _ in range(3):
            ch = False
            for j in range(n):
                if not mark[j] and core[j] and self._is_namelike(core[j], prot[j]):
                    if (j and mark[j - 1]) or (j + 1 < n and mark[j + 1]):
                        mark[j] = ch = True
            if not ch:
                break
        for _ in range(2):                                       # "[....] Land", "[....] Village": kata kapital langsung sesudahnya
            for j in range(n - 1):
                if mark[j] and not mark[j + 1] and core[j + 1] and CAP_TOK.match(core[j + 1]):
                    lw = core[j + 1].lower()
                    if lw not in GENERIC and lw not in HEAD_KEEP and (self.low_df[lw] < 40 or self.ratio(lw) > 0.5) and not toks[words[j]].endswith("."):
                        mark[j + 1] = True
        out, j = [], 0
        while j < n:
            if mark[j]:
                k = j
                while k + 1 < n and mark[k + 1]:
                    k += 1
                first, last = toks[words[j]], toks[words[k]]
                lead = re.match(r"^[^\w\[]*", first).group(0)
                trail = re.search(r"[^\w\]]*$", last).group(0)
                out.append(lead + PH + trail)
                j = k + 1
            else:
                out.append(toks[words[j]])
                j += 1
        return " ".join(out)

    def aggressive(self, text: str) -> str:
        """Bagian penyusun/tim: setiap kata kapital yang bukan istilah umum dianggap nama orang."""
        def sub(m):
            w = m.group(0)
            lw = w.lower()
            return w if lw in GENERIC or lw in HEAD_KEEP or self.cap_df[lw] >= 0.05 * self.n_docs or w.startswith("[") else PH
        return re.sub(r"\b[A-Z][a-z]{2,}\b", sub, text)

    def mask(self, text: str, applicant: str = "", title: str = "", person_section: bool = False) -> str:
        t = tc.templatize(text, applicant, title)
        t = DEGREE_RE.sub(PH + ", ", t)
        t = BRAND_RE.sub(lambda m: f"{m.group(1)} " + self._brand_tail(m.group(2)), t)
        if person_section:
            t = self.aggressive(t)
        for rx, ph in NUM_PATTERNS:
            t = rx.sub(ph, t)
        t = PERSON_RE.sub(lambda m: f"{m.group(1)} {PH}", t)
        t = PLACE_AFTER.sub(lambda m: m.group(0)[: m.start(1) - m.start(0)] + PH, t)
        t = re.sub(r"(\])([.,;:/])(?=[A-Za-z])", r"\1\2 ", t)          # "[nama].Sragen" -> kata menempel pada placeholder
        t = self.names(t)
        def tail(m):                                               # "[....] Land" / "[....] Green": sisa nama merek sesudah placeholder
            w = m.group(2)
            lw = w.lower()
            return m.group(0) if lw in GENERIC or lw in HEAD_KEEP or (self.low_df[lw] >= 40 and self.ratio(lw) <= 0.5) else m.group(1) + PH
        for _ in range(2):
            t = re.sub(r"(\[\.\.\.\.\]\s+)([A-Z][a-z]{2,})\b", tail, t)
        t = re.sub(r"(\[\.\.\.\.\][\s,/\-]*){2,}", PH + " ", t)
        return re.sub(r"\s+", " ", t).strip()
