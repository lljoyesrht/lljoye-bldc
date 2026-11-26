# -*- coding: utf-8 -*-
"""FEMM'de mıknatıs kapalı (Hc=0), küçük akımla doğrusal endüktans: L - M = la / I  (ia=+I, ib=-I)"""
import sys, os, re, subprocess, shutil, json
import hakem as HK
def kos(ad, I=None):
    son = "%s/hakem/sade/%s" % (HK.KOK, ad); kl = "/tmp/hk/ldg_" + ad; os.makedirs(kl, exist_ok=True)
    shutil.copy(son + "/motor.fem", kl + "/motor.fem")
    txt = open(kl + "/motor.fem", "rb").read().decode("latin-1")
    mik = sorted(set(re.findall(r'<BlockName> = "(Mik[^"]*)"', txt)))
    I = I or json.load(open(son + "/bilgi.json"))["I"] / 100
    lua = 'open("%s\\\\motor.fem")\n' % HK.win(kl).replace("\\", "\\\\") + "".join('mi_modifymaterial("%s", 3, 0)\n' % x for x in mik)
    lua += 'mi_modifycircprop("A", 1, %r); mi_modifycircprop("B", 1, %r); mi_modifycircprop("C", 1, 0)\n' % (I, -I)
    lua += 'mi_saveas("%s\\\\t.fem"); mi_analyze(1); mi_loadsolution()\n' % HK.win(kl).replace("\\", "\\\\")
    lua += 'i1, v1, la = mo_getcircuitproperties("A"); i2, v2, lb = mo_getcircuitproperties("B")\n'
    lua += 'fp = openfile("%s\\\\sonuc.txt", "w"); write(fp, format("%%.8g %%.8g %%.8g", i1, la, lb)); closefile(fp); quit()\n' % HK.win(kl).replace("\\", "\\\\")
    open(kl + "/l.lua", "w").write(lua)
    env = dict(os.environ, WINEDEBUG="-all", WINEPREFIX="/root/.wine_femm")
    subprocess.run(["xvfb-run", "-a", "wine", HK.FEMM, "-lua-script=" + HK.win(kl) + "\\l.lua", "-windowhide"], env=env, timeout=900, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    i, la, lb = [float(x) for x in open(kl + "/sonuc.txt").read().split()]
    json.dump(dict(I=i, LmM=la / i, lb=lb), open(son + "/ldogr.json", "w")); return la / i
if __name__ == "__main__":
    for ad in sys.argv[1:]: print(ad, "%.4e" % kos(ad), flush=True)
