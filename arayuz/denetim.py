# -*- coding: utf-8 -*-
"""Denetimler (eski programın 'Kontroller' listesi gibi): (durum, başlık, açıklama). durum: İYİ / UYARI / HATA / BİLGİ.
Yalnız girdiler, yeni sonuç sözlüğü ve kütüphane verisi kullanılır; alan hesabı gerektirenler (hava aralığı akısı, mıknatıs zayıflama) yok."""
import malzeme as ML
from cikti import sy

SOGUTMA_J = {"Kapalı, doğal hava": (3, 6), "Fanlı": (6, 12), "Pervane altında (drone)": (15, 30)}   # eski programın metnindeki aralıklar


def _bh_son(ad):
    try:
        k = ML.eski_addan(ad)
        if not k: return None
        nok, nk = ML.bh(k); return nok[nk - 1][1]
    except Exception: return None


def denetle(A, s, E):
    D = []; W, G = s["W"], s["G"]
    D.append(("İYİ", "Sargı dengesi", "%sN%sP dengeli, k_w = %s" % (A["Q"], A["P"], sy(W["kw"], 3))))
    g = G["g"]; lm = G["lm"]
    D.append(("İYİ" if lm / g >= 1.5 else "UYARI", "Mıknatıs / hava aralığı oranı", "%s (1,5'in altında sıcakta mıknatıs zayıflama riski)." % sy(lm / g, 2)))
    try:
        mk = ML.kayit(s["malzeme"]["miknatis"]); tm = mk.get("tmax")
        if tm: D.append(("İYİ" if float(A["Top"]) <= tm else "UYARI", "Mıknatıs sıcaklık sınıfı", "%s en çok %s C, çalışma %s C." % (mk["ad"], sy(tm, 0), sy(float(A["Top"]), 0))))
    except Exception: pass
    dw, b0 = float(A["dw"]), float(A["Bs0"])
    D.append(("İYİ" if dw <= b0 / 2 else "UYARI", "Tel oluk ağzından geçer mi", "Tel %s mm, ağız %s mm (tel en fazla ağzın yarısı)." % (sy(dw), sy(b0))))
    nr = float(A["nr"]); fark = (s["n"] / nr - 1) * 100
    D.append(("İYİ" if abs(fark) <= 10 else "UYARI", "Çalışma devri", "Motor %s rpm'de dönüyor, anma devri %s rpm (%+.1f%%)." % (sy(s["n"], 0), sy(nr, 0), fark)))
    D.append(("İYİ" if s["eff"] >= 70 else "UYARI", "Verim", "%%%s (diyot dahil, ESC anahtarlama kaybı hariç)." % sy(s["eff"], 1)))
    Bt = s["Bt_tepe"] if s.get("Bt_tepe") is not None else s["Bt"]; Bsy = s["Bsy_tepe"] if s.get("Bsy_tepe") is not None else s["Bsy"]     # tabloda gösterilen tepe değerler (5. tur)
    for ad, B, mz in (("Diş akı yoğunluğu (en dar kesit)", Bt, s["malzeme"]["dis"] or s["malzeme"]["sac"]), ("Stator boyunduruk akı yoğunluğu", Bsy, s["malzeme"]["sac"]),
                      ("Rotor kabı akı yoğunluğu", s["Bry"], s["malzeme"]["halka"] or s["malzeme"]["rotor"])):
        son = _bh_son(mz)
        if son: D.append(("İYİ" if B <= son else "UYARI", ad, "%s T (yüksüz tepe). %s için katalog verisi %s T'ye kadar; üstü uzatma." % (sy(B, 2), mz, sy(son, 2))))
        else: D.append(("BİLGİ", ad, "%s T (yüksüz tepe)." % sy(B, 2)))
    if E.get("doluluk_yuzde") is not None:
        D.append(("BİLGİ", "Oluk doluluk", "%%%s (çıplak bakır / brüt oluk alanı; emaye ve yalıtım düşülmedi)." % sy(E["doluluk_yuzde"], 1)))
    dg = E.get("doluluk_govde")
    if dg is not None:
        sin = float(A.get("kfill_sin") or 0.65)
        if dg > 0.907: D.append(("HATA", "Bakır oluğa sığmıyor", "Emayeli iletkenlerin alanı oluk gövdesinin %%%s'i. Yuvarlak tel en sıkı dizilişte bile alanın en çok %%90,7'sini doldurur (π / 2√3). Sarım sayısını ya da tel çapını azalt ya da oluğu büyüt." % sy(dg * 100, 0)))
        elif dg > sin: D.append(("UYARI", "Bakır oluğa sığmayabilir", "Emayeli iletkenlerin alanı oluk gövdesinin %%%s'i; doluluk sınırın %%%s (Sargı başı ve yalıtım sayfası). Elle sarımda bu kadar sıkı sarmak zordur." % (sy(dg * 100, 0), sy(sin * 100, 0))))
    sg = str(A.get("sogutma", "Pervane altında (drone)")); lo, hi = SOGUTMA_J.get(sg, (15, 30))
    D.append(("İYİ" if s["J"] <= hi else "UYARI", "Akım yoğunluğu", "%s A/mm² (bu soğutmada %s'e kadar). Kapalı motor 3-6, fanlı 6-12, pervane altında drone sürekli 15-30, kısa süre 50'ye kadar." % (sy(s["J"], 1), hi)))
    son = _bh_son(s["malzeme"]["sac"])
    if son and (Bt > son or Bsy > son):
        D.append(("UYARI", "Endüktans", "Demir katalog verisinin üstünde doymuş: çalışma noktasındaki endüktans (dolayısıyla devir ve akım) daha belirsiz (±%20'den fazla olabilir)."))
    dm = s.get("demag") or {}
    if dm.get("B_dirsek") is not None:
        if not dm["guvenli_calisma"]:
            D.append(("HATA", "Mıknatıs zayıflama (çalışma akımında)", "Çalışma akımının tepesinde (%s A) mıknatıs %s T'ye iniyor; dirsek %s T. Mıknatıs kalıcı zayıflar: daha kalın mıknatıs, daha yüksek H_cJ sınıfı (SH, UH) ya da daha az akım." % (sy(dm["I_calisma"], 1), sy(dm["Bmin_calisma"], 2), sy(dm["B_dirsek"], 2))))
        elif not dm["guvenli_kilit"]:
            D.append(("UYARI", "Mıknatıs zayıflama (kalkış / kilitli rotor)", "Çalışmada güvenli. Akım sınırı olmayan sürücüyle kalkışta ya da rotor kilitlenince akım %s A'ya çıkabilir; mıknatıs için güvenli sınır %s A (hat akımı tepe). Sürücünün akım sınırını bunun altına ayarla." % (sy(dm["I_kilit"], 0), sy(dm["I_guvenli"], 0))))
        else:
            D.append(("İYİ", "Mıknatıs zayıflama", "Kilitli rotor akımında (%s A) bile mıknatıs %s T; dirsek %s T." % (sy(dm["I_kilit"], 0), sy(dm["Bmin_kilit"], 2), sy(dm["B_dirsek"], 2))))
    elif s.get("demag"):
        D.append(("BİLGİ", "Mıknatıs zayıflama", "Bu mıknatısın kaynağında H_cJ yok: zayıflama denetimi yapılamadı."))
    for u in s.get("uyari") or []: D.append(("UYARI", "Hesap notu", u))
    I = s.get("isil") or {}
    if I and not I.get("hata"):
        ts = I["T_sargi"][1]; sin = I.get("sinif") or 180
        D.append(("İYİ" if ts <= sin else "UYARI", "Sargı sıcaklığı (yaklaşık)",
                  "Sürekli tam yükte %s C, emaye sınıfı %s C. %s" % (sy(ts, 0) if ts <= 400 else "> 400", sy(sin, 0), "Isıl model kaba; " + ("hava hızını girmek sonucu iyileştirir." if not I["zorlanmis"] else "ölçümle doğrula."))))
        if I.get("T_sargi_tfull"):
            tt = I["T_sargi_tfull"][1]
            D.append(("İYİ" if tt <= sin else "UYARI", "Sargı, %s s tam yük sonrası" % sy(I["tfull"], 0), "En çok %s C (adyabatik üst sınır), sınıf %s C." % (sy(tt, 0) if tt <= 400 else "> 400", sy(sin, 0))))
    import dogruluk
    D.append(("BİLGİ", "Doğruluk kapsamı", "Hesap %d motorda FEMM ile karşılaştırıldı: %s (Doğrulama sayfası). Isıl model yaklaşık; rotor (mıknatıs, kap) kayıpları ve vuruntu momenti hesaplanmaz."
              % (dogruluk.motor_sayisi(), dogruluk.cumle())))
    D.append(("İYİ", "Hava aralığı", "%s mm." % sy(g)))
    return D
