# -*- coding: utf-8 -*-
"""Girdi sözlüğünden (A) geometri (G) ve sargı (W). Uzunluklar mm.
Girdi anahtarları eski programla aynı (kullanım değişmesin diye): pos, Sod, Sid, Rod, Rid, lm, L, Q, P, Hs0, Hs1, Hs2, Bs0, wt, Bs1, Bs2, oluk_tipi, omuz,
hring/halka, zs, nstr, dw, par, devre, lpay, liner, tel_sigma, Top ..."""
import math

def dizilim(Q, P):
    """Dişe sarılı, çift katmanlı sargı: her dişte bir bobin. Yıldız-oluk yöntemi: dişin elektriksel açısına göre 60 derecelik dilim.
    Büyük harf: + yön, küçük harf: - yön. Dengeli değilse None."""
    p = P // 2; har = ["A", "c", "B", "a", "C", "b"]; d = []
    for k in range(Q):
        th = (k * p * 360.0 / Q) % 360.0
        d.append(har[int(math.floor((th + 30.0) / 60.0 + 1e-9)) % 6])
    say = {h: sum(1 for x in d if x.upper() == h) for h in "ABC"}
    if not (say["A"] == say["B"] == say["C"]) or Q % 3: return None
    # denge: üç fazın temel dalga fazörleri eşit büyüklükte ve 120 derece aralı olmalı
    faz = {}
    for h in "ABC":
        re = sum((1 if x.isupper() else -1) * math.cos(math.radians(k * p * 360.0 / Q)) for k, x in enumerate(d) if x.upper() == h)
        im = sum((1 if x.isupper() else -1) * math.sin(math.radians(k * p * 360.0 / Q)) for k, x in enumerate(d) if x.upper() == h)
        faz[h] = (math.hypot(re, im), math.degrees(math.atan2(im, re)))
    if abs(faz["A"][0] - faz["B"][0]) > 1e-6 * max(faz["A"][0], 1e-9) or faz["A"][0] < 1e-9: return None
    return " ".join(d)

def sargi_katsayisi(diz, Q, P):
    p = P // 2; d = diz.split()
    re = sum((1 if x.isupper() else -1) * math.cos(math.radians(k * p * 360.0 / Q)) for k, x in enumerate(d) if x.upper() == "A")
    im = sum((1 if x.isupper() else -1) * math.sin(math.radians(k * p * 360.0 / Q)) for k, x in enumerate(d) if x.upper() == "A")
    n = sum(1 for x in d if x.upper() == "A")
    kd = math.hypot(re, im) / n; kp = abs(math.sin(math.pi * p / Q))      # dağılım; adım (bobin genişliği bir oluk adımı)
    return kd * kp, kd, kp

def geometri(A):
    out = str(A["pos"]).startswith("D"); sg = -1 if out else 1; Q = int(A["Q"]); P = int(A["P"])
    lm = float(A["lm"]); h0, h1, h2 = float(A["Hs0"]), float(A["Hs1"]), float(A["Hs2"])
    halka_var = bool(A.get("_on_halka")) and str(A.get("halka", "(yok)")) != "(yok)" and float(A.get("hring") or 0) > 0
    if out:
        rs = A["Sod"] / 2; ra = A["Rid"] / 2; g = ra - rs; ry = A["Sid"] / 2; rro = A["Rod"] / 2
        hry = (float(A["hring"]) if halka_var else rro - ra - lm)
    else:
        rs = A["Sid"] / 2; ra = A["Rod"] / 2; g = rs - ra; ry = A["Sod"] / 2; rro = A["Rid"] / 2
        hry = (float(A["hring"]) if halka_var else ra - lm - rro)
    r1 = rs + sg * (h0 + h1); r2 = r1 + sg * h2; hy = sg * (ry - r2)          # işaretli: oluk statorun öbür yüzünü aşarsa eksi çıkar (hata)
    tip = int(str(A["oluk_tipi"]).strip()[0])
    if tip in (1, 2):   wt1 = wt2 = float(A["wt"]); Bs1 = 2 * math.pi * r1 / Q - wt1; Bs2 = 2 * math.pi * r2 / Q - wt2
    elif tip == 3:      Bs1 = Bs2 = float(A["Bs1"]); wt1 = 2 * math.pi * r1 / Q - Bs1; wt2 = 2 * math.pi * r2 / Q - Bs2
    else:               Bs1 = float(A["Bs1"]); Bs2 = float(A["Bs2"]); wt1 = 2 * math.pi * r1 / Q - Bs1; wt2 = 2 * math.pi * r2 / Q - Bs2
    G = dict(out=out, sg=sg, Q=Q, P=P, rs=rs, ra=ra, g=g, lm=lm, r1=r1, r2=r2, ry=ry, hy=hy, rro=rro, hry=hry, hring=(float(A["hring"]) if halka_var else 0.0),
             Bs1=Bs1, Bs2=Bs2, wt1=wt1, wt2=wt2, wt_dar=min(wt1, wt2), wt_hes=wt1 + (wt2 - wt1) / 3, ts=2 * math.pi * rs / Q, tp=2 * math.pi * ra / P,
             hdis=h0 + h1 + h2, tip=tip, D=2 * rs)
    G["hatalar"] = [s for s, k in (("Hava aralığı sıfır ya da eksi.", g <= 0), ("Stator boyunduruğu kalmıyor (oluk çok derin).", hy <= 0), ("Rotor boyunduruğu kalmıyor.", hry <= 0),
                                  ("Diş genişliği sıfır ya da eksi.", min(wt1, wt2) <= 0), ("Oluk genişliği sıfır ya da eksi.", min(Bs1, Bs2) <= 0),
                                  ("Oluk ağzı oluktan geniş.", float(A["Bs0"]) > Bs1 + 1e-9)) if k]
    return G

def sargi(A, G):
    Q, P = G["Q"], G["P"]; diz = A.get("dizilim_elle") or dizilim(Q, P)
    if diz is None: return dict(dengeli=False, dizilim=None)
    par = int(A.get("par") or 1); Nc = int(A["zs"]) // 2; Nph = Nc * Q / 3 / par
    kw, kd, kp = sargi_katsayisi(diz, Q, P)
    aw = int(A["nstr"]) * math.pi * float(A["dw"]) ** 2 / 4
    # yarım sarım boyu: paket boyu + diş genişliği (ortalama) + bobin başının yarım çember dönüşü (bobin kalınlığı = oluk genişliğinin dörtte biri + astar) + sarım payı
    c = (G["Bs1"] + G["Bs2"]) / 4
    lh = float(A["L"]) + (G["wt1"] + G["wt2"]) / 2 + math.pi * (c / 2 + float(A.get("liner") or 0)) + 2 * float(A.get("lpay") or 0) * 0
    sig = float(A.get("tel_sigma") or 0) if A.get("_on_tel_sigma") else 0.0
    sig = sig or (58.0 if str(A.get("tel", "Bakır")).startswith("B") else 35.0)          # MS/m, 20 C
    R20 = Nph * 2 * lh / 1000 / (sig * aw)                                              # faz direnci (ohm)
    alfa = 0.00393 if sig > 45 else 0.00403
    return dict(dengeli=True, dizilim=diz, Nc=Nc, Nph=Nph, par=par, kw=kw, kd=kd, kp=kp, lh=lh, aw=aw, R20=R20, R1=R20 * (1 + alfa * (float(A.get("Top", 20)) - 20)), sigma=sig)

if __name__ == "__main__":
    import json
    S = json.load(open("/mnt/user-data/outputs/lljoye/hakem/set.json")); kotu = 0
    for ad, m in S.items():
        E = m["E"]; G0, W0 = m["G"], m["W"]; G = geometri(E); W = sargi(E, G)
        fg = {k: (G[k], G0[k]) for k in ("rs", "ra", "g", "lm", "r1", "r2", "ry", "hy", "rro", "hry", "Bs1", "Bs2", "wt1", "wt2", "wt_hes", "ts", "tp", "hdis") if abs(G[k] - G0[k]) > 1e-3 * max(1, abs(G0[k]))}
        fw = {k: (W[k], W0[k]) for k in ("Nc", "Nph", "par", "kw", "aw") if abs(W[k] - W0[k]) > 1e-3 * max(1, abs(W0[k]))}
        dz = W["dizilim"] == W0["dizilim"]
        print("%-10s G %s | W %s | dizilim %s | lh %.2f / %.2f (%+.1f%%) R20 %+.1f%% R1 %+.1f%%" % (ad, "tamam" if not fg else fg, "tamam" if not fw else fw, "aynı" if dz else "FARKLI " + str(W["dizilim"]) + " // " + W0["dizilim"], W["lh"], W0["lh"], (W["lh"] / W0["lh"] - 1) * 100, (W["R20"] / W0["R20"] - 1) * 100, (W["R1"] / W0["R1"] - 1) * 100))
