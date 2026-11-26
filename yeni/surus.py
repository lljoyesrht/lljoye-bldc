# -*- coding: utf-8 -*-
"""6 adımlı (120 derece iletimli) sürüş benzetimi. Ayar katsayısı yok.
Girdi: faz akı bağlantısı dalgaları lam[3][n] (Wb, elektriksel açıya göre, yüksüz çözümden), faz direnci R, faz endüktansı Ls (= L - M), bara gerilimi, devir.
Model: yıldız eşdeğeri. Her faz: v - vn = R i + Ls di/dt + e,  e = w_e * dlam/dtheta_e.  Anahtarlar ideal + sabit düşüm (Vt) + direnç (Rds); serbest geçiş diyotu (Vd).
Üçgen bağlantı yıldız eşdeğerine çevrilir (R/3, Ls/3, akı: sıfır bileşeni ayıklanmış sargı akılarından)."""
import math

def _temel_faz(y, adim):
    n = len(y); a = sum(v * math.cos(math.radians(k * adim)) for k, v in enumerate(y)); b = sum(v * math.sin(math.radians(k * adim)) for k, v in enumerate(y))
    return math.degrees(math.atan2(b, a)), math.hypot(a, b) * 2 / n            # y ~ A cos(theta - faz)

def yildiz_esdegeri(lam, R, Ls, ucgen):
    if not ucgen: return [list(v) for v in lam], R, Ls
    n = len(lam[0]); o = [(lam[0][k] + lam[1][k] + lam[2][k]) / 3 for k in range(n)]; w = [[lam[x][k] - o[k] for k in range(n)] for x in range(3)]
    # sargılar ab, bc, ca arasında: hat-hat akı = sargı akısı.  lam_Ya - lam_Yb = w_ab  ->  lam_Ya = (w_ab - w_ca) / 3
    Y = [[(w[x][k] - w[(x + 2) % 3][k]) / 3 for k in range(n)] for x in range(3)]
    return Y, R / 3, Ls / 3

def benzet(lam, p, R, Ls, Vdc, n_rpm, ilerletme=0.0, Vd=0.7, Vt=0.0, Rds=0.0, ucgen=False, adim=2.0, alt=8, tur_en=60):
    """dönüş: sözlük (ortalamalar son elektriksel periyot üzerinden). ilerletme: elektriksel derece (komütasyon erken)."""
    lam, R, Ls = yildiz_esdegeri(lam, R, Ls, ucgen); n = len(lam[0]); N = n * alt; dth = math.radians(adim) / alt
    we = n_rpm * 2 * math.pi / 60 * p
    if we <= 0: we = 1e-6
    dt = dth / we; Re = R + Rds; ust = math.exp(-dt * Re / Ls); kaz = (1 - ust) / Re
    # dlam/dtheta (merkezi fark), ara adımlarda doğrusal ara değer
    dl = [[(v[(k + 1) % n] - v[k - 1]) / (2 * math.radians(adim)) for k in range(n)] for v in lam]
    def ara(v, s): k = s // alt; f = (s % alt) / alt; return v[k % n] * (1 - f) + v[(k + 1) % n] * f
    # komütasyon: e_x temel dalgasının tepesi ortalanır. e = we * dlam/dtheta; lam ~ A cos(th - f) -> e ~ -A sin(th - f): artı tepe th = f - 90
    tepe = [(_temel_faz(v, adim)[0] - 90.0) % 360.0 for v in lam]
    def durum(x, th_deg):
        a = (th_deg + ilerletme - tepe[x]) % 360.0          # 0 = artı tepe
        if a < 60.0 or a >= 300.0: return 1                 # üst anahtar: tepe +- 60
        if 120.0 <= a < 240.0: return -1                    # alt anahtar
        return 0
    i = [0.0, 0.0, 0.0]; son = None
    for tur in range(tur_en):
        top = dict(T=0.0, i2=[0.0, 0.0, 0.0], idc=0.0, pd=0.0, ipk=0.0, pe=0.0); dalga = []
        for s in range(N):
            th = s * adim / alt; e = [we * ara(dl[x], s) for x in range(3)]
            d = [durum(x, th) for x in range(3)]; v = [None] * 3; yuk = [False] * 3
            for x in range(3):
                if d[x] == 1: v[x] = Vdc - Vt; yuk[x] = True
                elif d[x] == -1: v[x] = Vt; yuk[x] = True
                elif i[x] > 1e-9: v[x] = -Vd; yuk[x] = True                       # serbest geçiş: alt diyot
                elif i[x] < -1e-9: v[x] = Vdc + Vd; yuk[x] = True                 # üst diyot
            C = [x for x in range(3) if yuk[x]]
            vn = sum(v[x] - e[x] for x in C) / len(C) if C else 0.0
            for x in range(3):                                                     # akımsız boş faz: uç gerilimi diyot eşiğini aşıyor mu?
                if not yuk[x]:
                    voc = vn + e[x]
                    if voc > Vdc + Vd: v[x] = Vdc + Vd; yuk[x] = True
                    elif voc < -Vd: v[x] = -Vd; yuk[x] = True
            C = [x for x in range(3) if yuk[x]]
            if len(C) >= 2:
                vn = sum(v[x] - e[x] for x in C) / len(C)
                for x in C:
                    yeni = i[x] * ust + (v[x] - vn - e[x]) * kaz
                    if d[x] == 0 and i[x] != 0.0 and yeni * i[x] < 0: yeni = 0.0   # diyot akımı sıfırda söner
                    if d[x] == 0 and i[x] == 0.0:                                 # yeni iletime giren diyot yalnız kendi yönünde akım taşır
                        if (v[x] > Vdc and yeni > 0) or (v[x] < 0 and yeni < 0): yeni = 0.0
                    i[x] = yeni
                # akım toplamı sıfır olmalı (yuvarlama): iletimdeki fazlara dağıt
                art = sum(i[x] for x in C) / len(C)
                for x in C: i[x] -= art
            for x in range(3):
                if not yuk[x]: i[x] = 0.0
            T = p * sum(i[x] * ara(dl[x], s) for x in range(3))
            top["T"] += T; top["pe"] += sum(e[x] * i[x] for x in range(3))
            for x in range(3): top["i2"][x] += i[x] * i[x]; top["ipk"] = max(top["ipk"], abs(i[x]))
            top["idc"] += sum(i[x] for x in range(3) if yuk[x] and v[x] > Vdc / 2)
            top["pd"] += sum(abs(i[x]) * (Vt if d[x] != 0 else Vd) + (Rds * i[x] * i[x] if d[x] != 0 else 0.0) for x in range(3))
            if tur == tur_en - 1 or son is not None: dalga.append((th, i[0], i[1], i[2], T))
        ort = dict(T=top["T"] / N, Irms=math.sqrt(sum(top["i2"]) / 3 / N), Idc=top["idc"] / N, Pdi=top["pd"] / N, Ipk=top["ipk"], Pe=top["pe"] / N)
        if son is not None and abs(ort["T"] - son["T"]) < 1e-4 * (abs(ort["T"]) + 1e-9) and abs(ort["Irms"] - son["Irms"]) < 1e-4 * (ort["Irms"] + 1e-9):
            son = ort; break
        son = ort
    son.update(Pcu=3 * R * son["Irms"] ** 2, Pin=Vdc * son["Idc"], dalga=dalga, tur=tur, n=n_rpm,
               Irms_sargi=(son["Irms"] / math.sqrt(3) if ucgen else son["Irms"]), R_Y=R, Ls_Y=Ls)
    return son

def bosta_devir(lam, p, Vdc, ucgen=False, adim=2.0, Vt=0.0):
    """ideal boşta devir (akım ~ 0): hat EMK'sinin 60 derecelik iletim penceresindeki ortalaması = Vdc - 2 Vt"""
    Y, _, _ = yildiz_esdegeri(lam, 1.0, 1.0, ucgen); n = len(Y[0]); k60 = int(round(60 / adim))
    hat = [Y[0][k] - Y[1][k] for k in range(n)]
    ke_e = max(abs(hat[(k + k60) % n] - hat[k]) for k in range(n)) / math.radians(60)      # V / (rad/s elektriksel)
    return (Vdc - 2 * Vt) / (ke_e * p) * 60 / (2 * math.pi)

def calisma_noktasi(lam, p, R, Ls, Vdc, T_yuk, T_kayip=lambda n: 0.0, **kw):
    """mil momenti = yük momenti olan devir. T_yuk: sabit (Nm) ya da işlev n -> Nm. T_kayip(n): demir + sürtünme momenti."""
    Ty = T_yuk if callable(T_yuk) else (lambda n: T_yuk)
    f = lambda n: benzet(lam, p, R, Ls, Vdc, n, **kw)["T"] - T_kayip(n) - Ty(n)
    hi = bosta_devir(lam, p, Vdc, kw.get("ucgen", False), kw.get("adim", 2.0), kw.get("Vt", 0.0)) * 1.3; lo = 1.0
    flo = f(lo)
    if flo < 0:
        # düşük devirde yük momenti motorunkinden büyük (ör. sabit güç yükü: moment = güç / devir). Kararlı çalışma noktası üst koldadır:
        # boşta devirden aşağı doğru taranır, moment fazlası olan ilk devir alt sınır olur.
        n0_ = hi / 1.3; bulundu = False
        for k_ in range(1, 16):
            nd = n0_ * (1 - k_ / 16.0); fd = f(nd)
            if fd > 0: lo, flo = nd, fd; hi = n0_ * (1 - (k_ - 1) / 16.0) if k_ > 1 else hi; bulundu = True; break
        if not bulundu: return dict(kalkamaz=True)
    fhi = f(hi)
    if fhi > 0: lo = hi                                        # yük o kadar hafif ki boşta devrin üstünde bile moment fazlası var (olmamalı)
    else:
        for _ in range(40):                                    # kiriş yöntemi (Illinois): ikiye bölmeden çok daha az benzetim
            md = hi - fhi * (hi - lo) / (fhi - flo); md = min(max(md, lo + 1e-3 * (hi - lo)), hi - 1e-3 * (hi - lo)); fm = f(md)
            if fm > 0: lo, flo = md, fm; fhi *= 0.5
            else: hi, fhi = md, fm; flo *= 0.5
            if hi - lo < 2e-4 * hi or abs(fm) < 2e-4 * abs(Ty(md)) + 1e-9: lo = hi = md; break
    r = benzet(lam, p, R, Ls, Vdc, (lo + hi) / 2, **kw); r["T_mil"] = r["T"] - T_kayip(r["n"]); return r

if __name__ == "__main__":
    import json, time
    from devre import coz
    S = json.load(open("/mnt/user-data/outputs/lljoye/hakem/set.json"))
    for ad in ("T2", "T5", "T3"):
        m = S[ad]; e = m["femm"]["eski"]; E = m["E"]; p = int(E["P"]) // 2; t = time.time()
        r0 = coz(m); lam = r0["lam"]; R = m["W"]["R1"]; Ls = m["femm"]["LmM"]
        Tk = lambda n: 0.0
        n0 = bosta_devir(lam, p, E["V"], m["ucgen"])
        Tyuk = E["Pr"] / (E["nr"] * 2 * math.pi / 60)
        r = calisma_noktasi(lam, p, R, Ls, E["V"], Tyuk, ucgen=m["ucgen"], Vd=E.get("Vd", 0.7))
        print("%-5s n0 %.0f | n %.0f T %.3f Irms(sargı) %.2f Idc %.2f Ipk %.1f Pcu %.1f Pin %.1f Pe %.1f (tur %d, %.1f s)" % (ad, n0, r["n"], r["T"], r["Irms_sargi"], r["Idc"], r["Ipk"], r["Pcu"], r["Pin"], r["Pe"], r["tur"], time.time() - t))
        print("      eski program:", {k: round(v, 3) for k, v in e.items() if k in ("n", "Irms", "Idc", "T", "n0", "Pcu", "KE")} if isinstance(e, dict) else e)
