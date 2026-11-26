import json, math, sys, time
from devre import coz
S = json.load(open("/mnt/user-data/outputs/lljoye/hakem/set.json"))
GL = [(0.1127016654, 0.2777777778), (0.5, 0.4444444444), (0.8872983346, 0.2777777778)]
print("%-10s | L-M: FEMM  yeni   fark%% | KT: FEMM  yeni  fark%% | KT/KE FEMM yeni" % "motor")
for ad, m in S.items():
    if len(sys.argv) > 1 and ad not in sys.argv[1:]: continue
    f = m["femm"]; I = json.load(open("/mnt/user-data/outputs/lljoye/hakem/sade/%s/bilgi.json" % ad))["I"]; p = int(m["E"]["P"]) // 2
    r0 = coz(m, akim=(0, 0, 0)); n = len(r0["acilar"])
    rI = coz(m, akim=(I, -I, 0))
    LmM = sum((rI["lam"][0][k] - r0["lam"][0][k]) / I for k in range(n)) / n
    W = [0.0] * n
    for x, w in GL:
        r = coz(m, akim=(x * I, -x * I, 0))
        for k in range(n): W[k] += w * I * (r["lam"][0][k] - r["lam"][1][k])
    k60 = n // 6; dth = math.radians(60) / p
    T60 = max(abs(W[(k + k60) % n] - W[k]) for k in range(n)) / dth; KT = T60 / I
    ke = coz(m)["KE"]
    print("%-10s | %.3e %.3e %+6.1f | %.5f %.5f %+5.1f | %.3f %.3f" % (ad, f["LmM"], LmM, (LmM / f["LmM"] - 1) * 100, f["KT"], KT, (KT / f["KT"] - 1) * 100, f["KT"] / f["KE"], KT / ke), flush=True)
