# -*- coding: utf-8 -*-
"""FEMM yüksüz çözümde rotor kabı: mıknatıs merkezleri arası integral H.dl (ilk 4 kesit) ve bir kutup adımında B/H profili. python3.12 kap_olc.py <ad> ..."""
import hat, os, math, json, shutil, sys
S = json.load(open("set.json"))
for ad in sys.argv[1:]:
    m = S[ad]; G = m["G"]; E = m["E"]; P = int(E["P"]); out = G["out"]; hry = G["hry"]
    rin = G["ra"] + G["lm"] if out else G["ra"] - G["lm"]; rm = rin + (hry / 2 if out else -hry / 2); tp = 360.0 / P
    kl = "/tmp/hk/can_" + ad; os.makedirs(kl, exist_ok=True); w = hat.HK.win(kl).replace("\\", "\\\\")
    if not os.path.exists(kl + "/t.ans"):
        shutil.copy("sade/%s/motor.fem" % ad, kl + "/motor.fem"); hat.femm(kl, 'open("%s\\\\motor.fem")\nmi_saveas("%s\\\\t.fem"); mi_analyze(1)\nquit()\n' % (w, w))
    pt = lambda r, a: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
    lua = 'open("%s\\\\t.fem"); mi_loadsolution()\nfp = openfile("%s\\\\c.txt", "w")\n' % (w, w)
    for j in range(4):
        lua += "mo_clearcontour()\n" + "".join("mo_addcontour(%r, %r)\n" % pt(rm, (j + i / 60) * tp) for i in range(61)) + 'v1, v2 = mo_lineintegral(1); write(fp, format("kesit %d: %%.5g A\\n", v1))\n' % j
    lua += 'for k = 0, 24 do local a = k * %r * 3.14159265358979 / 180; local A_, bx, by, s_, e_, h1, h2 = mo_getpointvalues(%r * cos(a), %r * sin(a)); write(fp, format("%%.2f:%%.2f/%%.0fk ", k / 24, -bx * sin(a) + by * cos(a), (-h1 * sin(a) + h2 * cos(a)) / 1000)) end\n' % (tp / 24, rm, rm)
    lua += 'closefile(fp); quit()\n'; hat.femm(kl, lua)
    Fm = m["Br"] * G["lm"] / 1000 / (4e-7 * math.pi * m["mur"])
    print(ad, "P", P, "hry %.2f emb %.2f Fm %.0f" % (hry, E["emb"], Fm)); print(open(kl + "/c.txt").read()[:1200])
