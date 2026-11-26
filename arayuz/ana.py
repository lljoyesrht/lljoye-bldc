# -*- coding: utf-8 -*-
"""lljoye BLDC Motor Tasarım v4 – ana pencere (PySide6).
Eski programla aynı kullanım: soldaki ağaçtan girdi sayfaları (sağda şekil), sonuç tabloları, sorunlar, grafikler, hesap adımları, formüller, föy,
FEMM, Motor Arşivim, dışa aktar (HTML rapor, DXF, STL), malzeme kütüphanesi, örnek motorlar, sihirbaz, destek.
Hesap: yeni/motor.py analiz(A), AYRI SÜREÇTE (isci.py): arayüz donmaz; girdi değişince kendiliğinden yenilenir."""
import copy, json, os, sys
KOK = os.path.dirname(os.path.abspath(__file__)); YENI = os.path.normpath(os.path.join(KOK, "..", "yeni"))
for d in (YENI, KOK):
    if d not in sys.path: sys.path.insert(0, d)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QPixmap, QAction, QKeySequence
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton, QHBoxLayout, QVBoxLayout, QTreeWidget, QTreeWidgetItem,
                               QStackedWidget, QProgressBar, QFileDialog, QInputDialog, QMessageBox)
import tema as TM, alanlar as AL, kapsam, geo, ek_hesap, denetim, cikti as CK, arsiv as AR, kullanici_malzeme as KM
from isci import Hesapci, Toplu, TekIs, _tara, _perf
from sayfa_girdi import GirdiSayfasi
from sayfa_sonuc import SonucSayfasi, SorunSayfasi, GrafikSayfasi, AdimSayfasi, FormulSayfasi, FoySayfasi
from sayfa_diger import ArsivSayfasi, DisaSayfasi, MalzemeSayfasi, OrnekSayfasi, FemmSayfasi, FemmSonucSayfasi, DestekSayfasi, ornek_femm, ORNEK
from cikti import sy

AGAC = [list(x) for x in AL.V["AGAC"]]
AGAC.insert([x[0] for x in AGAC].index("destek"), ["ornekler", "Örnek motorlar", "diger"])
for _x in AGAC:
    if _x[0] == "femms": _x[1] = "Doğrulama: FEMM ile kıyas"
GRUPLAR = ("motor", "sonuclar", "femmust", "diger")
SONUC_SAYFA = {"sonuc": SonucSayfasi, "rapor": SorunSayfasi, "grafik": GrafikSayfasi, "hesap": AdimSayfasi, "formul": FormulSayfasi, "foy": FoySayfasi}
DIGER_SAYFA = {"arsiv": ArsivSayfasi, "disa": DisaSayfasi, "kutup": MalzemeSayfasi, "ornekler": OrnekSayfasi, "femm": FemmSayfasi, "femms": FemmSonucSayfasi, "destek": DestekSayfasi}
EK_QSS = """
QLabel#hata_yazi {{ color: {hata}; font-weight: 700; }}
QLineEdit[hatali="true"] {{ border: 2px dashed {hata}; }}
QLabel#slogan_acik {{ font-style: italic; color: {soluk}; }}
"""
KAPSAM_DUGUM = {"dizilim": "pole", "iletim": "circuit", "kontrol": "machine"}


class Baslik(QWidget):
    def __init__(self, ana):
        super().__init__(); self.setObjectName("baslik"); self.setAttribute(Qt.WA_StyledBackground, True)
        h = QHBoxLayout(self); h.setContentsMargins(14, 8, 14, 8); h.setSpacing(8)
        lg = QLabel(); lg.setPixmap(QPixmap(os.path.join(KOK, "veri", "lljoye_logo.png")).scaled(46, 46, Qt.KeepAspectRatio, Qt.SmoothTransformation)); h.addWidget(lg)
        v = QVBoxLayout(); v.setSpacing(0)
        m = QLabel("lljoye  BLDC Motor Tasarım"); m.setObjectName("marka"); v.addWidget(m)
        g = QLabel("Geliştiren: %s   ·   <i>%s</i>" % (CK.GELISTIREN, AL.V["SLOGAN"])); g.setObjectName("gelistiren"); v.addWidget(g)
        h.addLayout(v); h.addSpacing(14)
        for ad, f in (("Yeni", ana.yeni), ("Aç…", ana.ac), ("Kaydet", ana.kaydet), ("Örnek motorlar", lambda: ana.git("ornekler")),
                      ("Arşive ekle", ana.arsive_ekle), ("Sihirbaz…", ana.sihirbaz)):
            b = QPushButton(ad); b.clicked.connect(lambda _=False, ff=f: ff()); h.addWidget(b)
        h.addStretch(1)
        self.tema_d = QPushButton("☀  Açık tema" if ana.t["ad"] == "koyu" else "☾  Koyu tema"); self.tema_d.clicked.connect(ana.tema_degistir); h.addWidget(self.tema_d)
        hs = QPushButton("▶  Hesapla"); hs.setObjectName("hesapla"); hs.clicked.connect(lambda: ana.hesapla(hemen=True)); h.addWidget(hs)
        self.ana = ana

    def tema(self): self.tema_d.setText("☀  Açık tema" if self.ana.t["ad"] == "koyu" else "☾  Koyu tema")


class Ana(QMainWindow):
    def __init__(self, A=None, koyu=True, otomatik=True):
        super().__init__()
        KM.yukle()
        self.t = dict(TM.KOYU if koyu else TM.ACIK); self.otomatik = otomatik
        self._qss = {ad: TM.qss(T) + EK_QSS.format(**T) for ad, T in (("koyu", TM.KOYU), ("acik", TM.ACIK))}     # iki tema baştan hazır
        self.A = None; self.G = self.W = None; self.s = None; self.E = None; self.D = []; self.hatalar = []; self.red = []; self.kapsam_uyari = []
        self.sakli = None; self.egri = None; self.ornek = None; self.dosya = None; self.ad = "Yeni motor"; self.degisik = False; self.simdiki = None
        self.hesapci = Hesapci(self); self.hesapci.basladi.connect(self._basladi); self.hesapci.ilerledi.connect(self._ilerledi); self.hesapci.bitti.connect(self._bitti)
        self.toplu = Toplu(self)
        self.tarayici = TekIs(self); self.tarayici.ilerledi.connect(self._tarama_ilerledi); self.tarayici.bitti.connect(self._tarama_bitti); self.egri_ayar = (25, 10.0, 200.0)
        # performans eğrisi (0 devirden boşta devre; motor.tarama_devir): her hesaptan sonra kendiliğinden, ayrı süreçte
        self.perf = None; self.perf_n = 30; self.perf_bekleyen = None
        self.perfci = TekIs(self); self.perfci.ilerledi.connect(self._perf_ilerledi); self.perfci.bitti.connect(self._perf_bitti)
        self.zaman = QTimer(self); self.zaman.setSingleShot(True); self.zaman.setInterval(600); self.zaman.timeout.connect(self.hesapla)
        self.setWindowIcon(QIcon(os.path.join(KOK, "veri", "lljoye.ico"))); self.resize(1440, 900)
        self._A_kur(A or AL.varsayilan())
        self.kur(); self.git("machine")
        self.hesapla(hemen=True)

    # ------------------------------------------------------------------ kurulum
    def kur(self):
        QApplication.instance().setStyleSheet(self._qss[self.t["ad"]])
        g = QWidget(); g.setObjectName("govde"); self.setCentralWidget(g)
        v = QVBoxLayout(g); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(0)
        self.baslik = Baslik(self); v.addWidget(self.baslik)
        h = QHBoxLayout(); h.setSpacing(0); v.addLayout(h, 1)
        yan = QFrame(); yan.setObjectName("yan"); yan.setFixedWidth(250); yv = QVBoxLayout(yan); yv.setContentsMargins(10, 12, 10, 10)
        self.agac = QTreeWidget(); self.agac.setHeaderHidden(True); self.agac.setIndentation(14); yv.addWidget(self.agac, 1)
        n = QLabel("✖ HATA = çalışmaz   ▲ UYARI = bak"); n.setObjectName("ipucu"); yv.addWidget(n)
        h.addWidget(yan)
        self.yigin = QStackedWidget(); h.addWidget(self.yigin, 1)
        self.sayfalar = {}; self.ogeler = {}
        for iid, ad, ust in AGAC:
            it = QTreeWidgetItem([ad]); it.setData(0, Qt.UserRole, iid); it.setData(0, Qt.UserRole + 1, ad)
            if not ust:
                f = it.font(0); f.setBold(True); f.setPointSizeF(8.5); it.setFont(0, f); it.setForeground(0, QColor(self.t["soluk"]))
                it.setFlags(it.flags() & ~Qt.ItemIsSelectable); self.agac.addTopLevelItem(it)
            else: self.ogeler[ust].addChild(it)
            self.ogeler[iid] = it
        self.agac.expandAll()
        self.agac.currentItemChanged.connect(lambda it, _: it and self.git(it.data(0, Qt.UserRole)))
        from PySide6.QtWidgets import QStatusBar
        sb = QStatusBar(); self.setStatusBar(sb); self.ilerleme = QProgressBar(); self.ilerleme.setFixedWidth(180); self.ilerleme.setTextVisible(False); self.ilerleme.setRange(0, 0)
        self.durum = QLabel("Hazır."); sb.addWidget(self.durum, 1); sb.addPermanentWidget(self.ilerleme); self.ilerleme.setVisible(self.hesapci.mesgul())
        for tus, f in (("F5", lambda: self.hesapla(hemen=True)), (QKeySequence.Save, self.kaydet)):
            k = QAction(self); k.setShortcut(QKeySequence(tus)); k.triggered.connect(lambda _=False, ff=f: ff()); self.centralWidget().addAction(k)
        self._baslik(); self._agac_isaretle()

    def sayfa(self, iid):
        if iid not in self.sayfalar:
            if iid in AL.DUGUM_AD: w = GirdiSayfasi(self, iid)
            elif iid in SONUC_SAYFA: w = SONUC_SAYFA[iid](self)
            elif iid in DIGER_SAYFA: w = DIGER_SAYFA[iid](self)
            else: w = QLabel("?")
            self.sayfalar[iid] = w; self.yigin.addWidget(w)
        return self.sayfalar[iid]

    def git(self, iid):
        if iid in GRUPLAR: return
        self.simdiki = iid; self.yigin.setCurrentWidget(self.sayfa(iid))
        it = self.ogeler[iid]
        if self.agac.currentItem() is not it: self.agac.setCurrentItem(it)

    def tema_degistir(self):
        """Pencereyi baştan kurmadan tema değişir: renk sözlüğü yerinde güncellenir (bütün sayfalar aynı sözlüğü tutar),
        hazır stil uygulanır; görünmeyen sayfalar atılır (açılınca yeni renkle kurulur), yalnız açık sayfa yeniden kurulur."""
        from shiboken6 import delete
        yeni = TM.ACIK if self.t["ad"] == "koyu" else TM.KOYU; self.t.clear(); self.t.update(yeni); i = self.simdiki or "machine"
        sakla = {k for k, w in self.sayfalar.items() if k == "femm" and w.isci.calisiyor()}
        for k in list(self.sayfalar):
            if k in sakla: continue
            w = self.sayfalar.pop(k); self.yigin.removeWidget(w); delete(w)
        QApplication.instance().setStyleSheet(self._qss[self.t["ad"]])
        for k in sakla: self.sayfalar[k].yenile()
        for iid, it in self.ogeler.items():
            if not it.parent(): it.setForeground(0, QColor(self.t["soluk"]))
        self.baslik.tema(); self.simdiki = None; self.git(i); self._agac_isaretle()

    def sayfayi_yenile(self, iid):
        """sayfayı baştan kurar (varsayılana dönüş, dosya açma)"""
        if iid in self.sayfalar:
            w = self.sayfalar.pop(iid); self.yigin.removeWidget(w); w.deleteLater()
        if self.simdiki == iid: self.git(iid)

    def tum_girdileri_yenile(self):
        for iid in list(self.sayfalar):
            if iid in AL.DUGUM_AD: self.sayfayi_yenile(iid)

    # ------------------------------------------------------------------ girdiler
    def _A_kur(self, A):
        """eski dosyalardaki malzeme adlarını kütüphane adlarına çevirir (bulunamazsa olduğu gibi kalır ve HATA olarak gösterilir)"""
        A = dict(A)
        for a in AL.TUM:
            if a["k"] not in A: A[a["k"]] = a["v"]
            if A[a["k"]] in AL.ESKI_SECENEK: A[a["k"]] = AL.ESKI_SECENEK[A[a["k"]]]
            if a["ek"] and "_on_" + a["k"] not in A: A["_on_" + a["k"]] = False
            if isinstance(a.get("sec"), str) and a["sec"].startswith(("@cekirdek", "@miknatis")):
                k = AL.kutuphane_adi(A[a["k"]], a)
                if k: A[a["k"]] = k
        self.A = A; self._geo()

    def _geo(self):
        try:
            self.G = geo.geometri(self.A); self.W = geo.sargi(self.A, self.G) if not self.G.get("hatalar") else {}
        except Exception as e:
            self.G = dict(hatalar=["Geometri kurulamadı: %s" % e]); self.W = {}
        self.red = kapsam.kapsam_disi(self.A); self.kapsam_uyari = kapsam.uyarilar(self.A)

    def girdi(self, k, v, hemen=False):
        if k is not None: self.A[k] = v
        self.degisik = True; self._geo(); self._baslik()
        for iid, w in self.sayfalar.items():
            if isinstance(w, GirdiSayfasi): w.yenile()
        self._agac_isaretle()
        if (self.G or {}).get("hatalar"): self.hesapla()            # tutarsız ölçü: hesap yok, durum HEMEN yazılsın
        elif self.otomatik: self.zaman.start(0 if hemen else 600)

    # ------------------------------------------------------------------ hesap
    def hesapla(self, hemen=False):
        self.zaman.stop()
        eksik = self._eksik_malzeme(); gh = (self.G or {}).get("hatalar") or []
        if self.red or gh or eksik or (self.W is not None and not gh and not self.W.get("dengeli")):
            self.s = None; self.hatalar = gh + eksik + ([] if gh or (self.W or {}).get("dengeli") else ["Bu oluk/kutup sayısıyla dengeli üç fazlı, dişe sarılı sargı kurulamıyor."])
            self._sonuc_sayfalari(); self._agac_isaretle()
            self.durum.setText("✖ Hesaplanmadı: %s" % ("; ".join(self.red + self.hatalar)[:220])); return
        self.hesapci.hesapla(self.A)

    def _eksik_malzeme(self):
        import malzeme as ML
        E = []
        for a in AL.TUM:
            if isinstance(a.get("sec"), str) and a["sec"].startswith(("@cekirdek", "@miknatis")):
                if (a["ek"] and not self.A.get("_on_" + a["k"])) or a["sekil"] == "shaft": continue
                v = self.A.get(a["k"])
                if not str(v).startswith("(") and "manyetik de" not in str(v).lower() and ML.eski_addan(v) is None:
                    E.append("%s: '%s' kütüphanede yok (kaynaklı katalog verisi yok; uydurma veri konmaz). Kütüphaneden bir malzeme seç ya da kendi malzemeni ekle." % (a["ad"], v))
        return E

    def _basladi(self): self.ilerleme.show()

    def _ilerledi(self, sn):
        self.durum.setText("⏳  Hesaplanıyor… %s s (genelde 5-15 s; ısıl model açıksa biraz daha). Bu arada girdileri değiştirebilirsin; arayüz donmaz." % sy(sn, 1))

    def _bitti(self, s):
        self.ilerleme.hide()
        if s.get("hatalar") or "n" not in s:
            self.s = None; self.hatalar = list(s.get("hatalar") or [s.get("hata", "Hesap sonuç vermedi.")])
            if "KE" in s and "n" not in s: self.hatalar.append("Yüksüz değerler: K_E = %s Vs/rad, boşta devir %s rpm." % (sy(s["KE"], 5), sy(s.get("n0"), 0)))
            self.durum.setText("✖ Hesap sonuç vermedi: %s" % self.hatalar[0][:160])
        else:
            self.s = s; self.hatalar = []; self.E = ek_hesap.ekler(self.A, s); self.D = denetim.denetle(self.A, s, self.E)
            n_h = sum(1 for d in self.D if d[0] == "HATA"); n_u = sum(1 for d in self.D if d[0] == "UYARI") + len(self.kapsam_uyari)
            self.durum.setText("✔ Hesap bitti (%s s): %s rpm, %s Nm, verim %%%s.   %s" % (sy(s.get("_sure", 0), 1), sy(s["n"], 0), sy(s["T"], 3), sy(s["eff"], 1),
                                                                                 ("✖ %d HATA  ▲ %d UYARI" % (n_h, n_u)) if (n_h or n_u) else "Sorun yok."))
        self.egri = None
        self.perf = None
        if self.s: self.performans_taramasi()
        self._sonuc_sayfalari(); self._agac_isaretle()

    def _sonuc_sayfalari(self):
        for iid, w in self.sayfalar.items():
            if iid in SONUC_SAYFA: w.goster()
        if "ornekler" in self.sayfalar:
            o = self.sayfalar["ornekler"]; it = o.lst.currentItem(); it and o.goster(it.text())

    def _agac_isaretle(self):
        hata, uyari = set(), set()
        for k, dg in KAPSAM_DUGUM.items():
            if AL.ANAHTAR[k]["ek"] and not self.A.get("_on_" + k): continue
            if not str(self.A.get(k, AL.ANAHTAR[k]["v"])).startswith(("Radyal", "120", "DC")): hata.add(dg)
        for e in self._eksik_malzeme():
            for a in AL.TUM:
                if e.startswith(a["ad"] + ":"): hata.add(a["sekil"])
        if self.G and self.G.get("hatalar"): hata.update({"stator", "slot"})
        elif self.W is not None and not self.W.get("dengeli"): hata.update({"machine", "winding"})
        for b, m in self.kapsam_uyari: uyari.add({"Yük tipi": "setup", "İlerletme": "circuit", "Sıcaklık": "setup", "Endüktans": "setup"}.get(b, "pole"))
        if self.s is None and (self.hatalar or self.red): hata.add("sonuc")
        if self.s and any(d[0] == "UYARI" for d in self.D): uyari.add("rapor")
        if self.s and any(d[0] == "HATA" for d in self.D): hata.add("rapor")
        for iid, it in self.ogeler.items():
            ad = it.data(0, Qt.UserRole + 1)
            it.setText(0, ("✖ " if iid in hata else "▲ " if iid in uyari else "") + ad)

    def _baslik(self):
        self.setWindowTitle("%s%s - lljoye BLDC Motor Tasarım - Geliştiren: %s" % (self.ad, " *" if self.degisik else "", CK.GELISTIREN))

    def bildir(self, m): self.durum.setText(m)

    def sakla(self):
        if self.s: self.sakli = dict(A=copy.deepcopy(self.A), s=self.s, E=self.E); self._sonuc_sayfalari(); self.bildir("Sonuç saklandı: tablolarda 'Saklanan' sütununda görünür.")

    def femm_satirlari(self):
        r = getattr(self, "femm_son", None)
        if r and r.get("A") == self.A:
            return [("K_E (FEMM, eğiksiz)", r.get("KE"), "Vs/rad"), ("K_T (FEMM)", r.get("KT"), "Nm/A"), ("Cogging tepe-tepe (FEMM)", r.get("cogging_tt"), "Nm"), ("En yüksek moment (FEMM)", r.get("Tmax"), "Nm")]
        if not self.ornek: return None
        f = ornek_femm(self.ornek)
        if not f: return None
        return [("K_E (FEMM)", f.get("KE"), "Vs/rad"), ("K_T (FEMM)", f.get("KT"), "Nm/A"), ("Cogging tepe-tepe", f.get("cogging_tt"), "Nm"), ("En yüksek moment", f.get("Tmax"), "Nm")]

    # ------------------------------------------------------------------ devir taraması
    def devir_taramasi(self, n=25, az=10.0, cok=200.0):
        """motor.tarama: alan çözümü bir kez, nokta başına ~1 s; ayrı süreçte"""
        if not self.s or self.tarayici.calisiyor(): return
        self.egri_ayar = (int(n), float(az), float(cok))
        self.tarayici.baslat(_tara, dict(self.A), int(n), az / 100.0, cok / 100.0)
        self.bildir("⏳ Devir taraması başladı (%d nokta, yük %%%s – %%%s)." % (n, sy(az, 0), sy(cok, 0)))

    def _tarama_ilerledi(self, sn):
        g = self.sayfalar.get("grafik"); g and g.tarama_ilerledi(sn, self.egri_ayar[0])

    def _tarama_bitti(self, r):
        if r.get("hatalar"): self.egri = None; self.bildir("✖ Devir taraması: %s" % r["hatalar"][0][:150])
        else:
            self.egri = r["noktalar"]; self.egri_n0 = r.get("n0")
            self.bildir("✔ Devir taraması bitti: %d nokta, %s s." % (len(self.egri), sy(r.get("_sure", 0), 0)))
        g = self.sayfalar.get("grafik")
        if g: g.goster(); g.sekme_sec(g.HIZ)

    # ------------------------------------------------------------------ performans (0 devirden boşta devre)
    def performans_taramasi(self, n=None):
        """motor.tarama_devir(A, n) ayrı süreçte. Sürerken yeni istek gelirse o bitince yalnız sonuncusu yapılır."""
        if n is not None: self.perf_n = int(n)
        if not self.s: return
        if self.perfci.calisiyor(): self.perf_bekleyen = (copy.deepcopy(self.A), self.perf_n); return
        self._perf_A = copy.deepcopy(self.A); self._perf_istek_n = self.perf_n; self.perf = None
        self.perfci.baslat(_perf, dict(self.A), self.perf_n)
        g = self.sayfalar.get("grafik"); g and g.perf_yenile()

    def perf_gecerli(self):
        """son performans taraması şimdiki girdilere aitse onu, değilse None döndürür"""
        P = self.perf
        return P if P and P.get("_A") == self.A else None

    def _perf_ilerledi(self, sn):
        g = self.sayfalar.get("grafik"); g and g.perf_ilerledi(sn)

    def _perf_bitti(self, r):
        r["_A"] = self._perf_A; r["_n"] = self._perf_istek_n
        if self.perf_bekleyen is not None:
            A, n = self.perf_bekleyen; self.perf_bekleyen = None
            if A == self.A and self.s: self.performans_taramasi(n); return
        self.perf = r
        if r.get("hatalar"): self.bildir("✖ Performans taraması: %s" % r["hatalar"][0][:150])
        g = self.sayfalar.get("grafik"); g and g.perf_yenile()

    def perf_bekle(self, sure=120):
        """rapor için: geçerli performans taraması yoksa başlatır ve bitmesini bekler (arayüz olayları işlenir)"""
        import time
        if self.perf_gecerli() is None and not self.perfci.calisiyor(): self.performans_taramasi()
        t0 = time.time()
        while (self.perfci.calisiyor() or self.perf_bekleyen is not None) and time.time() - t0 < sure:
            QApplication.processEvents(); time.sleep(0.05)
        QApplication.processEvents(); P = self.perf_gecerli()
        return P if P and P.get("noktalar") else None

    # ------------------------------------------------------------------ dosya
    def _kaydetmeli_mi(self):
        if not self.degisik: return True
        r = QMessageBox.question(self, "Kaydedilmemiş değişiklik", "Tasarımda kaydedilmemiş değişiklik var. Kaydedilsin mi?", QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel)
        if r == QMessageBox.Cancel: return False
        if r == QMessageBox.Yes: self.kaydet()
        return True

    def tasarim_yukle(self, veri, ad, ornek=None):
        A = veri.get("A") or veri
        self._A_kur(A); self.ad = ad or veri.get("ad") or "motor"; self.ornek = ornek; self.degisik = False; self.sakli = None; self.s = None; self.egri = None
        self.tum_girdileri_yenile(); self._baslik(); self._agac_isaretle(); self._sonuc_sayfalari(); self.hesapla(hemen=True)
        if self.simdiki not in ("ornekler", "arsiv"): self.git("machine")
        self.bildir("Açıldı: %s" % self.ad)

    def yeni(self):
        if self._kaydetmeli_mi(): self.dosya = None; self.tasarim_yukle(dict(A=AL.varsayilan()), "Yeni motor")

    def ac(self, yol=None):
        if not yol:
            if not self._kaydetmeli_mi(): return
            yol, _ = QFileDialog.getOpenFileName(self, "Tasarım aç", "", "Motor tasarımı (*.motor.json *.json)")
        if not yol: return
        try: d = json.load(open(yol, encoding="utf-8"))
        except Exception as e: QMessageBox.warning(self, "Açılamadı", str(e)); return
        self.dosya = yol; self.tasarim_yukle(d, d.get("ad") or os.path.basename(yol).split(".")[0])

    def veri(self): return dict(surum=CK.SURUM, tur="analiz", ad=self.ad, A=self.A)

    def kaydet(self, yol=None):
        yol = yol or self.dosya
        if not yol:
            yol, _ = QFileDialog.getSaveFileName(self, "Kaydet", self.ad + ".motor.json", "Motor tasarımı (*.motor.json)")
            if not yol: return
        json.dump(self.veri(), open(yol, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        self.dosya = yol; self.degisik = False; self._baslik(); self.bildir("Kaydedildi: %s" % yol)

    def ozet(self):
        if not self.s: return "%dN%dP, %s V (hesap yok)" % (int(self.A["Q"]), int(self.A["P"]), sy(float(self.A["V"])))
        s = self.s; return "%dN%dP, %s V: %s rpm, %s Nm, %s W, verim %%%s, %s A" % (int(self.A["Q"]), int(self.A["P"]), sy(float(self.A["V"])), sy(s["n"], 0), sy(s["T"], 3), sy(s["Pout"], 0), sy(s["eff"], 1), sy(s["Idc"], 2))

    def arsive_ekle(self, ad=None):
        if ad is None:
            ad, ok = QInputDialog.getText(self, "Motor Arşivim'e ekle", "Bu motorun adı:", text=self.ad)
            if not ok or not ad.strip(): return
        AR.ekle(ad.strip(), self.veri(), self.ozet()); self.bildir("Arşive eklendi: %s" % ad)
        if "arsiv" in self.sayfalar: self.sayfalar["arsiv"].yenile()

    def disa(self, tur, yol=None):
        ad = "".join(c if c.isalnum() or c in "-_ " else "_" for c in self.ad)
        uz = {"rapor": ("HTML rapor (*.html)", ".html"), "dxf": ("DXF (*.dxf)", ".dxf"), "tasarim": ("Motor tasarımı (*.motor.json)", ".motor.json"), "foy": ("CSV (*.csv)", "_foy.csv")}
        if tur in ("rapor", "foy") and not self.s: QMessageBox.information(self, "Sonuç yok", "Önce hesap bitmeli."); return
        if tur in ("dxf", "stl") and (self.G is None or self.G.get("hatalar")): QMessageBox.information(self, "Ölçüler tutarsız", "Önce ölçülerdeki hatayı düzelt."); return
        if tur == "stl":
            if yol is None:
                yol = QFileDialog.getExistingDirectory(self, "STL dosyaları hangi klasöre?")
                if not yol: return
            f = CK.stl(yol, ad, self.A, self.G); self.bildir("STL yazıldı: %s" % ", ".join(os.path.basename(x) for x in f)); return f
        if yol is None:
            yol, _ = QFileDialog.getSaveFileName(self, "Kaydet", ad + uz[tur][1], uz[tur][0])
            if not yol: return
        if tur == "rapor":
            o = None
            if self.ornek:
                from sayfa_diger import kiyas_satirlari
                oo = ORNEK[self.ornek]; o = dict(ad=self.ornek, not_=oo.get("not_", ""), kaynak=oo.get("kaynak", "tez (Ek)"), satirlar=kiyas_satirlari(self.ornek, self.s))
            self.bildir("⏳ Rapor hazırlanıyor (performans eğrileri hesaplanıyor)…"); QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                P = self.perf_bekle()
                CK.html_rapor(yol, self.ad, self.A, self.s, self.E, self.D + [("UYARI", b, m) for b, m in self.kapsam_uyari], ornek=o, egri=self.egri, femm=self.femm_satirlari(), perf=P)
            finally: QApplication.restoreOverrideCursor()
        elif tur == "dxf": CK.dxf(yol, self.A, self.G)
        elif tur == "tasarim": json.dump(self.veri(), open(yol, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        elif tur == "foy":
            from ortak import csv_kaydet
            csv_kaydet(self, ["Bölüm", "Büyüklük", "Değer", "Birim"], [[b, x, d if d is not None else "", br] for b, sat in CK.foy(self.A, self.s, self.E, self.femm_satirlari()) for x, d, br in sat], yol=yol)
        self.bildir("Kaydedildi: %s" % yol); return yol

    def sihirbaz(self):
        from sihirbaz import Sihirbaz
        Sihirbaz(self).exec()

    def closeEvent(self, e):
        if not self._kaydetmeli_mi(): e.ignore(); return
        f = self.sayfalar.get("femm")
        if f is not None and f.isci.calisiyor() and f.kl: f.FM.durdur(f.kl)
        if f is not None: f.isci.kapat()
        self.hesapci.kapat(); self.toplu.kapat(); self.tarayici.kapat(); self.perfci.kapat(); super().closeEvent(e)


def calistir():
    import multiprocessing as mp
    mp.freeze_support()
    app = QApplication(sys.argv); app.setApplicationName("lljoye BLDC Motor Tasarım")
    w = Ana(); w.show()
    import guncelleme                                  # açılıştan 4 s sonra GitHub'da yeni sürüm var mı (yalnız sürüm sorulur; ayarla kapatılabilir)
    w.guncelleyici = guncelleme.Denetleyici(w); QTimer.singleShot(4000, lambda: w.guncelleyici.baslat())
    oto = os.environ.get("LLJOYE_OTOSINAMA")          # paket sınaması: ilk hesap bitince durumu dosyaya yaz ve kapan
    if oto:
        def yaz(s):
            open(oto, "w", encoding="utf-8").write(("TAMAM " if "n" in s else "HATA ") + w.durum.text())
            w.degisik = False; QTimer.singleShot(300, app.quit)
        w.hesapci.bitti.connect(yaz)
    r = app.exec(); w.hesapci.kapat(); w.toplu.kapat(); w.tarayici.kapat(); w.perfci.kapat()
    sys.exit(r)


if __name__ == "__main__":
    calistir()
