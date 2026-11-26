# FEMM matlib.dat -> JSON (gerçek B-H tabloları). Kaynak: FEMM 4.2 malzeme kütüphanesi (D. Meeker), kullanıcının kurulumundaki dosya.
import re, json, sys
t = open("/mnt/user-data/outputs/lljoye/femm42/bin/matlib.dat", encoding="latin-1").read().replace("\r", "")
out = []; klasor = []
for blok in re.finditer(r"<BeginBlock>(.*?)<EndBlock>|<BeginFolder>\s*<FolderName>\s*=\s*\"(.*?)\"|<EndFolder>", t, re.S):
    if blok.group(2) is not None: klasor.append(blok.group(2)); continue
    if blok.group(0) == "<EndFolder>":
        if klasor: klasor.pop()
        continue
    b = blok.group(1); d = {"klasor": "/".join(klasor)}
    for m in re.finditer(r"<(\w+)>\s*=\s*(.*)", b):
        k, v = m.group(1), m.group(2).strip()
        if k == "BHPoints": continue
        d[k] = v.strip('"') if v.startswith('"') else float(v)
    m = re.search(r"<BHPoints>\s*=\s*(\d+)\n(.*)", b, re.S)
    if m:
        n = int(m.group(1)); pts = [tuple(map(float, l.split())) for l in m.group(2).strip().split("\n")[:n]]
        d["BH"] = [(h, bb) for bb, h in pts]          # dosyada B, H sırası
    out.append(d)
json.dump(out, open("/mnt/user-data/outputs/lljoye/malzeme/femm_matlib.json", "w"), indent=0)
import collections
c = collections.Counter(d["klasor"] for d in out)
for k, n in c.items(): print("%-55s %d" % (k, n))
for ad in ("M-19 Steel", "1010 Steel", "N42", "Hiperco-50"):
    d = [x for x in out if x["BlockName"] == ad][0]
    print(ad, {k: v for k, v in d.items() if k not in ("BH", "klasor", "BlockName")}, "BH:", len(d.get("BH", [])), d.get("BH", [])[-3:])
