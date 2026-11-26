# -*- coding: utf-8 -*-
"""Var olan sade/<ad>/motor.fem'i ağ boyunu değiştirerek yeniden tarar (ağır modeller için). Sonuç sade/<ad2>/
python3.12 yeniden.py <ad> <ad2> <bolen> [akilli=1]   bolen<1: ağ kabalaşır"""
import sys, os, json, shutil, subprocess, time
import hakem as HK, sade
def kos(ad, ad2, bolen, akilli=1):
    son = "%s/hakem/sade/%s" % (HK.KOK, ad); son2 = "%s/hakem/sade/%s" % (HK.KOK, ad2); kl = "/tmp/hk/yn_" + ad2
    shutil.rmtree(kl, ignore_errors=True); os.makedirs(kl); os.makedirs(son2, exist_ok=True)
    B = json.load(open(son + "/bilgi.json"))
    sat = open(son + "/motor.fem", "rb").read().decode("latin-1").split("\n"); i0 = [i for i, s in enumerate(sat) if s.startswith("[NumBlockLabels]")][0]
    for i in range(i0 + 1, i0 + 1 + int(sat[i0].split("=")[1])):
        a = sat[i].split("\t"); ms = float(a[3])
        if ms > 0: a[3] = repr(ms / bolen); sat[i] = "\t".join(a)
    sat = [("[DoSmartMesh] =  %d" % akilli) if s.startswith("[DoSmartMesh]") else s for s in sat]
    open(kl + "/motor.fem", "wb").write("\n".join(sat).encode("latin-1"))
    lua = 'open("%s\\\\motor.fem")\n' % HK.win(kl).replace("\\", "\\\\") + sade.betik(HK.win(kl), B["P"], B["I"])
    open(kl + "/kos.lua", "w", encoding="latin-1").write(lua); json.dump(B, open(kl + "/bilgi.json", "w"))
    env = dict(os.environ, WINEDEBUG="-all", WINEPREFIX="/root/.wine_femm"); t0 = time.time()
    try: subprocess.run(["xvfb-run", "-a", "wine", HK.FEMM, "-lua-script=" + HK.win(kl) + "\\kos.lua", "-windowhide"], env=env, timeout=6900, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired: pass
    for f in ("yuksuz.csv", "yuklu.csv", "bitti.txt", "bilgi.json", "motor.fem", "kos.lua"):
        if os.path.exists(kl + "/" + f): shutil.copy(kl + "/" + f, son2 + "/" + f)
    open(son2 + "/sure.txt", "w").write("%.0f s\n" % (time.time() - t0)); print(ad2, "%.0f s" % (time.time() - t0), os.path.exists(son2 + "/bitti.txt"))
if __name__ == "__main__": kos(sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 1)
