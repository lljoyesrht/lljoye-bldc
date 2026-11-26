# -*- coding: utf-8 -*-
"""Ağ sıklığı sınaması: motor.fem'in blok etiketlerindeki ağ boyunu küçültüp yüksüz akıyı 15 el. derece adımla yeniden tarar.
python3.12 inceag.py <ad> <demir_ag_mm> [bolen=2.5]  -> sade/<ad>/inceag.csv"""
import sys, os, re, subprocess, shutil, json, math
import hakem as HK
def kos(ad, demir, bolen=2.5, n=12):
    son = "%s/hakem/sade/%s" % (HK.KOK, ad); kl = "/tmp/hk/ince_%s" % ad; os.makedirs(kl, exist_ok=True)
    P = json.load(open(son + "/bilgi.json"))["P"]
    sat = open(son + "/motor.fem", "rb").read().decode("latin-1").split("\n"); i0 = [i for i, s in enumerate(sat) if s.startswith("[NumBlockLabels]")][0]
    nb = int(sat[i0].split("=")[1])
    for i in range(i0 + 1, i0 + 1 + nb):
        a = sat[i].split("\t"); ms = float(a[3])
        a[3] = repr(ms / bolen) if ms > 0 else (repr(demir) if a[2] in ("2", "3", "4", "5") else a[3]); sat[i] = "\t".join(a)
    open(kl + "/motor.fem", "wb").write("\n".join(sat).encode("latin-1")); w = HK.win(kl).replace("\\", "\\\\"); adim = 360.0 / P / n
    lua = 'open("%s\\\\motor.fem")\nfp = openfile("%s\\\\ince.csv", "w"); write(fp, "aci_mek,la,lb,lc,dugum\\n"); closefile(fp)\n' % (w, w)
    lua += 'for k = 0, %d do\n mi_saveas("%s\\\\t.fem"); mi_analyze(1); mi_loadsolution()\n' % (n, w)
    lua += ' i1, v1, la = mo_getcircuitproperties("A"); i2, v2, lb = mo_getcircuitproperties("B"); i3, v3, lc = mo_getcircuitproperties("C"); nn = mo_numnodes(); mo_close()\n'
    lua += ' fp = openfile("%s\\\\ince.csv", "a"); write(fp, format("%%.6f,%%.8g,%%.8g,%%.8g,%%d\\n", k * %r, la, lb, lc, nn)); closefile(fp)\n' % (w, adim)
    lua += ' mi_selectgroup(2); mi_moverotate(0, 0, %r); mi_clearselected()\nend\nquit()\n' % adim
    open(kl + "/i.lua", "w").write(lua)
    if os.path.exists(kl + "/ince.csv"): os.remove(kl + "/ince.csv")
    env = dict(os.environ, WINEDEBUG="-all", WINEPREFIX="/root/.wine_femm")
    subprocess.run(["xvfb-run", "-a", "wine", HK.FEMM, "-lua-script=" + HK.win(kl) + "\\i.lua", "-windowhide"], env=env, timeout=6500, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shutil.copy(kl + "/ince.csv", son + "/inceag.csv")
if __name__ == "__main__":
    kos(sys.argv[1], float(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 2.5); print("bitti", sys.argv[1])
