# -*- coding: utf-8 -*-
"""Bütün hesabı birleştirir: analiz_m(m) -> sonuç sözlüğü (eski programın R.ans anahtarlarıyla uyumlu olanlar aynı adda).
m: motor kaydı (E girdi, G geometri, W sargı, Br, mur, bh, ucgen) – hakem/set.json biçimi. (Girdi sözlüğünden m kurmak: geo.py + malzeme.py; malzeme.py yazılınca analiz(A) eklenecek.)"""
import math, json, re
from devre import coz
from enduktans import Lfaz
from surus import benzet, bosta_devir, calisma_noktasi
from kayip import SacModeli, demir_kaybi, aki_dalgalari

_COGENT = None
def sac_modeli(ad):
    """malzeme adından katalog kayıp modeli (yalnız kaynaklı veri; bulunamazsa None)"""
    global _COGENT
    if _COGENT is None:
        import os
        _COGENT = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "malzeme", "cogent.json")))
    k = re.match(r"\s*(M\d+-\d+A)", str(ad))
    return SacModeli(_COGENT[k.group(1)], k.group(1)) if k and k.group(1) in _COGENT else None

def L_calisma_noktasi(m, I, n_aci=12):
    """Çalışma noktası (doymuş) faz endüktansı L - M (H): mıknatıslar yerinde, iki faz I akımı taşırken (a: +I, b: -I) akı halkalanmasındaki
    değişim / akım, rotor açısı üzerinden ortalama. Demirin mıknatıs ve akımla doyması içinde. I: sargı akımı (A)."""
    I = max(float(I), 1e-3); a = coz(m, akim=(0, 0, 0), n_aci=n_aci); b = coz(m, akim=(I, -I, 0), n_aci=n_aci); n = len(a["acilar"])
    return sum((b["lam"][0][k] - a["lam"][0][k]) - (b["lam"][1][k] - a["lam"][1][k]) for k in range(n)) / (2 * I * n)

def enduktans_sec(m, r0):
    """Sürüş benzetiminde kullanılacak faz endüktansı. dönüş: (Ls, Ls_dogrusal, Ls_calisma ya da None, model adı)
    Varsayılan: çalışma noktası (anma momentindeki akımda, doymuş). E["L_model"] "Doymamış" ile başlarsa doğrusal (mıknatıssız, doymamış) değer kullanılır."""
    E = m["E"]; L0 = Lfaz(m)
    if str(E.get("L_model", "")).lower().startswith("doymam"): return L0, L0, None, "doymamış"
    try:
        Tanma = float(E["Pr"]) / (float(E["nr"]) * 2 * math.pi / 60); I = Tanma / max(r0["KE"], 1e-12) * ((2.0 / 3.0) if m["ucgen"] else 1.0)
        Lc = L_calisma_noktasi(m, I)
        if not (Lc > 0): raise ValueError
        return Lc, L0, Lc, "çalışma noktası"
    except Exception:
        return L0, L0, None, "doymamış"

def analiz_m(m, sac=None, uretim=1.0, L_calisma=None, r0=None, L_hazir=None):
    E, G, W = m["E"], m["G"], m["W"]; p = int(E["P"]) // 2; ucgen = m["ucgen"]; V = float(E["V"])
    r0 = r0 or coz(m); lam = r0["lam"]
    if L_calisma: L_hazir = (L_calisma, Lfaz(m), L_calisma, "verilen")
    Ls, Ls0, Lsc, Lmod = L_hazir or enduktans_sec(m, r0)
    R = W["R1"]                                                            # faz (sargı) direnci
    sac = sac or sac_modeli(E.get("sac", ""))
    nref = float(E.get("nref") or E["nr"]); Ps = float(E.get("Psurt") or 0); Pr_ = float(E.get("Pruz") or 0)
    def Pfw(n): return Ps * (n / nref) + Pr_ * (n / nref) ** 3
    def Pfe(n): return demir_kaybi(m, r0, n, sac, uretim)["Pfe"] if sac else 0.0
    def Tk(n): return (Pfe(n) + Pfw(n)) / max(n * 2 * math.pi / 60, 1e-6)
    kw = dict(ucgen=ucgen, Vd=float(E.get("Vd") or 0.7), Vt=float(E.get("Vt") or 0), Rds=(float(E.get("Rds") or 0) if E.get("_on_Rds") else 0.0), ilerletme=float(E.get("lead") or 0))
    wr = float(E["nr"]) * 2 * math.pi / 60; Tyuk = float(E["Pr"]) / wr
    yuk = str(E.get("yuk", "Sabit moment"))
    nr_ = float(E["nr"]); sabit_devir = yuk.startswith("Sabit d")
    if yuk.startswith("Fan") or "kare" in yuk: Ty = lambda n: Tyuk * (n / nr_) ** 2                 # fan: moment devrin karesiyle
    elif yuk.startswith("Do"): Ty = lambda n: Tyuk * (n / nr_)                                       # doğrusal: moment devirle orantılı
    elif yuk.startswith("Sabit g"): Ty = lambda n: float(E["Pr"]) / max(n * 2 * math.pi / 60, 1e-6)  # sabit güç: moment = güç / devir
    else: Ty = Tyuk                                                                                  # sabit moment
    if sabit_devir:                                                                                  # devir sabit (anma devri); moment motorun verdiği
        op = benzet(lam, p, R, Ls, V, nr_, **kw); op["T_mil"] = op["T"] - Tk(nr_)
    else:
        op = calisma_noktasi(lam, p, R, Ls, V, Ty, Tk, **kw)
    n0 = bosta_devir(lam, p, V, ucgen, Vt=kw["Vt"])
    if op.get("kalkamaz"): return dict(hata="Motor bu yükü kaldıramıyor.", KE=r0["KE"], n0=n0)
    n = op["n"]; w = n * 2 * math.pi / 60; pfe = Pfe(n); pfw = Pfw(n); Pout = op["T_mil"] * w; Pin = op["Pin"]
    kilit = benzet(lam, p, R, Ls, V, 1.0, **kw)
    # --- grafikler için dalgalar (yüksüz; elektriksel açıya göre)
    from surus import yildiz_esdegeri
    nl = len(lam[0]); adl = 360.0 / nl; aci_ = [i * adl for i in range(nl)]; dth_ = math.radians(adl)
    turev = lambda v: [(v[(i + 1) % nl] - v[i - 1]) / (2 * dth_) * p for i in range(nl)]            # V / (rad/s mekanik)
    lamY = yildiz_esdegeri(lam, 1.0, 1.0, ucgen)[0]; hat_ = [lamY[0][i] - lamY[1][i] for i in range(nl)]
    Bn_ = r0.get("Bn") or {}; ks0 = r0["ksat"]
    bg_aci = [i * 2.0 for i in range(181)]                                                           # iki kutup adımı (360 el. derece), 2 derece adım
    bg = [ks0 * sum(b * math.cos(n_ * math.radians(a_)) for n_, b in Bn_.items()) for a_ in bg_aci]
    try: ad_ = aki_dalgalari(m, r0)
    except Exception: ad_ = dict(aci=[], B_dis=[], B_boy=[])
    dalgalar = dict(aci=aci_, aki_faz=[list(v) for v in lam], emk_faz=[turev(v) for v in lam], emk_hat=turev(hat_),
                    Bg_aci=bg_aci, Bg=bg, B_aci=ad_["aci"], B_dis=ad_["B_dis"], B_boy=ad_["B_boy"],
                    aciklama="aki_faz: sargı akı halkalanması (Wb); emk_faz / emk_hat: 1 rad/s (mekanik) başına zıt EMK (V s/rad), eğiklik dahil; "
                             "Bg: oluksuz hava aralığı akı yoğunluğu x doyma katsayısı (T), stator yüzeyinde, mıknatıs ortası 0 derecede; B_dis: diş gövdesinin en dar yeri; B_boy: stator boyunduruğu (T)")
    # --- hava aralığı ve mıknatıs akı yoğunlukları, mıknatıs zayıflama (demanyetizasyon) denetimi
    MU0_ = 4e-7 * math.pi; ks_ = r0["ksat"]; kc_ = r0["kc"]; mur_ = m["mur"]
    Bg = r0["Bpk"] * ks_                                   # kutup ortasında, stator yüzeyinde (oluksuz alan x doyma katsayısı)
    Bm = r0["Bkut"] * r0["km"]                             # mıknatıs yüzeyinde ortalama (kaçak dahil mıknatıs akısı)
    def zayiflama(I_tepe):
        # Bir dişin bobin MMK'sı (Nc I / paralel kol) mıknatısa karşı geldiğinde mıknatıstaki akı yoğunluğu düşüşü: mu0 F / (kc g + lm / mur)
        dB = MU0_ * (W["Nc"] * I_tepe / W["par"]) / ((kc_ * G["g"] + G["lm"] / mur_) / 1000); return Bm - dB
    Hcj = m.get("Hcj"); B_diz = (m["Br"] - MU0_ * mur_ * Hcj) if Hcj else None      # doğrusal bölgenin sonu (dirsek): H = Hcj'de B
    Isargi_tepe = lambda Ihat: Ihat / (math.sqrt(3) if ucgen else 1.0)
    Bmin_c = zayiflama(Isargi_tepe(op["Ipk"])); Bmin_k = zayiflama(Isargi_tepe(kilit["Ipk"]))
    # mıknatısın dirseğe indiği hat akımı tepe değeri (sürücünün akım sınırı bunun altında olmalı)
    I_guv = (None if B_diz is None else max(0.0, (Bm - B_diz) * ((kc_ * G["g"] + G["lm"] / mur_) / 1000) / (MU0_ * W["Nc"] / W["par"])) * (math.sqrt(3) if ucgen else 1.0))
    demag = dict(Bm=Bm, Bmin_calisma=Bmin_c, Bmin_kilit=Bmin_k, B_dirsek=B_diz, I_kilit=kilit["Ipk"], I_calisma=op["Ipk"], I_guvenli=I_guv,
                 guvenli_calisma=(None if B_diz is None else Bmin_c > B_diz), guvenli_kilit=(None if B_diz is None else Bmin_k > B_diz))
    return dict(n=n, n0=n0, T=op["T_mil"], Tem=op["T"], Irms=op["Irms_sargi"], Ihat=op["Irms"], Idc=op["Idc"], Ipk=op["Ipk"], Pcu=op["Pcu"], Pfe=pfe, Pfw=pfw, Pdi=op["Pdi"],
                Pout=Pout, Pin=Pin, Ploss=Pin - Pout, eff=100 * Pout / Pin if Pin > 0 else 0.0, KE=r0["KE"], KE0=r0.get("KE0", r0["KE"]), KT=op["T"] / max(op["Idc"], 1e-9),
                R1=R, R20=W["R20"], Ls=Ls, Ls_dogrusal=Ls0, Ls_calisma=Lsc, L_model=Lmod, _r0=r0, Tlr=kilit["T"], Ilr=kilit["Idc"], Bg=Bg, Bm=Bm, demag=demag, dalgalar=dalgalar, Bt=r0["Bt"], Bsy=r0["Bsy"], Bry=r0["Bry"], ksat=r0["ksat"],
                Bt_tepe=(max(abs(x) for x in ad_["B_dis"]) if ad_["B_dis"] else None), Bsy_tepe=(max(abs(x) for x in ad_["B_boy"]) if ad_["B_boy"] else None),
                J=op["Irms_sargi"] / W["aw"], sac=(sac.ad if sac else None), dalga=op["dalga"])

def kayit_kur(A):
    """Girdi sözlüğünden (eski programın anahtarları) hesap kaydı m. Malzemeler kaynaklı kütüphaneden (malzeme.py). dönüş: (m, hatalar)"""
    import geo, malzeme as ML
    G = geo.geometri(A); hat = list(G["hatalar"]); W = geo.sargi(A, G)
    if not W.get("dengeli"): hat.append("Bu oluk/kutup sayısıyla dengeli üç fazlı, dişe sarılı sargı kurulamıyor.")
    def bul(ad, ne):
        if "manyetik de" in str(ad).lower() or str(ad).strip().upper().startswith(("PLA", "ABS", "PETG", "ALÜMİNYUM", "ALUMINYUM")): return "NM"     # manyetik olmayan gövde
        k = ML.eski_addan(ad)
        if k is None: hat.append("%s malzemesi kütüphanede yok: %s" % (ne, ad))
        return k
    ks = bul(A.get("sac"), "Stator sacı"); kd = bul(A.get("dismat"), "Diş") if A.get("_on_dismat") else None
    kr = bul(A.get("rcelik"), "Rotor"); halka = bool(A.get("_on_halka")) and str(A.get("halka", "(yok)")) != "(yok)"
    kh = bul(A.get("halka"), "Rotor halkası") if halka else None; km = bul(A.get("mag"), "Mıknatıs")
    if kr == "NM" and not kh: hat.append("Rotor gövdesi manyetik değil ve çelik halka yok: mıknatısların arkasında akı yolu yok.")
    if ks == "NM" or km == "NM" or kd == "NM" or kh == "NM": hat.append("Stator sacı, diş, halka ve mıknatıs manyetik bir malzeme olmalı. Bu program demir çekirdekli (sac paketli) stator hesaplar; plastik, yani demirsiz stator bu sürümde yok.")
    if hat: return None, hat
    Tm = float(A.get("Tmik") or A.get("Top") or 20.0); Br, mur, Hcj, mk = ML.miknatis(km, Tm)
    if A.get("_on_mag_br") and float(A.get("mag_br") or 0) > 0: Br = float(A["mag_br"])
    if A.get("_on_mag_mur") and float(A.get("mag_mur") or 0) > 0: mur = float(A["mag_mur"])
    egri = lambda k: [list(x) for x in ML.bh(k)[0]] if (k and k != "NM") else None
    rs_ = ML.kayit(ks)
    m = dict(E=dict(A), G=G, W=W, Br=Br, mur=mur, Hcj=Hcj, ucgen=str(A.get("devre", "Y")).startswith(("Ü", "U", "D", "Δ")), kfe=float(A.get("kfe") or 0.95), kfe_r=float(A.get("kfe_r") or 1.0),
             bh=dict(sac=egri(ks), dis=egri(kd), rc=(egri(kr) if _manyetik(kr) else None), hl=egri(kh)),
             malzeme=dict(sac=ks, dis=kd, rotor=kr, halka=kh, miknatis=km), sac_ham=(rs_.get("ham") if (rs_.get("ham") and rs_["ham"].get("kayip")) else None))
    return m, []

def _manyetik(k):
    import malzeme as ML
    return k != "NM" and ML.kayit(k)["tur"] in ("sac", "celik")

def analiz(A, uretim=None):
    """Arayüzün çağıracağı tek işlev. dönüş: sonuç sözlüğü; hata varsa {"hatalar": [...]}"""
    m, hat = kayit_kur(A)
    if hat: return dict(hatalar=hat)
    # Üretim katsayısı: katalog kaybı düz, gerilimsiz şeritte ölçülür (Epstein). Kesilmiş, istiflenmiş, preslenmiş pakette kayıp daha yüksektir.
    # Girdi A["k_uretim"] (varsayılan 1,5; yayımlanmış tasarım föyleri katalog değerinin yaklaşık 1,7-2,5 katını veriyor). 1 = salt katalog.
    if uretim is None: uretim = float(A.get("k_uretim") or 1.5)
    sac = SacModeli(m["sac_ham"], m["malzeme"]["sac"]) if m["sac_ham"] else None
    s = analiz_m(m, sac=sac, uretim=uretim); r0 = s.pop("_r0", None)
    isil_acik = bool(A.get("_on_sicak")) and str(A.get("sicak", "")).startswith("Hesap")
    isil_s = None
    if "n" in s and isil_acik:
        # Sıcaklığın dirence geri beslenmesi: sargı sıcaklığı (ısıl modelin üst sınırı) -> bakır direnci -> kayıplar -> yeniden sıcaklık; denge bulunana kadar.
        # Mıknatıs sıcaklığı geri beslenmez (kullanıcının girdiği değer kalır). Alan çözümü ve endüktans yinelenmez (dirençten bağımsız).
        import isil
        W = m["W"]; alfa = 0.00393 if W["sigma"] > 45 else 0.00403; Lh = (s["Ls"], s["Ls_dogrusal"], s["Ls_calisma"], s["L_model"]); Tw = float(A.get("Top", 20)); son = s; kacak = False; k = 0
        try:
            for k in range(1, 13):
                son["G"] = m["G"]; son["W"] = W; son["malzeme"] = m["malzeme"]
                isil_s = isil.hesapla(A, son)
                if isil_s.get("hata"): break
                Ty = float(isil_s["T_sargi"][1])
                if Ty > 400.0: kacak = True; break
                if abs(Ty - Tw) < 0.5: break
                Tw = Ty if k < 4 else 0.5 * (Tw + Ty); W["R1"] = W["R20"] * (1 + alfa * (Tw - 20))
                y = analiz_m(m, sac=sac, uretim=uretim, r0=r0, L_hazir=Lh); y.pop("_r0", None)
                if "n" not in y: kacak = True; break
                son = y
            if kacak:                                                   # denge yok: girilen çalışma sıcaklığındaki sonuç korunur, ısıl sonuç o duruma aittir
                W["R1"] = W["R20"] * (1 + alfa * (float(A.get("Top", 20)) - 20)); Tw = float(A.get("Top", 20))
                s["G"] = m["G"]; s["W"] = W; s["malzeme"] = m["malzeme"]; isil_s = isil.hesapla(A, s)
            else: s = son
            if not isil_s.get("hata"):
                isil_s["geri_besleme"] = True; isil_s["yineleme"] = k; isil_s["T_direnc"] = Tw; isil_s["kacak"] = kacak
                isil_s["geri_besleme"] = not kacak
                if kacak: isil_s["notlar"].append("ISIL DENGE YOK: bu ısıl modelle sargı sıcaklığı 400 C'yi aşıyor (ısındıkça direnç ve kayıp da artıyor). Performans sonuçları girilen çalışma sıcaklığına (%.0f C) göre verildi. Model kötümserdir (özellikle dış rotorda: gövdeye / kola iletim ve motorun içinden geçen hava sayılmaz); yine de bu yükün sürekli taşınabildiğini ölçerek doğrula." % Tw)
                else: isil_s["notlar"].append("Sargı direnci, hesaplanan sargı sıcaklığında (%.0f C, üst sınır) alındı; girilen çalışma sıcaklığı kullanılmadı. Mıknatıs sıcaklığı girilen değerde kaldı." % Tw)
        except Exception as e: isil_s = dict(hata="Isıl model çalışmadı: %s" % e)
    s["k_uretim"] = uretim; s["malzeme"] = m["malzeme"]; s["G"] = m["G"]; s["W"] = m["W"]
    s["uyari"] = []
    if isil_s and isil_s.get("kacak"): s["uyari"].append("Isıl model dengeye gelmedi (sargı 400 C üstü): sonuçlar girilen çalışma sıcaklığına göredir. Isıl model kötümserdir; ayrıntı Isıl bölümünde.")
    if sac is None: s["uyari"].append("Stator sacı için kayıp tablosu yok: demir kaybı hesaplanmadı.")
    import malzeme as ML
    for anahtar in ("sac", "dismat", "rcelik", "halka"):
        e = ML.esdeger(A.get(anahtar, "")) if str(A.get(anahtar, "")) not in ML._yukle() else None
        yazi = ("Kütüphanede bu kalitenin tablosu yok. " + e[1] + " verisi kullanıldı.") if e else None
        if yazi and yazi not in s["uyari"]: s["uyari"].append(yazi)
    # Isıl model (yaklaşık): yeni/isil.py. Yalnız kullanıcı "sıcaklığı hesapla" seçeneğini açtıysa çalışır; açıkken sargı sıcaklığı dirence geri beslenir.
    if "n" in s:
        s["isil"] = isil_s if isil_acik else dict(hata="Isıl model kapalı. Açmak için: Analiz ayarı sayfasında sıcaklık seçeneğini 'Hesapla' yap ve hava hızını gir.")
    return s

def tarama(A, n_nokta=25, oran_en_az=0.1, oran_en_cok=2.0, uretim=None):
    """Devir - moment - akım - verim eğrisi (tam gerilim). Alan çözümü BİR kez yapılır; yalnız sürüş benzetimi her yük için yinelenir (nokta başına ~0,3-1 s).
    Yük momenti anma momentinin oran_en_az … oran_en_cok katı arasında n_nokta eşit adımda değiştirilir (sabit moment yükü olarak).
    dönüş: {"noktalar": [ {n, T, Idc, Irms, Pout, Pin, eff, Pcu, Pfe} ... ] (devre göre artan), "n0": boşta devir} ya da {"hatalar": [...]}"""
    mk, hat = kayit_kur(A)
    if hat: return dict(hatalar=hat)
    if uretim is None: uretim = float(A.get("k_uretim") or 1.5)
    sac = SacModeli(mk["sac_ham"], mk["malzeme"]["sac"]) if mk["sac_ham"] else None
    E, W = mk["E"], mk["W"]; p = int(E["P"]) // 2; V = float(E["V"]); r0 = coz(mk); lam = r0["lam"]; R = W["R1"]; Ls = enduktans_sec(mk, r0)[0]
    nref = float(E.get("nref") or E["nr"]); Ps = float(E.get("Psurt") or 0); Pr_ = float(E.get("Pruz") or 0)
    Pfw = lambda n: Ps * (n / nref) + Pr_ * (n / nref) ** 3
    Pfe = lambda n: demir_kaybi(mk, r0, n, sac, uretim)["Pfe"] if sac else 0.0
    Tk = lambda n: (Pfe(n) + Pfw(n)) / max(n * 2 * math.pi / 60, 1e-6)
    kw = dict(ucgen=mk["ucgen"], Vd=float(E.get("Vd") or 0.7), Vt=float(E.get("Vt") or 0), Rds=(float(E.get("Rds") or 0) if E.get("_on_Rds") else 0.0), ilerletme=float(E.get("lead") or 0))
    Tanma = float(E["Pr"]) / (float(E["nr"]) * 2 * math.pi / 60); N = []
    for i in range(int(n_nokta)):
        Ty = Tanma * (oran_en_az + (oran_en_cok - oran_en_az) * i / max(int(n_nokta) - 1, 1))
        op = calisma_noktasi(lam, p, R, Ls, V, Ty, Tk, **kw)
        if op.get("kalkamaz"): continue
        n = op["n"]; w = n * 2 * math.pi / 60; Pout = op["T_mil"] * w
        N.append(dict(n=n, T=op["T_mil"], Idc=op["Idc"], Irms=op["Irms_sargi"], Pout=Pout, Pin=op["Pin"], eff=(100 * Pout / op["Pin"] if op["Pin"] > 0 else 0.0), Pcu=op["Pcu"], Pfe=Pfe(n)))
    N.sort(key=lambda d: d["n"])
    return dict(noktalar=N, n0=bosta_devir(lam, p, V, mk["ucgen"], Vt=kw["Vt"]))

def tarama_devir(A, n_nokta=40, uretim=None):
    """Tam gerilimde, kilitli rotordan boşta devre kadar DEVRE göre eğriler (eski programdaki 'performans' grafikleri). Her devirde doğrudan benzetim (kök arama yok).
    dönüş: {"noktalar": [{n, Tem, T (mil), Idc, Irms, Pin, Pout, eff, Pcu, Pfe, Pfw, Pdi}], "n0"}"""
    mk, hat = kayit_kur(A)
    if hat: return dict(hatalar=hat)
    if uretim is None: uretim = float(A.get("k_uretim") or 1.5)
    sac = SacModeli(mk["sac_ham"], mk["malzeme"]["sac"]) if mk["sac_ham"] else None
    E, W = mk["E"], mk["W"]; p = int(E["P"]) // 2; V = float(E["V"]); r0 = coz(mk); lam = r0["lam"]; R = W["R1"]; Ls = enduktans_sec(mk, r0)[0]
    nref = float(E.get("nref") or E["nr"]); Ps = float(E.get("Psurt") or 0); Pr_ = float(E.get("Pruz") or 0)
    kw = dict(ucgen=mk["ucgen"], Vd=float(E.get("Vd") or 0.7), Vt=float(E.get("Vt") or 0), Rds=(float(E.get("Rds") or 0) if E.get("_on_Rds") else 0.0), ilerletme=float(E.get("lead") or 0))
    n0 = bosta_devir(lam, p, V, mk["ucgen"], Vt=kw["Vt"]); N = []
    for i in range(int(n_nokta)):
        n = max(n0 * i / max(int(n_nokta) - 1, 1), 1.0); w = n * 2 * math.pi / 60; op = benzet(lam, p, R, Ls, V, n, **kw)
        pfe = demir_kaybi(mk, r0, n, sac, uretim)["Pfe"] if sac else 0.0; pfw = Ps * (n / nref) + Pr_ * (n / nref) ** 3
        T = op["T"] - (pfe + pfw) / w; Pout = T * w
        N.append(dict(n=n, Tem=op["T"], T=T, Idc=op["Idc"], Irms=op["Irms_sargi"], Pin=op["Pin"], Pout=Pout, eff=(100 * Pout / op["Pin"] if op["Pin"] > 0 and Pout > 0 else 0.0),
                      Pcu=op["Pcu"], Pfe=pfe, Pfw=pfw, Pdi=op["Pdi"]))
    return dict(noktalar=N, n0=n0)

if __name__ == "__main__":
    import sys, time
    S = json.load(open("/mnt/user-data/outputs/lljoye/hakem/set.json"))
    print("%-10s | %-22s | %-22s | %-20s | %-18s | %s" % ("motor", "devir yeni/eski", "Irms yeni/eski", "verim yeni/eski", "Pfe yeni/eski", "Pcu yeni/eski"))
    for ad in (sys.argv[1:] or ["T2", "T5", "T7", "tez24", "tez48", "hyperion1", "m4S"]):
        m = S[ad]; e = m["femm"]["eski"]; t = time.time(); a = analiz_m(m)
        if "hata" in a: print(ad, a); continue
        print("%-10s | %7.0f / %7.0f %+5.1f%% | %6.2f / %6.2f %+5.1f%% | %5.1f / %5.1f | %6.1f / %6.1f | %6.1f / %6.1f  (%s, %.0f s)" % (ad, a["n"], e["n"], (a["n"] / e["n"] - 1) * 100, a["Irms"], e["Irms"], (a["Irms"] / e["Irms"] - 1) * 100,
              a["eff"], e.get("eff", 0), a["Pfe"], e.get("Pfe", 0), a["Pcu"], e.get("Pcu", 0), a["sac"], time.time() - t), flush=True)
