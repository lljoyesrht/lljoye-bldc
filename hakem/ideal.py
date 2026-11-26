# -*- coding: utf-8 -*-
"""FEMM'de bütün demir ideal (mu = 100000, doymaz) iken yüksüz akı taraması (15 el. derece adım) -> sade/<ad>/ideal.csv
Çekirdeğin doğrusal alan kısmını (kaynak.py) doymadan bağımsız sınamak için. python3.12 ideal.py <ad> ..."""
import sys, os, re, subprocess, shutil, json
import hakem as HK
def kos(ad, n=12):
    son = "%s/hakem/sade/%s" % (HK.KOK, ad); kl = "/tmp/hk/idl_%s" % ad; os.makedirs(kl, exist_ok=True)
    P = json.load(open(son + "/bilgi.json"))["P"]; shutil.copy(son + "/motor.fem", kl + "/motor.fem")
    txt = open(kl + "/motor.fem", "rb").read().decode("latin-1")
    sec = [x for x in sorted(set(re.findall(r'<BlockName> = "([^"]*)"', txt))) if x.split(" ")[0] in ("St", "Dis", "Rot", "Halka", "Mil")]
    w = HK.win(kl).replace("\\", "\\\\"); adim = 360.0 / P / n
    lua = 'open("%s\\\\motor.fem")\n' % w
    for x in sec: lua += 'mi_clearbhpoints("%s"); mi_modifymaterial("%s", 1, 100000); mi_modifymaterial("%s", 2, 100000)\n' % (x, x, x)
    lua += 'fp = openfile("%s\\\\ideal.csv", "w"); write(fp, "aci_mek,la,lb,lc\\n"); closefile(fp)\nfor k = 0, %d do\n mi_saveas("%s\\\\t.fem"); mi_analyze(1); mi_loadsolution()\n' % (w, n, w)
    lua += ' i1, v1, la = mo_getcircuitproperties("A"); i2, v2, lb = mo_getcircuitproperties("B"); i3, v3, lc = mo_getcircuitproperties("C"); mo_close()\n'
    lua += ' fp = openfile("%s\\\\ideal.csv", "a"); write(fp, format("%%.6f,%%.8g,%%.8g,%%.8g\\n", k * %r, la, lb, lc)); closefile(fp)\n' % (w, adim)
    lua += ' mi_selectgroup(2); mi_moverotate(0, 0, %r); mi_clearselected()\nend\nquit()\n' % adim
    open(kl + "/i.lua", "w").write(lua)
    if os.path.exists(kl + "/ideal.csv"): os.remove(kl + "/ideal.csv")
    env = dict(os.environ, WINEDEBUG="-all", WINEPREFIX="/root/.wine_femm")
    subprocess.run(["xvfb-run", "-a", "wine", HK.FEMM, "-lua-script=" + HK.win(kl) + "\\i.lua", "-windowhide"], env=env, timeout=3000, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shutil.copy(kl + "/ideal.csv", son + "/ideal.csv")
if __name__ == "__main__":
    for ad in sys.argv[1:]: kos(ad); print("bitti", ad, flush=True)
