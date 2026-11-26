# Arayüz sınaması 6 (ekransız): Örnek motorlar > tezgâh ölçümüyle karşılaştırma (26.11) ve doğruluk yazılarının tek kaynaktan gelmesi.
import os, sys, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, KOK); sys.path.insert(0, os.path.join(KOK, "sinama"))
os.environ["APPDATA"] = os.path.join(KOK, "sinama", "appdata")
from sina import bekle, hesap_bekle
from PySide6.QtWidgets import QApplication

if __name__ == "__main__":
    import multiprocessing as mp; mp.freeze_support(); app = QApplication(sys.argv)
    import ana as AN, alanlar as AL, dogruluk, denetim
    EK = os.path.join(KOK, "sinama", "ekran"); os.makedirs(EK, exist_ok=True); sonuc = []
    def kaydet(ad, ok, ne): sonuc.append((ad, "✔" if ok else "✖", str(ne).replace("|", "/"))); print(("✔ " if ok else "✖ ") + ad + ": " + str(ne), flush=True)
    w = AN.Ana(AL.varsayilan(), koyu=False); w.resize(1500, 1000); w.show(); hesap_bekle(w, 90)
    # 1) doğruluk yazıları tek kaynaktan
    c = dogruluk.cumle(); D = [d for d in denetim.denetle(w.A, w.s, w.E) if d[1] == "Doğruluk kapsamı"]
    kaydet("Doğruluk kapsamı yazısı dogrulama.json'dan", bool(D) and c in D[0][2] and "28 motorda" not in D[0][2], D[0][2][:150] if D else "yok")
    # 2) ölçüm karşılaştırması
    w.git("ornekler"); o = w.sayfa("ornekler"); bekle(0.3)
    k = next(x for x in [o.lst.item(i).text() for i in range(o.lst.count())] if "Hyperion" in x and "Durum 1" in x)
    o.lst.setCurrentRow([o.lst.item(i).text() for i in range(o.lst.count())].index(k)); bekle(0.3)
    t0 = time.time(); o._olcum_baslat(k); bekle(0.5)
    while o.ok_isci.calisiyor() and time.time() - t0 < 300: bekle(0.5)
    r = o.ok_onbellek.get(k) or {}; R = r.get("satirlar") or []
    dn = [abs(x["n_prog"] / x["n_olc"] - 1) * 100 for x in R if x["n_prog"] is not None]
    kaydet("Hyperion Durum 1: program her ölçüm noktasında hesaplandı", len(R) == len(o.ok_onbellek and __import__("sayfa_diger").ORNEK[k]["olcum"]["T"]) and len(dn) == len(R),
           "%d nokta, %s s; devir farkı en çok %%%.1f" % (len(R), round(time.time() - t0), max(dn) if dn else -1))
    kaydet("Devir farkı ±%5 içinde (Durum 1, bilinen sonuç %2,6-4,2)", bool(dn) and max(dn) <= 5, ["%.1f" % x for x in dn])
    yazi = o.ok_l.text(); kaydet("Durum yazısı ✔ bitti", yazi.startswith("✔"), yazi)
    w.sayfa("ornekler").grab().save(os.path.join(EK, "g6_olcum_kiyas.png"))
    open(os.path.join(KOK, "sinama", "arayuz6_sonuc.md"), "w", encoding="utf-8").write("| Sınama | Sonuç | Ayrıntı |\n|---|---|---|\n" + "\n".join("| %s | %s | %s |" % x for x in sonuc) + "\n")
    print("TOPLAM: %d/%d" % (sum(1 for x in sonuc if x[1] == "✔"), len(sonuc)), flush=True)
    w.degisik = False; w.hesapci.kapat(); w.toplu.kapat(); w.tarayici.kapat(); w.perfci.kapat(); o.ok_isci.kapat(); os._exit(0)
