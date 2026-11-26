# -*- coding: utf-8 -*-
"""Yüzey mıknatıslı motorun hava aralığı alanı: oluksuz analitik çözüm (Zhu, Howe, Bolte, Ackermann, IEEE Trans. Magn. 29(1), 1993, Bölüm I;
aynı çözüm Hanselman, Brushless PM Motor Design, Ek B'de). Radyal mıknatıslanma. Mıknatıslar arası kaçak akı çözümün içindedir."""
import math
MU0 = 4e-7 * math.pi

def harmonikler(out, Rs, Rm, Rr, Br, mur, P, alfa, N=199):
    """stator yüzeyinde (r = Rs) radyal akı yoğunluğunun harmonik tepe değerleri {n: B_n} (n = 1, 3, 5...; elektriksel sıra)
    out=False: iç rotor (Rr < Rm < Rs). out=True: dış rotor (Rs < Rm < Rr). Yarıçaplar aynı birimde."""
    p = P // 2; B = {}
    for n in range(1, N + 1, 2):
        q = n * p
        Mn = 2 * (Br / MU0) * alfa * (math.sin(n * math.pi * alfa / 2) / (n * math.pi * alfa / 2))
        if q == 1: q = 1.000001                  # 2 kutuplu özel durum: genel bağıntının q -> 1 limiti (sayısal)
        if not out:
            a = Rr / Rm; s_ = Rm / Rs; t = Rr / Rs
            pay = (q - 1) + 2 * a ** (q + 1) - (q + 1) * a ** (2 * q)
            payda = (mur + 1) / mur * (1 - t ** (2 * q)) - (mur - 1) / mur * (s_ ** (2 * q) - a ** (2 * q))
            B[n] = MU0 * Mn / mur * q / (q * q - 1) * pay / payda * 2 * s_ ** (q + 1)          # r = Rs
        else:
            a = Rm / Rr; s_ = Rs / Rm; t = Rs / Rr
            pay = (q - 1) * a ** (2 * q) + 2 * a ** (q - 1) - (q + 1)
            payda = (mur + 1) / mur * (1 - t ** (2 * q)) - (mur - 1) / mur * (s_ ** (2 * q) - a ** (2 * q))
            B[n] = -MU0 * Mn / mur * q / (q * q - 1) * pay / payda * 2 * s_ ** (q - 1)         # r = Rs
    return B

def carter(ts, b0, ge):
    """Carter katsayısı; ge = g + lm/mur (mıknatıs da hava gibi davranır)"""
    if b0 <= 0: return 1.0
    gam = (b0 / ge) ** 2 / (5 + b0 / ge)
    return ts / (ts - gam * ge)

def oluk_beta(b0, ge):
    """Zhu & Howe 1993 Bölüm III: oluk ağzı ortasında stator yüzeyindeki bağıl geçirgenlik çukuru (beta). ge = g + lm/mur"""
    if b0 <= 0: return 0.0
    a2 = 1 + (2 * ge / b0) ** 2; hedef = math.pi * ge / b0
    lo, hi = 0.0, 1e6
    for _ in range(200):
        v = (lo + hi) / 2; k = math.sqrt(a2 + v * v)
        f = 0.5 * math.log((k + v) / (k - v)) + (2 * ge / b0) * math.atan((2 * ge / b0) * v / k)
        if f > hedef: hi = v
        else: lo = v
    v = (lo + hi) / 2
    return 0.5 * (1 - 1 / math.sqrt(1 + (b0 / (2 * ge)) ** 2 * (1 + v * v)))

def dis_penceresi(q, Q, Rs, b0, ge, N=400):
    """bir dişin (oluk adımı genişliğinde) topladığı akı için harmonik ağırlığı: integral lambda(phi) cos(q phi) dphi.
    lambda: oluk ağızlarında çukurlaşan bağıl geçirgenlik (Zhu 1993-III). Oluk ağızları pencerenin iki kenarında."""
    beta = oluk_beta(b0, ge); th0 = b0 / Rs; yar = math.pi / Q; top = 0.0
    for k in range(N):
        phi = -yar + (k + 0.5) * 2 * yar / N
        d = yar - abs(phi)                        # en yakın oluk ağzı merkezine açısal uzaklık
        lam = 1 - beta - beta * math.cos(math.pi * d / (0.8 * th0)) if d <= 0.8 * th0 else 1.0
        top += lam * math.cos(q * phi)
    return top * 2 * yar / N

def dizilim_coz(diz):
    """'A a b B ...' -> [(faz 0/1/2, yön +1/-1) ya da None] diş başına"""
    out = []
    for t in diz.split():
        if t.upper() in "ABC" and len(t) == 1: out.append(("ABC".index(t.upper()), 1 if t.isupper() else -1))
        else: out.append(None)
    return out

def aki_baglantisi(Bn, Q, P, Rs, L, Nc, par, diz, kc=1.0, ksat=1.0, adim=1.0):
    """faz akı bağlantıları lambda_a,b,c(theta_el) (Wb-sarım), theta_el 0..360 adim derece. Rs, L metre."""
    p = P // 2; coils = dizilim_coz(diz); n_ = int(round(360 / adim))
    lam = [[0.0] * n_ for _ in range(3)]
    for j, c in enumerate(coils):
        if c is None: continue
        f, yon = c; thc = 2 * math.pi * j / Q
        for n, B in Bn.items():
            if n > 60: continue
            q = n * p
            amp = L * Rs * B * (2.0 / q) * math.sin(q * math.pi / Q) * Nc / par * yon / kc * ksat
            for k in range(n_):
                lam[f][k] += amp * math.cos(q * thc - n * math.radians(k * adim))
    return lam

def KE_pencere(lam, P, ucgen, adim=1.0):
    """60 el. derecelik iletim penceresinde ortalama EMK'nın en büyüğü / omega_m. Yıldız: hat (a-b); üçgen: sargı (3'ün katı harmonikler hariç)."""
    p = P // 2; n_ = len(lam[0]); k30 = int(round(30 / adim))
    # üçgende 3'ün katı harmonikler sargının içinde dolaşır, uçlara çıkmaz: sıfır bileşen ayıklanır
    f = [a - (a + b + c) / 3 for a, b, c in zip(*lam)] if ucgen else [a - b for a, b in zip(lam[0], lam[1])]
    w = math.radians(60) / p
    return max(abs(f[(k + k30) % n_] - f[(k - k30) % n_]) for k in range(n_)) / w

def geometri(E, G):
    """eski sözlüklerden yarıçaplar (mm): dönüş out, Rs, Rm, Rr"""
    out = bool(G["out"])
    Rs = G["rs"]; Rm = G["ra"]; Rr = Rm + G["lm"] if out else Rm - G["lm"]
    return out, Rs, Rm, Rr

if __name__ == "__main__":
    import json
    # sınır sınaması: çok büyük yarıçap, tam kaplama -> B = Br lm / (lm + mur g)
    for out in (False, True):
        R = 5000.0; g, lm = 1.0, 3.0; P = 400
        Rs, Rm, Rr = (R, R - g, R - g - lm) if not out else (R, R + g, R + g + lm)
        Bn = harmonikler(out, Rs, Rm, Rr, 1.2, 1.05, P, 1.0)
        b0 = sum(B for n, B in Bn.items())       # kutup ortasında toplam (theta = 0)
        print("sinir %s: %.4f beklenen %.4f" % ("dis" if out else "ic", abs(b0), 1.2 * lm / (lm + 1.05 * g)))
    S = json.load(open("/mnt/user-data/outputs/lljoye/hakem/set.json"))
    print("%-10s %8s %8s %8s | %7s %7s" % ("motor", "FEMM", "eski", "ideal", "eski%", "ideal%"))
    for ad, m in S.items():
        E, G, W = m["E"], m["G"], m["W"]
        out, Rs, Rm, Rr = geometri(E, G)
        Bn = harmonikler(out, Rs, Rm, Rr, m["Br"], m["mur"], int(E["P"]), E["emb"])
        kc = carter(G["ts"], E["Bs0"], G["g"] + G["lm"] / m["mur"])
        lam = aki_baglantisi(Bn, int(E["Q"]), int(E["P"]), Rs / 1000, E["L"] / 1000, W["Nc"], W["par"], W["dizilim"], kc)
        ke = KE_pencere(lam, int(E["P"]), m["ucgen"]); f = m["femm"]["KE"]; e = m["femm"]["eski"]["KE"]
        print("%-10s %8.5f %8.5f %8.5f | %+7.1f %+7.1f  kc %.3f Bt_eski %.2f Bry %.2f ofs %s" % (ad, f, e, ke, (e / f - 1) * 100, (ke / f - 1) * 100, kc, m["eski_MD"]["Bt"], m["eski_MD"]["Bry"], E.get("offset")))
