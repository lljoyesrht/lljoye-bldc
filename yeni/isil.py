# -*- coding: utf-8 -*-
"""YAKLAŞIK ısıl model: toplu parametreli, kararlı durum + tek kapasiteli ısınma (tfull).
Düğümler: sargı -> stator demiri -> motorun dış yüzeyi (gövde) -> ortam.  Kaynaklar: P_cu (sargı), P_fe (demir), P_fw (gövde; rulman + rüzgâr).

    T_gövde = T_ortam + (P_cu + P_fe + P_fw) R_taşınım
    T_demir = T_gövde + (P_cu + P_fe) R_geçiş
    T_sargı = T_demir + P_cu R_astar

Sargı sıcaklığı direnç hesabına motor.analiz içinde geri beslenir (denge bulunana kadar yinelenir) ve emaye sınıfıyla karşılaştırılır.
Kaynağı gösterilemeyen hiçbir sayı yok. Kullanılan her değer ve bağıntının kaynağı aşağıda (KAYNAKLAR) ve satır yanında yazılı.

BİLİNEN BASİTLEŞTİRMELER (sonuç bu yüzden "yaklaşık"):
 - Sargının kendi içindeki iletim (bakır + emaye + reçine/hava) yok sayıldı: en sıcak nokta hesaplanan sargı sıcaklığından yüksektir.
 - Demir içindeki iletim ve sargı başlarından doğrudan taşınım yok sayıldı. Dış yüzeyden ışınım hesapta (ε girdisi; açık çanda yok).
 - Dış yüzey: motorun dış çapında, paket boyunda bir silindir + iki uç yüzü; uç yüzlerine de silindirin taşınım katsayısı uygulandı.
 - Dış rotorlu motor: "pervane altında" ve hava hızı verilmişse AÇIK ÇAN (hava statorun üstünden geçer) kabul edilir; yoksa KAPALI ÇAN:
   ısı hava aralığından yalnız iletimle geçer (alt sınır; göbek üzerinden iletim ve içten geçen hava yok sayılır, gerçek motor daha serindir).
 - Hava hızı verilmezse (0) doğal taşınım kullanılır: fanlı / pervane altındaki motor için bu EN KÖTÜ durumdur.
"""
import math

def _v(x, b=2): return (("%." + str(b) + "f") % x).replace(".", ",")

KAYNAKLAR = [
    ("Nomex 410 ısı iletkenliği (kalınlığa göre)", "DuPont / SynFlex 'Nomex 410' teknik veri sayfası (2021), ısıl özellikler tablosu: 50 µm 0,103 ... 760 µm 0,175 W/(m K)."),
    ("Sac - gövde temas aralığı 0,01-0,08 mm, havanın iletkenliği 0,026 W/(m K)",
     "D. Staton, A. Boglietti, A. Cavagnino, 'Solving the more difficult aspects of electric motor thermal analysis in small and medium size industrial induction motors', IEEE Trans. Energy Conversion 20(3), 2005, s. 620-628 (ölçülen sac-gövde arayüz boşlukları)."),
    ("Havanın özellikleri (300, 350, 400 K)", "F. P. Incropera ve ark., Fundamentals of Heat and Mass Transfer, 6. baskı, Wiley 2007, Tablo A.4."),
    ("Doğal taşınım, yatay silindir (Churchill - Chu)", "Incropera 6. baskı, Denklem 9.34."),
    ("Zorlanmış taşınım, silindire dik akış (Churchill - Bernstein)", "Incropera 6. baskı, Denklem 7.54."),
    ("Taşınım katsayısının olağan aralıkları (denetim için)", "Incropera 6. baskı, Tablo 1.1: doğal taşınım, gaz 2-25; zorlanmış, gaz 25-250 W/(m² K)."),
    ("Isınma alt sınırı: tek kapasiteli (toplu) model", "Incropera 6. baskı, Bölüm 5.1-5.2 (toplu ısı sığası yöntemi)."),
    ("Isınma üst sınırı: adyabatik bakır (ΔT = P_cu t / (m c))", "Incropera 6. baskı, Bölüm 1.3 (enerji korunumu); ısı kaybı yok sayıldığı için üst sınır."),
    ("Bakır: yoğunluk 8933 kg/m³, özgül ısı 385 J/(kg K); alüminyum: 2702 kg/m³, 903 J/(kg K)", "Incropera 6. baskı, Tablo A.1 (saf metaller, 300 K)."),
    ("Demirin özgül ısısı 447 J/(kg K)", "Incropera 6. baskı, Tablo A.1 (demir, saf, 300 K). Elektrik sacı için bu değer kullanıldı."),
    ("Işınım: q = ε σ A (Ts⁴ - T∞⁴), σ = 5,67e-8 W/(m² K⁴)", "Incropera 6. baskı, Denklem 1.7 (Stefan - Boltzmann)."),
    ("Yayma katsayısı ε: eloksallı alüminyum 0,82; cilalı alüminyum 0,04; siyah / beyaz boya 0,98 / 0,90", "Incropera 6. baskı, Tablo A.11 (300 K). Varsayılan 0,82; kullanıcı 'emis' girdisiyle değiştirir (0 = ışınım yok)."),
    ("Dönen hava aralığında ısı geçişi: Nu = 2 (Ta < 1700), 0,128 Ta^0,367 (1700-10^4), 0,409 Ta^0,241 (10^4-10^7); h = Nu k / (2 g); Ta = ω² r g³ / ν²",
     "K. M. Becker, J. Kaye, 'Measurements of diabatic flow in an annulus with an inner rotating cylinder', J. Heat Transfer 84(2), 1962, s. 97-105; D. Staton, A. Cavagnino, 'Convection heat transfer and flow calculations suitable for electric machines thermal models', IEEE Trans. Industrial Electronics 55(10), 2008, s. 3509-3516. Dar aralık için geometri katsayısı 1 alındı."),
    ("Emaye ısıl sınıfları 155 / 180 / 200 / 220 C", "IEC 60085 (Elektrik yalıtımı - ısıl değerlendirme ve tanım)."),
]

_NOMEX = [(50, 0.103), (80, 0.114), (130, 0.123), (180, 0.143), (250, 0.139), (380, 0.149), (510, 0.157), (760, 0.175)]   # µm, W/(m K)
_HAVA = [(300.0, 15.89e-6, 26.3e-3, 22.5e-6, 0.707), (350.0, 20.92e-6, 30.0e-3, 29.9e-6, 0.700), (400.0, 26.41e-6, 33.8e-3, 38.3e-6, 0.690)]  # T, ν, k, α, Pr
K_HAVA = 0.026                 # W/(m K), Staton 2005 (arayüz boşluğu dönüşümünde kullanılan değer)
TEMAS_BOSLUK = (0.01e-3, 0.08e-3)   # m, Staton 2005 ölçülen aralık
CP_CU, CP_FE = 385.0, 447.0
G_YER = 9.81
SIGMA_SB = 5.67e-8             # W/(m² K⁴), Incropera Denklem 1.7


def nu_aralik(n_rpm, r_m, g_m, T_C):
    """dönen hava aralığı (Becker - Kaye 1962; Staton - Cavagnino 2008). dönüş: Nu (2 = salt iletim), h = Nu k / (2 g)"""
    nu = _ara(_HAVA, T_C + 273.15)[0]; w = n_rpm * 2 * math.pi / 60; Ta = w * w * r_m * g_m ** 3 / (nu * nu)
    if Ta < 1700: return 2.0, Ta
    if Ta < 1e4: return max(2.0, 0.128 * Ta ** 0.367), Ta
    return 0.409 * Ta ** 0.241, Ta


def _ara(tab, x):
    if x <= tab[0][0]: return tab[0][1:]
    if x >= tab[-1][0]: return tab[-1][1:]
    for a, b in zip(tab, tab[1:]):
        if a[0] <= x <= b[0]:
            u = (x - a[0]) / (b[0] - a[0]); return tuple(p + u * (q - p) for p, q in zip(a[1:], b[1:]))


def k_nomex(kal_mm):
    return _ara(_NOMEX, kal_mm * 1000.0)[0]


def h_dogal(D, Ts, Tinf):
    """yatay silindir, Churchill - Chu (Incropera 9.34). D m, sıcaklıklar C"""
    Tf = (Ts + Tinf) / 2 + 273.15; nu, k, al, Pr = _ara(_HAVA, Tf)
    Ra = G_YER * (1.0 / Tf) * max(Ts - Tinf, 1e-3) * D ** 3 / (nu * al)
    Nu = (0.60 + 0.387 * Ra ** (1 / 6) / (1 + (0.559 / Pr) ** (9 / 16)) ** (8 / 27)) ** 2
    return Nu * k / D


def h_zorlanmis(D, v, Ts, Tinf):
    """silindire dik akış, Churchill - Bernstein (Incropera 7.54)"""
    Tf = (Ts + Tinf) / 2 + 273.15; nu, k, al, Pr = _ara(_HAVA, Tf)
    Re = v * D / nu
    Nu = 0.3 + 0.62 * Re ** 0.5 * Pr ** (1 / 3) / (1 + (0.4 / Pr) ** (2 / 3)) ** 0.25 * (1 + (Re / 282000.0) ** (5 / 8)) ** (4 / 5)
    return Nu * k / D


def hesapla(A, s):
    """dönüş: sözlük. Sıcaklıklar C; 'aralık' olanlar (en düşük, en yüksek) temas boşluğu aralığından gelir."""
    G, W = s["G"], s["W"]
    try:
        Tamb = float(A["Tamb"])
    except (KeyError, TypeError, ValueError):
        return dict(hata="Ortam sıcaklığı (Tamb) girilmemiş: ısıl model çalışmadı.")
    Pcu, Pfe, Pfw = float(s["Pcu"]), float(s["Pfe"]), float(s["Pfw"])
    L = float(A["L"]) / 1000.0; Q = int(A["Q"])
    sog = str(A.get("sogutma", "")); v = float(A.get("hava_hizi") or 0.0)
    D = max(float(A.get("Sod") or 0), float(A.get("Rod") or 0)) / 1000.0
    notlar = []
    # --- 1. oluk astarı: t / (k A); A = Q x oluk gövdesi çevresi x L
    t = float(A.get("liner") or 0) / 1000.0
    h2 = float(A["Hs2"]) / 1000.0; b1, b2 = G["Bs1"] / 1000.0, G["Bs2"] / 1000.0
    cevre = 2 * math.hypot(h2, (b2 - b1) / 2) + b2
    A_astar = Q * cevre * L
    if t > 0:
        k_l = k_nomex(t * 1000.0); R_astar = t / (k_l * A_astar)
        notlar.append("Oluk yalıtımı Nomex 410 kabul edildi (k = %s W/(m K), %s mm)." % (_v(k_l, 3), _v(t * 1000)))
    else:
        k_l = None; R_astar = 0.0; notlar.append("Oluk yalıtımı kalınlığı 0: astar direnci yok.")
    # --- 2. demir -> dış yüzey
    acik_can = bool(G["out"]) and sog.startswith("Pervane") and v > 0
    if acik_can:
        # açık çan: soğutma havası statorun üstünden geçer -> stator yüzeyi doğrudan ortama (gövde düğümü = stator yüzeyi)
        R_gec = (0.0, 0.0); D = 2 * G["rs"] / 1000.0
        notlar.append("Dış rotor, pervane altında: AÇIK ÇAN kabul edildi (hava statorun üstünden geçer; drone motorlarının olağan yapısı). Çan kapalıysa sargı çok daha sıcak olur.")
    elif G["out"]:
        g = G["g"] / 1000.0; A_g = 2 * math.pi * G["rs"] / 1000.0 * L
        Nu_g, Ta_g = nu_aralik(float(s.get("n") or 0), G["rs"] / 1000.0, g, Tamb + 50.0)
        R_gec = (g / (Nu_g / 2.0 * K_HAVA * A_g),) * 2
        notlar.append("Dış rotor, KAPALI ÇAN: ısı statordan rotora hava aralığından geçer; rotorun dönüşü hesaba katıldı (Becker - Kaye: Nu = %s; 2 = salt iletim). Göbek / bağlantı üzerinden iletim ve içten geçen hava yok sayıldı; gerçek motor daha serindir." % _v(Nu_g))
    else:
        A_t = math.pi * float(A["Sod"]) / 1000.0 * L
        R_gec = tuple(b / (K_HAVA * A_t) for b in TEMAS_BOSLUK)
        notlar.append("İç rotor: sac - gövde temas boşluğu 0,01-0,08 mm (Staton 2005); sonuç aralık olarak verilir.")
    # --- 3. dış yüzey -> ortam (sıcaklığa bağlı; yinelemeli)
    if acik_can:
        A_dis = math.pi * D * L + 2 * math.pi * ((D / 2) ** 2 - (G["ry"] / 1000.0) ** 2)   # stator silindiri + iki uç halkası
    else:
        A_dis = math.pi * D * L + 2 * math.pi * D ** 2 / 4
    zorlanmis = (not sog.startswith("Kapalı")) and v > 0
    if not sog.startswith("Kapalı") and v <= 0:
        notlar.append("Hava hızı girilmedi: '%s' seçili olduğu hâlde doğal taşınım (en kötü durum) kullanıldı. Analiz ayarında hava hızını gir." % sog)
    Ptop = Pcu + Pfe + Pfw; Ts = Tamb + 20.0
    try: emis = float(A["emis"]) if A.get("emis") not in (None, "") else 0.82
    except (TypeError, ValueError): emis = 0.82
    emis = min(max(emis, 0.0), 1.0)
    if acik_can: emis = 0.0                                             # stator çanın içinde: ortamı görmez, ışınım sayılmaz
    elif emis > 0: notlar.append("Işınım hesaba katıldı: dış yüzey yayma katsayısı ε = %s (eloksallı / boyalı yüzey 0,8-0,95; çıplak parlak metal 0,05-0,1)." % _v(emis))
    h_isi = 0.0
    for _ in range(200):
        h_tas = h_zorlanmis(D, v, Ts, Tamb) if zorlanmis else h_dogal(D, Ts, Tamb)
        Tk1, Tk2 = Ts + 273.15, Tamb + 273.15; h_isi = emis * SIGMA_SB * (Tk1 * Tk1 + Tk2 * Tk2) * (Tk1 + Tk2)      # ışınımın eşdeğer katsayısı
        h = h_tas + h_isi
        Ts_y = Tamb + Ptop / (h * A_dis)
        if abs(Ts_y - Ts) < 0.01: Ts = Ts_y; break
        Ts = 0.5 * (Ts + Ts_y)
    R_tas = 1.0 / (h * A_dis)
    T_gov = Tamb + Ptop * R_tas
    T_dem = tuple(T_gov + (Pcu + Pfe) * r for r in R_gec)
    T_sar = tuple(x + Pcu * R_astar for x in T_dem)
    # --- ısınma süresi (tek kapasite): C = m_cu c_cu + m_fe c_fe ; τ = C (T_sargı - T_ortam) / P_toplam
    tel = str(A.get("tel", "Bakır")) if A.get("_on_tel") else "Bakır"
    rho_t, cp_t = (2702.0, 903.0) if tel.startswith("Alüm") else (8933.0, CP_CU)        # Incropera Tablo A.1 (alüminyum / bakır, saf, 300 K)
    if "CCA" in tel or "kaplı" in tel: notlar.append("Bakır kaplı alüminyum tel: ısı sığası alüminyum gibi alındı.")
    m_cu = Q * int(A["zs"]) * W["lh"] * W["aw"] * 1e-9 * rho_t
    r_ic, r_dis = sorted((G["rs"], G["ry"])); A_dem = (math.pi * (r_dis ** 2 - r_ic ** 2) - Q * (b1 + b2) / 2 * h2 * 1e6) * 1e-6
    import malzeme as ML
    try: rho_s = float(ML.kayit(s["malzeme"]["sac"])["rho"])                               # kaynaklı katalog yoğunluğu
    except Exception: rho_s = 7870.0                                                          # Incropera Tablo A.1 (demir, saf)
    m_fe = max(A_dem, 0) * L * float(A.get("kfe") or 0.95) * rho_s
    C = m_cu * cp_t + m_fe * CP_FE
    tau = C * (T_sar[1] - Tamb) / max(Ptop, 1e-9)
    tf = float(A.get("tfull") or 0)
    # tfull sonunda sargı: alt sınır = tek kapasiteli model (bütün kütle birlikte ısınır),
    # üst sınır = adyabatik bakır (P_cu yalnız bakırı ısıtır, hiç ısı dışarı çıkmaz; Incropera 1.3 enerji dengesi), kararlı durumla sınırlı.
    if tf > 0 and tau > 0:
        alt = Tamb + (T_sar[0] - Tamb) * (1 - math.exp(-tf / tau))
        ust = min(Tamb + Pcu * tf / max(m_cu * cp_t, 1e-9), T_sar[1])
        T_tf = (alt, max(alt, ust))
    else: T_tf = None
    sinif = None
    for ad, deg in (("155", 155), ("180", 180), ("200", 200), ("220", 220)):
        if str(A.get("emaye", "")).startswith(ad): sinif = deg
    if h_tas < 2 or (zorlanmis and h_tas > 250) or (not zorlanmis and h_tas > 25):
        notlar.append("Taşınım katsayısı %s W/(m² K) Incropera Tablo 1.1'in olağan aralığı dışında: sonuca dikkat." % _v(h_tas, 1))
    return dict(acik_can=acik_can, T_ortam=Tamb, T_govde=T_gov, T_demir=T_dem, T_sargi=T_sar, T_sargi_tfull=T_tf, tfull=tf, tau=tau, h=h, h_tasinim=h_tas, h_isinim=h_isi, emis=emis, A_dis=A_dis,
                R_astar=R_astar, R_gecis=R_gec, R_tasinim=R_tas, k_astar=k_l, zorlanmis=zorlanmis, hava_hizi=v, sinif=sinif,
                m_cu=m_cu, m_fe=m_fe, notlar=notlar, yaklasik=True)
