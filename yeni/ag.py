# -*- coding: utf-8 -*-
"""Diş ağı çözücüsü (numpy, bütün dişler ve açılar birlikte). Ayar katsayısı yok.
Her diş: gövde (doğrusal olmayan, bobin MMK'sı gövdede) + iki pabuç kanadı (ince, doyabilen, yayılı eleman).
Akı yolları: hava aralığı (gövde yüzü + kanatlar; kaynak = mıknatıs akısı dalgası), oluk ağzı / hava aralığı üzerinden komşu kanada (Pm, kanat ucundan),
omuz + bobin bölgesinden komşu dişe (Pb, diş ucu düğümünden)."""
import math
import numpy as np
MU0 = 4e-7 * math.pi

def _H(bh, B):
    Hs, Bs = bh; a = np.abs(B); eg = max((Bs[-1] - Bs[-2]) / (Hs[-1] - Hs[-2]), MU0)
    return np.sign(B) * (np.interp(a, Bs, Hs) + np.maximum(a - Bs[-1], 0.0) / eg)
def _B(bh, H):
    Hs, Bs = bh; a = np.abs(H); eg = max((Bs[-1] - Bs[-2]) / (Hs[-1] - Hs[-2]), MU0)
    return np.sign(H) * (np.interp(a, Hs, Bs) + np.maximum(a - Hs[-1], 0.0) * eg)

def ag_coz(d, th_el, Fd):
    """d: parametreler (devre.coz hazırlar). th_el: açı listesi (el. derece). Fd: diş başına bobin MMK'sı (A-sarım, uzunluk Q).
    dönüş: gövde akıları (nA, Q) [Wb]"""
    Q, p, adim = d["Q"], d["p"], d["adim"]; bh = d["bh"]; ht, ks, Ak = d["ht"], d["ks"], d["Ak"]; roy = d["roy"]
    th = np.asarray(th_el, float)[:, None]; j = np.arange(Q)[None, :]
    x = (th - p * 360.0 * j / Q) % 360.0; eks = np.arange(len(d["phiG"]) + 1) * adim
    dal = lambda v: np.interp(x, eks, np.append(v, v[0]))
    yG, yR, yL = dal(d["phiG"]), dal(d["phiS"]), dal(d["phiL"])
    if "phiS_n" in d: yRn = [dal(v) for v in d["phiS_n"]]; yLn = [dal(v) for v in d["phiL_n"]]
    else: yRn = [yR / 8] * 8; yLn = [yL / 8] * 8
    cG, cK, Pm, Pb = d["cG"], d["cK"], d["Pm"], d["Pb"]; kan = cK > 0
    F = np.asarray(Fd, float)[None, :] * np.ones_like(x)
    if "govde_tab" in d:
        Ug_, fg_ = d["govde_tab"]; egm = (fg_[-1] - fg_[-2]) / (Ug_[-1] - Ug_[-2])
        def govde(U): a = np.abs(U); return np.sign(U) * (np.interp(a, Ug_, fg_) + np.maximum(a - Ug_[-1], 0.0) * egm)
    else:
        def govde(U): h = U / ht; return (_B(bh, h) + MU0 * h * ks) * Ak
    cG = cG / (1 + roy); yG = yG / (1 + roy)               # boyunduruk / rotor kabı düşümü (ortak) kaynağa katılır
    Umax = float(d["Umax"]) + float(np.max(np.abs(F)))
    fbig = 3 * float(max(np.max(np.abs(yR)), np.max(np.abs(yL)), 1e-12)) + cK * Umax
    def ikiye(fn, lo, hi, n=44):   # fn artan; kökü bul (vektörel)
        lo = lo.copy(); hi = hi.copy()
        for _ in range(n):
            md = (lo + hi) / 2; s = fn(md) > 0; hi = np.where(s, md, hi); lo = np.where(s, lo, md)
        return (lo + hi) / 2
    if kan:
        # Kanat: kökten uca N parça. Her düğümde: hava aralığından giren akı, kanadın altındaki oluk havasından diş yanağına sızan akı
        # (çeyrek daire akı tüpleri: boy = pi x / 2), uçta oluk ağzından komşu kanada giden akı (m).
        N = 8; wk = d["wk"]; dx = wk / N; LK = d["L"] * d["kfe"]; cKn = cK / (1 + roy) / N
        tk = [d["t_kok"] + (d["t_uc"] - d["t_kok"]) * (i + 0.5) / N for i in range(N)]
        PL = []
        for i in range(N):
            xa = max((i + 0.5) * dx, d["t_kok"] / 2); xb = max(min((i + 1.5) * dx, wk), xa)
            PL.append(MU0 * d["L"] * (2 / math.pi) * math.log(xb / xa) if d.get("sizinti", True) else 0.0)
        # hava aralığı üzerinden komşu kanada geçen akı (Pf) kanadın ağza yakın kısmına yayılır: ağız kenarından gp kadar içeri
        nf = max(1, min(N, int(round(d["gp"] / dx))))
        # düğüm başına karşı kanada geçirgenlik: hava aralığı saçağı (ağza yakın nf düğüm) + eğimli omuzda iki kanadın alt yüzleri arası
        Pc = [(d["Pf"] / nf if i >= N - nf else 0.0) + d["Pom"][i] for i in range(N)]
        gabs = [0.0]
        def kanat(y, uu, m, Vp):   # Vp: karşı kanadın düğüm potansiyelleri (liste). dönüş: (dişe giren toplam akı, uç potansiyel farkı, düğüm potansiyelleri)
            yn = [v / (1 + roy) for v in y]
            def yuru(f1, kayit=False):
                # dirsek: kanat akısı gövdeye dönerken kanat kökü kalınlığında bir boğazdan geçer (dönüş boyu ~ kök kalınlığı)
                f = f1; U = (_H(bh, f1 / (d["t_kok"] * LK)) * d["t_kok"]) if d.get("dirsek", True) else 0.0; siz = 0.0; Ul = []
                for i in range(N):
                    U = U + _H(bh, f / (tk[i] * LK)) * dx; s_ = PL[i] * U; siz = siz + s_
                    f = f - (yn[i] - cKn * (uu + U)) + s_
                    if Pc[i] > 0: f = f + Pc[i] * (uu + U - Vp[i])
                    if kayit: Ul.append(uu + U); gabs[0] = gabs[0] + np.abs(yn[i] - cKn * (uu + U))
                return f, U, siz, Ul
            big = np.full_like(y[0], fbig + abs(mbig_))
            f1 = ikiye(lambda f: yuru(f)[0] - m, -big, big)
            gabs[0] = 0.0; f, U, siz, Ul = yuru(f1, True)
            return f1 + siz, U, Ul
    mbig_ = Pm * 4 * Umax + fbig
    u = np.zeros_like(x); PhiM = np.zeros_like(x); VfR = [np.zeros_like(x) for _ in range(8)]; VfL = [np.zeros_like(x) for _ in range(8)]
    sol = lambda a: np.roll(a, 1, axis=1); sag = lambda a: np.roll(a, -1, axis=1)     # sol(a)[j] = a[j-1], sag(a)[j] = a[j+1]
    olcek = float(np.max(np.abs(yG)) / max(cG, 1e-30)) + float(np.max(np.abs(F))) + 1e-9
    WR = WL = np.zeros_like(x); cWR = cWL = 0.0; PmR = PmL = 0.0
    for tur in range(400):
        if kan:
            mR = -PhiM; mL = sol(PhiM); du = 1e-3 * olcek; dm = 1e-3 * mbig_
            VpR = [sag(v) for v in VfL]; VpL = [sol(v) for v in VfR]                                # karşı kanadın (komşu dişin) ağza yakın potansiyeli
            WR, UR, UfR = kanat(yRn, u, mR, VpR); gaR = gabs[0]; WL, UL, UfL = kanat(yLn, u, mL, VpL); gaL = gabs[0]
            cWR = -(kanat(yRn, u + du, mR, VpR)[0] - WR) / du; cWL = -(kanat(yLn, u + du, mL, VpL)[0] - WL) / du
            VfR = [a + 0.6 * (b - a) for a, b in zip(VfR, UfR)]; VfL = [a + 0.6 * (b - a) for a, b in zip(VfL, UfL)]
            if Pm > 0:
                eR = (kanat(yRn, u, mR + dm, VpR)[1] - UR) / dm; eL = (kanat(yLn, u, mL + dm, VpL)[1] - UL) / dm
                Pme = Pm / (1 + Pm * (eR + sag(eL)))                      # oluk s (diş s ile s+1 arası): artımsal ağız geçirgenliği
                PhiM = PhiM + 0.7 * (Pm * ((u + UR) - sag(u + UL)) - PhiM) / (1 + Pm * (eR + sag(eL)))
                PmR = Pme; PmL = sol(Pme)
        un = sol(u) + sag(u); u0 = u
        def g(v):
            return govde(v + F) - (yG - cG * v + WR + WL - (cWR + cWL + PmR + PmL) * (v - u0)) + Pb * (2 * v - un)
        big = np.full_like(x, Umax); yeni = ikiye(g, -big, big)
        fark = float(np.max(np.abs(yeni - u))); u = u + 0.6 * (yeni - u)
        if fark < 1e-4 * float(np.max(np.abs(u))) + 1e-9 * olcek and tur > 8: break
    gir = np.abs(yG - cG * u); ide = np.abs(yG)
    if kan:
        gir = gir + gaR + gaL; ide = ide + sum(np.abs(v) for v in yRn) / (1 + roy) + sum(np.abs(v) for v in yLn) / (1 + roy)
    return govde(u + F), dict(tur=tur, u=u, PhiM=PhiM, kap=float(np.sum(gir) / max(np.sum(ide), 1e-30)), VR=(UfR if kan else None), VL=(UfL if kan else None))
