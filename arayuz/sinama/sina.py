# Arayüz sınaması (ekransız): python3 sinama/sina.py  -> sinama/ekran/*.png, sinama/cikti/*
import os, sys, time, json, glob, traceback
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, KOK)
os.environ["APPDATA"] = os.path.join(KOK, "sinama", "appdata")
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtGui import QFont

def bekle(sn):
    l = QEventLoop(); QTimer.singleShot(int(sn * 1000), l.quit); l.exec()

def hesap_bekle(w, en=60):
    t = time.time(); bekle(0.3)
    while (w.hesapci.mesgul() or w.zaman.isActive()) and time.time() - t < en: bekle(0.2)
    bekle(0.3)

if __name__ == "__main__":
    import multiprocessing as mp; mp.freeze_support()
    app = QApplication(sys.argv); app.setFont(QFont("Inter", 10))
    import ana as AN
    EK = os.path.join(KOK, "sinama", "ekran"); CI = os.path.join(KOK, "sinama", "cikti"); os.makedirs(EK, exist_ok=True); os.makedirs(CI, exist_ok=True)
    sec = sys.argv[1:] or ["hepsi"]
    def cek(w, ad): app.processEvents(); w.grab().save(os.path.join(EK, ad + ".png")); print("  ekran:", ad, flush=True)
    w = AN.Ana(koyu=True); w.show(); hesap_bekle(w)
    print("varsayılan tasarım:", w.durum.text()[:150], flush=True)
    T2 = json.load(open(glob.glob(os.path.join(KOK, "..", "hakem", "motorlar", "T2_*.json"))[0], encoding="utf-8"))
    w.tasarim_yukle(T2, "T2 Endüstriyel iç rotor"); hesap_bekle(w); print("T2:", w.durum.text()[:150])
    for iid, ad, ust in AN.AGAC:
        if not ust: continue
        try: w.git(iid); bekle(0.15); cek(w, "k_" + iid)
        except Exception: print("HATA sayfa", iid); traceback.print_exc()
    # girdi değişikliği + otomatik hesap
    sf = w.sayfa("slot"); w.git("slot"); sf.sec("Hs2"); sf._degisti("Hs2", "12,5"); hesap_bekle(w); print("Hs2=12,5 ->", w.durum.text()[:120])
    sf._degisti("Hs2", "abc"); print("hatalı değer:", sf.kutular["Hs2"][2].text()); cek(w, "k_slot_hatali")
    # tema
    w.tema_degistir(); w.git("sonuc"); bekle(0.2); cek(w, "a_sonuc")
    w.git("grafik"); bekle(0.2); cek(w, "a_grafik"); w.git("rapor"); cek(w, "a_rapor"); w.git("pole"); cek(w, "a_pole"); w.git("winding"); cek(w, "a_winding")
    w.tema_degistir()
    # çıktılar
    print("rapor:", w.disa("rapor", os.path.join(CI, "T2.html"))); print("dxf:", w.disa("dxf", os.path.join(CI, "T2.dxf"))); print("stl:", w.disa("stl", CI))
    print("föy:", w.disa("foy", os.path.join(CI, "T2_foy.csv"))); w.kaydet(os.path.join(CI, "T2.motor.json"))
    # arşiv
    w.arsive_ekle("T2 deneme"); w.git("arsiv"); w.sayfa("arsiv").yenile(); bekle(0.2); cek(w, "k_arsiv_dolu")
    # sakla + karşılaştır
    w.sakla(); w.sayfa("slot")._degisti("Hs2", "11"); hesap_bekle(w); w.git("sonuc"); bekle(0.2); cek(w, "k_sonuc_sakli")
    # devir taraması
    if "hepsi" in sec or "tarama" in sec:
        w.git("grafik"); t = time.time()
        while (w.hesapci.mesgul() or not w.s) and time.time() - t < 90: bekle(0.2)      # hesap bitmeden tarama başlamaz
        w.devir_taramasi(); t = time.time()
        while w.tarayici.calisiyor() and time.time() - t < 300: bekle(0.5)      # 3. turdan beri devir taraması tarayici ile
        print("tarama:", len(w.egri or []), "nokta"); bekle(0.3); cek(w, "k_grafik_tarama")
    # örnek motorlar
    for k in list(AN.ORNEK):
        w.git("ornekler"); o = w.sayfa("ornekler"); o.lst.setCurrentRow(list(AN.ORNEK).index(k)); o.ac(); hesap_bekle(w)
        w.git("ornekler"); o.goster(k); bekle(0.2); print("örnek", k[:30], "->", w.durum.text()[:140]); cek(w, "k_ornek_" + k[:8].replace(" ", "_").replace(",", ""))
    w.disa("rapor", os.path.join(CI, "hyperion2.html"))
    # kapsam dışı
    w.A["_on_dizilim"] = True; w.A["dizilim"] = "Halbach, kutup başına 2 parça"; w.girdi(None, None); w.hesapla(); w.git("sonuc"); bekle(0.2); cek(w, "k_red"); print("red:", w.red)
    # kullanıcı malzemesi
    import kullanici_malzeme as KM
    KM.kaydet("Deneme sacı", dict(tur="sac", kal=0.35, rho=7650, ozdirenc=52, JH=[[0.5, 60], [1.0, 120], [1.5, 900], [1.8, 9000]]))
    w.git("kutup"); m = w.sayfa("kutup"); m._liste(); m.sec("Deneme sacı"); bekle(0.2); cek(w, "k_malzeme_kullanici")
    m.tur.setCurrentIndex(2); m.sec("N42SH"); bekle(0.2); cek(w, "k_malzeme_miknatis")
    w.degisik = False; w.hesapci.kapat(); w.toplu.kapat(); print("BİTTİ", flush=True); os._exit(0)
