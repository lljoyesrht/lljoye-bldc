import json, math, csv, os, sys, numpy as np
from kaynak import dalgalar
from alan import geometri, dizilim_coz
S = json.load(open("/mnt/user-data/outputs/lljoye/hakem/set.json"))
def temel(th, y):
    a = sum(v * math.cos(math.radians(t)) for t, v in zip(th, y)); b = sum(v * math.sin(math.radians(t)) for t, v in zip(th, y)); return math.hypot(a, b) * 2 / len(y)
for ad, m in S.items():
    f = "/mnt/user-data/outputs/lljoye/hakem/sade/%s/ideal.csv" % ad
    if not os.path.exists(f): continue
    E, G, W = m["E"], m["G"], m["W"]; out, Rs, Rm, Rr = geometri(E, G); Q = int(E["Q"]); P = int(E["P"]); p = P // 2
    R = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(f))]
    th = [r["aci_mek"] * p for r in R]; la = [r["la"] for r in R]
    th2 = th[:-1] + [t + 180 for t in th[:-1]]; la2 = la[:-1] + [-v for v in la[:-1]]          # yarım dalga antisimetri ile tam periyot
    pf = temel(th2, la2)
    egimli = str(E.get("omuz", "")).startswith("E")
    w_kok = G["wt1"] if egimli else max(0.2 * G["wt1"], 2 * math.pi * (Rs + (-1 if out else 1) * E["Hs0"]) / Q - G["Bs1"]); w_kok = min(w_kok, G["ts"] - E["Bs0"])
    h_ek = min(E["Hs2"], G["Bs1"]); ok = dict(h1=E["Hs1"], b1=G["Bs1"], egimli=egimli)
    if len(sys.argv) > 1 and ad not in sys.argv[1:]: continue
    dl, _, _, _ = dalgalar(out, Rs, Rm, Rr, m["mur"], Q, P, E["emb"], m["Br"], E["L"] / 1000, max(E["Bs0"], 1e-3), E["Hs0"], w_kok, h_ek=h_ek, **ok)
    dal = dl.sum(axis=0); n_ = len(dal); lam = np.zeros(n_)
    for j, c in enumerate(dizilim_coz(W["dizilim"])):
        if c and c[0] == 0:
            x = (np.arange(n_) - (p * 360.0 * j / Q) / 2.0) % n_; i0 = x.astype(int); fr = x - i0
            lam += (dal[i0] * (1 - fr) + dal[(i0 + 1) % n_] * fr) * W["Nc"] / W["par"] * c[1]
    pb = temel([k * 2.0 for k in range(n_)], list(lam))
    print("%-10s ideal demir psi1: FEMM %.5e  kaynak.py %.5e  fark %+.2f%%   (FEMM gerçek/ideal %.3f)" % (ad, pf, pb, (pb / pf - 1) * 100, m["femm"]["psi1"] / pf))
