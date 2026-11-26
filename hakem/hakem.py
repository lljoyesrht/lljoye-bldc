# -*- coding: utf-8 -*-
"""FEMM hakem: eski programın (v3.17, derlenmiş) FEMM çizimini ve tarama betiğini Lua'ya çevirip Wine altında FEMM'de koşturur."""
import sys, os, types, subprocess, json, time, shutil
KOK = "/mnt/user-data/outputs/lljoye"
FEMM = KOK + "/femm42/bin/femm.exe"

class Kayit(types.ModuleType):
    def __init__(self):
        super().__init__("femm_baglanti"); self.satir = []
    def __getattr__(self, n):
        if n.startswith("__"): raise AttributeError(n)
        def f(*a):
            if n in ("openfemm", "closefemm", "main_minimize", "main_restore", "main_resize"): return 0
            if n == "callfemm": self.satir.append(str(a[0])); return 0
            self.satir.append("%s(%s)" % (n, ", ".join(_lua(x) for x in a))); return 0
        return f

def _lua(x):
    if isinstance(x, str): return '"' + x.replace("\\", "/").replace('"', '\\"') + '"'
    if isinstance(x, bool): return "1" if x else "0"
    if x is None: return '"<None>"'
    return repr(float(x)) if isinstance(x, float) else str(x)

KY = Kayit(); sys.modules["femm_baglanti"] = KY
sys.path.insert(0, KOK + "/eski_program")
import motor_femm as F, motor_analiz as M

def win(p): return "Z:" + p.replace("/", "\\")

def kos(A, ad, hassas=False, zaman=3600):
    """A: girdiler. Dönüş: (R, Fsonuc, klasör)"""
    kl = "%s/hakem/kos/%s" % (KOK, ad); os.makedirs(kl, exist_ok=True)
    R = M.analiz(dict(A))
    if R.hata: raise RuntimeError(R.hata)
    son = kl + "/tarama_sonuc.txt"
    if not os.path.exists(son):
        KY.satir = []
        F.femm_ciz(R, win(kl) + "\\motor.fem")
        tar, nadim = F.tarama_betigi(R, win(kl), hassas=hassas, gri=False, resim=False)
        open(kl + "/kos.lua", "w", encoding="latin-1", errors="replace").write("\n".join(KY.satir) + "\n" + tar + "\nquit()\n")
        env = dict(os.environ, WINEDEBUG="-all", WINEPREFIX="/root/.wine_femm")
        t0 = time.time()
        subprocess.run(["xvfb-run", "-a", "wine", FEMM, "-lua-script=" + win(kl) + "\\kos.lua", "-windowhide"], env=env, timeout=zaman,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        open(kl + "/sure.txt", "w").write("%.0f s, %d adim\n" % (time.time() - t0, nadim))
    if not os.path.exists(son): raise RuntimeError("FEMM sonuç üretmedi: " + kl)
    return R, F.sonuc_oku(son), kl

if __name__ == "__main__":
    import motor_sablon as SB
    ad = sys.argv[1]
    A = [s["A"] for k, s in SB.SABLONLAR.items() if ad in k][0]
    R, Fs, kl = kos(A, "ornek_" + ad.replace(" ", "_"))
    print(open(kl + "/sure.txt").read().strip())
    print(json.dumps(Fs, ensure_ascii=False, default=str)[:1500])
    try:
        for r in F.karsilastirma(R, dict(Fs, **(F.ek_hesap(R, Fs, kl) or {}))): print(r)
    except Exception as e: print("karsilastirma:", repr(e))
