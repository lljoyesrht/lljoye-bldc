# -*- coding: utf-8 -*-
"""Tasarım sihirbazı: şu anki tasarımdan başlar, seçilen girdileri değiştirerek hedefe göre en iyi tasarımı arar.
Hedefler eski programdakiyle aynı (SIH_HEDEF). Her deneme yeni hesapla (motor.analiz) yapılır; denemeler arka planda, paralel.
Arama: koordinat (desen) araması: her turda her serbest girdi için iki komşu denenir, iyileşme yoksa adım yarıya iner."""
import copy, math
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox, QCheckBox, QLineEdit, QGridLayout, QProgressBar, QStackedWidget, QWidget, QSpinBox)
import alanlar as AL, ek_hesap, denetim, boyutlandir as BY
from isci import Toplu
from cikti import sy
from ortak import Kart, ipucu, tablo, GenisCombo

DEGISKEN = [("zs", "Oluktaki iletken sayısı (tur)", "tam", 2), ("L", "Paket boyu", "oran", 0.15), ("lm", "Mıknatıs kalınlığı", "oran", 0.15),
            ("Hs2", "Oluk derinliği", "oran", 0.12), ("dw", "Tel çapı", "oran", 0.10), ("nstr", "Damar sayısı", "tam", 1)]


def puan(hedef, A, s, ister):
    """büyük = iyi. Kısıt aşımı ceza olarak düşülür; ceza > 0 ise tasarım 'uygun değil'."""
    if not s or "n" not in s: return -1e9, 1e9, None
    E = ek_hesap.ekler(A, s); ceza = 0.0
    Pr, nr = float(A["Pr"]), float(A["nr"])
    if s["Pout"] < 0.95 * Pr and hedef != 3: ceza += (0.95 * Pr - s["Pout"]) / Pr * 10
    if abs(s["n"] / nr - 1) > 0.05 and hedef != 3: ceza += (abs(s["n"] / nr - 1) - 0.05) * 10
    lo, hi = denetim.SOGUTMA_J.get(str(A.get("sogutma")), (15, 30))
    if s["J"] > hi: ceza += (s["J"] - hi) / hi * 5
    D = max(float(A["Sod"]), float(A["Rod"])); L = float(A["L"])
    if ister.get("Dmax") and D > ister["Dmax"]: ceza += (D - ister["Dmax"]) / ister["Dmax"] * 20
    if ister.get("Lmax") and L > ister["Lmax"]: ceza += (L - ister["Lmax"]) / ister["Lmax"] * 20
    if ister.get("mmax") and E.get("m_top") and E["m_top"] * 1000 > ister["mmax"]: ceza += (E["m_top"] * 1000 - ister["mmax"]) / ister["mmax"] * 20
    def asim(deger, sinir, ust=True):
        if deger is None: return 0.0
        fark = (deger - sinir) if ust else (sinir - deger)
        return max(0.0, fark) / max(abs(sinir), 1e-9) * 20
    if ister.get("Imax"): ceza += asim(s["Idc"], ister["Imax"])
    I = s.get("isil") or {}
    if ister.get("Tmax") and I and not I.get("hata"): ceza += asim(I["T_sargi"][1], ister["Tmax"])
    if ister.get("Pmin"): ceza += asim(s["Pout"], ister["Pmin"], ust=False)
    if ister.get("nmin"): ceza += asim(s["n"], ister["nmin"], ust=False)
    if ister.get("nmax"): ceza += asim(s["n"], ister["nmax"])
    if ister.get("effmin"): ceza += asim(s["eff"], ister["effmin"], ust=False)
    if hedef == 0: p = s["eff"]
    elif hedef == 1: p = (E["W_g"] or 0) * 100
    elif hedef == 2: p = -s["Irms"]
    else: p = -abs(s["n"] / nr - 1) * 100
    return p - ceza * 100, ceza, E


class Sihirbaz(QDialog):
    def __init__(self, ana):
        super().__init__(ana); self.ana = ana; self.setWindowTitle("Tasarım sihirbazı"); self.resize(900, 640)
        self.toplu = Toplu(self); self.toplu.ilerledi.connect(self._ilerledi); self.toplu.bitti.connect(self._tur_bitti)
        v = QVBoxLayout(self); self.yigin = QStackedWidget(); v.addWidget(self.yigin, 1)
        # 1. adım
        from PySide6.QtWidgets import QScrollArea
        kay = QScrollArea(); kay.setWidgetResizable(True); s1 = QWidget(); kay.setWidget(s1); a = QVBoxLayout(s1)
        a.addWidget(QLabel("<b style='font-size:13pt'>1. Hedef ve serbest girdiler</b>"))
        a.addWidget(ipucu("Sihirbaz ŞU ANKİ tasarımdan başlar (önce kaba ölçüleri girdi sayfalarından ver). İşaretlediğin girdileri değiştirerek hedefe göre en iyiyi arar. "
                          "Her deneme tam hesaptır (5-15 s); denemeler aynı anda %d çekirdekte yapılır." % self.toplu.n))
        k = Kart("Hedef"); self.hedef = GenisCombo(); self.hedef.addItems(AL.V["SIH_HEDEF"]); self.hedef.setCurrentIndex(0); k.v.addWidget(self.hedef)
        k.v.addWidget(ipucu("Her hedefte şunlar da istenir: çıkış gücü ≥ anma gücünün %95'i, devir anma devrinin ±%5'i içinde (K_v hedefinde yalnız devir), akım yoğunluğu soğutma sınırı içinde."))
        a.addWidget(k)
        k2 = Kart("Serbest girdiler (değiştirilebilir)"); g = QGridLayout(); self.cb = {}
        for i, (key, ad, tur, adim) in enumerate(DEGISKEN):
            c = QCheckBox("%s  (şu an %s)" % (ad, sy(float(ana.A.get(key, 0))))); c.setChecked(key in ("zs", "L")); g.addWidget(c, i // 2, i % 2); self.cb[key] = c
        k2.v.addLayout(g); a.addWidget(k2)
        k3 = Kart("İsterler (boş = sınır yok)"); g = QGridLayout(); self.ist = {}
        for i, (key, ad, b) in enumerate(AL.V["ISTER"]):
            g.addWidget(QLabel("%s (%s)" % (ad, b)), i, 0); e = QLineEdit(); e.setMaximumWidth(100); g.addWidget(e, i, 1); self.ist[key] = e
        n_ist = len(AL.V["ISTER"])
        g.addWidget(QLabel("En çok deneme sayısı"), n_ist, 0); self.nmax = QSpinBox(); self.nmax.setRange(6, 200); self.nmax.setValue(36); g.addWidget(self.nmax, n_ist, 1)
        k3.v.addLayout(g); a.addWidget(k3)
        k4 = Kart("Başlangıç ölçüleri"); self.bos_sec = QCheckBox("Boş bıraktığım ölçüleri program seçsin (kaynaklı boyutlandırma kurallarıyla; sonra arama aynen sürer)")
        self.bos_sec.setChecked(False); k4.v.addWidget(self.bos_sec)
        g = QGridLayout(); self.bk = {}
        for i, (key, ad, b, ipu) in enumerate((("D", "Motorun dış çapı", "mm", "Boş = paket boyundan hesaplanır."), ("L", "Paket boyu", "mm", "Boş = dış çaptan hesaplanır."),
                                               ("g", "Hava aralığı", "mm", "Boş = şu anki tasarımdaki değer."))):
            g.addWidget(QLabel("%s (%s)" % (ad, b)), i, 0); e = QLineEdit(); e.setPlaceholderText("boş = program seçer"); e.setToolTip(ipu); e.setMaximumWidth(120); g.addWidget(e, i, 1); self.bk[key] = e
        for j, (key, (ad, vv, b, kayn)) in enumerate(BY.HEDEF.items()):
            i = j + 3; g.addWidget(QLabel("%s (%s)" % (ad, b)), i, 0); e = QLineEdit(sy(vv if vv is not None else BY.sigma_varsayilan(ana.A.get("sogutma")))); e.setMaximumWidth(120)
            e.setToolTip(kayn); g.addWidget(e, i, 1); l = QLabel(kayn); l.setObjectName("ipucu"); l.setWordWrap(True); g.addWidget(l, i, 2); self.bk[key] = e
        g.setColumnStretch(2, 1); k4.v.addLayout(g)
        k4.v.addWidget(ipucu("Q, P, gerilim, anma gücü / devri, malzemeler ve oluk ağzı ölçüleri şu anki tasarımdan alınır. Kaynaklar: Pyrhönen ve ark. 2014; Hanselman 2006; Miller 1989 (Formüller sayfası)."))
        self.bas_l = QLabel(); self.bas_l.setWordWrap(True); self.bas_l.setTextInteractionFlags(Qt.TextSelectableByMouse); k4.v.addWidget(self.bas_l)
        a.addWidget(k4); a.addStretch(1)
        self.yigin.addWidget(kay)
        # 2. adım
        s2 = QWidget(); b = QVBoxLayout(s2); b.addWidget(QLabel("<b style='font-size:13pt'>2. Arama sürüyor</b>"))
        self.pb = QProgressBar(); b.addWidget(self.pb); self.pl = QLabel(); b.addWidget(self.pl); self.en_iyi = QLabel(); self.en_iyi.setWordWrap(True); b.addWidget(self.en_iyi)
        self.tyer = QVBoxLayout(); b.addLayout(self.tyer, 1); self.yigin.addWidget(s2)
        # düğmeler
        h = QHBoxLayout(); self.geri = QPushButton("Kapat"); self.geri.clicked.connect(self.kapat); h.addWidget(self.geri); h.addStretch(1)
        self.dur = QPushButton("Durdur"); self.dur.clicked.connect(self.durdur); self.dur.hide(); h.addWidget(self.dur)
        self.ileri = QPushButton("▶  Aramayı başlat"); self.ileri.setObjectName("birincil"); self.ileri.clicked.connect(self.baslat); h.addWidget(self.ileri)
        self.uygula = QPushButton("Seçili tasarımı uygula"); self.uygula.setObjectName("birincil"); self.uygula.clicked.connect(self._uygula); self.uygula.hide(); h.addWidget(self.uygula)
        v.addLayout(h)

    # ------------------------------------------------------------------
    def baslat(self):
        import alanlar as AL2
        self.serbest = [d for d in DEGISKEN if self.cb[d[0]].isChecked()]
        if not self.serbest: self.pl.setText("✖ En az bir serbest girdi seç."); return
        self.ister = {}
        for k, e in self.ist.items():
            if e.text().strip():
                try: self.ister[k] = AL2.sayi_oku(e.text())
                except ValueError: pass
        self.h = self.hedef.currentIndex(); self.N = self.nmax.value(); self.adim = {d[0]: d[3] for d in self.serbest}
        self.merkez = copy.deepcopy(self.ana.A); self.denenen = []; self.sayac = 0; self.en = None; ilk = [self.merkez]
        if self.bos_sec.isChecked():
            def oku(k):
                t = self.bk[k].text().strip()
                return AL2.sayi_oku(t) if t else None
            try: D, L, g = oku("D"), oku("L"), oku("g"); hed = {k: oku(k) for k in BY.HEDEF}
            except ValueError as e: self.bas_l.setText("✖ Sayı okunamadı: %s" % e); return
            A, ack, hat = BY.baslangic(self.ana.A, D=D, L=L, g=g, hedef=hed)
            self.bas_l.setText("<b>Başlangıç ölçüleri:</b><br>" + "<br>".join("• <b>%s = %s</b> — %s" % x for x in ack) + ("<br><b>✖ %s</b>" % "<br>✖ ".join(hat) if hat else ""))
            if hat: return
            self.baslangic_ack = ack; self.merkez = A; ilk = BY.tur_tarama(A)
            if "zs" not in self.adim: self.serbest = [d for d in DEGISKEN if d[0] == "zs"] + self.serbest; self.adim["zs"] = 2
        self.yigin.setCurrentIndex(1); self.ileri.hide(); self.dur.show(); self.geri.setText("Kapat")
        self._tur(ilk)

    def _komsu(self):
        L = []
        for key, ad, tur, _ in self.serbest:
            x = float(self.merkez[key]); a = self.adim[key]
            for yon in (-1, 1):
                if tur == "tam":
                    y = int(round(x + yon * a)); y = y + (y % 2) if key == "zs" else y
                    if y < (2 if key == "zs" else 1): continue
                else: y = round(x * (1 + yon * a), 4)
                A = copy.deepcopy(self.merkez); A[key] = y
                if key == "L" and abs(float(self.merkez.get("Lr", x)) - x) < 1e-9: A["Lr"] = y
                L.append(A)
        return L

    def _tur(self, Alar):
        Alar = Alar[: max(0, self.N - self.sayac)]
        if not Alar: self._bitir(); return
        self.bu_tur = Alar; self.toplu.baslat(Alar)

    def _ilerledi(self, b, n, sn):
        self.pb.setRange(0, self.N); self.pb.setValue(self.sayac + b); self.pl.setText("⏳ %d / %d deneme bitti (%s s)" % (self.sayac + b, self.N, sy(sn, 0)))

    def _tur_bitti(self, sonuclar):
        self.sayac += len(sonuclar); iyilesti = False
        for A, s in zip(self.bu_tur, sonuclar):
            p, ceza, E = puan(self.h, A, s, self.ister); self.denenen.append((p, ceza, A, s))
            if self.en is None or p > self.en[0]: self.en = (p, ceza, A, s); iyilesti = True
        if self.en: self.merkez = copy.deepcopy(self.en[2])
        self._tablo()
        if not iyilesti:
            for k in self.adim: self.adim[k] = max(1, self.adim[k] // 2) if isinstance(self.adim[k], int) else self.adim[k] / 2
            if all((isinstance(a, int) and a <= 1) or (not isinstance(a, int) and a < 0.01) for a in self.adim.values()) and len(self.denenen) > 1:
                self._bitir(); return
        if self.sayac >= self.N: self._bitir(); return
        self._tur(self._komsu())

    def _tablo(self):
        while self.tyer.count():
            w = self.tyer.takeAt(0).widget(); w and w.deleteLater()
        iyi = sorted(self.denenen, key=lambda x: -x[0])[:8]; self.aday = iyi
        bas = [d[1] for d in self.serbest] + ["Devir", "Moment", "Verim %", "I_rms", "J", "Uygun mu"]
        rows = []
        for p, ceza, A, s in iyi:
            r = [sy(float(A[d[0]])) for d in self.serbest]
            if s and "n" in s: r += [sy(s["n"], 0), sy(s["T"], 3), sy(s["eff"], 1), sy(s["Irms"], 2), sy(s["J"], 1), "✔ uygun" if ceza <= 0 else "▲ kısıt aşılıyor"]
            else: r += ["—"] * 5 + ["✖ hesaplanamadı"]
            rows.append(r)
        self.tw = tablo(bas, rows, kalin=len(self.serbest)); self.tw.selectRow(0); self.tyer.addWidget(self.tw)
        if self.en and self.en[3] and "n" in self.en[3]:
            s = self.en[3]; self.en_iyi.setText("En iyi şimdiye kadar: %s rpm, %s Nm, verim %%%s, I_rms %s A  (%s)" % (sy(s["n"], 0), sy(s["T"], 3), sy(s["eff"], 1), sy(s["Irms"], 2), "✔ kısıtlar tutuyor" if self.en[1] <= 0 else "▲ kısıt aşılıyor"))

    def _bitir(self):
        self.dur.hide(); self.uygula.show(); self.pl.setText("✔ Arama bitti: %d deneme. Listeden bir tasarım seçip uygula." % len(self.denenen))

    def durdur(self): self.toplu.iptal(); self._bitir()

    def _uygula(self):
        r = self.tw.currentRow()
        if r < 0 or r >= len(self.aday): return
        A = self.aday[r][2]
        anah = [d[0] for d in self.serbest] + ["Lr"] + (["Sod", "Sid", "Rod", "Rid", "lm", "wt", "zs", "dw", "Hs2", "L", "oluk_tipi"] if self.bos_sec.isChecked() else [])
        for key in anah:
            if key in A: self.ana.A[key] = A[key]
        self.ana.girdi(None, None); self.ana.tum_girdileri_yenile(); self.ana.bildir("Sihirbazın tasarımı uygulandı."); self.accept()

    def kapat(self): self.toplu.iptal(); self.toplu.kapat(); self.reject()

    def closeEvent(self, e): self.toplu.iptal(); self.toplu.kapat(); super().closeEvent(e)
