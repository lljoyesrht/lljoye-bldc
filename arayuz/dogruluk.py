# Doğruluk özeti: programın her yerinde aynı sayılar görünsün diye tek kaynak (hakem/dogrulama.json).
# Elle yazılmış "28 motor / 24'ünde" gibi sayılar zamanla eskiyordu (26.11: denetim.py ve karşılama yazısı).
import os, json

KOK = os.path.dirname(os.path.abspath(__file__))
HEDEF = {"KE": 3.0, "KT": 5.0, "L": 20.0}


def dogrulama():
    try:
        with open(os.path.join(os.path.dirname(KOK), "hakem", "dogrulama.json"), encoding="utf-8") as f: return json.load(f)
    except Exception: return None


def ozet(M=None):
    """{"K_E": (hedefte, motor sayısı), "moment": (...), "endüktans": (...)}; dosya yoksa None"""
    if M is None:
        D = dogrulama()
        if not D: return None
        M = D.get("motorlar") or []
    o = {}
    for k, ad in (("KE", "K_E"), ("KT", "moment"), ("L", "endüktans")):
        x = [m[k + "_fark"] for m in M if m.get(k + "_fark") is not None]
        o[ad] = (sum(abs(v) <= HEDEF[k] for v in x), len(x))
    return o


def ek_inde(n):
    """Türkçe iyelik + bulunma eki: 23 -> 23'ünde, 28 -> 28'inde, 29 -> 29'unda"""
    birler = {1: "inde", 2: "sinde", 3: "ünde", 4: "ünde", 5: "inde", 6: "sında", 7: "sinde", 8: "inde", 9: "unda"}
    onlar = {1: "unda", 2: "sinde", 3: "unda", 4: "ında", 5: "sinde", 6: "ında", 7: "inde", 8: "inde", 9: "ında"}
    if n % 10: e = birler[n % 10]
    elif n % 100: e = onlar[(n % 100) // 10]
    else: e = "ünde" if n % 1000 else "inde"
    return "%d'%s" % (n, e)


def cumle(endüktans=True):
    """'K_E 29 motorun 25'inde ±%3, moment 28 motorun 25'inde ±%5[, endüktans 28 motorun 23'ünde ±%20]'"""
    o = ozet()
    if not o: return "FEMM kıyas dosyası (hakem/dogrulama.json) bulunamadı"
    p = ["K_E %d motorun %s ±%%3" % (o["K_E"][1], ek_inde(o["K_E"][0])), "moment %d motorun %s ±%%5" % (o["moment"][1], ek_inde(o["moment"][0]))]
    if endüktans: p.append("endüktans %d motorun %s ±%%20" % (o["endüktans"][1], ek_inde(o["endüktans"][0])))
    return ", ".join(p) + " içinde"


def motor_sayisi():
    D = dogrulama()
    return len(D.get("motorlar") or []) if D else 0
