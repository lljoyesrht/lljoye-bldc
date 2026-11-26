# Arayüz sınaması 3 (ekransız): açılır liste genişliği, 4-5 anlamlı basamak, Enter, tutarsız ölçü, devir taraması (motor.tarama),
# grafik okuma (GrafikOkuyucu), Doğrulama sayfası, FEMM sayfası (FEMM yok / sonuç gösterimi), tema geçiş süresi.
# Gerçek FEMM taraması yalnız LLJOYE_FEMM_SINA=1 ise (T2, 12/0 adım, ~2-3 dk).
import os, sys, time, json, glob
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, KOK); sys.path.insert(0, os.path.join(KOK, "sinama"))
os.environ["APPDATA"] = os.path.join(KOK, "sinama", "appdata")
from sina import bekle, hesap_bekle
from PySide6.QtWidgets import QApplication

if __name__ == "__main__":
    import multiprocessing as mp; mp.freeze_support(); app = QApplication(sys.argv)
    import ana as AN, ortak, femm as FM
    from PySide6.QtTest import QTest
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLineEdit, QTabWidget
    from matplotlib.backend_bases import MouseEvent
    EK = os.path.join(KOK, "sinama", "ekran"); os.makedirs(EK, exist_ok=True); sonuc = []
    def kaydet(ad, ok, ne): sonuc.append((ad, "✔" if ok else "✖", ne)); print(("✔ " if ok else "✖ ") + ad + ": " + ne, flush=True)
    T2 = json.load(open(glob.glob(os.path.join(KOK, "..", "hakem", "motorlar", "T2_*.json"))[0], encoding="utf-8"))
    w = AN.Ana(T2["A"], koyu=True); w.resize(1300, 900); w.show(); hesap_bekle(w)
    # 1) sayı yazımı
    ok = ortak.anlamli(0.0123456) == "0,012346" and ortak.anlamli(1234.567) == "1234,6" and ortak.anlamli(26683.78) == "26684"
    kaydet("4-5 anlamlı basamak, virgül", ok, "%s | %s | %s" % (ortak.anlamli(0.0123456), ortak.anlamli(1234.567), ortak.anlamli(26683.78)))
    # 2) açılır liste: en uzun seçenek sığıyor mu
    w.git("stator"); g = w.sayfa("stator"); bekle(0.3)
    cb = [c for c in g.findChildren(ortak.GenisCombo)]
    ok = bool(cb)
    for c in cb:
        c.showPopup(); bekle(0.05); en = max(c.fontMetrics().horizontalAdvance(c.itemText(i)) for i in range(c.count())); ok = ok and c.view().width() >= en; c.hidePopup()
    kaydet("Açılır liste en uzun yazı kadar geniş + ipucu", ok and all(c.toolTip() for c in cb), "%d kutu" % len(cb))
    # 3) Enter hemen işler
    w.git("machine"); g = w.sayfa("machine"); bekle(0.2)
    le = [x for x in g.findChildren(QLineEdit) if x.isVisible()][0]; eski = le.text(); le.setFocus(); le.selectAll(); QTest.keyClicks(le, eski); QTest.keyClick(le, Qt.Key_Return)
    kaydet("Enter girdiyi hemen işler", w.hesapci.mesgul() or not w.zaman.isActive(), "hesap başladı" if w.hesapci.mesgul() else "zamanlayıcı bekliyor değil")
    hesap_bekle(w)
    # 4) tutarsız ölçü: şeklin üstünde yazı
    w.girdi("Bs0", 10.0, hemen=True); bekle(0.3); w.git("slot"); g = w.sayfa("slot"); g.yenile(); bekle(0.3)          # ağız oluktan geniş
    kaydet("Tutarsız ölçü yazısı", g.sekil_hata.isVisible() and "Ölçüler tutarsız" in g.sekil_hata.text(), g.sekil_hata.text()[:90]); w.grab().save(os.path.join(EK, "e_tutarsiz.png"))
    w.girdi("Bs0", T2["A"]["Bs0"], hemen=True); hesap_bekle(w)
    # 5) devir taraması
    t0 = time.time(); w.devir_taramasi(7, 20, 150)
    while w.tarayici.calisiyor() and time.time() - t0 < 120: bekle(0.3)
    bekle(0.5); eg = w.egri or []
    gs = w.sayfa("grafik"); w.git("grafik"); gs.sekme_sec(gs.HIZ); bekle(0.3)        # 4. turdan beri son sekme Isıl; hız sekmesi adıyla seçilir
    kutu = gs.sekme.currentWidget().findChildren(ortak.GrafikKutusu)
    b, sat = kutu[0].veri() if kutu else ([], [])
    kaydet("Devir taraması (7 nokta, %20-150)", len(eg) == 7 and any("en yüksek verim" in str(s[-1]) for s in sat), "%d nokta, %s s" % (len(eg), round(time.time() - t0)))
    w.grab().save(os.path.join(EK, "e_tarama.png"))
    # 6) grafik okuma: her sekmede fare gezinince değer kutusu
    oku = []
    for i in range(gs.sekme.count()):
        gs.sekme.setCurrentIndex(i); bekle(0.2)
        for gk in gs.sekme.currentWidget().findChildren(ortak.GrafikKutusu) or ([gs.sekme.currentWidget()] if isinstance(gs.sekme.currentWidget(), ortak.GrafikKutusu) else []):
            cv = gk.cv; ax = cv.figure.axes[0]; bb = ax.bbox; x, y = bb.x0 + bb.width * 0.4, bb.y0 + bb.height * {"Kayıplar": 0.8, "Isıl": 0.3}.get(gs.sekme.tabText(i), 0.5)
            cv.callbacks.process("motion_notify_event", MouseEvent("motion_notify_event", cv, x, y))
            cv.callbacks.process("button_press_event", MouseEvent("button_press_event", cv, x, y, button=1))
            oku.append(bool(gk.ok.sabit))
            cv.callbacks.process("button_press_event", MouseEvent("button_press_event", cv, x, y, button=1)); oku[-1] = oku[-1] and not gk.ok.sabit
    kaydet("Grafik okuma (gez, tıkla sabitle, tekrar tıkla kaldır)", all(oku) and len(oku) >= 4, "%d grafik" % len(oku))
    # 7) doğrulama sayfası
    w.git("femms"); bekle(0.3); d = w.sayfa("femms"); from PySide6.QtWidgets import QTableWidget
    tw = d.findChildren(QTableWidget)[0]; oz = [l.text() for l in d.findChildren(type(AN.QLabel())) if "K_E 29" in l.text()]
    kaydet("Doğrulama: FEMM ile kıyas", tw.rowCount() == 29 and bool(oz), "%d satır; %s" % (tw.rowCount(), (oz or [""])[0][:80])); w.grab().save(os.path.join(EK, "e_dogrulama.png"))
    # 8) FEMM sayfası: FEMM yoksa yazı
    gercek = FM.femm_yolu; FM.femm_yolu = lambda: None; w.git("femm"); f = w.sayfa("femm"); f.yenile(); bekle(0.2)
    kaydet("FEMM yoksa yazı + femm.info", "bulunamadı" in f.yol_l.text() and not f.bas.isEnabled(), f.yol_l.text()[:80]); w.grab().save(os.path.join(EK, "e_femm_yok.png"))
    FM.femm_yolu = gercek
    # 9) FEMM gerçek tarama (isteğe bağlı)
    if os.environ.get("LLJOYE_FEMM_SINA") == "1" and FM.femm_yolu():
        f.yenile(); f.sp1.setValue(12); f.sp2.setValue(0); f.baslat(); t0 = time.time()
        while f.isci.calisiyor() and time.time() - t0 < 590: bekle(1)
        r = getattr(w, "femm_son", None) or {}
        ke = r.get("KE"); kaydet("FEMM T2 yüksüz (12 adım)", bool(ke) and abs(ke / 0.12401 - 1) < 0.02, "K_E %s (hakem 0,12401), %s s" % (ke, round(time.time() - t0)))
        w.grab().save(os.path.join(EK, "e_femm_T2.png"))
    # 10) tema geçişi
    w.git("sonuc"); bekle(0.3); t0 = time.time(); w.tema_degistir(); app.processEvents(); s1 = time.time() - t0
    t0 = time.time(); w.tema_degistir(); app.processEvents(); s2 = time.time() - t0
    kaydet("Tema geçişi hızlı", s1 < 0.8 and s2 < 0.8, "%.2f s / %.2f s" % (s1, s2))
    open(os.path.join(KOK, "sinama", "arayuz3_sonuc.md"), "w", encoding="utf-8").write("| Sınama | Sonuç | Ayrıntı |\n|---|---|---|\n" + "\n".join("| %s | %s | %s |" % x for x in sonuc) + "\n")
    w.degisik = False; w.hesapci.kapat(); w.toplu.kapat(); w.tarayici.kapat(); os._exit(0)
