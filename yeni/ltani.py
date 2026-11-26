import json, math, sys, csv
from devre import coz
S = json.load(open("/mnt/user-data/outputs/lljoye/hakem/set.json"))
def oku(f): return [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(f))]
def faz(th, y):  # temel dalga fazı
    a = sum(v * math.cos(math.radians(t)) for t, v in zip(th, y)); b = sum(v * math.sin(math.radians(t)) for t, v in zip(th, y)); return math.degrees(math.atan2(b, a)), math.hypot(a, b) * 2 / len(y)
for ad in sys.argv[1:]:
    m = S[ad]; kl = "/mnt/user-data/outputs/lljoye/hakem/sade/" + ad; p = int(m["E"]["P"]) // 2
    Y = oku(kl + "/yuksuz.csv"); Z = oku(kl + "/yuklu.csv"); I = json.load(open(kl + "/bilgi.json"))["I"]
    ad_ = (len(Y) - 1) // (len(Z) - 1)
    thf = [r["aci_mek"] * p for r in Y][:-1]; f0, _ = faz(thf, [r["la"] for r in Y][:-1])
    r0 = coz(m, akim=(0, 0, 0), n_aci=72); rI = coz(m, akim=(I, -I, 0), n_aci=72); rN = coz(m, akim=(-I, I, 0), n_aci=72)
    g0, _ = faz(r0["acilar"][:36], r0["lam"][0][:36])
    print(ad, "faz FEMM %.1f yeni %.1f" % (f0, g0))
    kay = round((f0 - g0) / 5)       # yeni = FEMM açı ekseninde kaydırma (5 derecelik örnek)
    print("  el.açı   FEMM dL/I   yeni(+I)    yeni(-I)   | la0 FEMM   yeni")
    for k, z in enumerate(Z):
        th = z["aci_mek"] * p; j = (int(round(th / 5)) - kay) % 72; j2 = (int(round(th / 5)) + kay) % 72
        d = (z["la"] - Y[k * ad_]["la"]) / I
        print("  %6.1f  %.3e  %.3e  %.3e | %+.4e %+.4e %+.4e" % (th, d, (rI["lam"][0][j] - r0["lam"][0][j]) / I, (rN["lam"][0][j] - r0["lam"][0][j]) / -I, Y[k * ad_]["la"], r0["lam"][0][j], r0["lam"][0][j2]))
