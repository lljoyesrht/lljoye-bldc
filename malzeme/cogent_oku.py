# Cogent / Surahammars "Electrical steel - Non oriented - Fully processed" kataloğundan (NOFP.pdf) tipik veri tabloları -> JSON
import re, json, subprocess, sys
K = "/mnt/user-data/outputs/lljoye/kaynaklar/"
def sayfa(pdf, n):
    return subprocess.run(["pdftotext", "-layout", "-f", str(n), "-l", str(n), K + pdf, "-"], capture_output=True, text=True).stdout
def sayilar(s): return [float(x.replace(",", ".").replace(" ", "")) for x in re.findall(r"\d[\d ]*,\d+|\d[\d ]{0,6}\d|\d", s)]
GR = re.compile(r"^\s*(M\d{3,4}-\d{2,3}(?:A|HP))\*?\s+(.*)$")
GR2 = re.compile(r"^\s*((?:\d+(?:,\d+)?\s+){3,}\d+(?:,\d+)?)\s+(M\d{3,4}-\d{2,3}(?:A|HP))\*?\s*$")
JH = re.compile(r"^\s*((?:[012],\d0\s+){4,}[012],\d0)\s*$")
def tablo(txt, kalinlik_var):
    """{grade: {J: değer}}; başlık satırı J değerleri, sonra sınıf satırları"""
    out = {}; J = None
    for l in txt.split("\n"):
        m = JH.match(l)
        if m: J = [float(x.replace(",", ".")) for x in m.group(1).split()]; continue
        m2 = GR2.match(l)
        if m2 and J:
            v = [float(x.replace(",", ".")) for x in m2.group(1).split()]
            d = out.setdefault(m2.group(2), {"kal": None, "v": {}})
            for j, x in zip(J, v): d["v"][j] = x
            continue
        m = GR.match(l)
        if m and J:
            v = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:,\d+)?", re.sub(r"(\d) (\d{3})\b", r"\1\2", m.group(2)))]
            kal = None
            if kalinlik_var: kal, v = v[0], v[1:]
            d = out.setdefault(m.group(1), {"kal": kal, "v": {}})
            if kal: d["kal"] = kal
            for j, x in zip(J, v): d["v"][j] = x
    return out
D = {}
for pg in (18, 19):
    for g, d in tablo(sayfa("NOFP.pdf", pg), True).items():
        e = D.setdefault(g, {"kal": d["kal"], "kayip": {}, "H": {}}); e["kayip"].setdefault(50, {}).update(d["v"])
        if d["kal"]: e["kal"] = d["kal"]
for pg in (22, 23):
    for g, d in tablo(sayfa("NOFP.pdf", pg), True).items():
        D.setdefault(g, {"kal": d["kal"], "kayip": {}, "H": {}})["H"].update(d["v"])
for pg in (24, 25, 26):
    t = sayfa("NOFP.pdf", pg)
    parts = re.split(r"^\s*(\d{3,4}) Hz\s*$", t, flags=re.M)
    for k in range(1, len(parts), 2):
        f = int(parts[k])
        for g, d in tablo(parts[k + 1], False).items():
            if g in D: D[g]["kayip"].setdefault(f, {}).update(d["v"])
for g in [g for g in D if g.endswith("HP")]: del D[g]      # EN 10106 dışı, katalogda adı tutarsız (M600/M650-65HP): alınmadı
# fiziksel özellikler tablosu (yoğunluk, özdirenç, akma)
tum = subprocess.run(["pdftotext", "-layout", K + "NOFP.pdf", "-"], capture_output=True, text=True).stdout
for l in tum.split("\n"):
    m = re.match(r"^\s*(M\d{3,4}-\d{2,3}(?:A|HP))\*?\s+(7,\d\d)\s+(\d+)\s+(\d+)\s+(\d+)", l)
    if m and m.group(1) in D: D[m.group(1)].update(rho=float(m.group(2).replace(",", ".")) * 1000, ozdirenc_uOhmcm=float(m.group(3)), akma=float(m.group(4)), kopma=float(m.group(5)))
json.dump(D, open("/mnt/user-data/outputs/lljoye/malzeme/cogent.json", "w"), indent=0, sort_keys=True)
print(len(D), "sinif")
kotu = 0
for g, d in D.items():
    H = sorted(d["H"].items()); mono = all(H[i][1] < H[i + 1][1] for i in range(len(H) - 1))
    if not mono or len(H) != 18 or len(d["kayip"].get(50, {})) != 18: kotu += 1
    if 0: print("%-11s kal %s  H nokta %2d %s | 50Hz %2d | HF %s | rho %s" % (g, d["kal"], len(H), "ok" if mono else "SIRA BOZUK", len(d["kayip"].get(50, {})),
          {f: len(v) for f, v in sorted(d["kayip"].items()) if f != 50}, d.get("rho")))
print("sorunlu:", kotu)
d = D["M270-35A"]; print("M270-35A H(1.5)=", d["H"][1.5], "H(1.8)=", d["H"][1.8], "P50(1.5)=", d["kayip"][50][1.5], "P400(1.0)=", d["kayip"][400][1.0], "P2500(1.0)=", d["kayip"][2500][1.0])
