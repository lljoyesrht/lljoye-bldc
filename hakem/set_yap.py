# hakem seti: her motor için girdiler, eski programın geometri sözlüğü (karşılaştırma için), FEMM'de kullanılan malzeme eğrileri ve FEMM sonuçları
import sys, json, glob, os
sys.path.insert(0, "/mnt/user-data/outputs/lljoye/eski_program"); sys.path.insert(0, ".")
import motor_analiz as M, motor_hesap as H, motor_sablon as SB, isle
KAY = {"tez24": "24 oluk", "tez48": "48 oluk", "tez72": "72 oluk", "hyperion1": "Durum 1", "hyperion2": "Durum 2"}
S = {}
for d in sorted(glob.glob("sade/*/")):
    ad = os.path.basename(d.rstrip("/"))
    if not os.path.exists(d + "bitti.txt"): continue
    if ad in KAY: A = [s["A"] for k, s in SB.SABLONLAR.items() if KAY[ad] in k][0]
    else:
        f = glob.glob("motorlar/%s_*.json" % ad) or glob.glob("motorlar/*4S*.json"); dd = json.load(open(f[0], encoding="utf-8")); A = dd.get("A") or dd
    R = M.analiz(dict(A)); X = R.X; Mz = H.malzemeler(R.i)
    bh = lambda m: (list(map(list, zip(*H.bh_noktalari(m)))) if m and H.bh_noktalari(m) else None)
    S[ad] = dict(E={k: v for k, v in R.E.items() if isinstance(v, (int, float, str, bool))}, G={k: v for k, v in X["G"].items() if isinstance(v, (int, float, bool))},
                 W={k: v for k, v in X["W"].items() if isinstance(v, (int, float, str, bool))}, Br=X["Br"], mur=X["mur"], ucgen=bool(X["ucgen"]),
                 bh=dict(sac=bh(Mz["sac"]), dis=bh(Mz["dis"]), rc=bh(Mz["rc"]), hl=bh(Mz.get("hl"))), kfe=R.E.get("kfe"), kfe_r=R.E.get("kfe_r"),
                 eski_MD={k: v for k, v in X["MD"].items() if isinstance(v, float)}, femm=isle.isle(d.rstrip("/")))
json.dump(S, open("set.json", "w"), indent=0)
print(len(S), list(S))
