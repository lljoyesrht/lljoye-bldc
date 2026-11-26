# Arayüz sınaması 5 (ekransız): Fable 5. tur değerlerinin ekrana gelişi.
# Endüktans modeli seçimi (A["L_model"]), Ls / Ls_dogrusal satırları, diş / boyunduruk tepe değerleri (Bt_tepe, Bsy_tepe),
# yayma katsayısı girdisi (A["emis"], 0-1 denetimi), ısıl sonuçlar (T_direnc, yineleme, h_tasinim, h_isinim), çalışma sıcaklığı notu,
# dış rotorda "üst sınır, kötümser" ve ısıl denge yok uyarısı, föy, doğrulama kartı.
import os, sys, time, json, glob, re
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, KOK); sys.path.insert(0, os.path.join(KOK, "sinama"))
os.environ["APPDATA"] = os.path.join(KOK, "sinama", "appdata")
from sina import bekle, hesap_bekle
from PySide6.QtWidgets import QApplication

if __name__ == "__main__":
    import multiprocessing as mp; mp.freeze_support(); app = QApplication(sys.argv)
    import ana as AN, alanlar as AL, cikti as CK
    from PySide6.QtWidgets import QLabel
    EK = os.path.join(KOK, "sinama", "ekran"); os.makedirs(EK, exist_ok=True); sonuc = []
    def kaydet(ad, ok, ne): sonuc.append((ad, "✔" if ok else "✖", str(ne).replace("|", "/"))); print(("✔ " if ok else "✖ ") + ad + ": " + str(ne), flush=True)
    def ekran(w, ad): app.processEvents(); w.grab().save(os.path.join(EK, ad + ".png"))
    def motor(ad): return dict(json.load(open(glob.glob(os.path.join(KOK, "..", "hakem", "motorlar", ad + "_*.json"))[0], encoding="utf-8"))["A"])
    def tablo(w, sekme):
        w.git("sonuc"); ss = w.sayfa("sonuc"); bekle(0.3)
        adlar = [ss.sekme.tabText(k) for k in range(ss.sekme.count())]
        i = next(k for k, x in enumerate(adlar) if x.startswith(sekme)); ss.sekme.setCurrentIndex(i); tw = ss.sekme.currentWidget(); bekle(0.2)
        return adlar[i], {tw.item(r, 0).text(): (tw.item(r, 1).text(), tw.item(r, 2).text(), tw.item(r, tw.columnCount() - 1).text()) for r in range(tw.rowCount())}

    A = motor("T2"); A.update(_on_sicak=True, sicak="Hesapla (ısıl model)", tfull=120.0)
    w = AN.Ana(A, koyu=False); w.resize(1400, 950); w.show(); t0 = time.time(); hesap_bekle(w, 90)
    kaydet("Hesap (T2, ısıl açık)", w.s is not None, "%s s, %s rpm" % (round(time.time() - t0, 1), round(w.s["n"]) if w.s else w.hatalar))
    s = w.s
    # 1) analiz ayarı: endüktans modeli + yayma katsayısı + çalışma sıcaklığı notu
    w.git("setup"); g = w.sayfa("setup"); bekle(0.3)
    kl, al, _ = g.kutular["L_model"]; sec = [kl.itemData(i) for i in range(kl.count())]
    kaydet("Analiz ayarı: 'Endüktans modeli' (2 seçenek, varsayılan çalışma noktası)", sec == AL.L_MODEL and kl.currentData() == AL.L_MODEL[0] and s.get("L_model") == "çalışma noktası",
           "%s | seçili: %s | s[L_model] = %s" % (" / ".join(sec), kl.currentData(), s.get("L_model")))
    top = g.satirlar["Top"][0].text()
    kaydet("Çalışma sıcaklığı yanında ısıl model notu", "ısıl model açıkken direnç hesaplanan sıcaklıkta" in top, top.replace("\n", " / "))
    ke, ae, he = g.kutular["emis"]; g._degisti("emis", "1,5"); red = he.isVisible() or not he.isHidden()
    kaydet("Yayma katsayısı: 1,5 reddedilir (0-1)", red and w.A["emis"] == 0.82 and "0 ile 1" in he.text(), he.text())
    ekran(w, "g5_analiz_ayari")
    # 2) sonuç tabloları
    _, Y = tablo(w, "YÜKSÜZ")
    bt = Y.get("Diş akı yoğunluğu (en dar kesit)", ("",))[0]; bte = Y.get("Diş, eşdeğer devre değeri", ("",))[0]
    kaydet("YÜKSÜZ: diş / boyunduruk tepe (Bt_tepe, Bsy_tepe) + eşdeğer devre satırları", bt == CK.sy(s["Bt_tepe"], 3) and bte == CK.sy(s["Bt"], 3) and "Stator boyunduruk, eşdeğer devre değeri" in Y,
           "diş tepe %s, eşdeğer %s; boyunduruk tepe %s" % (bt, bte, Y.get("Stator boyunduruk akı yoğunluğu", ("",))[0]))
    _, K = tablo(w, "KARARLI")
    L1 = K.get("Benzetimde kullanılan faz endüktansı", ("", "", "")); L0 = K.get("Faz endüktansı, doymamış", ("", "", "")); R = K.get("Faz direnci", ("", "", ""))
    kaydet("KARARLI DURUM: Ls (µH, açıklama modele göre) + doymamış satırı + direnç sıcaklığı", L1[1] == "µH" and L1[2].startswith("Çalışma noktası") and L0[0] not in ("", "—")
           and "ısıl modelin" in R[2], "Ls %s %s (%s…) | doymamış %s | direnç: %s" % (L1[0], L1[1], L1[2][:30], L0[0], R[2]))
    ad_i, I = tablo(w, "ISIL")
    ist = ["Direncin alındığı sargı sıcaklığı", "Sıcaklık - direnç yinelemesi", "Taşınım katsayısı", "Işınım katsayısı"]
    kaydet("ISIL: direnç sıcaklığı, yineleme, taşınım ve ışınım katsayıları", all(k in I and I[k][0] not in ("", "—") for k in ist) and "dış rotor" not in ad_i,
           "; ".join("%s = %s %s" % (k, I.get(k, ("YOK", ""))[0], I.get(k, ("", ""))[1]) for k in ist))
    ekran(w, "g5_isil_tablo")
    # 3) föy
    F = {x: d for b, sat in CK.foy(w.A, w.s, w.E) for x, d, br in sat}
    kaydet("Föy / rapor: diş en dar kesit, endüktans modeli, direnç sıcaklığı", "Diş (en dar kesit)" in F and any(k.startswith("Faz endüktansı (benzetimde, çalışma noktası)") for k in F)
           and "Direncin alındığı sargı sıcaklığı" in F and any("ısıl modelden" in k for k in F), "diş %s; %s" % (F.get("Diş (en dar kesit)"), [k for k in F if k.startswith("Faz ")]))
    # 4) yayma katsayısı 0 -> ışınım yok
    w.git("setup"); g._degisti("emis", "0", hemen=True); hesap_bekle(w, 90)
    h = (w.s.get("isil") or {}).get("h_isinim")
    kaydet("Yayma katsayısı 0 -> ışınım katsayısı 0", w.A["emis"] == 0 and h == 0, "emis = %s, h_isinim = %s" % (w.A["emis"], h))
    # 5) doymamış endüktans seçimi
    w.git("setup"); g._degisti("L_model", AL.L_MODEL[1], hemen=True); hesap_bekle(w, 90)
    _, K = tablo(w, "KARARLI"); L1 = K.get("Benzetimde kullanılan faz endüktansı", ("", "", ""))
    kaydet("Endüktans modeli 'Doymamış' -> s[L_model] ve açıklama", w.s.get("L_model") == "doymamış" and L1[2].startswith("Doymamış") and w.s.get("Ls_calisma") is None,
           "s[L_model] = %s, Ls = %s µH, açıklama: %s…" % (w.s.get("L_model"), L1[0], L1[2][:40]))
    # 6) dış rotor: üst sınır, kötümser (+ denge yoksa ▲)
    B = motor("T1"); B.update(_on_sicak=True, sicak="Hesapla (ısıl model)")
    w.tasarim_yukle(dict(A=B), "T1"); hesap_bekle(w, 120)
    ad_i, I = tablo(w, "ISIL"); ust = [k for k in I if k.startswith("▲ Dış rotor")]; kac = (w.s.get("isil") or {}).get("kacak")
    kaydet("Dış rotor ısıl: sekme adı + '▲ Dış rotor: üst sınır, kötümser' (+ denge yoksa ▲)", "dış rotor" in ad_i and bool(ust) and (not kac or "▲ Isıl denge yok" in I),
           "%s | %s | kaçak = %s" % (ad_i, ust, kac))
    ekran(w, "g5_dis_rotor_isil")
    # 7) doğrulama kartı
    w.git("femms"); bekle(0.3); d = w.sayfa("femms")
    acik = [l.text() for l in d.findChildren(QLabel) if "çalışma noktası endüktansını kullanır" in l.text()]
    kaydet("Doğrulama: endüktans kartı 'program çalışma noktası endüktansını kullanır'", bool(acik) and "28 motorun 23'ünde" in acik[0], (acik or [""])[0][:140])
    open(os.path.join(KOK, "sinama", "arayuz5_sonuc.md"), "w", encoding="utf-8").write("| Sınama | Sonuç | Ayrıntı |\n|---|---|---|\n" + "\n".join("| %s | %s | %s |" % x for x in sonuc) + "\n")
    print("TOPLAM: %d/%d" % (sum(1 for x in sonuc if x[1] == "✔"), len(sonuc)), flush=True)
    w.degisik = False; w.hesapci.kapat(); w.toplu.kapat(); w.tarayici.kapat(); w.perfci.kapat(); os._exit(0)
