# -*- coding: utf-8 -*-
"""Mıknatısın dişe verdiği akı: karşılıklılık (reciprocity) ile, hava aralığı + mıknatıs + oluk ağzı bölgesinin küçük alan çözümünden.
Ayar katsayısı yok; Carter katsayısı, ağız yumuşatması, saçak, mıknatıslar arası kaçak ve eğrilik (log-kutupsal ızgara) kendiliğinden içinde.
İlke: demir ideal ve bütün demir yüzeyleri sıfır potansiyeldeyken, yüzey parçası k'ya giren akı =  L * integral( Br . grad(psi_k) ) dA
(psi_k: parça k birim potansiyelde, öbür bütün demir sıfırdayken Laplace çözümü). Parçalar: diş gövdesi yüzü (0), sağ kanat düğümleri (1..n), sol kanat (n+1..2n)."""
import math
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
from functools import lru_cache

@lru_cache(maxsize=32)
def agirlik(out, Rs, Rm, Rr, mur, Q, b0, h0, wt, nseg=8, N=16, enf=160000, h_ek=0.0, h1=0.0, b1=0.0, egimli=False):
    """dönüş: (theta [rad, hücre sütun düğümleri], w [2*nseg+1, n_theta]  (m): Akı_k = L * toplam_theta( Br(theta) * w_k(theta) ) * dtheta), bet, uc)
    Oluk boşluğu: ağız kanalı (derinlik h0, genişlik b0), omuz bölgesi (h1; düz omuzda hemen b1 genişliğinde, eğimlide b0 -> b1), sonra h_ek kadar b1 genişliğinde.
    b1 = 0 ise boşluk yalnız kanaldır (genişlik b0, derinlik h0 + h_ek)."""
    gam = math.pi / Q; ao = min(b0 / (2 * Rs), gam * 0.98); uc = gam - ao; bet = min(wt / (2 * Rs), uc)
    S = abs(math.log(Rr / Rs)); Sm = abs(math.log(Rm / Rs)); sg = -1.0 if out else 1.0          # oluk statorun içine doğru
    lg = lambda d_: abs(math.log((Rs + sg * d_) / Rs))
    if b1 <= 0: kat = [(h0 + h_ek, b0, b0)] if h0 + h_ek > 0 else []                               # (kalınlık mm, üst genişlik, alt genişlik), yüzeyden derine
    else: kat = [k_ for k_ in ((h0, b0, b0), (h1, (b0 if egimli else b1), b1), (h_ek, b1, b1)) if k_[0] > 1e-9]
    hc = lg(sum(k_[0] for k_ in kat)) if kat else 0.0
    # Izgara katmanlara oturur (oluk katmanları / hava aralığı / mıknatıs): her katmanın kalınlığı tam, satır sayısı tam sayı.
    dth = min(ao, S, 2.5 * Sm) / N
    while (6 * gam / dth) * ((S + hc) / dth) > enf: dth *= 1.15
    nx = int(round(6 * gam / dth)); nx += nx % 2; dth = 6 * gam / nx
    ngap = max(5, int(round(Sm / dth))); nmag = max(4, int(round((S - Sm) / dth))); ng = ngap + nmag
    dsl = []; yar = []; der = []; d_ust = 0.0                                                      # oluk satırları: yüzeyden derine
    for kal, bu, ba in kat:
        t_ = lg(d_ust + kal) - lg(d_ust); nk_ = max(1, int(round(t_ / dth)))
        for r_ in range(nk_):
            f_ = (r_ + 0.5) / nk_; dsl.append(t_ / nk_); yar.append((bu + (ba - bu) * f_) / (2 * Rs)); der.append(d_ust + kal * f_)
        d_ust += kal
    nh = len(dsl); dsl = dsl[::-1]; yar = yar[::-1]; der = der[::-1]                               # j = 0 en derin
    dsr = np.array(dsl + [Sm / ngap] * ngap + [(S - Sm) / nmag] * nmag)
    ny = nh + ng; th = -3 * gam + np.arange(nx + 1) * dth; thc = th[:-1] + dth / 2
    mrk = np.array([-3 * gam, -gam, gam, 3 * gam]); uz = np.min(np.abs(thc[:, None] - mrk[None, :]), axis=1)
    hucre = np.zeros((nx, ny)); hucre[:, nh:] = 1.0
    for j in range(nh): hucre[uz < min(yar[j], gam * 0.98), j] = 1.0
    jm = nh + ngap                                                                                 # mıknatıs katmanı: satır jm .. ny
    mu = hucre.copy(); mu[:, jm:] *= mur
    dug = lambda i, j: i * (ny + 1) + j; n = (nx + 1) * (ny + 1)
    A_ = []; B_ = []; W_ = []
    for j in range(ny + 1):          # yatay kenarlar (theta boyunca)
        ust = mu[:, j] * dsr[j] if j < ny else 0.0; alt = mu[:, j - 1] * dsr[j - 1] if j > 0 else 0.0; w = 0.5 * (ust + alt) / dth
        i = np.arange(nx); m = w > 0; A_.append(dug(i[m], j)); B_.append(dug(i[m] + 1, j)); W_.append(w[m])
    for i in range(nx + 1):          # düşey kenarlar (yarıçap boyunca)
        sag = mu[i, :] if i < nx else 0.0; sol = mu[i - 1, :] if i > 0 else 0.0; w = (dth / dsr) * 0.5 * (sag + sol)
        j = np.arange(ny); m = w > 0; A_.append(dug(i, j[m])); B_.append(dug(i, j[m] + 1)); W_.append(w[m])
    a = np.concatenate(A_); b = np.concatenate(B_); w = np.concatenate(W_)
    # demir düğümleri: rotor (ny) ve oluk boşluğunun / diş yüzünün sınırındaki düğümler
    parca = -np.ones(n, int)                 # -1 serbest, -2 sıfır potansiyel (rotor, komşu dişler), >=0 orta dişin parçası
    dkan = h0 + (h1 if b1 > 0 else 0.0)      # bu derinliğe kadar sınır = kanat (uç duvarı, alt yüzü); daha derini diş yanağı -> gövde
    def sahip(theta, derinlik):
        if abs(theta) >= gam: return -2
        t = min(abs(theta), uc)
        if t <= bet + 1e-12 or uc - bet < 1e-12 or derinlik > dkan + 1e-9: return 0
        k = 1 + min(nseg - 1, max(0, int((t - bet) / (uc - bet) * nseg)))
        return k + (nseg if theta < 0 else 0)
    dd = [0.0] * (nh + 1)                     # düğüm satırının yüzeyden derinliği (mm)
    for j in range(nh - 1, -1, -1): dd[j] = dd[j + 1] + (der[j] - dd[j + 1]) * 2
    for i in range(nx + 1):
        parca[dug(i, ny)] = -2
        il = max(i - 1, 0); ir = min(i, nx - 1)
        for j in range(nh + 1):
            ja = j if j < ny else ny - 1; jb = j - 1 if j > 0 else 0          # üstteki ve alttaki hücre satırı (dipte: aynı satır -> Neumann)
            if j == nh: c4 = (hucre[il, jb], hucre[ir, jb]) if nh > 0 else (0.0, 0.0)
            else: c4 = (hucre[il, ja], hucre[ir, ja], hucre[il, jb], hucre[ir, jb])
            if j == nh and nh == 0: parca[dug(i, j)] = sahip(th[i], 0.0); continue
            if min(c4) == 0:
                if j < nh and max(c4) == 0: continue                              # demirin içi: ağda yok
                parca[dug(i, j)] = sahip(th[i], dd[j])
    kul = np.unique(np.concatenate([a, b])); ser = kul[parca[kul] == -1]; idx = -np.ones(n, int); idx[ser] = np.arange(len(ser))
    ia, ib = idx[a], idx[b]; r = []; c = []; d = []
    for pi, qi in ((ia, ib), (ib, ia)):
        m = pi >= 0; r.append(pi[m]); c.append(pi[m]); d.append(w[m]); m2 = m & (qi >= 0); r.append(pi[m2]); c.append(qi[m2]); d.append(-w[m2])
    K = coo_matrix((np.concatenate(d), (np.concatenate(r), np.concatenate(c))), shape=(len(ser), len(ser))).tocsc(); lu = splu(K)
    rmid = Rs * np.exp(-sg * (Sm + (np.arange(nmag) + 0.5) * (S - Sm) / nmag))                                 # mıknatıs katmanı hücre ortası yarıçapları (m ya da mm: Rs ile aynı birim)
    ws = np.zeros((2 * nseg + 1, nx + 1)); G = np.zeros(2 * nseg + 1)
    for k in range(nseg + 1):                                                                      # sol kanat simetriden
        v = (parca == k).astype(float); rhs = np.zeros(len(ser))
        for p_, q_, pi in ((a, b, ia), (b, a, ib)):
            m3 = (pi >= 0) & (idx[q_] < 0); np.add.at(rhs, pi[m3], w[m3] * v[q_[m3]])
        v[ser] = lu.solve(rhs); P = v.reshape(nx + 1, ny + 1)
        ws[k] = -(np.diff(P[:, jm:], axis=1) * rmid[None, :]).sum(axis=1)                         # toplam r * dpsi (stator -> rotor yönünde psi azalır)
        G[k] = float(np.sum(w * (v[a] - v[b]) ** 2))                                              # parçanın toplam geçirgenliği / mu0 (her şey sıfırdayken)
        if k > 0: ws[k + nseg] = ws[k][::-1]; G[k + nseg] = G[k]
    return th, ws, bet, uc, G

def dalgalar(out, Rs, Rm, Rr, mur, Q, P, emb, Br, L, b0, h0, wt, adim=2.0, nseg=8, h_ek=0.0, h1=0.0, b1=0.0, egimli=False):
    """parça başına akı dalgası [Wb]: dizi (2*nseg+1, 360/adim). Açı: elektriksel; 0 = kutup ortası diş ekseninde. Uzunluklar mm, L metre."""
    th, ws, bet, uc, G = agirlik(bool(out), float(Rs), float(Rm), float(Rr), float(mur), int(Q), float(b0), float(h0), float(wt), nseg, h_ek=float(h_ek), h1=float(h1), b1=float(b1), egimli=bool(egimli))
    p = P // 2; n_ = int(round(360 / adim)); dth = th[1] - th[0]; out_ = np.zeros((ws.shape[0], n_))
    agr = np.ones(len(th)); agr[0] = agr[-1] = 0.5
    for kk in range(n_):
        x = (th - math.radians(kk * adim) / p) * p / math.pi + 0.5; fl = np.floor(x); fr = x - fl
        pol = np.where(np.abs(fr - 0.5) < emb / 2, np.where(fl % 2 == 0, 1.0, -1.0), 0.0)
        out_[:, kk] = (ws * (pol * agr)[None, :]).sum(axis=1) * dth * Br * L / 1000.0             # ws mm cinsinden -> metre
    return out_, G, bet, uc

def dalgalar_m(out, Rs, Rm, Rr, mur, Q, P, emb, Br, L, b0, h0, wt, adim=2.0, nseg=8, h_ek=0.0, h1=0.0, b1=0.0, egimli=False):
    """dalgalar gibi, ama mıknatıs başına ayrık: D[parça, mıknatıs, açı] (Wb, işaretli). Mıknatıs m'nin merkezi diş eksenine göre (açı/p + m*pi/p) mekanik rad.
    dönüş: (D, m_listesi)"""
    th, ws, bet, uc, G = agirlik(bool(out), float(Rs), float(Rm), float(Rr), float(mur), int(Q), float(b0), float(h0), float(wt), nseg, h_ek=float(h_ek), h1=float(h1), b1=float(b1), egimli=bool(egimli))
    p = P // 2; n_ = int(round(360 / adim)); dth = th[1] - th[0]
    agr = np.ones(len(th)); agr[0] = agr[-1] = 0.5
    Mh = int(math.ceil(3 * (math.pi / Q) * p / math.pi)) + 2; ml = list(range(-Mh, Mh + 1))
    D = np.zeros((ws.shape[0], len(ml), n_))
    for kk in range(n_):
        x = (th - math.radians(kk * adim) / p) * p / math.pi + 0.5; fl = np.floor(x); fr = x - fl
        ic = np.abs(fr - 0.5) < emb / 2
        for mi, m in enumerate(ml):
            sec = ic & (fl == m)
            if sec.any(): D[:, mi, kk] = (ws[:, sec] * agr[sec][None, :]).sum(axis=1) * dth * Br * L / 1000.0 * (1.0 if m % 2 == 0 else -1.0)
    return D, ml
