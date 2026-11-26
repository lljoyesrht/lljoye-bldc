# -*- coding: utf-8 -*-
"""FEMM deneyi: seçilen malzemeleri doğrusal (mu=5000) yapıp tek açıda yüklü - yüksüz akı farkından L-M.
python3.12 deney.py <ad> <önek,önek|-> [açı_mek]   önek: St, Dis, Rot, Halka (malzeme adının başı)"""
import sys, os, re, subprocess, shutil, json
import hakem as HK
def kos(ad, onek, aci=0.0, etiket="d"):
    son = "%s/hakem/sade/%s" % (HK.KOK, ad); kl = "/tmp/hk/dny_%s_%s" % (ad, etiket); os.makedirs(kl, exist_ok=True)
    shutil.copy(son + "/motor.fem", kl + "/motor.fem")
    txt = open(kl + "/motor.fem", "rb").read().decode("latin-1")
    adlar = sorted(set(re.findall(r'<BlockName> = "([^"]*)"', txt)))
    sec = [x for x in adlar if any(x.startswith(o + " ") for o in onek)]
    I = json.load(open(son + "/bilgi.json"))["I"]; w = HK.win(kl).replace("\\", "\\\\")
    lua = 'open("%s\\\\motor.fem")\n' % w
    for x in sec: lua += 'mi_clearbhpoints("%s"); mi_modifymaterial("%s", 1, 5000); mi_modifymaterial("%s", 2, 5000)\n' % (x, x, x)
    if aci: lua += 'mi_selectgroup(2); mi_moverotate(0, 0, %r); mi_clearselected()\n' % aci
    lua += 'fp = openfile("%s\\\\sonuc.txt", "w")\n' % w
    for i in (0.0, I, -I):
        lua += 'mi_modifycircprop("A", 1, %r); mi_modifycircprop("B", 1, %r); mi_modifycircprop("C", 1, 0)\n' % (i, -i)
        lua += 'mi_saveas("%s\\\\t.fem"); mi_analyze(1); mi_loadsolution()\ni1, v1, la = mo_getcircuitproperties("A"); mo_close(); write(fp, format("%%.8g ", la))\n' % w
    lua += 'closefile(fp); quit()\n'
    open(kl + "/d.lua", "w").write(lua)
    if os.path.exists(kl + "/sonuc.txt"): os.remove(kl + "/sonuc.txt")
    env = dict(os.environ, WINEDEBUG="-all", WINEPREFIX="/root/.wine_femm")
    subprocess.run(["xvfb-run", "-a", "wine", HK.FEMM, "-lua-script=" + HK.win(kl) + "\\d.lua", "-windowhide"], env=env, timeout=1500, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    l0, lp, ln = [float(x) for x in open(kl + "/sonuc.txt").read().split()]
    return dict(sec=sec, la0=l0, Lp=(lp - l0) / I, Ln=(ln - l0) / -I)
if __name__ == "__main__":
    ad = sys.argv[1]; aci = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
    for k, grup in enumerate(sys.argv[2].split("/")):
        r = kos(ad, [] if grup == "-" else grup.split(","), aci, str(k)); print(ad, grup, "la0 %.4e  L(+I) %.3e  L(-I) %.3e" % (r["la0"], r["Lp"], r["Ln"]), r["sec"], flush=True)
