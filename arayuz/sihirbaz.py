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


ADIM_SIFIR = dict(L=0.2, lm=0.3, hry=0.2, hy=0.2, wt=0.2, h2=0.2)      # sıfırdan tasarımda aranan ölçüler ve ilk adım oranları (iyileşme yoksa yarıya iner)


def puan(hedef, A, s, ister):
    """büyük = iyi. Kısıt aşımı ceza olarak düşülür; ceza > 0 ise tasarım 'uygun değil'."""
    if not s or "n" not in s: return -1e9, 1e9, None
    E = ek_hesap.ekler(A, s); ceza = 0.0
    Pr, nr = float(A["Pr"]), float(A["nr"])
    if s["Pout"] < 0.95 * Pr and hedef != 3: ceza += (0.95 * Pr - s["Pout"]) / Pr * 10
    if abs(s["n"] / nr - 1) > 0.05 and hedef != 3: ceza += (abs(s["n"] / nr - 1) - 0.05) * 10
    lo, hi = denetim.SOGUTMA_J.get(str(A.get("sogutma")), (15, 30))
    if s["J"] > hi: ceza += (s["J"] - hi) / hi * 5
    try: ceza += sum(1.0 for d in denetim.denetle(A, s, E) if d[0] == "HATA")      # programın kendi denetimi HATA diyorsa (bakır sığmıyor vb.) uygun değil
    except Exception: pass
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
        a.addWidget(QLabel("<b style='font-size:13pt'>1. Hedef ve isterler</b>"))
        a.addWidget(ipucu("İsterleri yaz ve Aramayı başlat'a bas. Motorun ne için yapıldığı (batarya gerilimi, anma gücü ve devri, soğutma), rotorun içte mi dışta mı olduğu, "
                          "malzemeler ve oluk ağzı ölçüleri girdi sayfalarından alınır. Gerisini program seçer: oluk/kutup sayısı (yaygın dengeli seçenekler denenir), çaplar, mıknatıs, diş, "
                          "oluk derinliği, tur, tel ve paket boyu. Tel her denemede oluğu doluluk sınırına kadar dolduracak biçimde seçilir. "
                          "Her deneme tam hesaptır (5-15 s); denemeler aynı anda %d çekirdekte yapılır. Paket boyu sınırı vermezsen verim için motor uzayabilir." % self.toplu.n))
        k = Kart("Hedef"); self.hedef = GenisCombo(); self.hedef.addItems(AL.V["SIH_HEDEF"]); self.hedef.setCurrentIndex(0); k.v.addWidget(self.hedef)
        k.v.addWidget(ipucu("Her hedefte şunlar da istenir: çıkış gücü ≥ anma gücünün %95'i, devir anma devrinin ±%5'i içinde (K_v hedefinde yalnız devir), akım yoğunluğu soğutma sınırı içinde."))
        a.addWidget(k)
        k2 = Kart("İsteğe bağlı: şu anki tasarımdan başla"); g = QGridLayout(); self.cb = {}
        self.su_an = QCheckBox("Sıfırdan tasarlama, şu anki tasarımdan başla: yalnız işaretli girdiler değişsin (dış çap isteri varsa tasarım o çapa ölçeklenir)")
        self.su_an.setChecked(False); k2.v.addWidget(self.su_an)
        for i, (key, ad, tur, adim) in enumerate(DEGISKEN):
            c = QCheckBox("%s  (şu an %s)" % (ad, sy(float(ana.A.get(key, 0))))); c.setChecked(key in ("zs", "L")); g.addWidget(c, i // 2, i % 2); self.cb[key] = c
        k2.v.addLayout(g)
        def _etkin(_=None):
            for c in self.cb.values(): c.setEnabled(self.su_an.isChecked())
        self.su_an.toggled.connect(_etkin); _etkin()
        k3 = Kart("İsterler (boş = sınır yok)"); g = QGridLayout(); self.ist = {}
        for i, (key, ad, b) in enumerate(AL.V["ISTER"]):
            g.addWidget(QLabel("%s (%s)" % (ad, b)), i, 0); e = QLineEdit(); e.setMaximumWidth(100); g.addWidget(e, i, 1); self.ist[key] = e
        n_ist = len(AL.V["ISTER"])
        g.addWidget(QLabel("En çok deneme sayısı"), n_ist, 0); self.nmax = QSpinBox(); self.nmax.setRange(6, 300); self.nmax.setValue(100); g.addWidget(self.nmax, n_ist, 1)
        k3.v.addLayout(g); a.addWidget(k3); a.addWidget(k2)
        k4 = Kart("Sıfırdan tasarımın başlangıç kuralları (isteğe bağlı; aramanın başlangıç noktası)")
        g = QGridLayout(); self.bk = {}
        for i, (key, ad, b, ipu) in enumerate((("D", "Motorun dış çapı", "mm", "Boş = paket boyundan hesaplanır."), ("L", "Paket boyu", "mm", "Boş = dış çaptan hesaplanır."),
                                               ("g", "Hava aralığı", "mm", "Boş = şu anki tasarımdaki değer."))):
            g.addWidget(QLabel("%s (%s)" % (ad, b)), i, 0); e = QLineEdit(); e.setPlaceholderText("boş = program seçer"); e.setToolTip(ipu); e.setMaximumWidth(120); g.addWidget(e, i, 1); self.bk[key] = e
        for j, (key, (ad, vv, b, kayn)) in enumerate(BY.HEDEF.items()):
            i = j + 3; g.addWidget(QLabel("%s (%s)" % (ad, b)), i, 0); e = QLineEdit(sy(vv if vv is not None else BY.varsayilan(key, ana.A.get("sogutma")))); e.setMaximumWidth(120)
            e.setToolTip(kayn); g.addWidget(e, i, 1); l = QLabel(kayn); l.setObjectName("ipucu"); l.setWordWrap(True); g.addWidget(l, i, 2); self.bk[key] = e
        g.setColumnStretch(2, 1); k4.v.addLayout(g)
        k4.v.addWidget(ipucu("Başlangıç ölçüleri bu kurallarla bulunur, sonra arama hepsini değiştirir. Dış çap boşsa isterdeki en büyük dış çap, o da yoksa şu anki tasarımın dış çapı kullanılır. "
                             "Kaynaklar: Pyrhönen ve ark. 2014; Hanselman 2006; Miller 1989 (Formüller sayfası)."))
        self.bas_l = QLabel(); self.bas_l.setWordWrap(True); self.bas_l.setTextInteractionFlags(Qt.TextSelectableByMouse); k4.v.addWidget(self.bas_l)
        a.addWidget(k4); a.addStretch(1)
        self.yigin.addWidget(kay)
        # 2. adım
        s2 = QWidget(); b = QVBoxLayout(s2); b.addWidget(QLabel("<b style='font-size:13pt'>2. Arama sürüyor</b>"))
        self.pb = QProgressBar(); b.addWidget(self.pb); self.pl = QLabel(); b.addWidget(self.pl); self.en_iyi = QLabel(); self.en_iyi.setWordWrap(True); b.addWidget(self.en_iyi)
        self.tyer = QVBoxLayout(); b.addLayout(self.tyer, 1); self.yigin.addWidget(s2)
        # düğmeler
        h = QHBoxLayout(); self.geri = QPushButton("Kapat"); self.geri.clicked.connect(self.kapat); h.addWidget(self.geri)
        self.durum = QLabel(); self.durum.setWordWrap(True); h.addWidget(self.durum, 1)
        self.dur = QPushButton("Durdur"); self.dur.clicked.connect(self.durdur); self.dur.hide(); h.addWidget(self.dur)
        self.ileri = QPushButton("▶  Aramayı başlat"); self.ileri.setObjectName("birincil"); self.ileri.clicked.connect(self.baslat); h.addWidget(self.ileri)
        self.uygula = QPushButton("Seçili tasarımı uygula"); self.uygula.setObjectName("birincil"); self.uygula.clicked.connect(self._uygula); self.uygula.hide(); h.addWidget(self.uygula)
        v.addLayout(h)

    # ------------------------------------------------------------------
    def baslat(self):
        import alanlar as AL2
        self.durum.setText("")
        self.ister = {}
        for k, e in self.ist.items():
            if e.text().strip():
                try: self.ister[k] = AL2.sayi_oku(e.text())
                except ValueError: self.durum.setText("✖ İsterlerde okunamayan sayı: '%s'" % e.text()); return
        self.h = self.hedef.currentIndex(); self.N = self.nmax.value()
        self.merkez = copy.deepcopy(self.ana.A); self.denenen = []; self.sayac = 0; self.en = None; ilk = [self.merkez]
        self.kip = "su_an"; self.bas_l.setText("")
        def oku(k):
            t = self.bk[k].text().strip()
            return AL2.sayi_oku(t) if t else None
        try: D, L, g = oku("D"), oku("L"), oku("g"); hed = {k: oku(k) for k in BY.HEDEF}
        except ValueError as e: self.durum.setText("✖ Başlangıç ölçülerinde okunamayan sayı: %s" % e); return
        if not self.su_an.isChecked():
            D = D or self.ister.get("Dmax") or max(float(self.ana.A["Sod"]), float(self.ana.A["Rod"]))
            bas, notlar = self._sifir_baslangic(D, L, g, hed)
            if not bas: self.durum.setText("✖ Hiçbir oluk/kutup seçeneğinde başlangıç kurulamadı: " + "; ".join(notlar[:2])); return
            self.kip = "sifir"; self.serbest = []; self.adimS = dict(ADIM_SIFIR); self.evre = "bas"; self.tur_iyi = False
            self.bas_l.setText("<b>Denenen oluk/kutup seçenekleri:</b> " + ", ".join("%d/%d" % (p["Q"], p["P"]) for p, _ in bas) + ("<br>" + "<br>".join(notlar) if notlar else ""))
            self.yigin.setCurrentIndex(1); self.ileri.hide(); self.dur.show(); self.geri.setText("Kapat")
            self.pl.setText("⏳ Arama başladı…"); self._tur_p(bas); return
        if not any(c.isChecked() for c in self.cb.values()):
            for k in ("zs", "L"): self.cb[k].setChecked(True)
        self.serbest = [d for d in DEGISKEN if self.cb[d[0]].isChecked()]; self.adim = {d[0]: d[3] for d in self.serbest}
        Dh = D or self.ister.get("Dmax")
        if Dh:
            A, k, D0 = BY.olcekle(self.ana.A, Dh)
            if self.ister.get("Lmax") and float(A["L"]) > self.ister["Lmax"]:
                A["L"] = self.ister["Lmax"]; A["Lr"] = self.ister["Lmax"]
            self.merkez = A; ilk = [A]; self.kip = "olcek"
            self.olcek_yazi = "Şu anki tasarım %s mm dış çaptan %s mm'ye ölçeklendi (oran %s); arama buradan başladı." % (sy(D0, 1), sy(Dh, 1), sy(k, 3))
        self.yigin.setCurrentIndex(1); self.ileri.hide(); self.dur.show(); self.geri.setText("Kapat")
        self.pl.setText("⏳ Arama başladı…")
        self._tur(ilk)

    # ---------------- sıfırdan tasarım
    def _sifir_baslangic(self, D, L, g, hed):
        A0 = self.ana.A; bas = []; notlar = []; Lmax = self.ister.get("Lmax")
        for q, pp in BY.topolojiler(A0):
            B = dict(A0); B["Q"] = q; B["P"] = pp
            try: A1, ack, hat = BY.baslangic(B, D=D, L=L, g=g, hedef=hed)
            except Exception as e: hat = [str(e)]
            if hat: notlar.append("%d/%d: %s" % (q, pp, hat[0])); continue
            p = BY.parametreler(A1)
            if Lmax and p["L"] > Lmax:                                  # boy sınırı: daha kısa pakette aynı EMK için tur, boyla ters orantılı artar
                p["zs"] = max(2, int(round(p["zs"] * p["L"] / Lmax / 2)) * 2); p["L"] = Lmax
            A2, h = BY.kur(A0, p)
            if h: notlar.append("%d/%d: %s" % (q, pp, h)); continue
            bas.append((p, A2))
        return bas, notlar

    def _tur_p(self, liste):
        liste = liste[: max(0, self.N - self.sayac)]
        if not liste: self._bitir(); return
        self.bu_p = [p for p, _ in liste]; self._tur([A for _, A in liste])

    def _devir_duzelt(self, sonuclar):
        """devri anma devrinden ±%5'ten fazla sapan denemeler için tur düzeltmesi: devir yaklaşık turla ters orantılı -> zs' = zs n / n_anma"""
        L = []; nr = float(self.ana.A["nr"])
        for p, A, s in zip(self.bu_p, self.bu_tur, sonuclar):
            if s and "n" in s and abs(float(s["n"]) / nr - 1) > 0.05:
                p2 = dict(p); p2["zs"] = max(2, int(round(p["zs"] * float(s["n"]) / nr / 2)) * 2)
                if p2["zs"] != p["zs"]:
                    A2, h = BY.kur(self.ana.A, p2)
                    if not h: L.append((p2, A2))
        return L

    def _sifir_bitti(self, sonuclar):
        self.sayac += len(sonuclar)
        for p, A, s in zip(self.bu_p, self.bu_tur, sonuclar):
            pu, ceza, E = puan(self.h, A, s, self.ister); A = dict(A); A["_p"] = p; self.denenen.append((pu, ceza, A, s))
            if self.en is None or pu > self.en[0]: self.en = (pu, ceza, A, s); self.tur_iyi = True
        self._tablo()
        if self.sayac >= self.N: self._bitir(); return
        if self.evre != "duz":
            duz = self._devir_duzelt(sonuclar)
            if duz: self.evre = "duz"; self._tur_p(duz); return
        if self.evre != "bas" and not self.tur_iyi:
            self.adimS = {k: a / 2 for k, a in self.adimS.items()}
            if all(a < 0.02 for a in self.adimS.values()): self._bitir(); return
        merkez = self.en[2]["_p"]; Lmax = self.ister.get("Lmax"); kom = []
        for k, a in self.adimS.items():
            for yon in (-1, 1):
                p = dict(merkez); p[k] = p[k] * (1 + yon * a)
                if k == "L" and Lmax: p[k] = min(p[k], Lmax)
                if p == merkez: continue
                A, h = BY.kur(self.ana.A, p)
                if not h: kom.append((p, A))
        if not kom: self._bitir(); return
        self.evre = "kom"; self.tur_iyi = False; self._tur_p(kom)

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
        if self.kip == "sifir": self._sifir_bitti(sonuclar); return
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
        on = ["Oluk/kutup", "Paket boyu", "Tur (zs)", "Mıknatıs"] if self.kip == "sifir" else []
        bas = on + [d[1] for d in self.serbest] + ["Dış çap", "Devir", "Moment", "Verim %", "Batarya akımı (A)", "J", "Uygun mu"]
        rows = []
        for p, ceza, A, s in iyi:
            r = (["%d/%d" % (int(A["Q"]), int(A["P"])), sy(float(A["L"]), 1), str(int(A["zs"])), sy(float(A["lm"]), 2)] if self.kip == "sifir" else []) + [sy(float(A[d[0]])) for d in self.serbest] + [sy(max(float(A["Sod"]), float(A["Rod"])), 1)]
            if s and "n" in s: r += [sy(s["n"], 0), sy(s["T"], 3), sy(s["eff"], 1), sy(s["Idc"], 1), sy(s["J"], 1), "✔ uygun" if ceza <= 0 else "▲ kısıt aşılıyor"]
            else: r += ["—"] * 5 + ["✖ hesaplanamadı"]
            rows.append(r)
        self.tw = tablo(bas, rows, kalin=len(on) + len(self.serbest)); self.tw.selectRow(0); self.tyer.addWidget(self.tw)
        if self.en and self.en[3] and "n" in self.en[3]:
            s = self.en[3]; self.en_iyi.setText("En iyi şimdiye kadar: %s rpm, %s Nm, verim %%%s, bataryadan %s A  (%s)" % (sy(s["n"], 0), sy(s["T"], 3), sy(s["eff"], 1), sy(s["Idc"], 1), "✔ kısıtlar tutuyor" if self.en[1] <= 0 else "▲ kısıt aşılıyor"))

    def _bitir(self):
        self.dur.hide(); self.uygula.show()
        self.pl.setText("✔ Arama bitti: %d deneme. Listeden bir tasarım seçip uygula.%s" % (len(self.denenen), ("  " + self.olcek_yazi) if self.kip == "olcek" else ""))

    def durdur(self): self.toplu.iptal(); self._bitir()

    def _uygula(self):
        r = self.tw.currentRow()
        if r < 0 or r >= len(self.aday): return
        A = self.aday[r][2]
        anah = [d[0] for d in self.serbest] + ["Lr", "L"]
        if self.kip == "sifir": anah += ["Q", "P", "Sod", "Sid", "Rod", "Rid", "lm", "wt", "zs", "nstr", "dw", "par", "Hs2", "oluk_tipi", "omuz", "_on_halka"]
        if self.kip == "olcek": anah += list(BY.RADYAL)
        for key in anah:
            if key in A: self.ana.A[key] = A[key]
        self.ana.girdi(None, None); self.ana.tum_girdileri_yenile(); self.ana.bildir("Sihirbazın tasarımı uygulandı."); self.accept()

    def kapat(self): self.toplu.iptal(); self.toplu.kapat(); self.reject()

    def closeEvent(self, e): self.toplu.iptal(); self.toplu.kapat(); super().closeEvent(e)
