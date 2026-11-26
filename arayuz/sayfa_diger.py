# -*- coding: utf-8 -*-
"""Diğer sayfalar: Motor Arşivim, Dışa aktar, Malzeme kütüphanesi (+ kendi malzemen), Örnek motorlar, FEMM, Destek / Hakkında."""
import copy, json, math, os, webbrowser
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor, QPixmap, QDesktopServices
from PySide6.QtWidgets import (QProgressBar, QWidget, QLabel, QPushButton, QHBoxLayout, QVBoxLayout, QGridLayout, QLineEdit, QComboBox, QListWidget, QTextBrowser,
                               QDialog, QDialogButtonBox, QFormLayout, QPlainTextEdit, QMessageBox, QInputDialog, QTableWidget, QSplitter, QFileDialog, QScrollArea)
import malzeme as ML, kullanici_malzeme as KM, arsiv as AR, cikti as CK
from cikti import sy
from ortak import GrafikKutusu, GrafikOkuyucu, anlamli, GenisCombo, Kart, baslik_etiketi, ipucu, tablo, csv_kaydet, eksen_suz, lejant

KOK = os.path.dirname(os.path.abspath(__file__))


# ===================================================================== Motor Arşivim
class ArsivSayfasi(QWidget):
    def __init__(self, ana):
        super().__init__(); self.ana = ana
        v = QVBoxLayout(self); v.setContentsMargins(22, 16, 22, 12); v.setSpacing(10)
        v.addWidget(baslik_etiketi("Motor Arşivim"))
        v.addWidget(ipucu("Tasarladığın motorları istediğin adla sakladığın yer. Arşiv programın veri klasöründedir (%s); program kaldırılsa da kalır." % AR.kok()))
        h = QHBoxLayout()
        for ad, f in (("＋  Şu anki tasarımı ekle", ana.arsive_ekle), ("Aç", self.ac), ("Adını değiştir", self.ad), ("Not yaz", self.not_), ("Seçili ikisini karşılaştır", self.kars), ("Sil", self.sil)):
            b = QPushButton(ad); b.clicked.connect(f); h.addWidget(b)
            if ad.startswith("＋"): b.setObjectName("birincil")
        h.addStretch(1); v.addLayout(h)
        self.yer = QVBoxLayout(); v.addLayout(self.yer, 1); self.kars_l = QTextBrowser(); self.kars_l.hide(); v.addWidget(self.kars_l, 1)
        self.yenile()

    def yenile(self):
        while self.yer.count():
            w = self.yer.takeAt(0).widget(); w and w.deleteLater()
        self.L = AR.liste()
        rows = [[k["ad"], k["tarih"], k.get("ozet", ""), k.get("not_", "")] for k in self.L]
        self.tw = tablo(["Ad", "Tarih", "Özet", "Not"], rows, kalin=-1); self.tw.setSelectionMode(QTableWidget.ExtendedSelection)
        self.tw.doubleClicked.connect(lambda _: self.ac())
        if not rows: self.yer.addWidget(ipucu("Arşiv boş. Üstteki '＋ Şu anki tasarımı ekle' ya da başlıktaki 'Motor Arşivim'e ekle' ile ekle."))
        self.yer.addWidget(self.tw)

    def secili(self): return [self.L[i.row()] for i in self.tw.selectionModel().selectedRows()]

    def ac(self):
        s = self.secili()
        if s: self.ana.tasarim_yukle(AR.oku(s[0]["id"])["veri"], s[0]["ad"])

    def ad(self):
        s = self.secili()
        if not s: return
        y, ok = QInputDialog.getText(self, "Adını değiştir", "Yeni ad:", text=s[0]["ad"])
        if ok and y.strip(): AR.ad_degistir(s[0]["id"], y.strip()); self.yenile()

    def not_(self):
        s = self.secili()
        if not s: return
        y, ok = QInputDialog.getMultiLineText(self, "Not", "Not:", s[0].get("not_", ""))
        if ok: AR.not_degistir(s[0]["id"], y); self.yenile()

    def sil(self):
        s = self.secili()
        if s and QMessageBox.question(self, "Sil", "%d kayıt silinsin mi? Bu geri alınamaz." % len(s)) == QMessageBox.Yes:
            for k in s: AR.sil(k["id"])
            self.yenile()

    def kars(self):
        s = self.secili()
        if len(s) != 2: self.ana.bildir("Karşılaştırmak için iki kayıt seç (Ctrl ile)."); return
        a, b = (AR.oku(x["id"]) for x in s); A1, A2 = a["veri"]["A"], b["veri"]["A"]
        fark = [(k, A1.get(k), A2.get(k)) for k in sorted(set(A1) | set(A2)) if not k.startswith("_") and A1.get(k) != A2.get(k)]
        h = "<h3>Girdi farkları: %s ↔ %s</h3><table cellspacing=4><tr><td><b>Girdi</b></td><td><b>%s</b></td><td><b>%s</b></td></tr>" % (a["ad"], b["ad"], a["ad"], b["ad"])
        import alanlar as AL
        h += "".join("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (AL.ANAHTAR.get(k, {}).get("ad", k), x, y) for k, x, y in fark) or "<tr><td colspan=3>Girdiler aynı.</td></tr>"
        h += "</table><h3>Özet</h3><p>%s<br>%s</p>" % (a.get("ozet", ""), b.get("ozet", ""))
        self.kars_l.setHtml(h); self.kars_l.show()


# ===================================================================== Dışa aktar
class DisaSayfasi(QWidget):
    def __init__(self, ana):
        super().__init__(); self.ana = ana
        v = QVBoxLayout(self); v.setContentsMargins(22, 16, 22, 12); v.setSpacing(12)
        v.addWidget(baslik_etiketi("Dışa aktar (rapor, DXF, STL)"))
        for ad, ac, ne in (("rapor", "HTML rapor", "Kesit resmi, sargı talimatı, bütün girdiler, föy, denetimler, dalga şekilleri ve kayıplar; tarayıcıda açılır, yazdırılabilir (PDF)."),
                           ("dxf", "DXF (lazer kesim)", "Stator sacı, rotor kabı, halka ve mıknatıslar ayrı katmanlarda, mm. FEMM'e de içe aktarılabilir."),
                           ("stl", "STL (3B baskı / CAD)", "Stator, rotor kabı, (halka) ve mıknatıslar ayrı dosyalarda, paket boyunda, mm."),
                           ("tasarim", "Tasarım dosyası (.motor.json)", "Girdilerin tamamı; programda 'Tasarım aç' ile yeniden açılır."),
                           ("foy", "Tasarım föyü (CSV)", "Föyün bütün satırları; Excel'de açılır.")):
            k = Kart(None); h = QHBoxLayout(); l = QLabel("<b>%s</b><br><span>%s</span>" % (ac, ne)); l.setWordWrap(True); h.addWidget(l, 1)
            b = QPushButton("Kaydet…"); b.setObjectName("birincil"); b.clicked.connect(lambda _=False, x=ad: ana.disa(x)); h.addWidget(b); k.v.addLayout(h); v.addWidget(k)
        v.addWidget(ipucu("Rapor ve föy için önce hesap bitmiş olmalı. DXF ve STL yalnız ölçülerden çizilir.")); v.addStretch(1)


# ===================================================================== Malzeme kütüphanesi
class KullaniciMalzemeDialog(QDialog):
    """kendi malzemen: gereken bütün veriler sorulur; kaynak 'Kullanıcı girişi'"""
    def __init__(self, ust, tur):
        super().__init__(ust); self.tur = tur; self.setWindowTitle("Kendi malzemeni ekle"); self.resize(560, 640)
        v = QVBoxLayout(self); v.addWidget(ipucu("Kaynak: \"Kullanıcı girişi\" olarak yazılır. Bütün zorunlu (*) alanları doldur; değerleri bir katalogdan almanı öneririz."))
        f = QFormLayout(); self.ad = QLineEdit(); f.addRow("Ad *", self.ad); self.k = {}
        for k, ad, b, zor in KM.SORULAR[tur]:
            w = QPlainTextEdit() if k in ("JH", "BH", "kayip") else QLineEdit()
            if isinstance(w, QPlainTextEdit): w.setFixedHeight(110); w.setPlaceholderText({"JH": "0.5 60\n1.0 120\n1.5 900\n1.8 9000", "BH": "0 0\n200 1.0\n1000 1.4\n10000 1.8", "kayip": "50 1.0 1.2\n50 1.5 2.6\n400 1.0 18"}[k])
            f.addRow("%s%s%s" % (ad, " (%s)" % b if b else "", " *" if zor else ""), w); self.k[k] = (w, zor)
        v.addLayout(f); self.hata = QLabel(); self.hata.setObjectName("hata_yazi"); self.hata.setWordWrap(True); v.addWidget(self.hata)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel); bb.accepted.connect(self.kaydet); bb.rejected.connect(self.reject); v.addWidget(bb)

    def kaydet(self):
        import alanlar as AL
        try:
            ad = self.ad.text().strip()
            if not ad: raise ValueError("Ad boş.")
            r = dict(tur=self.tur)
            for k, (w, zor) in self.k.items():
                m = (w.toPlainText() if isinstance(w, QPlainTextEdit) else w.text()).strip()
                if not m:
                    if zor: raise ValueError("Zorunlu alan boş: %s" % k)
                    continue
                if k in ("JH", "BH"):
                    r[k] = [[AL.sayi_oku(x) for x in s.split()] for s in m.splitlines() if s.strip()]
                    if len(r[k]) < 3 or any(len(x) != 2 for x in r[k]): raise ValueError("Eğride her satırda iki sayı ve en az 3 satır olmalı.")
                elif k == "kayip":
                    tab = {}
                    for s in m.splitlines():
                        if s.strip():
                            fr, B, P = [AL.sayi_oku(x) for x in s.split()]; tab.setdefault("%g" % fr, {})["%g" % B] = P
                    r[k] = tab
                elif k == "cins": r[k] = m
                else: r[k] = AL.sayi_oku(m)
            KM.kaydet(ad, r); self.accept()
        except Exception as e: self.hata.setText("✖ " + str(e))


KAYIPSIZ_YAZI = ("▲ Bu malzemenin kaynağında kayıp tablosu yok.\nBu sacı seçersen program demir kaybını 0 alır\nve sonuçta uyarı yazar; verim olduğundan\nyüksek görünür. Kayıp hesabı için kayıp\n"
                 "tablosu olan bir sac seç (Cogent kaliteleri)\nya da kendi sacını kayıp tablosuyla ekle.")


class MalzemeSayfasi(QWidget):
    def __init__(self, ana):
        super().__init__(); self.ana = ana; KM.yukle()
        from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
        from matplotlib.figure import Figure
        v = QVBoxLayout(self); v.setContentsMargins(22, 16, 22, 12); v.setSpacing(10)
        v.addWidget(baslik_etiketi("Malzeme kütüphanesi"))
        v.addWidget(ipucu("Yalnız kaynağı belli katalog verisi; her malzemenin kaynağı ve bağlantısı yazılı, uydurma malzeme yok. Kendi malzemeni ekleyebilirsin (kaynak: \"Kullanıcı girişi\"). "
                          "JFE kaliteleri ayrıca yok: eşdeğer Cogent/Surahammars kalitesini (aynı IEC adı, ör. 35JN270 ≈ M270-35A) seç."))
        h = QHBoxLayout(); h.setSpacing(12); v.addLayout(h, 1)
        sol = Kart("Malzemeler"); sol.setFixedWidth(280)
        self.tur = GenisCombo(); self.tur.addItems(["Elektrik sacları", "Çelikler", "Mıknatıslar"]); sol.v.addWidget(self.tur)
        self.ara = QLineEdit(); self.ara.setPlaceholderText("Ara…  (ör. M270, N42SH)"); sol.v.addWidget(self.ara)
        self.lst = QListWidget(); sol.v.addWidget(self.lst, 1)
        ek = QPushButton("＋  Kendi malzemeni ekle…"); ek.setObjectName("birincil"); ek.clicked.connect(self.ekle); sol.v.addWidget(ek)
        self.silb = QPushButton("Kendi malzemeni sil"); self.silb.clicked.connect(self.sil); sol.v.addWidget(self.silb)
        h.addWidget(sol)
        sag = QVBoxLayout(); sag.setSpacing(10); h.addLayout(sag, 1)
        self.bilgi = Kart("Seçili malzeme", "bilgi_kart"); self.bl = QLabel(); self.bl.setWordWrap(True); self.bl.setOpenExternalLinks(True)
        self.bl.setTextInteractionFlags(Qt.TextBrowserInteraction); self.bilgi.v.addWidget(self.bl); sag.addWidget(self.bilgi)
        gk = Kart("Eğriler"); self.sp = QSplitter(Qt.Horizontal); self.fig = Figure(figsize=(9, 4.2), dpi=100); self.cv = FigureCanvasQTAgg(self.fig); self.sp.addWidget(self.cv); self.ok = GrafikOkuyucu(self.cv, self.ana.t)
        self.tw = QTableWidget(); self.tw.hide(); self.sp.addWidget(self.tw); gk.v.addWidget(self.sp, 1)
        alt = QHBoxLayout(); self.td = QPushButton("▦  Sayısal tabloyu göster"); self.td.setCheckable(True); self.td.toggled.connect(self._tablo); alt.addWidget(self.td)
        c = QPushButton("CSV kaydet"); c.clicked.connect(lambda: csv_kaydet(self, *self.veri, ad=(self.ad or "malzeme") + ".csv")); alt.addWidget(c); alt.addWidget(ipucu(GrafikOkuyucu.IPUCU)); alt.addStretch(1); gk.v.addLayout(alt)
        sag.addWidget(gk, 1)
        self.ad = None; self.veri = ([], [])
        self.tur.currentIndexChanged.connect(self._liste); self.ara.textChanged.connect(self._liste); self.lst.currentTextChanged.connect(self.goster)
        self._liste()

    def _liste(self):
        t = ("sac", "celik", "miknatis")[self.tur.currentIndex()]; a = self.ara.text().strip().lower()
        self.lst.clear()
        for x in ML.liste(t):
            if a in x.lower(): self.lst.addItem(x + ("   (kullanıcı)" if ML.kayit(x)["kaynak"] == "kullanici" else ""))
        if self.lst.count(): self.lst.setCurrentRow(0)

    def sec(self, ad):
        for i, t in enumerate(("sac", "celik", "miknatis")):
            if ad in ML.liste(t): self.tur.setCurrentIndex(i)
        it = self.lst.findItems(ad, Qt.MatchStartsWith)
        if it: self.lst.setCurrentItem(it[0])

    def ekle(self):
        d = KullaniciMalzemeDialog(self, ("sac", "celik", "miknatis")[self.tur.currentIndex()])
        if d.exec(): self._liste(); self.ana.bildir("Malzeme eklendi; girdi sayfalarındaki listelerde de görünür.")

    def sil(self):
        if self.ad and ML.kayit(self.ad)["kaynak"] == "kullanici" and QMessageBox.question(self, "Sil", "%s silinsin mi?" % self.ad) == QMessageBox.Yes:
            KM.sil(self.ad); self._liste()

    def _tablo(self, acik):
        self.tw.setVisible(acik); self.td.setText("▦  Sayısal tabloyu gizle" if acik else "▦  Sayısal tabloyu göster")

    def goster(self, ad):
        if not ad: return
        ad = ad.replace("   (kullanıcı)", ""); self.ad = ad
        t = self.ana.t; r = ML.kayit(ad); ka, bag = ML.kaynak(ad); self.silb.setEnabled(r["kaynak"] == "kullanici")
        sat = [("Tür", {"sac": "Elektrik sacı", "celik": "Çelik", "plastik": "Plastik (manyetik değil)", "miknatis": r.get("cins", "Mıknatıs")}[r["tur"]]),
               ("Kaynak", "%s%s" % (ka, ("  —  <a href='%s' style='color:%s'>%s</a>" % (bag, t["vurgu"], bag)) if bag else ""))]
        if r.get("kal"): sat.append(("Sac kalınlığı", "%s mm" % sy(r["kal"], 3)))
        if r.get("rho"): sat.append(("Yoğunluk", "%s kg/m³" % sy(r["rho"], 0)))
        if r.get("ozdirenc"): sat.append(("Özdirenç", "%s µΩ·cm" % sy(r["ozdirenc"] * 1e8, 1)))
        if r["tur"] == "miknatis":
            sat += [("B_r (20 C)", "%s T" % sy(r["Br"], 3)), ("H_cb", "%s kA/m" % sy(r["Hcb"] / 1e3, 0) if r.get("Hcb") else "—"),
                    ("H_cj", ("%s kA/m" % sy(r["Hcj"] / 1e3, 0)) if r.get("Hcj") else "katalogda yok"),
                    ("Sıcaklık katsayısı B_r / H_cj", "%s / %s %%/C%s" % (sy(r["alfa"] * 100, 3), sy(r["beta"] * 100, 3) if r.get("beta") is not None else "—", "  (" + r["alfa_notu"] + ")" if r.get("alfa_notu") else "")),
                    ("En yüksek çalışma sıcaklığı", "%s C" % sy(r["tmax"], 0) if r.get("tmax") else "—"), ("Geri dönüş geçirgenliği μr", "%s  (%s)" % (sy(r["mur"], 3), r.get("mur_notu", "")))]
        self.bl.setText("<b style='font-size:12pt'>%s</b><table cellspacing=3>" % ad + "".join("<tr><td style='color:%s'>%s</td><td>&nbsp;&nbsp;%s</td></tr>" % (t["soluk"], a, b) for a, b in sat) + "</table>")
        self.ciz(ad, r)

    def ciz(self, ad, r):
        t = self.ana.t; f = self.fig; f.clear(); f.set_facecolor(t["panel"]); self.ok.sifirla(t)
        if r["tur"] in ("sac", "celik"):
            ax = f.add_subplot(1, 2, 1); nok, nk = ML.bh(ad)
            bas = 1 if nok[0][0] == 0 else 0; H = [p[0] for p in nok[bas:]]; B = [p[1] for p in nok[bas:]]; nkk = nk - bas
            ax.plot(H[:nkk], B[:nkk], "-o", color=t["vurgu"], lw=2, ms=4, label="Katalog verisi (%d nokta)" % nkk)
            if len(H) > nkk:
                ax.plot(H[nkk - 1:], B[nkk - 1:], "--", color=t["yazi"], lw=1.6, label="Uzatma (katalogda yok)")
                ax.axhline(B[nkk - 1], color=t["soluk"], ls=":", lw=1)
                ax.annotate("katalog sonu %s T" % sy(B[nkk - 1], 2), (H[-1], B[nkk - 1]), textcoords="offset points", xytext=(-4, -12), ha="right", color=t["soluk"], fontsize=8)
                ax.annotate("UZATMA", (H[-2], B[-2]), textcoords="offset points", xytext=(-6, 6), ha="right", color=t["yazi"], fontsize=8, fontweight="bold")
            ax.set_xscale("log"); ax.xbirim = "A/m"; eksen_suz(ax, t, "B-H eğrisi", "H (A/m, log)", "B (T)"); lejant(ax, t, loc="upper left")
            self.veri = (["H (A/m)", "B (T)", "Tür"], [[h, b, "katalog" if i < nk else "uzatma"] for i, (h, b) in enumerate(nok)])
            ax2 = f.add_subplot(1, 2, 2); ham = r.get("ham")
            if ham and ham.get("kayip"):
                stil = ["-", "--", "-.", ":"]; isr = ["o", "s", "^", "D", "v", "P", "X"]
                kt = sorted(ham["kayip"].items(), key=lambda x: float(x[0]))
                for i, (fr, tab) in enumerate(kt):
                    bb = sorted((float(b), float(p)) for b, p in tab.items())
                    ax2.plot([x[0] for x in bb], [x[1] for x in bb], stil[i % 4], marker=isr[i % 7], ms=3.5, color=t["vurgu"] if i % 2 == 0 else t["yazi"], lw=1.5, label="%s Hz" % fr)
                    ax2.annotate("%s Hz" % fr, (bb[-1][0], bb[-1][1]), textcoords="offset points", xytext=(4, 0), va="center", color=t["yazi"], fontsize=8)
                ax2.set_yscale("log"); ax2.birim = "W/kg"; eksen_suz(ax2, t, "Demir kaybı (katalog, sinüs akı)", "B tepe (T)", "W/kg (log)")
                ax2.set_xlim(right=max(float(b) for _, tb in kt for b in tb) * 1.2)
                self.veri[1].extend([["kayıp %s Hz" % fr, "B=%s T" % b, "%s W/kg" % p] for fr, tb in kt for b, p in tb.items()])
                if r["kaynak"] == "kullanici": ax2.text(0.02, 0.02, "Not: çekirdek bu sürümde kullanıcı kayıp tablosunu kullanmıyor.", transform=ax2.transAxes, color=t["soluk"], fontsize=7)
            else:
                ax2.axis("off"); ax2.text(0.04, 0.5, KAYIPSIZ_YAZI, ha="left", va="center", color=t["yazi"], fontsize=8.5, linespacing=1.5, transform=ax2.transAxes)
        else:
            ax = f.add_subplot(1, 1, 1); MU0 = 4e-7 * math.pi; rows = []
            for T, st in ((20.0, "-"), (float(self.ana.A.get("Top", 100)), "--")):
                Br, mur, Hcj, _ = ML.miknatis(ad, T); Hc = Br / (MU0 * mur)
                ax.plot([-Hc / 1e3, 0], [0, Br], st, color=t["vurgu"] if T == 20 else t["yazi"], lw=2, label="%s C: B_r = %s T (%s çizgi)" % (sy(T, 0), sy(Br, 3), "düz" if T == 20 else "kesik"))
                if Hcj:
                    ax.axvline(-Hcj / 1e3, color=t["vurgu"] if T == 20 else t["yazi"], ls=":", lw=1)
                    ax.annotate("H_cj %s C" % sy(T, 0), (-Hcj / 1e3, 0.05), rotation=90, color=t["soluk"], fontsize=8)
                rows.append([T, Br, mur, (Hcj or 0) / 1e3])
            eksen_suz(ax, t, "Mıknatıslanma (ikinci çeyrek, doğrusal bölge)", "H (kA/m)", "B (T)"); lejant(ax, t)
            self.veri = (["Sıcaklık (C)", "B_r (T)", "μr", "H_cj (kA/m)"], rows)
        b, s = self.veri; self.tw.setColumnCount(len(b)); self.tw.setRowCount(len(s)); self.tw.setHorizontalHeaderLabels(b)
        from PySide6.QtWidgets import QTableWidgetItem
        for i, x in enumerate(s):
            for j, y in enumerate(x): self.tw.setItem(i, j, QTableWidgetItem(anlamli(y) if isinstance(y, float) else str(y)))
        f.tight_layout(); self.cv.draw()


# ===================================================================== Örnek motorlar
ORNEK = json.load(open(os.path.join(KOK, "veri", "ornekler.json"), encoding="utf-8"))
SET = None


def hakem_set():
    global SET
    if SET is None:
        try: SET = json.load(open(os.path.join(KOK, "..", "hakem", "set.json")))
        except Exception: SET = {}
    return SET


ORNEK_HAKEM = {"24 oluk": "tez24", "48 oluk": "tez48", "72 oluk": "tez72", "Durum 1": "hyperion1"}
ORNEK_EGIK = {"24 oluk": 0.5, "48 oluk": 0.5, "72 oluk": 0.0}      # tez Ek 1 / 3 / 4 föylerindeki "Skew Width": 0,5 / 0,5 / 0 (72 olukta tasarım tablosu 1 der, ama Ek 4 föyü 0 ile hesaplanmış)       # tezdeki eğiklik (oluk adımı)


def ornek_bul(ad):
    for k, o in ORNEK.items():
        if k == ad: return k, o


def ornek_A(k):
    A = dict(ORNEK[k]["A"])
    for p, e in ORNEK_EGIK.items():
        if p in k: A["egiklik"] = e
    return A


def ornek_femm(k):
    hk = next((v for p, v in ORNEK_HAKEM.items() if p in k), None)
    f = hakem_set().get(hk, {}).get("femm") if hk else None
    return f


FARK_NOTU = {"Demir kaybı": "Demir kaybı: föy işçilik payı içerir",
             "K_E (hat-hat)": "K_E: yayımlanmış föy (analitik tasarım aracı) ile FEMM arasında da %1-5 fark var. Program FEMM'e göre sınanmıştır; "
                              "rotor boyunduruğu çok doymuş motorlarda FEMM'in %3-4 altında kalabilir. FEMM sütununa aynı eğiklik katsayısı uygulanmıştır."}
SATIRLAR = [("K_E (hat-hat)", "KE", "KE", "Vs/rad"), ("K_T (anma)", "KTr", "KT", "Nm/A"), ("Boşta devir", "n0", None, "rpm"), ("Çalışma devri", "n", None, "rpm"),
            ("Etkin sargı akımı", "Irms", None, "A"), ("Batarya akımı", "Idc", None, "A"), ("Mil momenti", "T", None, "Nm"), ("Verim", "eff", None, "%"),
            ("Faz direnci", "R1", None, "Ω"), ("Diş akı yoğunluğu", "Bt", None, "T"), ("Demir kaybı", "Pfe", None, "W"), ("Bakır kaybı", "Pcu", None, "W"),
            ("Cogging (tepe-tepe)", None, "cogging_tt", "Nm"), ("En yüksek moment (FEMM taraması)", None, "Tmax", "Nm")]
PROGRAM = {"KE": "KE", "KTr": "KT", "n0": "n0", "n": "n", "Irms": "Irms", "Idc": "Idc", "T": "T", "eff": "eff", "R1": "R1", "Bt": "Bt", "Pfe": "Pfe", "Pcu": "Pcu"}


def kiyas_satirlari(k, s):
    """(büyüklük, yayımlanmış, FEMM, program, birim). Sayı üretilmez: yayımlanmış = eski şablonun 'ref' (tez föyü / Silva 2018), FEMM = hakem/set.json"""
    o = ORNEK[k]; ref = o.get("ref", {}); fm = ornek_femm(k) or {}
    R = []
    for ad, yk, fk, b in SATIRLAR:
        y = ref.get(yk) if yk else None; f = fm.get(fk) if fk else None
        if fk == "KE" and f and s and s.get("KE0"): f = f * s["KE"] / s["KE0"]      # FEMM taraması eğiksizdir: aynı eğiklik katsayısı uygulanır (kıyas aynı koşulda olsun)
        p = s.get(PROGRAM[yk]) if (s and yk in PROGRAM and "n" in s) else None
        if yk == "Pfe" and s and any("kayıp tablosu yok" in u for u in (s.get("uyari") or [])): p = None
        if y is None and f is None and p is None: continue
        R.append((ad, y, f, p, b))
    return R


class OrnekSayfasi(QWidget):
    def __init__(self, ana):
        super().__init__(); self.ana = ana
        v = QVBoxLayout(self); v.setContentsMargins(22, 16, 22, 12); v.setSpacing(10)
        v.addWidget(baslik_etiketi("Örnek motorlar"))
        v.addWidget(ipucu("Yalnız girdileri eksiksiz yayımlanmış motorlar. Üç sütun: yayımlanmış / ölçülmüş, FEMM (hakem taraması), bu program. "
                          "Sayılar üretilmedi: yayımlanmış değerler kaynaktan, FEMM değerleri hakem setinden; olmayan boş bırakıldı."))
        h = QHBoxLayout(); v.addLayout(h, 1)
        sol = Kart("Motorlar"); sol.setFixedWidth(330); self.lst = QListWidget(); self.lst.addItems(list(ORNEK)); sol.v.addWidget(self.lst, 1)
        b = QPushButton("Bu motoru aç (girdilere yükle)"); b.setObjectName("birincil"); b.clicked.connect(self.ac); sol.v.addWidget(b); h.addWidget(sol)
        kay = QScrollArea(); kay.setWidgetResizable(True); kay.setFrameShape(QScrollArea.NoFrame); sw = QWidget(); kay.setWidget(sw); h.addWidget(kay, 1)
        self.sag = QVBoxLayout(sw); self.sag.setContentsMargins(0, 0, 6, 0)      # sağ taraf kaydırılır (ölçüm karşılaştırması eklenince sığmıyordu)
        self.not_ = Kart("Not", "bilgi_kart"); self.not_l = QLabel(); self.not_l.setWordWrap(True); self.not_.v.addWidget(self.not_l); self.sag.addWidget(self.not_)
        self.yer = QVBoxLayout(); self.sag.addLayout(self.yer, 1)
        self.lst.currentTextChanged.connect(self.goster); self.lst.setCurrentRow(0)

    def ac(self):
        k = self.lst.currentItem().text(); self.ana.tasarim_yukle(dict(A=ornek_A(k)), k, ornek=k)

    def goster(self, k):
        if not k: return
        o = ORNEK[k]; s = self.ana.s if (self.ana.ornek == k) else None
        n = o.get("not_", "")
        if "eğikliği hesaba katmaz" in n or "eğikliği hesaba" in n: n = n.split(" Bu program")[0] + " Yeni program eğikliği hesaba katar (girdi: %s oluk adımı)." % sy(ORNEK_EGIK.get(next((p for p in ORNEK_EGIK if p in k), ""), 0))
        A = self.ana.A if (self.ana.ornek == k) else ornek_A(k); eksik = [x for x in (A.get("sac"), A.get("rcelik")) if not ML.eski_addan(x)]
        uy = ("<br><b>✖ Program sütunu boş:</b> %s kütüphanede yok (kaynaklı katalog verisi bulunamadı; uydurma veri konmaz)." % ", ".join(sorted(set(eksik)))) if eksik else ""
        prog = "" if s else ("<br>● Program sütunu için motoru aç ve hesabın bitmesini bekle." if not eksik else "")
        if "tez" in k and ornek_femm(k): n += " FEMM taraması eğiksiz yapıldı (eğiklik FEMM sütununda yok)."
        if s and any("kayıp tablosu yok" in u for u in (s.get("uyari") or [])): n += "<br>▲ Bu sacın kaynağında kayıp tablosu yok: programın demir kaybı boş, verimi bu yüzden yüksek çıkar."
        self.not_l.setText("%s<br><span>Kaynak: %s</span>%s%s" % (n, o.get("kaynak", "Tez (Ek), yayımlanmış tasarım föyü"), uy, prog))
        while self.yer.count():
            w = self.yer.takeAt(0).widget(); w and w.deleteLater()
        es = sorted({ML.esdeger(A.get(x))[1] for x in ("sac", "rcelik") if A.get(x) and str(A.get(x)) not in ML._yukle() and ML.esdeger(A.get(x))})
        if es: self.yer.addWidget(ipucu("▲ 'Bu program' sütunu eşdeğer sacla hesaplandı: " + "; ".join(es) + "."))
        rows = [[ad, sy(y, 4), sy(f, 4), sy(p, 4), b, ("%+.1f%%" % ((p / y - 1) * 100)) if (y and p) else "", FARK_NOTU.get(ad, "") if (y and p) else ""]
                for ad, y, f, p, b in kiyas_satirlari(k, s)]
        bas = "Bu program" + ("\n(eşdeğer sac: %s)" % ", ".join(sorted({ML.esdeger(A.get(x))[0] for x in ("sac", "rcelik") if A.get(x) and str(A.get(x)) not in ML._yukle() and ML.esdeger(A.get(x))})) if es else "")
        tw = tablo(["Büyüklük", "Yayımlanmış / ölçülmüş", "FEMM", bas, "Birim", "Program / yayın", "Farkın bilinen nedeni"], rows, kalin=3); tw.setWordWrap(True)
        from PySide6.QtWidgets import QHeaderView
        hh = tw.horizontalHeader(); hh.setSectionResizeMode(6, QHeaderView.Stretch); hh.setSectionResizeMode(0, QHeaderView.Interactive); tw.setColumnWidth(0, 170)
        tw.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); tw.resizeRowsToContents()
        tw.setMinimumHeight(min(80 + 34 * tw.rowCount(), 520)); self.yer.addWidget(tw)
        if o.get("olcum"): self._olcum_bolumu(k, o)

    # ------------------------------------------------------------------ tezgâh ölçümüyle karşılaştırma (26.11)
    def _olcum_bolumu(self, k, o):
        kt = Kart("Tezgâh ölçümüyle karşılaştırma", "bilgi_kart"); self.yer.addWidget(kt, 2); self.olcum_kart = kt
        m = o["olcum"]
        yaz = ("Tezgâh ölçümü (Silva 2018, Şekil 5.2): %d nokta. Program her noktada o noktanın batarya gerilimiyle sıfır devirden boşta devre kadar tarar; "
               "devir ve batarya akımı ölçülen momentte okunur. Girdiler bu örneğin girdileridir (açtığın tasarım değil). ✔ = fark ±%%5 içinde, ▲ = dışında." % len(m["T"]))
        if "Durum 2" in k: yaz += "<br><b>▲ Durum 2:</b> mıknatıs gücü tezgâhtaki boşta devre göre ayarlanmış; bu karşılaştırma ölçümden bağımsız değildir. Bağımsız karşılaştırma için Durum 1'i kullan."
        elif "Durum 1" in k: yaz += "<br>● Durum 1: mıknatıs gücü üreticinin K_v değerinden (tezde); tezgâh ölçümüne göre ayarlanmadı."
        kt.v.addWidget(ipucu(yaz))
        h = QHBoxLayout(); b = QPushButton("▶  Programla karşılaştır"); b.setObjectName("birincil"); h.addWidget(b)
        self.ok_l = QLabel(); h.addWidget(self.ok_l); h.addStretch(1); kt.v.addLayout(h)
        self.ok_yer = QVBoxLayout(); kt.v.addLayout(self.ok_yer, 1)
        b.clicked.connect(lambda: self._olcum_baslat(k))
        if not hasattr(self, "ok_onbellek"): self.ok_onbellek = {}
        if k in self.ok_onbellek: self._olcum_goster(k, self.ok_onbellek[k]); return
        self.ok_yer.addWidget(tablo(["Moment (Nm)", "Gerilim (V)", "Devir (rpm)", "Batarya akımı (A)"],
                                    [[sy(d), sy(b_), sy(c, 0), sy(a)] for a, b_, c, d in zip(m["I"], m["V"], m["n"], m["T"])], kalin=-1))

    def _olcum_baslat(self, k):
        from isci import TekIs, _olcum_kiyas
        if not hasattr(self, "ok_isci"):
            self.ok_isci = TekIs(self); self.ok_isci.ilerledi.connect(lambda sn: self._ok_yazi("⏳ hesaplanıyor… %s s (genelde 20-60 s)" % sy(sn, 0)))
            self.ok_isci.bitti.connect(self._olcum_bitti)
        if self.ok_isci.calisiyor(): return
        self._ok_k = k; self._ok_yazi("⏳ hesaplanıyor…")
        self.ok_isci.baslat(_olcum_kiyas, ornek_A(k), ORNEK[k]["olcum"], 25)

    def _ok_yazi(self, m):
        try: self.ok_l.setText(m)
        except RuntimeError: pass

    def _olcum_bitti(self, r):
        k = getattr(self, "_ok_k", None)
        if r.get("hatalar"): self._ok_yazi("✖ " + r["hatalar"][0][:200]); return
        self.ok_onbellek[k] = r
        cur = self.lst.currentItem().text() if self.lst.currentItem() else None
        if cur == k: self._olcum_goster(k, r)

    def _olcum_goster(self, k, r):
        import grafikler as GR
        try:
            while self.ok_yer.count():
                w = self.ok_yer.takeAt(0).widget(); w and w.deleteLater()
        except RuntimeError: return
        R = r["satirlar"]
        def fk(p, o):
            if p is None: return "—"
            x = (p / o - 1) * 100
            return ("%s %+.1f %%" % ("✔" if abs(x) <= 5 else "▲", x)).replace(".", ",")
        rows = [[sy(x["T"]), sy(x["V"]), sy(x["n_olc"], 0), sy(x["n_prog"], 0) if x["n_prog"] is not None else "—", fk(x["n_prog"], x["n_olc"]),
                 sy(x["I_olc"]), sy(x["I_prog"]) if x["I_prog"] is not None else "—", fk(x["I_prog"], x["I_olc"])] for x in sorted(R, key=lambda x: x["T"])]
        tw = tablo(["Moment (Nm)", "Gerilim (V)", "Devir ölçülen", "Devir program", "Devir farkı", "Akım ölçülen (A)", "Akım program (A)", "Akım farkı"], rows, kalin=3)
        tw.resizeRowsToContents(); tw.setMinimumHeight(70 + 32 * tw.rowCount()); self.ok_yer.addWidget(tw)
        dn = [abs(x["n_prog"] / x["n_olc"] - 1) * 100 for x in R if x["n_prog"] is not None]
        S = sorted([x for x in R if x["I_prog"] is not None], key=lambda x: x["T"]); bos = [x for x in S if x["T"] <= 0.05]
        oz = "Devir farkı %%%s ile %%%s arası." % (sy(min(dn), 1), sy(max(dn), 1)) if dn else ""
        if S and S[-1]["T"] > 0.05:
            u = S[-1]; oz += " Akım farkı yük arttıkça küçülüyor: en büyük yükte (%s Nm) %%%s." % (sy(u["T"]), sy(abs(u["I_prog"] / u["I_olc"] - 1) * 100, 1))
        if bos: oz += " ▲ Boşta (moment ≈ 0) akım: ölçülen %s A, program %s A. Boştaki akım motorun kendi kayıplarından gelir (rulman ve hava sürtünmesi, demir kaybı); bu örnekte sürtünme girilmedi ve program yüksek devirde bu kayıpları eksik buluyor." % (sy(bos[0]["I_olc"]), sy(bos[0]["I_prog"]))
        self.ok_yer.addWidget(ipucu(oz))
        c, v = GR.olcum_kiyas(R, k.split(",")[0]); g = GrafikKutusu(self.ana.t, c, v, "olcum_karsilastirma"); g.setMinimumHeight(420); self.ok_yer.addWidget(g, 1)
        self._ok_yazi("✔ bitti (%s s)" % sy(r.get("_sure", 0), 0))


# ===================================================================== FEMM
class FemmSayfasi(QWidget):
    """FEMM: çiz ve tara. FEMM 4.2 kuruluysa motoru çizer, malzeme ve devreleri atar, yüksüz ve yüklü tarar; program ile yan yana gösterir."""
    def __init__(self, ana):
        super().__init__(); self.ana = ana
        import femm as FM
        from isci import TekIs
        self.FM = FM; self.kl = None
        self.isci = TekIs(self); self.isci.ilerledi.connect(self._ilerle); self.isci.bitti.connect(self._bitti)
        kay = QScrollArea(); kay.setWidgetResizable(True); ic = QWidget(); kay.setWidget(ic); d = QVBoxLayout(self); d.setContentsMargins(0, 0, 0, 0); d.addWidget(kay)
        v = QVBoxLayout(ic); v.setContentsMargins(22, 16, 22, 12); v.setSpacing(10); self.v = v
        v.addWidget(baslik_etiketi("FEMM: çiz ve tara"))
        v.addWidget(ipucu("FEMM 4.2 bilgisayarında kuruluysa program şu anki motoru FEMM'de çizer, malzemeleri (kütüphanedeki B-H eğrileri, sac doluluk oranı, mıknatıs B_r ve μ_r) "
                          "ve sargı devrelerini (A, B, C) atar, rotoru adım adım döndürerek yüksüz (akı → zıt EMK, K_E, vuruntu) ve yüklü (moment, K_T) tarar. "
                          "FEMM iki boyutludur: eğiklik yoktur, sonuçlar \"eğiksiz\" olarak programın eğiksiz değerleriyle karşılaştırılır."))
        # FEMM yolu
        k = Kart("FEMM programı"); self.yol_l = QLabel(); self.yol_l.setWordWrap(True); self.yol_l.setTextInteractionFlags(Qt.TextSelectableByMouse); k.v.addWidget(self.yol_l)
        h = QHBoxLayout(); b = QPushButton("femm.exe yolunu seç…"); b.clicked.connect(self._yol_sec); h.addWidget(b)
        l = QPushButton("FEMM'in sitesini aç (femm.info)  ↗"); l.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(FM.FEMM_SITE))); h.addWidget(l)
        dx = QPushButton("DXF kaydet…"); dx.setToolTip("Kesiti DXF olarak kaydet (FEMM'de File → Import DXF ile elle açmak için)"); dx.clicked.connect(lambda: ana.disa("dxf")); h.addWidget(dx)
        h.addStretch(1); k.v.addLayout(h); v.addWidget(k)
        # tarama ayarı
        from PySide6.QtWidgets import QSpinBox
        k2 = Kart("Tarama"); g = QHBoxLayout()
        g.addWidget(QLabel("Yüksüz adım (180 el. derece)")); self.sp1 = QSpinBox(); self.sp1.setRange(6, 72); self.sp1.setValue(24); g.addWidget(self.sp1)
        g.addWidget(QLabel("  Yüklü adım")); self.sp2 = QSpinBox(); self.sp2.setRange(0, 36); self.sp2.setValue(12); self.sp2.setToolTip("0: yalnız yüksüz tarama"); g.addWidget(self.sp2)
        self.tahmin = QLabel(); g.addWidget(self.tahmin); g.addStretch(1); k2.v.addLayout(g)
        for sp in (self.sp1, self.sp2): sp.valueChanged.connect(self._tahmin)
        h2 = QHBoxLayout(); self.bas = QPushButton("▶  Çiz ve tara"); self.bas.setObjectName("birincil"); self.bas.clicked.connect(self.baslat); h2.addWidget(self.bas)
        self.dur = QPushButton("■  Durdur"); self.dur.setEnabled(False); self.dur.clicked.connect(self.durdur); h2.addWidget(self.dur)
        self.ac = QPushButton("Çalışma klasörünü aç"); self.ac.setEnabled(False); self.ac.clicked.connect(lambda: self.kl and QDesktopServices.openUrl(QUrl.fromLocalFile(self.kl))); h2.addWidget(self.ac)
        self.pb = QProgressBar(); self.pb.setFixedWidth(220); self.pb.hide(); h2.addWidget(self.pb); self.dl = QLabel(); h2.addWidget(self.dl, 1); k2.v.addLayout(h2)
        v.addWidget(k2)
        self.sonuc_yer = QVBoxLayout(); v.addLayout(self.sonuc_yer, 1); v.addStretch(0)
        self._tahmin(); self.yenile()

    def _tahmin(self):
        n = self.sp1.value() + 1 + (self.sp2.value() + 1 if self.sp2.value() else 0)
        self.tahmin.setText("  %d çözüm, yaklaşık %s dk (çözüm başına ~10 s)" % (n, sy(n * 10 / 60.0, 1)))

    def _yol_sec(self):
        from PySide6.QtWidgets import QFileDialog
        y, _ = QFileDialog.getOpenFileName(self, "femm.exe dosyasını seç", self.FM.femm_yolu() or r"C:\femm42\bin", "femm.exe (femm.exe);;Programlar (*.exe)")
        if y: self.FM.ayar_kaydet(femm=y); self.yenile()

    def yenile(self):
        y = self.FM.femm_yolu(); t = self.ana.t
        if y:
            self.yol_l.setText("✔ FEMM bulundu: %s" % y); self.yol_l.setStyleSheet("color:%s; font-weight:600;" % t["iyi"])
        else:
            self.yol_l.setText("✖ FEMM 4.2 bu bilgisayarda bulunamadı (%s yok). FEMM ücretsizdir: femm.info adresinden indirip kur, sonra bu sayfaya dön. "
                               "Başka bir klasöre kurduysan 'femm.exe yolunu seç…' ile göster. FEMM olmadan da kesiti DXF olarak kaydedebilirsin." % self.FM.VARSAYILAN)
            self.yol_l.setStyleSheet("color:%s; font-weight:600;" % t["hata"])
        self.bas.setEnabled(bool(y) and not self.isci.calisiyor()); self.bas.setText("▶  Çiz ve tara" if y else "▶  Çiz ve tara (önce FEMM'i kur)")
        self._goster()

    # ---- çalıştırma
    def baslat(self):
        a = self.ana
        if not a.s:
            a.bildir("✖ Önce hesapla: FEMM taraması geçerli bir hesap ister (akım ve program değerleri için)."); return
        exe = self.FM.femm_yolu()
        if not exe: self.yenile(); return
        self.kl = self.FM.calisma_klasoru(a.ad or "motor"); s = {k: (float(a.s[k]) if a.s.get(k) is not None else None) for k in ("Irms", "KE0", "KE", "KT", "T", "n") if k in a.s}
        from isci import _femm
        self.A0 = copy.deepcopy(a.A); self.isci.baslat(_femm, dict(a.A), s, self.kl, self.sp1.value(), self.sp2.value(), exe)
        self.bas.setEnabled(False); self.dur.setEnabled(True); self.ac.setEnabled(True); self.pb.show(); self.pb.setRange(0, 0); self.dl.setText("⏳ FEMM başlatılıyor…")
        a.bildir("⏳ FEMM taraması başladı (%s)." % self.kl)

    def durdur(self):
        if self.kl: self.FM.durdur(self.kl)
        self.dl.setText("■ Durduruluyor…")

    def _ilerle(self, sn):
        n, top = self.FM.ilerleme(self.kl) if self.kl else (0, 1)
        if n: self.pb.setRange(0, top); self.pb.setValue(n)
        kalan = (top - n) * (sn / n) if n else None
        self.dl.setText("⏳ %d / %d çözüm, %s s geçti%s" % (n, top, sy(sn, 0), (", yaklaşık %s s kaldı" % sy(kalan, 0)) if kalan is not None else ""))

    def _bitti(self, r):
        a = self.ana; self.pb.hide(); self.dur.setEnabled(False); self.bas.setEnabled(bool(self.FM.femm_yolu()))
        if r.get("hatalar"):
            self.dl.setText("✖ " + r["hatalar"][0]); a.bildir("✖ FEMM: " + r["hatalar"][0][:150])
        else:
            r["A"] = self.A0; a.femm_son = r; self.dl.setText("✔ Bitti: %s s. Dosyalar çalışma klasöründe (motor.fem, yuksuz.csv, yuklu.csv)." % sy(r.get("sure", 0), 0))
            a.bildir("✔ FEMM taraması bitti.")
        self._goster()

    # ---- sonuç
    def _goster(self):
        while self.sonuc_yer.count():
            w = self.sonuc_yer.takeAt(0).widget(); w and w.deleteLater()
        r = getattr(self.ana, "femm_son", None)
        if not r: return
        t = self.ana.t
        if r.get("A") != self.ana.A:
            self.sonuc_yer.addWidget(ipucu("▲ Aşağıdaki FEMM sonucu eski girdilerle çizilmiş motora ait; girdiler değişti. Güncel motor için yeniden 'Çiz ve tara'."))
        k = Kart("Program ile kıyas (eğiksiz)")
        rows = []
        for ad, f, p, fk in r["kiyas"]:
            rows.append([ad, f if f is not None else "—", p if p is not None else "—", ("—" if fk is None else ("%s %+.1f %%" % ("✔" if abs(fk) <= (3 if "K_E" in ad else 5) else "▲", fk)).replace(".", ","))])
        # Program sütunu: akı temel dalgası s["dalgalar"]["aki_faz"]'tan (eğiklik payı çıkarılmış), L − M yerine programın doymamış Ls'i
        s = self.ana.s if (self.ana.s and r.get("A") == self.ana.A) else None
        psi_p = None; Ls_p = None
        if s:
            import grafikler as GR
            try: psi_p = GR.aki_temel(s, self.ana.A)[0]
            except Exception: psi_p = None
            Ls_p = s.get("Ls") * 1e6 if s.get("Ls") is not None else None
        def fk(p_, f_): return ("%+.1f %%" % ((p_ / f_ - 1) * 100)).replace(".", ",") if p_ is not None and f_ else ""
        LmM = r["LmM"] * 1e6 if r.get("LmM") is not None else None
        ek = [["Vuruntu (cogging) momenti tepe-tepe (Nm)", r.get("cogging_tt"), "programda hesaplanmaz; bu sayfadaki FEMM sonucunu kullan", ""],
              ["Akı halkalanması temel dalga tepe (Wb), eğiksiz", r.get("psi1"), psi_p if psi_p is not None else "—",
               "%s %s" % ("✔" if abs(psi_p / r["psi1"] - 1) <= 0.03 else "▲", fk(psi_p, r["psi1"])) if psi_p is not None and r.get("psi1") else ""],
              ["Yüklü taramada en büyük moment (Nm)", r.get("Tmax"), "—", ""], ["Moment, 60° pencere ortalaması en büyük (Nm)", r.get("T60"), "—", ""],
              ["L − M, yüklü ortalama (µH)", LmM, "%s  (%s)" % (anlamli(Ls_p, 4), s.get("L_model") or "doymamış") if Ls_p is not None else "—",
               "%s (hedef ±%%20)" % fk(Ls_p, LmM) if Ls_p is not None and LmM else ""],
              ["Uyarım akımı I (A)", r["bilgi"].get("I") if r["bilgi"].get("n2") else None, "—", ""]]
        rows += [[a_, x if x is not None else "—", p_, f_] for a_, x, p_, f_ in ek]
        tw = tablo(["Büyüklük", "FEMM", "Program", "Fark (program / FEMM − 1)"], rows, t, kalin=0)
        for i in range(tw.rowCount()):
            tw.item(i, 0).setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            it = tw.item(i, 3)
            if it and it.text().startswith("▲"): it.setForeground(QColor(t["uyari"])); f = it.font(); f.setBold(True); it.setFont(f)
        tw.setMinimumHeight(min(360, 34 * (len(rows) + 1))); k.v.addWidget(tw)
        k.v.addWidget(ipucu("K_E: 60 el. derecelik iletim penceresindeki ortalama zıt EMK'nın en büyüğü / açısal hız (yıldızda hat a-b; üçgende 3'ün katı harmonikler atılır). "
                            "K_T: ia = +I, ib = −I uyarımında 60° pencere ortalama momentinin en büyüğü / I; programın değeri aynı uyarımla kendi alan çözümünden. Hedef: K_E ±%3, K_T ±%5. "
                            "Akı halkalanması: programın A fazı akı dalgasının temel bileşeni; eğiklik varsa eğiklik payı (sin x / x) çıkarılarak eğiksize çevrilir. "
                            "L − M: program çalışma noktası endüktansını kullanır (mıknatıslar yerinde, anma momentindeki akımda; doyma içinde). Rotor kabı çok doymuş motorlarda program değeri FEMM'den büyük çıkabilir."))
        self.sonuc_yer.addWidget(k)
        from PySide6.QtWidgets import QTabWidget
        sek = QTabWidget(); sek.setMinimumHeight(420); Y = r["yuksuz"]; P = r["bilgi"]["P"]
        def aki(f, t):
            ax = f.add_subplot(1, 1, 1); th = [x[0] for x in Y]
            for j, (ad, st) in enumerate((("A", "-o"), ("B", "--s"), ("C", ":^"))):
                ax.plot(th, [x[2 + j] * 1e3 for x in Y], st, ms=3, color=t["vurgu"] if j == 0 else t["yazi"], lw=1.6, label="Faz %s (mWb)" % ad)
            eksen_suz(ax, t, "Yüksüz akı halkalanması (FEMM, eğiksiz)", "Rotor açısı, mekanik (derece)", "Akı halkalanması (mWb)"); lejant(ax, t)
        sek.addTab(GrafikKutusu(t, aki, lambda: (["Mekanik açı (derece)", "ψ_A (Wb)", "ψ_B (Wb)", "ψ_C (Wb)"], [[x[0], x[2], x[3], x[4]] for x in Y]), "femm_aki"), "Akı")
        E = r["emk"]; etik = "Sargı zıt EMK'sı" if r["bilgi"].get("ucgen") else "Hat zıt EMK'sı (a-b)"
        def emk(f, t):
            ax = f.add_subplot(1, 1, 1); ax.plot([x[0] for x in E], [x[1] for x in E], "-", color=t["vurgu"], lw=1.8, label=etik + " (V·s/rad)")
            ax.axhline(r["KE"], color=t["yazi"], ls="--", lw=1.1, label="_ke1"); ax.axhline(-r["KE"], color=t["yazi"], ls="--", lw=1.1, label="_ke")
            ax.annotate("± K_E = %s V·s/rad" % sy(r["KE"], 4), (0.01, r["KE"]), xycoords=("axes fraction", "data"), xytext=(0, 4), textcoords="offset points",
                        fontsize=8, fontweight="bold", color=t["yazi"])
            ax.set_xticks(range(0, 361, 60))
            eksen_suz(ax, t, "Zıt EMK, 1 rad/s başına (FEMM, eğiksiz)", "Elektriksel açı (derece)", "V·s/rad"); lejant(ax, t, loc="lower right")
        sek.addTab(GrafikKutusu(t, emk, lambda: (["Elektriksel açı (derece)", etik + " (V·s/rad)"], [[x[0], x[1]] for x in E]), "femm_emk"), "Zıt EMK")
        def vur(f, t):
            ax = f.add_subplot(1, 1, 1); ax.plot([x[0] for x in Y], [x[1] for x in Y], "-o", ms=3, color=t["vurgu"], lw=1.6, label="Vuruntu momenti (Nm)")
            eksen_suz(ax, t, "Yüksüz moment (vuruntu), tepe-tepe %s Nm" % sy(r["cogging_tt"], 4), "Rotor açısı, mekanik (derece)", "Moment (Nm)"); lejant(ax, t)
        sek.addTab(GrafikKutusu(t, vur, lambda: (["Mekanik açı (derece)", "Moment (Nm)"], [[x[0], x[1]] for x in Y]), "femm_vuruntu"), "Vuruntu")
        if r.get("yuklu"):
            Z = r["yuklu"]
            def yuk(f, t):
                ax = f.add_subplot(1, 1, 1); ax.plot([x[0] for x in Z], [x[1] for x in Z], "-o", ms=3, color=t["vurgu"], lw=1.6, label="Moment (Nm)")
                eksen_suz(ax, t, "Yüklü moment: ia = +%s A, ib = −%s A, ic = 0 (FEMM)" % (sy(r["bilgi"]["I"], 2), sy(r["bilgi"]["I"], 2)), "Rotor açısı, mekanik (derece)", "Moment (Nm)"); lejant(ax, t)
            sek.addTab(GrafikKutusu(t, yuk, lambda: (["Mekanik açı (derece)", "Moment (Nm)", "ψ_A (Wb)", "ψ_B (Wb)", "ψ_C (Wb)"], [list(x) for x in Z]), "femm_yuklu"), "Yüklü moment")
        self.sonuc_yer.addWidget(sek)


HEDEF = {"KE": 3.0, "KT": 5.0, "L": 20.0}
L_NEDEN = {k: "rotor kabı çok doymuş" for k in ("E03", "E11", "hyperion1", "hyperion", "E01", "tez24")}    # yüklü endüktans hedef dışı: Fable'ın tanısı (BURADAN_BASLA.md)


def _ek_inde(n):
    """Türkçe iyelik + bulunma eki: 23 -> 23'ünde, 28 -> 28'inde, 29 -> 29'unda"""
    birler = {1: "inde", 2: "sinde", 3: "ünde", 4: "ünde", 5: "inde", 6: "sında", 7: "sinde", 8: "inde", 9: "unda"}
    onlar = {1: "unda", 2: "sinde", 3: "unda", 4: "ında", 5: "sinde", 6: "ında", 7: "inde", 8: "inde", 9: "ında"}
    if n % 10: e = birler[n % 10]
    elif n % 100: e = onlar[(n % 100) // 10]
    else: e = "ünde" if n % 1000 else "inde"
    return "%d'%s" % (n, e)


def dogrulama():
    try:
        with open(os.path.join(os.path.dirname(KOK), "hakem", "dogrulama.json"), encoding="utf-8") as f: return json.load(f)
    except Exception: return None


def dogrulama_ozet(M):
    """('K_E', kaç tanesi hedefte, kaç motor) üçlüleri; yalnız dogrulama.json'daki sayılardan"""
    o = []
    for k, ad in (("KE", "K_E"), ("KT", "moment"), ("L", "endüktans")):
        x = [m[k + "_fark"] for m in M if m.get(k + "_fark") is not None]
        o.append((ad, sum(abs(v) <= HEDEF[k] for v in x), len(x)))
    return o


class FemmSonucSayfasi(QWidget):
    """Doğrulama: FEMM ile kıyas (hakem/dogrulama.json)"""
    def __init__(self, ana):
        super().__init__(); self.ana = ana; t = ana.t
        v = QVBoxLayout(self); v.setContentsMargins(22, 16, 22, 12); v.setSpacing(10)
        v.addWidget(baslik_etiketi("Doğrulama: FEMM ile kıyas"))
        v.addWidget(ipucu("Programın hesabı, aynı motorların FEMM sonlu eleman çözümüyle karşılaştırıldı. Fark = program / FEMM − 1."))
        D = dogrulama()
        if not D:
            v.addWidget(ipucu("✖ hakem/dogrulama.json bulunamadı.")); v.addStretch(1); return
        M = D["motorlar"]; oz = dict((a, (n, m)) for a, n, m in dogrulama_ozet(M))
        k = Kart("Özet", "bilgi_kart")
        k.v.addWidget(ipucu("K_E %d motorun %s ±%%3 içinde; moment %d motorun %s ±%%5 içinde; endüktans %d motorun %s ±%%20 içinde. "
                            "▲ işaretli farklar hedefin dışında." % (oz["K_E"][1], _ek_inde(oz["K_E"][0]), oz["moment"][1], _ek_inde(oz["moment"][0]),
                                                                    oz["endüktans"][1], _ek_inde(oz["endüktans"][0]))))
        if D.get("not_"): k.v.addWidget(ipucu(D["not_"]))
        v.addWidget(k)
        k2 = Kart("Endüktans sütunu hakkında", "bilgi_kart")
        k2.v.addWidget(ipucu("● Program çalışma noktası endüktansını kullanır (mıknatıslar yerinde, anma momentindeki akımda, doyma içinde); L sütunu bu değerdir. "
                             "▲ Endüktans, rotor boyunduruğu (kabı) çok doymuş motorlarda fazla çıkıyor (hedef ±%%20; %d motorun %s tutuyor). "
                             "Endüktans akım dalgalanmasını ve komütasyonu etkiler; devir ve moment üzerindeki etkisi küçüktür. "
                             "K_E ve moment sütunları programın asıl doğruluk ölçüsüdür." % (oz["endüktans"][1], _ek_inde(oz["endüktans"][0]))))
        v.addWidget(k2)
        def fark(m, a):
            x = m.get(a + "_fark")
            if x is None: return "—"
            return ("▲ " if abs(x) > HEDEF[a] else "✔ ") + ("%+.1f %%" % x).replace(".", ",")
        def say(x, b=4): return "—" if x is None else anlamli(x, b)
        def neden(m):
            x = m.get("L_fark")
            return L_NEDEN.get(m["ad"], "") if x is not None and abs(x) > HEDEF["L"] else ""
        rows = [[m["ad"], m.get("aciklama", ""), "%d/%d" % (m["Q"], m["P"]), m.get("baglanti", ""),
                 say(m.get("KE_femm")), say(m.get("KE_prog")), fark(m, "KE"),
                 say(m.get("KT_femm")), say(m.get("KT_prog")), fark(m, "KT"),
                 say(m["L_femm"] * 1e6 if m.get("L_femm") is not None else None), say(m["L_prog"] * 1e6 if m.get("L_prog") is not None else None), fark(m, "L"), neden(m)] for m in M]
        bas = ["Motor", "Açıklama", "Oluk/kutup", "Bağlantı", "K_E FEMM (Vs/rad)", "K_E program", "K_E fark (hedef ±3 %)",
               "K_T FEMM (Nm/A)", "K_T program", "K_T fark (hedef ±5 %)", "L FEMM (µH)", "L program (µH)", "L fark (hedef ±20 %)", "Neden (L hedef dışı)"]
        tw = tablo(bas, rows, t, kalin=0)
        for i in range(tw.rowCount()):
            for j in (6, 9, 12):
                it = tw.item(i, j)
                if it and it.text().startswith("▲"):
                    it.setForeground(QColor(t["uyari"])); f = it.font(); f.setBold(True); it.setFont(f)
        v.addWidget(tw, 1)
        h = QHBoxLayout(); c = QPushButton("CSV kaydet"); c.clicked.connect(lambda: csv_kaydet(self, bas, rows, ad="dogrulama_femm.csv")); h.addWidget(c)
        h.addWidget(ipucu("✔ = hedef içinde, ▲ = hedef dışında, — = bu motor için ölçüm yok. Program, FEMM ile aynı malzeme eğrilerini kullandı; eğiklik yok."), 1); v.addLayout(h)


# ===================================================================== Destek / Hakkında
class DestekSayfasi(QWidget):
    def __init__(self, ana):
        super().__init__(); self.ana = ana
        import alanlar as AL
        kay = QScrollArea(); kay.setWidgetResizable(True); ic = QWidget(); kay.setWidget(ic); d = QVBoxLayout(self); d.setContentsMargins(0, 0, 0, 0); d.addWidget(kay)
        v = QVBoxLayout(ic); v.setContentsMargins(22, 16, 22, 12); v.setSpacing(12)
        h = QHBoxLayout(); lg = QLabel(); lg.setPixmap(QPixmap(os.path.join(KOK, "veri", "lljoye_logo.png")).scaled(120, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation)); h.addWidget(lg)
        b = QVBoxLayout(); b.addWidget(baslik_etiketi("lljoye BLDC Motor Tasarım  v%s" % CK.SURUM)); b.addWidget(QLabel("Geliştiren: %s" % CK.GELISTIREN))
        s = QLabel(AL.V["SLOGAN"]); s.setObjectName("slogan_acik"); b.addWidget(s); b.addStretch(1); h.addLayout(b, 1); v.addLayout(h)
        k = Kart("Hoş geldin", "bilgi_kart"); k.v.addWidget(ipucu(karsilama())); v.addWidget(k)
        bk = Kart("Bağlantılar"); g = QHBoxLayout()
        for ad, url in AL.V["LINKLER"]:
            bt = QPushButton("%s  ↗" % ad); bt.setToolTip(url); bt.clicked.connect(lambda _=False, u=url: QDesktopServices.openUrl(QUrl(u))); g.addWidget(bt)
        g.addStretch(1); bk.v.addLayout(g); v.addWidget(bk)
        yk = Kart("Yenilikler"); tb = QTextBrowser(); tb.setMinimumHeight(260)
        h = ["<h3>4.0</h3><ul>" + "".join("<li>%s</li>" % x for x in YENI_40) + "</ul>"]
        for sur, L in AL.V["YENILIKLER"]: h.append("<h3>%s</h3><ul>%s</ul>" % (sur, "".join("<li>%s</li>" % x for x in L)))
        tb.setHtml("".join(h)); yk.v.addWidget(tb); v.addWidget(yk)
        # güncelleme (26.11)
        import guncelleme as GN
        gk = Kart("Güncelleme"); gh = QHBoxLayout()
        gb = QPushButton("Yeni sürümü denetle"); gb.clicked.connect(lambda: (getattr(ana, "guncelleyici", None) or GN.Denetleyici(ana)).baslat(elle=True)); gh.addWidget(gb)
        from PySide6.QtWidgets import QCheckBox
        cb = QCheckBox("Açılışta yeni sürümü denetle"); cb.setChecked(GN.ayar().get("acilista", True)); cb.toggled.connect(lambda x: GN.ayar_kaydet(acilista=bool(x))); gh.addWidget(cb)
        if GN.ayar().get("atla"):
            ab = QPushButton("Atlanan sürümü (%s) yeniden sor" % GN.ayar()["atla"]); ab.clicked.connect(lambda: (GN.ayar_kaydet(atla=None), ab.setEnabled(False))); gh.addWidget(ab)
        gh.addStretch(1); gk.v.addLayout(gh)
        gk.v.addWidget(ipucu("Kullandığın sürüm: %s. Denetim yalnız GitHub'a son sürümün hangisi olduğunu sorar; senin hakkında hiçbir bilgi gönderilmez. "
                             "Yeni sürüm varsa 'İndir ve kur', 'Daha sonra' ya da 'Bu sürümü atla' seçebilirsin. "
                             "Kurulum eski sürümü kaldırıp yenisini kurar; Motor Arşivin ve kendi malzemelerin silinmez.%s"
                             % (CK.SURUM, ("<br>Kaynak kodu ve bütün sürümler: github.com/%s" % GN.GITHUB_DEPO) if GN.GITHUB_DEPO else "")))
        v.addWidget(gk)


import dogruluk as _DG
YENI_40 = ["Hesap baştan yazıldı: mıknatıs akısı alan çözümünden, dişler ve rotor kabı doyma ağıyla; %d motorluk FEMM setiyle karşılaştırıldı (%s; Doğrulama sayfası). "
           "Hyperion ZS4045 tezgâh ölçümüyle karşılaştırma: Örnek motorlar sayfası." % (_DG.motor_sayisi(), _DG.cumle(endüktans=False)),
           "6 adımlı sürücü zaman benzetimi: akım ve moment dalgası, çalışma noktası, kilitli rotor.",
           "Malzemeler yalnız kaynaklı katalog verisi (Cogent/Surahammars, Arnold, FEMM kütüphanesi); B-H uzatması ayrı gösterilir. Kendi malzemeni ekleyebilirsin.",
           "Eğiklik girdisi (kaç oluk adımı).", "Yeni arayüz: koyu / açık tema, renk körü dostu (simge + yazı + çizgi tipi), hesap arka planda (arayüz donmaz).",
           "Yaklaşık ısıl model (kaynaklı katsayılar; açıkken sargı direnci hesaplanan sıcaklıkta alınır). Demir kaybı üretim katsayısı. Beş yük tipi. Eşdeğer EN sac kaliteleri.",
           "Sihirbaz: boş bırakılan ölçüleri kaynaklı boyutlandırma kurallarıyla seçer, sonra desen aramasıyla iyileştirir.",
           "FEMM'de çiz ve tara: motor programdan FEMM'e çizilir, taranır, sonuçlar programla yan yana gösterilir.",
           "Bu sürümde yok: rotor (mıknatıs, kap) kayıpları, vuruntu momenti hesabı (FEMM sayfası var), Halbach, FOC sürüş, demirsiz (plastik) stator."]


def karsilama():
    import alanlar as AL
    m = AL.V["KARSILAMA"]
    m = m.replace("devrini, akımını, verimini ve ısınmasını yaklaşık olarak hesaplar", "devrini, akımını ve verimini hesaplar")
    m = m.replace("Motorunu ücretsiz FEMM programıyla çizip tarayabilir, hesabı bu sonuca göre düzeltebilirsin. Hesaplar, yayımlanmış motor verileriyle karşılaştırılarak kontrol edildi.",
                  "Hesap, ücretsiz FEMM programıyla taranan %d motorla ve tezgâhta ölçülmüş bir motorla karşılaştırılarak kontrol edildi." % _DG.motor_sayisi())
    return m
