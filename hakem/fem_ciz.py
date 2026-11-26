import sys, math, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
def oku(f):
    s = open(f, "rb").read().decode("latin-1").split("\n"); i = 0; P = []; SG = []; AR = []; LB = []
    while i < len(s):
        t = s[i]
        for ad, hedef in (("[NumPoints]", P), ("[NumSegments]", SG), ("[NumArcSegments]", AR), ("[NumBlockLabels]", LB)):
            if t.startswith(ad):
                n = int(t.split("=")[1])
                for k in range(n): hedef.append(s[i + 1 + k].split("\t"))
                i += n
        i += 1
    return P, SG, AR, LB
f, cx, cy, yar, cik = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
P, SG, AR, LB = oku(f); X = [(float(p[0]), float(p[1])) for p in P]
fig, ax = plt.subplots(figsize=(9, 9))
for g in SG:
    a, b = X[int(g[0])], X[int(g[1])]; ax.plot([a[0], b[0]], [a[1], b[1]], "k-", lw=0.8)
for g in AR:
    a, b = X[int(g[0])], X[int(g[1])]; ang = math.radians(float(g[2]))
    d = math.hypot(b[0] - a[0], b[1] - a[1]); R = d / 2 / math.sin(ang / 2); mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    h = R * math.cos(ang / 2); ux, uy = -(b[1] - a[1]) / d, (b[0] - a[0]) / d; ox, oy = mx + ux * h, my + uy * h
    t0 = math.atan2(a[1] - oy, a[0] - ox); ts = [t0 + ang * k / 20 for k in range(21)]
    ax.plot([ox + R * math.cos(t) for t in ts], [oy + R * math.sin(t) for t in ts], "b-", lw=0.8)
for l in LB:
    x, y = float(l[0]), float(l[1])
    if abs(x - cx) < yar and abs(y - cy) < yar: ax.text(x, y, l[2], color="r", fontsize=9)
ax.set_xlim(cx - yar, cx + yar); ax.set_ylim(cy - yar, cy + yar); ax.set_aspect("equal"); ax.grid(True, lw=0.3); fig.savefig(cik, dpi=110)
