"""Oluk ağzı bölgesinin küçük alan çözümü (Laplace, sonlu fark). Ayar katsayısı yok.
Bölge (yarım oluk adımı): x = 0 oluk ekseni ... ts/2 diş ekseni;  y = -h0 (ağız kanalının dibi) ... 0 (diş yüzü) ... gp (rotor demiri).
gp = g + lm/mur (mıknatıs hava gibi). Diş potansiyeli 1, rotor 0.
  simetrik  (komşu diş de +1): x = 0 akı geçmez      -> Ps: dişin yarım yüzünden rotora geçirgenlik / mu0   (Carter'ın tam karşılığı)
  antisimetrik (komşu diş -1): x = 0 potansiyel 0     -> Pa: rotora + komşu dişe (hava aralığından ve ağız kanalından)
Dönüş: (Ps, Pa) birim boy için, mu0'a bölünmüş (boyutsuz)."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from functools import lru_cache

@lru_cache(maxsize=64)
def agiz_alan(ts, b0, h0, gp, N=12, enf=60000):
    h = min(b0 / 2, gp) / N
    while (ts / 2 / h) * ((gp + h0) / h) > enf: h *= 1.25
    nx = max(2, int(round(ts / 2 / h))); nb = min(nx - 1, max(1, int(round(b0 / 2 / h)))); ng = max(2, int(round(gp / h))); nh = int(round(h0 / h))
    hx = (ts / 2) / nx; hy = gp / ng                       # hücre boyutları (kanalda da hy)
    ny = ng + nh
    hucre = np.zeros((nx, ny), int); hucre[:, nh:] = 1; hucre[:nb, :nh] = 1      # j: 0..nh-1 kanal, nh.. hava aralığı
    dug = lambda i, j: i * (ny + 1) + j
    n = (nx + 1) * (ny + 1)
    kenar = []                                              # (düğüm1, düğüm2, ağırlık)
    for i in range(nx + 1):
        for j in range(ny + 1):
            if i < nx:      # yatay kenar (i,j)-(i+1,j): üstündeki hücre (i,j), altındaki (i,j-1)
                w = (hy / hx) * 0.5 * ((hucre[i, j] if j < ny else 0) + (hucre[i, j - 1] if j > 0 else 0))
                if w > 0: kenar.append((dug(i, j), dug(i + 1, j), w))
            if j < ny:      # düşey kenar (i,j)-(i,j+1): sağındaki hücre (i,j), solundaki (i-1,j)
                w = (hx / hy) * 0.5 * ((hucre[i, j] if i < nx else 0) + (hucre[i - 1, j] if i > 0 else 0))
                if w > 0: kenar.append((dug(i, j), dug(i, j + 1), w))
    K = np.array(kenar); a = K[:, 0].astype(int); b = K[:, 1].astype(int); w = K[:, 2]
    def coz(anti):
        sabit = {}
        for i in range(nx + 1):
            sabit[dug(i, ny)] = 0.0                                        # rotor
            if i >= nb: sabit[dug(i, nh)] = 1.0                           # diş yüzü
        for j in range(nh + 1): sabit[dug(nb, j)] = 1.0                    # kanal duvarı (diş ucu yanı)
        if anti:
            for j in range(ny): sabit.setdefault(dug(0, j), 0.0)           # oluk ekseni
        kul = np.unique(np.concatenate([a, b]))
        ser = np.array([d for d in kul if d not in sabit]); idx = -np.ones(n, int); idx[ser] = np.arange(len(ser))
        v = np.zeros(n); 
        for d, val in sabit.items(): v[d] = val
        ia, ib = idx[a], idx[b]
        r = []; c = []; d = []; rhs = np.zeros(len(ser))
        for p_, q_, pi, qi in ((a, b, ia, ib), (b, a, ib, ia)):
            m = pi >= 0
            r.append(pi[m]); c.append(pi[m]); d.append(w[m])
            m2 = m & (qi >= 0); r.append(pi[m2]); c.append(qi[m2]); d.append(-w[m2])
            m3 = m & (qi < 0); np.add.at(rhs, pi[m3], w[m3] * v[q_[m3]])
        A = coo_matrix((np.concatenate(d), (np.concatenate(r), np.concatenate(c))), shape=(len(ser), len(ser))).tocsr()
        v[ser] = spsolve(A, rhs)
        return float(np.sum(w * (v[a] - v[b]) ** 2))                      # enerji = geçirgenlik (potansiyel farkı 1)
    return coz(False), coz(True)

if __name__ == "__main__":
    from alan import carter
    for ts, b0, h0, gp in ((13.09, 3.0, 1.0, 3.86), (5.76, 1.5, 0.4, 1.49), (31.4, 3.0, 4.0, 6.0), (10.0, 0.001 + 2.2, 0.001, 1.6)):
        Ps, Pa = agiz_alan(ts, b0, h0, gp)
        print("ts %.2f b0 %.2f h0 %.2f gp %.2f | Ps %.4f  (Carter: %.4f)  Pa %.4f  -> komşuya (Pa-Ps)/2 = %.4f  (h0/b0 = %.3f)" % (ts, b0, h0, gp, Ps, ts / 2 / gp / carter(ts, b0, gp), Pa, (Pa - Ps) / 2, h0 / b0))
