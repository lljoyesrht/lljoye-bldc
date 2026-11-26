# -*- coding: utf-8 -*-
"""Sade tarama sonuçlarını işler: K_E (60 derece pencere), temel dalga akısı, moment sabiti, L - M endüktansı."""
import sys, os, json, math, csv
def oku(y):
    r = list(csv.DictReader(open(y))); return [{k: float(v) for k, v in x.items()} for x in r]
def fourier(th_el, y, N=15):
    """y: 0..180 el. derece (uçlar dahil), yarım dalga antisimetrik. Tek harmonik katsayıları (a_n cos + b_n sin)"""
    n = len(y) - 1; a = {}; b = {}
    for h in range(1, N + 1, 2):
        sa = sb = 0.0
        for k in range(n):       # yamuk yerine eşit aralık toplamı (periyodik antisimetrik uzantı)
            t = math.radians(th_el[k]) * h
            sa += y[k] * math.cos(t); sb += y[k] * math.sin(t)
        a[h] = 2 * sa / n; b[h] = 2 * sb / n
    return a, b
def deger(a, b, th_el_deg):
    t = math.radians(th_el_deg); return sum(a[h] * math.cos(h * t) + b[h] * math.sin(h * t) for h in a)
def isle(kl):
    B = json.load(open(kl + "/bilgi.json")); P = B["P"]; p = P / 2
    Y = oku(kl + "/yuksuz.csv"); th = [r["aci_mek"] * p for r in Y]
    out = dict(B)
    la = [r["la"] for r in Y]; lb = [r["lb"] for r in Y]
    aA, bA = fourier(th, la); aB, bB = fourier(th, lb)
    psi1 = math.hypot(aA[1], bA[1]); out["psi1"] = psi1; out["psi3_oran"] = math.hypot(aA[3], bA[3]) / psi1
    out["E1_faz"] = p * psi1                      # faz EMK temel dalga tepe / omega_m (V.s/rad)
    # 60 el. derecelik iletim penceresinde ortalama EMK'nın en büyüğü: yıldızda hat (a-b), üçgende sargı
    if B["ucgen"]:                                # üçgende 3'ün katı harmonikler uçlara çıkmaz
        aU = {k: (0 if k % 3 == 0 else v) for k, v in aA.items()}; bU = {k: (0 if k % 3 == 0 else v) for k, v in bA.items()}
        f = lambda t: deger(aU, bU, t)
    else: f = lambda t: deger(aA, bA, t) - deger(aB, bB, t)
    w = math.radians(60) / p
    out["KE"] = max(abs(f(t + 30) - f(t - 30)) for t in [k * 0.5 for k in range(720)]) / w
    out["cogging_tt"] = max(r["T"] for r in Y) - min(r["T"] for r in Y)
    if os.path.exists(kl + "/yuklu.csv"):
        Z = oku(kl + "/yuklu.csv"); I = B["I"]; T = [r["T"] for r in Z]; n = len(Z) - 1
        thz = [r["aci_mek"] * p for r in Z]
        a, b = {}, {}
        # moment yarım dalga antisimetrik: tek harmonikler
        a, b = fourier(thz, T, N=9)
        g = lambda t: deger(a, b, t)
        ort = lambda t0: sum(g(t0 - 30 + 60 * k / 24) for k in range(25)) / 25
        out["T60"] = max(abs(ort(k * 1.0)) for k in range(360)); out["KT"] = out["T60"] / I
        out["Tmax"] = max(abs(x) for x in T)
        # L - M: aynı açılarda yüklü - yüksüz akı / I  (ia = +I, ib = -I)
        adim = max(1, (len(Y) - 1) // n); d = [(Z[k]["la"] - Y[k * adim]["la"]) / I for k in range(n + 1)]
        out["LmM"] = sum(d) / len(d); out["LmM_min"] = min(d); out["LmM_max"] = max(d)
    return out
if __name__ == "__main__":
    for kl in sys.argv[1:]:
        o = isle(kl); e = o["eski"]
        print(os.path.basename(kl.rstrip("/")), json.dumps({k: (round(v, 6) if isinstance(v, float) else v) for k, v in o.items() if k != "eski"}))
        print("   eski program: KE %.5f | FEMM KE %.5f | fark %+.1f%%" % (e["KE"], o["KE"], (e["KE"] / o["KE"] - 1) * 100))
        json.dump(o, open(kl + "/ozet.json", "w"), indent=1)
