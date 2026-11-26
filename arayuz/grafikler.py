# -*- coding: utf-8 -*-
"""Grafik çizicileri (arayüz sekmeleri ve HTML rapor ortak kullanır). Hesap YOK: yalnız çekirdeğin verdiği sayılar çizilir
(s["dalgalar"], motor.tarama_devir, s["isil"]).
Renk körü kuralı: her çizgi ayrı çizgi tipi + ayrı işaret + doğrudan etiket; renk ek bilgidir.
Her işlev (cizici(fig, t), veri()) çifti döndürür: cizici GrafikKutusu'na, veri sayısal tablo / CSV'ye gider.
GrafikOkuyucu adı '_' ile başlayan çizgileri okumaz: yatay sınır çizgileri bu yüzden '_' adlıdır ve yazıyla etiketlenir."""
import math
from cikti import sy

TIPLER = [("-", "o"), ("--", "s"), (":", "^"), ("-.", "v"), ((0, (5, 1, 1, 1, 1, 1)), "D")]


def _suz(ax, t, bas, xl, yl):
    ax.set_facecolor(t["panel"]); ax.set_title(bas, color=t["yazi"], fontsize=9.5, loc="left", fontweight="bold")
    ax.set_xlabel(xl, color=t["soluk"], fontsize=8.5); ax.set_ylabel(yl, color=t["soluk"], fontsize=8.5); ax.tick_params(colors=t["soluk"], labelsize=8)
    for s_ in ax.spines.values(): s_.set_color(t["kenar"])
    ax.grid(True, color=t["izgara"], lw=0.6)


def _lejant(ax, t, **kw):
    lg = ax.legend(fontsize=7.5, frameon=True, framealpha=0.85, facecolor=t["panel"], edgecolor=t["kenar"], **kw)
    for x in lg.get_texts(): x.set_color(t["yazi"])
    return lg


def _etiket(ax, t, x, y, m, dx=6, dy=6, ha="left", ok=False):
    kw = dict(arrowprops=dict(arrowstyle="-", color=t["soluk"], lw=0.7)) if ok else {}
    ax.annotate(m, (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center", fontsize=7.5, fontweight="bold", color=t["yazi"],
                bbox=dict(boxstyle="round,pad=0.2", fc=t["panel"], ec="none", alpha=0.8), zorder=20, **kw)


def _yatay(ax, t, y, m, x_kesir=0.99, ha="right", ust=True):
    ax.axhline(y, color=t["yazi"], ls=(0, (6, 3)), lw=1.0, label="_sinir")
    ax.annotate(m, (x_kesir, y), xycoords=("axes fraction", "data"), xytext=(0, 4 if ust else -4), textcoords="offset points", ha=ha, va="bottom" if ust else "top",
                fontsize=7.5, color=t["yazi"], fontweight="bold", bbox=dict(boxstyle="round,pad=0.15", fc=t["panel"], ec="none", alpha=0.8), zorder=20)


def _tepe(y): return max(range(len(y)), key=lambda i: y[i])


def var_mi(s): return bool(s.get("dalgalar")) and bool(s["dalgalar"].get("aci"))


# ------------------------------------------------------------------ zıt EMK
def emk(s, ucgen=False):
    d = s["dalgalar"]; aci = list(d["aci"]); hat = [float(x) for x in d["emk_hat"]]; faz = [[float(x) for x in v] for v in d["emk_faz"]]
    KE = float(s["KE"]); w = s["n"] * 2 * math.pi / 60
    hat_ad = "Hat a-b, yıldız eşdeğeri" if ucgen else "Hat a-b"

    def ciz(f, t):
        ax = f.add_subplot(1, 1, 1); n = len(aci); ev = max(1, n // 12)
        ax.plot(aci, hat, "-", color=t["vurgu"], lw=2.0, marker="o", ms=3.5, markevery=ev, label=hat_ad + " (V·s/rad)")
        for j, ad in enumerate("ABC"):
            st, mk = TIPLER[1 + j]
            ax.plot(aci, faz[j], ls=st, color=t["yazi"], lw=1.2, marker=mk, ms=3, markevery=(j * ev // 3, ev), label="Faz %s (V·s/rad)" % ad)
            i = _tepe(faz[j]); _etiket(ax, t, aci[i], faz[j][i], "Faz " + ad, dy=-9)
        i = min(range(1, len(hat)), key=lambda k: abs(hat[k]) + (0 if hat[k] > hat[k - 1] else 1e9))       # yükselen sıfır geçişi
        _etiket(ax, t, aci[i], hat[i], "Hat a-b", dx=-8, dy=10, ha="right")
        _yatay(ax, t, KE, "+K_E = %s V·s/rad (iletim penceresi ortalaması)" % sy(KE, 5), x_kesir=0.01, ha="left"); _yatay(ax, t, -KE, "−K_E", ust=False)
        ax.margins(y=0.12)
        ax.set_xticks(range(0, 361, 60)); ax.set_xlim(0, 360)
        _suz(ax, t, "Zıt EMK dalgası, 1 rad/s (mekanik) başına%s  ·  çalışma devrinde (%s rpm) hat tepesi %s V"
             % (" (eğiklik dahil)" if s.get("KE0") and abs(s["KE0"] - KE) > 1e-12 else "", sy(s["n"], 0), sy(max(abs(x) for x in hat) * w, 3)),
             "Elektriksel açı (derece)", "Zıt EMK / açısal hız (V·s/rad)")
        _lejant(ax, t, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=4)

    def veri():
        return (["Açı (el. derece)", hat_ad + " (V·s/rad)", "Faz A (V·s/rad)", "Faz B (V·s/rad)", "Faz C (V·s/rad)", "Hat, çalışma devrinde (V)"],
                [[float(aci[i]), hat[i], faz[0][i], faz[1][i], faz[2][i], hat[i] * w] for i in range(len(aci))])
    return ciz, veri


# ------------------------------------------------------------------ akı halkalanması
def aki(s):
    d = s["dalgalar"]; aci = list(d["aci"]); L = [[float(x) * 1e3 for x in v] for v in d["aki_faz"]]

    def ciz(f, t):
        ax = f.add_subplot(1, 1, 1); n = len(aci); ev = max(1, n // 12)
        for j, ad in enumerate("ABC"):
            st, mk = TIPLER[j]
            ax.plot(aci, L[j], ls=st, color=t["vurgu"] if j == 0 else t["yazi"], lw=1.8 if j == 0 else 1.3, marker=mk, ms=3, markevery=(j * ev // 3, ev), label="Faz %s (mWb)" % ad)
            i = _tepe(L[j]); _etiket(ax, t, aci[i], L[j][i], "Faz " + ad, dy=8)
        ax.set_xticks(range(0, 361, 60)); ax.set_xlim(0, 360)
        _suz(ax, t, "Akı halkalanması, yüksüz (faz sargısı; eğiklik dahil)  ·  tepe %s mWb" % sy(max(max(abs(x) for x in v) for v in L), 4),
             "Elektriksel açı (derece)", "Akı halkalanması (mWb)")
        ax.margins(y=0.15); _lejant(ax, t, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3)

    def veri():
        return (["Açı (el. derece)", "ψ_A (Wb)", "ψ_B (Wb)", "ψ_C (Wb)"], [[float(aci[i]), L[0][i] / 1e3, L[1][i] / 1e3, L[2][i] / 1e3] for i in range(len(aci))])
    return ciz, veri


def aki_temel(s, A):
    """aki_faz[0]'ın temel dalga genliği (Wb), eğiklik payı çıkarılmış (eğiksiz; FEMM ile kıyas için).
    Kayan ortalama (eğiklik) temel dalgayı sin(x)/x ile küçültür, x = eğiklik açısının yarısı (el.). dönüş: (eğiksiz, eğikli)"""
    d = s.get("dalgalar") or {}; y = (d.get("aki_faz") or [[]])[0]; n = len(y)
    if n < 4: return None, None
    th = [math.radians(a) for a in d["aci"]]
    a1 = 2 / n * sum(v * math.cos(x) for v, x in zip(y, th)); b1 = 2 / n * sum(v * math.sin(x) for v, x in zip(y, th)); egikli = math.hypot(a1, b1)
    eg = float(A.get("egiklik") or 0)
    if eg > 0:
        x = math.radians(eg * (int(A["P"]) / 2) * 360.0 / int(A["Q"])) / 2
        return (egikli / (math.sin(x) / x) if x > 1e-9 else egikli), egikli
    return egikli, egikli


# ------------------------------------------------------------------ hava aralığı akı yoğunluğu
def hava_araligi(s):
    d = s["dalgalar"]; aci = list(d["Bg_aci"]); B = [float(x) for x in d["Bg"]]

    def ciz(f, t):
        ax = f.add_subplot(1, 1, 1); ev = max(1, len(aci) // 18)
        ax.plot(aci, B, "-", color=t["vurgu"], lw=1.9, marker="o", ms=3, markevery=ev, label="Hava aralığı B (T)")
        ax.axhline(0, color=t["soluk"], lw=0.8, label="_sifir")
        i = _tepe(B); _etiket(ax, t, aci[i], B[i], "N kutbu ortası, tepe %s T" % sy(B[i], 3), dy=10, ha="left")
        j = min(range(len(B)), key=lambda k: B[k]); _etiket(ax, t, aci[j], B[j], "S kutbu ortası, %s T" % sy(B[j], 3), dy=-10, ha="left")
        ax.set_xticks(range(0, 361, 60)); ax.set_xlim(0, 360)
        ax.margins(y=0.15)
        _suz(ax, t, "Hava aralığı akı yoğunluğu, yüksüz (stator yüzeyinde; iki kutup adımı)", "Elektriksel açı (derece; 0 = mıknatıs ortası)", "Akı yoğunluğu (T)")
        _lejant(ax, t, loc="upper right")

    def veri(): return (["Açı (el. derece)", "B hava aralığı (T)"], [[float(a), b] for a, b in zip(aci, B)])
    return ciz, veri


# ------------------------------------------------------------------ diş ve boyunduruk
def katalog_sonu(ad):
    """kütüphanedeki B-H tablosunun son katalog noktası (T); üstü uzatmadır. Bulunamazsa None."""
    if not ad: return None
    try:
        import malzeme as ML
        e, nk = ML.bh(ad); return float(e[nk - 1][1]) if nk else None
    except Exception: return None


def dis_boyunduruk(s):
    d = s["dalgalar"]; aci = list(d["B_aci"]); Bd = [float(x) for x in d["B_dis"]]; By = [float(x) for x in d["B_boy"]]
    mz = s.get("malzeme") or {}; sac = mz.get("sac"); dis = mz.get("dis")
    ks = katalog_sonu(sac); kd = katalog_sonu(dis) if dis and dis != sac else None

    def ciz(f, t):
        ax = f.add_subplot(1, 1, 1); ev = max(1, len(aci) // 12)
        ax.plot(aci, Bd, "-", color=t["vurgu"], lw=1.9, marker="o", ms=3, markevery=ev, label="Diş, en dar kesit (T)")
        ax.plot(aci, By, "--", color=t["yazi"], lw=1.5, marker="s", ms=3, markevery=(ev // 2, ev), label="Stator boyunduruğu (T)")
        i = _tepe(Bd); _etiket(ax, t, aci[i], Bd[i], "Diş, tepe %s T" % sy(Bd[i], 3), dy=-10)
        i = _tepe(By); _etiket(ax, t, aci[i], By[i], "Boyunduruk, tepe %s T" % sy(By[i], 3), dy=-10)
        if ks: _yatay(ax, t, ks, "Sac katalog verisinin sonu %s T (üstü uzatma): %s" % (sy(ks, 2), sac), x_kesir=0.01, ha="left")
        if kd: _yatay(ax, t, kd, "Diş malzemesi katalog sonu %s T: %s" % (sy(kd, 2), dis), x_kesir=0.99, ha="right", ust=False)
        lo = min(min(Bd), min(By)); hi = max(max(Bd), max(By), ks or 0, kd or 0)
        ax.set_ylim(lo - 0.08 * (hi - lo), hi + 0.18 * (hi - lo))
        ax.set_xticks(range(0, 361, 60)); ax.set_xlim(0, 360)
        _suz(ax, t, "Diş ve stator boyunduruğu akı yoğunluğu, yüksüz (bir elektriksel periyot)", "Elektriksel açı (derece)", "Akı yoğunluğu (T)")
        _lejant(ax, t, loc="lower left")

    def veri():
        return (["Açı (el. derece)", "Diş, en dar kesit (T)", "Stator boyunduruğu (T)", "Sac katalog sonu (T)"],
                [[float(aci[i]), Bd[i], By[i], ks if i == 0 else ""] for i in range(len(aci))])
    return ciz, veri


# ------------------------------------------------------------------ performans (0 devirden boşta devre)
def performans(s, P):
    """P: motor.tarama_devir sonucu {"noktalar": [...], "n0"}"""
    N = P["noktalar"]; n = [float(x["n"]) for x in N]; nop = float(s["n"])

    def isaret(ax, t, y, m, sag=False, dy=14):
        ax.plot([nop], [y], marker="*", ms=13, ls="none", color=t["uyari"], mec=t["yazi"], label="_calisma")
        _etiket(ax, t, nop, y, "★ çalışma noktası\n" + m, dx=-10 if sag else 10, dy=dy, ha="right" if sag else "left", ok=True)

    def ciz(f, t):
        sag = nop > 0.6 * max(n)
        # 1) moment
        a = f.add_subplot(2, 2, 1)
        a.plot(n, [x["T"] for x in N], "-", color=t["vurgu"], lw=1.8, marker="o", ms=2.5, markevery=3, label="Mil momenti (Nm)")
        a.plot(n, [x["Tem"] for x in N], "--", color=t["yazi"], lw=1.2, marker="s", ms=2.5, markevery=(1, 3), label="Elektromanyetik moment (Nm)")
        a.axhline(0, color=t["soluk"], lw=0.7, label="_0"); isaret(a, t, s["T"], "%s Nm, %s rpm" % (sy(s["T"], 3), sy(nop, 0)), sag)
        _suz(a, t, "Moment - devir", "Devir (rpm)", "Moment (Nm)"); _lejant(a, t, loc="upper right")
        # 2) akım
        a = f.add_subplot(2, 2, 2)
        a.plot(n, [x["Idc"] for x in N], "-", color=t["vurgu"], lw=1.8, marker="o", ms=2.5, markevery=3, label="Batarya akımı (A)")
        a.plot(n, [x["Irms"] for x in N], "--", color=t["yazi"], lw=1.2, marker="s", ms=2.5, markevery=(1, 3), label="Etkin sargı akımı (A)")
        a.axhline(0, color=t["soluk"], lw=0.7, label="_0"); isaret(a, t, s["Idc"], "%s A (batarya)" % sy(s["Idc"], 2), sag)
        _suz(a, t, "Akım - devir", "Devir (rpm)", "Akım (A)"); _lejant(a, t, loc="upper right")
        # 3) verim ve çıkış gücü
        a = f.add_subplot(2, 2, 3); b = a.twinx()
        a.plot(n, [x["eff"] for x in N], "-", color=t["vurgu"], lw=1.8, marker="o", ms=2.5, markevery=3, label="Verim (%)")
        b.plot(n, [x["Pout"] for x in N], ":", color=t["yazi"], lw=1.4, marker="^", ms=2.5, markevery=(1, 3), label="Çıkış gücü (W)")
        b.set_ylabel("Çıkış gücü (W)  · · · üçgen", color=t["soluk"], fontsize=8.5); b.tick_params(colors=t["soluk"], labelsize=8)
        for s_ in b.spines.values(): s_.set_color(t["kenar"])
        b.birim = "W"; a.birim = "%"
        isaret(a, t, s["eff"], "verim %%%s, %s W" % (sy(s["eff"], 1), sy(s["Pout"], 0)), sag, dy=-30)
        _suz(a, t, "Verim (düz, daire) ve çıkış gücü (noktalı, üçgen)", "Devir (rpm)", "Verim (%)  — daire"); a.set_ylim(0, 100)
        h1, l1 = a.get_legend_handles_labels(); h2, l2 = b.get_legend_handles_labels()
        lg = b.legend(h1 + h2, l1 + l2, fontsize=7.5, frameon=True, framealpha=0.85, facecolor=t["panel"], edgecolor=t["kenar"], loc="upper left")
        for x in lg.get_texts(): x.set_color(t["yazi"])
        # 4) kayıplar (log ölçek: düşük devirde bakır kaybı çok büyük)
        a = f.add_subplot(2, 2, 4)
        for j, (k, ad) in enumerate((("Pcu", "Bakır"), ("Pfe", "Demir"), ("Pfw", "Sürtünme + rüzgâr"), ("Pdi", "Diyot"))):
            st, mk = TIPLER[j]; y = [max(float(x[k]), 1e-3) for x in N]
            a.plot(n, y, ls=st, color=t["vurgu"] if j == 0 else t["yazi"], lw=1.6 if j == 0 else 1.2, marker=mk, ms=2.8, markevery=(j % 3, 3), label="%s (W)" % ad)
            ix = min(int(len(n) * (0.35, 0.55, 0.2, 0.8)[j]), len(n) - 1); _etiket(a, t, n[ix], y[ix], ad, dy=7)
        a.set_yscale("log"); lo = max(min(min(float(x[k]) for x in N if float(x[k]) > 0) for k in ("Pcu", "Pfe", "Pfw", "Pdi") if any(float(x[k]) > 0 for x in N)), 1e-2)
        hi = max(max(float(x[k]) for x in N) for k in ("Pcu", "Pfe", "Pfw", "Pdi"))
        lo = max(lo, 1e-2); a.set_ylim(lo, hi * (hi / lo) ** 0.45)        # üstte lejant için boşluk (log ölçekte)
        a.axvline(nop, color=t["yazi"], lw=0.9, ls=(0, (2, 2)), label="_calisma")
        a.annotate("★ çalışma\n%s rpm" % sy(nop, 0), (nop, 0.04), xycoords=("data", "axes fraction"), xytext=(-4 if sag else 4, 0), textcoords="offset points",
                   ha="right" if sag else "left", va="bottom", fontsize=7.5, fontweight="bold", color=t["yazi"],
                   bbox=dict(boxstyle="round,pad=0.15", fc=t["panel"], ec="none", alpha=0.8), zorder=20)
        _suz(a, t, "Kayıplar - devir (log ölçek)", "Devir (rpm)", "Kayıp (W, log)"); _lejant(a, t, loc="upper center", ncol=2)
        f.suptitle("Tam gerilimde, kilitli rotordan (0 rpm) boşta devre (%s rpm) kadar; her noktada 6 adımlı sürüş benzetimi" % sy(P.get("n0") or max(n), 0),
                   color=t["soluk"], fontsize=8.5, x=0.01, ha="left")

    def veri():
        return (["Devir (rpm)", "Mil momenti (Nm)", "Elektromanyetik moment (Nm)", "Batarya akımı (A)", "Etkin sargı akımı (A)", "Giriş gücü (W)", "Çıkış gücü (W)",
                 "Verim (%)", "Bakır kaybı (W)", "Demir kaybı (W)", "Sürtünme + rüzgâr (W)", "Diyot kaybı (W)"],
                [[float(x[k]) for k in ("n", "T", "Tem", "Idc", "Irms", "Pin", "Pout", "eff", "Pcu", "Pfe", "Pfw", "Pdi")] for x in N]
                + [[nop, s["T"], s.get("Tem", ""), s["Idc"], s["Irms"], s["Pin"], s["Pout"], s["eff"], s["Pcu"], s["Pfe"], s["Pfw"], s["Pdi"]]])
    return ciz, veri


# ------------------------------------------------------------------ ısıl
def olcum_kiyas(R, ad=""):
    """tezgâh ölçümü / program: devir ve batarya akımı, ölçülen momente göre. Ölçüm: işaretli noktalar + düz çizgi; program: kare + kesik çizgi."""
    R = sorted(R, key=lambda r: r["T"]); T = [r["T"] for r in R]

    def ciz(f, t):
        for k, (yo, yp, bas, yl) in enumerate((("n_olc", "n_prog", "Devir - moment", "Devir (rpm)"), ("I_olc", "I_prog", "Batarya akımı - moment", "Batarya akımı (A)"))):
            ax = f.add_subplot(1, 2, k + 1)
            ax.plot(T, [r[yo] for r in R], "-", color=t["yazi"], lw=1.6, marker="o", ms=6, label="Tezgâh ölçümü")
            P = [(r["T"], r[yp]) for r in R if r[yp] is not None]
            ax.plot([p[0] for p in P], [p[1] for p in P], "--", color=t["vurgu"], lw=1.6, marker="s", ms=5, label="Program")
            r = R[-1]
            if r[yp] is not None:
                _etiket(ax, t, r["T"], r[yp], "program %s%%" % ("%+.1f" % ((r[yp] / r[yo] - 1) * 100)).replace(".", ","), dx=-8, dy=-14 if k == 0 else 10, ha="right")
            ax.margins(y=0.12)
            _suz(ax, t, bas, "Mil momenti (Nm)", yl); _lejant(ax, t, loc="upper right" if k == 0 else "upper left")
        f.suptitle("Tezgâh ölçümü ile program%s (her noktada ölçülen batarya gerilimiyle)" % ((": " + ad) if ad else ""), color=t["soluk"], fontsize=8, x=0.01, ha="left")

    def veri():
        return (["Moment (Nm)", "Gerilim (V)", "Devir ölçülen (rpm)", "Devir program (rpm)", "Akım ölçülen (A)", "Akım program (A)"],
                [[r["T"], r["V"], r["n_olc"], r["n_prog"], r["I_olc"], r["I_prog"]] for r in R])
    return ciz, veri


def isil_var(s):
    I = s.get("isil") or {}; return bool(I) and not I.get("hata")


def _ust(x): return max(x) if isinstance(x, (tuple, list)) else x


def _alt(x): return min(x) if isinstance(x, (tuple, list)) else x


def isil_zaman(A, s, n=121):
    """tfull verilmişse zamanla sargı sıcaklığı: isil.hesapla'nın kullandığı iki sınırın aynı formülleri (yalnız çizim için, zaman ekseni boyunca).
    alt: tek kapasite, T_ortam + (T_sargı,kararlı,alt − T_ortam)(1 − e^(−t/τ)); üst: adyabatik bakır, T_ortam + P_cu t / (m_cu c), kararlı üst değerle sınırlı."""
    I = s["isil"]; tf = float(I.get("tfull") or 0); tau = float(I.get("tau") or 0)
    if tf <= 0 or tau <= 0: return None
    import isil as IS
    tel = str(A.get("tel", "Bakır")) if A.get("_on_tel") else "Bakır"; cp = 903.0 if tel.startswith("Alüm") else IS.CP_CU
    Ta = float(I["T_ortam"]); Ts0, Ts1 = _alt(I["T_sargi"]), _ust(I["T_sargi"]); mcp = max(float(I["m_cu"]) * cp, 1e-9); Pcu = float(s["Pcu"])
    t_son = max(1.5 * tf, min(3 * tau, 20 * tf)); Z = []
    for k in range(n):
        tt = t_son * k / (n - 1); alt = Ta + (Ts0 - Ta) * (1 - math.exp(-tt / tau)); ust = max(alt, min(Ta + Pcu * tt / mcp, Ts1)); Z.append((tt, alt, ust))
    return Z


def isil(A, s):
    I = s["isil"]; sin = I.get("sinif")
    D = [("Ortam", I["T_ortam"]), ("Dış yüzey", I["T_govde"]), ("Stator demiri", I["T_demir"]), ("Sargı (kararlı)", I["T_sargi"])]
    if I.get("T_sargi_tfull"): D.append(("Sargı, %s s sonra" % sy(I["tfull"], 0), I["T_sargi_tfull"]))
    Z = isil_zaman(A, s)

    def ciz(f, t):
        ax = f.add_subplot(1, 2, 1) if Z else f.add_subplot(1, 1, 1); tar = ["", "///", "...", "xx", "\\\\"]
        for i, (ad, x) in enumerate(D):
            u, a_ = _ust(x), _alt(x)
            ax.barh(i, u, color=t["panel2"], edgecolor=t["yazi"], hatch=tar[i % len(tar)])
            ax.text(u, i, "  %s C" % (sy(u, 0) if abs(u - a_) < 0.5 else "%s – %s" % (sy(a_, 0), sy(u, 0))), va="center", color=t["yazi"], fontsize=8, fontweight="bold")
            if abs(u - a_) >= 0.5: ax.plot([a_], [i], marker="|", ms=14, mew=2, color=t["yazi"], label="_alt")
        ax.set_yticks(range(len(D))); ax.set_yticklabels([x[0] for x in D]); ax.invert_yaxis()
        top = max(_ust(x) for _, x in D)
        if sin:
            ax.axvline(sin, color=t["yazi"], ls=(0, (6, 3)), lw=1.1, label="_sinif")
            ax.annotate("Emaye sınıfı %d C" % sin, (sin, 1.0), xycoords=("data", "axes fraction"), xytext=(-3, -2), textcoords="offset points", ha="right", va="top",
                        fontsize=7.5, fontweight="bold", color=t["yazi"], rotation=90)
        ax.set_xlim(0, max(top, sin or 0) * 1.28)
        _suz(ax, t, "Düğüm sıcaklıkları, kararlı\n(çubuk = üst değer, | = alt değer)", "Sıcaklık (C)", "")
        if Z:
            b = f.add_subplot(1, 2, 2); tt = [z[0] for z in Z]
            b.plot(tt, [z[1] for z in Z], "-", color=t["vurgu"], lw=1.8, marker="o", ms=2.5, markevery=12, label="Alt sınır: bütün kütle birlikte ısınır (C)")
            b.plot(tt, [z[2] for z in Z], "--", color=t["yazi"], lw=1.4, marker="s", ms=2.5, markevery=(6, 12), label="Üst sınır: bakır ısı vermez (C)")
            tf = float(I["tfull"]); b.axvline(tf, color=t["yazi"], lw=0.9, ls=(0, (2, 2)), label="_tf")
            b.annotate("tam yük süresi %s s" % sy(tf, 0), (tf, 0.62), xycoords=("data", "axes fraction"), xytext=(4, 0), textcoords="offset points", va="center", fontsize=7.5,
                       fontweight="bold", color=t["yazi"], bbox=dict(boxstyle="round,pad=0.15", fc=t["panel"], ec="none", alpha=0.8), zorder=20)
            if sin: _yatay(b, t, sin, "Emaye sınıfı %d C" % sin, x_kesir=0.99, ha="right")
            _suz(b, t, "Sargı sıcaklığı, zamanla\n(τ = %s s)" % sy(I["tau"], 0), "Süre (s)", "Sargı sıcaklığı (C)"); _lejant(b, t, loc="lower right")
        f.suptitle("Isıl model yaklaşıktır (sargı içi iletim ve gövdeye / kola iletim yok; dış rotorda kötümser). Direnç bu sargı sıcaklığında alındı.", color=t["soluk"], fontsize=8, x=0.01, ha="left")

    def veri():
        b = ["Düğüm", "Sıcaklık alt (C)", "Sıcaklık üst (C)", "Emaye sınıfı (C)"]
        r = [[ad, _alt(x), _ust(x), sin or ""] for ad, x in D]
        if Z:
            r.append(["", "", "", ""]); r.append(["Süre (s)", "Sargı, alt sınır (C)", "Sargı, üst sınır (C)", ""])
            r += [[z[0], z[1], z[2], ""] for z in Z]
        return b, r
    return ciz, veri


# ------------------------------------------------------------------ rapor (beyaz zemin, siyah çizgi)
RAPOR_TEMA = dict(panel="#ffffff", panel2="#f2f2f2", yazi="#111111", soluk="#444444", kenar="#999999", izgara="#e2e2e2", vurgu="#111111", uyari="#ffd76e")


def png(cizici, boy=(9, 4.2)):
    """rapor için: cizici(fig, t) -> data:image/png;base64"""
    import io, base64
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    f = Figure(figsize=boy, dpi=110); FigureCanvasAgg(f); f.set_facecolor("#ffffff"); cizici(f, RAPOR_TEMA)
    try: f.tight_layout(rect=(0, 0, 1, 0.96) if f._suptitle else None)
    except Exception: pass
    b = io.BytesIO(); f.savefig(b, format="png", facecolor="#ffffff"); return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()
