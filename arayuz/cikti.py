# -*- coding: utf-8 -*-
"""Çıktılar: tasarım föyü (tablo verisi), sargı talimatı, HTML rapor, DXF (lazer kesim), STL (3B baskı / CAD).
İçerik eski programdaki (v3.17 motor_rapor, motor_stl) çıktılarla aynı; değerler yeni sonuç sözlüğünden.
Yeni hesapta olmayan satırlar "—" ve "yeni hesapta henüz yok" notuyla yazılır."""
import base64, datetime, io, json, math, os, struct
import geo

KOK = os.path.dirname(os.path.abspath(__file__))
V = json.load(open(os.path.join(KOK, "veri", "eski_metinler.json"), encoding="utf-8"))
SURUM = "4.0"; GELISTIREN = "Serhat Şakiroğlu"; YOK = None


def sy(x, b=3):
    """Türkçe sayı yazımı"""
    if x is None: return "—"
    if isinstance(x, str): return x
    if isinstance(x, int): return str(x)
    if x != 0 and abs(x) < 1e-3: return ("%.3e" % x).replace(".", ",")
    s = ("%." + str(b) + "f") % x
    if "." in s: s = s.rstrip("0").rstrip(".")
    return s.replace(".", ",")


def ucgen_mi(A): return str(A.get("devre", "Y")).startswith(("Ü", "U", "D", "Δ"))


def sargi_talimati(A, s):
    W = s["W"]; tel = A.get("tel", "Bakır")
    t = "%d tel x %s mm %s teli demet yap. Her dişe %d tur sar. Dizilim (1. dişten itibaren): %s. Büyük harf saat yönünde, küçük harf ters yönde. Aynı fazın dişleri aynı demetle kesmeden art arda sarılır. " % (
        int(A["nstr"]), sy(float(A["dw"])), tel.lower(), W["Nc"], W["dizilim"])
    t += ("Üçgen bağlantı: A fazının bitişi B'nin başlangıcına, B'nin bitişi C'nin başlangıcına, C'nin bitişi A'nın başlangıcına; üç birleşim noktası sürücüye."
          if ucgen_mi(A) else "A, B, C başlangıç uçları sürücüye, bitiş uçları birbirine (yıldız).")
    return t


def foy(A, s, E, femm=None):
    """[(bölüm, [(ad, değer, birim)])] – eski programın föy bölümleri"""
    G, W = s["G"], s["W"]; dis = G["out"]; P, Q = int(A["P"]), int(A["Q"])
    mz = s.get("malzeme", {})
    F = []
    F.append(("MOTOR", [("Motor tipi", "Dış rotorlu" if dis else "İç rotorlu", ""), ("Manyetik yapı", "Yüzey mıknatıslı, radyal", ""),
                        ("Oluk / kutup", "%dN%dP" % (Q, P), ""), ("Besleme gerilimi", sy(float(A["V"])), "V"),
                        ("Analiz koşulu", "%s (%s)" % (A.get("yuk"), str(A.get("kontrol", "")).split(" (")[0]), ""),
                        ("Anma gücü / devri", "%s W / %s rpm" % (sy(float(A["Pr"])), sy(float(A["nr"]), 0)), ""),
                        ("Çalışma devri", sy(s["n"], 0), "rpm"), ("Çalışma momenti", sy(s["T"]), "Nm"), ("Çıkış gücü (mil)", sy(s["Pout"], 1), "W"),
                        ("Elektriksel frekans", sy(E["f_el_Hz"], 1), "Hz")]))
    F.append(("STATOR", [("Dış çap", sy(float(A["Sod"])), "mm"), ("İç çap", sy(float(A["Sid"])), "mm"), ("Paket boyu", sy(float(A["L"])), "mm"),
                         ("Oluk sayısı", "%d" % Q, ""), ("Sac", mz.get("sac") or A.get("sac"), ""), ("Paketleme oranı", sy(float(A.get("kfe") or 0.95)), ""),
                         ("Oluk tipi", A.get("oluk_tipi"), ""), ("h₀ / h₁ / h₂", "%s / %s / %s" % (sy(float(A["Hs0"])), sy(float(A["Hs1"])), sy(float(A["Hs2"]))), "mm"),
                         ("b₀ / b₁ / b₂", "%s / %s / %s" % (sy(float(A["Bs0"])), sy(G["Bs1"]), sy(G["Bs2"])), "mm"),
                         ("Diş genişliği", "%s / %s" % (sy(G["wt1"]), sy(G["wt2"])), "mm"), ("Boyunduruk kalınlığı", sy(G["hy"]), "mm"),
                         ("Oluk alanı (brüt)", sy(E["As_mm2"], 1), "mm²"), ("Oluk doluluk (çıplak bakır / brüt alan)", sy(E["doluluk_yuzde"], 1), "%")]))
    F.append(("ROTOR", [("Dış çap (girdi)", sy(float(A["Rod"])), "mm"), ("İç çap (girdi)", sy(float(A["Rid"])), "mm"), ("Gövde kalınlığı", sy(G["hry"]), "mm"),
                        ("Gövde malzemesi", mz.get("rotor") or A.get("rcelik"), ""), ("Mıknatıs arkası halka", (mz.get("halka") or "(yok)"), ""),
                        ("Hava aralığı", sy(G["g"]), "mm"), ("MOTOR DIŞ ÇAPI", sy(max(float(A["Sod"]), float(A["Rod"]))), "mm")]))
    F.append(("MIKNATIS", [("Sınıf", mz.get("miknatis") or A.get("mag"), ""), ("Kalınlık", sy(G["lm"]), "mm"), ("Kaplama oranı", sy(float(A["emb"])), ""),
                           ("Mıknatıs sayısı", "%d" % P, ""), ("Eğiklik", sy(float(A.get("egiklik") or 0)), "oluk adımı")]))
    F.append(("SARGI", [("Sargı", "diş sargılı (konsantre), çift katman, %s" % ("üçgen" if ucgen_mi(A) else "yıldız"), ""),
                        ("k_d / k_p / k_w", "%s / %s / %s" % (sy(W["kd"]), sy(W["kp"]), sy(W["kw"])), ""), ("Diş başına tur", "%d" % W["Nc"], ""),
                        ("Paralel kol", "%d" % W["par"], ""), ("Tel", "%d tel x %s mm (%s)" % (int(A["nstr"]), sy(float(A["dw"])), A.get("tel", "Bakır")), ""),
                        ("Oluk başına iletken", "%d" % int(A["zs"]), ""), ("Faz başına seri tur", sy(W["Nph"], 0), ""), ("Ortalama tur boyu", sy(2 * W["lh"], 1), "mm"),
                        ("Faz direnci (%s C%s)" % (sy(direnc_sicakligi(A, s)[0], 0), ", ısıl modelden" if direnc_sicakligi(A, s)[1] else ""), sy(s["R1"] * 1000, 2), "mΩ"),
                        ("Hat-hat direnç", sy(E["R_hat"] * 1000, 2), "mΩ"),
                        ("Faz endüktansı (benzetimde, %s)" % (s.get("L_model") or "doymamış"), sy(s["Ls"] * 1e6, 1), "µH")]
                  + ([("Faz endüktansı, doymamış (bilgi)", sy(s["Ls_dogrusal"] * 1e6, 1), "µH")] if s.get("Ls_dogrusal") is not None and s.get("Ls_calisma") is not None else [])
                  + [("Akım yoğunluğu", sy(s["J"], 2), "A/mm²")]))
    F.append(("SÜRÜCÜ (ESC)", [("İletim", A.get("iletim"), ""), ("İlerletme (timing)", sy(float(A.get("lead") or 0)), "el. derece"),
                               ("Transistör / diyot düşümü", "%s / %s" % (sy(float(A.get("Vt") or 0)), sy(float(A.get("Vd") or 0))), "V"),
                               ("MOSFET R_DS(on)", sy(float(A.get("Rds") or 0) * 1000, 1) + " mΩ" if A.get("_on_Rds") else "hesaba katılmadı", "")]))
    F.append(("TAM YÜK PERFORMANSI (çalışma noktası)", [("Çıkış momenti", sy(s["T"]), "Nm"), ("Çıkış gücü", sy(s["Pout"], 1), "W"), ("Bataryadan çekilen güç", sy(s["Pin"], 1), "W"),
                                                        ("Verim", sy(s["eff"], 1), "%"), ("Bataryadan çekilen akım", sy(s["Idc"], 2), "A"), ("Etkin sargı akımı", sy(s["Irms"], 2), "A"),
                                                        ("Bakır kaybı", sy(s["Pcu"], 1), "W"), ("Demir kaybı (k_ü = %s)" % sy(s.get("k_uretim", 1.0), 2), sy(s["Pfe"], 1), "W"), ("Rulman + rüzgâr", sy(s["Pfw"], 1), "W"),
                                                        ("Diyot kaybı", sy(s["Pdi"], 1), "W"), ("Mıknatıs girdap kaybı", "hesaplanmaz", "W"), ("Motor kayıpları", sy(s["Ploss"], 1), "W")]))
    F.append(("BOŞTA VE SABİTLER", [("K_v", sy(E["Kv"], 1), "rpm/V"), ("K_e (hat-hat)", sy(s["KE"], 5), "Vs/rad"), ("K_t (anma)", sy(s["KT"], 5), "Nm/A"),
                                    ("Boşta devir", sy(s["n0"], 0), "rpm"), ("Kilitli rotor momenti / akımı", "%s Nm / %s A" % (sy(s["Tlr"], 2), sy(s["Ilr"], 1)), "")]))
    F.append(("AKI YOĞUNLUKLARI (yüksüz, tepe)", [("Hava aralığı (kutup ortası, stator yüzeyi)", sy(s.get("Bg"), 3) if s.get("Bg") is not None else YOK, "T"),
                                                  ("Mıknatıs çalışma noktası (yüzey ortalaması)", sy(s.get("Bm"), 3) if s.get("Bm") is not None else YOK, "T"),
                                                  ("Diş (en dar kesit)", sy(B_tepe(s, "Bt")[0], 2), "T"), ("Stator boyunduruk", sy(B_tepe(s, "Bsy")[0], 2), "T"),
                                                  ("Rotor arkası", sy(s["Bry"], 2), "T"),
                                                  ("Diş / boyunduruk, eşdeğer devre değeri (ortalama gövde genişliği)", "%s / %s" % (sy(s["Bt"], 2), sy(s["Bsy"], 2)), "T")]))
    F.append(("MIKNATIS ZAYIFLAMA (demanyetizasyon)", miknatis_satirlari(s)))
    I = s.get("isil") or {}
    if I and not I.get("hata"):
        def ar(x):
            if (min(x) if isinstance(x, tuple) else x) > 400: return "> 400 (bu soğutmayla sürekli çalışamaz; model kaba)"
            if isinstance(x, tuple) and x[1] > 400: return "%s – > 400" % sy(x[0], 0)
            return sy(x, 0) if not isinstance(x, tuple) else (sy(x[0], 0) if abs(x[1] - x[0]) < 0.5 else "%s – %s" % (sy(x[0], 0), sy(x[1], 0)))
        dis = bool((s.get("G") or {}).get("out"))
        F.append(("ISINMA (yaklaşık%s)" % (", dış rotor: üst sınır, kötümser" if dis else ""), [("Soğutma", "%s%s" % (A.get("sogutma"), (", hava %s m/s" % sy(I["hava_hizi"])) if I["zorlanmis"] else ", doğal taşınım"), ""),
                                        ("Sargı, sürekli tam yük", ar(I["T_sargi"]), "C"), ("Sargı, %s s tam yük sonrası" % sy(I["tfull"], 0), ar(I["T_sargi_tfull"]) if I["T_sargi_tfull"] else "—", "C"),
                                        ("Dış yüzey", ar(I["T_govde"]), "C"), ("Isınma zaman sabiti", sy(I["tau"], 0), "s"), ("Emaye sınıfı", sy(I["sinif"], 0) if I["sinif"] else "—", "C")]
                  + isil_ek_satirlar(I, sy)
                  + [("▲ Not", n, "") for n in I.get("notlar") or []]))
    else: F.append(("ISINMA", [("Isıl model", (I or {}).get("hata", "sonuç yok"), "")]))
    F.append(("KÜTLE", [("Bakır", sy(E["m_cu"] * 1000 if E["m_cu"] else None, 0), "g"), ("Stator sacı", sy(E["m_st"] * 1000 if E["m_st"] else None, 0), "g"),
                        ("Mıknatıslar", sy(E["m_pm"] * 1000 if E["m_pm"] else None, 0), "g"), ("Rotor kabı", sy(E["m_rt"] * 1000 if E["m_rt"] else None, 0), "g"),
                        ("Toplam (mil, rulman, gövde hariç)", sy(E["m_top"] * 1000 if E["m_top"] else None, 0), "g")]))
    if s.get("uyari"):
        F.append(("HESAP NOTLARI", [("▲ Not %d" % (i + 1), u, "") for i, u in enumerate(s["uyari"])]))
    if femm:
        F.append(("FEMM SONUÇLARI (hakem taraması)", [(a, sy(b, 4), c) for a, b, c in femm]))
    return F


def isil_ek_satirlar(I, bic):
    """Fable 5. tur ısıl sonuçları (föy / rapor): (ad, değer yazısı, birim)"""
    R = []
    if I.get("kacak"): R.append(("▲ Isıl denge", "YOK: sargı 400 C'yi aşıyor; sonuçlar girilen çalışma sıcaklığına göre", ""))
    if I.get("T_direnc") is not None:
        R.append(("Direncin alındığı sargı sıcaklığı", bic(I["T_direnc"], 0) + ("" if I.get("geri_besleme") else " (girilen; geri besleme yok)"), "C"))
    if I.get("yineleme") is not None: R.append(("Sıcaklık - direnç yinelemesi", "%d" % I["yineleme"], "adım"))
    if I.get("h_tasinim") is not None: R.append(("Taşınım katsayısı", bic(I["h_tasinim"], 1), "W/(m² K)"))
    if I.get("h_isinim") is not None: R.append(("Işınım katsayısı (ε = %s)" % bic(I.get("emis", 0), 2), bic(I["h_isinim"], 1), "W/(m² K)"))
    return R


def B_tepe(s, k):
    """diş / stator boyunduruğu için tablo değeri: Fable 5. tur s["Bt_tepe"] / s["Bsy_tepe"] (dalganın tepesi, dişte en dar kesit); yoksa eşdeğer devre değeri"""
    x = s.get(k + "_tepe")
    return (float(x), True) if x is not None else (s[k], False)


def direnc_sicakligi(A, s):
    """faz direncinin alındığı sargı sıcaklığı: ısıl geri besleme çalıştıysa isil["T_direnc"], değilse girilen çalışma sıcaklığı. dönüş (C, hesaplandı_mi)"""
    I = s.get("isil") or {}
    if I.get("geri_besleme") and I.get("T_direnc") is not None: return float(I["T_direnc"]), True
    return float(A["Top"]), False


def L_aciklama(s):
    """benzetimdeki endüktansın açıklaması (s["L_model"])"""
    if str(s.get("L_model", "")).startswith("çalışma"):
        return "Çalışma noktası (doymuş) değer: anma momentindeki akımda, mıknatıs ve akımla doymuş demirle (12 rotor açısı ortalaması)."
    return "Doymamış (doğrusal) değer: demir doymamış kabul edildi (Analiz ayarı → Endüktans modeli)."


def miknatis_satirlari(s):
    """föy / rapor: mıknatıs zayıflama değerleri (motor.analiz_m 'demag'). Durum simge + yazıyla."""
    dm = s.get("demag") or {}
    if not dm: return [("Mıknatıs zayıflama", "hesaplanmadı", "")]
    dz = dm.get("B_dirsek")
    def durum(g): return "—" if g is None else ("✔ güvenli" if g else "✖ kalıcı zayıflama riski")
    R = [("Çalışma akımında en düşük B (hat akımı tepe %s A)" % sy(dm.get("I_calisma"), 1), sy(dm.get("Bmin_calisma"), 3), "T"),
         ("Kilitli rotorda en düşük B (hat akımı tepe %s A)" % sy(dm.get("I_kilit"), 0), sy(dm.get("Bmin_kilit"), 3), "T"),
         ("Dirsek değeri (B_r − μ0 μ_r H_cJ, bu sıcaklıkta)", sy(dz, 3) if dz is not None else "kaynakta H_cJ yok", "T" if dz is not None else ""),
         ("Mıknatıs için güvenli akım sınırı (hat akımı tepe)", sy(dm.get("I_guvenli"), 1) if dm.get("I_guvenli") is not None else "—", "A"),
         ("Durum: çalışmada", durum(dm.get("guvenli_calisma")), ""), ("Durum: kilitli rotorda / kalkışta", durum(dm.get("guvenli_kilit")), "")]
    return R


# ---------------------------------------------------------------- profil (DXF, STL ve rapor resmi için)
def _yay(r, a0, a1, n):
    return [(r * math.sin(a0 + (a1 - a0) * i / n), r * math.cos(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def oluk_noktalari(A, G, phi):
    """oluğun sınırı (sol ağız köşesinden sağ ağız köşesine), mutlak (x, y) mm. phi: oluk ekseninin açısı (y ekseninden saat yönü)"""
    rs, r1, r2, sg = G["rs"], G["r1"], G["r2"], G["sg"]; b0, h0 = float(A["Bs0"]), float(A["Hs0"]); B1, B2 = G["Bs1"], G["Bs2"]
    duz = str(A.get("omuz", "Düz")).startswith("D")
    yan = [(b0 / 2, rs), (b0 / 2, rs + sg * h0)] + ([(B1 / 2, rs + sg * h0)] if duz else []) + [(B1 / 2, r1), (B2 / 2, r2)]
    def p(x, r):
        a = math.asin(max(-1, min(1, x / r))) + phi; return (r * math.sin(a), r * math.cos(a))
    sol = [p(-x, r) for x, r in yan]
    dip = []
    if G["tip"] == 2:
        for i in range(1, 12):
            u = math.pi * (1 - i / 12); dip.append(p(B2 / 2 * math.cos(u), r2 + sg * B2 / 2 * math.sin(u)))
    sag = [p(x, r) for x, r in reversed(yan)]
    return sol + dip + sag


def stator_dilimleri(A, G):
    """her oluk adımı için basit (deliksiz) çokgen: diş ortasından diş ortasına. Dönüş: [(nokta listesi, iç_kenar_mi listesi)]"""
    Q = G["Q"]; ts = 2 * math.pi / Q; rs, ry = G["rs"], G["ry"]; b0 = float(A["Bs0"])
    D = []
    for k in range(Q):
        phi = k * ts; a0, a1 = phi - ts / 2, phi + ts / 2
        ol = oluk_noktalari(A, G, phi)
        ag = math.asin(b0 / 2 / rs)
        cep = _yay(rs, a0, phi - ag, 6) + ol[1:-1] + _yay(rs, phi + ag, a1, 6)          # oluklu kenar (a0 -> a1)
        dis = _yay(ry, a1, a0, 24)                                                    # düz kenar (a1 -> a0)
        pts = cep + dis
        kesim = [False] * len(pts); kesim[len(cep) - 1] = True; kesim[-1] = True     # radyal kesim kenarları (dilimler arası)
        D.append((pts, kesim))
    return D


def rotor_parcalari(A, G):
    """[(katman, halka (r_ic, r_dis) ya da mıknatıs dilimi (r_ic, r_dis, a0, a1))]"""
    P = G["P"]; ra, lm, sg = G["ra"], G["lm"], G["sg"]; emb = float(A["emb"])
    m_ic, m_dis = (ra - lm, ra) if sg > 0 else (ra, ra + lm)
    hr = G.get("hring") or 0.0
    if sg > 0: hl = (m_ic - hr, m_ic) if hr > 0 else None; yb = ((hl or (m_ic,))[0] - G["hry"], (hl or (m_ic,))[0])
    else: hl = (m_dis, m_dis + hr) if hr > 0 else None; yb = ((hl or (0, m_dis))[1], (hl or (0, m_dis))[1] + G["hry"])
    L = [("ROTOR", yb)]
    if hl: L.append(("HALKA", hl))
    tp = 2 * math.pi / P
    for i in range(P):
        c = (i + 0.5) * tp; L.append(("MIKNATIS", (m_ic, m_dis, c - tp * emb / 2, c + tp * emb / 2)))
    return L


# ---------------------------------------------------------------- DXF (R12, mm)
def dxf(yol, A, G):
    """Stator, rotor kabı, halka ve mıknatısları ayrı katmanlarda (mm) yazar."""
    sat = ["0\nSECTION\n2\nHEADER\n9\n$INSUNITS\n70\n4\n0\nENDSEC\n0\nSECTION\n2\nENTITIES"]
    def cizgi(k, a, b): sat.append("0\nLINE\n8\n%s\n10\n%.5f\n20\n%.5f\n30\n0\n11\n%.5f\n21\n%.5f\n31\n0" % (k, a[0], a[1], b[0], b[1]))
    def yay(k, r, d0, d1): sat.append("0\nARC\n8\n%s\n10\n0\n20\n0\n30\n0\n40\n%.5f\n50\n%.5f\n51\n%.5f" % (k, r, d0, d1))
    def daire(k, r): sat.append("0\nCIRCLE\n8\n%s\n10\n0\n20\n0\n30\n0\n40\n%.5f" % (k, r))
    rs, ry = G["rs"], G["ry"]; Q = G["Q"]; ts = 2 * math.pi / Q; b0 = float(A["Bs0"]); ag = math.asin(b0 / 2 / rs)
    daire("STATOR", ry)
    for k in range(Q):
        phi = k * ts; ol = oluk_noktalari(A, G, phi)
        for a, b in zip(ol[:-1], ol[1:]): cizgi("STATOR", a, b)
        # ağızdan bir sonraki oluğun ağzına diş yüzü yayı (DXF açıları x ekseninden, saat tersi, derece)
        d0 = 90 - math.degrees(phi + ts - ag); d1 = 90 - math.degrees(phi + ag)
        yay("STATOR", rs, d0, d1)
    for kat, p in rotor_parcalari(A, G):
        if len(p) == 2:
            for r in p:
                if r > 0: daire(kat, r)
        else:
            r0, r1, a0, a1 = p
            yay(kat, r0, 90 - math.degrees(a1), 90 - math.degrees(a0)); yay(kat, r1, 90 - math.degrees(a1), 90 - math.degrees(a0))
            for a in (a0, a1): cizgi(kat, (r0 * math.sin(a), r0 * math.cos(a)), (r1 * math.sin(a), r1 * math.cos(a)))
    dm = float(A.get("dmil") or 0) if A.get("_on_dmil") else 0.0
    if dm > 0: daire("MIL", dm / 2)
    sat.append("0\nENDSEC\n0\nEOF\n")
    open(yol, "w", encoding="ascii", errors="replace").write("\n".join(sat))


# ---------------------------------------------------------------- STL (ikili, mm)
def _alan(p): return 0.5 * sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))


def _ucgenle(p):
    """kulak kesme; p saat tersi basit çokgen. dönüş: indeks üçlüleri"""
    idx = list(range(len(p))); T = []
    def cr(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    def icinde(q, a, b, c): return cr(a, b, q) > 1e-12 and cr(b, c, q) > 1e-12 and cr(c, a, q) > 1e-12
    guv = 0
    while len(idx) > 3 and guv < 100000:
        guv += 1; n = len(idx); bulundu = False
        for i in range(n):
            i0, i1, i2 = idx[i - 1], idx[i], idx[(i + 1) % n]; a, b, c = p[i0], p[i1], p[i2]
            if cr(a, b, c) <= 1e-12: continue
            if any(icinde(p[j], a, b, c) for j in idx if j not in (i0, i1, i2)): continue
            T.append((i0, i1, i2)); idx.pop(i); bulundu = True; break
        if not bulundu:                                           # dejenere: en küçük açılı köşeyi at
            T.append((idx[-1], idx[0], idx[1])); idx.pop(0)
    if len(idx) == 3: T.append(tuple(idx))
    return T


def _kati(dilimler, h):
    """dilimler: [(nokta listesi, kesim bayrakları)] -> üçgenler (z = 0 ve z = h, yan duvarlar yalnız dış kenarlarda)"""
    U = []
    for p, kes in dilimler:
        p = [(round(x, 6), round(y, 6)) for x, y in p]
        # aynı ardışık noktaları at
        q, kq = [], []
        for i, x in enumerate(p):
            if not q or (abs(x[0] - q[-1][0]) > 1e-9 or abs(x[1] - q[-1][1]) > 1e-9): q.append(x); kq.append(kes[i])
            else: kq[-1] = kq[-1] or kes[i]
        if abs(q[0][0] - q[-1][0]) < 1e-9 and abs(q[0][1] - q[-1][1]) < 1e-9: q.pop(); kq[-2] = kq[-2] or kq[-1]; kq.pop()
        if _alan(q) < 0: q = q[::-1]; kq = kq[-2::-1] + [kq[-1]]
        for a, b, c in _ucgenle(q):
            U.append(((q[a][0], q[a][1], 0), (q[c][0], q[c][1], 0), (q[b][0], q[b][1], 0)))
            U.append(((q[a][0], q[a][1], h), (q[b][0], q[b][1], h), (q[c][0], q[c][1], h)))
        n = len(q)
        for i in range(n):
            if kq[i]: continue                                     # dilimler arası iç yüz: yazılmaz
            a, b = q[i], q[(i + 1) % n]
            U.append(((a[0], a[1], 0), (b[0], b[1], 0), (b[0], b[1], h))); U.append(((a[0], a[1], 0), (b[0], b[1], h), (a[0], a[1], h)))
    return U


def _halka_dilim(r0, r1, a0, a1, n, tam):
    """halka dilimi çokgeni; tam=True ise iki radyal kenar iç kesimdir"""
    dis = _yay(r1, a0, a1, n); ic = _yay(r0, a1, a0, n); p = dis + ic
    k = [False] * len(p)
    if tam: k[len(dis) - 1] = True; k[-1] = True
    return p, k


def _stl_yaz(yol, U, ad):
    with open(yol, "wb") as f:
        f.write(("lljoye BLDC %s" % ad).encode("ascii", "replace")[:80].ljust(80, b" ")); f.write(struct.pack("<I", len(U)))
        for a, b, c in U:
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]; vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx; L = math.sqrt(nx * nx + ny * ny + nz * nz) or 1
            f.write(struct.pack("<12fH", nx / L, ny / L, nz / L, *a, *b, *c, 0))


def stl(klasor, ad, A, G):
    """stator, rotor kabı, (halka), mıknatıslar: ayrı STL dosyaları. dönüş: yazılan dosyalar"""
    os.makedirs(klasor, exist_ok=True); L = float(A["L"]); Lr = float(A.get("Lr") or L); yaz = []
    U = _kati(stator_dilimleri(A, G), L); f = os.path.join(klasor, ad + "_stator.stl"); _stl_yaz(f, U, "stator"); yaz.append(f)
    R, H, M = [], [], []
    for kat, p in rotor_parcalari(A, G):
        if len(p) == 2:
            n = 8; dil = [_halka_dilim(p[0], p[1], 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n, 16, True) for i in range(n)]
            (R if kat == "ROTOR" else H).extend(_kati(dil, Lr))
        else: M.extend(_kati([_halka_dilim(p[0], p[1], p[2], p[3], 12, False)], Lr))
    for ek, U in (("rotor", R), ("halka", H), ("miknatis", M)):
        if U: f = os.path.join(klasor, ad + "_" + ek + ".stl"); _stl_yaz(f, U, ek); yaz.append(f)
    return yaz


# ---------------------------------------------------------------- resimler (rapor için, matplotlib, renk + çizgi tipi + yazı)
def _png(fig):
    b = io.BytesIO(); fig.savefig(b, format="png", dpi=110, bbox_inches="tight"); import matplotlib.pyplot as plt; plt.close(fig)
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def resim_kesit(A, G):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon
    fig, ax = plt.subplots(figsize=(6, 6))
    for p, _ in stator_dilimleri(A, G): ax.add_patch(Polygon(p, closed=True, fc="#b8bcc8", ec="#3a3f4b", lw=0.5))
    for kat, p in rotor_parcalari(A, G):
        if len(p) == 2:
            for i in range(64):
                q, _ = _halka_dilim(p[0], p[1], 2 * math.pi * i / 64, 2 * math.pi * (i + 1) / 64, 2, False)
                ax.add_patch(Polygon(q, closed=True, fc="#9aa0ad" if kat == "ROTOR" else "#7d8597", ec="none"))
        else:
            q, _ = _halka_dilim(p[0], p[1], p[2], p[3], 10, False); ax.add_patch(Polygon(q, closed=True, fc="#6f7fa3", ec="#222", lw=0.4, hatch=None))
    for i, (kat, p) in enumerate([x for x in rotor_parcalari(A, G) if len(x[1]) == 4]):
        if G["P"] <= 40:
            c = (p[2] + p[3]) / 2; r = (p[0] + p[1]) / 2
            ax.text(r * math.sin(c), r * math.cos(c), "N" if i % 2 == 0 else "S", ha="center", va="center", fontsize=7, color="white", fontweight="bold")
    R = max(G["ry"], G["rs"], G["ra"] + G["lm"] + G["hry"] + (G.get("hring") or 0)) * 1.05
    ax.set_xlim(-R, R); ax.set_ylim(-R, R); ax.set_aspect("equal"); ax.axis("off")
    return _png(fig)


def resim_dalga(A, s):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    d = s["dalga"]; th = [x[0] for x in d]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 5.5), sharex=True)
    for j, (ad, st) in enumerate((("A", "-"), ("B", "--"), ("C", ":"))):
        y = [x[1 + j] for x in d]; a1.plot(th, y, st, color="k", lw=1.4, label="Faz " + ad)
        i = int(len(th) * (0.15 + 0.3 * j)); a1.annotate(ad, (th[i], y[i]), xytext=(4, 4), textcoords="offset points", fontweight="bold")
    a1.set_ylabel("Sargı akımı (A)"); a1.legend(loc="upper right", fontsize=8); a1.grid(True, lw=0.3)
    a2.plot(th, [x[4] for x in d], "-", color="k", lw=1.4); a2.set_ylabel("Moment (Nm)"); a2.set_xlabel("Elektriksel açı (derece)"); a2.grid(True, lw=0.3)
    return _png(fig)


def resim_kayip(s):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    ad = ["Bakır", "Demir", "Sürtünme+rüzgâr", "Diyot"]; v = [s["Pcu"], s["Pfe"], s["Pfw"], s["Pdi"]]; tar = ["///", "...", "xx", "\\\\"]
    fig, ax = plt.subplots(figsize=(7, 3))
    for i, (a, x, t) in enumerate(zip(ad, v, tar)):
        ax.barh(i, x, color="white", edgecolor="k", hatch=t); ax.text(x, i, "  %s W" % sy(x, 1), va="center")
    ax.set_yticks(range(4)); ax.set_yticklabels(ad); ax.set_xlabel("W"); ax.invert_yaxis(); ax.grid(True, axis="x", lw=0.3)
    return _png(fig)


def resim_hiz(egri):
    """egri: [(Pr, sonuç)] devir-moment taraması"""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    n = [x["n"] for x in egri]; fig, a1 = plt.subplots(figsize=(9, 4)); a2 = a1.twinx()
    a1.plot(n, [x["T"] for x in egri], "-o", color="k", label="Moment (Nm)"); a2.plot(n, [x["eff"] for x in egri], "--s", color="k", label="Verim (%)")
    a1.set_xlabel("Devir (rpm)"); a1.set_ylabel("Moment (Nm)  — düz çizgi, daire"); a2.set_ylabel("Verim (%)  - - kesik çizgi, kare"); a1.grid(True, lw=0.3)
    return _png(fig)


def _logo64():
    f = os.path.join(KOK, "veri", "lljoye_logo_orta.png")
    return "data:image/png;base64," + base64.b64encode(open(f, "rb").read()).decode() if os.path.exists(f) else ""


def html_rapor(yol, ad, A, s, E, kontroller, ornek=None, egri=None, femm=None, perf=None):
    """eski programın HTML raporu ile aynı bölümler"""
    import alanlar as AL
    st = ("<style>body{font-family:Segoe UI,Arial,sans-serif;max-width:1000px;margin:24px auto;color:#111}h1{margin:0}h2{border-bottom:2px solid #333;padding-bottom:3px;margin-top:28px}"
          "table{border-collapse:collapse;width:100%}td{border-bottom:1px solid #ddd;padding:3px 6px;vertical-align:top}.k{color:#555;font-size:90%}.bas{display:flex;gap:16px;align-items:center}"
          "img.g{max-width:100%}</style>")
    h = ['<!doctype html><html><head><meta charset="utf-8"><title>%s - tasarım raporu</title>%s</head><body>' % (ad, st)]
    h.append('<div class="bas"><img src="%s" width="90"><div><h1>%s</h1><div>BLDC motor tasarım raporu - %s</div><div class="k">lljoye BLDC Motor Tasarım v%s - Geliştiren: %s - <i>%s</i></div></div></div>'
             % (_logo64(), ad, datetime.datetime.now().strftime("%d.%m.%Y %H:%M"), SURUM, GELISTIREN, V["SLOGAN"]))
    h.append("<h2>Motor kesiti</h2><img class='g' style='width:60%%' src='%s'>" % resim_kesit(A, s["G"]))
    h.append("<h2>Sargı talimatı</h2><p>%s</p>" % sargi_talimati(A, s))
    h.append("<h2>Girdiler</h2><table>")
    for dug in V["DUGUMLER"]:
        h.append("<tr><td colspan=2 style='background:#eee'><b>%s</b></td></tr>" % dug[1])
        for a in AL.alanlar(dug[0]):
            v = A.get(a["k"], a["v"]); vs = sy(float(v)) if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)
            if a["ek"] and not A.get("_on_" + a["k"]):
                h.append("<tr><td>%s <span class='k'>%s</span></td><td><span class='k'>hesaba katılmadı: %s %s</span></td></tr>" % (a["ad"], a["sembol"], vs, a["b"]))
            else: h.append("<tr><td>%s <span class='k'>%s</span></td><td><b>%s</b> %s</td></tr>" % (a["ad"], a["sembol"], vs, a["b"]))
    if ornek: h.append("<tr><td colspan=2><i>Örnek motor: %s</i></td></tr>" % ornek["ad"])
    h.append("</table>")
    if ornek and ornek.get("satirlar"):
        h.append("<h2>Yayımlanmış sonuçlarla karşılaştırma: %s</h2><p class='k'>%s<br>Kaynak: %s</p><table>" % (ornek["ad"], ornek.get("not_", ""), ornek.get("kaynak", "")))
        h.append("<tr><td><b>Büyüklük</b></td><td><b>Yayımlanmış</b></td><td><b>FEMM</b></td><td><b>Bu program</b></td></tr>")
        for a, y, f, p, b in ornek["satirlar"]:
            h.append("<tr><td>%s (%s)</td><td>%s</td><td>%s</td><td><b>%s</b></td></tr>" % (a, b, sy(y, 4), sy(f, 4), sy(p, 4)))
        h.append("</table>")
    for bol, sat in foy(A, s, E, femm):
        h.append("<h2>%s</h2><table>" % bol)
        for a, d, b in sat: h.append("<tr><td>%s</td><td><b>%s</b> %s</td></tr>" % (a, d if d is not None else "—", b))
        h.append("</table>")
    h.append("<h2>Kontroller</h2><table>")
    for d, a, y in kontroller: h.append("<tr><td><b>%s %s</b> - %s</td><td>%s</td></tr>" % ({"İYİ": "✔", "UYARI": "▲", "HATA": "✖"}.get(d, "●"), d, a, y))
    h.append("</table>")
    import grafikler as GR
    if GR.var_mi(s):
        try:
            h.append("<h2>Zıt EMK dalgası</h2><img class='g' src='%s'>" % GR.png(GR.emk(s, ucgen_mi(A))[0]))
            h.append("<h2>Hava aralığı akı yoğunluğu</h2><img class='g' src='%s'>" % GR.png(GR.hava_araligi(s)[0]))
        except Exception as e: h.append("<p class='k'>Dalga grafikleri çizilemedi: %s</p>" % e)
    if perf and perf.get("noktalar"):
        try: h.append("<h2>Performans (0 devirden boşta devre, tam gerilim)</h2><img class='g' src='%s'>" % GR.png(GR.performans(s, perf)[0], boy=(10, 7)))
        except Exception as e: h.append("<p class='k'>Performans grafiği çizilemedi: %s</p>" % e)
    if egri: h.append("<h2>Hıza göre (yük taraması, tam gerilim)</h2><img class='g' src='%s'>" % resim_hiz(egri))
    h.append("<h2>Dalga şekilleri</h2><img class='g' src='%s'>" % resim_dalga(A, s))
    h.append("<h2>Kayıplar</h2><img class='g' src='%s'>" % resim_kayip(s))
    h.append("<p class='k'>Bu rapor lljoye BLDC Motor Tasarım programı ile oluşturuldu. Geliştiren: %s. Kayıp değerleri katalog verisine dayanır; "
             "ısıl model yaklaşıktır, rotor kayıpları bu sürümde yoktur. Üretimden önce ölçümle doğrulanmalıdır.</p></body></html>" % GELISTIREN)
    open(yol, "w", encoding="utf-8").write("\n".join(h))
