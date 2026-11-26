# -*- coding: utf-8 -*-
"""Kullanıcının kendi malzemeleri. Kaynak her zaman "Kullanıcı girişi" (malzeme.py KAYNAK["kullanici"]).
Dosya: kullanıcı veri klasörü / kullanici_malzeme.json. malzeme.py'nin içi DEĞİŞTİRİLMEZ: kayıtlar çalışma anında
kütüphane sözlüğüne (ML._yukle()) aynı biçimle eklenir, böylece liste/kayit/bh/miknatis ve hesap onları görür.
Not: kayıp tablosu girilse de çekirdek (motor.py) demir kaybını yalnız Cogent kaynaklı saclarda hesaplıyor."""
import json, os, sys
import malzeme as ML


def veri_klasoru():
    k = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    d = os.path.join(k, "lljoye BLDC"); os.makedirs(d, exist_ok=True); return d


DOSYA = lambda: os.path.join(veri_klasoru(), "kullanici_malzeme.json")

# türlere göre sorulan veriler: (anahtar, ad, birim, zorunlu)
SORULAR = {
    "sac": [("kal", "Sac kalınlığı", "mm", True), ("rho", "Yoğunluk", "kg/m³", True), ("ozdirenc", "Özdirenç", "µΩ·cm", True),
            ("JH", "B-H (J-H) eğrisi: her satırda 'J(T) H(A/m)'", "", True), ("kayip", "Kayıp tablosu (seçmeli): 'f(Hz) B(T) P(W/kg)'", "", False)],
    "celik": [("rho", "Yoğunluk", "kg/m³", True), ("ozdirenc", "Özdirenç", "µΩ·cm", False), ("BH", "B-H eğrisi: her satırda 'H(A/m) B(T)'", "", True)],
    "miknatis": [("cins", "Cins (NdFeB, SmCo, Ferrit...)", "", True), ("Br", "B_r (20 C)", "T", True), ("Hcb", "H_cb (20 C)", "kA/m", True),
                 ("Hcj", "H_cj (20 C)", "kA/m", True), ("alfa", "B_r sıcaklık katsayısı", "%/C", True), ("beta", "H_cj sıcaklık katsayısı", "%/C", True),
                 ("mur", "Geri dönüş geçirgenliği μr", "", True), ("tmax", "En yüksek çalışma sıcaklığı", "C", True), ("rho", "Yoğunluk", "kg/m³", True),
                 ("ozdirenc", "Özdirenç", "µΩ·cm", False)],
}


def oku():
    try: return json.load(open(DOSYA(), encoding="utf-8"))
    except Exception: return {}


def _kayit(ad, r):
    t = r["tur"]
    if t == "sac":
        JH = sorted((float(j), float(h)) for j, h in r["JH"])
        ham = dict(kal=r["kal"], rho=r["rho"], ozdirenc_uOhmcm=r["ozdirenc"], kayip=r.get("kayip") or {})
        return dict(ad=ad, tur="sac", kaynak="kullanici", kal=float(r["kal"]), rho=float(r["rho"]), ozdirenc=float(r["ozdirenc"]) * 1e-8, JH=JH, ham=ham)
    if t == "celik":
        return dict(ad=ad, tur="celik", kaynak="kullanici", BH=[(float(h), float(b)) for h, b in r["BH"]], rho=float(r["rho"]),
                    ozdirenc=(float(r["ozdirenc"]) * 1e-8 if r.get("ozdirenc") else None), kal=None)
    return dict(ad=ad, tur="miknatis", cins=r["cins"], kaynak="kullanici", Br=float(r["Br"]), Hcb=float(r["Hcb"]) * 1e3, Hcj=float(r["Hcj"]) * 1e3,
                alfa=float(r["alfa"]) / 100, beta=float(r["beta"]) / 100, tmax=float(r["tmax"]), rho=float(r["rho"]),
                ozdirenc=(float(r["ozdirenc"]) * 1e-8 if r.get("ozdirenc") else None), mur=float(r["mur"]), mur_notu="kullanıcı girişi")


def yukle():
    """kullanıcı malzemelerini kütüphaneye ekler (her çağrıda güncel)"""
    K = ML._yukle()
    for ad in [a for a, v in K.items() if v.get("kaynak") == "kullanici"]: del K[ad]
    for ad, r in oku().items():
        try: K[ad] = _kayit(ad, r)
        except Exception: pass
    return K


def kaydet(ad, r):
    if ad in ML._yukle() and ML._yukle()[ad].get("kaynak") != "kullanici": raise ValueError("Bu ad kütüphanede var; başka bir ad seç.")
    _kayit(ad, r)                                               # biçim denetimi
    d = oku(); d[ad] = r; json.dump(d, open(DOSYA(), "w", encoding="utf-8"), ensure_ascii=False, indent=1); yukle()


def sil(ad):
    d = oku(); d.pop(ad, None); json.dump(d, open(DOSYA(), "w", encoding="utf-8"), ensure_ascii=False, indent=1); yukle()
