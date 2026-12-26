#!/usr/bin/env python3
"""NPV, IRR, BCR, payback, sensitivitas (skill ta-ekonomi-kelayakan).
Pakai:  python3 hitung_kelayakan.py params.json      -> tabel dasar + sensitivitas
        python3 hitung_kelayakan.py --uji            -> uji angka analitik + uji end-to-end sensitivitas
params.json: lihat contoh_params.json. Tiap parameter WAJIB punya label sumber ("label_*"):
 [dokumen klien] / [data BI] / [data BPS] / [aturan resmi] / [inferensi]. Label kosong -> peringatan."""
import json, sys

def npv(r, a): return sum(c / (1 + r) ** t for t, c in enumerate(a))

def irr(a, lo=-0.99, hi=10.0):
    """Bisection; None bila arus tidak berganti tanda pada [lo, hi]."""
    flo = npv(lo, a)
    if flo * npv(hi, a) > 0: return None
    for _ in range(500):
        m = (lo + hi) / 2; fm = npv(m, a)
        if abs(fm) < 1e-10: return m
        if flo * fm < 0: hi = m
        else: lo, flo = m, fm
    return (lo + hi) / 2

def irr_interpolasi(a, r1, r2):
    """Rumus yang lazim di dokumen contoh: IRR = DF1 + (DF2-DF1)*NPV1/(NPV1-NPV2).
    Hanya pendekatan linier; dipakai untuk MEMERIKSA angka dokumen, bukan untuk menghitung."""
    n1, n2 = npv(r1, a), npv(r2, a)
    return r1 + (r2 - r1) * n1 / (n1 - n2)

def payback(a):
    k = 0.0
    for t, c in enumerate(a):
        p, k = k, k + c
        if t > 0 and p < 0 <= k: return t - 1 + (-p / c)
    return None

def hitung(p, fm=1.0, fb=1.0, r=None):
    r = p["diskonto"] if r is None else r
    n = max(len(p["investasi"]), len(p["manfaat"]), len(p["biaya_om"]))
    g = lambda x, i: x[i] if i < len(x) else 0.0
    B = [g(p["manfaat"], i) * fm for i in range(n)]
    C = [(g(p["investasi"], i) + g(p["biaya_om"], i)) * fb for i in range(n)]
    a = [b - c for b, c in zip(B, C)]; pc = npv(r, C)
    return {"npv": npv(r, a), "irr": irr(a), "bcr": npv(r, B) / pc if pc else None, "payback": payback(a)}

def skenario(p):
    """Daftar (nama, hasil, layak) untuk dasar + semua skenario sensitivitas."""
    s = p.get("sensitivitas", {}); out = [("dasar", hitung(p))]
    for d in s.get("manfaat", []): out.append(("manfaat %+.0f%%" % (d * 100), hitung(p, fm=1 + d)))
    for d in s.get("biaya", []): out.append(("biaya %+.0f%%" % (d * 100), hitung(p, fb=1 + d)))
    for r in s.get("diskonto", []): out.append(("diskonto %.1f%%" % (r * 100), hitung(p, r=r)))
    return [(n, h, h["npv"] >= 0) for n, h in out]

def cek_label(p):
    wajib = ["label_investasi", "label_manfaat", "label_biaya_om", "label_diskonto"]
    return [k for k in wajib if not str(p.get(k, "")).strip()]

def uji():
    ok = True
    def cek(n, v, h, tol):
        nonlocal ok; l = v is not None and abs(v - h) <= tol; ok &= l
        print("LULUS" if l else "GAGAL", n, v, "harap", h)
    cek("IRR [-100,60,60] (analitik 13,0662%)", irr([-100, 60, 60]), 0.130662, 1e-5)
    cek("NPV 10% [-100,60,60]", npv(0.10, [-100, 60, 60]), 4.132231, 1e-5)
    b = [-1000] + [263.797481] * 5  # anuitas 10%, 5 th
    cek("NPV anuitas ~0", npv(0.10, b), 0.0, 1e-3)
    cek("IRR anuitas 10%", irr(b), 0.10, 1e-6)
    cek("Payback [-100,40,40,40]", payback([-100, 40, 40, 40]), 2.5, 1e-9)
    cek("BCR 121/1.1/100", hitung({"investasi": [100], "manfaat": [0, 121], "biaya_om": [0], "diskonto": .1})["bcr"], 1.1, 1e-9)
    t = irr([100, 10]) is None; ok &= t; print("LULUS" if t else "GAGAL", "IRR tanpa tanda -> None")
    # interpolasi linier [-100,60,60] DF 10% & 15%: NPV15 = -100+52.1739+45.3686 = -2.4575
    #  -> 0.10 + 0.05*4.1322/(4.1322+2.4575) = 0.131354 (lebih besar dari IRR eksak 0.130662)
    cek("IRR interpolasi 10-15% (analitik 13,1354%)", irr_interpolasi([-100, 60, 60], .10, .15), 0.131354, 1e-5)
    # end-to-end sensitivitas: investasi 100 (t0), manfaat 60/th 2 th, O&M 0, r 10%
    #  dasar NPV 4,1322 (layak); manfaat -10% -> -100+54/1.1+54/1.21 = -6,2810 (tidak layak)
    #  biaya +10% -> -110+60/1.1+60/1.21 = -5,8678 (tidak layak); diskonto 12% -> -100+53.5714+47.8316 = 1,4031 (layak)
    p = {"investasi": [100], "manfaat": [0, 60, 60], "biaya_om": [0], "diskonto": .10,
         "sensitivitas": {"manfaat": [-0.10], "biaya": [0.10], "diskonto": [0.12]}}
    sk = dict((n, (h, l)) for n, h, l in skenario(p))
    cek("sens dasar NPV", sk["dasar"][0]["npv"], 4.132231, 1e-5)
    cek("sens manfaat -10% NPV", sk["manfaat -10%"][0]["npv"], -6.280992, 1e-5)
    cek("sens biaya +10% NPV", sk["biaya +10%"][0]["npv"], -5.867769, 1e-5)
    cek("sens diskonto 12% NPV", sk["diskonto 12.0%"][0]["npv"], 1.403061, 1e-5)
    t = [sk[k][1] for k in ("dasar", "manfaat -10%", "biaya +10%", "diskonto 12.0%")] == [True, False, False, True]
    ok &= t; print("LULUS" if t else "GAGAL", "status layak per skenario [L,TL,TL,L]")
    t = cek_label(p) == ["label_investasi", "label_manfaat", "label_biaya_om", "label_diskonto"]
    ok &= t; print("LULUS" if t else "GAGAL", "peringatan label sumber kosong")
    print("SEMUA LULUS" if ok else "ADA GAGAL"); return ok

def main():
    if len(sys.argv) < 2 or sys.argv[1] == "--uji": sys.exit(0 if uji() else 1)
    p = json.load(open(sys.argv[1]))
    for k in cek_label(p): print("PERINGATAN: %s kosong - parameter tanpa label sumber tidak boleh dipakai di dokumen" % k)
    f = lambda h: "NPV=%.2f IRR=%s BCR=%s Payback=%s" % (h["npv"],
        "-" if h["irr"] is None else "%.2f%%" % (h["irr"] * 100),
        "-" if h["bcr"] is None else "%.3f" % h["bcr"],
        "-" if h["payback"] is None else "%.2f th" % h["payback"])
    print("Diskonto %.2f%% %s" % (p["diskonto"] * 100, p.get("label_diskonto", "")))
    for n, h, l in skenario(p): print("%-16s %s %s" % (n + ":", f(h), "LAYAK" if l else "TIDAK LAYAK"))

if __name__ == "__main__": main()
