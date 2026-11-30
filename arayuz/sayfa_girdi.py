# -*- coding: utf-8 -*-
"""Girdi sayfaları: Ad | Değer | Birim | Sembol | (Hesaba kat). Sağda şekil + seçili kutunun açıklaması + bu ölçülerden hesaplanan bilgiler.
Değer denetimi: hatalı değer kabul edilmez, satırın altına "✖ ..." yazılır (yalnız renk değil)."""
import math
from PySide6.QtCore import Qt, QEvent
from PySide6.QtWidgets import (QWidget, QLabel, QPushButton, QHBoxLayout, QVBoxLayout, QGridLayout, QLineEdit, QComboBox, QCheckBox,
                               QSplitter, QScrollArea, QFrame)
import alanlar as AL, kapsam, geo
from sekil import OlukSekli, KesitSekli, SargiSekli, sayi
from ortak import Kart, baslik_etiketi, GenisCombo

OLCULER = {"stator": ("Sod", "Sid"), "rotor": ("Rod", "Rid", "hring"), "pole": ("lm", "emb", "g"), "shaft": ("dmil",), "machine": (), "circuit": (), "setup": ()}


class GirdiSayfasi(QWidget):
    def __init__(self, ana, dugum):
        super().__init__(); self.ana = ana; self.dugum = dugum; self.kutular = {}; self.satirlar = {}
        bilgi = next(d for d in AL.V["DUGUMLER"] if d[0] == dugum)
        v = QVBoxLayout(self); v.setContentsMargins(22, 16, 22, 12); v.setSpacing(10)
        v.addWidget(baslik_etiketi(bilgi[1]))
        ac = QLabel(bilgi[3] + "  Değeri yazıp Enter'a bas (ya da başka kutuya geç); hesap kendiliğinden yenilenir. Program girdiğin hiçbir değeri değiştirmez.")
        ac.setObjectName("ipucu"); ac.setWordWrap(True); v.addWidget(ac)
        sp = QSplitter(Qt.Horizontal); sp.setChildrenCollapsible(False); v.addWidget(sp, 1)
        # --- sol: girdiler (kaydırılabilir)
        kay = QScrollArea(); kay.setWidgetResizable(True); sol = QWidget(); sv = QVBoxLayout(sol); sv.setContentsMargins(0, 0, 8, 0)
        kart = Kart("Girdiler"); g = QGridLayout(); g.setHorizontalSpacing(10); g.setVerticalSpacing(4)
        for j, b in enumerate(("Ad", "Değer", "Birim", "Sembol")):
            l = QLabel(b); l.setObjectName("ipucu"); g.addWidget(l, 0, j)
        sat = 1; ek_bas = False
        for a in AL.alanlar(dugum):
            if a["ek"] and not ek_bas:
                l = QLabel("EK GİRDİLER: kullanmak için 'Hesaba kat' işaretini aç."); l.setObjectName("ipucu"); g.addWidget(l, sat, 0, 1, 5); sat += 1; ek_bas = True
            ad = QLabel(a["ad"]); ad.setToolTip(a["tip"]); ad.setWordWrap(True)
            if a["k"] in kapsam.KULLANILMAYAN:
                ad.setText(a["ad"] + "  ⓘ"); ad.setToolTip(a["tip"] + "\n\nⓘ Yeni hesapta kullanılmıyor: " + kapsam.KULLANILMAYAN[a["k"]])
            w = self._kutu(a); g.addWidget(ad, sat, 0); g.addWidget(w, sat, 1)
            b = QLabel(a["b"]); g.addWidget(b, sat, 2); s = QLabel(a["sembol"]); s.setStyleSheet("font-style: italic;"); g.addWidget(s, sat, 3)
            cb = None
            if a["ek"]:
                cb = QCheckBox("Hesaba kat"); cb.setChecked(bool(ana.A.get("_on_" + a["k"]))); cb.toggled.connect(lambda d, k=a["k"]: self.ana.girdi("_on_" + k, d))
                g.addWidget(cb, sat, 4)
            hata = QLabel(); hata.setObjectName("hata_yazi"); hata.hide(); g.addWidget(hata, sat + 1, 0, 1, 5)
            self.kutular[a["k"]] = (w, a, hata); self.satirlar[a["k"]] = [ad, w, b, s] + ([cb] if cb else [])
            sat += 2
        g.setColumnStretch(0, 1); kart.v.addLayout(g); sv.addWidget(kart)
        alt = QHBoxLayout(); vd = QPushButton("Bu sayfayı varsayılana döndür"); vd.clicked.connect(self.varsayilan); alt.addWidget(vd); alt.addStretch(1)
        il = QPushButton("Sonuç tabloları  →"); il.setObjectName("birincil"); il.clicked.connect(lambda: ana.git("sonuc")); alt.addWidget(il)
        sv.addLayout(alt); sv.addStretch(1); kay.setWidget(sol); sp.addWidget(kay)
        # --- sağ: şekil, açıklama, hesaplanan
        sag = QWidget(); rv = QVBoxLayout(sag); rv.setContentsMargins(8, 0, 0, 0); rv.setSpacing(10)
        sk = Kart("Şekil"); sk.v.setContentsMargins(6, 10, 6, 6); ust = QHBoxLayout()
        self.sekil_hata = QLabel(); self.sekil_hata.setObjectName("hata_yazi"); self.sekil_hata.setWordWrap(True); self.sekil_hata.hide(); sk.v.addWidget(self.sekil_hata)
        self.kesit = None
        if dugum in ("slot", "endins"):
            self.sekil = OlukSekli(ana.t); ust.addWidget(self.sekil, 3)
            self.kesit = KesitSekli(ana.t); self.kesit.setFixedSize(150, 150)
            kv = QVBoxLayout(); kv.addWidget(self.kesit); l = QLabel("Bütün kesit"); l.setObjectName("ipucu"); l.setAlignment(Qt.AlignCenter); kv.addWidget(l); kv.addStretch(1); ust.addLayout(kv)
        elif dugum == "winding": self.sekil = SargiSekli(ana.t); ust.addWidget(self.sekil)
        else: self.sekil = KesitSekli(ana.t, olculer=OLCULER.get(dugum, ())); ust.addWidget(self.sekil)
        sk.v.addLayout(ust, 1); rv.addWidget(sk, 1)
        self.aciklama = Kart("Seçili kutu", "bilgi_kart"); self.ack = QLabel("Bir kutuya tıkla: açıklaması burada, yeri şekilde görünür."); self.ack.setWordWrap(True)
        self.aciklama.v.addWidget(self.ack); rv.addWidget(self.aciklama)
        self.hk = Kart("Bu ölçülerden hesaplanan (bilgi)", "bilgi_kart"); self.hes = QLabel(); self.hes.setWordWrap(True)
        self.hes.setTextInteractionFlags(Qt.TextSelectableByMouse); self.hk.v.addWidget(self.hes); rv.addWidget(self.hk)
        sp.addWidget(sag); sp.setSizes([560, 640]); self.secili = None
        self.yenile()

    # ---------------- kutular
    def _kutu(self, a):
        A = self.ana.A; d = A.get(a["k"], a["v"])
        if a["sec"] is not None:
            w = GenisCombo(); L = AL.secenekler(a)
            if a["k"] == "yuk" and d not in L: L = L + [d]
            import malzeme as ML
            e = ML.esdeger(d) if str(d) not in L else None
            if not e and str(d) not in L:
                k = ML.eski_addan(d)                  # eski adlandırma (ör. "Çelik 1010 (düşük karbon)") kütüphanedeki karşılığına çevrilir
                if k and k in L: e = (k, "")
            if e: w.addItem("%s  → eşdeğer %s" % (d, e[0]), d)
            elif str(d) not in L: w.addItem("✖ %s (kütüphanede yok)" % d, d)
            for x in L: w.addItem(x, x)
            i = w.findData(d); w.setCurrentIndex(max(i, 0)); w.setMinimumWidth(180); w._ipucu()
            w.activated.connect(lambda _i, k=a["k"], ww=w: self._degisti(k, ww.currentData()))
        else:
            w = QLineEdit(sayi(float(d), 6) if isinstance(d, (int, float)) and not isinstance(d, bool) else str(d))
            w.setAlignment(Qt.AlignRight); w.setMaximumWidth(120)
            w.editingFinished.connect(lambda k=a["k"], ww=w: self._degisti(k, ww.text()))
            w.returnPressed.connect(lambda k=a["k"], ww=w: self._degisti(k, ww.text(), hemen=True))
        w.setProperty("anahtar", a["k"]); w.installEventFilter(self); w.setToolTip(a["tip"])
        return w

    def eventFilter(self, o, e):
        if e.type() == QEvent.FocusIn and o.property("anahtar"): self.sec(o.property("anahtar"))
        return False

    def _degisti(self, k, deger, hemen=False):
        w, a, hata = self.kutular[k]
        h = AL.denetle(a, deger)
        if h:
            hata.setText("✖ %s  (değer kabul edilmedi, eski değer duruyor)" % h); hata.show(); w.setProperty("hatali", True)
        else:
            hata.hide(); w.setProperty("hatali", False)
            if a["sec"] is None and not isinstance(a["v"], str):
                x = AL.sayi_oku(deger); x = int(round(x)) if a.get("tamsayi") else x
                if self.ana.A.get(k) != x: self.ana.girdi(k, x, hemen=hemen)
            elif self.ana.A.get(k) != deger: self.ana.girdi(k, deger, hemen=hemen)
        w.style().unpolish(w); w.style().polish(w)

    def sec(self, k):
        if k not in self.kutular: return
        w, a, _ = self.kutular[k]; self.secili = k
        for ww, _, _ in self.kutular.values(): ww.setProperty("secili", ww is w); ww.style().unpolish(ww); ww.style().polish(ww)
        ek = ("<br><i>ⓘ Yeni hesapta kullanılmıyor: %s</i>" % kapsam.KULLANILMAYAN[k]) if k in kapsam.KULLANILMAYAN else ""
        self.ack.setText("<b>%s</b>%s<br>%s%s" % (a["ad"], ("  (%s)" % a["sembol"]) if a["sembol"] else "", a["tip"], ek))
        self._sekil()

    def varsayilan(self):
        for a in AL.alanlar(self.dugum):
            self.ana.A[a["k"]] = a["v"]
            if a["ek"]: self.ana.A["_on_" + a["k"]] = False
        self.ana.girdi(None, None); self.ana.sayfayi_yenile(self.dugum)

    # ---------------- şekil + bilgi
    def _sekil(self):
        A, G = self.ana.A, self.ana.G
        if G is None or G.get("hatalar"): return          # (çizilmedi) ölçüler tutarsızken şekil çizilmez (anlamsız şekil çıkmasın); son geçerli şekil kalır, hata yazısı altta görünür
        self._cizildi = True
        if isinstance(self.sekil, OlukSekli): self.sekil.ayarla(A, G, self.secili)
        elif isinstance(self.sekil, SargiSekli): self.sekil.ayarla(A, G, self.ana.W or {})
        else: self.sekil.ayarla(A, G, self.secili)
        if self.kesit: self.kesit.ayarla(A, G)

    def yenile(self):
        A, G, W = self.ana.A, self.ana.G, self.ana.W
        for k, parca in self.satirlar.items():
            gor = AL.gorunur(self.kutular[k][1], A)
            for p in parca: p.setVisible(gor)
        if "Top" in self.satirlar:                     # ısıl model açıkken çalışma sıcaklığı yalnız mıknatıs için (direnç hesaplanan sıcaklıkta: motor.analiz geri besleme)
            acik = bool(A.get("_on_sicak")) and str(A.get("sicak", "")).startswith("Hesap")
            self.satirlar["Top"][0].setText(AL.ANAHTAR["Top"]["ad"] + ("\n● ısıl model açıkken direnç hesaplanan sıcaklıkta alınır (bu değer mıknatıs için)" if acik else ""))
        if G is None or G.get("hatalar"):
            self.sekil_hata.setText("✖ Ölçüler tutarsız: " + "; ".join(G["hatalar"] if G else ["geometri kurulamadı"])
                                    + ("  (şekil son geçerli ölçülerle duruyor)" if getattr(self, "_cizildi", False) else "  (bu ölçülerle şekil çizilemiyor)")); self.sekil_hata.show()
            self.hes.setText("<b>✖ Ölçüler tutarsız:</b><br>" + "<br>".join(G["hatalar"] if G else ["geometri kurulamadı"])); return
        self.sekil_hata.hide(); self._sekil()
        d = self.dugum; S = []
        if d in ("slot", "endins"):
            S = [("Oluk üst / dip genişliği b₁ / b₂", "%s / %s mm" % (sayi(G["Bs1"]), sayi(G["Bs2"]))), ("Diş genişliği üstte / altta", "%s / %s mm" % (sayi(G["wt1"]), sayi(G["wt2"]))),
                 ("Diş boyu h₀ + h₁ + h₂", "%s mm" % sayi(G["hdis"])), ("Stator boyunduruk kalınlığı", "%s mm" % sayi(G["hy"])), ("Oluk adımı (hava aralığında)", "%s mm" % sayi(G["ts"]))]
            try:
                import ek_hesap; a, _ = ek_hesap.oluk_alani(A, G); S.append(("Oluk alanı (brüt)", "%s mm²" % sayi(a, 1)))
                acu = int(A["zs"]) * int(A["nstr"]) * math.pi * float(A["dw"]) ** 2 / 4; S.append(("Doluluk (çıplak bakır / brüt alan)", "%%%s" % sayi(100 * acu / a, 1)))
            except Exception: pass
        elif d == "winding" and W:
            S = [("Sargı dizilimi", W.get("dizilim") or "kurulamıyor"), ("Diş başına tur / faz başına seri tur", "%s / %s" % (W.get("Nc"), sayi(W.get("Nph", 0), 0))),
                 ("k_d / k_p / k_w", "%s / %s / %s" % (sayi(W.get("kd", 0), 3), sayi(W.get("kp", 0), 3), sayi(W.get("kw", 0), 3))),
                 ("Yarım tur boyu", "%s mm" % sayi(W.get("lh", 0), 1)), ("Tel kesiti (demet)", "%s mm²" % sayi(W.get("aw", 0), 3)),
                 ("Faz direnci 20 C / çalışmada", "%s / %s mΩ" % (sayi(W.get("R20", 0) * 1000, 2), sayi(W.get("R1", 0) * 1000, 2)))]
        elif d in ("stator", "machine", "circuit", "setup"):
            S = [("Motor", "%s, %dN%dP" % ("dış rotorlu" if G["out"] else "iç rotorlu", G["Q"], G["P"])), ("Hava aralığı yarıçapı (stator)", "%s mm" % sayi(G["rs"])),
                 ("Stator boyunduruk kalınlığı", "%s mm" % sayi(G["hy"])), ("Oluk adımı / kutup adımı", "%s / %s mm" % (sayi(G["ts"]), sayi(G["tp"]))),
                 ("Elektriksel frekans (anma devrinde)", "%s Hz" % sayi(float(A["nr"]) * G["P"] / 120, 1))]
        elif d in ("rotor", "pole", "shaft"):
            S = [("Hava aralığı", "%s mm" % sayi(G["g"])), ("Mıknatıs kalınlığı", "%s mm" % sayi(G["lm"])), ("Rotor kabı kalınlığı", "%s mm" % sayi(G["hry"])),
                 ("Kutup adımı (mıknatıs yüzünde)", "%s mm" % sayi(G["tp"])), ("Mıknatıs yayı", "%s mm" % sayi(G["tp"] * float(A["emb"])))]
        self.hes.setText("<table cellspacing=3>" + "".join("<tr><td>%s</td><td>&nbsp;&nbsp;<b>%s</b></td></tr>" % x for x in S) + "</table>")
