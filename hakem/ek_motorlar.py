# -*- coding: utf-8 -*-
"""Hakem seti için 16 ek motor (kapsam içi, 'tuhaf' geometriler). Çıktı: motorlar/E##_*.motor.json"""
import json, glob, sys, os
sys.path.insert(0, "/mnt/user-data/outputs/lljoye/eski_program")
IC = json.load(open(glob.glob("motorlar/T2_*")[0], encoding="utf-8"))["A"]
DIS = json.load(open(glob.glob("motorlar/T6_*")[0], encoding="utf-8"))["A"]
DUZ = "Düz (h₁ boyunca genişlik b₁)"; T1 = "1 - Paralel diş, düz dip"; T2 = "2 - Paralel diş, yuvarlak dip"
DIS = dict(DIS, oluk_tipi=T1, omuz=DUZ, offset=0.0, yuk="Sabit moment", sogutma="Fanlı")
def ic(**k): return dict(IC, **k)
def dis(**k): return dict(DIS, **k)
M = {
 "E01_3N2P_ic_minik": ic(Q=3, P=2, Sod=36, Sid=14, Rod=13, Rid=4, lm=2.5, L=15, Lr=15, wt=6, Hs0=.6, Hs1=.6, Hs2=5, Bs0=2, zs=60, nstr=1, dw=.3, V=12, Pr=20, nr=10000, nref=10000, emb=.85),
 "E02_6N4P_ic_hizli": ic(Q=6, P=4, Sod=50, Sid=24, Rod=22.4, Rid=8, lm=3, L=25, Lr=25, wt=6, Hs0=.8, Hs1=.8, Hs2=6, Bs0=2.2, zs=30, nstr=2, dw=.5, V=24, Pr=150, nr=12000, nref=12000),
 "E03_6N8P_dis": dis(Q=6, P=8, Sod=40, Sid=16, Rid=41, Rod=49, lm=2, L=10, Lr=10, wt=6, Hs0=.7, Hs1=.7, Hs2=6, Bs0=2.5, zs=40, nstr=1, dw=.4, V=12, Pr=30, nr=3000, nref=3000),
 "E04_9N8P_ic_ince_miknatis": ic(Q=9, P=8, Sod=50, Sid=26, Rod=25, Rid=10, lm=1.5, L=30, Lr=30, wt=5, Hs0=.6, Hs1=.7, Hs2=7, Bs0=2, zs=30, nstr=2, dw=.5, V=24, Pr=100, nr=3000, nref=3000),
 "E05_9N12P_dis_genis_agiz": dis(Q=9, P=12, Sod=26, Sid=10, Rid=27, Rod=32, lm=1.5, L=6, Lr=6, wt=3, Hs0=.5, Hs1=.3, Hs2=4, Bs0=3.5, zs=40, nstr=1, dw=.25, V=12, Pr=10, nr=4000, nref=4000, emb=.9, mag="N35"),
 "E06_12N16P_dis_gimbal": dis(Q=12, P=16, Sod=40, Sid=24, Rid=40.8, Rod=46.8, lm=1.5, L=8, Lr=8, wt=3.2, Hs0=.5, Hs1=.5, Hs2=5, Bs0=2, zs=100, nstr=1, dw=.2, V=12, Pr=5, nr=300, nref=300),
 "E07_12N10P_ic_kalin_miknatis": ic(Q=12, P=10, Sod=80, Sid=44, Rod=40, Rid=12, lm=8, L=40, Lr=40, wt=6, Hs0=1, Hs1=1, Hs2=11, Bs0=2.5),
 "E08_12N14P_dis_pabucsuz": dis(Q=12, P=14, Sod=60, Sid=24, Rid=62, Rod=76, lm=3, L=20, Lr=20, wt=6, Hs0=.3, Hs1=.01, Hs2=13, Bs0=9.4, zs=26, nstr=5, dw=.5, V=24, Pr=250, nr=2500, nref=2500),
 "E09_12N14P_dis_ince_uzun_pabuc": dis(Q=12, P=14, Sod=60, Sid=24, Rid=62, Rod=76, lm=3, L=20, Lr=20, wt=5, Hs0=.4, Hs1=.2, Hs2=13, Bs0=1.2, zs=26, nstr=5, dw=.5, V=24, Pr=250, nr=2500, nref=2500),
 "E10_18N16P_dis_yuvarlak_dip": dis(Q=18, P=16, Sod=60, Sid=30, Rid=61, Rod=71, lm=2.5, L=20, Lr=20, wt=4, Hs0=.6, Hs1=.6, Hs2=9, Bs0=2, zs=20, nstr=3, dw=.5, V=24, Pr=200, nr=2000, nref=2000, oluk_tipi=T2),
 "E11_18N20P_dis_ince_kap": dis(Q=18, P=20, Sod=50, Sid=34, Rid=50.6, Rod=54.6, lm=1.2, L=8, Lr=8, wt=2.8, Hs0=.4, Hs1=.4, Hs2=5, Bs0=1.6, zs=16, nstr=6, dw=.3, V=22, Pr=300, nr=5000, nref=5000, devre="Üçgen (Δ), 3 faz", mag="N48H"),
 "E12_24N20P_dis_dar_yay": dis(Q=24, P=20, Sod=90, Sid=60, Rid=91.2, Rod=104.2, lm=3, L=25, Lr=25, wt=5, Hs0=.8, Hs1=.8, Hs2=9, Bs0=2.5, emb=.6, zs=20, nstr=5, dw=.5, V=36, Pr=400, nr=1200, nref=1200),
 "E13_24N28P_gobek_halka_miknatis": dis(Q=24, P=28, Sod=110, Sid=80, Rid=111.2, Rod=122.2, lm=2.5, L=20, Lr=20, wt=6, Hs0=1, Hs1=.8, Hs2=9, Bs0=2.5, emb=1.0, zs=24, nstr=4, dw=.6, V=36, Pr=250, nr=300, nref=300),
 "E14_27N30P_gobek": dis(Q=27, P=30, Sod=150, Sid=116, Rid=151.4, Rod=165.4, lm=3, L=25, Lr=25, wt=7, Hs0=1, Hs1=1, Hs2=11, Bs0=3, zs=18, nstr=6, dw=.8, V=48, Pr=500, nr=250, nref=250),
 "E15_12N8P_ic_ferrit": ic(Q=12, P=8, Sod=70, Sid=38, Rod=37, Rid=10, lm=5, L=40, Lr=40, wt=5, Hs0=.8, Hs1=.8, Hs2=9, Bs0=2.5, mag="Ferrit Y30", zs=40, nstr=2, dw=.5, V=24, Pr=60, nr=3000, nref=3000, Top=60),
 "E16_9N6P_ic_som_celik": ic(Q=9, P=6, Sod=60, Sid=32, Rod=31, Rid=10, lm=3, L=30, Lr=30, wt=6.5, Hs0=1, Hs1=1, Hs2=8, Bs0=2.5, rcelik="Çelik 1018 / 1020", kfe_r=1.0, zs=30, nstr=3, dw=.5, V=24, Pr=150, nr=3000, nref=3000),
}
if __name__ == "__main__":
    import motor_analiz as MA
    for ad, A in M.items():
        json.dump(dict(surum="3.17", tur="analiz", ad=ad, A=A), open("motorlar/%s.motor.json" % ad, "w", encoding="utf-8"), ensure_ascii=False)
        try:
            R = MA.analiz(dict(A)); G = R.X["G"] if not R.hata else {}
            print("%-34s" % ad, ("HATA: " + str(R.hata)[:150]) if R.hata else "g %.2f hy %.2f hry %.2f Bt %.2f Bsy %.2f Bry %.2f Irms %.1f n %.0f fill %.2f" % (G["g"], G["hy"], G["hry"], R.ans["Bt"], R.ans["Bsy"], R.ans["Bry"], R.ans["Irms"], R.ans["n"], R.X["W"]["fill"]))
        except Exception as e: print("%-34s" % ad, "İSTİSNA", repr(e)[:200])
