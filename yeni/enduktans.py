"""Faz endüktansı, doğrusal (demir doymamış), 2B (sargı başı hariç): diş başına geçirgenlik ağı. Ayar katsayısı yok.
Her sarılı diş bir MMK kaynağı. Yollar: hava aralığından rotora ve komşu dişe (agiz.py alan çözümü), omuz ve bobin bölgesinden komşu dişe."""
import math, json, os
from alan import MU0, dizilim_coz
from agiz import agiz_alan

def oluk_gecirgenlik(E, G, m):
    """dönüş: (Pg: diş -> rotor, Pk: diş -> komşu diş, oluk tarafı başına), birim: H (L dahil)"""
    L = E["L"] / 1000; gp = G["g"] + G["lm"] / m["mur"]; b0 = max(E["Bs0"], 1e-3)
    Ps, Pa = agiz_alan(round(G["ts"], 4), round(b0, 4), round(E["Hs0"], 4), round(gp, 4))
    egim = str(E.get("omuz", "")).startswith("E")
    lam = (Pa - Ps) / 2 + (E["Hs1"] / ((b0 + G["Bs1"]) / 2) if egim else E["Hs1"] / G["Bs1"])
    # bobin bölgesi: genişlik b1 (ağız tarafı) -> b2 (dip); MMK dipten itibaren sarım alanıyla artar
    N = 200; h = E["Hs2"]; b1, b2 = G["Bs1"], G["Bs2"]; At = (b1 + b2) / 2 * h; alan = 0.0
    for i in range(N):
        y = (i + 0.5) / N * h; b = b2 + (b1 - b2) * y / h; da = b * h / N
        lam += ((alan + da / 2) / At) ** 2 / b * h / N; alan += da
    return MU0 * L * 2 * Ps, MU0 * L * lam

def Lfaz(m):
    """L - M = lambda_a / I  (ia = +I, ib = -I, ic = 0)"""
    E, G, W = m["E"], m["G"], m["W"]; Q = int(E["Q"])
    Pg, Pk = oluk_gecirgenlik(E, G, m)
    diz = dizilim_coz(W["dizilim"]); ak = (1.0, -1.0, 0.0); Nc = W["Nc"]; par = W["par"]
    F = [(Nc * ak[c[0]] / par * c[1]) if c else 0.0 for c in diz]; Ur = sum(F) / Q; s = 0.0
    for j, c in enumerate(diz):
        if c and c[0] == 0: s += (Pg * (F[j] - Ur) + Pk * (2 * F[j] - F[j - 1] - F[(j + 1) % Q])) * Nc / par * c[1]
    return s

if __name__ == "__main__":
    S = json.load(open("/mnt/user-data/outputs/lljoye/hakem/set.json"))
    for ad, m in S.items():
        f = "/mnt/user-data/outputs/lljoye/hakem/sade/%s/ldogr.json" % ad
        if not os.path.exists(f): continue
        r = json.load(open(f))["LmM"]; e = m["femm"]["eski"]
        print("%-10s FEMM (mıknatıs kapalı) %.3e | yeni %.3e %+6.1f%% | eski program %+6.1f%%" % (ad, r, Lfaz(m), (Lfaz(m) / r - 1) * 100, ((e["L1"] + e["Lad"]) / r - 1) * 100))
