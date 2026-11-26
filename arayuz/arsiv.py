# -*- coding: utf-8 -*-
"""MOTOR ARŞİVİM: kullanıcının tasarladığı motorları istediği adla sakladığı yer (eski programla aynı yapı).
Arşiv programın veri klasöründedir (APPDATA/lljoye BLDC/Motor Arsivim); program kaldırılsa da kalır.
Her kayıt bir klasör: kayit.json = {id, ad, zaman, tarih, ozet, not_, veri (tasarım dosyası içeriği)}"""
import datetime, json, os, shutil
from kullanici_malzeme import veri_klasoru


def kok():
    d = os.path.join(veri_klasoru(), "Motor Arsivim"); os.makedirs(d, exist_ok=True); return d


def _guvenli(ad): return "".join(c if c.isalnum() or c in " -_" else "_" for c in ad).strip() or "motor"


def liste():
    """[kayıt] en yeni önce. Her kayıtta: id, ad, tarih, ozet, not_"""
    L = []
    for d in os.listdir(kok()):
        f = os.path.join(kok(), d, "kayit.json")
        if os.path.exists(f):
            try: k = json.load(open(f, encoding="utf-8")); k["id"] = d; L.append(k)
            except Exception: pass
    return sorted(L, key=lambda k: k.get("zaman", ""), reverse=True)


def ad_var(ad): return any(k["ad"] == ad for k in liste())


def ekle(ad, veri, ozet, not_=""):
    z = datetime.datetime.now(); kid = z.strftime("%Y%m%d_%H%M%S") + "_" + _guvenli(ad)[:40]
    d = os.path.join(kok(), kid); os.makedirs(d, exist_ok=True)
    k = dict(ad=ad, zaman=z.isoformat(), tarih=z.strftime("%d.%m.%Y %H:%M"), ozet=ozet, not_=not_, veri=veri)
    json.dump(k, open(os.path.join(d, "kayit.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return kid


def oku(kid):
    k = json.load(open(os.path.join(kok(), kid, "kayit.json"), encoding="utf-8")); k["id"] = kid; return k


def _yaz(kid, k): json.dump({a: b for a, b in k.items() if a != "id"}, open(os.path.join(kok(), kid, "kayit.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def ad_degistir(kid, ad): k = oku(kid); k["ad"] = ad; _yaz(kid, k)


def not_degistir(kid, n): k = oku(kid); k["not_"] = n; _yaz(kid, k)


def sil(kid): shutil.rmtree(os.path.join(kok(), kid), ignore_errors=True)
