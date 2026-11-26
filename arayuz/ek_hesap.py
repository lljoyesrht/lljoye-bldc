# -*- coding: utf-8 -*-
"""Arayüz tarafındaki EK değerler: yalnız ölçülerden ve kütüphane yoğunluklarından çıkan aritmetik (alan fiziği YOK).
Oluk alanı, doluluk, kütleler, elektrik yüklemesi, elektriksel frekans, hat-hat direnç, K_v.
Alan çözümüne bağlı değerler (hava aralığı akısı, mıknatıs çalışma noktası, cogging) burada HESAPLANMAZ."""
import math, json, os
import malzeme as ML

KOK = os.path.dirname(os.path.abspath(__file__))
_V = json.load(open(os.path.join(KOK, "veri", "eski_metinler.json"), encoding="utf-8"))
TELLER = _V["TELLER"]          # eski programın tel tablosu (yoğunluk d, kg/m3)


def oluk_alani(A, G):
    """brüt oluk alanı (mm2), düz kiriş yaklaşımı: ağız + omuz + gövde (+ yuvarlak dip)"""
    b0, h0, h1, h2 = float(A["Bs0"]), float(A["Hs0"]), float(A["Hs1"]), float(A["Hs2"]); B1, B2 = G["Bs1"], G["Bs2"]
    duz = str(A.get("omuz", "Düz")).startswith("D")
    a = b0 * h0 + (B1 * h1 if duz else (b0 + B1) / 2 * h1) + (B1 + B2) / 2 * h2
    if G["tip"] == 2: a += math.pi * (B2 / 2) ** 2 / 2
    govde = (B1 + B2) / 2 * h2 + (math.pi * (B2 / 2) ** 2 / 2 if G["tip"] == 2 else 0)
    return a, govde


def _rho(ad):
    try:
        k = ML.eski_addan(ad)
        return (ML.kayit(k).get("rho"), k) if k else (None, None)
    except Exception: return None, None


def ekler(A, s):
    """dönüş: sözlük (birimler adlarda yazılı); hesaplanamayan None"""
    G, W = s["G"], s["W"]; Q, P = int(A["Q"]), int(A["P"])
    E = {}
    As, Agov = oluk_alani(A, G); E["As_mm2"] = As
    Acu = int(A["zs"]) * int(A["nstr"]) * math.pi * float(A["dw"]) ** 2 / 4
    E["doluluk_yuzde"] = 100 * Acu / As if As > 0 else None                         # çıplak bakır / brüt oluk alanı
    try: E["doluluk_govde"] = int(A["zs"]) * int(A["nstr"]) * math.pi * (float(A["dw"]) + float(A.get("wrap") or 0)) ** 2 / 4 / Agov if Agov > 0 else None   # emayeli iletken / oluk gövdesi alanı
    except Exception: E["doluluk_govde"] = None
    E["f_el_Hz"] = s["n"] * P / 120.0
    ucgen = str(A.get("devre", "Y")).startswith(("Ü", "U", "D", "Δ"))
    E["R_hat"] = s["R1"] * (2.0 / 3.0 if ucgen else 2.0)
    E["Kv"] = 60.0 / (2 * math.pi * s["KE"])
    E["A_el_A_mm"] = Q * int(A["zs"]) * (s["Irms"] / max(int(A.get("par") or 1), 1)) / (2 * math.pi * G["rs"])
    L = float(A["L"]) / 1000.0; Lr = float(A.get("Lr") or A["L"]) / 1000.0
    tel = TELLER.get(A.get("tel", "Bakır"), TELLER["Bakır"])
    E["m_cu"] = Q * int(A["zs"]) * W["lh"] * W["aw"] * 1e-9 * tel["d"]               # her iletken bir yarım tur boyu
    rho_s, _ = _rho(A.get("sac"))
    if rho_s:
        r_ic, r_dis = sorted((G["rs"], G["ry"]))
        Ast = math.pi * (r_dis ** 2 - r_ic ** 2) - Q * As
        E["m_st"] = Ast * 1e-6 * L * float(A.get("kfe") or 0.95) * rho_s
    else: E["m_st"] = None
    rho_m, _ = _rho(A.get("mag")); lm, ra, sg = G["lm"], G["ra"], G["sg"]
    m_ic, m_dis = (ra - lm, ra) if sg > 0 else (ra, ra + lm)
    E["m_pm"] = float(A["emb"]) * math.pi * (m_dis ** 2 - m_ic ** 2) * 1e-6 * Lr * rho_m if rho_m else None
    rho_r, _ = _rho(A.get("rcelik"))
    if rho_r and G["hry"] > 0:
        y_ic, y_dis = (m_ic - G["hry"], m_ic) if sg > 0 else (m_dis, m_dis + G["hry"])
        E["m_rt"] = math.pi * (y_dis ** 2 - y_ic ** 2) * 1e-6 * Lr * rho_r
    else: E["m_rt"] = None
    parca = [E[k] for k in ("m_cu", "m_st", "m_pm", "m_rt")]
    E["m_top"] = sum(parca) if all(x is not None for x in parca) else None
    E["W_g"] = s["Pout"] / (E["m_top"] * 1000) if E["m_top"] else None
    return E
