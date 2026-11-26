# tez 72/28: yarım kalan yüksüz taramadan (23 nokta, 0..165 el. derece) en küçük karelerle tek harmonikler -> psi1 ve KE (yıldız: hat a-b, 60 derece pencere)
import sys, json, csv, math, numpy as np
sys.path.insert(0, "/mnt/user-data/outputs/lljoye/eski_program"); sys.path.insert(0, "."); sys.path.insert(0, "../yeni")
import motor_analiz as M, motor_hesap as H, motor_sablon as SB
R_ = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open("sade/tez72k/yuksuz.csv"))]; p = 14
th = np.radians([r["aci_mek"] * p for r in R_]); hs = [1, 3, 5, 7, 9, 11]
Mx = np.column_stack([f(h * th) for h in hs for f in (np.cos, np.sin)])
kat = {x: np.linalg.lstsq(Mx, np.array([r[x] for r in R_]), rcond=None)[0] for x in ("la", "lb", "lc")}
art = max(float(np.max(np.abs(Mx @ kat[x] - np.array([r[x] for r in R_])))) for x in kat)
t = np.radians(np.arange(0, 360, 1.0)); Mt = np.column_stack([f(h * t) for h in hs for f in (np.cos, np.sin)])
la, lb = Mt @ kat["la"], Mt @ kat["lb"]; hat = la - lb
KE = max(abs(hat[(k + 60) % 360] - hat[k]) for k in range(360)) / (math.radians(60) / p); psi1 = math.hypot(kat["la"][0], kat["la"][1])
A = [s["A"] for k, s in SB.SABLONLAR.items() if "72 oluk" in k][0]; R = M.analiz(dict(A)); X = R.X; Mz = H.malzemeler(R.i)
bh = lambda m: (list(map(list, zip(*H.bh_noktalari(m)))) if m and H.bh_noktalari(m) else None)
m = dict(E={k: v for k, v in R.E.items() if isinstance(v, (int, float, str, bool))}, G={k: v for k, v in X["G"].items() if isinstance(v, (int, float, bool))},
         W={k: v for k, v in X["W"].items() if isinstance(v, (int, float, str, bool))}, Br=X["Br"], mur=X["mur"], ucgen=bool(X["ucgen"]),
         bh=dict(sac=bh(Mz["sac"]), dis=bh(Mz["dis"]), rc=bh(Mz["rc"]), hl=bh(Mz.get("hl"))), kfe=R.E.get("kfe"), kfe_r=R.E.get("kfe_r"),
         femm=dict(KE=KE, psi1=psi1, not_="23 noktadan en küçük kareler (kaba ağ, yalnız yüksüz)", eski=dict(KE=R.ans["KE"])))
json.dump(m, open("tez72_kayit.json", "w"))
from devre import coz
r = coz(m); m2 = dict(m, E=dict(m["E"], egiklik=1.0)); r2 = coz(m2)
print("tez72 FEMM (eğiksiz): KE %.4f psi1 %.5f (uydurma artığı en çok %.1e Wb) | model eğiksiz KE %.4f (%+.1f%%), ksat %.3f Bry %.2f Bt %.2f | 1 oluk eğik: model %.4f, FEMM x aynı oran %.4f | tez föyü %.4f | eski program %.4f"
      % (KE, psi1, art, r["KE"], (r["KE"] / KE - 1) * 100, r["ksat"], r["Bry"], r["Bt"], r2["KE"], KE * r2["KE"] / r["KE"], 1.059, R.ans["KE"]))
