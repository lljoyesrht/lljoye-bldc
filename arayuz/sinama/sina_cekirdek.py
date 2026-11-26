# Çekirdek sınaması (Qt yok): python3 sinama/sina_cekirdek.py  -> sinama/cekirdek_sonuc.md
# 1) 28 hakem motoru analiz(A)'dan hatasız geçiyor mu  2) beş yük tipi  3) k_uretim  4) kullanıcı malzemesi
import os, sys, json, glob, time, traceback
from concurrent.futures import ProcessPoolExecutor
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ANA = os.path.dirname(KOK)
sys.path[:0] = [os.path.join(ANA, "yeni"), KOK]

def calis(is_):
    ad, A = is_
    sys.path[:0] = [os.path.join(ANA, "yeni"), KOK]
    os.environ["APPDATA"] = os.path.join(KOK, "sinama", "appdata")
    try:
        import kullanici_malzeme; kullanici_malzeme.yukle()
        import motor
        t = time.time(); s = motor.analiz(dict(A)); s["_sure"] = time.time() - t
        I = s.get("isil") or {}
        return ad, dict(hata="; ".join(s.get("hatalar") or ([s["hata"]] if "hata" in s else [])), n=s.get("n"), T=s.get("T"), eff=s.get("eff"), KE=s.get("KE"), Pfe=s.get("Pfe"),
                        Idc=s.get("Idc"), k=s.get("k_uretim"), Ts=(I.get("T_sargi") or [None, None])[1] if not I.get("hata") else None, isil_hata=I.get("hata"),
                        uyari=s.get("uyari") or [], sure=s["_sure"], sac=(s.get("malzeme") or {}).get("sac"))
    except Exception:
        return ad, dict(hata="İSTİSNA: " + traceback.format_exc(limit=2).replace("\n", " | "))

def f(x, b=1): return "" if x is None else (("%." + str(b) + "f") % x).replace(".", ",")

if __name__ == "__main__":
    import alanlar as AL
    os.environ["APPDATA"] = os.path.join(KOK, "sinama", "appdata")
    isler = []
    for d in sorted(glob.glob(os.path.join(ANA, "hakem", "motorlar", "*.json"))):
        A = json.load(open(d, encoding="utf-8")); A = A.get("A") or A
        isler.append((os.path.basename(d).split(".motor")[0], A))
    S = json.load(open(os.path.join(ANA, "hakem", "set.json")))
    for ad in ("tez24", "tez48", "hyperion1"): isler.append((ad + " (set.json)", S[ad]["E"]))
    n_hakem = len(isler)
    T2 = next(A for a, A in isler if a.startswith("T2"))
    for y in ("Sabit moment", "Sabit güç", "Sabit devir", "Doğrusal moment (devirle artar)", "Fan yükü (devrin karesiyle artar)"):
        B = dict(T2); B["yuk"] = y; isler.append(("YÜK " + y.split(" (")[0], B))
    for k in (1.0, 1.5, 2.0, 3.0):
        B = dict(T2); B["k_uretim"] = k; isler.append(("K_URETIM %.1f" % k, B))
    import kullanici_malzeme as KM, malzeme as ML
    M = ML.kayit("M270-35A")
    KM.kaydet("Sınama sacı (M270 kopyası)", dict(tur="sac", kal=M["kal"], rho=M["rho"], ozdirenc=M["ozdirenc"] * 1e8, JH=[list(x) for x in M["JH"]], kayip=M["ham"]["kayip"]))
    B = dict(T2); B["sac"] = "Sınama sacı (M270 kopyası)"; isler.append(("KULLANICI sacı (M270 kopyası)", B))
    B = dict(T2); B["sac"] = "M270-35A"; isler.append(("KULLANICI kıyas: M270-35A", B))
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2))) as h:
        R = dict(h.map(calis, isler))
    sat = ["# Çekirdek sınaması (%s, %d iş, %.0f s)" % (time.strftime("%d.%m.%Y %H:%M"), len(isler), time.time() - t0), "",
           "| Motor / durum | Sonuç | Devir rpm | Moment Nm | Verim % | K_E Vs/rad | P_fe W | k_ü | Sargı C (ısıl, üst) | Süre s | Not |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    hatali = []
    for i, (ad, _) in enumerate(isler):
        r = R[ad]
        if i == n_hakem: sat += ["", "| Ek sınama | Sonuç | Devir rpm | Moment Nm | Verim % | K_E Vs/rad | P_fe W | k_ü | Sargı C | Süre s | Not |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        ok = not r.get("hata") and r.get("n") is not None
        if not ok and i < n_hakem: hatali.append(ad)
        notlar = "; ".join(([r["isil_hata"]] if r.get("isil_hata") else []) + [u[:60] for u in r.get("uyari", [])]) if ok else r.get("hata", "")[:160]
        sat.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (ad, "✔ geçti" if ok else "✖ HATA", f(r.get("n"), 0), f(r.get("T"), 3), f(r.get("eff")), f(r.get("KE"), 4),
                                                                             f(r.get("Pfe")), f(r.get("k"), 1), f(r.get("Ts"), 0), f(r.get("sure")), notlar))
    sat += ["", "Hakem motorları: %d / %d hatasız." % (n_hakem - len(hatali), n_hakem) + ((" HATA verenler: " + ", ".join(hatali)) if hatali else "")]
    p1 = R["K_URETIM 1.0"]["Pfe"]; sat.append("k_uretim denetimi: P_fe(k) / P_fe(1) = " + ", ".join("%s → %s" % (k, f(R["K_URETIM %.1f" % k]["Pfe"] / p1, 3)) for k in (1.0, 1.5, 2.0, 3.0)) if p1 else "k_uretim: P_fe yok")
    a, b = R["KULLANICI sacı (M270 kopyası)"], R["KULLANICI kıyas: M270-35A"]
    sat.append("Kullanıcı sacı (M270-35A'nın birebir kopyası, kayıp tablosuyla): devir %s / %s, P_fe %s / %s W (aynı olmalı)." % (f(a.get("n"), 0), f(b.get("n"), 0), f(a.get("Pfe")), f(b.get("Pfe"))))
    open(os.path.join(KOK, "sinama", "cekirdek_sonuc.md"), "w", encoding="utf-8").write("\n".join(sat) + "\n")
    print("\n".join(sat))
