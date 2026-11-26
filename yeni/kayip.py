# -*- coding: utf-8 -*-
"""Demir kaybı. Malzeme verisi doğrudan katalog kayıp tablosudur (W/kg; B tepe, frekans); motora göre ayar katsayısı yok.
Sinüs dalga için: tablo, frekansta komşu iki sütun arasında  P = a f + b f^2  ile (iki sütunda da tam tutar), B'de doğrusal ara değer.
  a f: histerezis benzeri (çevrim başına enerji), b f^2: dinamik (girdap) kısım.
Yalnız 50 Hz sütunu varsa: b = klasik girdap katsayısı pi^2 d^2 / (6 rho_e rho_m) B^2 (fizikten), a = kalan.
Sinüs olmayan dalga: histerezis kısmı tepe B ve temel frekansla; dinamik kısım (dB/dt)^2 ortalamasının sinüse oranıyla ölçeklenir.
Katalog üstü B (tablonun son noktası üstü): B^2 ile uzatılır (uzatma olarak etiketlenmeli)."""
import math, json

class SacModeli:
    def __init__(self, kayit, ad=""):
        self.ad = ad; self.rho = float(kayit["rho"]); self.d = float(kayit["kal"]) / 1000; self.rho_e = float(kayit["ozdirenc_uOhmcm"]) * 1e-8
        self.Kcl = math.pi ** 2 * self.d ** 2 / (6 * self.rho_e * self.rho)
        kt = kayit["kayip"].items() if isinstance(kayit["kayip"], dict) else kayit["kayip"]
        self.tab = {float(f): sorted((float(b), float(p)) for b, p in t.items()) for f, t in kt}; self.fs = sorted(self.tab)
    def _P(self, f, B):                      # tablo sütunu f'de B için kayıp
        t = self.tab[f]
        if B <= t[0][0]: return t[0][1] * (B / t[0][0]) ** 2
        if B >= t[-1][0]: return t[-1][1] * (B / t[-1][0]) ** 2
        for k in range(len(t) - 1):
            if B <= t[k + 1][0]: x = (B - t[k][0]) / (t[k + 1][0] - t[k][0]); return t[k][1] * (1 - x) + t[k + 1][1] * x
    def ab(self, f, B):
        """yerel ayrıştırma: P = a f + b f^2 (a: J/kg/çevrim, b: W s^2/kg)"""
        fs = self.fs
        if len(fs) == 1:
            b = self.Kcl * B * B; a = (self._P(fs[0], B) - b * fs[0] ** 2) / fs[0]
            if a < 0: a = 0.0; b = self._P(fs[0], B) / fs[0] ** 2
            return a, b
        k = 0
        while k < len(fs) - 2 and f > fs[k + 1]: k += 1
        f1, f2 = fs[k], fs[k + 1]; P1, P2 = self._P(f1, B), self._P(f2, B)
        b = (P2 / f2 - P1 / f1) / (f2 - f1); a = P1 / f1 - b * f1
        if a < 0: a = 0.0; b = (P1 / f1 ** 2 if abs(f - f1) < abs(f - f2) else P2 / f2 ** 2)
        if b < 0: b = 0.0; a = (P1 / f1 if abs(f - f1) < abs(f - f2) else P2 / f2)
        return a, b
    def P_sin(self, f, B):
        a, b = self.ab(f, B); return a * f + b * f * f
    def P_dalga(self, Bdal, f1):
        """Bdal: bir elektriksel periyot boyunca eşit aralıklı B örnekleri (T). dönüş: W/kg"""
        n = len(Bdal); Bt = (max(Bdal) - min(Bdal)) / 2
        if Bt < 1e-6: return 0.0
        dt = 1.0 / f1 / n; k2 = sum(((Bdal[(k + 1) % n] - Bdal[k]) / dt) ** 2 for k in range(n)) / n
        a, b = self.ab(f1, Bt)
        return a * f1 + b * f1 * f1 * k2 / (2 * math.pi ** 2 * f1 * f1 * Bt * Bt)

def aki_dalgalari(m, r):
    """Grafikler için: diş gövdesinin en dar kesitindeki ve stator boyunduruğundaki akı yoğunluğu dalgaları (yüksüz; bir elektriksel periyot).
    dönüş: {"aci": [el. derece], "B_dis": [...], "B_boy": [...]}"""
    E, G = m["E"], m["G"]; Q = int(E["Q"]); p = int(E["P"]) // 2; L = E["L"] / 1000; kfe = float(m.get("kfe") or E.get("kfe") or 0.95)
    dal = r["dis_aki"]; n = len(dal); adim = 360.0 / n; w_dar = min(w for dh, w, rr in r["govde_parca"])
    Bd = [v / (w_dar / 1000 * L * kfe) for v in dal]; kay = p * 360.0 / Q / adim
    def dis(j, kk):
        x = (kk - j * kay) % n; i0 = int(x); fr = x - i0; return dal[i0] * (1 - fr) + dal[(i0 + 1) % n] * fr
    By = []
    for kk in range(n):
        bir = 0.0; kes = []
        for j in range(Q): bir += dis(j, kk); kes.append(bir)
        By.append((kes[0] - sum(kes) / Q) / (G["hy"] / 1000 * L * kfe))
    return dict(aci=[i * adim for i in range(n)], B_dis=Bd, B_boy=By)

def demir_kaybi(m, r, n_rpm, sac, uretim=1.0):
    """m: motor kaydı; r: devre.coz yüksüz sonucu (dis_aki, govde_parca); sac: SacModeli. dönüş: sözlük (W)."""
    E, G = m["E"], m["G"]; Q = int(E["Q"]); P = int(E["P"]); p = P // 2; L = E["L"] / 1000; kfe = float(m.get("kfe", E.get("kfe", 0.95)))
    f1 = n_rpm / 60 * p; dal = r["dis_aki"]; n = len(dal); adim = 360.0 / n
    # diş gövdesi parçaları
    Pd = 0.0; md = 0.0; Bt_en = 0.0
    for dh, w, rr in r["govde_parca"]:
        A = w / 1000 * L * kfe; B = [v / A for v in dal]; kutle = Q * (w / 1000) * (dh / 1000) * L * kfe * sac.rho
        Pd += sac.P_dalga(B, f1) * kutle; md += kutle; Bt_en = max(Bt_en, max(abs(x) for x in B))
    # stator boyunduruğu: komşu iki diş arasındaki kesitten geçen akı = diş akılarının birikimli toplamı (ortalaması sıfır)
    kay = p * 360.0 / Q / adim
    def dis(j, k):
        x = (k - j * kay) % n; i0 = int(x); fr = x - i0; return dal[i0] * (1 - fr) + dal[(i0 + 1) % n] * fr
    yok = []
    for k in range(n):
        bir = 0.0; kes = []
        for j in range(Q): bir += dis(j, k); kes.append(bir)
        ort = sum(kes) / Q; yok.append(kes[0] - ort)
    Ay = G["hy"] / 1000 * L * kfe; By = [v / Ay for v in yok]; r_sy = (G["r2"] + G["ry"]) / 2 / 1000
    my = 2 * math.pi * r_sy * (G["hy"] / 1000) * L * kfe * sac.rho
    Py = sac.P_dalga(By, f1) * my
    return dict(Pfe=(Pd + Py) * uretim, Pdis=Pd * uretim, Pyok=Py * uretim, m_dis=md, m_yok=my, Bt=Bt_en, By=max(abs(x) for x in By), f1=f1)

if __name__ == "__main__":
    C = json.load(open("/mnt/user-data/outputs/lljoye/malzeme/cogent.json"))
    for ad in ("M270-35A", "M235-35A", "M400-50A"):
        s = SacModeli(C[ad], ad); print(ad, "Kcl %.3e" % s.Kcl)
        for f, t in sorted(s.tab.items()):
            print("   %5.0f Hz:" % f, "  ".join("B%.1f %+.0f%%" % (b, (s.P_sin(f, b) / t[b] - 1) * 100) for b in (0.5, 1.0, 1.5) if b in t))
    from devre import coz
    S = json.load(open("/mnt/user-data/outputs/lljoye/hakem/set.json"))
    for ad in ("T2", "T5", "tez24"):
        m = S[ad]; r = coz(m); n = m["femm"]["eski"].get("n", m["E"]["nr"]); s = SacModeli(C["M270-35A"])
        k = demir_kaybi(m, r, n, s); print(ad, "n %.0f f %.0f Hz  Pfe %.1f W (diş %.1f, boyunduruk %.1f)  Bt %.2f By %.2f  m %.2f+%.2f kg" % (n, k["f1"], k["Pfe"], k["Pdis"], k["Pyok"], k["Bt"], k["By"], k["m_dis"], k["m_yok"]), "| eski program Pfe:", m["femm"]["eski"].get("Pfe"))
