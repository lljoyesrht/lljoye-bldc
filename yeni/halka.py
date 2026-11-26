# -*- coding: utf-8 -*-
"""Rotor boyunduruğu (kap) halka ağı. Ayar katsayısı yok.
Düğümler: mıknatıs merkezlerinin arkasındaki kap noktaları (potansiyel V_i). Komşu düğümler arasında doğrusal olmayan kap kesiti:
düz bölge (mıknatıslar arası, en az kap kalınlığı kadar; dış rotorda dışarıdan hava yolu paralel) + iki rampa (akı yoğunluğu mıknatıs boyunca doğrusal artar).
Her mıknatısın ideal demirde statora verdiği akı (kaynak.py, dişle hizasına göre değişir) biliniyor; kap potansiyeli bu akıyı (1 - dF/Fm) oranında azaltır (akı kapta S'den N'ye akar: N düğümü daha düşük potansiyelde).
Stator potansiyeli U: statora giren net akı sıfır."""
import math
import numpy as np
MU0 = 4e-7 * math.pi

def kesit_tablosu(bh, hry, wf, tau, kh, alan):
    """kap kesiti: akı (Wb) <-> N-S düğümleri arası MMK düşümü (A). alan = hry * Lr * kfr (m2). Uzunluklar metre."""
    Hs, Bs = np.array(bh[0], float), np.array(bh[1], float); eg = max((Bs[-1] - Bs[-2]) / (Hs[-1] - Hs[-2]), MU0)
    Hg = np.concatenate([[0.0], np.logspace(0, 7, 500)]); Bfe = np.interp(Hg, Hs, Bs) + np.maximum(Hg - Hs[-1], 0) * eg
    Bg = np.linspace(0, 4.5, 900)
    Hduz = np.interp(Bg, Bfe + MU0 * Hg * kh, Hg)                      # düz bölge: demir + dış hava paralel
    Hfe = lambda B: np.interp(B, Bfe, Hg)
    Bduz_fe = Bg - MU0 * Hduz * kh                                      # düz bölgede demirin taşıdığı (dış hava yolu payı düşülmüş)
    ramp = sum(Hfe(Bduz_fe * (i + 0.5) / 16) for i in range(16)) / 16   # rampada ortalama H (rampa demir akı yoğunluğu 0 -> düz bölge değeri)
    F = Hduz * wf + ramp * max(tau - wf, 0.0)
    return Bg * alan, F

def halka_coz(P, phi0, lam, Fm, tab, tur_max=300):
    """phi0: mıknatıs başına ideal akı (işaretli, uzunluk P). lam: kap akısı / statora giden akı (mıknatıslar arası kaçak dahil). dönüş: (V - U) (uzunluk P)"""
    yg, Fg = tab; s = np.where(np.arange(P) % 2 == 0, 1.0, -1.0); ab = np.abs(phi0)
    egF = (Fg[-1] - Fg[-2]) / (yg[-1] - yg[-2])
    def akis(dV):       # kesit akısı (potansiyel farkından)
        a = np.abs(dV); return np.sign(dV) * (np.interp(a, Fg, yg) + np.maximum(a - Fg[-1], 0) / egF)
    V = np.zeros(P); U = 0.0
    for tur in range(tur_max):
        V0 = V.copy()
        for renk in (0, 1):
            ix = np.arange(renk, P, 2); so = V[(ix - 1) % P]; sa = V[(ix + 1) % P]
            lo = np.minimum(so, sa) - 2 * Fm; hi = np.maximum(so, sa) + 2 * Fm
            for _ in range(50):
                md = (lo + hi) / 2
                # düğüm dengesi: soldan gelen - sağa giden - mıknatısa giden = 0 ; md arttıkça azalan -> işaret
                r = akis(so - md) - akis(md - sa) - lam * phi0[ix] * (1 + s[ix] * (md - U) / Fm)
                buyuk = r < 0; hi = np.where(buyuk, md, hi); lo = np.where(buyuk, lo, md)
            V[ix] = V[ix] + 0.8 * ((lo + hi) / 2 - V[ix])
        U = (np.sum(ab * V) + Fm * np.sum(phi0)) / max(np.sum(ab), 1e-30)
        if np.max(np.abs(V - V0)) < 1e-4 * (np.max(np.abs(V - U)) + 1e-9) and tur > 3: break
    return V - U


def halka_coz_toplu(P, PH, lam, Fm, tab, tur_max=300):
    """halka_coz'un bütün rotor açıları için birlikte (vektörel) hali. PH: (nA, P). dönüş: (nA, P)"""
    yg, Fg = tab; PH = np.asarray(PH, float); nA = PH.shape[0]; s = np.where(np.arange(P) % 2 == 0, 1.0, -1.0)[None, :]; ab = np.abs(PH)
    egF = (Fg[-1] - Fg[-2]) / (yg[-1] - yg[-2])
    def akis(dV):
        a = np.abs(dV); return np.sign(dV) * (np.interp(a, Fg, yg) + np.maximum(a - Fg[-1], 0) / egF)
    V = np.zeros((nA, P)); U = np.zeros((nA, 1)); top_ab = np.maximum(ab.sum(axis=1, keepdims=True), 1e-30); top_ph = PH.sum(axis=1, keepdims=True)
    for tur in range(tur_max):
        V0 = V.copy()
        for renk in (0, 1):
            ix = np.arange(renk, P, 2); so = V[:, (ix - 1) % P]; sa = V[:, (ix + 1) % P]
            lo = np.minimum(so, sa) - 2 * Fm; hi = np.maximum(so, sa) + 2 * Fm
            for _ in range(50):
                md = (lo + hi) / 2
                r = akis(so - md) - akis(md - sa) - lam * PH[:, ix] * (1 + s[:, ix] * (md - U) / Fm)
                buyuk = r < 0; hi = np.where(buyuk, md, hi); lo = np.where(buyuk, lo, md)
            V[:, ix] = V[:, ix] + 0.8 * ((lo + hi) / 2 - V[:, ix])
        U = ((ab * V).sum(axis=1, keepdims=True) + Fm * top_ph) / top_ab
        if np.max(np.abs(V - V0)) < 1e-4 * (np.max(np.abs(V - U)) + 1e-9) and tur > 3: break
    return V - U
