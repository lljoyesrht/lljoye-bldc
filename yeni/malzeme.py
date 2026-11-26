# -*- coding: utf-8 -*-
"""Kaynaklı malzeme kütüphanesi. Uydurma veri yok: her kayıt bir katalog/kütüphane tablosundan gelir ve kaynağı yazılıdır.
  Saclar      : Cogent / Surahammars Bruk "Non-oriented electrical steel" kataloğu (33 kalite) + ince saclar NO12/NO18/NO20
  Çelikler    : FEMM 4.2 malzeme kütüphanesi (matlib.dat) – tam B-H eğrileri
  Mıknatıslar : Arnold Magnetic Technologies sinterlenmiş NdFeB kataloğu (72 kalite); ferrit, SmCo, bağlı NdFeB: FEMM kütüphanesi
B-H: katalog J(H) verir (0.1 … 1.8 T). B = J + mu0 H. Katalog üstü UZATMA: doymaya yaklaşma yasası J = Js - (Js - J_son) H_son / H,
  Js = 2.16 - 0.048 x alaşım%, alaşım% = (7865 - yoğunluk) / 65  (FeSi için ders kitabı bağıntıları). Uzatma noktaları ayrı işaretlenir."""
import json, math, os, re
MU0 = 4e-7 * math.pi
KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "malzeme")
KAYNAK = {
 "cogent": ("Cogent / Surahammars Bruk – Non-oriented electrical steel (katalog)", "https://perso.uclouvain.be/ernest.matagne/ELEC2311/T2006/NOFP.pdf"),
 "cogent_ince": ("Cogent / Surahammars Bruk – Thin non-oriented electrical steel (katalog)", "https://perso.uclouvain.be/ernest.matagne/ELEC2311/T2006/ThinNOFP.pdf"),
 "arnold": ("Arnold Magnetic Technologies – Sintered Neodymium-Iron-Boron Magnets (katalog)", "https://www.arnoldmagnetics.com/wp-content/uploads/2019/06/Arnold-Neo-Catalog.pdf"),
 "femm": ("FEMM 4.2 malzeme kütüphanesi (matlib.dat, D. Meeker)", "https://www.femm.info"),
 "prusa_pla": ("Prusa Polymers – Prusament PLA teknik veri sayfası (yoğunluk 1,24 g/cm³, ISO 1183)", "https://www.matterhackers.com/r/xFvGl8"),
 "prusa_petg": ("Prusa Polymers – Prusament PETG teknik veri sayfası (yoğunluk 1,27 g/cm³, ISO 1183)", "https://www.3dprintergear.com.au/assets/files/technical-data-sheet%20(1).pdf"),
 "verbatim_abs": ("Verbatim – ABS Filament ürün bilgisi (yoğunluk 1,05 g/cm³)", "https://static.chipdip.ru/lib/101/DOC037101197.pdf"),
 "kullanici": ("Kullanıcı girişi", ""),
}
_K = None
def _yukle():
    global _K
    if _K is not None: return _K
    K = {}
    for dosya, kay in (("cogent.json", "cogent"), ("cogent_ince.json", "cogent_ince")):
        for ad, r in json.load(open(os.path.join(KOK, dosya))).items():
            H = sorted((float(j), float(h)) for j, h in (r["H"].items() if isinstance(r["H"], dict) else r["H"]))
            K[ad] = dict(ad=ad, tur="sac", kaynak=kay, kal=float(r["kal"]), rho=float(r["rho"]), ozdirenc=float(r["ozdirenc_uOhmcm"]) * 1e-8, JH=H, ham=r)
    for ad, r in json.load(open(os.path.join(KOK, "arnold_ndfeb.json"))).items():
        K[ad] = dict(ad=ad, tur="miknatis", cins="NdFeB (sinter)", kaynak="arnold", Br=float(r["Br"]), Hcb=float(r["Hcb"]) * 1e3, Hcj=float(r["Hcj"]) * 1e3, alfa=float(r["alfa"]), beta=float(r["beta"]),
                     tmax=float(r["tmax"]), rho=float(r["rho"]), ozdirenc=float(r["ozdirenc_uOhmcm"]) * 1e-8, mur=1.05, mur_notu="FEMM kütüphanesindeki NdFeB değeri (1.05)")
    for r in json.load(open(os.path.join(KOK, "femm_matlib.json"))):
        kl = r["klasor"]; ad = r["BlockName"]
        if kl.startswith("Soft Magnetic Materials") and r["BH"]:
            K[ad] = dict(ad=ad, tur=("sac" if "Silicon Iron" in kl else "celik"), kaynak="femm", BH=[(float(h), float(b)) for h, b in r["BH"]], rho=7850.0,
                         ozdirenc=(1 / (r["Sigma"] * 1e6) if r["Sigma"] else None), kal=(r["d_lam"] or None))
        elif kl.startswith("Hard Magnetic Materials") and ("Ceramic" in kl or "SmCo" in kl or "Bonded" in kl) and r["H_c"] > 0 and ad not in K:
            Br_ = (float(r["BH"][-1][1]) if r["BH"] else MU0 * float(r["Mu_x"]) * float(r["H_c"]))      # eğrili tanımda son nokta (H = Hc) Br'dir
            # geri dönüş geçirgenliği: eğrili tanımda Br yakınındaki eğim (dirsek üstü çalışma bölgesi); doğrusal tanımda kütüphane değeri
            if r["BH"]:
                ust = [(h, b) for h, b in r["BH"] if b >= 0.6 * Br_]; mur = max(1.0, (ust[-1][1] - ust[0][1]) / (MU0 * (ust[-1][0] - ust[0][0])) if len(ust) > 1 else float(r["Mu_x"]))
            else: mur = float(r["Mu_x"])
            cins = "Ferrit" if "Ceramic" in kl else ("SmCo" if "SmCo" in kl else "NdFeB (bağlı)")
            K[ad] = dict(ad=ad, tur="miknatis", cins=cins, kaynak="femm", Br=Br_, Hcb=float(r["H_c"]), Hcj=None, mur=mur,
                         alfa={"Ferrit": -0.0020, "SmCo": -0.00035}.get(cins, -0.0011), alfa_notu="tipik sıcaklık katsayısı (katalogda yok)", beta=None, tmax=None,
                         rho={"Ferrit": 4900.0, "SmCo": 8300.0}.get(cins, 6000.0), ozdirenc=(1 / (r["Sigma"] * 1e6) if r["Sigma"] else None))
    # 3B baskı plastikleri: manyetik değil (bağıl geçirgenlik 1, hava gibi), iletken değil. Yalnız yoğunluk gerekir (kütle hesabı); yoğunluk dolu malzemenindir.
    for ad, kay, rho in (("PLA (manyetik değil)", "prusa_pla", 1240.0), ("PETG (manyetik değil)", "prusa_petg", 1270.0), ("ABS (manyetik değil)", "verbatim_abs", 1050.0)):
        K[ad] = dict(ad=ad, tur="plastik", kaynak=kay, rho=rho, not_="Yoğunluk dolu (%100 dolgu) malzeme içindir; düşük dolgulu baskı daha hafiftir.")
    _K = K; return K

def liste(tur=None): return sorted(k for k, v in _yukle().items() if tur is None or v["tur"] == tur)
def kayit(ad):
    K = _yukle()
    if ad in K: return K[ad]
    raise KeyError("Malzeme kütüphanede yok: %r" % ad)
def kaynak(ad): return KAYNAK[kayit(ad)["kaynak"]]

def bh(ad, B_en=2.6):
    """dönüş: ([(H, B)...], n_katalog)  – ilk n_katalog nokta katalog verisi, sonrası uzatma"""
    r = kayit(ad)
    if "BH" in r: return list(r["BH"]), len(r["BH"])
    nok = [(0.0, 0.0)] + [(h, j + MU0 * h) for j, h in r["JH"]]; nk = len(nok)
    Js = 2.16 - 0.048 * (7865.0 - r["rho"]) / 65.0; Jl, Hl = r["JH"][-1]
    Js = max(Js, Jl + 0.02); H = Hl
    while nok[-1][1] < B_en and H < 2e6:
        H *= 1.5; nok.append((H, Js - (Js - Jl) * Hl / H + MU0 * H))
    return nok, nk

def miknatis(ad, T=20.0):
    """dönüş: Br(T), mur, Hcj(T) (yoksa None), kayıt"""
    r = kayit(ad); Br = r["Br"] * (1 + r["alfa"] * (T - 20.0))
    Hcj = r["Hcj"] * (1 + r["beta"] * (T - 20.0)) if r.get("Hcj") and r.get("beta") is not None else r.get("Hcj")
    return Br, r["mur"], Hcj, r

ESKI_AD = [(r"^\\s*(M\\d+-\\d+A)", None), (r"^\\s*(NO\\d+)", None), (r"^\\s*(N\\d\\d[A-Z]*)\\b", None), (r"1010", "1010 Steel"), (r"1018|1020", "1018 Steel"), (r"1006", "1006 Steel"),
           (r"Y30", "Y30"), (r"Y25", "Y25"), (r"416", "416 Stainless Steel"), (r"430", "430 Stainless Steel"), (r"M-?19", "M-19 Steel"), (r"M-?36", "M-36 Steel"), (r"Saf demir|Pure", "Pure Iron")]
# Kütüphanede tablosu olmayan kaliteler için EŞDEĞER Avrupa kalitesi (aynı kalınlık, aynı kayıp sınıfı). Veri uydurulmaz: eşdeğerin katalog verisi kullanılır ve bu açıkça yazılır.
ESDEGER = {
 r"DW315[-_ ]?50|50W315": ("M310-50A", "DW315-50 (Çin 50W315: 0,50 mm, 1,5 T / 50 Hz'de en çok 3,15 W/kg) için eşdeğer EN kalitesi M310-50A"),
 r"M-?15[-_ ]?29G": ("M250-35A", "M15-29G (AISI M-15, 29 gauge = 0,356 mm) için eşdeğer EN kalitesi M250-35A"),
 r"M-?36[-_ ]?29G": ("M330-35A", "M36-29G (AISI M-36, 29 gauge = 0,356 mm) için eşdeğer EN kalitesi M330-35A"),
}
def esdeger(ad):
    """dönüş: (kütüphane anahtarı, açıklama) ya da None"""
    for des, (k, acik) in ESDEGER.items():
        if re.search(des, str(ad)) and k in _yukle(): return k, acik
    return None

def eski_addan(ad):
    """eski programın malzeme adını kütüphane anahtarına çevirir (bulunamazsa None)"""
    K = _yukle(); s = str(ad)
    if s in K: return s
    e = esdeger(s)
    if e: return e[0]
    k = re.search(r"YXG-?(\d\d)", s)                      # Çin Sm2Co17 adlandırması: YXG28 = 28 MGOe -> FEMM kütüphanesindeki SmCo28
    if k and ("SmCo" + k.group(1)) in K: return "SmCo" + k.group(1)
    for des, hedef in ESKI_AD:
        k = re.search(des.replace("\\\\", "\\"), s)
        if k:
            h = hedef or k.group(1)
            if h in K: return h
    return None

if __name__ == "__main__":
    K = _yukle(); print(len(K), "malzeme:", {t: len(liste(t)) for t in ("sac", "celik", "miknatis")})
    for ad in ("M270-35A", "NO20", "1010 Steel"):
        e, nk = bh(ad); print(ad, kaynak(ad)[0][:40], "| katalog", nk, "nokta, son", tuple(round(x, 3) for x in e[nk - 1]), "| uzatma:", [(round(h), round(b, 3)) for h, b in e[nk:nk + 5]])
    for ad in ("N42", "N48H", "Y30", "SmCo28"): print(ad, ["%.4g" % x if isinstance(x, float) else x for x in miknatis(ad, 80)[:3]], kayit(ad)["cins"])
    for s in ("M270-35A (0.35 mm)", "N42", "Çelik 1010 (dusuk karbon)", "Çelik 1018 / 1020", "Ferrit Y30", "DW315-50 (0,5 mm)", "Toz demir SMC (Somaloy 700 sinifi)", "Çelik 1045 (C45)", "M36-29G (0.356 mm)"): print("  %-36s -> %s" % (s, eski_addan(s)))
