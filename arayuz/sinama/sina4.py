# Arayüz sınaması 4 (ekransız): yeni grafik sekmeleri (zıt EMK, akı, hava aralığı B, diş/boyunduruk B, performans 0 devirden boşta devre, ısıl),
# her grafikte değer okuma + sayısal tablo + CSV, sonuç tablolarındaki mıknatıs satırları, denetimdeki "Mıknatıs zayıflama", föy ve HTML rapor,
# Doğrulama sayfasının endüktans açıklaması + neden sütunu, FEMM sayfasının Program sütunu (FEMM çalıştırılmaz: kayıtlı biçimde örnek sonuç).
import os, sys, time, json, glob, re
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, KOK); sys.path.insert(0, os.path.join(KOK, "sinama"))
os.environ["APPDATA"] = os.path.join(KOK, "sinama", "appdata")
from sina import bekle, hesap_bekle
from PySide6.QtWidgets import QApplication

if __name__ == "__main__":
    import multiprocessing as mp; mp.freeze_support(); app = QApplication(sys.argv)
    import ana as AN, ortak, grafikler as GR
    from PySide6.QtWidgets import QTableWidget, QLabel, QTabWidget
    from matplotlib.backend_bases import MouseEvent
    EK = os.path.join(KOK, "sinama", "ekran"); CI = os.path.join(KOK, "sinama", "cikti"); os.makedirs(EK, exist_ok=True); os.makedirs(CI, exist_ok=True); sonuc = []
    def kaydet(ad, ok, ne): sonuc.append((ad, "✔" if ok else "✖", str(ne).replace("|", "/"))); print(("✔ " if ok else "✖ ") + ad + ": " + str(ne), flush=True)
    def ekran(w, ad): app.processEvents(); w.grab().save(os.path.join(EK, ad + ".png"))
    T2 = json.load(open(glob.glob(os.path.join(KOK, "..", "hakem", "motorlar", "T2_*.json"))[0], encoding="utf-8"))
    A = dict(T2["A"]); A.update(_on_sicak=True, sicak="Hesapla (ısıl model)", hava_hizi=5.0, tfull=120.0)
    w = AN.Ana(A, koyu=True); w.resize(1400, 950); w.show(); hesap_bekle(w)
    kaydet("Hesap", w.s is not None and "dalgalar" in w.s, "T2 %s rpm, %s Nm" % (round(w.s["n"]), round(w.s["T"], 3)) if w.s else w.hatalar)
    # 1) grafik sekmeleri
    t0 = time.time()
    while (w.perfci.calisiyor() or w.perf_bekleyen) and time.time() - t0 < 90: bekle(0.3)
    kaydet("Performans taraması kendiliğinden (ayrı süreç)", bool(w.perf_gecerli()) and len(w.perf["noktalar"]) == 30, "%d nokta, %s s" % (len((w.perf or {}).get("noktalar") or []), round((w.perf or {}).get("_sure", 0), 1)))
    w.git("grafik"); gs = w.sayfa("grafik"); bekle(0.4)
    adlar = [gs.sekme.tabText(i) for i in range(gs.sekme.count())]
    beklenen = ["Zıt EMK dalgası", "Akı halkalanması", "Hava aralığı akı yoğunluğu", "Diş ve boyunduruk akı yoğunluğu", "Akım dalgası", "Moment dalgası", "Kayıplar",
                gs.PERF, gs.HIZ, "Isıl"]
    kaydet("Grafik sekmeleri", adlar == beklenen, " · ".join(adlar))
    oku = []; tablo_ok = []; csv_ok = []
    for i, ad in enumerate(adlar):
        gs.sekme.setCurrentIndex(i); bekle(0.25)
        kutular = gs.sekme.currentWidget().findChildren(ortak.GrafikKutusu) or ([gs.sekme.currentWidget()] if isinstance(gs.sekme.currentWidget(), ortak.GrafikKutusu) else [])
        for gk in kutular:
            cv = gk.cv; ax = cv.figure.axes[0]; bb = ax.bbox
            x, y = bb.x0 + bb.width * 0.45, bb.y0 + bb.height * {"Kayıplar": 0.8}.get(ad, 0.5)
            if ad == "Isıl":            # çubuk grafik: tıklama veriden, en uzun çubuğun ortasına (sıcaklıklar değişince sabit piksel çubuğu kaçırıyordu; 5. tur)
                cb_ = max((p_ for p_ in ax.patches if p_.get_width() > 0), key=lambda p_: p_.get_width())
                x, y = ax.transData.transform((cb_.get_x() + cb_.get_width() / 2, cb_.get_y() + cb_.get_height() / 2))
            cv.callbacks.process("motion_notify_event", MouseEvent("motion_notify_event", cv, x, y)); gecici = bool(gk.ok.gecici)
            cv.callbacks.process("button_press_event", MouseEvent("button_press_event", cv, x, y, button=1)); sab = bool(gk.ok.sabit)
            yazi = [a.get_text() for _, _, ar in gk.ok.sabit for a in ar if hasattr(a, "get_text")]
            cv.callbacks.process("button_press_event", MouseEvent("button_press_event", cv, x, y, button=1))
            oku.append((ad, gecici and sab and not gk.ok.sabit, (yazi or [""])[0].replace("\n", " ")[:70]))
            b, r = gk.veri(); tablo_ok.append((ad, len(r) > 3 and gk.tw.rowCount() == len(r) and gk.tw.columnCount() == len(b)))
            yol = ortak.csv_kaydet(None, b, r, yol=os.path.join(CI, "g4_%d.csv" % i)); csv_ok.append(len(open(yol, encoding="utf-8-sig").read().strip().splitlines()) == len(r) + 1)
            gk.td.setChecked(True); bekle(0.1)
        ekran(w, "g4_%02d_%s" % (i, re.sub(r"[^a-z0-9]+", "_", ad.lower().translate(str.maketrans("çğıöşüâ", "cgiosua")))))
        for gk in kutular: gk.td.setChecked(False)
    kaydet("Değer okuma (gez + tıkla sabitle + kaldır), her grafik", all(x[1] for x in oku) and len(oku) >= 9, "; ".join("%s: %s" % (a, "✔ " + y if o else "✖") for a, o, y in oku))
    kaydet("Sayısal tablo + CSV, her grafik", all(x[1] for x in tablo_ok) and all(csv_ok), "%d grafik; eksik: %s" % (len(tablo_ok), [a for a, o in tablo_ok if not o]))
    # 2) performans: çalışma noktası işareti, nokta sayısı
    gs.sekme_sec(gs.PERF); bekle(0.2); gk = gs.perf_w.findChildren(ortak.GrafikKutusu)[0]
    yildiz = sum(1 for a in gk.fig.axes for l in a.get_lines() if l.get_label() == "_calisma")
    yazi = sum(1 for a in gk.fig.axes for t in a.texts if "çalışma" in t.get_text())
    kaydet("Performans: 4 grafik, ★ çalışma noktası simge + yazı", len({a.get_position().bounds for a in gk.fig.axes}) == 4 and yildiz >= 3 and yazi >= 4, "%d eksen, %d ★, %d yazı" % (len(gk.fig.axes), yildiz, yazi))
    gs.sp_pn.setValue(12); w.performans_taramasi(gs.sp_pn.value()); t0 = time.time()
    while w.perfci.calisiyor() and time.time() - t0 < 60: bekle(0.2)
    bekle(0.4); gk = gs.perf_w.findChildren(ortak.GrafikKutusu)
    kaydet("Performans: nokta sayısı 12 seçildi", bool(gk) and len(w.perf["noktalar"]) == 12 and gs.sp_pn.value() == 12, "%d nokta" % len(w.perf["noktalar"]))
    ekran(w, "g4_perf12")
    # 3) sonuç tabloları: mıknatıs satırları
    w.git("sonuc"); ss = w.sayfa("sonuc"); bekle(0.3)
    i = [ss.sekme.tabText(k) for k in range(ss.sekme.count())].index("YÜKSÜZ"); ss.sekme.setCurrentIndex(i); tw = ss.sekme.currentWidget(); bekle(0.2)
    sat = {tw.item(r, 0).text(): (tw.item(r, 1).text(), tw.item(r, 2).text(), tw.item(r, tw.columnCount() - 1).text()) for r in range(tw.rowCount())}
    ist = ["Hava aralığı akı yoğunluğu", "Mıknatıs çalışma noktası", "Mıknatıs, çalışma akımında en düşük", "Mıknatıs, kilitli rotorda en düşük", "Mıknatıs dirsek değeri", "Mıknatıs için güvenli akım sınırı"]
    ok = all(k in sat and sat[k][0] not in ("", "—") and re.match(r"^-?[0-9]+(,[0-9]+)?$", sat[k][0]) and sat[k][2] for k in ist)
    kaydet("Sonuç tabloları: Bg, Bm, en düşük, dirsek, güvenli akım", ok, "; ".join("%s = %s %s" % (k, sat.get(k, ("YOK",))[0], sat.get(k, ("", ""))[1]) for k in ist))
    ekran(w, "g4_sonuc_yuksuz")
    # 4) denetim satırı
    w.git("rapor"); bekle(0.3); tw = w.sayfa("rapor").findChildren(QTableWidget)[0]
    mz = [(tw.item(r, 0).text(), tw.item(r, 1).text(), tw.item(r, 2).text()) for r in range(tw.rowCount()) if "Mıknatıs zayıflama" in tw.item(r, 1).text()]
    kaydet("Sorunlar: 'Mıknatıs zayıflama' satırı (simge + yazı)", bool(mz) and all(x[0][0] in "✔▲✖●" and len(x[0]) > 2 for x in mz), " | ".join("%s — %s" % (a, b) for a, b, _ in mz))
    ekran(w, "g4_sorunlar")
    # 5) föy ve rapor
    F = dict((b, s) for b, s in w.sayfa("foy").satirlar())
    mk = F.get("MIKNATIS ZAYIFLAMA (demanyetizasyon)") or []; ak = dict((a, d) for a, d, _ in F.get("AKI YOĞUNLUKLARI (yüksüz, tepe)") or [])
    kaydet("Föy: hava aralığı, Bm, mıknatıs zayıflama", len(mk) == 6 and ak.get("Hava aralığı (kutup ortası, stator yüzeyi)") not in (None, "—"),
           "Bg %s, Bm %s; %s" % (ak.get("Hava aralığı (kutup ortası, stator yüzeyi)"), ak.get("Mıknatıs çalışma noktası (yüzey ortalaması)"), "; ".join("%s %s" % (a, d) for a, d, _ in mk[:4])))
    w.git("foy"); bekle(0.3); ekran(w, "g4_foy")
    t0 = time.time(); yol = w.disa("rapor", os.path.join(CI, "T2_g4.html")); h = open(yol, encoding="utf-8").read()
    kaydet("HTML rapor: zıt EMK, hava aralığı, performans grafikleri + mıknatıs değerleri",
           all(x in h for x in ("<h2>Zıt EMK dalgası", "<h2>Hava aralığı akı yoğunluğu", "<h2>Performans (0 devirden", "MIKNATIS ZAYIFLAMA", "Dirsek değeri")) and h.count("data:image/png") >= 6,
           "%d resim, %d kB, %s s" % (h.count("data:image/png"), len(h) // 1024, round(time.time() - t0, 1)))
    # 6) ısıl kapalıyken
    w.girdi("_on_sicak", False, hemen=True); hesap_bekle(w); w.git("grafik"); bekle(0.3)
    adlar2 = [gs.sekme.tabText(i) for i in range(gs.sekme.count())]
    kaydet("Isıl model kapalıyken 'Isıl (kapalı)' sekmesi yazıyla", "Isıl (kapalı)" in adlar2 and "Isıl" not in adlar2, adlar2[-1])
    # 7) doğrulama sayfası
    w.git("femms"); bekle(0.3); d = w.sayfa("femms"); tw = d.findChildren(QTableWidget)[0]
    acik = [l.text() for l in d.findChildren(QLabel) if "rotor boyunduruğu (kabı) çok doymuş" in l.text()]
    j = tw.columnCount() - 1; ned = sorted(tw.item(r, 0).text() for r in range(tw.rowCount()) if tw.item(r, j).text() == "rotor kabı çok doymuş")
    kaydet("Doğrulama: endüktans açıklaması + neden sütunu", bool(acik) and ned == sorted(["E01", "E03", "E11", "hyperion1", "tez24"]) and tw.horizontalHeaderItem(j).text().startswith("Neden"),
           "%s | neden: %s" % ((acik or [""])[0][:110], ", ".join(ned)))
    ekran(w, "g4_dogrulama")
    # 8) FEMM sayfası: Program sütunu (FEMM çalıştırılmadı; programın kendi dalgasından örnek sonuç kuruldu, yalnız gösterim sınanıyor)
    w.girdi("_on_sicak", True, hemen=True); hesap_bekle(w); s = w.s
    psi = GR.aki_temel(s, w.A)[0]; Y = [[k * 1.0, 0.0, 0.0, 0.0, 0.0] for k in range(13)]
    w.femm_son = dict(A=dict(w.A), kiyas=[["K_E (V·s/rad), eğiksiz", s["KE0"] * 1.01, s["KE0"], -1.0], ["K_T (Nm/A), aynı uyarımla", None, None, None]],
                      KE=s["KE0"] * 1.01, KT=None, cogging_tt=0.01, psi1=psi * 1.02, Tmax=None, T60=None, LmM=s["Ls"] * 0.8, bilgi=dict(P=int(w.A["P"]), I=10.0, n2=0, ucgen=False),
                      yuksuz=Y, emk=[[k * 2.0, 0.0] for k in range(181)], sure=1)
    w.git("femm"); f = w.sayfa("femm"); f._goster(); bekle(0.3)
    tws = [x for x in f.findChildren(QTableWidget) if x.columnCount() == 4 and x.isVisible()]; tw = tws[0] if tws else None
    P = {tw.item(r, 0).text(): (tw.item(r, 2).text(), tw.item(r, 3).text()) for r in range(tw.rowCount())} if tw else {}
    vu = P.get("Vuruntu (cogging) momenti tepe-tepe (Nm)", ("",))[0]; ps = P.get("Akı halkalanması temel dalga tepe (Wb), eğiksiz", ("", "")); lm = P.get("L − M, yüklü ortalama (µH)", ("", ""))
    kaydet("FEMM sayfası: Program sütunu (vuruntu, akı temel dalgası, L − M)", vu.startswith("programda hesaplanmaz") and ps[0] not in ("", "—") and "-2,0" in ps[1] and ("(%s)" % w.s.get("L_model")) in lm[0],     # 5. tur: vuruntu yazısı, L − M model adıyla
           "vuruntu: %s | ψ1: %s (%s) | L−M: %s (%s)" % (vu, ps[0], ps[1], lm[0], lm[1]))
    ekran(w, "g4_femm_program")
    w.femm_son = None
    open(os.path.join(KOK, "sinama", "arayuz4_sonuc.md"), "w", encoding="utf-8").write("| Sınama | Sonuç | Ayrıntı |\n|---|---|---|\n" + "\n".join("| %s | %s | %s |" % x for x in sonuc) + "\n")
    print("TOPLAM: %d/%d" % (sum(1 for x in sonuc if x[1] == "✔"), len(sonuc)), flush=True)
    w.degisik = False; w.hesapci.kapat(); w.toplu.kapat(); w.tarayici.kapat(); w.perfci.kapat(); os._exit(0)
