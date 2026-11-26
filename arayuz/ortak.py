# -*- coding: utf-8 -*-
"""ortak arayüz parçaları: kart, başlık, grafik kutusu (grafik + sayısal tablo + CSV), tablo doldurma"""
import csv, math
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QComboBox, QFrame, QLabel, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QFileDialog, QWidget, QSplitter)


class Kart(QFrame):
    def __init__(self, baslik=None, ad="kart"):
        super().__init__(); self.setObjectName(ad)
        self.v = QVBoxLayout(self); self.v.setContentsMargins(14, 12, 14, 12); self.v.setSpacing(8)
        if baslik:
            l = QLabel(baslik.upper()); l.setObjectName("kart_baslik"); self.v.addWidget(l)


def baslik_etiketi(m):
    l = QLabel(m); l.setObjectName("sayfa_baslik"); return l


def ipucu(m):
    l = QLabel(m); l.setObjectName("ipucu"); l.setWordWrap(True); return l


def anlamli(x, basamak=5):
    """sayısal tablolar ve CSV için: anlamlı 4-5 basamak, Türkçe ondalık virgül (23840,707662 -> 23841; 0,0123456 -> 0,012346)"""
    if isinstance(x, bool) or not isinstance(x, (int, float)): return x
    if isinstance(x, int): return str(x)
    if x != x: return "—"
    if x == 0: return "0"
    a = abs(x)
    if a >= 10 ** basamak: return ("%.0f" % x)
    if a < 1e-4: return ("%.3e" % x).replace(".", ",")
    s = "%.*g" % (basamak, x)
    if "e" in s: s = ("%.*f" % (max(0, basamak - 1 - int(math.floor(math.log10(a)))), x))
    if "." in s: s = s.rstrip("0").rstrip(".")
    return s.replace(".", ",")


class GenisCombo(QComboBox):
    """açılır liste: kapalıyken yazı sığsın diye kutu yazıya göre genişler; açılan liste en uzun yazı kadar geniş; tam yazı ipucu olarak görünür"""
    def __init__(self, *a, ipucu=""):
        super().__init__(*a); self.ek_ipucu = ipucu
        self.setSizeAdjustPolicy(QComboBox.AdjustToContents); self.setMinimumContentsLength(8)
        self.currentIndexChanged.connect(lambda _i: self._ipucu())

    def setToolTip(self, m): self.ek_ipucu = m; self._ipucu()

    def _ipucu(self):
        t = self.currentText(); super().setToolTip(t + ("\n\n" + self.ek_ipucu if self.ek_ipucu and self.ek_ipucu != t else ""))
        self.setMinimumWidth(min(self.fontMetrics().horizontalAdvance(t) + 44, 460))      # kapalıyken seçili yazı tam görünsün

    def showPopup(self):
        fm = self.fontMetrics(); w = max([fm.horizontalAdvance(self.itemText(i)) for i in range(self.count())] + [0]) + 48
        for i in range(self.count()): self.setItemData(i, self.itemText(i), Qt.ToolTipRole)
        self.view().setMinimumWidth(max(w, self.width())); super().showPopup()


def tablo(basliklar, satirlar, t=None, kalin=1, soluk_satir=None):
    tw = QTableWidget(len(satirlar), len(basliklar)); tw.setHorizontalHeaderLabels(basliklar)
    tw.verticalHeader().hide(); tw.setAlternatingRowColors(True); tw.setShowGrid(False); tw.setEditTriggers(QTableWidget.NoEditTriggers)
    tw.setSelectionBehavior(QTableWidget.SelectRows)
    for i, s in enumerate(satirlar):
        for j, x in enumerate(s):
            it = QTableWidgetItem("" if x is None else str(anlamli(x)))
            if j == kalin: f = it.font(); f.setBold(True); it.setFont(f); it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            if t and soluk_satir and soluk_satir(i): it.setForeground(QColor(t["soluk"]))
            tw.setItem(i, j, it)
    hh = tw.horizontalHeader()
    for j in range(len(basliklar)): hh.setSectionResizeMode(j, QHeaderView.ResizeToContents)
    hh.setSectionResizeMode(len(basliklar) - 1, QHeaderView.Stretch)
    return tw


def csv_kaydet(ebeveyn, basliklar, satirlar, ad="veri.csv", yol=None):
    if yol is None:
        yol, _ = QFileDialog.getSaveFileName(ebeveyn, "CSV kaydet", ad, "CSV (*.csv)")
        if not yol: return None
    with open(yol, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";"); w.writerow(basliklar)
        for s in satirlar: w.writerow([anlamli(x) if isinstance(x, float) else x for x in s])
    return yol


class GrafikKutusu(QWidget):
    """matplotlib grafiği + yanında açılır sayısal tablo + CSV. veri: (başlıklar, satırlar)"""
    def __init__(self, t, cizici, veri, ad="grafik"):
        super().__init__(); self.t = t; self.cizici = cizici; self.veri = veri; self.ad = ad
        from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
        from matplotlib.figure import Figure
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0)
        self.sp = QSplitter(Qt.Horizontal); v.addWidget(self.sp, 1)
        self.fig = Figure(figsize=(8, 4), dpi=100); self.cv = FigureCanvasQTAgg(self.fig); self.sp.addWidget(self.cv)
        b, s = veri(); self.tw = tablo(b, s, kalin=-1); self.tw.hide(); self.sp.addWidget(self.tw)
        alt = QHBoxLayout(); self.td = QPushButton("▦  Sayısal tabloyu göster"); self.td.setCheckable(True); self.td.toggled.connect(self._tablo); alt.addWidget(self.td)
        c = QPushButton("CSV kaydet"); c.clicked.connect(lambda: csv_kaydet(self, *self.veri(), ad=self.ad + ".csv")); alt.addWidget(c)
        alt.addWidget(ipucu(GrafikOkuyucu.IPUCU)); alt.addStretch(1); v.addLayout(alt)
        self.ok = GrafikOkuyucu(self.cv, t); self.ciz()

    def _tablo(self, acik):
        self.tw.setVisible(acik); self.td.setText(("▦  Sayısal tabloyu gizle" if acik else "▦  Sayısal tabloyu göster"))

    def ciz(self):
        t = self.t; f = self.fig; f.clear(); f.set_facecolor(t["panel"]); self.ok.sifirla(t)
        self.cizici(f, t); f.tight_layout(); self.cv.draw()


def _birim(yazi):
    import re
    m = re.findall(r"\(([^()]*)\)", yazi or ""); m = [x for x in m if x.strip() and x.strip() != "log" and len(x.strip()) <= 8 and " " not in x.strip()]
    return m[-1].strip() if m else ""


class GrafikOkuyucu:
    """Bütün grafikler için ortak okuma: fare gezerken dikey kılavuz çizgi + o x'teki her eğrinin değeri (birimiyle);
    tıklama değeri sabitler, aynı yere tekrar tıklama kaldırır. Çubuk grafikte çubuğun adı ve değeri.
    Eğri adı '_' ile başlıyorsa okunmaz. Birim: eğri adındaki parantez, yoksa ekseninki; ax.birim ile verilebilir."""
    IPUCU = "Fareyi grafiğin üstünde gezdir: değerler görünür. Tıkla: sabitle; aynı yere tekrar tıkla: kaldır."

    def __init__(self, cv, t):
        self.cv = cv; self.t = t; self.gecici = []; self.sabit = []
        cv.mpl_connect("motion_notify_event", self._gez); cv.mpl_connect("button_press_event", self._tik)
        cv.mpl_connect("figure_leave_event", lambda e: self._temizle(True))

    def sifirla(self, t=None):
        if t: self.t = t
        self.gecici = []; self.sabit = []

    def _grup(self, ax):
        b = ax.get_position().bounds
        return [a for a in self.cv.figure.axes if all(abs(x - y) < 1e-6 for x, y in zip(a.get_position().bounds, b))]

    def _oku(self, ax, x, y, ex, ey):
        """(metin satırları, kılavuz x ya da None)"""
        import numpy as np
        gr = self._grup(ax); sat = []
        for a in gr:
            for l in a.get_lines():
                ad = l.get_label() or ""
                if ad.startswith("_") or not l.get_visible(): continue
                xd = np.asarray(l.get_xdata(), float); yd = np.asarray(l.get_ydata(), float)
                if len(xd) < 2 or not (xd.min() <= x <= xd.max()): continue
                if np.all(np.diff(xd) >= 0): yv = float(np.interp(x, xd, yd))
                elif np.all(np.diff(xd) <= 0): yv = float(np.interp(x, xd[::-1], yd[::-1]))
                else: yv = float(yd[int(np.argmin(abs(xd - x)))])
                br = _birim(ad) or getattr(a, "birim", "") or _birim(a.get_ylabel())
                adk = ad.split(" (")[0]
                sat.append("%s: %s %s" % (adk, anlamli(yv, 4), br))
        if sat:
            xa = next((a for a in gr if a.get_xlabel()), ax)
            xb = getattr(xa, "xbirim", "") or _birim(xa.get_xlabel())
            return ["%s = %s %s" % (xa.get_xlabel().split(" (")[0] or "x", anlamli(x, 5), xb)] + sat, x
        for a in gr:                                  # çubuk grafik
            for i, p in enumerate(a.patches):
                ok, _ = p.contains(type("E", (), dict(x=ex, y=ey))())
                if ok:
                    yt = [tk.get_text() for tk in a.get_yticklabels()]; yc = p.get_y() + p.get_height() / 2
                    ad = yt[int(round(yc))] if a.get_yticks() is not None and 0 <= round(yc) < len(yt) else "çubuk %d" % (i + 1)
                    return ["%s: %s %s" % (ad, anlamli(p.get_width(), 4), _birim(a.get_xlabel()) or a.get_xlabel())], None
        return None, None

    def _ciz(self, ax, sat, x, sabit):
        t = self.t; ar = []
        if x is not None:
            for a in self._grup(ax)[:1]:
                ar.append(a.axvline(x, color=t["yazi"], lw=1.0 if sabit else 0.8, ls="-" if sabit else (0, (3, 3)), alpha=0.8, label="_kilavuz"))
        ar.append(ax.annotate(("● sabit (kaldırmak için tekrar tıkla)\n" if sabit else "") + "\n".join(sat), (0.01, 0.99), xycoords="axes fraction", va="top", ha="left", fontsize=8, color=t["yazi"],
                              bbox=dict(boxstyle="round,pad=0.35", fc=t["panel2"], ec=t["kenar"], alpha=0.95), zorder=50))
        return ar

    def _temizle(self, ciz=False):
        for a in self.gecici:
            try: a.remove()
            except Exception: pass
        self.gecici = []
        if ciz: self.cv.draw_idle()

    def _gez(self, e):
        self._temizle()
        if e.inaxes is not None and e.xdata is not None:
            sat, x = self._oku(e.inaxes, e.xdata, e.ydata, e.x, e.y)
            if sat and not any(abs((px if px is not None else 1e99) - e.xdata) < 1e-12 for _, px, _ in self.sabit):
                self.gecici = self._ciz(e.inaxes, sat, x, False)
                if self.sabit:                           # sabit kutuyla çakışmasın: geçiciyi sağ üste al
                    k = self.gecici[-1]; k.set_position((0.99, 0.99)); k.set_ha("right")
        self.cv.draw_idle()

    def _tik(self, e):
        if e.inaxes is None or e.xdata is None or e.button != 1: return
        x0, x1 = e.inaxes.get_xlim(); tol = abs(x1 - x0) * 0.02
        for i, (ax, px, ar) in enumerate(self.sabit):
            if ax is e.inaxes and (px is None or abs(px - e.xdata) < tol):
                for a in ar:
                    try: a.remove()
                    except Exception: pass
                del self.sabit[i]; self._temizle(True); return
        sat, x = self._oku(e.inaxes, e.xdata, e.ydata, e.x, e.y)
        if not sat: return
        for ax, px, ar in [s for s in self.sabit if s[0] is e.inaxes]:   # bir eksende bir sabit kutu
            for a in ar:
                try: a.remove()
                except Exception: pass
            self.sabit.remove((ax, px, ar))
        self._temizle(); self.sabit.append((e.inaxes, x, self._ciz(e.inaxes, sat, x, True))); self.cv.draw_idle()


def eksen_suz(ax, t, bas, xl, yl):
    ax.set_facecolor(t["panel"]); ax.set_title(bas, color=t["yazi"], fontsize=10, loc="left", fontweight="bold")
    ax.set_xlabel(xl, color=t["soluk"]); ax.set_ylabel(yl, color=t["soluk"]); ax.tick_params(colors=t["soluk"], labelsize=8)
    for s in ax.spines.values(): s.set_color(t["kenar"])
    ax.grid(True, color=t["izgara"], lw=0.6)


def lejant(ax, t, **kw):
    lg = ax.legend(fontsize=8, frameon=False, **kw)
    for x in lg.get_texts(): x.set_color(t["yazi"])
