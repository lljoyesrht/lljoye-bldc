# sihirbaz: boş bırakılanı program seçer (T2, dış çap 80 mm) + kısa arama
import os, sys, time, json, glob
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, KOK); sys.path.insert(0, os.path.join(KOK, "sinama"))
os.environ["APPDATA"] = os.path.join(KOK, "sinama", "appdata")
from sina import bekle, hesap_bekle
from PySide6.QtWidgets import QApplication
if __name__ == "__main__":
    import multiprocessing as mp; mp.freeze_support(); app = QApplication(sys.argv)
    import ana as AN
    T2 = json.load(open(glob.glob(os.path.join(KOK, "..", "hakem", "motorlar", "T2_*.json"))[0], encoding="utf-8"))
    w = AN.Ana(T2["A"], koyu=True); w.show(); hesap_bekle(w)
    from sihirbaz import Sihirbaz
    s = Sihirbaz(w); s.resize(1000, 900); s.show(); s.bos_sec.setChecked(True); s.bk["D"].setText("80"); s.hedef.setCurrentIndex(3); s.nmax.setValue(12)
    bekle(0.2); s.grab().save(os.path.join(KOK, "sinama", "ekran", "c_sihirbaz_form.png"))
    s.baslat(); t = time.time(); print(s.bas_l.text()[:400].replace("<br>", "\n"), flush=True)
    while not s.uygula.isVisible() and time.time() - t < 400: bekle(0.5)
    print("sihirbaz:", s.pl.text(), "|", s.en_iyi.text(), flush=True); s.grab().save(os.path.join(KOK, "sinama", "ekran", "c_sihirbaz_sonuc.png"))
    s._uygula(); hesap_bekle(w); print("uygulandı:", w.durum.text(), {k: w.A[k] for k in ("Sod", "Sid", "Rod", "Rid", "L", "zs", "dw", "lm", "wt", "Hs2")}, flush=True)
    w.degisik = False; w.hesapci.kapat(); w.toplu.kapat(); s.toplu.kapat(); os._exit(0)
