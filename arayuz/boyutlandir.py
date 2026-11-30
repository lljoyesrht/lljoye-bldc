# -*- coding: utf-8 -*-
"""Sihirbazın BAŞLANGIÇ ölçüleri: yalnız geometri ve yükleme kuralları (eski sihirbazın "boş bırakılanı program seçer" davranışı).
Bunlar yalnız aramanın başlangıç noktasıdır; asıl değerlendirme her zaman tam hesapla (motor.analiz) yapılır.
Her kuralın kaynağı KURALLAR'da ve sonuç açıklamalarında yazılıdır. Hedef değerler kaynaktaki aralığın içinden seçilir ve kullanıcı değiştirebilir.

KAYNAKLAR
 [P]  J. Pyrhönen, T. Jokinen, V. Hrabovcová, Design of Rotating Electrical Machines, 2. baskı, Wiley 2014.
      - Bölüm 1.5 (s. 35): teğetsel gerilme σ; tam kapalı PMSM 20-30 kPa, havayla içten soğutulan en iyi PM makineler ~60 kPa. Moment T = 2 σ π r² l.
      - Bölüm 6, "izin verilen akı yoğunlukları" tablosu (çıkıntısız kutuplu senkron / PMSM): stator boyunduruğu 1,1-1,5 T, diş 1,5-2,0 T, rotor boyunduruğu 1,1-1,7 T;
        PM makinelerde (sınırlı remanans) aralığın alt kısmı seçilir. PM makinede hava aralığı akısı 0,8-1,05 T.
      - Bölüm 6, PMSM için izin verilen akım yoğunluğu 3,5-6 A/mm² (dolaylı soğutma).
      - Bölüm 6.2.8 / 6.2.12: diş genişliği ve boyunduruk kalınlığı akı korunumundan (bir oluk adımının / yarım kutup akısının demirden geçmesi).
 [H]  D. Hanselman, Brushless Permanent Magnet Motor Design, 2. baskı, 2006, Bölüm 4 (manyetik devre): B_g = B_r l_m / (l_m + μ_r g) (kaçak ve demir düşümü yok sayılarak).
 [M]  T. J. E. Miller, Brushless Permanent-Magnet and Reluctance Motor Drives, Oxford 1989, kare dalga (120 derece) fırçasız DC motor bölümü:
      faz EMK'sı e = 2 N B_g l r ω; 120 derece iletimde ideal kare dalga akımda I_rms = √(2/3) I_dc.
"""
import math
import malzeme as ML, geo

HEDEF = {  # anahtar: (ad, varsayılan, birim, kaynak ve aralık)
    "sigma": ("Teğetsel gerilme σ", None, "kPa", "[P] Bölüm 1.5: tam kapalı PMSM 20-30 kPa (varsayılan 25); havayla soğutulan en iyi PM makineler ~60 kPa. Açık soğutmada 20 ile 60'ın ortası 40 alındı."),
    "Bg": ("Hava aralığı akısı hedefi", 0.9, "T", "[P] Bölüm 6: PM makinede 0,8-1,05 T; aralığın ortası."),
    "Bt": ("Diş akısı hedefi", 1.6, "T", "[P] Bölüm 6: diş 1,5-2,0 T; PM makinede aralığın alt kısmı."),
    "By": ("Stator boyunduruk akısı hedefi", 1.3, "T", "[P] Bölüm 6: 1,1-1,5 T; aralığın ortası."),
    "Byr": ("Rotor boyunduruk akısı hedefi", 1.3, "T", "[P] Bölüm 6: 1,1-1,7 T; aralığın alt yarısı."),
    "J": ("Akım yoğunluğu hedefi", None, "A/mm²", "Soğutmaya göre (Analiz ayarı): kapalı motor [P] Bölüm 6 PMSM 3,5-6 A/mm², aralığın ortası 4,75; fanlı 6-12 ve pervane altında 15-30 A/mm² "
          "(Sorunlar sayfasındaki akım yoğunluğu denetimiyle aynı aralıklar), aralığın alt ucu seçildi."),
}

J_SOGUTMA = {"Kapalı, doğal hava": 4.75, "Fanlı": 6.0, "Pervane altında (drone)": 15.0}


def varsayilan(anahtar, sogutma):
    """HEDEF'te varsayılanı soğutmaya bağlı olanlar (σ ve J) için değer"""
    if anahtar == "sigma": return sigma_varsayilan(sogutma)
    if anahtar == "J": return J_SOGUTMA.get(str(sogutma), 4.75)
    return HEDEF[anahtar][1]


def sigma_varsayilan(sogutma): return 25.0 if str(sogutma).startswith("Kapalı") else 40.0


def baslangic(A0, D=None, L=None, g=None, hedef=None, Lmax=None):
    """A0: şu anki girdiler (Q, P, V, Pr, nr, pos, malzemeler, oluk ağzı vb. buradan). D: motorun dış çapı (mm) ya da None; L: paket boyu (mm) ya da None; g: hava aralığı (mm) ya da None;
    Lmax: paket boyu üst sınırı (isterlerden; L verilmediğinde kendiliğinden bulunan boy bunu aşmaz).
    dönüş: (A, açıklamalar[(büyüklük, değer, kural ve kaynak)], hatalar[])"""
    h = {k: varsayilan(k, A0.get("sogutma")) for k in HEDEF}; h.update({k: v for k, v in (hedef or {}).items() if v})
    A = dict(A0); ack = []; hat = []
    out = str(A["pos"]).startswith("D"); Q, P = int(A["Q"]), int(A["P"]); V, Pr, nr = float(A["V"]), float(A["Pr"]), float(A["nr"])
    w = nr * 2 * math.pi / 60; T = Pr / w
    ack.append(("Anma momenti", "%.4g Nm" % T, "T = P_r / ω (anma noktası)."))
    G0 = geo.geometri(A0)
    if g is None: g = G0["g"] if G0["g"] > 0 else 0.5; ack.append(("Hava aralığı", "%.3g mm" % g, "Boş bırakıldı: şu anki tasarımdaki değer (bu ölçü için kaynaklı kural kullanılmadı)."))
    km = ML.eski_addan(A.get("mag")); Br, mur, _, _ = ML.miknatis(km, float(A.get("Top") or 20))
    Bg = h["Bg"]
    if Bg >= Br: hat.append("Hava aralığı akısı hedefi (%.2f T) mıknatısın B_r'sinden (%.2f T) küçük olmalı." % (Bg, Br)); return A, ack, hat
    lm = round(mur * g * Bg / (Br - Bg), 2)
    ack.append(("Mıknatıs kalınlığı", "%.3g mm" % lm, "l_m = μ_r g B_g / (B_r - B_g) [H]; B_r = %.3f T (%s, %s C), B_g hedefi %.2f T %s" % (Br, km, A.get("Top"), Bg, HEDEF["Bg"][3])))
    emb = float(A.get("emb") or 0.85); kfe = float(A.get("kfe") or 0.95); kfr = float(A.get("kfe_r") or 1.0)
    sig = h["sigma"] * 1e3
    # --- elektriksel yükleme
    Idc = Pr / V; Irms = math.sqrt(2.0 / 3.0) * Idc
    if str(A.get("devre", "Y")).startswith(("Ü", "U", "D", "Δ")): Irms /= math.sqrt(3)
    par = int(A.get("par") or 1); nstr = int(A.get("nstr") or 1)
    aw = Irms / par / h["J"]; dw = round(math.sqrt(4 * aw / (math.pi * nstr)), 2)
    ack.append(("Tel çapı", "%.3g mm (%d damar)" % (dw, nstr), "I_dc ≈ P_r / V = %.3g A (verim 1 kabulü: akımın alt sınırı); I_rms = √(2/3) I_dc [M]%s; a = I_rms / (par J), J = %.3g A/mm² %s"
                % (Idc, " / √3 (üçgen)" if Irms < math.sqrt(2 / 3) * Idc else "", h["J"], HEDEF["J"][3])))
    kw = 0.9
    diz = geo.dizilim(Q, P)
    if diz: kw = geo.sargi_katsayisi(diz, Q, P)[0]
    else: hat.append("Bu oluk/kutup sayısıyla dengeli sargı kurulamıyor."); return A, ack, hat
    h0, h1, b0 = float(A["Hs0"]), float(A["Hs1"]), float(A["Bs0"]); wrap = float(A.get("wrap") or 0); kfill = float(A.get("kfill_sin") or 0.65)

    def boyut(r, Lm):
        """r: stator hava aralığı yarıçapı (mm), Lm: paket boyu (mm) -> ölçüler"""
        ts = 2 * math.pi * r / Q; tp = 2 * math.pi * r / P
        wt = Bg * ts / (Bt_ := h["Bt"]) / kfe
        hy = Bg * emb * tp / (2 * h["By"] * kfe); hry = Bg * emb * tp / (2 * h["Byr"] * kfr)
        KE = V / w                                                           # boşta devir = anma devri (turun üst sınırı; sonra taranır)
        Nph = KE / (4 * kw * Bg * Lm * 1e-3 * r * 1e-3); Nc = max(1, round(Nph * 3 * par / Q)); zs = 2 * Nc
        A_iletken = zs * nstr * math.pi * (dw + wrap) ** 2 / 4
        A_govde = A_iletken / kfill
        # gövde: (b1 + b2)/2 * h2; b(r) = 2πr/Q - wt; r2 = r1 ± h2
        sg = -1 if out else 1; r1 = r + sg * (h0 + h1)
        b1 = 2 * math.pi * r1 / Q - wt
        # (b1 + b1 + sg 2π h2 / Q) h2 / 2 = A_govde  -> (π/Q) sg h2² + b1 h2 - A = 0
        a_ = sg * math.pi / Q
        if abs(a_) < 1e-12: h2 = A_govde / b1
        else:
            dis = b1 * b1 + 4 * a_ * A_govde
            h2 = (-b1 + math.sqrt(dis)) / (2 * a_) if dis >= 0 else float("nan")
        return dict(ts=ts, tp=tp, wt=wt, hy=hy, hry=hry, zs=zs, Nph=Nph, h2=h2, b1=b1, KE=KE)

    # --- r ve L: T = 2 σ π r² L [P]
    if L is not None and D is None:
        r = math.sqrt(T / (2 * math.pi * sig * L * 1e-3)) * 1e3; Lm = L
        ack.append(("Hava aralığı yarıçapı", "%.3g mm" % r, "T = 2 σ π r² L [P] Bölüm 1.5; L verildi, σ = %.3g kPa %s" % (h["sigma"], HEDEF["sigma"][3])))
    elif D is not None:
        def dis_yaricap(r, Lm):
            b = boyut(r, Lm)
            if out: return r + g + lm + b["hry"]
            return r + h0 + h1 + b["h2"] + b["hy"]
        def coz(kat):
            def L_of(r):
                if L is not None: return L
                x = T / (2 * math.pi * sig * (r * 1e-3) ** 2) * 1e3 * kat
                return min(x, Lmax) if Lmax else x
            lo, hi = 1.0, D / 2
            for _ in range(80):
                m = (lo + hi) / 2; x = dis_yaricap(m, L_of(m))
                if x != x or x > D / 2: hi = m
                else: lo = m
            return lo, L_of(lo)
        r, Lm = coz(1.0); uzatma = 1.0
        if L is None:
            # σ hedefiyle çıkan boyda bakır oluğa sığmıyorsa paket boyu adım adım uzatılır (daha uzun paket = daha az tur = daha az bakır).
            while not (boyut(r, Lm)["h2"] > 0) and uzatma < 8 and not (Lmax and Lm >= Lmax - 1e-6):
                uzatma *= 1.15; r, Lm = coz(uzatma)
        ack.append(("Hava aralığı yarıçapı", "%.3g mm" % r, "Dış çap %.3g mm'ye sığacak en büyük yarıçap (rotor/stator boyunduruğu, mıknatıs, oluk dahil)." % D))
        if L is None:
            if uzatma > 1.0:
                ack.append(("Paket boyu", "%.3g mm" % Lm, "T = 2 σ π r² L [P] Bölüm 1.5 ile σ = %.3g kPa'da bakır oluğa sığmadı; paket boyu sığana kadar uzatıldı "
                            "(çıkan σ = %.3g kPa; [P]'deki aralık 10-60 kPa). Arama boyu bundan sonra da değiştirir." % (h["sigma"], T / (2 * math.pi * (r * 1e-3) ** 2 * Lm * 1e-3) / 1e3)))
            else: ack.append(("Paket boyu", "%.3g mm" % Lm, "T = 2 σ π r² L [P] Bölüm 1.5; σ = %.3g kPa %s" % (h["sigma"], HEDEF["sigma"][3])))
        else: ack.append(("Teğetsel gerilme (sonuç)", "%.3g kPa" % (T / (2 * math.pi * (r * 1e-3) ** 2 * L * 1e-3) / 1e3), "D ve L verildiği için σ hedefi kullanılmadı; çıkan değer [P]'deki 10-60 kPa ile karşılaştır."))
    else:
        hat.append("Motorun dış çapı ya da paket boyundan en az birini ver (ikisi birden boşsa oran için kaynaklı bir kural yok)."); return A, ack, hat
    b = boyut(r, Lm)
    if not (b["h2"] > 0):
        hat.append("Bu ölçülerde oluk kurulamıyor: bakır sığmıyor. Akım yoğunluğu hedefini (J) ya da doluluk sınırını artır, teğetsel gerilmeyi (σ) azalt ya da dış çapı / paket boyunu büyüt."); return A, ack, hat
    ack.append(("Diş genişliği", "%.3g mm" % b["wt"], "b_d = B_g t_s / (B_d k_fe) [P] 6.2.8; t_s = %.3g mm, B_d hedefi %.2f T %s" % (b["ts"], h["Bt"], HEDEF["Bt"][3])))
    ack.append(("Stator boyunduruğu", "%.3g mm" % b["hy"], "h_y = B_g α τ_p / (2 B_y k_fe) [P] 6.2.12; B_y hedefi %.2f T %s" % (h["By"], HEDEF["By"][3])))
    ack.append(("Rotor boyunduruğu", "%.3g mm" % b["hry"], "h_yr = B_g α τ_p / (2 B_yr k_fe,r) [P]; B_yr hedefi %.2f T %s" % (h["Byr"], HEDEF["Byr"][3])))
    ack.append(("Oluktaki iletken", "%d (diş başına %d tur)" % (b["zs"], b["zs"] // 2),
                "K_E = V / ω_anma (boşta devir = anma devri: turun ÜST sınırı); hat EMK'sı = 4 N_ph k_w B_g L r ω [M], k_w = %.3f. Arama bunu aşağı doğru tarar." % kw))
    ack.append(("Oluk derinliği h₂", "%.3g mm" % b["h2"], "Oluk gövdesi alanı = iletken alanı (emaye dahil) / doluluk sınırı %.2f (Sargı başı ve yalıtım sayfasındaki girdin)." % kfill))
    sgn = -1 if out else 1; h2 = round(b["h2"], 2); hy = b["hy"]; hry = b["hry"]
    A.update(lm=lm, wt=round(b["wt"], 2), zs=int(b["zs"]), dw=dw, Hs2=h2, L=round(Lm, 1), Lr=round(Lm, 1), oluk_tipi=A.get("oluk_tipi") if str(A.get("oluk_tipi", "1"))[0] in "12" else "1 - Paralel diş, düz dip")
    rs = r
    if out:
        A.update(Sod=round(2 * rs, 2), Rid=round(2 * (rs + g), 2), Rod=round(2 * (rs + g + lm + hry), 2), Sid=round(2 * (rs - h0 - h1 - h2 - hy), 2))
    else:
        A.update(Sid=round(2 * rs, 2), Rod=round(2 * (rs - g), 2), Rid=round(2 * (rs - g - lm - hry), 2), Sod=round(2 * (rs + h0 + h1 + h2 + hy), 2))
    if min(A["Sid"], A["Rid"]) <= 0: hat.append("İç çap sıfırın altına düştü: dış çapı büyüt ya da paket boyunu uzat.")
    G = geo.geometri(A)
    hat += G["hatalar"]
    return A, ack, hat


def tur_tarama(A, oranlar=(0.55, 0.65, 0.75, 0.85, 1.0)):
    """oluktaki iletken sayısı taraması için tasarımlar (çift sayılar, tekrarsız)"""
    z0 = int(A["zs"]); L = []; gor = set()
    for o in oranlar:
        z = max(2, int(round(z0 * o / 2)) * 2)
        if z not in gor: gor.add(z); B = dict(A); B["zs"] = z; L.append(B)
    return L


# Şu anki tasarımı başka bir dış çapa geometrik olarak benzer biçimde taşır (bütün yarıçap yönündeki ölçüler ve tel çapı aynı oranla).
# Katsayı yok: oran = istenen dış çap / şu anki dış çap. Paket boyu, tur ve damar sayısı değişmez (onları arama bulur).
RADYAL = ("Sod", "Sid", "Rod", "Rid", "Hs0", "Hs1", "Hs2", "Bs0", "Bs1", "Bs2", "wt", "Rs", "lm", "hring", "dw")


def olcekle(A0, D):
    A = dict(A0); D0 = max(float(A["Sod"]), float(A["Rod"])); k = D / D0
    for key in RADYAL:
        if key in A:
            try: A[key] = round(float(A[key]) * k, 3)
            except (TypeError, ValueError): pass
    return A, k, D0


# ---------------------------------------------------------------------------------------------
# SIFIRDAN TASARIM için parametreli kurulum. Tasarım şu sayılarla tanımlanır (hepsi mm, zs tam sayı):
#   Q, P, D (motorun dış çapı), L (paket boyu), g (hava aralığı), lm (mıknatıs), hry (rotor boyunduruğu), hy (stator boyunduruğu), wt (diş), h2 (oluk derinliği), zs (oluktaki iletken)
# Oluk ağzı / omuz ölçüleri (Hs0, Hs1, Bs0) ve malzemeler şu anki tasarımdan alınır. Tel, oluk gövdesini doluluk sınırına (kfill_sin) kadar dolduracak biçimde seçilir:
#   damar sayısı, tel ağızdan geçecek kadar ince kalsın diye (tel ≤ ağzın yarısı, denetimdeki kural) en küçük uygun sayıdır. Katsayı yok; yalnız geometri ve doluluk sınırı.
PARAM = ("Q", "P", "D", "L", "g", "lm", "hry", "hy", "wt", "h2", "zs")


def parametreler(A):
    """bir girdi sözlüğünden parametreler (kur()'un tersi)"""
    G = geo.geometri(A)
    return dict(Q=int(A["Q"]), P=int(A["P"]), D=max(float(A["Sod"]), float(A["Rod"])), L=float(A["L"]), g=G["g"], lm=float(A["lm"]), hry=G["hry"], hy=G["hy"],
                wt=float(A["wt"]) if G["tip"] in (1, 2) else G["wt_hes"], h2=float(A["Hs2"]), zs=int(A["zs"]))


def kur(A0, p):
    """dönüş: (A, hata metni ya da None)"""
    A = dict(A0); out = str(A["pos"]).startswith("D")
    h0, h1, b0 = float(A["Hs0"]), float(A["Hs1"]), float(A["Bs0"])
    D, g, lm, hry, hy, h2 = p["D"], p["g"], p["lm"], p["hry"], p["hy"], p["h2"]
    A.update(Q=int(p["Q"]), P=int(p["P"]), L=round(p["L"], 2), Lr=round(p["L"], 2), lm=round(lm, 3), wt=round(p["wt"], 3), Hs2=round(h2, 3), zs=int(p["zs"]),
             oluk_tipi="1 - Paralel diş, düz dip", omuz="Düz (h₁ boyunca genişlik b₁)", _on_halka=False)
    if out:
        Rod = D; Rid = D - 2 * (lm + hry); Sod = Rid - 2 * g; Sid = Sod - 2 * (h0 + h1 + h2 + hy)
    else:
        Sod = D; Sid = D - 2 * (h0 + h1 + h2 + hy); Rod = Sid - 2 * g; Rid = Rod - 2 * (lm + hry)
    A.update(Sod=round(Sod, 3), Sid=round(Sid, 3), Rod=round(Rod, 3), Rid=round(Rid, 3))
    if min(Sid, Rid) <= 1.0: return A, "iç çap kalmıyor"
    G = geo.geometri(A)
    if G["hatalar"]: return A, G["hatalar"][0]
    if not geo.dizilim(A["Q"], A["P"]): return A, "dengeli sargı yok"
    B1, B2 = G["Bs1"], G["Bs2"]; govde = (B1 + B2) / 2 * h2
    kfill = float(A.get("kfill_sin") or 0.65); wrap = float(A.get("wrap") or 0)
    pay = kfill * govde / int(p["zs"])                     # bir iletkene düşen emayeli alan
    for nstr in range(1, 61):
        dw = math.floor((math.sqrt(4 * pay / (math.pi * nstr)) - wrap) * 100) / 100
        if dw <= b0 / 2: break
    if dw < 0.1: return A, "tel 0,1 mm'nin altına iniyor"
    A.update(nstr=nstr, dw=dw, par=1)
    return A, None


def topolojiler(A0):
    """denenecek oluk/kutup sayıları: şu anki ve yaygın birkaç dengeli seçenek"""
    L = [(int(A0["Q"]), int(A0["P"]))]
    for q, p in ((12, 14), (12, 10), (9, 12), (12, 16), (9, 6), (6, 4), (18, 16)):
        if (q, p) not in L and geo.dizilim(q, p): L.append((q, p))
    return L
