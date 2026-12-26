#!/usr/bin/env python3
"""Pemeriksa cepat geoteknik untuk skill ta-geoteknik.

Rumus = pengetahuan umum mekanika tanah [inferensi - verifikasi dengan SNI 8460 /
laporan geoteknik]. Bukan pengganti analisis kesetimbangan batas/numerik.
Tabel cek-1827 = Kepmen ESDM 1827 K/30/MEM/2018 Lampiran, Tabel 1 hal. 57 [aturan resmi].

Contoh:
  python3 hitung_geoteknik.py porositas --e 0.8
  python3 hitung_geoteknik.py porositas --rho-d 1.5 --gs 2.65
  python3 hitung_geoteknik.py lereng-tak-hingga --c 5 --phi 30 --gamma 18 --z 3 --beta 25 --u 0
  python3 hitung_geoteknik.py daya-dukung --c 10 --phi 28 --gamma 18 --df 1.5 --b 2 --sf 3
  python3 hitung_geoteknik.py geser --v 500 --h 150 --delta 25 --ca 0 --b 3
  python3 hitung_geoteknik.py guling --mtahan 900 --mguling 300
  python3 hitung_geoteknik.py cek-1827 --lereng keseluruhan --keparahan tinggi --fk-statis 1.35 --fk-dinamis 1.12 --pof 4
  python3 hitung_geoteknik.py --uji
"""
import argparse
import math
import sys

# Kepmen ESDM 1827 K/30/MEM/2018 Tabel 1 hal. 57: (FK statis min [rentang], FK dinamis min, PoF maks % [rentang])
TABEL_1827 = {
    ("tunggal", "rendah"): ((1.1, 1.1), None, (25, 50)),
    ("tunggal", "menengah"): ((1.1, 1.1), None, (25, 50)),
    ("tunggal", "tinggi"): ((1.1, 1.1), None, (25, 50)),
    ("inter-ramp", "rendah"): ((1.15, 1.2), 1.0, (25, 25)),
    ("inter-ramp", "menengah"): ((1.2, 1.3), 1.0, (20, 20)),
    ("inter-ramp", "tinggi"): ((1.2, 1.3), 1.1, (10, 10)),
    ("keseluruhan", "rendah"): ((1.2, 1.3), 1.0, (15, 20)),
    ("keseluruhan", "menengah"): ((1.3, 1.3), 1.05, (10, 10)),
    ("keseluruhan", "tinggi"): ((1.3, 1.5), 1.1, (5, 5)),
}
SUMBER_1827 = "[aturan resmi] Kepmen ESDM 1827 K/30/MEM/2018 Tabel 1 hal. 57"


def porositas(e=None, rho_d=None, gs=None, rho_w=1.0):
    if e is not None:
        return e / (1 + e)
    if rho_d is not None and gs is not None:
        return 1 - rho_d / (gs * rho_w)
    raise ValueError("isi --e atau --rho-d dan --gs")


def fk_lereng_tak_hingga(c, phi, gamma, z, beta, u=0.0):
    b = math.radians(beta)
    p = math.radians(phi)
    tahan = c + (gamma * z * math.cos(b) ** 2 - u) * math.tan(p)
    dorong = gamma * z * math.sin(b) * math.cos(b)
    return tahan / dorong


def faktor_daya_dukung(phi):
    """Nq (Reissner/Prandtl), Nc, Ngamma (Vesic) - pengetahuan umum."""
    p = math.radians(phi)
    nq = math.exp(math.pi * math.tan(p)) * math.tan(math.radians(45 + phi / 2)) ** 2
    nc = (nq - 1) / math.tan(p) if phi > 0 else 5.14
    ng = 2 * (nq + 1) * math.tan(p)
    return nc, nq, ng


def daya_dukung_lajur(c, phi, gamma, df, b, sf):
    nc, nq, ng = faktor_daya_dukung(phi)
    q = gamma * df
    qult = c * nc + q * nq + 0.5 * gamma * b * ng
    return qult, qult / sf, (nc, nq, ng)


def fk_geser(v, h, delta, ca=0.0, b=0.0):
    return (v * math.tan(math.radians(delta)) + ca * b) / h


def fk_guling(mtahan, mguling):
    return mtahan / mguling


def cek_1827(lereng, keparahan, fk_statis, fk_dinamis=None, pof=None):
    key = (lereng, keparahan)
    if key not in TABEL_1827:
        raise ValueError("lereng: tunggal|inter-ramp|keseluruhan; keparahan: rendah|menengah|tinggi")
    (smin, smax), dmin, (pmin, pmax) = TABEL_1827[key]
    hasil = []
    if fk_statis < smin:
        hasil.append(f"FK statis {fk_statis} < {smin}: TIDAK MEMENUHI")
    elif fk_statis < smax:
        hasil.append(f"FK statis {fk_statis} dalam rentang {smin}-{smax}: memenuhi batas bawah saja, jelaskan pilihan nilai")
    else:
        hasil.append(f"FK statis {fk_statis} >= {smax}: memenuhi")
    if dmin is None:
        hasil.append("FK dinamis: tidak dipersyaratkan untuk lereng tunggal")
    elif fk_dinamis is None:
        hasil.append(f"FK dinamis TIDAK DISAJIKAN (min {dmin}): minta ke pemrakarsa")
    else:
        hasil.append(f"FK dinamis {fk_dinamis} {'>=' if fk_dinamis >= dmin else '<'} {dmin}: "
                     f"{'memenuhi' if fk_dinamis >= dmin else 'TIDAK MEMENUHI'}")
    if pof is None:
        hasil.append(f"PoF TIDAK DISAJIKAN (maks {pmin}-{pmax}%): minta ke pemrakarsa")
    elif pof <= pmin:
        hasil.append(f"PoF {pof}% <= {pmin}%: memenuhi")
    elif pof <= pmax:
        hasil.append(f"PoF {pof}% dalam rentang {pmin}-{pmax}%: periksa justifikasi")
    else:
        hasil.append(f"PoF {pof}% > {pmax}%: TIDAK MEMENUHI")
    if lereng == "tunggal" or lereng == "timbunan":
        hasil.append("Ingat: lereng tunggal & timbunan pakai kuat geser residual (hal. 58, 91-92)")
    return hasil


def uji():
    ok = 0
    kasus = []
    kasus.append(abs(porositas(e=1.0) - 0.5) < 1e-9)
    kasus.append(abs(porositas(rho_d=1.325, gs=2.65) - 0.5) < 1e-9)
    # lereng kering tanpa kohesi: FK = tan(phi)/tan(beta)
    kasus.append(abs(fk_lereng_tak_hingga(0, 30, 18, 3, 30) - 1.0) < 1e-9)
    kasus.append(abs(fk_lereng_tak_hingga(0, 35, 18, 3, 20) - math.tan(math.radians(35)) / math.tan(math.radians(20))) < 1e-9)
    nc, nq, ng = faktor_daya_dukung(30)
    # nilai baku tabel Vesic phi=30: Nc 30,14 Nq 18,40 Ngamma 22,40
    kasus.append(abs(nc - 30.14) < 0.05 and abs(nq - 18.40) < 0.05 and abs(ng - 22.40) < 0.05)
    nc0, nq0, ng0 = faktor_daya_dukung(0)  # phi=0: Nc 5,14 Nq 1 Ngamma 0
    kasus.append(abs(nc0 - 5.14) < 1e-9 and abs(nq0 - 1.0) < 1e-9 and abs(ng0) < 1e-9)
    kasus.append(abs(fk_geser(100, 50, 45) - 2.0) < 1e-9)
    kasus.append(fk_guling(900, 300) == 3.0)
    r = cek_1827("keseluruhan", "tinggi", 1.35, 1.12, 4)
    kasus.append("memenuhi batas bawah" in r[0] and "memenuhi" in r[1] and "memenuhi" in r[2])
    r = cek_1827("inter-ramp", "menengah", 1.1)
    kasus.append("TIDAK MEMENUHI" in r[0] and "TIDAK DISAJIKAN" in r[1] and "TIDAK DISAJIKAN" in r[2])
    r = cek_1827("tunggal", "rendah", 1.2, pof=30)
    kasus.append("memenuhi" in r[0] and "tidak dipersyaratkan" in r[1] and "rentang" in r[2])
    for i, k in enumerate(kasus, 1):
        print(f"uji {i}: {'OK' if k else 'GAGAL'}")
        ok += bool(k)
    print(f"{ok}/{len(kasus)} lulus")
    return ok == len(kasus)


def main():
    if "--uji" in sys.argv:
        sys.exit(0 if uji() else 1)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("porositas"); a.add_argument("--e", type=float); a.add_argument("--rho-d", type=float); a.add_argument("--gs", type=float)
    a = sp.add_parser("lereng-tak-hingga")
    for k in ("c", "phi", "gamma", "z", "beta"):
        a.add_argument(f"--{k}", type=float, required=True)
    a.add_argument("--u", type=float, default=0.0)
    a = sp.add_parser("daya-dukung")
    for k in ("c", "phi", "gamma", "df", "b", "sf"):
        a.add_argument(f"--{k}", type=float, required=True)
    a = sp.add_parser("geser")
    for k in ("v", "h", "delta"):
        a.add_argument(f"--{k}", type=float, required=True)
    a.add_argument("--ca", type=float, default=0.0); a.add_argument("--b", type=float, default=0.0)
    a = sp.add_parser("guling"); a.add_argument("--mtahan", type=float, required=True); a.add_argument("--mguling", type=float, required=True)
    a = sp.add_parser("cek-1827")
    a.add_argument("--lereng", required=True); a.add_argument("--keparahan", required=True)
    a.add_argument("--fk-statis", type=float, required=True); a.add_argument("--fk-dinamis", type=float); a.add_argument("--pof", type=float)
    x = ap.parse_args()
    lab = "[inferensi - rumus umum; verifikasi SNI 8460/laporan geoteknik]"
    if x.cmd == "porositas":
        print(f"n = {porositas(x.e, x.rho_d, x.gs):.3f} {lab}")
    elif x.cmd == "lereng-tak-hingga":
        print(f"FK = {fk_lereng_tak_hingga(x.c, x.phi, x.gamma, x.z, x.beta, x.u):.3f} {lab}")
    elif x.cmd == "daya-dukung":
        qu, qa, (nc, nq, ng) = daya_dukung_lajur(x.c, x.phi, x.gamma, x.df, x.b, x.sf)
        print(f"Nc={nc:.2f} Nq={nq:.2f} Ng={ng:.2f}; q_ult={qu:.1f} kPa; q_izin={qa:.1f} kPa (SF={x.sf} isian pengguna) {lab}")
    elif x.cmd == "geser":
        print(f"FK geser = {fk_geser(x.v, x.h, x.delta, x.ca, x.b):.3f} {lab}")
    elif x.cmd == "guling":
        print(f"FK guling = {fk_guling(x.mtahan, x.mguling):.3f} {lab}")
    elif x.cmd == "cek-1827":
        for baris in cek_1827(x.lereng, x.keparahan, x.fk_statis, x.fk_dinamis, x.pof):
            print("- " + baris)
        print(SUMBER_1827)


if __name__ == "__main__":
    main()
