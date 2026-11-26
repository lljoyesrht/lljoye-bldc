# -*- coding: utf-8 -*-
"""FEMM yüksüz çözümde (başlangıç açısı) MMK düşümleri: integral H.dl seçilen yollar boyunca. python3.12 hat.py <ad>"""
import sys, os, subprocess, shutil, json, math
import hakem as HK
def femm(kl, lua):
    open(kl + "/h.lua", "w").write(lua)
    env = dict(os.environ, WINEDEBUG="-all", WINEPREFIX="/root/.wine_femm")
    subprocess.run(["xvfb-run", "-a", "wine", HK.FEMM, "-lua-script=" + HK.win(kl) + "\\h.lua", "-windowhide"], env=env, timeout=900, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def kos(ad):
    son = "%s/hakem/sade/%s" % (HK.KOK, ad); kl = "/tmp/hk/hat_%s" % ad; os.makedirs(kl, exist_ok=True)
    S = json.load(open("set.json"))[ad]; G, E = S["G"], S["E"]; out = G["out"]; sg = -1 if out else 1
    rs = G["rs"]; h01 = E["Hs0"] + E["Hs1"]; rdip = rs + sg * G["hdis"]; rorta = rs + sg * (h01 + (G["hdis"] - h01) / 2); ryok = (G["r2"] + G["ry"]) / 2
    w = HK.win(kl).replace("\\", "\\\\")
    if not os.path.exists(kl + "/t.ans"):
        shutil.copy(son + "/motor.fem", kl + "/motor.fem"); femm(kl, 'open("%s\\\\motor.fem")\nmi_saveas("%s\\\\t.fem"); mi_analyze(1)\nquit()\n' % (w, w))
    # 1) diş ortası yarıçapında çember taraması -> en çok akı taşıyan dişin açısı
    n = 720
    lua = 'open("%s\\\\t.fem"); mi_loadsolution()\nfp = openfile("%s\\\\cember.txt", "w")\n' % (w, w)
    lua += 'for k = 0, %d do local a = k * 6.283185307179586 / %d; local A_, bx, by = mo_getpointvalues(%r * cos(a), %r * sin(a)); write(fp, format("%%.5g ", bx * cos(a) + by * sin(a))) end closefile(fp); quit()\n' % (n - 1, n, rorta, rorta)
    femm(kl, lua); Br = [float(x) for x in open(kl + "/cember.txt").read().split()]
    Q = int(E["Q"]); en = None
    for j in range(Q):          # dişler eşit aralıklı; ofseti bul: |Br| toplamı en büyük olan ızgara
        pass
    k0 = max(range(n), key=lambda k: abs(Br[k])); kom = 360.0 / Q
    # dişin merkezi: |Br| > yarı tepe olan bölgenin ortası
    lo = k0; hi = k0
    while abs(Br[(lo - 1) % n]) > 0.5 * abs(Br[k0]): lo -= 1
    while abs(Br[(hi + 1) % n]) > 0.5 * abs(Br[k0]): hi += 1
    ac = (lo + hi) / 2 * 360.0 / n
    pt = lambda r, a: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
    yollar = {}
    yollar["dis_govde (uçtan dibe)"] = [pt(rs + sg * (h01 + 0.02), ac), pt(rdip, ac)]
    yollar["dis_basi 1 (yüz +0.02 .. +0.3 mm)"] = [pt(rs + sg * 0.02, ac), pt(rs + sg * 0.3, ac)]
    yollar["dis_basi 2 (+0.3 mm .. gövde başı)"] = [pt(rs + sg * 0.3, ac), pt(rs + sg * (h01 + 0.02), ac)]
    for yan in (0.25, 0.45):
        da = math.degrees(yan * G["wt1"] / rs)
        yollar["dis_basi, eksenden %.2f wt yanda (+0.3 .. gövde başı)" % yan] = [pt(rs + sg * 0.3, ac + da), pt(rs + sg * (h01 + 0.02), ac + da)]
        yollar["dis govde, eksenden %.2f wt yanda" % yan] = [pt(rs + sg * (h01 + 0.02), ac + da), pt(rdip, ac + da)]
    bet = math.degrees(G["wt1"] / 2 / rs); uc = math.degrees((G["ts"] - E["Bs0"]) / 2 / rs); rk = rs + sg * E["Hs0"] / 2
    for ad_, s in (("kanat + (kökten uca)", 1), ("kanat - (kökten uca)", -1)):
        yollar[ad_] = [pt(rk, ac + s * (bet + (uc - bet) * i / 8)) for i in range(9)]
    yollar["boyunduruk (diş ekseninden yarım oluk adımı)"] = [pt(ryok, ac + kom / 2 * i / 8) for i in range(9)]
    yollar["boyunduruk (bir oluk adımı)"] = [pt(ryok, ac + kom * i / 12) for i in range(13)]
    lua = 'open("%s\\\\t.fem"); mi_loadsolution()\nfp = openfile("%s\\\\hat.txt", "w")\n' % (w, w)
    for ad_, P_ in yollar.items():
        lua += "mo_clearcontour()\n" + "".join("mo_addcontour(%r, %r)\n" % p for p in P_) + 'v1, v2 = mo_lineintegral(1); write(fp, format("%.6g\\n", v1))\n'
    lua += 'closefile(fp); quit()\n'; femm(kl, lua)
    v = [float(x) for x in open(kl + "/hat.txt").read().split()]
    print(ad, "diş açısı %.2f°, diş ortası Br %.3f T" % (ac, Br[k0]))
    for (ad_, _), x in zip(yollar.items(), v): print("   %-48s %9.1f A" % (ad_, x))
if __name__ == "__main__":
    for ad in sys.argv[1:]: kos(ad)
