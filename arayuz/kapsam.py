# -*- coding: utf-8 -*-
"""Yeni hesabın kapsamı. Kapsam dışı girdiler reddedilir ve nedeni yazılır (hesap uydurulmaz).
Yeni hesap: dişe sarılı (konsantre) çift katman sargı, yüzey mıknatıslı rotor (radyal mıknatıslanma), 6 adımlı (120 derece) sürüş, DC tam gerilim."""

RED = [  # (anahtar, kabul edilen değerin başı, neden)
    ("dizilim", "Radyal", "Halbach dizilimi yeni hesapta yok (yalnız radyal N-S mıknatıslar FEMM ile sınandı)."),
    ("iletim", "120", "180 derece (sinüs, FOC) sürüş yeni hesapta yok; yalnız 6 adımlı (120 derece) sürüş."),
    ("kontrol", "DC", "PWM ile anma noktasında çalışma yeni hesapta yok; motor tam gerilimde hesaplanır."),
]
# eski programda olup yeni hesapta KULLANILMAYAN girdiler (ayar katsayıları ya da henüz bağlanmayan özellikler)
KULLANILMAYAN = {
    "kl": "Ayar katsayısı: yeni hesap kaçak akıyı alan çözümünden bulur, elle katsayı yok.",
    "kc": "Ayar katsayısı: yeni hesap oluk ağzı etkisini alan çözümünden bulur, elle katsayı yok.",
    "bypass": "Yeni hesap doymuş dişte oluktan geçen akıyı her zaman hesaba katar.",
    "offset": "Mıknatıs ofseti yeni hesapta yok (eş kalınlıkta mıknatıs).",
    "Lkaynak": "Benzetimde 'Endüktans modeli' seçimi kullanılır (çalışma noktası ya da doymamış); FEMM ölçümü benzetime aktarılmaz.",
    "fpwm": "PWM kayıpları henüz yok.", "tsw": "Anahtarlama kayıpları henüz yok.",
    "lead_mod": "Otomatik ilerletme henüz yok: aşağıdaki açı kullanılır.",
    "Imax": "Akım sınırı denetimi henüz yok.",
}

def kapsam_disi(A):
    """dönüş: reddetme nedenleri listesi (boşsa hesaplanabilir)"""
    neden = []
    for k, bas, yazi in RED:
        v = str(A.get(k, bas))
        if k == "dizilim" and not A.get("_on_dizilim", True): continue
        if not v.startswith(bas): neden.append(yazi)
    if A.get("dizilim_elle") and any(len(s) > 1 for s in str(A["dizilim_elle"]).split()):
        neden.append("Dağıtık sargı yeni hesapta yok: yalnız dişe sarılı (her dişte bir bobin) sargı.")
    if str(A.get("rotor_tipi", "yüzey")).lower().startswith(("göm", "gom", "ipm")):
        neden.append("Gömülü mıknatıslı rotor yeni hesapta yok: yalnız yüzey mıknatıslı rotor.")
    return neden


def uyarilar(A):
    """hesaplanır ama kullanıcının bilmesi gereken kapsam notları: (başlık, metin)"""
    U = []
    if str(A.get("lead_mod", "")).startswith("Otomatik") and A.get("_on_lead_mod"):
        U.append(("İlerletme", "Otomatik ilerletme yeni hesapta yok: 'İlerletme açısı' kutusundaki değer kullanıldı."))
    # 5. tur: ısıl model açıkken sıcaklık dirence geri besleniyor (motor.analiz) -> artık kapsam uyarısı değil; bilgi "Çalışma sıcaklığı" girdisinin yanında ve Isıl tablosunda.
    if A.get("_on_Lkaynak") and not str(A.get("Lkaynak", "")).startswith("Yaklaşık"):
        U.append(("Endüktans", "'Endüktans kaynağı' kullanılmıyor: benzetimde Analiz ayarındaki 'Endüktans modeli' (%s) kullanılır." % (A.get("L_model") or "çalışma noktası")))
    for k in ("kl", "kc", "bypass", "offset"):
        if A.get("_on_" + k) or (k == "offset" and float(A.get("offset") or 0) != 0):
            U.append(("Kullanılmayan girdi", "%s: %s" % (k, KULLANILMAYAN[k])))
    if A.get("_on_dismat") and str(A.get("dismat", "")).startswith("(") is False:
        pass
    return U
