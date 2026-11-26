# -*- coding: utf-8 -*-
"""Sade FEMM hakem taraması: eski programın çizimi + kısa tarama (yüksüz 180 el. derece, yüklü 180 el. derece).
Kullanım: python3.12 sade.py <motor.json | örnek adı parçası> [ad]"""
import sys, os, json, math, subprocess, time, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hakem as HK
F, M, KY = HK.F, HK.M, HK.KY

def betik(kl_win, P, I, n1=24, n2=12):
    el180 = 360.0 / P
    return """
klasor = "%s/"
function coz()
  mi_saveas(klasor .. "t.fem"); mi_analyze(1); mi_loadsolution()
  mo_groupselectblock(2); local T = mo_blockintegral(22); mo_clearblock()
  local i1, v1, la = mo_getcircuitproperties("A")
  local i2, v2, lb = mo_getcircuitproperties("B")
  local i3, v3, lc = mo_getcircuitproperties("C")
  mo_close()
  return T, la, lb, lc
end
function tara(dosya, n, adim)
  local fp = openfile(klasor .. dosya, "w"); write(fp, "aci_mek,T,la,lb,lc\\n"); closefile(fp)
  for k = 0, n do
    local T, la, lb, lc = coz()
    fp = openfile(klasor .. dosya, "a"); write(fp, format("%%.6f,%%.8g,%%.8g,%%.8g,%%.8g\\n", k * adim, T, la, lb, lc)); closefile(fp)
    if k < n then mi_selectgroup(2); mi_moverotate(0, 0, adim); mi_clearselected() end
  end
  mi_selectgroup(2); mi_moverotate(0, 0, -n * adim); mi_clearselected()
end
tara("yuksuz.csv", %d, %.9f)
mi_modifycircprop("A", 1, %.6f); mi_modifycircprop("B", 1, %.6f); mi_modifycircprop("C", 1, 0)
tara("yuklu.csv", %d, %.9f)
fp = openfile(klasor .. "bitti.txt", "w"); write(fp, "ok\\n"); closefile(fp)
quit()
""" % (kl_win.replace("\\", "/"), n1, el180 / n1, I, -I, n2, el180 / n2)

def kos(A, ad, zaman=7000):
    son = "%s/hakem/sade/%s" % (HK.KOK, ad); os.makedirs(son, exist_ok=True)
    R = M.analiz(dict(A))
    if R.hata: raise RuntimeError(R.hata)
    if not os.path.exists(son + "/bitti.txt"):
        kl = "/tmp/hk/" + ad; shutil.rmtree(kl, ignore_errors=True); os.makedirs(kl)
        I = float(R.ans["Irms"]) * (math.sqrt(3) if R.X.get("ucgen") else 1.0)     # üçgende sargı akımı -> eşdeğer; sadece ölçek
        KY.satir = []; F.femm_ciz(R, HK.win(kl) + "\\motor.fem")
        open(kl + "/kos.lua", "w", encoding="latin-1", errors="replace").write("\n".join(KY.satir) + "\n" + betik(HK.win(kl), int(R.E["P"]), I))
        json.dump(dict(I=I, P=int(R.E["P"]), Q=int(R.E["Q"]), L=R.E["L"], ucgen=bool(R.X.get("ucgen")), eski={k: R.ans.get(k) for k in ("KE", "Bg", "Bt", "L1", "Lad", "R1", "n0", "KTr", "Irms", "T", "n")}),
                  open(kl + "/bilgi.json", "w"))
        env = dict(os.environ, WINEDEBUG="-all", WINEPREFIX="/root/.wine_femm"); t0 = time.time()
        subprocess.run(["xvfb-run", "-a", "wine", HK.FEMM, "-lua-script=" + HK.win(kl) + "\\kos.lua", "-windowhide"], env=env, timeout=zaman, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for f in ("yuksuz.csv", "yuklu.csv", "bitti.txt", "bilgi.json", "motor.fem", "kos.lua"):
            if os.path.exists(kl + "/" + f): shutil.copy(kl + "/" + f, son + "/" + f)
        open(son + "/sure.txt", "w").write("%.0f s\n" % (time.time() - t0))
    return R, son

if __name__ == "__main__":
    a = sys.argv[1]
    if a.endswith(".json"):
        d = json.load(open(a, encoding="utf-8")); A = d.get("A") or d; ad = sys.argv[2]
    else:
        import motor_sablon as SB
        A = [s["A"] for k, s in SB.SABLONLAR.items() if a in k][0]; ad = sys.argv[2] if len(sys.argv) > 2 else "ornek_" + a.replace(" ", "_")
    R, son = kos(A, ad); print(ad, open(son + "/sure.txt").read().strip(), os.path.exists(son + "/bitti.txt"))
