# -*- coding: utf-8 -*-
"""Sonuç sayfaları: Sonuç tabloları, Sorunlar ve seçenekler, Grafikler, Hesap adımları (sayılarla), Formüller, Tasarım föyü."""
import math
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtWidgets import (QWidget, QLabel, QPushButton, QHBoxLayout, QVBoxLayout, QTabWidget, QTextBrowser, QProgressBar, QStackedWidget)
import tema as TM, cikti as CK
from cikti import sy
from ortak import Kart, baslik_etiketi, ipucu, tablo, GrafikKutusu, eksen_suz, lejant, csv_kaydet


SINIR_ISIL = 400.0


def _aralik(x, b=0, sicaklik=False):
    if x is None: return None
    if sicaklik and (min(x) if isinstance(x, tuple) else x) > SINIR_ISIL:
        return "> %d (bu soğutmayla sürekli çalışamaz; model kaba)" % SINIR_ISIL
    if sicaklik and isinstance(x, tuple) and x[1] > SINIR_ISIL: return "%s – > %d" % (sy(x[0], b), SINIR_ISIL)
    if isinstance(x, tuple): return sy(x[0], b) if abs(x[1] - x[0]) < 0.5 else "%s – %s" % (sy(x[0], b), sy(x[1], b))
    return sy(x, b)


def isil_satirlari(s):
    I = s.get("isil") or {}
    if not I or I.get("hata"): return [("Isıl model", None, "", (I or {}).get("hata", "Isıl sonuç yok."))]
    sin = I.get("sinif"); R = []
    if (s.get("G") or {}).get("out"):
        R.append(("▲ Dış rotor: üst sınır, kötümser", "▲", "", "Gövdeye / kola iletim ve motorun içinden geçen hava sayılmıyor; gerçek sargı sıcaklığı bundan düşük olabilir. Ölçerek doğrula."))
    if I.get("kacak"):
        R.append(("▲ Isıl denge yok", "▲", "", "Sargı 400 C'yi aşıyor (ısındıkça direnç ve kayıp da artıyor). Performans sonuçları girilen çalışma sıcaklığına göre verildi."))
    if I.get("T_direnc") is not None:
        R.append(("Direncin alındığı sargı sıcaklığı", I["T_direnc"], "C", "Isıl modelin sargı üst sınırı; direnç ve bakır kaybı bu sıcaklıkta." if I.get("geri_besleme")
                  else "Girilen çalışma sıcaklığı (ısıl denge olmadığı için geri besleme kullanılmadı)."))
    if I.get("yineleme") is not None: R.append(("Sıcaklık - direnç yinelemesi", I["yineleme"], "adım", "0,5 C'ye kadar oturana dek."))
    R += [("Ortam sıcaklığı", I["T_ortam"], "C", ""), ("Dış yüzey (gövde) sıcaklığı", _aralik(I["T_govde"], sicaklik=True), "C", "Kararlı durum."),
         ("Stator demiri sıcaklığı", _aralik(I["T_demir"], sicaklik=True), "C", "Aralık: sac - gövde temas boşluğu 0,01-0,08 mm."),
         ("Sargı sıcaklığı (kararlı)", _aralik(I["T_sargi"], sicaklik=True), "C", ("Emaye sınıfı %d C. " % sin if sin else "") + "En sıcak nokta bundan yüksektir (sargı içi iletim yok sayıldı)."),
         ("Sargı sıcaklığı, %s s tam yük sonrası" % sy(I["tfull"], 0), _aralik(I["T_sargi_tfull"], sicaklik=True), "C", "Alt: bütün kütle birlikte ısınır; üst: bakır hiç ısı vermez (adyabatik)."),
         ("Isınma zaman sabiti", I["tau"], "s", "Tek kapasiteli model."), ("Dış yüzey ısı geçiş katsayısı (toplam)", I["h"], "W/(m² K)", "Taşınım + ışınım."),
         ("Taşınım katsayısı", I.get("h_tasinim"), "W/(m² K)", ("Zorlanmış, hava hızı %s m/s." % sy(I["hava_hizi"])) if I["zorlanmis"] else "Doğal taşınım."),
         ("Işınım katsayısı", I.get("h_isinim"), "W/(m² K)", "ε = %s (Analiz ayarı → yayma katsayısı); 0 = ışınım yok ya da açık çan." % sy(I.get("emis", 0), 2)),
         ("Astar direnci", I["R_astar"], "K/W", ""), ("Demir → yüzey direnci", _aralik(I["R_gecis"], 3), "K/W", ""), ("Yüzey → ortam direnci", I["R_tasinim"], "K/W", "")]
    for i, n in enumerate(I.get("notlar") or []): R.append(("Not %d" % (i + 1), "▲", "", n))
    return R


class SonucTabani(QWidget):
    """ortak: başlık, durum şeridi (sonuç yok / hesaplanıyor / hata), içerik"""
    BASLIK = ""; ACIKLAMA = ""

    def __init__(self, ana):
        super().__init__(); self.ana = ana
        self.v = QVBoxLayout(self); self.v.setContentsMargins(22, 16, 22, 12); self.v.setSpacing(10)
        self.v.addWidget(baslik_etiketi(self.BASLIK))
        if self.ACIKLAMA: self.v.addWidget(ipucu(self.ACIKLAMA))
        self.bos = Kart(None, "bilgi_kart"); self.bos_l = QLabel(); self.bos_l.setWordWrap(True); self.bos.v.addWidget(self.bos_l); self.v.addWidget(self.bos)
        self.icerik = QWidget(); self.iv = QVBoxLayout(self.icerik); self.iv.setContentsMargins(0, 0, 0, 0); self.iv.setSpacing(10); self.v.addWidget(self.icerik, 1)
        self.v.addStretch(0)                     # içerik gizliyken (hata / sonuç yok) boşluk en altta kalsın
        self.kur(); self.goster()

    def kur(self): pass

    def goster(self):
        a = self.ana; t = a.t
        if a.red:
            self.bos_l.setText("<b style='color:%s'>✖ HATA: bu tasarım yeni hesabın kapsamı dışında</b><br>%s" % (t["hata"], "<br>".join("• " + x for x in a.red)))
            self.bos.show(); self.icerik.hide(); return
        if a.s is None:
            if a.hatalar:
                self.bos_l.setText("<b style='color:%s'>✖ HATA: hesaplanamadı</b><br>%s" % (t["hata"], "<br>".join("• " + x.replace("\n", "<br>") for x in a.hatalar)))
            else: self.bos_l.setText("● Henüz sonuç yok. Girdileri doldur ve <b>▶ Hesapla</b>'ya bas (girdi değişince hesap kendiliğinden yenilenir).")
            self.bos.show(); self.icerik.hide(); return
        self.bos.hide(); self.icerik.show(); self.doldur()

    def doldur(self): pass


class SonucSayfasi(SonucTabani):
    BASLIK = "Sonuç tabloları"

    def kur(self):
        self.kosul = ipucu(""); self.iv.addWidget(self.kosul)
        self.ozet = QHBoxLayout(); self.ozet.setSpacing(10); self.iv.addLayout(self.ozet)
        self.durum = Kart("Denetimlerin özeti  (✔ İYİ   ▲ UYARI = bak   ✖ HATA = çalışmaz)", "bilgi_kart"); self.durum_l = QLabel(); self.durum_l.setWordWrap(True)
        self.durum.v.addWidget(self.durum_l); self.iv.addWidget(self.durum)
        self.sekme = QTabWidget(); self.iv.addWidget(self.sekme, 1)
        alt = QHBoxLayout(); b1 = QPushButton("Karşılaştırma için sakla"); b1.clicked.connect(self.ana.sakla); alt.addWidget(b1)
        b2 = QPushButton("Tabloyu panoya kopyala"); b2.clicked.connect(self.kopyala); alt.addWidget(b2); alt.addStretch(1)
        alt.addWidget(ipucu("'(ek)': ölçülerden çıkan ek değer.   ⓘ: eski programda olup yeni hesapta henüz olmayan satır.")); self.iv.addLayout(alt)

    def tablolar(self):
        a = self.ana; A, s, E = a.A, a.s, a.E; W, G = s["W"], s["G"]
        return [("TAM YÜK", [("Ortalama giriş akımı", s["Idc"], "A", "Bataryadan çekilen DC akım."), ("Etkin sargı akımı", s["Irms"], "A", "6 adımlı sürücü benzetiminden."),
                             ("Akım yoğunluğu", s["J"], "A/mm²", ""), ("Elektrik yüklemesi (ek)", E["A_el_A_mm"], "A/mm", "Oluklardaki toplam etkin akım / hava aralığı çevresi."),
                             ("Sürtünme ve rüzgâr kaybı", s["Pfw"], "W", "Psurt (n/nref) + Pruz (n/nref)³."), ("Demir kaybı", None if self._kayipsiz() else s["Pfe"], "W", "Bu sacın kaynağında kayıp tablosu yok: demir kaybı hesaplanmadı (verim bu yüzden yüksek çıkar)." if self._kayipsiz() else "Diş ve boyunduruk; katalog kayıp tablosu x üretim katsayısı k_ü = %s (1 = salt katalog)." % sy(s.get("k_uretim", 1.0), 2)),
                             ("Bakır kaybı", s["Pcu"], "W", "3 x I² x R1."), ("Diyot kaybı", s["Pdi"], "W", "Komütasyonda serbest geçiş diyotları."),
                             ("Mıknatıs girdap kaybı", None, "W", "Programda hesaplanmaz (ayar katsayısı olmadan güvenilir çıkmıyor); toplam kayba katılmadı."), ("Toplam kayıp", s["Ploss"], "W", "Giriş - çıkış."), ("Çıkış gücü", s["Pout"], "W", "Mil."),
                             ("Giriş gücü", s["Pin"], "W", "Bataryadan."), ("Verim", s["eff"], "%", ""),
                             ("Anma devri", s["n"], "rpm", "Tam gerilimde motor momentinin yük momentine eşit olduğu devir (6 adımlı sürücü benzetimi)."),
                             ("Anma momenti", s["T"], "Nm", "Mil momenti."), ("Elektriksel frekans (ek)", E["f_el_Hz"], "Hz", "n P / 120."),
                             ("Kilitli rotor momenti", s["Tlr"], "Nm", "Tam gerilimde, rotor dururken (akım sınırı yok)."), ("Kilitli rotor akımı", s["Ilr"], "A", "")]),
                ("YÜKSÜZ", [("Diş akı yoğunluğu (en dar kesit)", CK.B_tepe(s, "Bt")[0], "T", "Tepe: diş ağı dalgasının en büyüğü, dişin en dar kesitinde." if CK.B_tepe(s, "Bt")[1] else "Eşdeğer devre değeri (dalga yok)."),
                            ("Stator boyunduruk akı yoğunluğu", CK.B_tepe(s, "Bsy")[0], "T", "Tepe: boyunduruk dalgasının en büyüğü." if CK.B_tepe(s, "Bsy")[1] else "Eşdeğer devre değeri (dalga yok)."),
                            ("Rotor boyunduruk akı yoğunluğu", s["Bry"], "T", "Tepe."),
                            ("Diş, eşdeğer devre değeri", s["Bt"], "T", "Ortalama gövde genişliğinde (diş akısı / eşdeğer genişlik). Bilgi için; tepe değer yukarıda."),
                            ("Stator boyunduruk, eşdeğer devre değeri", s["Bsy"], "T", "Kutup akısının yarısı / boyunduruk kesiti. Bilgi için."),
                            ("Hava aralığı akı yoğunluğu", s.get("Bg"), "T", "Kutup ortasında, stator yüzeyinde (yüksüz tepe)."), ("Mıknatıs çalışma noktası", s.get("Bm"), "T", "Mıknatıs yüzeyinde ortalama akı yoğunluğu (yüksüz)."),
                            ("Mıknatıs, çalışma akımında en düşük", (s.get("demag") or {}).get("Bmin_calisma"), "T", "Bobin akımı mıknatısa karşı geldiğinde. Dirsek değerinin üstünde kalmalı."),
                            ("Mıknatıs, kilitli rotorda en düşük", (s.get("demag") or {}).get("Bmin_kilit"), "T", "Kalkışta / rotor kilitlenince (akım sınırı yoksa). Dirsek değerinin altındaysa sürücüde akım sınırı gerekir."),
                            ("Mıknatıs dirsek değeri", (s.get("demag") or {}).get("B_dirsek"), "T", "Bu sıcaklıkta kalıcı zayıflamanın başladığı akı yoğunluğu (B_r - mu0 mu_r H_cJ). Eksi ise dirsek ikinci bölgede değil."
                             if (s.get("demag") or {}).get("B_dirsek") is not None else "Bu mıknatısın kaynağında H_cJ yok: dirsek ve güvenli akım hesaplanamadı."),
                            ("Mıknatıs için güvenli akım sınırı", (s.get("demag") or {}).get("I_guvenli"), "A", "Hat akımının tepe değeri bunu aşarsa mıknatıs kalıcı zayıflayabilir (sürücü akım sınırı bunun altında olmalı)."), ("Boşta devir", s["n0"], "rpm", "Tam gerilimde, yüksüz."),
                            ("Cogging momenti", None, "Nm", "Programda hesaplanmaz (ağ modeliyle ayar katsayısı olmadan güvenilir çıkmıyor). FEMM: çiz ve tara sayfası hesaplar.")]),
                ("STATOR", [("Üst diş genişliği", G["wt1"], "mm", ""), ("Alt diş genişliği", G["wt2"], "mm", ""), ("Boyunduruk kalınlığı", G["hy"], "mm", ""),
                            ("Oluk üst / dip genişliği", "%s / %s" % (sy(G["Bs1"]), sy(G["Bs2"])), "mm", ""), ("Oluk alanı (brüt, ek)", E["As_mm2"], "mm²", ""),
                            ("Oluk doluluk (ek)", E["doluluk_yuzde"], "%", "Çıplak bakır / brüt oluk alanı (emaye ve yalıtım düşülmedi)."),
                            ("Yarım tur uzunluğu", W["lh"], "mm", "L + ortalama diş + π (c/2 + astar)."), ("Oluktaki iletken sayısı", int(A["zs"]), "", "Diş başına tur = %d." % W["Nc"]),
                            ("Faz başına seri tur", W["Nph"], "", ""), ("Damar sayısı", int(A["nstr"]), "", ""), ("Sargı dizilimi", W["dizilim"], "", "Büyük harf saat yönü, küçük harf ters.")]),
                ("ROTOR", [("En küçük hava aralığı", G["g"], "mm", ""), ("Mekanik kutup kaplaması", float(A["emb"]), "", ""), ("Mıknatıs kalınlığı", G["lm"], "mm", ""),
                           ("Rotor kabı kalınlığı", G["hry"], "mm", ""), ("Mıknatıs", s["malzeme"]["miknatis"], "", ""), ("Eğiklik", float(A.get("egiklik") or 0), "oluk adımı", "")]),
                ("MALZEME", [("Stator sacı", s["malzeme"]["sac"], "", ""), ("Diş malzemesi", s["malzeme"]["dis"] or "(stator sacı ile aynı)", "", ""),
                             ("Rotor", s["malzeme"]["rotor"], "", ""), ("Halka", s["malzeme"]["halka"] or "(yok)", "", ""),
                             ("Bakır (ek)", E["m_cu"] * 1000 if E["m_cu"] else None, "g", "Kütle; tel yoğunluğu eski programın tel tablosundan."),
                             ("Stator sacı (ek)", E["m_st"] * 1000 if E["m_st"] else None, "g", "Kütle; paketleme oranı dahil."),
                             ("Mıknatıslar (ek)", E["m_pm"] * 1000 if E["m_pm"] else None, "g", ""), ("Rotor kabı (ek)", E["m_rt"] * 1000 if E["m_rt"] else None, "g", ""),
                             ("Toplam kütle (ek)", E["m_top"] * 1000 if E["m_top"] else None, "g", "Mil, rulman, gövde hariç."), ("Güç yoğunluğu (ek)", E["W_g"], "W/g", "")]),
                ("KARARLI DURUM", [("Sargı katsayısı", W["kw"], "", "k_d x k_p."),
                                   ("Faz direnci", s["R1"], "Ω", ("%s C'de (ısıl modelin hesapladığı sargı sıcaklığı)." if CK.direnc_sicakligi(A, s)[1] else "%s C'de.") % sy(CK.direnc_sicakligi(A, s)[0], 0)),
                                   ("Faz direnci 20 C'de", s["R20"], "Ω", ""), ("Hat-hat direnç (ek)", E["R_hat"], "Ω", ""),
                                   ("Benzetimde kullanılan faz endüktansı", s["Ls"] * 1e6, "µH", CK.L_aciklama(s)),
                                   ("Faz endüktansı, doymamış", s["Ls_dogrusal"] * 1e6 if s.get("Ls_dogrusal") is not None else None, "µH",
                                    "Doymamış (doğrusal) değer, karşılaştırma için. Benzetimde kullanılmadı." if s.get("Ls_calisma") is not None else "Benzetimde kullanılan değer budur (doymamış seçili)."),
                                   ("Zıt EMK sabiti K_E", s["KE"], "Vs/rad", "Hat-hat; iletimdeki çiftin ortalama EMK'sı / ω."), ("Anma moment sabiti K_T", s["KT"], "Nm/A", "Moment / DC akım."),
                                   ("K_v (ek)", E["Kv"], "rpm/V", "60 / (2π K_E).")]),
                ("ISIL (yaklaşık%s)" % ("; dış rotor: üst sınır" if (s.get("G") or {}).get("out") else ""), isil_satirlari(s))]

    def _kayipsiz(self): return any("kayıp tablosu yok" in u for u in (self.ana.s.get("uyari") or []))

    def doldur(self):
        a = self.ana; A, s, E, t = a.A, a.s, a.E, a.t
        self.kosul.setText("Analiz koşulu: %s (%s), %s V, anma %s W / %s rpm, %s C.   Hesap süresi %s s."
                           % (A["yuk"], str(A["kontrol"]).split(" (")[0], sy(float(A["V"])), sy(float(A["Pr"])), sy(float(A["nr"]), 0), sy(float(A["Top"]), 0), sy(s.get("_sure", 0), 1)))
        while self.ozet.count():
            w = self.ozet.takeAt(0).widget(); w and w.deleteLater()
        for ad, d, b in (("Devir", sy(s["n"], 0), "rpm"), ("Mil momenti", sy(s["T"], 3), "Nm"), ("Verim", sy(s["eff"], 1), "%"),
                         ("Batarya akımı", sy(s["Idc"], 2), "A"), ("Çıkış gücü", sy(s["Pout"], 0), "W"), ("K_v", sy(E["Kv"], 1), "rpm/V")):
            k = Kart(None); l1 = QLabel(ad.upper()); l1.setObjectName("kart_baslik"); k.v.addWidget(l1)
            k.v.addWidget(QLabel("<span style='font-size:19pt; font-weight:700'>%s</span> <span style='color:%s'>%s</span>" % (d, t["soluk"], b))); self.ozet.addWidget(k)
        say = {d: sum(1 for x in a.D if x[0] == d) for d in ("HATA", "UYARI", "İYİ")}
        ilk = [x for x in a.D if x[0] in ("HATA", "UYARI")][:4]
        sat = "<b>%s %d HATA &nbsp; %s %d UYARI &nbsp; %s %d İYİ</b>" % ("✖", say["HATA"], "▲", say["UYARI"], "✔", say["İYİ"])
        sat += "".join("<br><span style='color:%s'><b>%s %s</b></span> &nbsp; <b>%s:</b> %s" % (t[TM.DURUM[d][1]], TM.DURUM[d][0], d, b, y) for d, b, y in ilk)
        if say["HATA"] + say["UYARI"] > len(ilk): sat += "<br>… ayrıntı: <i>Sorunlar ve seçenekler</i> sayfası."
        self.durum_l.setText(sat)
        self.sekme.clear(); sak = a.sakli; sak_tab = dict(self._sakli_tablo()) if sak else {}
        for ad, satirlar in self.tablolar():
            bas = ["Büyüklük", "Değer", "Birim"] + (["Saklanan"] if sak else []) + ["Açıklama"]
            rows = []; soluk = set()
            for i, (b, d, br, n) in enumerate(satirlar):
                if d is None: soluk.add(i); rows.append([b + "  ⓘ", "—", br] + ([""] if sak else []) + [n or "Yeni hesapta henüz yok (alan çözümüne bağlı; sonraki sürüm)."]); continue
                ds = sy(d, 4 if isinstance(d, float) and abs(d) < 0.01 else 3 if isinstance(d, float) and abs(d) < 10 else 1 if isinstance(d, float) and abs(d) < 1000 else 0)
                sv = ""
                if sak:
                    x = dict((r[0], r[1]) for r in sak_tab.get(ad, []))
                    v0 = x.get(b); sv = sy(v0, 4) if v0 is not None else ""
                    if isinstance(v0, float) and isinstance(d, float) and v0: sv += "  (%+.1f%%)" % ((d / v0 - 1) * 100)
                rows.append([b, ds, br] + ([sv] if sak else []) + [n])
            self.sekme.addTab(tablo(bas, rows, t, kalin=1, soluk_satir=lambda i, S=soluk: i in S), ad)

    def _sakli_tablo(self):
        a = self.ana; eski = (a.A, a.s, a.E); a.A, a.s, a.E = a.sakli["A"], a.sakli["s"], a.sakli["E"]
        try: return self.tablolar()
        finally: a.A, a.s, a.E = eski

    def kopyala(self):
        tw = self.sekme.currentWidget()
        if not tw: return
        m = ["\t".join(tw.horizontalHeaderItem(j).text() for j in range(tw.columnCount()))]
        for i in range(tw.rowCount()): m.append("\t".join(tw.item(i, j).text() if tw.item(i, j) else "" for j in range(tw.columnCount())))
        QGuiApplication.clipboard().setText("\n".join(m)); self.ana.bildir("Tablo panoya kopyalandı.")


class SorunSayfasi(SonucTabani):
    BASLIK = "Sorunlar ve seçenekler"
    ACIKLAMA = "Bütün denetimler. Her satırda durum simgesi ve adı yazılıdır: ✖ HATA = motor böyle çalışmaz, ▲ UYARI = bakılması gerekir, ✔ İYİ, ● BİLGİ."
    ONERI = {"Tel oluk ağzından geçer mi": "Daha ince tel ve daha çok damar kullan ya da oluk ağzını (b₀) genişlet.",
             "Çalışma devri": "Devir düşükse diş başına turu azalt (K_E düşer); yüksekse artır. Gerilim de devri doğrudan değiştirir.",
             "Akım yoğunluğu": "Daha kalın tel ya da daha çok damar (oluk doluluğu izin verirse), daha iyi soğutma ya da daha uzun paket.",
             "Diş akı yoğunluğu": "Dişi genişlet ya da mıknatısı incelt / kaplamayı azalt.", "Stator boyunduruk akı yoğunluğu": "Stator boyunduruğunu kalınlaştır.",
             "Rotor kabı akı yoğunluğu": "Rotor kabını kalınlaştır ya da çelik halka ekle.", "Mıknatıs / hava aralığı oranı": "Mıknatısı kalınlaştır ya da hava aralığını küçült.",
             "Mıknatıs sıcaklık sınıfı": "Daha yüksek sıcaklık sınıfı (SH, UH, EH) seç.", "Verim": "Kayıp dağılımına bak (Grafikler): bakır kaybı büyükse tel kesitini artır.",
             "Endüktans": "Doymuş motorlarda devir ve akım FEMM ile doğrulanmalı."}

    def kur(self):
        self.tw_yer = QVBoxLayout(); self.iv.addLayout(self.tw_yer, 1)

    def doldur(self):
        a = self.ana; t = a.t
        while self.tw_yer.count():
            w = self.tw_yer.takeAt(0).widget(); w and w.deleteLater()
        sira = {"HATA": 0, "UYARI": 1, "BİLGİ": 2, "İYİ": 3}
        D = sorted(a.D + [("UYARI", b, m) for b, m in a.kapsam_uyari], key=lambda x: sira.get(x[0], 9))
        rows = [["%s %s" % (TM.DURUM.get(d, ("●",))[0], d), b, m, self.ONERI.get(b, "") if d in ("UYARI", "HATA") else ""] for d, b, m in D]
        tw = tablo(["Durum", "Denetim", "Açıklama", "Ne yapılabilir"], rows, t, kalin=0); tw.setWordWrap(True)
        for i, (d, _, _) in enumerate(D):
            it = tw.item(i, 0); it.setForeground(QColor(t[TM.DURUM.get(d, ("", "soluk"))[1]])); f = it.font(); f.setBold(True); it.setFont(f)
            it.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        tw.resizeRowsToContents(); self.tw_yer.addWidget(tw)


class GrafikSayfasi(SonucTabani):
    BASLIK = "Grafikler"
    ACIKLAMA = "Her grafikte çizgiler hem çizgi tipiyle hem yazıyla ayrılır. '▦ Sayısal tablo' grafiğin sayılarını gösterir, CSV olarak kaydedilebilir."

    def kur(self):
        self.sekme = QTabWidget(); self.iv.addWidget(self.sekme, 1)

    PERF = "Performans (0 devirden boşta devre)"
    HIZ = "Hıza göre (yük taraması)"

    def doldur(self):
        import grafikler as GR
        a = self.ana; s = a.s; t = a.t; i0 = self.sekme.currentIndex(); ad0 = self.sekme.tabText(i0) if i0 >= 0 else ""
        self.sekme.clear(); d = s["dalga"]; self.perf_w = None
        if GR.var_mi(s):
            ucg = CK.ucgen_mi(a.A)
            for fn, ad, dosya in ((lambda: GR.emk(s, ucg), "Zıt EMK dalgası", "zit_emk"), (lambda: GR.aki(s), "Akı halkalanması", "aki_halkalanmasi"),
                                  (lambda: GR.hava_araligi(s), "Hava aralığı akı yoğunluğu", "hava_araligi_B"),
                                  (lambda: GR.dis_boyunduruk(s), "Diş ve boyunduruk akı yoğunluğu", "dis_boyunduruk_B")):
                try:
                    c, v = fn(); self.sekme.addTab(GrafikKutusu(t, c, v, dosya), ad)
                except Exception as e:
                    self.sekme.addTab(ipucu("✖ Bu grafik çizilemedi: %s" % e), ad)
        def akim(f, t):
            ax = f.add_subplot(1, 1, 1); th = [x[0] for x in d]
            for j, (ad, st, mk) in enumerate((("A", "-", "o"), ("B", "--", "s"), ("C", ":", "^"))):
                y = [x[1 + j] for x in d]; ax.plot(th, y, st, color=t["vurgu"] if j == 0 else t["yazi"], lw=1.8, marker=mk, ms=3, markevery=(j * 4, 12), label="Faz %s (A)" % ad)
                k = int(len(th) * (0.1 + 0.3 * j)); ax.annotate(ad, (th[k], y[k]), xytext=(5, 5), textcoords="offset points", color=t["yazi"], fontweight="bold")
            eksen_suz(ax, t, "Sargı akımları (çalışma noktası, %s rpm)" % sy(s["n"], 0), "Elektriksel açı (derece)", "Akım (A)"); lejant(ax, t, loc="upper right")
        def akim_v(): return (["Açı (el. derece)", "i_A (A)", "i_B (A)", "i_C (A)"], [[float(x[0]), float(x[1]), float(x[2]), float(x[3])] for x in d])
        self.sekme.addTab(GrafikKutusu(t, akim, akim_v, "akim_dalgasi"), "Akım dalgası")
        def mom(f, t):
            ax = f.add_subplot(1, 1, 1); th = [x[0] for x in d]; T = [x[4] for x in d]
            ax.plot(th, T, "-", color=t["vurgu"], lw=1.8, label="Elektromanyetik moment (Nm)"); ort = sum(T) / len(T)
            ax.axhline(ort, color=t["yazi"], ls="--", lw=1.2, label="_ort")
            ax.annotate("ortalama %s Nm" % sy(ort, 3), (0.99, ort), xycoords=("axes fraction", "data"), xytext=(0, 4), textcoords="offset points", ha="right",
                        color=t["yazi"], fontsize=8, fontweight="bold")
            eksen_suz(ax, t, "Moment dalgası (çalışma noktası)", "Elektriksel açı (derece)", "Moment (Nm)"); lejant(ax, t, loc="lower right")
        self.sekme.addTab(GrafikKutusu(t, mom, lambda: (["Açı (el. derece)", "Moment (Nm)"], [[float(x[0]), float(x[4])] for x in d]), "moment_dalgasi"), "Moment dalgası")
        def kayip(f, t):
            ax = f.add_subplot(1, 1, 1); ad = ["Bakır", "Demir", "Sürtünme + rüzgâr", "Diyot"]; v = [s["Pcu"], s["Pfe"], s["Pfw"], s["Pdi"]]; tar = ["///", "...", "xx", "\\\\"]
            for i, (x, h) in enumerate(zip(v, tar)):
                ax.barh(i, x, color=t["panel2"], edgecolor=t["yazi"], hatch=h); ax.text(x, i, "  %s W" % sy(x, 1), va="center", color=t["yazi"])
            ax.set_yticks(range(4)); ax.set_yticklabels(ad); ax.invert_yaxis(); eksen_suz(ax, t, "Kayıplar (çalışma noktası)", "W", "")
            ax.set_xlim(right=max(v) * 1.3 + 1e-9)
        self.sekme.addTab(GrafikKutusu(t, kayip, lambda: (["Kayıp", "W"], [["Bakır", s["Pcu"]], ["Demir", s["Pfe"]], ["Sürtünme + rüzgâr", s["Pfw"]], ["Diyot", s["Pdi"]]]), "kayiplar"), "Kayıplar")
        self.perf_w = QWidget(); QVBoxLayout(self.perf_w).setContentsMargins(0, 0, 0, 0); self.sekme.addTab(self.perf_w, self.PERF); self.perf_yenile()
        self.sekme.addTab(self._hiz_sekmesi(), self.HIZ)
        if GR.isil_var(s):
            try:
                c, v = GR.isil(a.A, s); self.sekme.addTab(GrafikKutusu(t, c, v, "isil"), "Isıl")
            except Exception as e: self.sekme.addTab(ipucu("✖ Isıl grafik çizilemedi: %s" % e), "Isıl")
        else:
            self.sekme.addTab(ipucu("● Isıl model kapalı ya da çalışmadı: %s" % ((s.get("isil") or {}).get("hata") or "sonuç yok.")), "Isıl (kapalı)")
        self.sekme_sec(ad0)

    def sekme_sec(self, ad):
        for i in range(self.sekme.count()):
            if self.sekme.tabText(i) == ad: self.sekme.setCurrentIndex(i); return True
        return False

    def perf_yenile(self):
        """yalnız performans sekmesinin içini yeniden kurar (tarama bitince bütün sekmeler yeniden çizilmesin)"""
        from PySide6.QtWidgets import QSpinBox
        import grafikler as GR
        w = getattr(self, "perf_w", None)
        if w is None: return
        try: v = w.layout()
        except RuntimeError: return
        while v.count():
            it = v.takeAt(0); x = it.widget()
            if x: x.deleteLater()
            elif it.layout():
                L = it.layout()
                while L.count(): y = L.takeAt(0).widget(); y and y.deleteLater()
        a = self.ana; t = a.t
        v.addWidget(ipucu("Tam gerilimde her devir için 6 adımlı sürüş benzetimi: kilitli rotordan (0 rpm) boşta devre kadar moment, akım, verim, çıkış gücü ve kayıplar "
                          "(eski programın 'performans' grafikleri). Alan çözümü bir kez yapılır; hesap ayrı süreçte, 30 noktada yaklaşık 5-10 s (çalışma noktası endüktansı da bir kez hesaplanır). "
                          "Her hesaptan sonra kendiliğinden yenilenir. ★ = çalışma noktası."))
        h = QHBoxLayout(); h.addWidget(QLabel("Nokta sayısı (10-80)")); self.sp_pn = QSpinBox(); self.sp_pn.setRange(10, 80); self.sp_pn.setValue(a.perf_n); h.addWidget(self.sp_pn)
        b = QPushButton("▶  Yeniden tara"); b.clicked.connect(lambda: a.performans_taramasi(self.sp_pn.value())); h.addWidget(b)
        self.pp = QProgressBar(); self.pp.setFixedWidth(160); self.pp.setRange(0, 0); h.addWidget(self.pp); self.pl = QLabel(); h.addWidget(self.pl)
        calisiyor = a.perfci.calisiyor(); self.pp.setVisible(calisiyor); self.pl.setText("⏳ hesaplanıyor…" if calisiyor else "")
        h.addStretch(1); v.addLayout(h)
        P = a.perf_gecerli()
        if P and P.get("noktalar"):
            c, vv = GR.performans(a.s, P); v.addWidget(GrafikKutusu(t, c, vv, "performans"), 1); return
        if P and P.get("hatalar"):
            v.addWidget(ipucu("✖ Performans taraması: %s" % P["hatalar"][0])); v.addStretch(1); return
        v.addWidget(ipucu("● Tarama sürüyor; bitince grafikler burada görünür." if calisiyor else "● Henüz tarama yok: '▶ Yeniden tara'ya bas.")); v.addStretch(1)

    def perf_ilerledi(self, sn):
        try:
            if getattr(self, "pl", None): self.pp.show(); self.pl.setText("⏳ %s s geçti" % sy(sn, 0))
        except RuntimeError: pass

    def _hiz_sekmesi(self):
        from PySide6.QtWidgets import QSpinBox, QDoubleSpinBox
        a = self.ana; t = a.t; w = QWidget(); v = QVBoxLayout(w)
        v.addWidget(ipucu("Yük momenti, anma momentinin seçtiğin yüzdeleri arasında eşit adımlarla değiştirilir (sabit moment yükü, tam gerilim). "
                          "Alan çözümü bir kez yapılır; nokta başına yaklaşık 1 s. Sonuç: devir - moment - akım - verim eğrileri; en yüksek verim noktası ★ ile işaretli."))
        n0, az0, cok0 = a.egri_ayar
        h = QHBoxLayout(); h.addWidget(QLabel("Nokta sayısı")); self.sp_n = QSpinBox(); self.sp_n.setRange(7, 60); self.sp_n.setValue(n0); h.addWidget(self.sp_n)
        h.addWidget(QLabel("  Yük: % en az")); self.sp_az = QDoubleSpinBox(); self.sp_az.setRange(1, 500); self.sp_az.setDecimals(0); self.sp_az.setValue(az0); h.addWidget(self.sp_az)
        h.addWidget(QLabel("% en çok")); self.sp_cok = QDoubleSpinBox(); self.sp_cok.setRange(2, 1000); self.sp_cok.setDecimals(0); self.sp_cok.setValue(cok0); h.addWidget(self.sp_cok)
        b = QPushButton("▶  Devir taramasını başlat"); b.setObjectName("birincil")
        b.clicked.connect(lambda: a.devir_taramasi(self.sp_n.value(), self.sp_az.value(), max(self.sp_cok.value(), self.sp_az.value() + 1))); h.addWidget(b)
        self.tp = QProgressBar(); self.tp.setFixedWidth(200); self.tp.hide(); h.addWidget(self.tp); self.tl = QLabel(); h.addWidget(self.tl); h.addStretch(1); v.addLayout(h)
        if a.tarayici.calisiyor(): self.tarama_ilerledi(0, n0)
        eg = [x for x in (a.egri or []) if x and "n" in x]
        if eg:
            im = max(range(len(eg)), key=lambda i: eg[i]["eff"]); e = eg[im]
            yazi = "★ en yüksek verim: %%%s , %s rpm (%s Nm, %s A)" % (sy(e["eff"], 1), sy(e["n"], 0), sy(e["T"], 3), sy(e["Idc"], 2))
            l = QLabel(yazi); l.setStyleSheet("font-weight:700;"); v.addWidget(l)
            def ciz(f, t):
                ax = f.add_subplot(1, 2, 1); n = [x["n"] for x in eg]
                ax.plot(n, [x["T"] for x in eg], "-o", ms=3, color=t["vurgu"], lw=1.8, label="Moment (Nm)")
                eksen_suz(ax, t, "Moment (düz, sol eksen) ve akım (kesik, sağ eksen)", "Devir (rpm)", "Moment (Nm)")
                axb = ax.twinx(); axb.plot(n, [x["Idc"] for x in eg], "--s", ms=3, color=t["yazi"], lw=1.5, label="Batarya akımı (A)")
                axb.set_ylabel("Batarya akımı (A)", color=t["soluk"]); axb.tick_params(colors=t["soluk"], labelsize=8)
                for sp in axb.spines.values(): sp.set_color(t["kenar"])
                h1, l1 = ax.get_legend_handles_labels(); h2, l2 = axb.get_legend_handles_labels()
                lg = axb.legend(h1 + h2, l1 + l2, fontsize=8, frameon=False, loc="upper right")
                for x in lg.get_texts(): x.set_color(t["yazi"])
                ax2 = f.add_subplot(1, 2, 2)
                ax2.plot(n, [x["eff"] for x in eg], "-o", ms=3, color=t["vurgu"], lw=1.8, label="Verim (%)")
                ax2b = ax2.twinx(); ax2b.plot(n, [x["Pout"] for x in eg], ":^", ms=3, color=t["yazi"], lw=1.5, label="Çıkış gücü (W)")
                ax2b.set_ylabel("Çıkış gücü (W)", color=t["soluk"]); ax2b.tick_params(colors=t["soluk"], labelsize=8)
                for sp in ax2b.spines.values(): sp.set_color(t["kenar"])
                ax2.plot([e["n"]], [e["eff"]], "*", ms=16, color=t["uyari"], mec=t["yazi"], label="_en")
                ax2.annotate("★ en yüksek verim\n%%%s , %s rpm" % (sy(e["eff"], 1), sy(e["n"], 0)), (e["n"], e["eff"]), xytext=(0, -34), textcoords="offset points",
                             ha="center", color=t["yazi"], fontsize=8, fontweight="bold", arrowprops=dict(arrowstyle="->", color=t["yazi"]))
                eksen_suz(ax2, t, "Verim (düz, sol eksen) ve çıkış gücü (noktalı, sağ eksen)", "Devir (rpm)", "Verim (%)")
                h1, l1 = ax2.get_legend_handles_labels(); h2, l2 = ax2b.get_legend_handles_labels()
                lg = ax2b.legend(h1 + h2, l1 + l2, fontsize=8, frameon=False, loc="lower left")
                for x in lg.get_texts(): x.set_color(t["yazi"])
            veri = lambda: (["Devir (rpm)", "Moment (Nm)", "Batarya akımı (A)", "Etkin akım (A)", "Çıkış gücü (W)", "Giriş gücü (W)", "Verim (%)", "Bakır kaybı (W)", "Demir kaybı (W)", "En yüksek verim"],
                            [[x["n"], x["T"], x["Idc"], x["Irms"], x["Pout"], x["Pin"], x["eff"], x["Pcu"], x["Pfe"], "★ en yüksek verim" if i == im else ""] for i, x in enumerate(eg)])
            v.addWidget(GrafikKutusu(t, ciz, veri, "devir_egrisi"), 1)
        else: v.addStretch(1)
        return w

    def tarama_ilerledi(self, sn, n):
        if hasattr(self, "tp"):
            try:
                self.tp.show(); self.tp.setRange(0, 0); self.tl.setText("⏳ %s s geçti (yaklaşık %d s sürer)" % (sy(sn, 0), n + 6))
            except RuntimeError: pass


class AdimSayfasi(SonucTabani):
    BASLIK = "Hesap adımları (sayılarla)"
    ACIKLAMA = "Yeni hesabın sırası ve bu tasarımdaki ara sonuçlar."

    def kur(self):
        self.tb = QTextBrowser(); self.tb.setOpenExternalLinks(True); self.iv.addWidget(self.tb, 1)

    def doldur(self):
        a = self.ana; A, s, E = a.A, a.s, a.E; G, W = s["G"], s["W"]; ucg = CK.ucgen_mi(A)
        sig = W["sigma"]; nref = float(A.get("nref") or A["nr"])
        h = []
        def adim(no, bas, sat): h.append("<h3>%d. %s</h3><table cellspacing=4>%s</table>" % (no, bas, "".join("<tr><td>%s</td><td>&nbsp;=&nbsp;<b>%s</b></td></tr>" % x for x in sat)))
        adim(1, "Geometri (geo.py)", [("Hava aralığı yarıçapı r_s", "%s mm" % sy(G["rs"])), ("Oluk dibi yarıçapı r₂ = r_s ± (h₀ + h₁ + h₂)", "%s mm" % sy(G["r2"])),
                                      ("Boyunduruk kalınlığı h_y", "%s mm" % sy(G["hy"])), ("Oluk genişliği b₁ / b₂", "%s / %s mm" % (sy(G["Bs1"]), sy(G["Bs2"]))),
                                      ("Diş genişliği üst / alt", "%s / %s mm" % (sy(G["wt1"]), sy(G["wt2"]))), ("Hava aralığı g", "%s mm" % sy(G["g"]))])
        adim(2, "Sargı ve direnç (geo.py)", [("Dizilim (yıldız-oluk yöntemi)", W["dizilim"]), ("Diş başına tur N_c = z_s / 2", "%d" % W["Nc"]),
                                             ("Faz başına seri tur N_ph = N_c Q / (3 par)", sy(W["Nph"], 0)), ("Sargı katsayısı k_w = k_d k_p", "%s x %s = %s" % (sy(W["kd"], 4), sy(W["kp"], 4), sy(W["kw"], 4))),
                                             ("Yarım tur boyu l_h", "%s mm" % sy(W["lh"], 2)), ("Tel kesiti a_w = n_damar π d² / 4", "%s mm²" % sy(W["aw"], 4)),
                                             ("R₂₀ = N_ph 2 l_h / (σ a_w)", "%s x 2 x %s / (%s x %s) / 1000 = %s Ω" % (sy(W["Nph"], 0), sy(W["lh"], 2), sy(sig, 1), sy(W["aw"], 4), sy(W["R20"], 5))),
                                             ("R₁ = R₂₀ (1 + α (T_op - 20))", "%s Ω" % sy(W["R1"], 5))])
        mz = s["malzeme"]
        adim(3, "Malzemeler (malzeme.py, kaynaklı katalog)", [("Stator sacı", mz["sac"]), ("Rotor", mz["rotor"]), ("Mıknatıs", mz["miknatis"]), ("Halka", mz["halka"] or "(yok)")])
        adim(4, "Yüksüz manyetik çözüm (devre.py: kaynak + diş ağı + rotor halka ağı)", [("Zıt EMK sabiti K_E (hat-hat)", "%s Vs/rad" % sy(s["KE"], 5)),
                                                                                         ("Diş (en dar kesit) / stator boyunduruk / rotor kabı B (tepe)", "%s / %s / %s T" % (sy(CK.B_tepe(s, "Bt")[0], 3), sy(CK.B_tepe(s, "Bsy")[0], 3), sy(s["Bry"], 3))),
                                                                                         ("Diş / boyunduruk, eşdeğer devre (ortalama gövde genişliği)", "%s / %s T" % (sy(s["Bt"], 3), sy(s["Bsy"], 3))),
                                                                                         ("Eğiklik", "%s oluk adımı" % sy(float(A.get("egiklik") or 0)))])
        adim(5, "Endüktans (motor.enduktans_sec: %s)" % (s.get("L_model") or "doymamış"),
             [("Benzetimde faz endüktansı L_s = L - M", "%s µH" % sy(s["Ls"] * 1e6, 2))]
             + ([("Çalışma noktası: a +I, b −I; (Δλ_a − Δλ_b) / (2 I), 12 rotor açısı ortalaması", "%s µH" % sy(s["Ls_calisma"] * 1e6, 2)),
                 ("Doymamış (doğrusal) değer, karşılaştırma", "%s µH" % sy(s["Ls_dogrusal"] * 1e6, 2))] if s.get("Ls_calisma") is not None else []))
        adim(6, "6 adımlı sürüş benzetimi ve çalışma noktası (surus.py)", [("Bağlantı", "üçgen" if ucg else "yıldız"), ("Bara gerilimi", "%s V" % sy(float(A["V"]))),
                                                                            ("Boşta devir n₀", "%s rpm" % sy(s["n0"], 0)), ("Çalışma devri n (mil momenti = yük momenti)", "%s rpm" % sy(s["n"], 0)),
                                                                            ("Mil momenti", "%s Nm" % sy(s["T"], 4)), ("Etkin sargı akımı / DC akım", "%s / %s A" % (sy(s["Irms"], 3), sy(s["Idc"], 3)))])
        adim(7, "Kayıplar (kayip.py)", [("Bakır P_cu = 3 I² R₁", "3 x %s² x %s = %s W" % (sy(s["Irms"], 3), sy(s["R1"], 5), sy(s["Pcu"], 2))),
                                        ("Demir P_fe (katalog tablosu, diş + boyunduruk B dalgaları) x k_ü = %s" % sy(s.get("k_uretim", 1.0), 2), "%s W" % sy(s["Pfe"], 2)),
                                        ("Sürtünme + rüzgâr = P_s (n/n_ref) + P_r (n/n_ref)³", "%s (%s/%s) + %s (%s/%s)³ = %s W" % (sy(float(A.get("Psurt") or 0)), sy(s["n"], 0), sy(nref, 0), sy(float(A.get("Pruz") or 0)), sy(s["n"], 0), sy(nref, 0), sy(s["Pfw"], 2))),
                                        ("Diyot", "%s W" % sy(s["Pdi"], 2))])
        adim(8, "Güç ve verim", [("P_çıkış = T ω", "%s x %s = %s W" % (sy(s["T"], 4), sy(s["n"] * 2 * math.pi / 60, 2), sy(s["Pout"], 1))), ("P_giriş = V I_dc", "%s W" % sy(s["Pin"], 1)),
                                 ("Verim = P_çıkış / P_giriş", "%%%s" % sy(s["eff"], 2))])
        I = s.get("isil") or {}
        if I and not I.get("hata"):
            adim(9, "Isıl model (isil.py, yaklaşık)", [("Toplam ısı", "%s W" % sy(s["Pcu"] + s["Pfe"] + s["Pfw"], 1)), ("h (dış yüzey)", "%s W/(m² K)" % sy(I["h"], 1)),
                                                    ("R_taşınım / R_geçiş / R_astar", "%s / %s / %s K/W" % (sy(I["R_tasinim"], 3), _aralik(I["R_gecis"], 3), sy(I["R_astar"], 4))),
                                                    ("Sargı (kararlı)", "%s C" % _aralik(I["T_sargi"], sicaklik=True))])
        self.tb.setHtml("".join(h))


class FormulSayfasi(SonucTabani):
    BASLIK = "Formüller"
    ACIKLAMA = "Yeni hesabın yöntemleri (v4). Eski programın (v3.17) manyetik devre formülleri bu sürümde kullanılmıyor."
    METIN = """
<h3>Geometri ve sargı</h3><p>r₁ = r_s ± (h₀ + h₁), r₂ = r₁ ± h₂. Oluk tipleri: 1/2 paralel diş (b = 2πr/Q − b_d), 3 paralel oluk, 4 yamuk (b₁, b₂ verilir).
Sargı yıldız-oluk yöntemiyle kurulur; k_w = k_d k_p. N_ph = N_c Q / (3 par). R₂₀ = N_ph · 2 l_h / (σ a_w), l_h = L + ortalama diş + π (c/2 + astar). R₁ = R₂₀ (1 + 0,00393 (T − 20)).</p>
<h3>Mıknatıs akısı (kaynak.py)</h3><p>Mıknatısların hava aralığına verdiği akı, karşılıklılık ilkesiyle ve log-kutupsal küçük alan çözümleriyle bulunur (ideal demirde FEMM ile ±%1).</p>
<h3>Doyma (ag.py, halka.py, devre.py)</h3><p>Stator dişleri konik parçalı bir ağla (gövde, kanatlar, dirsek, sızıntı, oluk ağzı kaçağı), rotor kabı mıknatıs başına bir halka ağıyla çözülür.
Malzeme eğrisi katalog B-H verisidir; katalog üstünde doymaya yaklaşma yasasıyla uzatılır (malzeme sayfasında ayrı çizgiyle gösterilir). Sonuç: faz akı bağlantısı dalgası λ(θ) ve K_E.
Eğiklik: her harmonik eğiklik katsayısıyla çarpılır (akı bağlantısının kayan ortalaması).</p>
<h3>Endüktans (agiz.py, enduktans.py)</h3><p>Oluk ağzı, omuz ve oluk gövdesi geçirgenliklerinden doğrusal (doymamış) faz endüktansı; benzetimde L_s = L − M.</p>
<h3>Sürüş (surus.py)</h3><p>6 adımlı (120 derece) sürücü zaman benzetimi: yıldız eşdeğeri, serbest geçiş diyotları, transistör ve diyot düşümleri, ilerletme açısı.
Çalışma noktası: tam gerilimde mil momenti = yük momenti olan devir (kiriş yöntemi).</p>
<h3>Kayıplar (kayip.py)</h3><p>Bakır: 3 I² R₁. Demir: katalog kayıp tablosundan (frekansta komşu iki sütun arasında P = a f + b f²; dalga için dinamik kısım (dB/dt)² oranıyla), diş parçaları ve stator boyunduruğu için; üretim katsayısı 1.
Sonuç, üretim katsayısı k_ü ile çarpılır (katalog kaybı düz, gerilimsiz Epstein şeridinde ölçülür; kesilmiş, istiflenmiş pakette kayıp daha yüksektir; 1 = salt katalog, varsayılan 1,5).
Sürtünme ve rüzgâr: P_s (n/n_ref) + P_r (n/n_ref)³. Rotor (mıknatıs, kap) kayıpları bu sürümde yok.</p>
<h3>Doğrulama</h3><p>@DOGRULAMA@</p>"""

    def kur(self):
        import isil
        ek = "<h3>Isıl model (yaklaşık; isil.py)</h3><p>Düğümler: sargı → stator demiri → dış yüzey → ortam. T_yüzey = T_ortam + (P_cu + P_fe + P_fw) R_taşınım; " \
             "T_demir = T_yüzey + (P_cu + P_fe) R_geçiş; T_sargı = T_demir + P_cu R_astar. R_astar = t / (k A), A = Q x oluk çevresi x L. " \
             "Isıl model açıkken sargı direnci hesaplanan sargı sıcaklığında alınır (0,5 C'ye kadar yinelenir; 400 C üstünde denge yok sayılır). Kaynaklar:</p><ul>" + "".join("<li><b>%s</b>: %s</li>" % x for x in isil.KAYNAKLAR) + "</ul>"
        import boyutlandir, html
        ek += "<h3>Sihirbazın başlangıç ölçüleri (boyutlandir.py)</h3><pre style='white-space:pre-wrap'>%s</pre>" % html.escape(boyutlandir.__doc__.strip())
        import dogruluk
        dg = "%d motorluk FEMM kıyası: %s (Doğrulama: FEMM ile kıyas sayfası). Tezgâhta ölçülmüş motorla karşılaştırma: Örnek motorlar sayfası." % (dogruluk.motor_sayisi(), dogruluk.cumle())
        self.tb = QTextBrowser(); self.tb.setHtml(self.METIN.replace("@DOGRULAMA@", dg) + ek); self.iv.addWidget(self.tb, 1)

    def goster(self):
        self.bos.hide(); self.icerik.show()


class FoySayfasi(SonucTabani):
    BASLIK = "Tasarım föyü"
    ACIKLAMA = "Tasarımın tek sayfalık özeti (eski programın föy bölümleri). HTML rapor ve diğer çıktılar: Dışa aktar sayfası."

    def kur(self):
        h = QHBoxLayout(); b = QPushButton("HTML rapor kaydet…"); b.setObjectName("birincil"); b.clicked.connect(lambda: self.ana.disa("rapor")); h.addWidget(b)
        c = QPushButton("Föyü panoya kopyala"); c.clicked.connect(self.kopyala); h.addWidget(c); d = QPushButton("CSV kaydet"); d.clicked.connect(self.csv); h.addWidget(d); h.addStretch(1)
        self.iv.addLayout(h); self.tb = QTextBrowser(); self.iv.addWidget(self.tb, 1)

    def satirlar(self):
        a = self.ana; return CK.foy(a.A, a.s, a.E, a.femm_satirlari())

    def doldur(self):
        a = self.ana; t = a.t; h = ["<p><b>Sargı talimatı:</b> %s</p>" % CK.sargi_talimati(a.A, a.s)]
        for bol, sat in self.satirlar():
            h.append("<h3 style='margin-bottom:2px'>%s</h3><table width='100%%' cellspacing=0 cellpadding=3>" % bol)
            for x, d, b in sat: h.append("<tr><td width='55%%' style='border-bottom:1px solid %s'>%s</td><td style='border-bottom:1px solid %s'><b>%s</b> %s</td></tr>" % (t["izgara"], x, t["izgara"], d if d is not None else "—", b))
            h.append("</table>")
        self.tb.setHtml("".join(h))

    def kopyala(self):
        m = []
        for bol, sat in self.satirlar(): m.append(bol); m += ["%s\t%s\t%s" % (x, d if d is not None else "—", b) for x, d, b in sat]
        QGuiApplication.clipboard().setText("\n".join(m)); self.ana.bildir("Föy panoya kopyalandı.")

    def csv(self):
        csv_kaydet(self, ["Bölüm", "Büyüklük", "Değer", "Birim"], [[bol, x, d if d is not None else "", b] for bol, sat in self.satirlar() for x, d, b in sat], "tasarim_foyu.csv")
