# -*- coding: utf-8 -*-
"""Girdi alanları (eski programdan: veri/eski_metinler.json) + yeni girdi (eğiklik). Seçenek listeleri malzeme.py'den."""
import json, os, re
import malzeme as ML

KOK = os.path.dirname(os.path.abspath(__file__))
V = json.load(open(os.path.join(KOK, "veri", "eski_metinler.json"), encoding="utf-8"))
EK_ALANLAR = [dict(k="egiklik", ad="Eğiklik (kaç oluk adımı)", b="oluk adımı", sembol="s", sekil="pole", v=0.0, sec=None, tik=False, ek=False,
                   tamsayi=False, kapali="", goster=None,
                   tip="Mıknatıs ya da stator paketinin boyu boyunca kaç oluk adımı eğik olduğu. 0 = eğik değil. Hesapta her harmonik eğiklik katsayısıyla çarpılır."),
               dict(k="k_uretim", ad="Demir kaybı üretim katsayısı", b="", sembol="k_ü", sekil="setup", v=1.5, sec=None, tik=False, ek=False, tamsayi=False, kapali="", goster=None,
                   tip="Katalogdaki kayıp, düz ve gerilimsiz sac şeridinde ölçülür. Kesilmiş, istiflenmiş pakette kayıp daha yüksektir. 1 = salt katalog değeri. Tipik: 1,3 – 2."),
               dict(k="hava_hizi", ad="Soğutma havasının hızı (ısıl model)", b="m/s", sembol="v_h", sekil="setup", v=0.0, sec=None, tik=False, ek=False, tamsayi=False, kapali="", goster=None,
                   tip="Fanlı ya da pervane altında motorun üstünden geçen havanın hızı. 0 = bilinmiyor: ısıl model doğal taşınımla (en kötü durum) hesaplar."),
               dict(k="emis", ad="Dış yüzey yayma katsayısı ε (ısıl model)", b="", sembol="ε", sekil="setup", v=0.82, sec=None, tik=False, ek=False, tamsayi=False, kapali="", goster=None,
                   tip="Gövdenin ısıyı ışınımla verme yeteneği (0-1). Eloksallı / boyalı yüzey 0,8-0,95; çıplak parlak metal 0,05-0,1; 0 = ışınım yok. "
                       "Varsayılan 0,82 (eloksallı alüminyum, Incropera Tablo A.11). Açık çanlı dış rotorda kullanılmaz.")]
# endüktans modeli (Fable 5. tur, motor.enduktans_sec): analiz ayarında çalışma sıcaklığından hemen sonra
L_MODEL = ["Çalışma noktası (doymuş) – önerilen", "Doymamış (doğrusal)"]
L_ALANI = dict(k="L_model", ad="Endüktans modeli", b="", sembol="L_s", sekil="setup", v=L_MODEL[0], sec=list(L_MODEL), tik=False, ek=False, tamsayi=False, kapali="", goster=None,
               tip="Sürüş benzetiminde kullanılan faz endüktansı (L − M). Çalışma noktası: anma momentindeki akımda, mıknatıs ve akımla doymuş demirle hesaplanır "
                   "(FEMM'in yüklü değerine yakın; analiz biraz uzar). Doymamış: demir doymamış kabul edilir; endüktans büyük çıkar (eski programın yöntemi).")
_i = next(i for i, a in enumerate(V["ALANLAR"]) if a["k"] == "Top") + 1
TUM = V["ALANLAR"][:_i] + [L_ALANI] + V["ALANLAR"][_i:] + EK_ALANLAR
ANAHTAR = {a["k"]: a for a in TUM}
DUGUM_AD = {d[0]: d[1] for d in V["DUGUMLER"]}


def alanlar(dugum): return [a for a in TUM if a["sekil"] == dugum]


def varsayilan():
    A = {a["k"]: a["v"] for a in TUM}
    for a in TUM:
        if a["ek"]: A["_on_" + a["k"]] = False
    return A


def secenekler(a):
    s = a["sec"]
    if isinstance(s, list): return list(s)
    try: import kullanici_malzeme as KM; KM.yukle()
    except Exception: pass
    if s == "@miknatis": return ML.liste("miknatis")
    if s in ("@cekirdek", "@cekirdek_ayni", "@cekirdek_yok"):
        L = ML.liste("sac") + ML.liste("celik")
        return (["(stator sacı ile aynı)"] if s == "@cekirdek_ayni" else ["(yok)"] if s == "@cekirdek_yok" else []) + L
    if s == "@rotor": return ML.liste("sac") + ML.liste("celik") + ML.liste("plastik")
    if s == "@tel": return list(V["TELLER"])
    if s == "@emaye": return list(V["EMAYE"])
    if s == "@sogutma": return list(V["SOGUTMA"])
    if s == "@milmat": return ["Paslanmaz 304 (manyetik değil)"] + ML.liste("celik")
    return []


ESKI_SECENEK = {"Outer Rotor": "Dış rotor", "Outer rotor": "Dış rotor", "Inner Rotor": "İç rotor", "Inner rotor": "İç rotor"}   # İngilizce kaydedilmiş eski dosyalar


def kutuphane_adi(deger, a):
    """eski dosyadaki malzeme adını kütüphane adına çevirir; bulunamazsa None (uydurma eşleme yok)"""
    if not (isinstance(a.get("sec"), str) and a["sec"].startswith(("@cekirdek", "@miknatis", "@rotor"))): return deger
    if str(deger).startswith("("): return deger
    if str(deger) not in ML._yukle() and ML.esdeger(deger): return deger          # eşdeğer EN kalitesiyle hesaplanır; ad değişmez
    return ML.eski_addan(deger)


def gorunur(a, A):
    g = a.get("goster")
    if not g: return True
    tip = int(str(A.get("oluk_tipi", "1"))[0]) if str(A.get("oluk_tipi", "1"))[:1].isdigit() else 1
    if g == "tip in (1,2)": return tip in (1, 2)
    if g == "tip in (3,4)": return tip in (3, 4)
    if g == "tip == 4": return tip == 4
    if g == "halka var": return str(A.get("halka", "(yok)")) != "(yok)"
    if g == "dış rotor": return str(A.get("pos", "")).startswith("D")
    return True


def sayi_oku(metin):
    """'1.234,5' / '1234.5' / '2,5' -> float; olmazsa ValueError"""
    t = str(metin).strip().replace(" ", "")
    if "," in t and "." in t: t = t.replace(".", "").replace(",", ".")
    else: t = t.replace(",", ".")
    return float(t)


def denetle(a, deger):
    """tek alanın değeri: dönüş hata metni ya da None"""
    if a["sec"] is not None: return None
    if isinstance(a["v"], str): return None
    try: x = sayi_oku(deger)
    except ValueError: return "Sayı değil: %r" % deger
    if a.get("tamsayi") and abs(x - round(x)) > 1e-9: return "Tam sayı olmalı."
    if x < 0 and a["k"] not in ("lead", "offset"): return "Eksi olamaz."
    if a["k"] in ("Q", "P") and x < 2: return "En az 2."
    if a["k"] == "P" and int(x) % 2: return "Kutup sayısı çift olmalı."
    if a["k"] == "k_uretim" and not (1.0 <= x <= 3.0): return "1 ile 3 arasında olmalı (1 = salt katalog)."
    if a["k"] == "emis" and not (0.0 <= x <= 1.0): return "0 ile 1 arasında olmalı (0 = ışınım yok)."
    return None
