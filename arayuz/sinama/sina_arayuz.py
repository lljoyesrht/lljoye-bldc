# Arayüz sınaması 2 (ekransız): aç/kaydet ve arşiv gidiş-dönüşü, rapor/DXF/STL, ısıl sekme, örnek motor (eşdeğer sac), İngilizce eski dosya
import os, sys, time, json, glob, struct, collections
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, KOK); sys.path.insert(0, os.path.join(KOK, "sinama"))
os.environ["APPDATA"] = os.path.join(KOK, "sinama", "appdata")
from sina import bekle, hesap_bekle
from PySide6.QtWidgets import QApplication

def stl_kapali(f):
    b = open(f, "rb").read(); n = struct.unpack("<I", b[80:84])[0]; K = collections.Counter()
    for i in range(n):
        v = struct.unpack("<12f", b[84 + 50 * i: 84 + 50 * i + 48])[3:]; P = [tuple(round(x, 4) for x in v[j:j + 3]) for j in (0, 3, 6)]
        for a, c in ((0, 1), (1, 2), (2, 0)): K[tuple(sorted((P[a], P[c])))] += 1
    return n, sum(1 for v in K.values() if v != 2)

if __name__ == "__main__":
    import multiprocessing as mp; mp.freeze_support(); app = QApplication(sys.argv)
    import ana as AN, arsiv as AR
    CI = os.path.join(KOK, "sinama", "cikti"); os.makedirs(CI, exist_ok=True); EK = os.path.join(KOK, "sinama", "ekran")
    sonuc = []
    def kaydet(ad, ok, ne): sonuc.append((ad, "✔" if ok else "✖", ne)); print(("✔ " if ok else "✖ ") + ad + ": " + ne, flush=True)
    T2 = json.load(open(glob.glob(os.path.join(KOK, "..", "hakem", "motorlar", "T2_*.json"))[0], encoding="utf-8"))
    w = AN.Ana(T2["A"], koyu=True); w.ad = "T2 sınama"; w.show(); hesap_bekle(w)
    kaydet("Açılış hesabı", w.s is not None, w.durum.text()[:90])
    # kaydet / aç gidiş-dönüş
    yol = os.path.join(CI, "gidis_donus.motor.json"); A0 = dict(w.A); w.kaydet(yol)
    w.A["zs"] = 30; w.girdi(None, None); hesap_bekle(w); w.degisik = False; w.ac(yol); hesap_bekle(w)
    fark = [k for k in A0 if A0[k] != w.A.get(k)]; kaydet("Kaydet → aç gidiş-dönüş", not fark, "fark yok" if not fark else "farklı: %s" % fark[:5])
    # arşiv gidiş-dönüş
    n0 = len(AR.liste()); w.arsive_ekle("Sınama arşiv kaydı"); L = AR.liste()
    k = next(x for x in L if x["ad"] == "Sınama arşiv kaydı"); A_ar = AR.oku(k["id"])["veri"]["A"]
    fark = [kk for kk in A0 if A0[kk] != A_ar.get(kk)]; kaydet("Arşive ekle → oku", len(L) == n0 + 1 and not fark, "%d kayıt, girdiler %s" % (len(L), "aynı" if not fark else "farklı"))
    w.git("arsiv"); s_ar = w.sayfa("arsiv"); s_ar.yenile(); s_ar.tw.selectRow([x["ad"] for x in s_ar.L].index("Sınama arşiv kaydı")); w.A["zs"] = 30; s_ar.ac(); hesap_bekle(w)
    kaydet("Arşivden aç", w.A.get("zs") == A0["zs"] and w.s is not None, "zs = %s, %s" % (w.A.get("zs"), w.durum.text()[:60]))
    AR.sil(k["id"])
    # çıktılar
    r = w.disa("rapor", os.path.join(CI, "s2_T2.html")); h = open(r, encoding="utf-8").read()
    kaydet("HTML rapor", all(x in h for x in ("ISINMA", "Kontroller", "Dalga şekilleri", "Sargı talimatı", "Demir kaybı (k_ü")), "%d kB" % (len(h) // 1024))
    d = w.disa("dxf", os.path.join(CI, "s2_T2.dxf")); t = open(d).read(); kaydet("DXF", t.count("\nLINE\n") > 50 and "MIKNATIS" in t and t.rstrip().endswith("EOF"), "%d satır" % t.count("\n"))
    fs = w.disa("stl", CI); ok = True; ne = []
    for f in fs: n, tek = stl_kapali(f); ok &= tek == 0; ne.append("%s %d üçgen" % (os.path.basename(f).split("_")[-1], n))
    kaydet("STL (kapalı yüzey)", ok, ", ".join(ne))
    fy = w.disa("foy", os.path.join(CI, "s2_T2_foy.csv")); kaydet("Föy CSV", "ISINMA" in open(fy, encoding="utf-8-sig").read(), os.path.basename(fy))
    # ısıl sekme + k_uretim açıklaması
    w.git("sonuc"); ss = w.sayfa("sonuc"); adlar = [ss.sekme.tabText(i) for i in range(ss.sekme.count())]
    ss.sekme.setCurrentIndex(next(i for i, x in enumerate(adlar) if x.startswith("ISIL"))); bekle(0.2); w.grab().save(os.path.join(EK, "d_isil.png"))
    tw = ss.sekme.widget(0); demir = [tw.item(i, 3).text() for i in range(tw.rowCount()) if tw.item(i, 0).text().startswith("Demir kaybı")]
    kaydet("Isıl sekme + k_ü açıklaması", any(x.startswith("ISIL") for x in adlar) and demir and "k_ü = 1,5" in demir[0], demir[0][:80] if demir else "yok")
    # yük tipi uyarısı kalktı mı
    w.A["yuk"] = "Sabit güç"; w.girdi(None, None); hesap_bekle(w); kaydet("Yük tipi uyarısı kaldırıldı", not any(b == "Yük tipi" for b, _ in w.kapsam_uyari), "kapsam uyarıları: %s" % [b for b, _ in w.kapsam_uyari])
    # örnek motor: tez24 (eşdeğer sac), program sütunu dolu
    w.git("ornekler"); o = w.sayfa("ornekler"); o.lst.setCurrentRow(0); o.ac(); hesap_bekle(w); w.git("ornekler"); o.goster(o.lst.currentItem().text()); bekle(0.3)
    from PySide6.QtWidgets import QTableWidget
    tws = o.findChildren(QTableWidget); tw = tws[-1] if tws else None
    dolu = tw is not None and any(tw.item(i, 3) and tw.item(i, 3).text() not in ("", "—") for i in range(tw.rowCount()))
    bas = tw.horizontalHeaderItem(3).text() if tw else ""
    kaydet("Örnek tez24: program sütunu dolu + eşdeğer notu", dolu and "eşdeğer" in bas, bas.replace("\n", " ")); w.grab().save(os.path.join(EK, "d_ornek_tez24.png"))
    # İngilizce eski dosya (4S)
    d4 = json.load(open(glob.glob(os.path.join(KOK, "..", "hakem", "motorlar", "*4S*.json"))[0], encoding="utf-8"))
    w.degisik = False; w.tasarim_yukle(d4, "4S"); hesap_bekle(w)
    kaydet("İngilizce eski dosya (4S) okunuyor", w.A["pos"] == "Dış rotor", "pos = %s; %s" % (w.A["pos"], (w.hatalar or ["hesaplandı"])[0][:90]))
    open(os.path.join(KOK, "sinama", "arayuz_sonuc.md"), "w", encoding="utf-8").write("| Sınama | Sonuç | Ayrıntı |\n|---|---|---|\n" + "\n".join("| %s | %s | %s |" % x for x in sonuc) + "\n")
    w.degisik = False; w.hesapci.kapat(); w.toplu.kapat(); os._exit(0)
