# -*- coding: utf-8 -*-
"""Demir doymasının akıya etkisi: analitik alanın (alan.py) verdiği akı, diş ve boyunduruklardaki amper-sarım düşümüyle küçültülür.
Tek bilinmeyen: ksat (0-1). Demirdeki H gerçek B-H tablosundan; doymuş dişte ve ince rotor kabında akının havadan geçen kısmı hesaba katılır."""
import math
from alan import MU0, harmonikler, carter, aki_baglantisi, KE_pencere, geometri, dizilim_coz, dis_penceresi

def H_B(bh, B):
    if not bh: return 0.0
    Hs, Bs = bh; B = abs(B)
    for k in range(1, len(Hs)):
        if B <= Bs[k]:
            return Hs[k - 1] + (Hs[k] - Hs[k - 1]) * (B - Bs[k - 1]) / ((Bs[k] - Bs[k - 1]) or 1e-12)
    eg = max((Bs[-1] - Bs[-2]) / (Hs[-1] - Hs[-2]), MU0)             # tablo sonrası: son eğim, en az mu0
    return Hs[-1] + (B - Bs[-1]) / eg

def B_H(bh, h):
    """B-H tablosundan B (H verilince); tablo sonrası son eğim, en az mu0"""
    if not bh: return 0.0
    Hs, Bs = bh
    for k in range(1, len(Hs)):
        if h <= Hs[k]: return Bs[k - 1] + (Bs[k] - Bs[k - 1]) * (h - Hs[k - 1]) / ((Hs[k] - Hs[k - 1]) or 1e-12)
    return Bs[-1] + (h - Hs[-1]) * max((Bs[-1] - Bs[-2]) / (Hs[-1] - Hs[-2]), MU0)

def H_paralel(bh, Bapp, k_hava):
    """demire paralel hava yolu varken H: Bapp = B_demir(H) + mu0 H k_hava. Demir yoksa (bh None) sadece hava."""
    if not bh: return Bapp / (MU0 * max(k_hava, 1e-9))
    if k_hava <= 0: return H_B(bh, Bapp)
    lo, hi = 0.0, H_B(bh, Bapp)
    for _ in range(60):
        md = (lo + hi) / 2
        # B_demir(md): H_B'nin tersi yerine: H_B(B) = md olacak B'yi ara
        a, b = 0.0, Bapp
        for _ in range(40):
            m2 = (a + b) / 2
            if H_B(bh, m2) > md: b = m2
            else: a = m2
        if a + MU0 * md * k_hava > Bapp: hi = md
        else: lo = md
    return (lo + hi) / 2

def ort_H(bh, Bmax, k_hava, n=8):
    """boyundurukta akı yoğunluğu kutup ortasında 0, kutup arasında Bmax (sinüs gibi): yol boyunca ortalama H"""
    return sum(H_paralel(bh, Bmax * math.sin((k + 0.5) * math.pi / (2 * n)), k_hava) for k in range(n)) / n

def coz(m, bypass=True, rotor_hava=True, kacak=True, anlik=True, oluk_kacak=True, agiz=True, kanat=True, akim=None, n_aci=24, ag=True, konik=True, sizinti=True, gercek_P=True, kaynak=True, mil_manyetik=True, rotor_yeni=True, dirsek=True, boyun=True, halka=True, halka_tur="parca"):
    E, G, W = m["E"], m["G"], m["W"]; P, Q = int(E["P"]), int(E["Q"]); p = P // 2
    m = dict(m, bh={k: (([x[0] for x in v], [x[1] for x in v]) if v else None) for k, v in m["bh"].items()})
    out, Rs, Rm, Rr = geometri(E, G); mur, Br = m["mur"], m["Br"]
    L = E["L"] / 1000; Lr = (E.get("Lr") or E["L"]) / 1000
    Bn = harmonikler(out, Rs, Rm, Rr, Br, mur, P, E["emb"])
    ge = G["g"] + G["lm"] / mur; kc = carter(G["ts"], E["Bs0"], ge)
    rs = Rs / 1000
    Bpk = abs(sum(B for n, B in Bn.items() if n < 120))        # kutup ortası (cos serisi, theta = 0)
    Phi_t = abs(sum(L * rs * B * (2.0 / (n * p)) * math.sin(n * p * math.pi / Q) for n, B in Bn.items())) / kc   # dişe giren en büyük akı
    Phi_p = abs(sum(L * rs * B * (2.0 / (n * p)) * math.sin(n * math.pi / 2) for n, B in Bn.items())) / kc      # kutup akısı
    kfe = m.get("kfe") or 0.95; kfr = m.get("kfe_r") or 1.0
    wt = G["wt_hes"] / 1000; ht = G["hdis"] / 1000; hy = G["hy"] / 1000; hry = G["hry"] / 1000
    if not out and mil_manyetik and "manyetik de" not in str(E.get("milmat", "")):
        hry += G["rro"] / 1000              # iç rotorda manyetik mil de rotor boyunduruğunun parçasıdır (akı milin içinden de geçer)
    ks = (2 * math.pi * (Rs + (-1 if out else 1) * G["hdis"] / 2) / Q) / (G["wt_hes"] * kfe) - 1 if bypass else 0.0     # diş yanındaki oluk havası / diş demiri
    r_sy = (G["r2"] + G["ry"]) / 2000; l_sy = math.pi * r_sy / P
    r_ry = (Rr + (1 if out else -1) * G["hry"] / 2) / 1000; l_ry = math.pi * r_ry / P
    tp_r = 2 * math.pi * r_ry / P
    k_rh = (tp_r / math.pi) / hry if (rotor_hava and out) else 0.0          # dış rotor kabının dışındaki hava yolu (kutup adımı / pi kalınlığında)
    Fsrc = Bpk * (kc * G["g"] / 1000 + G["lm"] / 1000 / mur) / MU0
    def Ffe(k, km=None):
        km = k if km is None else km           # km: mıknatıs akısı / ideal hava aralığı akısı (kaçak dahil) -> rotor boyunduruğu bunu taşır
        Bt = k * Phi_t / (wt * L * kfe); Bsy = k * Phi_p / 2 / (hy * L * kfe); Bry = km * Phi_p / 2 / (hry * Lr * kfr)
        Ft = H_paralel(m["bh"]["dis"] or m["bh"]["sac"], Bt, ks) * ht
        Fsy = ort_H(m["bh"]["sac"], Bsy, 0.0) * l_sy
        if rotor_yeni:
            # Rotor boyunduruğu: akı yoğunluğu kutup ortasında 0, mıknatıs boyunca doğrusal artar (rampa), mıknatıslar arasında en büyük ve sabit (düz bölge).
            # Düz bölge genişliği en az boyunduruk kalınlığı kadar. Dış rotorda düz bölgenin dışından hava yolu: (1/pi) ln(2 tau / w) (iki yarım düzlem arası).
            bhr = m["bh"]["hl"] or m["bh"]["rc"]; wf = max((1 - E["emb"]) * tp_r, hry); wf = min(wf, tp_r)
            kh = (wf / hry) * (1 / math.pi) * math.log(2 * tp_r / wf) if (rotor_hava and out) else 0.0
            Fry = H_paralel(bhr, Bry, kh) * wf / 2 + sum(H_B(bhr, Bry * (i + 0.5) / 8) for i in range(8)) / 8 * (tp_r - wf) / 2
        else:
            Fry = ort_H(m["bh"]["hl"] or m["bh"]["rc"], Bry, k_rh) * l_ry
        return Ft, Fsy, Fry, Bt, Bsy, Bry
    # Kaçak akı büyütmesi: demir doyunca akının bir kısmı komşu mıknatısa / diş ucundan geri döner. Thevenin eşdeğeri:
    # akı = Fm / (Rm + a (Rg + Rfe)),  a = 1 + Rm P_kaçak. a, doymamış analitik çözümden bulunur (ayar katsayısı yok).
    Fm = Br * (G["lm"] / 1000) / (MU0 * mur)
    Bort = Phi_t * kc / (L * G["ts"] / 1000)                      # dişin gördüğü ortalama (oluk adımı üzerinden)
    tp = 2 * math.pi * ((Rm + Rr) / 2000) / P                 # mıknatıs ortası yarıçapında kutup adımı
    Bkut = Phi_p * kc / (L * tp * E["emb"])                        # mıknatıs yayı üzerinden ortalama (kutup akısı / mıknatıs alanı)
    a_k = max(1.0, (G["lm"] / mur) * (Br / Bkut - 1) / (kc * G["g"])) if kacak else max(1.0, (G["lm"] / mur) * (Br / Bpk - 1) / (kc * G["g"]))
    # Kutup devresi: mıknatıs (Fm, Rm) -> rotor boyunduruğu (mıknatısın BÜTÜN akısını taşır: hava aralığına geçen + mıknatıslar arası kaçak)
    #   -> [ kaçak yolu  //  hava aralığı + diş + stator boyunduruğu ].  x = Rg / Rm,  kaçak geçirgenliği = (a - 1) / Rm
    xg = kc * G["g"] / (G["lm"] / mur)
    def kutup(k):
        Ft, Fsy = Ffe(k)[:2]; U = k * Fm * xg / (1 + a_k * xg) + Ft + Fsy
        km = k + (a_k - 1) * (1 + a_k * xg) * U / Fm
        return km, U, Ffe(k, km)
    lo, hi = 0.0, 1.0
    for _ in range(50):
        k = (lo + hi) / 2; km, U, f_ = kutup(k)
        if km * Fm / (1 + a_k * xg) + f_[2] + U > Fm: hi = k
        else: lo = k
    k = (lo + hi) / 2; km, U, f_ = kutup(k); Ft, Fsy, Fry, Bt, Bsy, Bry = f_
    if not anlik:
        lam = aki_baglantisi(Bn, Q, P, rs, L, W["Nc"], W["par"], W["dizilim"], kc, k, adim=2.0)
    else:
        # Rotor kabı ve boyunduruk düşümü bütün dişler için ortak (rotorla döner); dişin kendi düşümü o andaki akısına göre.
        # Doymuş dişin ucu ile komşu dişin ucu arasında manyetik potansiyel farkı oluşur: akının bir kısmı oluk ağzından ve oluktan
        # komşu dişe atlar, bobini sarmaz (oluk kaçağı). Her açı için diş ucu potansiyeli U çözülür.
        roy = a_k * (Fsy + Fry) / max(k * Fm, 1e-12)        # (aşağıda, ağdaki sertlik belli olunca yeniden tanımlanır)
        bhd = m["bh"]["dis"] or m["bh"]["sac"]
        Ak = wt * L * kfe
        bsort = (G["Bs1"] + G["Bs2"]) / 2
        Ps = MU0 * L * (E["Hs0"] / max(E["Bs0"], 1e-6) + E["Hs1"] / max((E["Bs0"] + G["Bs1"]) / 2, 1e-6) + E["Hs2"] / (3 * bsort)) if oluk_kacak else 0.0
        def phi_govde(U):                      # diş gövdesindeki akı, uç potansiyeli U iken (tek fonksiyon)
            h = abs(U) / ht
            return math.copysign((B_H(bhd, h) + MU0 * h * ks) * Ak, U)
        adim = 2.0; n_ = int(360 / adim)
        # oluk ağzı, dişin topladığı akının keskin köşelerini yumuşatır (ağız genişliğinde kayan ortalama)
        def yum(n):
            x = n * p * E["Bs0"] / (2 * Rs)
            return math.sin(x) / x if (agiz and x > 1e-9) else 1.0
        # Diş üç parçada akı toplar: gövdenin tam karşısı ve iki yandaki pabuç kanatları. Kanat incedir; topladığı akı
        # kanat kökünden geçerken doyabilir (kanat boyunca manyetik potansiyel düşümü) -> kanat ayrı, doğrusal olmayan eleman.
        # Kanat kökü: eğimli omuzda diş gövdesinin başı (wt1). Düz omuzda oluk, kanadın hemen altında b1 genişliğinde başlar:
        # diş orada (yarıçap rs +- h0) "boyun" yapar; kanat boyundan başlar.
        egimli = str(E.get("omuz", "")).startswith("E")
        w_kok = G["wt1"] if (egimli or not boyun) else max(0.2 * G["wt1"], 2 * math.pi * (Rs + (-1 if out else 1) * E["Hs0"]) / Q - G["Bs1"])
        w_kok = min(w_kok, G["ts"] - E["Bs0"])
        gam = math.pi / Q; bet = min(w_kok / (2 * Rs), gam)                       # yarım oluk adımı, yarım gövde (kanat kökü) açısı (mekanik rad)
        kat = [(n, n * p, L * rs * B / (n * p) / kc, yum(n)) for n, B in Bn.items() if n < 40]
        def pencere(a_, ya, b_, yb):           # [a_, b_] açı aralığının topladığı akı dalgası; ya, yb: kenar yumuşatması var mı
            return [sum(A * ((y if yb else 1.0) * math.sin(q * b_ - n * math.radians(kk * adim)) - (y if ya else 1.0) * math.sin(q * a_ - n * math.radians(kk * adim)))
                        for n, q, A, y in kat) for kk in range(n_)]
        cU = Phi_t * a_k / Fm
        if gercek_P:                           # dişin hava aralığına baktığında gördüğü gerçek geçirgenlik (agiz.py alan çözümü): akı = phi0 - Pg u
            from agiz import agiz_alan as _aa
            cU_es = cU; cU = MU0 * L * 2 * _aa(round(G["ts"], 4), round(max(E["Bs0"], 1e-3), 4), round(E["Hs0"], 4), round(G["g"] + G["lm"] / mur, 4))[0]
            if gercek_P == "yaz": print("   cU eski %.3e  Pg %.3e  oran %.3f  a_k %.3f" % (cU_es, cU, cU / cU_es, a_k))
        roy = max(0.0, (1 - cU * Ft / Phi_t) / max(k, 1e-9) - 1)      # diş dışındaki bütün düşümler (boyunduruklar, kaçak etkisi): tepe çözümüyle tutarlı
        wk = (G["ts"] - E["Bs0"] - w_kok) / 2000                                   # kanat boyu (m)
        if kanat and wk > 1e-6 and bet < gam:
            phiG = pencere(-bet, False, bet, False); phiS = pencere(bet, False, gam, True); phiL = pencere(-gam, True, -bet, False)
            cG = cU * bet / gam; cK = cU * (gam - bet) / gam / 2
            egimli = str(E.get("omuz", "")).startswith("E")
            t_uc = max(E["Hs0"], 0.02) / 1000; t_kok = t_uc + (E["Hs1"] / 1000 if egimli else 0.0)
            def Ukanat(f):                     # kanada düzgün yayılı giren f akısının gördüğü ortalama potansiyel düşümü
                N = 8; top = 0.0
                for i in range(N):
                    x = (i + 0.5) / N; t = t_kok + (t_uc - t_kok) * x
                    top += H_B(bhd, f * (1 - x) / (t * L * kfe)) * (1 - x) * wk / N
                return top
            fmax = max(max(abs(v) for v in phiS), 1e-12) * 1.5
            fg = [fmax * i / 60 for i in range(61)]; yg = [f + cK * Ukanat(f) for f in fg]
            def kanat_akisi(y):                # f + cK*Ukanat(f) = y denkleminin çözümü (tablodan)
                ya = abs(y)
                if ya >= yg[-1]: f = fg[-1] + (ya - yg[-1]) * (fg[-1] - fg[-2]) / (yg[-1] - yg[-2])
                else:
                    lo_, hi_ = 0, 60
                    while hi_ - lo_ > 1:
                        md = (lo_ + hi_) // 2
                        if yg[md] > ya: hi_ = md
                        else: lo_ = md
                    f = fg[lo_] + (ya - yg[lo_]) * (fg[hi_] - fg[lo_]) / (yg[hi_] - yg[lo_])
                return math.copysign(f, y)
            def giren(kk, u): return phiG[kk] - cG * u + kanat_akisi(phiS[kk] - cK * u) + kanat_akisi(phiL[kk] - cK * u)
        else:
            phi0 = pencere(-gam, True, gam, True)
            def giren(kk, u): return phi0[kk] - cU * u
        kom = (p * 360.0 / Q) / adim                                 # komşu dişin elektriksel kayması (örnek)
        def ara(dz, x):
            x %= n_; i0 = int(x); fr = x - i0; return dz[i0] * (1 - fr) + dz[(i0 + 1) % n_] * fr
        Umax = H_paralel(bhd, 3.5, ks) * ht
        if ag:
            import numpy as np
            from ag import ag_coz
            from agiz import agiz_alan
            from enduktans import oluk_gecirgenlik
            Pk_top = oluk_gecirgenlik(E, G, m)[1] if oluk_kacak else 0.0            # komşu dişe toplam (ağız + hava aralığı + omuz + bobin bölgesi)
            Psa, Paa = agiz_alan(round(G["ts"], 4), round(max(E["Bs0"], 1e-3), 4), round(E["Hs0"], 4), round(G["g"] + G["lm"] / mur, 4))
            Pm_top = MU0 * L * (Paa - Psa) / 2 if oluk_kacak else 0.0                # ağız kanalı + hava aralığı kısmı
            Pm_ = min(Pm_top, MU0 * L * E["Hs0"] / max(E["Bs0"], 1e-3)) if oluk_kacak else 0.0   # ağız kanalı (h0/b0): kanat ucundan
            Pf_ = Pm_top - Pm_                                                         # hava aralığı üzerinden: kanadın ağza yakın kısmından
            kan_var = kanat and wk > 1e-6 and bet < gam
            d = dict(Q=Q, p=p, adim=adim, bh=(np.array(bhd[0]), np.array(bhd[1])), ht=ht, ks=ks, Ak=Ak, roy=roy, L=L, kfe=kfe, Umax=Umax)
            d['sizinti'] = sizinti
            d['dirsek'] = dirsek
            if konik:
                # Diş gövdesi parça parça (genişlik uçtan dibe değişebilir; yanındaki oluk havası paralel yol): U(akı) tablosu
                hb = np.array(bhd[0], float); bb = np.array(bhd[1], float); eg = max((bb[-1] - bb[-2]) / (hb[-1] - hb[-2]), MU0)
                Hg = np.concatenate([[0.0], np.logspace(0, 6.7, 400)]); Bg_ = np.interp(Hg, hb, bb) + np.maximum(Hg - hb[-1], 0) * eg
                sg = -1 if out else 1; h01 = (E["Hs0"] + E["Hs1"]); h2 = max(G["hdis"] - h01, 1e-6); Ns = 6
                par_ = [(E["Hs0"], w_kok, Rs + sg * E["Hs0"] / 2), (E["Hs1"], (w_kok + G["wt1"]) / 2, Rs + sg * (E["Hs0"] + E["Hs1"] / 2))] + [(h2 / Ns, G["wt1"] + (G["wt2"] - G["wt1"]) * (i + 0.5) / Ns, Rs + sg * (h01 + h2 * (i + 0.5) / Ns)) for i in range(Ns)]
                fmx = 3.5 * min(G["wt1"], G["wt2"]) / 1000 * L * kfe; fgr = np.linspace(0, fmx, 500); Ugr = np.zeros_like(fgr)
                for dh, w_, r_ in par_:
                    hava = max(2 * math.pi * r_ / Q - w_ * kfe, 0.0) if bypass else 0.0
                    fl = (Bg_ * w_ * kfe + MU0 * Hg * hava) / 1000 * L
                    Ugr += np.interp(fgr, fl, Hg) * dh / 1000
                d["govde_tab"] = (Ugr, fgr)
            # eğimli omuzda omuz bölgesi kaçağı iki kanadın alt yüzleri arasından geçer (kanat doyarsa azalır): kanat düğümlerine dağıtılır
            Pom = [0.0] * 8; Pom_top = 0.0
            if kan_var and egimli and oluk_kacak:
                for i in range(8):
                    xo = (i + 1) / 8; bx = G["Bs1"] + (max(E["Bs0"], 1e-3) - G["Bs1"]) * xo          # kökten uca: oluk genişliği b1 -> b0
                    Pom[i] = MU0 * L * (E["Hs1"] / 8) / bx
                Pom_top = MU0 * L * E["Hs1"] / ((max(E["Bs0"], 1e-3) + G["Bs1"]) / 2)              # enduktans.py'deki omuz terimi (Pb'den düşülür)
            if kan_var:
                # kanat düğümlerinin her birinin kendi akı penceresi (mıknatıs kenarı kanadın ucuna denk gelirse uç az akı toplar)
                tha = np.radians(np.arange(n_) * adim)
                def pen(a_, ya, b_, yb):
                    t = np.zeros(n_)
                    for n, q, A, y in kat: t += A * ((y if yb else 1.0) * np.sin(q * b_ - n * tha) - (y if ya else 1.0) * np.sin(q * a_ - n * tha))
                    return t
                kn = [bet + (gam - bet) * i / 8 for i in range(9)]
                d["phiS_n"] = [pen(kn[i], False, kn[i + 1], i == 7) for i in range(8)]
                d["phiL_n"] = [pen(-kn[i + 1], i == 7, -kn[i], False) for i in range(8)]
            if kan_var: d.update(phiG=np.array(phiG), phiS=np.array(phiS), phiL=np.array(phiL), cG=cG, cK=cK, Pm=Pm_, Pf=Pf_, Pom=Pom, gp=(G['g'] + G['lm'] / mur) / 1000, Pb=Pk_top - Pm_top - Pom_top, wk=wk, t_uc=t_uc, t_kok=t_kok)
            else: d.update(phiG=np.array(phi0), phiS=np.zeros(n_), phiL=np.zeros(n_), cG=cU, cK=0.0, Pm=0.0, Pb=Pk_top)
            if kaynak:
                # alan çözümünde oluk ağzı kanalı: ağzın altındaki oluk da (ağız genişliği kadar derinliğe) dahil; geniş ağızda akı diş yanağına iner
                # (yalnız açık olukta: ağız oluk kadar genişse kanal duvarı diş yanağının kendisidir. Pabuçlu dişte ağzın altı genişler, kanal h0'da biter.)
                h_ek = min(E["Hs2"], G["Bs1"]); okw = dict(h1=E["Hs1"], b1=G["Bs1"], egimli=egimli)       # oluk boşluğunun gerçek şekli (kaynak.agirlik)
                # mıknatıs akısı kaynakları: karşılıklılık + küçük alan çözümü (kaynak.py). Carter / ağız yumuşatması / pencere yaklaşımı yerine.
                from kaynak import dalgalar
                dl, _, _, _ = dalgalar(out, Rs, Rm, Rr, mur, Q, P, E["emb"], Br, L, max(E["Bs0"], 1e-3), E["Hs0"], w_kok, adim, h_ek=h_ek, **okw)
                if halka:
                    # Rotor kabı halka ağı (halka.py): mıknatıs başına ideal akı -> kap potansiyelleri -> her mıknatısın akısı (1 - dF/Fm) ile azalır
                    from kaynak import dalgalar_m
                    from halka import kesit_tablosu, halka_coz
                    D, ml = dalgalar_m(out, Rs, Rm, Rr, mur, Q, P, E["emb"], Br, L, max(E["Bs0"], 1e-3), E["Hs0"], w_kok, adim, h_ek=h_ek, **okw)
                    Dt = D.sum(axis=0); bhr = m["bh"]["hl"] or m["bh"]["rc"]
                    wf = min(max((1 - E["emb"]) * tp_r, hry), tp_r); kh = (wf / hry) * (1 / math.pi) * math.log(2 * tp_r / wf) if (rotor_hava and out) else 0.0
                    tab = kesit_tablosu(bhr, hry, wf, tp_r, kh, hry * Lr * kfr); lamk = 1 + (a_k - 1) * xg
                    kaba = 3; nk = n_ // kaba; Rk = np.ones((len(ml), nk)); s_i = np.where(np.arange(P) % 2 == 0, 1.0, -1.0)
                    def yuksuz_dalga():
                        Mf_ = Q // math.gcd(Q, p); nA_ = max(1, int(math.ceil(360.0 / Mf_ / adim - 1e-9))); ac_ = [i * adim for i in range(nA_)]
                        ph_, bl_ = ag_coz(d, ac_, [0.0] * Q); d['_kap'] = bl_['kap']
                        fz_ = np.array([[(ac_[i] - p * 360.0 * j / Q) % 360.0 for j in range(Q)] for i in range(nA_)]).ravel(); sr_ = np.argsort(fz_)
                        dalg = lambda v: np.interp(np.arange(n_) * adim, fz_[sr_], np.asarray(v).ravel()[sr_], period=360.0)
                        # parça potansiyelleri (gövde yüzü, kanat düğümleri): mıknatıs başına gerçek hava aralığı akısı için
                        Vw = np.zeros((D.shape[0], n_)); Vw[0] = dalg(bl_["u"])
                        if bl_["VR"] is not None:
                            for i_ in range(8): Vw[1 + i_] = dalg(bl_["VR"][i_]); Vw[9 + i_] = dalg(bl_["VL"][i_])
                        else: Vw[:] = Vw[0][None, :]
                        d['_Vw'] = Vw
                        return dalg(ph_)
                    Vw_ = None; Fm_es = float(np.max(np.abs(D).sum(axis=(0, 1)))) / cU      # diş sertliğiyle tutarlı eşdeğer mıknatıs MMK'sı
                    kap = 1.0                                   # stator tarafı (diş doyması, kaçak) yüzünden mıknatıs akısındaki azalma: kap o kadar az yüklenir
                    for dis_tur in range(3 if halka_tur else 1):
                        PH_ = np.zeros((nk, P))
                        for c_ in range(nk):
                            fi = c_ * kaba * adim; ph = PH_[c_]
                            for j in range(Q):
                                ham = fi - p * 360.0 * j / Q; n2 = math.floor(ham / 360.0); xx = (ham - 360.0 * n2) / adim; i0 = int(xx) % n_; fr = xx - int(xx)
                                if Vw_ is None:
                                    for mi, mm in enumerate(ml): ph[(mm - 2 * n2) % P] += Dt[mi, i0] * (1 - fr) + Dt[mi, (i0 + 1) % n_] * fr
                                else:      # parça potansiyeli V, o parçaya bağlı her mıknatısın akısını |D| V / Fm_es kadar değiştirir (karşılıklılık)
                                    Dk = D[:, :, i0] * (1 - fr) + D[:, :, (i0 + 1) % n_] * fr; Vk = Vw_[:, i0] * (1 - fr) + Vw_[:, (i0 + 1) % n_] * fr
                                    kat_ = (Dk - np.abs(Dk) * Vk[:, None] / Fm_es).sum(axis=0)
                                    for mi, mm in enumerate(ml): ph[(mm - 2 * n2) % P] += kat_[mi]
                        from halka import halka_coz_toplu
                        DV_ = halka_coz_toplu(P, PH_ * (kap if Vw_ is None else 1.0), lamk, Fm, tab)
                        for c_ in range(nk):
                            for mi, mm in enumerate(ml): Rk[mi, c_] = 1 + s_i[mm % P] * DV_[c_, mm % P] / Fm
                        xs_ = np.arange(n_) / kaba; i0 = xs_.astype(int) % nk; fr = xs_ - xs_.astype(int)
                        Rm_ = Rk[:, i0] * (1 - fr) + Rk[:, (i0 + 1) % nk] * fr
                        dl = (D * Rm_[None, :, :]).sum(axis=1)
                        d["roy"] = cU * Fsy / max(k * Phi_t, 1e-30)             # ağda yalnızca stator boyunduruğu ortak düşüm olarak kalır
                        d["R_orta"] = float(Rm_[ml.index(0)].min())
                        if kan_var: d.update(phiG=dl[0], phiS_n=[dl[1 + i] for i in range(8)], phiL_n=[dl[9 + i] for i in range(8)], phiS=dl[1:9].sum(axis=0), phiL=dl[9:17].sum(axis=0))
                        else: d.update(phiG=dl.sum(axis=0))
                        if dis_tur < 2 and halka_tur:
                            dg_ = yuksuz_dalga()
                            kap_y = d['_kap'] if halka_tur == "aralik" else float(np.max(np.abs(dg_)) / max(np.max(np.abs(dl.sum(axis=0))), 1e-30))
                            if halka_tur == "parca": Vw_ = d['_Vw']; kap = kap_y
                            else:
                                if abs(kap_y - kap) < 0.003: break
                                kap = kap_y
                            d['kap'] = kap
                if kan_var: d.update(phiG=dl[0], phiS_n=[dl[1 + i] for i in range(8)], phiL_n=[dl[9 + i] for i in range(8)], phiS=dl[1:9].sum(axis=0), phiL=dl[9:17].sum(axis=0))
                else: d.update(phiG=dl.sum(axis=0))
            diz = dizilim_coz(W["dizilim"])
            if akim is not None:
                Fd = [(W["Nc"] * akim[c[0]] / W["par"] * c[1]) if c else 0.0 for c in diz]
                acl = [i * 360.0 / n_aci for i in range(n_aci)]
                phi, _ = ag_coz(d, acl, Fd)
                lamy = [[0.0] * n_aci for _ in range(3)]
                for j, c in enumerate(diz):
                    if c:
                        for i in range(n_aci): lamy[c[0]][i] += float(phi[i, j]) * W["Nc"] / W["par"] * c[1]
                return dict(lam=lamy, acilar=acl)
            Mf = Q // math.gcd(Q, p); nA0 = max(1, int(math.ceil(360.0 / Mf / adim - 1e-9)))
            acl = [i * adim for i in range(nA0)]
            phi, bil = ag_coz(d, acl, [0.0] * Q)
            fz = np.array([[(acl[i] - p * 360.0 * j / Q) % 360.0 for j in range(Q)] for i in range(nA0)]).ravel(); vv = phi.ravel()
            sr = np.argsort(fz); dalga = list(np.interp(np.arange(n_) * adim, fz[sr], vv[sr], period=360.0))
            lam = [[0.0] * n_ for _ in range(3)]
            for j, c in enumerate(diz):
                if c is None: continue
                kay = (p * 360.0 * j / Q) / adim
                for kk in range(n_):
                    x = (kk - kay) % n_; i0 = int(x); fr = x - i0
                    lam[c[0]][kk] += (dalga[i0] * (1 - fr) + dalga[(i0 + 1) % n_] * fr) * W["Nc"] / W["par"] * c[1]
            ke0 = KE_pencere(lam, P, m["ucgen"], 2.0)          # eğiksiz K_E (FEMM hakem değerleriyle kıyas için)
            eg = float(E.get("egiklik") or 0.0)        # eğiklik (oluk adımı cinsinden): eksen boyunca kaymış dilimlerin ortalaması = kayan ortalama
            if eg > 0:
                gen = eg * p * 360.0 / Q; M_ = 60
                def kay_ort(v):
                    return [sum((lambda x: v[int(x) % n_] * (1 - (x - int(x))) + v[(int(x) + 1) % n_] * (x - int(x)))((kk + ((i + 0.5) / M_ - 0.5) * gen / adim) % n_) for i in range(M_)) / M_ for kk in range(n_)]
                lam = [kay_ort(v) for v in lam]
            ke = KE_pencere(lam, P, m["ucgen"], 2.0)
            return dict(KE=ke, ksat=k, Bt=Bt, Bsy=Bsy, Bry=Bry, Ft=Ft, Fsy=Fsy, Fry=Fry, Fsrc=Fm, kc=kc, a=a_k, lam=lam, tur=bil["tur"], kap=d.get("kap", 1.0), R_orta=d.get("R_orta", 1.0), dis_aki=dalga, govde_parca=(par_ if konik else None), w_kok=w_kok, KE0=ke0, Bpk=Bpk, Bkut=Bkut, km=km, Fm=Fm, Bn={int(n_): float(b_) for n_, b_ in Bn.items() if n_ < 60})
        if akim is not None:
            # YÜKLÜ: akım sabit (ia, ib, ic). Her dişin bobin MMK'sı farklı -> bütün dişler birlikte çözülür (seçilen açılarda).
            diz = dizilim_coz(W["dizilim"])
            Fd = [(W["Nc"] * akim[c[0]] / W["par"] * c[1]) if c else 0.0 for c in diz]
            Um2 = Umax + max(abs(x) for x in Fd)
            lamy = [[0.0] * n_aci for _ in range(3)]
            def gir(x, u):
                x %= n_; i0 = int(x); fr = x - i0; i1 = (i0 + 1) % n_
                if not (kanat and wk > 1e-6 and bet < gam): return phi0[i0] * (1 - fr) + phi0[i1] * fr - cU * u
                return (phiG[i0] * (1 - fr) + phiG[i1] * fr - cG * u + kanat_akisi(phiS[i0] * (1 - fr) + phiS[i1] * fr - cK * u)
                        + kanat_akisi(phiL[i0] * (1 - fr) + phiL[i1] * fr - cK * u))
            Uj = [0.0] * Q
            for ia_ in range(n_aci):
                th = ia_ * 360.0 / n_aci
                xs = [(th - p * 360.0 * j / Q) / adim for j in range(Q)]
                for tur in range(200):
                    fark = 0.0
                    for j in range(Q):
                        un = Uj[j - 1] + Uj[(j + 1) % Q]
                        lo, hi = -Um2, Um2
                        for _ in range(36):
                            u = (lo + hi) / 2
                            if phi_govde(u + Fd[j]) - gir(xs[j], u) / (1 + roy) + Ps * (2 * u - un) > 0: hi = u
                            else: lo = u
                        u = (lo + hi) / 2; fark = max(fark, abs(u - Uj[j])); Uj[j] += 0.8 * (u - Uj[j])
                    if fark < 1e-5 * (max(abs(x) for x in Uj) + max(abs(x) for x in Fd)) + 1e-9: break
                for j, c in enumerate(diz):
                    if c: lamy[c[0]][ia_] += phi_govde(Uj[j] + Fd[j]) * W["Nc"] / W["par"] * c[1]
            return dict(lam=lamy, acilar=[i * 360.0 / n_aci for i in range(n_aci)])
        U = [0.0] * n_
        for tur in range(60):
            fark = 0.0
            for kk in range(n_):
                un = ara(U, kk - kom) + ara(U, kk + kom)
                lo, hi = -Umax, Umax
                for _ in range(34):
                    u = (lo + hi) / 2
                    if phi_govde(u) - giren(kk, u) / (1 + roy) + Ps * (2 * u - un) > 0: hi = u
                    else: lo = u
                u = (lo + hi) / 2; fark = max(fark, abs(u - U[kk])); U[kk] = U[kk] + 0.7 * (u - U[kk])
            if fark < 1e-4 * max(abs(x) for x in U) + 1e-9: break
        dalga = [phi_govde(u) for u in U]
        lam = [[0.0] * n_ for _ in range(3)]
        for j, c in enumerate(dizilim_coz(W["dizilim"])):
            if c is None: continue
            kay = (p * 360.0 * j / Q) / adim                       # dişin elektriksel konumu (örnek cinsinden)
            for kk in range(n_):
                x = (kk - kay) % n_; i0 = int(x); fr = x - i0
                lam[c[0]][kk] += (dalga[i0] * (1 - fr) + dalga[(i0 + 1) % n_] * fr) * W["Nc"] / W["par"] * c[1]
    ke = KE_pencere(lam, P, m["ucgen"], 2.0)
    return dict(KE=ke, ksat=k, Bt=Bt, Bsy=Bsy, Bry=Bry, Ft=Ft, Fsy=Fsy, Fry=Fry, Fsrc=Fm, kc=kc, a=a_k, lam=lam)

if __name__ == "__main__":
    import json
    S = json.load(open("/mnt/user-data/outputs/lljoye/hakem/set.json"))
    print("%-10s %8s | %6s %6s %6s %6s | ksat  Bt   Bsy  Bry   Ft   Fsy   Fry  Fsrc" % ("motor", "FEMM", "eski%", "yeni%", "bypsz%", "a_pk%"))
    for ad, m in S.items():
        f = m["femm"]["KE"]; e = m["femm"]["eski"]["KE"]
        r = coz(m); r2 = coz(m, bypass=False); r3 = coz(m, kacak=False)
        print("%-10s %8.5f | %+6.1f %+6.1f %+6.1f %+6.1f | %.3f %.2f %.2f %.2f %5.0f %5.0f %5.0f %5.0f" % (ad, f, (e / f - 1) * 100, (r["KE"] / f - 1) * 100,
              (r2["KE"] / f - 1) * 100, (r3["KE"] / f - 1) * 100, r["ksat"], r["Bt"], r["Bsy"], r["Bry"], r["Ft"], r["Fsy"], r["Fry"], r["Fsrc"]), "a=%.2f" % r["a"])
