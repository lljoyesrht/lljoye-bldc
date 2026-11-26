# -*- coding: utf-8 -*-
"""FEMM yüksüz çözümde verilen yarıçaplarda çember boyunca |B| en büyük / ortalama. python3.12 yokla.py <ad> r1 r2 ..."""
import sys, os, subprocess, shutil, json
import hakem as HK
def kos(ad, rler, n=120, ideal=False, radyal=False):
    son = "%s/hakem/sade/%s" % (HK.KOK, ad); kl = "/tmp/hk/ykl_%s%s" % (ad, "_i" if ideal else ""); os.makedirs(kl, exist_ok=True)
    shutil.copy(son + "/motor.fem", kl + "/motor.fem"); w = HK.win(kl).replace("\\", "\\\\")
    import re
    txt = open(kl + "/motor.fem", "rb").read().decode("latin-1")
    sec = [x for x in sorted(set(re.findall(r'<BlockName> = "([^"]*)"', txt))) if x.split(" ")[0] in ("St", "Dis", "Rot", "Halka", "Mil")] if ideal else []
    lua = 'open("%s\\\\motor.fem")\n' % w + "".join('mi_clearbhpoints("%s"); mi_modifymaterial("%s", 1, 100000); mi_modifymaterial("%s", 2, 100000)\n' % (x, x, x) for x in sec)
    lua += 'mi_saveas("%s\\\\t.fem"); mi_analyze(1); mi_loadsolution()\nfp = openfile("%s\\\\sonuc.txt", "w")\n' % (w, w)
    ifade = "bx * cos(a) + by * sin(a)" if radyal else "sqrt(bx*bx+by*by)"
    for r in rler:
        lua += ('for k = 0, %d do local a = k * 2 * 3.14159265358979 / %d; local A_, bx, by = mo_getpointvalues(%r * cos(a), %r * sin(a)); write(fp, format("%%.5g ", IFADE)) end write(fp, "\\n")\n').replace("IFADE", ifade) % (n - 1, n, r, r)
    lua += 'closefile(fp); quit()\n'; open(kl + "/y.lua", "w").write(lua)
    env = dict(os.environ, WINEDEBUG="-all", WINEPREFIX="/root/.wine_femm")
    subprocess.run(["xvfb-run", "-a", "wine", HK.FEMM, "-lua-script=" + HK.win(kl) + "\\y.lua", "-windowhide"], env=env, timeout=900, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return [[float(x) for x in s.split()] for s in open(kl + "/sonuc.txt").read().strip().split("\n")]
if __name__ == "__main__":
    rl = [float(x) for x in sys.argv[2:]]
    for r, B in zip(rl, kos(sys.argv[1], rl)):
        s = sorted(B); print("r=%.2f  en büyük %.3f  %%95 %.3f  ortalama %.3f" % (r, s[-1], s[int(len(s) * 0.95)], sum(B) / len(B)), flush=True)
