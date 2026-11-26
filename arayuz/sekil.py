# -*- coding: utf-8 -*-
"""Girdi sayfalarının sağındaki şekiller (QPainter). Ölçüler yeni/geo.py'nin geometri(A) sonucundan çizilir.
Renk körü kuralı: seçili ölçü yalnız renkle değil; kalın çizgi + ok başları + çerçeveli kalın yazı ("h₂ = 4,3 mm") ile gösterilir.
Mıknatıslarda N / S harfi, bobinlerde ⊙ / ⊗ simgesi vardır."""
import math
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QPainter, QPainterPath, QPen, QBrush, QColor, QFont, QPolygonF, QFontMetricsF
from PySide6.QtWidgets import QWidget


def sayi(x, b=2):
    s = ("%." + str(b) + "f") % x
    s = s.rstrip("0").rstrip(".") if "." in s else s
    return s.replace(".", ",")


class _Olcu:
    """bir ölçü çizgisi: a, b (mm, şekil koordinatı), yazı, anahtar"""
    def __init__(self, k, a, b, yazi, uzanti=None):
        self.k, self.a, self.b, self.yazi, self.uzanti = k, a, b, yazi, uzanti or []


class OlukSekli(QWidget):
    """Bir oluk adımının gerçek geometrisi: ortada oluk, iki yanda diş, üstte boyunduruk, altta hava aralığı ve mıknatıs.
    Hava aralığı hep altta, oluk yukarı doğru (iç ve dış rotor aynı yönde gösterilir)."""

    def __init__(self, tema, parent=None):
        super().__init__(parent)
        self.t = tema; self.A = None; self.G = None; self.secili = None
        self.setMinimumSize(420, 420)

    def ayarla(self, A, G, secili=None):
        self.A, self.G, self.secili = A, G, secili; self.update()

    # --- geometri yardımcıları (mm) ---
    def _nok(self, x, r, phi=0.0):
        """oluk eksenine göre yanal uzaklık x (kiriş), yarıçap r; phi kadar döndürülmüş oluk için. dönüş: ekran-öncesi (X, D)
        D: hava aralığından statora doğru derinlik (yukarı +)"""
        G = self.G; rs = G["rs"]; sg = G["sg"]
        a = math.asin(max(-1.0, min(1.0, x / r))) + phi
        X = r * math.sin(a); Y = r * math.cos(a) - rs
        return X, sg * Y

    def _oluk_yolu(self, phi):
        G, A = self.G, self.A; rs, r1, r2, sg = G["rs"], G["r1"], G["r2"], G["sg"]
        b0, h0 = float(A["Bs0"]), float(A["Hs0"]); B1, B2 = G["Bs1"], G["Bs2"]
        duz = str(A.get("omuz", "Düz")).startswith("D")
        sag = [(b0 / 2, rs - sg * 0.6), (b0 / 2, rs + sg * h0)]
        if duz: sag.append((B1 / 2, rs + sg * h0))
        sag += [(B1 / 2, r1), (B2 / 2, r2)]
        nk = [self._nok(x, r, phi) for x, r in sag]
        alt = []
        if G["tip"] == 2:                                   # yuvarlak dip
            for i in range(1, 12):
                u = math.pi * i / 12; x = B2 / 2 * math.cos(u); r = r2 + sg * B2 / 2 * math.sin(u)
                alt.append(self._nok(x, r, phi))
        sol = [self._nok(-x, r, phi) for x, r in reversed(sag)]
        p = QPainterPath(); tum = nk + alt + sol
        p.moveTo(*tum[0])
        for q in tum[1:]: p.lineTo(*q)
        p.closeSubpath(); return p

    def _halka(self, r_ic, r_dis, a0, a1, n=60):
        """yarıçaplar arası, açı aralığı (oluk eksenine göre) halka dilimi"""
        p = QPainterPath(); pts = []
        for i in range(n + 1): a = a0 + (a1 - a0) * i / n; pts.append(self._polar(r_dis, a))
        for i in range(n + 1): a = a1 - (a1 - a0) * i / n; pts.append(self._polar(r_ic, a))
        p.moveTo(*pts[0])
        for q in pts[1:]: p.lineTo(*q)
        p.closeSubpath(); return p

    def _polar(self, r, a):
        rs, sg = self.G["rs"], self.G["sg"]
        return r * math.sin(a), sg * (r * math.cos(a) - rs)

    def _olculer(self):
        """ölçü çizgileri. Dikey ölçüler (h₀, h₁, h₂) şeklin sağında zincir ölçü, uzantı çizgileriyle."""
        G, A = self.G, self.A; rs, r1, r2, sg = G["rs"], G["r1"], G["r2"], G["sg"]
        b0, h0, h1, h2 = float(A["Bs0"]), float(A["Hs0"]), float(A["Hs1"]), float(A["Hs2"])
        B1, B2 = G["Bs1"], G["Bs2"]; ts = 2 * math.pi / G["Q"]; xr = self._xr
        duz = str(A.get("omuz", "Düz")).startswith("D")
        D0 = self._nok(b0 / 2, rs + sg * h0); D1 = self._nok(B1 / 2, r1); D2 = self._nok(B2 / 2, r2); Da = self._nok(b0 / 2, rs)
        L = []
        L.append(_Olcu("Hs0", (xr, Da[1]), (xr, D0[1]), "h₀ = %s mm" % sayi(h0), [Da, D0]))
        L.append(_Olcu("Hs1", (xr, D0[1]), (xr, D1[1]), "h₁ = %s mm" % sayi(h1), [D0, D1]))
        L.append(_Olcu("Hs2", (xr, D1[1]), (xr, D2[1]), "h₂ = %s mm" % sayi(h2), [D1, D2]))
        L.append(_Olcu("Bs0", self._nok(-b0 / 2, rs - sg * 0.45 * G["g"]), self._nok(b0 / 2, rs - sg * 0.45 * G["g"]), "b₀ = %s mm" % sayi(b0)))
        L.append(_Olcu("Bs1", self._nok(-B1 / 2, r1 + sg * 0.15), self._nok(B1 / 2, r1 + sg * 0.15), "b₁ = %s mm" % sayi(B1)))
        L.append(_Olcu("Bs2", self._nok(-B2 / 2, r2 - sg * 0.6), self._nok(B2 / 2, r2 - sg * 0.6), "b₂ = %s mm" % sayi(B2)))
        rm = r1 + 0.7 * (r2 - r1); bm = B1 + 0.7 * (B2 - B1); wt = G["wt1"] + 0.7 * (G["wt2"] - G["wt1"])
        # diş genişliği: sağdaki dişin ekseni (ts/2 açısında) boyunca dik ölçü
        th = ts / 2; cX, cD = self._polar(rm, th); dx, dD = math.cos(th), -sg * math.sin(th)
        L.append(_Olcu("wt", (cX - wt / 2 * dx, cD - wt / 2 * dD), (cX + wt / 2 * dx, cD + wt / 2 * dD), "b_d = %s mm" % sayi(wt)))
        return L

    # --- çizim ---
    def paintEvent(self, e):
        if not self.G: return
        t = self.t; G, A = self.G, self.A
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(t["sekil_zemin"]))
        rs, ry, sg = G["rs"], G["ry"], G["sg"]; ts = 2 * math.pi / G["Q"]
        g, lm = G["g"], G["lm"]; ra = rs - sg * g
        hdis = G["hdis"]; ust = min(abs(ry - rs), hdis + max(G["hy"], 1.0) * 0.8)
        gen = 1.9 * ts * rs                                  # demirin görünen genişliği (mm)
        alt = g + lm + min(G["hry"], 2.0)
        self._xr = 0.56 * gen                                # dikey ölçülerin yeri (şeklin sağı)
        kutu = QRectF(-gen / 2, -alt, gen * 1.0 + 0.36 * gen * 1.9, alt + ust)   # sağda ölçü yazıları için boşluk
        ox, oy, w, h = 14, 30, self.width() - 28, self.height() - 64
        k = min(w / kutu.width(), h / kutu.height())
        cx = ox + (-kutu.left()) * k + (w - kutu.width() * k) / 2; cy = oy + h / 2 + (kutu.top() + kutu.height() / 2) * k

        def E(X, D): return QPointF(cx + X * k, cy - D * k)
        def yol(pp):
            q = QPainterPath()
            for i in range(pp.elementCount()):
                el = pp.elementAt(i); pt = E(el.x, el.y)
                (q.moveTo if el.isMoveTo() else q.lineTo)(pt)
            q.closeSubpath(); return q

        p.save(); sol_x = E(-gen / 2, 0).x(); sag_x = E(gen / 2, 0).x(); p.setClipRect(QRectF(sol_x, oy - 10, sag_x - sol_x, h + 10))
        a0, a1 = -1.2 * ts, 1.2 * ts
        demir = self._halka(rs, ry, a0, a1) if sg > 0 else self._halka(ry, rs, a0, a1)
        for ph in (-ts, 0.0, ts): demir = demir.subtracted(self._oluk_yolu(ph))
        p.setPen(QPen(QColor(t["demir_kenar"]), 1.2)); p.setBrush(QColor(t["demir"]))
        p.drawPath(yol(demir))
        # bobin kenarları (her olukta iki bobin kenarı: ⊙ ve ⊗)
        rm_ = (G["r1"] + G["r2"]) / 2
        for ph in (-ts, 0.0, ts):
            ic = self._oluk_ici(ph)
            p.setPen(Qt.NoPen); p.setBrush(QBrush(QColor(t["bakir"]), Qt.Dense4Pattern)); p.drawPath(yol(ic))
            if ph: continue
            p.setPen(QPen(QColor(t["yazi"]))); f = QFont(); f.setPointSizeF(13); p.setFont(f)
            for sx, sm in ((-1, "⊙"), (1, "⊗")):
                X, D = self._nok(sx * (G["Bs1"] + G["Bs2"]) / 8, rm_, ph); q = E(X, D)
                p.drawText(QRectF(q.x() - 12, q.y() - 12, 24, 24), Qt.AlignCenter, sm)
        # mıknatıs bandı ve rotor
        rm_ic, rm_dis = (ra - lm, ra) if sg > 0 else (ra, ra + lm)
        p.setPen(QPen(QColor(t["demir_kenar"]), 1)); p.setBrush(QColor(t["miknatis"]))
        p.drawPath(yol(self._halka(rm_ic, rm_dis, a0 * 1.2, a1 * 1.2)))
        ry_ic, ry_dis = (rm_ic - G["hry"], rm_ic) if sg > 0 else (rm_dis, rm_dis + G["hry"])
        p.setBrush(QColor(t["demir"])); p.drawPath(yol(self._halka(ry_ic, ry_dis, a0 * 1.2, a1 * 1.2)))
        f = QFont(); f.setBold(True); f.setPointSizeF(11); p.setFont(f); p.setPen(QColor("#ffffff"))
        tp = 2 * math.pi / G["P"]
        for i, harf in ((-0.5, "S"), (0.5, "N")):
            X, D = self._polar((rm_ic + rm_dis) / 2, i * tp); q = E(X, D)
            p.drawText(QRectF(q.x() - 10, q.y() - 10, 20, 20), Qt.AlignCenter, harf)
        p.restore()

        # bölge adları
        fk = QFont(); fk.setPointSizeF(8.5); p.setFont(fk); p.setPen(QColor(t["soluk"]))
        X, D = self._polar((rs + ry) / 2 + 0 if False else rs + sg * (hdis + 0.5 * min(G["hy"], 3)), 0.5 * ts)
        q = E(0, hdis + 0.55 * min(G["hy"], ust - hdis)); p.drawText(QRectF(q.x() - 80, q.y() - 9, 160, 18), Qt.AlignCenter, "stator boyunduruğu")
        q = E(-gen / 2, -g / 2); p.drawText(QRectF(q.x() + 4, q.y() - 9, 140, 18), Qt.AlignLeft | Qt.AlignVCenter, "hava aralığı")

        # ölçüler: önce seçili olmayanlar (ince, kesikli, yalnız sembol), sonra seçili (kalın, oklu, kutulu yazı)
        ol = [o for o in self._olculer() if self._gorunur(o.k)]
        for o in ol:
            if o.k != self.secili: self._olcu_ciz(p, E, o, False)
        for o in ol:
            if o.k == self.secili: self._olcu_ciz(p, E, o, True)
        p.setPen(QColor(t["soluk"])); p.setFont(fk)
        p.drawText(QRectF(10, self.height() - 30, self.width() - 20, 28), Qt.AlignLeft | Qt.TextWordWrap,
                   "Ölçek gerçek. Seçili ölçü: kalın çizgi, oklar ve çerçeveli yazı.  ⊙ / ⊗: bobin kenarındaki akım yönü.  N / S: mıknatıs kutbu.")
        p.end()

    def _oluk_ici(self, phi):
        """bakırın oturduğu kısım (h₂ bölgesi)"""
        G = self.G; r1, r2 = G["r1"], G["r2"]; B1, B2 = G["Bs1"], G["Bs2"]; s = 0.25
        nk = [self._nok(x, r, phi) for x, r in ((B1 / 2 - s, r1), (B2 / 2 - s, r2), (-B2 / 2 + s, r2), (-B1 / 2 + s, r1))]
        p = QPainterPath(); p.moveTo(*nk[0])
        for q in nk[1:]: p.lineTo(*q)
        p.closeSubpath(); return p

    def _gorunur(self, k):
        tip = self.G["tip"]
        return not ((k == "wt" and tip not in (1, 2)) or (k == "Bs2" and tip != 4 and False))

    def _olcu_ciz(self, p, E, o, secili):
        t = self.t
        a, b = E(*o.a), E(*o.b)
        renk = QColor(t["olcu_secili"] if secili else t["olcu"])
        if o.uzanti:
            p.setPen(QPen(renk, 1.4 if secili else 0.7, Qt.DotLine))
            for u in o.uzanti:
                q = E(*u); p.drawLine(q, QPointF(a.x() + 6, q.y()))
        pen = QPen(renk, 3.0 if secili else 1.0); pen.setStyle(Qt.SolidLine if secili else Qt.DashLine)
        p.setPen(pen); p.drawLine(a, b)
        # ok başları (iki uçta)
        boy = 9 if secili else 5
        for u, v in ((a, b), (b, a)):
            dx, dy = u.x() - v.x(), u.y() - v.y(); L = math.hypot(dx, dy) or 1; dx, dy = dx / L, dy / L
            ok = QPolygonF([u, QPointF(u.x() - boy * dx + boy * 0.45 * dy, u.y() - boy * dy - boy * 0.45 * dx),
                            QPointF(u.x() - boy * dx - boy * 0.45 * dy, u.y() - boy * dy + boy * 0.45 * dx)])
            p.setBrush(renk); p.setPen(Qt.NoPen); p.drawPolygon(ok)
        # yazı
        m = QPointF((a.x() + b.x()) / 2, (a.y() + b.y()) / 2)
        f = QFont(); f.setPointSizeF(10.5 if secili else 8.5); f.setBold(secili); p.setFont(f)
        yazi = o.yazi if secili else o.yazi.split(" =")[0]
        fm = QFontMetricsF(f); w = fm.horizontalAdvance(yazi) + 14; h = fm.height() + 6
        dikey = abs(a.x() - b.x()) < abs(a.y() - b.y())
        r = QRectF(m.x() - w - 6, m.y() - h / 2, w, h) if dikey else QRectF(m.x() - w / 2, m.y() - h - 5, w, h)
        if dikey and m.x() > self.width() / 2: r.moveLeft(m.x() + 8)
        if secili:
            p.setPen(QPen(renk, 2)); p.setBrush(QColor(t["panel"])); p.drawRoundedRect(r, 5, 5)
            p.setPen(QColor(t["yazi"]))
        else:
            p.setPen(renk)
        p.drawText(r, Qt.AlignCenter, yazi)


class KesitSekli(QWidget):
    """Bütün motorun kesiti: stator olukları, mıknatıslar N/S harfli, çap ve kalınlık ölçüleri (seçili olan kalın + oklu + kutulu)."""
    OLCU = {"Sod": ("cap", 25), "Sid": ("cap", -25), "Rod": ("cap", 155), "Rid": ("cap", 205), "dmil": ("cap", 90),
            "lm": ("kalin", 0), "hring": ("kalin", 0), "emb": ("yay", 0), "g": ("kalin", 0)}

    def __init__(self, tema, parent=None, olculer=()):
        super().__init__(parent); self.t = tema; self.G = None; self.A = None; self.secili = None; self.olculer = tuple(olculer)
        self.setMinimumSize(150, 150)

    def ayarla(self, A, G, secili=None): self.A, self.G, self.secili = A, G, secili; self.update()

    def paintEvent(self, e):
        if not self.G: return
        t, G, A = self.t, self.G, self.A
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing); p.fillRect(self.rect(), QColor(t["sekil_zemin"]))
        R = max(G["ry"], G["rs"], G["ra"] + G["lm"] + G["hry"] + (G.get("hring") or 0), float(A.get("Sod") or 0) / 2, float(A.get("Rod") or 0) / 2)
        kenar = 34 if self.olculer else 8
        k = (min(self.width(), self.height() - (36 if self.olculer else 0)) / 2 - kenar) / R
        c = QPointF(self.width() / 2, (self.height() - (36 if self.olculer else 0)) / 2)
        self._c, self._k = c, k
        def daire(r):
            pp = QPainterPath(); pp.addEllipse(c, r * k, r * k); return pp
        def poli(pts):
            pp = QPainterPath(); pp.moveTo(c.x() + pts[0][0] * k, c.y() - pts[0][1] * k)
            for x, y in pts[1:]: pp.lineTo(c.x() + x * k, c.y() - y * k)
            pp.closeSubpath(); return pp
        import cikti as CK
        st = QPainterPath()
        for pts, _ in CK.stator_dilimleri(A, G): st = st.united(poli(pts))
        p.setPen(QPen(QColor(t["demir_kenar"]), 0.8)); p.setBrush(QColor(t["demir"])); p.drawPath(st)
        f = QFont(); f.setPointSizeF(6.5 if G["P"] > 16 else 7.5); f.setBold(True); p.setFont(f); mi = 0
        for kat, q in CK.rotor_parcalari(A, G):
            if len(q) == 2:
                p.setBrush(QColor(t["demir"]) if kat == "ROTOR" else QBrush(QColor(t["demir"]), Qt.Dense5Pattern))
                p.setPen(QPen(QColor(t["demir_kenar"]), 0.8)); p.drawPath(daire(q[1]).subtracted(daire(q[0])))
            else:
                pts, _ = CK._halka_dilim(q[0], q[1], q[2], q[3], 10, False)
                p.setBrush(QColor(t["miknatis"])); p.setPen(QPen(QColor(t["demir_kenar"]), 0.5)); p.drawPath(poli(pts))
                if G["P"] <= 40 and k * (q[1] - q[0]) > 7:
                    a = (q[2] + q[3]) / 2; r = (q[0] + q[1]) / 2
                    p.setPen(QColor("#ffffff")); p.drawText(QRectF(c.x() + r * k * math.sin(a) - 7, c.y() - r * k * math.cos(a) - 7, 14, 14), Qt.AlignCenter, "N" if mi % 2 == 0 else "S")
                mi += 1
        dm = float(A.get("dmil") or 0) if A.get("_on_dmil") else 0
        if dm > 0: p.setBrush(QBrush(QColor(t["demir_kenar"]), Qt.BDiagPattern)); p.setPen(QPen(QColor(t["demir_kenar"]), 0.8)); p.drawPath(daire(dm / 2))
        for o in self.olculer:
            if o != self.secili: self._olcu(p, o, False)
        if self.secili in self.olculer: self._olcu(p, self.secili, True)
        if self.olculer:
            fk = QFont(); fk.setPointSizeF(8.5); p.setFont(fk); p.setPen(QColor(t["soluk"]))
            p.drawText(QRectF(8, self.height() - 34, self.width() - 16, 32), Qt.AlignLeft | Qt.TextWordWrap,
                       "Ölçek gerçek. Seçili ölçü: kalın çizgi, oklar ve çerçeveli yazı. N / S: mıknatıs kutbu. Taralı: halka / mil.")
        p.end()

    def _olcu(self, p, key, secili):
        t, A, G = self.t, self.A, self.G; c, k = self._c, self._k
        tur, aci = self.OLCU[key]; renk = QColor(t["olcu_secili"] if secili else t["olcu"])
        ad = {"Sod": "D_so", "Sid": "D_si", "Rod": "D_ro", "Rid": "D_ri", "dmil": "d_mil", "lm": "h_m", "hring": "h_halka", "emb": "α_m", "g": "g"}[key]
        if tur == "cap":
            v = float(A.get(key) or 0)
            if v <= 0: return
            r = v / 2; a = math.radians(aci)
            P1 = QPointF(c.x() + r * k * math.cos(a), c.y() - r * k * math.sin(a)); P2 = QPointF(c.x() - r * k * math.cos(a), c.y() + r * k * math.sin(a))
            yazi = "%s = %s mm" % (ad, sayi(v))
        elif tur == "kalin":
            sg = G["sg"]; ra, lm = G["ra"], G["lm"]; m_ic, m_dis = (ra - lm, ra) if sg > 0 else (ra, ra + lm)
            if key == "lm": r0, r1, v = m_ic, m_dis, lm
            elif key == "g": r0, r1, v = min(G["rs"], ra), max(G["rs"], ra), G["g"]
            else:
                v = float(A.get("hring") or 0)
                if v <= 0: return
                r0, r1 = (m_ic - v, m_ic) if sg > 0 else (m_dis, m_dis + v)
            a = math.pi / G["P"]                                     # bir mıknatısın ortası
            P1 = QPointF(c.x() + r0 * k * math.sin(a), c.y() - r0 * k * math.cos(a)); P2 = QPointF(c.x() + r1 * k * math.sin(a), c.y() - r1 * k * math.cos(a))
            yazi = "%s = %s mm" % (ad, sayi(v))
        else:   # mıknatıs açısı: ilk mıknatısın iki kenarı arasında yay
            ra, lm, sg = G["ra"], G["lm"], G["sg"]; r = (ra + lm + 1.5) if sg < 0 else ra + 1.5
            tp = 2 * math.pi / G["P"]; emb = float(A["emb"]); a0, a1 = tp / 2 - tp * emb / 2, tp / 2 + tp * emb / 2
            pen = QPen(renk, 3 if secili else 1, Qt.SolidLine if secili else Qt.DashLine); p.setPen(pen); p.setBrush(Qt.NoBrush)
            rr = QRectF(c.x() - r * k, c.y() - r * k, 2 * r * k, 2 * r * k); p.drawArc(rr, int((90 - math.degrees(a1)) * 16), int(math.degrees(a1 - a0) * 16))
            P1 = QPointF(c.x() + r * k * math.sin(a0), c.y() - r * k * math.cos(a0)); P2 = QPointF(c.x() + r * k * math.sin(a1), c.y() - r * k * math.cos(a1))
            self._etiket(p, QPointF((P1.x() + P2.x()) / 2, (P1.y() + P2.y()) / 2 - 12), "%s = %s" % (ad, sayi(emb, 3)) if secili else ad, renk, secili); return
        pen = QPen(renk, 3 if secili else 1, Qt.SolidLine if secili else Qt.DashLine); p.setPen(pen); p.drawLine(P1, P2)
        boy = 9 if secili else 5
        for u, w in ((P1, P2), (P2, P1)):
            dx, dy = u.x() - w.x(), u.y() - w.y(); L = math.hypot(dx, dy) or 1; dx, dy = dx / L, dy / L
            ok = QPolygonF([u, QPointF(u.x() - boy * dx + boy * 0.45 * dy, u.y() - boy * dy - boy * 0.45 * dx), QPointF(u.x() - boy * dx - boy * 0.45 * dy, u.y() - boy * dy + boy * 0.45 * dx)])
            p.setBrush(renk); p.setPen(Qt.NoPen); p.drawPolygon(ok)
        m = QPointF(P1.x() + (P2.x() - P1.x()) * (0.3 if tur == "cap" else 0.5), P1.y() + (P2.y() - P1.y()) * (0.3 if tur == "cap" else 0.5))
        self._etiket(p, m, yazi if secili else ad, renk, secili)

    def _etiket(self, p, m, yazi, renk, secili):
        t = self.t; f = QFont(); f.setPointSizeF(10 if secili else 8); f.setBold(secili); p.setFont(f)
        fm = QFontMetricsF(f); w = fm.horizontalAdvance(yazi) + 14; h = fm.height() + 6
        r = QRectF(m.x() - w / 2, m.y() - h - 3, w, h)
        r.moveLeft(max(2, min(self.width() - w - 2, r.left())))
        if secili:
            p.setPen(QPen(renk, 2)); p.setBrush(QColor(t["panel"])); p.drawRoundedRect(r, 5, 5); p.setPen(QColor(t["yazi"]))
        else: p.setPen(renk)
        p.drawText(r, Qt.AlignCenter, yazi)


class SargiSekli(QWidget):
    """Dişlerin üstünde faz harfleri (A a B b C c): büyük harf saat yönü (⟳), küçük harf ters (⟲). Fazlar ayrıca tarama deseniyle ayrılır."""
    DESEN = {"A": Qt.SolidPattern, "B": Qt.BDiagPattern, "C": Qt.CrossPattern}

    def __init__(self, tema, parent=None):
        super().__init__(parent); self.t = tema; self.A = self.G = self.W = None; self.setMinimumSize(300, 300)

    def ayarla(self, A, G, W): self.A, self.G, self.W = A, G, W; self.update()

    def paintEvent(self, e):
        if not self.W: return
        t = self.t; p = QPainter(self); p.setRenderHint(QPainter.Antialiasing); p.fillRect(self.rect(), QColor(t["sekil_zemin"]))
        diz = (self.W.get("dizilim") or "").split()
        f = QFont(); f.setPointSizeF(9); p.setFont(f)
        if not diz:
            p.setPen(QColor(t["hata"])); p.drawText(self.rect(), Qt.AlignCenter, "✖ Bu oluk / kutup sayısıyla dengeli sargı kurulamıyor."); p.end(); return
        Q = len(diz); c = QPointF(self.width() / 2, (self.height() - 40) / 2); R = min(self.width(), self.height() - 40) / 2 - 30
        for i, h in enumerate(diz):
            a = 2 * math.pi * i / Q; w = 2 * math.pi / Q * 0.62
            pp = QPainterPath(); r0, r1 = R * 0.62, R * 0.92
            pts = [(r0, a - w / 2), (r1, a - w / 2), (r1, a + w / 2), (r0, a + w / 2)]
            pp.moveTo(c.x() + pts[0][0] * math.sin(pts[0][1]), c.y() - pts[0][0] * math.cos(pts[0][1]))
            for r, aa in pts[1:]: pp.lineTo(c.x() + r * math.sin(aa), c.y() - r * math.cos(aa))
            pp.closeSubpath()
            p.setPen(QPen(QColor(t["demir_kenar"]), 1)); p.setBrush(QColor(t["demir"])); p.drawPath(pp)
            p.setBrush(QBrush(QColor(t["bakir"]), self.DESEN[h.upper()])); p.drawPath(pp)
            fb = QFont(); fb.setPointSizeF(11 if Q <= 36 else 8); fb.setBold(h.isupper()); p.setFont(fb); p.setPen(QColor(t["yazi"]))
            rr = R * 1.04; q = QPointF(c.x() + rr * math.sin(a), c.y() - rr * math.cos(a))
            p.drawText(QRectF(q.x() - 14, q.y() - 10, 28, 20), Qt.AlignCenter, h + ("⟳" if h.isupper() else "⟲") if Q <= 24 else h)
            if Q <= 48:
                fs = QFont(); fs.setPointSizeF(7); p.setFont(fs); p.setPen(QColor(t["soluk"])); q = QPointF(c.x() + R * 0.5 * math.sin(a), c.y() - R * 0.5 * math.cos(a))
                p.drawText(QRectF(q.x() - 10, q.y() - 7, 20, 14), Qt.AlignCenter, str(i + 1))
        f = QFont(); f.setPointSizeF(8.5); p.setFont(f); p.setPen(QColor(t["soluk"]))
        p.drawText(QRectF(8, self.height() - 38, self.width() - 16, 36), Qt.AlignLeft | Qt.TextWordWrap,
                   "Büyük harf ⟳ saat yönünde, küçük harf ⟲ ters sarılır. Faz A: dolu, B: eğik çizgili, C: kareli desen. Rakam: diş numarası.")
        p.end()
