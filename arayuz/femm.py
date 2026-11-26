# -*- coding: utf-8 -*-
"""FEMM 4.2 ile çiz ve tara (pyfemm yok: Lua betiği yazılır, femm.exe -lua-script=... -windowhide ile çalıştırılır).
Geometri: geo.geometri + cikti.oluk_noktalari / rotor_parcalari (DXF ile aynı çizim).
Malzeme: motor.kayit_kur -> kütüphane B-H eğrileri (katalog + uzatma), mıknatıs Br ve mu_r (çalışma sıcaklığında), H_c = Br / (mu0 mu_r).
Eğiklik FEMM'de yok (2B): sonuçlar "eğiksiz"dir, programın eğiksiz K_E'si (KE0) ile karşılaştırılır.
Sonuç işleme hakem/isle.py ile aynı tanımlar: K_E 60 el. derecelik iletim penceresinde ortalama EMK'nın en büyüğü / açısal hız
(yıldızda hat a-b, üçgende 3'ün katı harmonikleri atılmış sargı), K_T = 60 derece pencere ortalama momentinin en büyüğü / I."""
import csv, json, math, os, shutil, subprocess, sys, time

MU0 = 4e-7 * math.pi
VARSAYILAN = r"C:\femm42\bin\femm.exe"
FEMM_SITE = "https://www.femm.info"


# ------------------------------------------------------------------ ayarlar (FEMM yolu)
def _ayar_yolu():
    kok = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(kok, "lljoye", "femm_ayar.json")


def ayar():
    try:
        with open(_ayar_yolu(), encoding="utf-8") as f: return json.load(f)
    except Exception: return {}


def ayar_kaydet(**k):
    d = ayar(); d.update(k); os.makedirs(os.path.dirname(_ayar_yolu()), exist_ok=True)
    with open(_ayar_yolu(), "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)


def femm_yolu():
    """kayıtlı yol, yoksa C:\\femm42\\bin\\femm.exe; Linux'ta (deneme) proje içindeki femm42"""
    y = ayar().get("femm")
    if y and os.path.isfile(y): return y
    if os.name == "nt":                                 # FEMM kurulumu çoğunlukla C:\femm42; bazen Program Files altına kurulur
        for y in [VARSAYILAN] + [os.path.join(os.environ[k], "femm42", "bin", "femm.exe") for k in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432") if os.environ.get(k)]:
            if os.path.isfile(y): return y
        return None
    yerel = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "femm42", "bin", "femm.exe")
    return yerel if os.path.isfile(yerel) and shutil.which("wine") else None


def calisma_klasoru(ad="motor"):
    kok = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".cache")
    k = os.path.join(kok, "lljoye", "femm", "%s_%s" % ("".join(c if c.isalnum() else "_" for c in ad)[:30], time.strftime("%Y%m%d_%H%M%S")))
    os.makedirs(k, exist_ok=True); return k


def _lua_yol(p):
    """Lua içindeki dosya yolu: Windows'ta ileri bölü; Wine'da Z: sürücüsü"""
    p = os.path.abspath(p)
    if os.name != "nt": p = "Z:" + p
    return p.replace("\\", "/")


# ------------------------------------------------------------------ model
def _nokta(r, a): return (r * math.sin(a), r * math.cos(a))          # a: y ekseninden saat yönü (DXF çizimiyle aynı)


class Lua:
    def __init__(self): self.s = []; self.dugum = set()

    def __call__(self, x): self.s.append(x)

    def nd(self, p):
        k = (round(p[0], 7), round(p[1], 7))
        if k not in self.dugum: self.dugum.add(k); self("mi_addnode(%.9g, %.9g)" % k)
        return k

    def cizgi(self, a, b):
        a = self.nd(a); b = self.nd(b)
        if a != b: self("mi_addsegment(%.9g, %.9g, %.9g, %.9g)" % (a + b))

    def yay(self, r, a_bas, a_son, maxseg=1.0):
        """r yarıçaplı yay; a_bas'tan a_son'a SAAT TERSİ (bizim açıda a azalır). FEMM yayı p1'den p2'ye saat tersi çizer."""
        d = math.degrees(a_bas - a_son)
        if d <= 1e-9: return
        if d > 179.0:                                              # FEMM 180'den büyük yay çizmez: ikiye böl
            m = (a_bas + a_son) / 2; self.yay(r, a_bas, m, maxseg); self.yay(r, m, a_son, maxseg); return
        p1 = self.nd(_nokta(r, a_bas)); p2 = self.nd(_nokta(r, a_son))
        self("mi_addarc(%.9g, %.9g, %.9g, %.9g, %.9g, %.4g)" % (p1 + p2 + (d, maxseg)))

    def daire(self, r, maxseg=1.0):
        if r > 0: self.yay(r, math.pi, 0.0, maxseg); self.yay(r, 2 * math.pi, math.pi, maxseg)

    def etiket(self, p, mat, mesh=0.0, devre="<None>", yon=0, grup=0, tur=0):
        self("mi_addblocklabel(%.9g, %.9g)" % p); self("mi_selectlabel(%.9g, %.9g)" % p)
        yz = ('"%s"' % yon) if isinstance(yon, str) else "%g" % yon
        self('mi_setblockprop("%s", %d, %.6g, "%s", %s, %d, %g)' % (mat, 1 if mesh <= 0 else 0, mesh, devre, yz, grup, tur)); self("mi_clearselected()")

    def malzeme(self, ad, bh=None, kfe=1.0, mur=1.0, Hc=0.0, sigma=0.0):
        self('mi_addmaterial("%s", %.6g, %.6g, %.10g, 0, %.6g, 0, 0, %.4g, 0, 0, 0, 0, 0)' % (ad, mur, mur, Hc, sigma, kfe))
        for H, B in (bh or []):
            if H == 0 and B == 0: continue
            self('mi_addbhpoint("%s", %.8g, %.8g)' % (ad, B, H))


def model_kur(A):
    """dönüş: (bilgi sözlüğü, lua satırları) ya da hata için ValueError. Çekirdeğe dokunmaz: yalnız okur."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "yeni"))
    import motor, cikti as CK
    m, hat = motor.kayit_kur(dict(A))
    if hat: raise ValueError("; ".join(hat))
    G, W = m["G"], m["W"]; Q, P = G["Q"], G["P"]; sg = G["sg"]
    rs, ra, r1, r2, ry = G["rs"], G["ra"], G["r1"], G["r2"], G["ry"]; g = G["g"]; lm = G["lm"]
    L = Lua(); L("newdocument(0)"); L('mi_probdef(0, "millimeters", "planar", 1e-08, %.6g, 30)' % float(A["L"])); L('mi_getmaterial("Air")')
    L.malzeme("Stator", m["bh"]["sac"], kfe=m["kfe"])
    rotor_demir = m["bh"]["rc"] is not None
    if rotor_demir: L.malzeme("Rotor", m["bh"]["rc"], kfe=m["kfe_r"])
    if m["bh"]["hl"]: L.malzeme("Halka", m["bh"]["hl"], kfe=1.0)
    Br, mur = float(m["Br"]), float(m["mur"]); Hc = Br / (MU0 * mur)
    L.malzeme("Miknatis", None, mur=mur, Hc=Hc, sigma=0.67)
    L.malzeme("Bakir", None, sigma=float(W.get("sigma") or 58.0))
    for c in "ABC": L('mi_addcircprop("%s", 0, 1)' % c)
    L('mi_addboundprop("A0", 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)')

    # ---- stator: oluklar + ağız arası diş yüzü yayları + dış çember
    ts = 2 * math.pi / Q; b0 = float(A["Bs0"]); ag = math.asin(b0 / 2 / rs)
    duz = str(A.get("omuz", "Düz")).startswith("D"); i_r1 = 3 if duz else 2
    olk = []
    for k in range(Q):
        phi = k * ts; ol = CK.oluk_noktalari(A, G, phi); olk.append(ol)
        for a, b in zip(ol[:-1], ol[1:]): L.cizgi(a, b)
        L.yay(rs, phi + ts - ag, phi + ag)                         # bu oluğun sağ ağzından sonrakinin sol ağzına
        sol_r1 = ol[i_r1]; sag_r1 = ol[len(ol) - 1 - i_r1]; L.cizgi(sol_r1, sag_r1)        # bobin bölgesini ağızdan ayır
        orta1 = ((sol_r1[0] + sag_r1[0]) / 2, (sol_r1[1] + sag_r1[1]) / 2)
        if G["tip"] == 2: dip = _nokta(r2 + sg * G["Bs2"] / 2, phi)
        else: a_, b_ = ol[i_r1 + 1], ol[len(ol) - 2 - i_r1]; dip = ((a_[0] + b_[0]) / 2, (a_[1] + b_[1]) / 2)
        L.cizgi(orta1, dip)                                        # iki bobin kenarını ayıran çizgi
    L.daire(ry, 1.0)

    # ---- rotor
    parca = CK.rotor_parcalari(A, G)
    m_ic, m_dis = (ra - lm, ra) if sg > 0 else (ra, ra + lm)
    yuz = m_dis if sg > 0 else m_ic                                # mıknatısın hava aralığına bakan yüzü
    arka = m_ic if sg > 0 else m_dis                               # mıknatısın arka yüzü (demire oturduğu)
    cember = set()
    for kat, p in parca:
        if len(p) == 2:
            for r in p:
                if r > 1e-6: cember.add(round(r, 7))
    cember.add(round(arka, 7))
    for r in sorted(cember): L.daire(r, 1.0)
    tp = 2 * math.pi / P; emb = float(A["emb"])
    for i in range(P):
        c = (i + 0.5) * tp; a0, a1 = c - tp * emb / 2, c + tp * emb / 2
        if emb < 0.999:
            L.yay(yuz, a1, a0, 1.0)
            for a in (a0, a1): L.cizgi(_nokta(arka, a), _nokta(yuz, a))
        else:
            L.daire(yuz, 1.0); L.cizgi(_nokta(arka, a0), _nokta(yuz, a0))
    # dış sınır (havada, en dış demirin %15 ötesi)
    r_en = max([ry, yuz] + [x for x in cember]); Rb = r_en * 1.15 + 2
    L.daire(Rb, 5.0)
    for y in (Rb, -Rb):
        L("mi_selectarcsegment(0, %.9g)" % y); L('mi_setarcsegmentprop(5, "A0", 0, 0)'); L("mi_clearselected()")

    # ---- bölge etiketleri
    L.etiket((0.0, (r_en + Rb) / 2), "Air")                                        # dış hava (dış rotorda da en dış demirin ötesi)
    L.etiket(_nokta(rs + sg * G["hdis"] / 2, ts / 2), "Stator", grup=1)            # dişin ortası (stator tek parça)
    if sg < 0 and ry > 1e-6: L.etiket((0.0, 0.0), "Air", grup=1)                  # dış rotorlu motorda stator göbeğinin içi
    # hava aralığı: statora yakın
    L.etiket(_nokta(rs - sg * g / 4, ts * 0.25), "Air", mesh=g / 3)
    # mıknatıslar: N-S sırayla, radyal
    for i in range(P):
        c = (i + 0.5) * tp
        L.etiket(_nokta((m_ic + m_dis) / 2, c), "Miknatis", mesh=min(lm / 3, 2 * g / 3), yon=("theta" if i % 2 == 0 else "theta+180"), grup=2)
    if emb < 0.999:                                                                # mıknatıs aralarındaki hava, hava aralığıyla aynı bölge -> etiket yok
        pass
    for kat, p in parca:
        if len(p) != 2: continue
        r_a, r_b = p
        if kat == "ROTOR":
            if r_b - r_a > 1e-6: L.etiket(_nokta((r_a + r_b) / 2, tp * 0.37), "Rotor" if rotor_demir else "Air", grup=2)
            ic = min(r_a, r_b)
            if sg > 0 and ic > 1e-6: L.etiket((0.0, 0.0), "Air", grup=2)            # mil deliği: program mili hesaba katmaz -> hava
        elif kat == "HALKA": L.etiket(_nokta((r_a + r_b) / 2, tp * 0.37), "Halka", grup=2)
    # bobinler: dişe sarılı; diş k (oluk k ile k+1 arası). Büyük harf: oluk k'nın sağ yarısında +Nc, oluk k+1'in sol yarısında -Nc
    diz = W["dizilim"].split(); Nc = int(W["Nc"]); rm = (r1 + r2) / 2
    yg = (G["Bs1"] + G["Bs2"]) / 8
    da = math.asin(min(0.95, yg / rm))
    for k, h in enumerate(diz):
        s = 1 if h.isupper() else -1; f = h.upper()
        L.etiket(_nokta(rm, k * ts + da), "Bakir", devre=f, grup=1, tur=s * Nc)
        L.etiket(_nokta(rm, ((k + 1) % Q) * ts - da), "Bakir", devre=f, grup=1, tur=-s * Nc)
    # gruplar: rotor = 2
    Rm = (rs + yuz) / 2
    if sg > 0:
        L("mi_selectcircle(0, 0, %.9g, 4)" % Rm); L("mi_setgroup(2)"); L("mi_clearselected()")
    else:
        L("mi_selectcircle(0, 0, %.9g, 4)" % (Rb * 1.01)); L("mi_setgroup(2)"); L("mi_clearselected()")
        L("mi_selectcircle(0, 0, %.9g, 4)" % Rm); L("mi_setgroup(1)"); L("mi_clearselected()")
        # dış sınır ve dış hava etiketini döndürmek gereksiz ama zararsız
    p_hava = _nokta(rs - sg * g / 4, ts * 0.25)
    L("mi_selectlabel(%.9g, %.9g)" % p_hava); L("mi_setgroup(0)"); L("mi_clearselected()")
    L("mi_zoomnatural()")
    bilgi = dict(P=P, Q=Q, L=float(A["L"]), par=int(W.get("par") or 1), ucgen=bool(m["ucgen"]), Nc=Nc, Br=Br, mur=mur, Hc=Hc, dizilim=W["dizilim"],
                 malzeme=m["malzeme"], kfe=m["kfe"], kfe_r=m["kfe_r"], out=bool(G["out"]))
    return bilgi, L.s


def betik(kl, P, I_devre, n1=24, n2=12):
    """tarama betiği (hakem/sade.py betik() ile aynı). I_devre: devreden geçen akım (paralel kolda bobin akımı)"""
    el180 = 360.0 / P
    s = """
klasor = "%s/"
function coz()
  mi_saveas(klasor .. "t.fem"); mi_analyze(1); mi_loadsolution()
  mo_groupselectblock(2); local T = mo_blockintegral(22); mo_clearblock()
  local i1, v1, la = mo_getcircuitproperties("A")
  local i2, v2, lb = mo_getcircuitproperties("B")
  local i3, v3, lc = mo_getcircuitproperties("C")
  mo_close()
  return T, la, lb, lc
end
function tara(dosya, n, adim)
  local fp = openfile(klasor .. dosya, "w"); write(fp, "aci_mek,T,la,lb,lc\\n"); closefile(fp)
  for k = 0, n do
    local T, la, lb, lc = coz()
    fp = openfile(klasor .. dosya, "a"); write(fp, format("%%.6f,%%.8g,%%.8g,%%.8g,%%.8g\\n", k * adim, T, la, lb, lc)); closefile(fp)
    if k < n then mi_selectgroup(2); mi_moverotate(0, 0, adim); mi_clearselected() end
  end
  mi_selectgroup(2); mi_moverotate(0, 0, -n * adim); mi_clearselected()
end
mi_saveas(klasor .. "motor.fem")
tara("yuksuz.csv", %d, %.9f)
""" % (_lua_yol(kl), n1, el180 / n1)
    if n2 > 0:
        s += """mi_modifycircprop("A", 1, %.6f); mi_modifycircprop("B", 1, %.6f); mi_modifycircprop("C", 1, 0)
tara("yuklu.csv", %d, %.9f)
""" % (I_devre, -I_devre, n2, el180 / n2)
    s += 'fp = openfile(klasor .. "bitti.txt", "w"); write(fp, "ok\\n"); closefile(fp)\nquit()\n'
    return s


# ------------------------------------------------------------------ çalıştırma
def hazirla(A, s, kl, n1=24, n2=12):
    """Lua + bilgi.json yazar. s: programın sonucu (akım ve karşılaştırma değerleri). dönüş: bilgi"""
    bilgi, sat = model_kur(A)
    I = float(s.get("Irms") or 0) * (math.sqrt(3) if bilgi["ucgen"] else 1.0)      # hakem/sade.py ile aynı ölçek
    bilgi.update(I=I, n1=int(n1), n2=int(n2) if I > 0 else 0,
                 program=dict(KE0=s.get("KE0", s.get("KE")), KE=s.get("KE"), KT=s.get("KT"), Irms=s.get("Irms"), T=s.get("T"), n=s.get("n")))
    with open(os.path.join(kl, "kos.lua"), "w", encoding="latin-1", errors="replace") as f:
        f.write("\n".join(sat) + "\n" + betik(kl, bilgi["P"], I / bilgi["par"], n1, bilgi["n2"]))
    _bilgi_yaz(kl, bilgi)
    return bilgi


def calistir(A, s, kl, n1=24, n2=12, exe=None, zaman=3600):
    """FEMM'i çalıştırır, bitince işler. Ayrı iş parçacığında çağrılır (arayüz donmaz). dönüş: sonuç sözlüğü ya da {"hatalar": [...]}"""
    try:
        exe = exe or femm_yolu()
        if not exe: return dict(hatalar=["FEMM bulunamadı."], klasor=kl)
        b = hazirla(A, s, kl, n1, n2)
        lua = os.path.join(kl, "kos.lua")
        if os.name == "nt":
            kom = [exe, "-lua-script=" + lua.replace("/", "\\"), "-windowhide"]; env = None
        else:
            kom = ["xvfb-run", "-a", "wine", exe, "-lua-script=" + "Z:" + os.path.abspath(lua).replace("/", "\\"), "-windowhide"]
            env = dict(os.environ, WINEDEBUG="-all", WINEPREFIX=os.environ.get("WINEPREFIX", "/root/.wine_femm"))
        t0 = time.time()
        ek = dict(creationflags=0x08000000) if os.name == "nt" else {}                 # Windows: konsol penceresi açma
        p = subprocess.Popen(kom, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, cwd=kl, **ek)
        with open(os.path.join(kl, "pid.txt"), "w") as f: f.write(str(p.pid))
        try: p.wait(timeout=zaman)
        except subprocess.TimeoutExpired:
            durdur(kl); return dict(hatalar=["FEMM %d s içinde bitmedi; durduruldu." % zaman], klasor=kl)
        if os.path.exists(os.path.join(kl, "iptal.txt")): return dict(hatalar=["FEMM taraması durduruldu."], klasor=kl, iptal=True)
        if not os.path.exists(os.path.join(kl, "yuksuz.csv")) or len(oku(os.path.join(kl, "yuksuz.csv"))) < 3:
            return dict(hatalar=["FEMM sonuç yazmadı (iptal edildi ya da çizimde hata var). Klasör: %s" % kl], klasor=kl)
        if b["n2"]:
            try: b["program"]["KT_esdeger"] = program_kt(A, b["I"]); _bilgi_yaz(kl, b)
            except Exception: pass
        r = isle(kl); r["sure"] = time.time() - t0; r["klasor"] = kl
        with open(os.path.join(kl, "ozet.json"), "w", encoding="utf-8") as f: json.dump(r, f, ensure_ascii=False, indent=1)
        return r
    except Exception as e:
        import traceback
        return dict(hatalar=["FEMM hazırlığında hata: %s" % e, traceback.format_exc(limit=3)], klasor=kl)


def _bilgi_yaz(kl, b):
    with open(os.path.join(kl, "bilgi.json"), "w", encoding="utf-8") as f: json.dump(b, f, ensure_ascii=False, indent=1)


def program_kt(A, I):
    """Programın moment sabiti, FEMM taramasıyla AYNI tanımla (ia = +I, ib = -I, ic = 0; 60 el. derece pencere ortalaması / I).
    Çekirdeğin alan çözümü (devre.coz) kullanılır; akı - akım eğrisinden ortak enerji (3 noktalı Gauss). Doğrulama tablosundaki K_T bu tanımla."""
    import motor
    from devre import coz
    m, hat = motor.kayit_kur(dict(A))
    if hat: return None
    GL = [(0.1127016654, 0.2777777778), (0.5, 0.4444444444), (0.8872983346, 0.2777777778)]
    p = int(m["G"]["P"]) // 2; r0 = coz(m, akim=(0, 0, 0)); n = len(r0["acilar"]); W = [0.0] * n
    for x, w in GL:
        r = coz(m, akim=(x * I, -x * I, 0))
        for k in range(n): W[k] += w * I * (r["lam"][0][k] - r["lam"][1][k])
    k60 = n // 6
    return float(max(abs(W[(k + k60) % n] - W[k]) for k in range(n)) / (math.radians(60) / p) / I)


def durdur(kl):
    """çalışan FEMM'i durdurur (pid.txt); ayrı süreçten de çağrılabilir"""
    open(os.path.join(kl, "iptal.txt"), "w").write("1")
    try: pid = int(open(os.path.join(kl, "pid.txt")).read().strip())
    except Exception: pid = None
    try:
        if os.name == "nt":
            if pid: subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000)
        else:
            if pid:
                try: os.kill(pid, 9)
                except Exception: pass
            subprocess.run(["pkill", "-f", "femm.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception: pass


def ilerleme(kl):
    """(biten çözüm, toplam çözüm)"""
    try:
        with open(os.path.join(kl, "bilgi.json"), encoding="utf-8") as f: b = json.load(f)
    except Exception: return 0, 1
    top = b["n1"] + 1 + (b["n2"] + 1 if b["n2"] else 0); n = 0
    for d in ("yuksuz.csv", "yuklu.csv"):
        try:
            with open(os.path.join(kl, d)) as f: n += max(0, sum(1 for _ in f) - 1)
        except Exception: pass
    return n, top


# ------------------------------------------------------------------ sonuç işleme (hakem/isle.py ile aynı)
def oku(y):
    with open(y) as f: return [{k: float(v) for k, v in x.items()} for x in csv.DictReader(f)]


def fourier(th_el, y, N=15):
    n = len(y) - 1; a = {}; b = {}
    for h in range(1, N + 1, 2):
        sa = sb = 0.0
        for k in range(n):
            t = math.radians(th_el[k]) * h; sa += y[k] * math.cos(t); sb += y[k] * math.sin(t)
        a[h] = 2 * sa / n; b[h] = 2 * sb / n
    return a, b


def deger(a, b, t_deg):
    t = math.radians(t_deg); return sum(a[h] * math.cos(h * t) + b[h] * math.sin(h * t) for h in a)


def isle(kl):
    with open(os.path.join(kl, "bilgi.json"), encoding="utf-8") as f: B = json.load(f)
    P = B["P"]; p = P / 2; par = B.get("par", 1)
    Y = oku(os.path.join(kl, "yuksuz.csv")); th = [r["aci_mek"] * p for r in Y]
    for r in Y:                                                   # paralel kol: faz akısı = seri devre akısı / kol sayısı
        for c in ("la", "lb", "lc"): r[c] /= par
    out = dict(bilgi=B); n = len(Y) - 1; N = max(1, min(15, n - 1 if (n - 1) % 2 else n - 2))
    la = [r["la"] for r in Y]; lb = [r["lb"] for r in Y]
    aA, bA = fourier(th, la, N); aB, bB = fourier(th, lb, N)
    psi1 = math.hypot(aA[1], bA[1]); out["psi1"] = psi1
    out["psi3_oran"] = math.hypot(aA.get(3, 0), bA.get(3, 0)) / psi1 if psi1 else 0.0
    if B["ucgen"]:
        aU = {k: (0 if k % 3 == 0 else v) for k, v in aA.items()}; bU = {k: (0 if k % 3 == 0 else v) for k, v in bA.items()}
        f = lambda t: deger(aU, bU, t)
    else: f = lambda t: deger(aA, bA, t) - deger(aB, bB, t)
    w = math.radians(60) / p
    out["KE"] = max(abs(f(t + 30) - f(t - 30)) for t in [k * 0.5 for k in range(720)]) / w
    out["cogging_tt"] = max(r["T"] for r in Y) - min(r["T"] for r in Y)
    # zıt EMK eğrisi (1 rad/s başına): yıldızda hat a-b, üçgende sargı; açı türevi Fourier serisinden
    df = lambda t: (f(t + 0.25) - f(t - 0.25)) / math.radians(0.5) * p
    out["emk"] = [[t, df(t)] for t in [k * 2.0 for k in range(181)]]
    out["yuksuz"] = [[r["aci_mek"], r["T"], r["la"], r["lb"], r["lc"]] for r in Y]
    if os.path.exists(os.path.join(kl, "yuklu.csv")) and B.get("n2"):
        Z = oku(os.path.join(kl, "yuklu.csv"))
        for r in Z:
            for c in ("la", "lb", "lc"): r[c] /= par
        if len(Z) >= 3:
            I = B["I"]; T = [r["T"] for r in Z]; nz = len(Z) - 1; thz = [r["aci_mek"] * p for r in Z]
            a, b = fourier(thz, T, N=max(1, min(9, nz - 1 if (nz - 1) % 2 else nz - 2)))
            g = lambda t: deger(a, b, t)
            ort = lambda t0: sum(g(t0 - 30 + 60 * k / 24) for k in range(25)) / 25
            out["T60"] = max(abs(ort(k * 1.0)) for k in range(360)); out["KT"] = out["T60"] / I if I else None
            out["Tmax"] = max(abs(x) for x in T)
            adim = max(1, (len(Y) - 1) // nz)
            if (len(Y) - 1) % nz == 0:
                d = [(Z[k]["la"] - Y[k * adim]["la"]) / I for k in range(nz + 1)]
                out["LmM"] = sum(d) / len(d)
            out["yuklu"] = [[r["aci_mek"], r["T"], r["la"], r["lb"], r["lc"]] for r in Z]
    pr = B.get("program") or {}
    def fark(a, b): return (a / b - 1) * 100 if (a is not None and b) else None
    out["kiyas"] = [["K_E (V·s/rad), eğiksiz", out["KE"], pr.get("KE0"), fark(pr.get("KE0"), out["KE"])],
                    ["K_T (Nm/A), aynı uyarımla", out.get("KT"), pr.get("KT_esdeger"), fark(pr.get("KT_esdeger"), out.get("KT"))]]
    return out
