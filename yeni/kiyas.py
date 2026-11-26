import json, math, sys
from devre import coz
S = json.load(open("/mnt/user-data/outputs/lljoye/hakem/set.json"))
def psi1(lam, adim=2.0):
    n = len(lam[0]); a = sum(lam[0][k] * math.cos(math.radians(k * adim)) for k in range(n)) * 2 / n; b = sum(lam[0][k] * math.sin(math.radians(k * adim)) for k in range(n)) * 2 / n
    return math.hypot(a, b)
kw = dict(anlik=False) if "tek" in sys.argv else (dict(oluk_kacak=False) if "oksz" in sys.argv else {})
print("%-10s %7s %7s | %s" % ("motor", "KE%", "psi1%", "ksat Bt a"))
for ad, m in S.items():
    r = coz(m, **kw); f = m["femm"]
    print("%-10s %+7.1f %+7.1f | %.3f %.2f %.2f" % (ad, (r["KE"] / f["KE"] - 1) * 100, (psi1(r["lam"]) / f["psi1"] - 1) * 100, r["ksat"], r["Bt"], r["a"]))
