# ikinci sınama: açık tema, devir taraması, sihirbaz (kısa), kapsam reddi
import os, sys, time, json, glob
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, KOK); sys.path.insert(0, os.path.join(KOK, "sinama"))
os.environ["APPDATA"] = os.path.join(KOK, "sinama", "appdata")
from sina import bekle, hesap_bekle
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont
if __name__ == "__main__":
    import multiprocessing as mp; mp.freeze_support()
    app = QApplication(sys.argv); app.setFont(QFont("Inter", 10))
    import ana as AN
    EK = os.path.join(KOK, "sinama", "ekran")
    def cek(w, ad): app.processEvents(); w.grab().save(os.path.join(EK, ad + ".png")); print("  ekran:", ad, flush=True)
    T2 = json.load(open(glob.glob(os.path.join(KOK, "..", "hakem", "motorlar", "T2_*.json"))[0], encoding="utf-8"))
    w = AN.Ana(T2["A"], koyu=False); w.ad = "T2"; w.show(); hesap_bekle(w); print(w.durum.text(), flush=True)
    for i in ("slot", "sonuc", "grafik", "rapor", "hesap", "foy", "kutup"): w.git(i); bekle(0.2); cek(w, "b_" + i)
    w.tema_degistir(); w.git("grafik"); bekle(0.2); cek(w, "b_tema_koyu_grafik"); w.tema_degistir(); w.git("rapor"); bekle(0.2); cek(w, "b_tema_acik_rapor")
    w.git("grafik"); t = time.time()
    while (w.hesapci.mesgul() or not w.s) and time.time() - t < 60: bekle(0.2)       # tema değişince hesap yenilenebilir; bitmeden tarama başlamaz
    w.devir_taramasi(); t = time.time()
    while w.tarayici.calisiyor() and time.time() - t < 300: bekle(0.5)      # 3. turdan beri devir taraması tarayici (TekIs) ile
    print("tarama:", [(round(x["n"]), round(x["T"], 3)) for x in (w.egri or [])], w.durum.text()[:200], flush=True); bekle(0.3); cek(w, "b_grafik_tarama")
    from sihirbaz import Sihirbaz
    s = Sihirbaz(w); s.show(); s.hedef.setCurrentIndex(3); s.nmax.setValue(9); s.baslat(); t = time.time()
    while s.toplu.calisiyor() and time.time() - t < 400: bekle(0.5)
    while not s.uygula.isVisible() and time.time() - t < 400: bekle(0.5)
    print("sihirbaz:", s.pl.text(), "|", s.en_iyi.text(), flush=True); cek(s, "b_sihirbaz"); s._uygula(); hesap_bekle(w); print("uygulandı:", w.durum.text(), w.A["zs"], w.A["L"], flush=True)
    w.A["_on_dizilim"] = True; w.A["dizilim"] = "Halbach, kutup başına 2 parça"; w.girdi(None, None); w.hesapla(); w.git("sonuc"); bekle(0.2); cek(w, "b_red"); print("red:", w.red, flush=True)
    w.degisik = False; w.hesapci.kapat(); w.toplu.kapat(); s.toplu.kapat(); print("BİTTİ", flush=True); os._exit(0)
