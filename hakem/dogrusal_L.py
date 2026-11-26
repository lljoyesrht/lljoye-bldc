"""Mıknatıs kapalı (Hc = 0), küçük akım (ia = +i, ib = -i): doymamış L - M için FEMM hakemi. Tek çözüm / motor."""
import sys, os, json, subprocess, shutil, re, time
import hakem as HK
def kos(ad, i=None):
    src = "/mnt/user-data/outputs/lljoye/hakem/sade/" + ad; kl = "/tmp/hk/L_" + ad; os.makedirs(kl, exist_ok=True)
    shutil.copy(src + "/motor.fem", kl + "/motor.fem")
    mik = re.search(r'<BlockName> = "(Mik [^"]*)"', open(kl + "/motor.fem", encoding="latin-1").read()).group(1)
    I = json.load(open(src + "/bilgi.json"))["I"]; i = i or I / 50
    w = HK.win(kl).replace("\\", "\\\\")
    open(kl + "/kos.lua", "w").write('''open("%s\\\\motor.fem")
mi_modifymaterial("%s", 3, 0)
mi_modifycircprop("A", 1, %r)
mi_modifycircprop("B", 1, %r)
mi_modifycircprop("C", 1, 0)
mi_saveas("%s\\\\L.fem")
mi_analyze(1)
mi_loadsolution()
ia, va, fa = mo_getcircuitproperties("A")
ib, vb, fb = mo_getcircuitproperties("B")
f = openfile("%s\\\\L.txt", "w")
write(f, ia, " ", fa, " ", ib, " ", fb, "\\n")
closefile(f)
quit()
''' % (w, mik, i, -i, w, w))
    env = dict(os.environ, WINEDEBUG="-all", WINEPREFIX="/root/.wine_femm"); t0 = time.time()
    try: subprocess.run(["xvfb-run", "-a", "wine", HK.FEMM, "-lua-script=" + HK.win(kl) + "\\kos.lua", "-windowhide"], env=env, timeout=900, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e: print(ad, "hata", e)
    if os.path.exists(kl + "/L.txt"):
        ia, fa, ib, fb = [float(x) for x in open(kl + "/L.txt").read().split()]
        r = dict(i=ia, LmM0=fa / ia, sure=time.time() - t0); json.dump(r, open(src + "/L0.json", "w")); print(ad, r, flush=True)
    else: print(ad, "sonuç yok", time.time() - t0, flush=True)
if __name__ == "__main__":
    for ad in sys.argv[1:]: kos(ad)
