# -*- mode: python ; coding: utf-8 -*-
# lljoye BLDC Motor Tasarım – PyInstaller (onedir: açılış hızlı). Çalıştırma: derle.bat  (ya da: pyinstaller --noconfirm --clean lljoye.spec)
import os, glob
from PyInstaller.utils.hooks import collect_submodules
KOK = os.path.abspath(os.path.join(SPECPATH, ".."))
# 13.11 (4. tur): arayuz/grafikler.py yeni; aşağıdaki glob onu da alır. Çekirdekte yeni modül yok (tarama_devir, aki_dalgalari motor.py / kayip.py içinde).
PROGRAM_YENI = ["ag", "agiz", "alan", "devre", "enduktans", "geo", "halka", "isil", "kayip", "kaynak", "malzeme", "motor", "surus"]   # analiz(A)'nın kullandığı hesap modülleri

datas = []
for f in glob.glob(os.path.join(KOK, "arayuz", "*.py")): datas.append((f, "lljoye/arayuz"))
for f in glob.glob(os.path.join(KOK, "arayuz", "veri", "*")): datas.append((f, "lljoye/arayuz/veri"))
for m in PROGRAM_YENI: datas.append((os.path.join(KOK, "yeni", m + ".py"), "lljoye/yeni"))
for f in glob.glob(os.path.join(KOK, "malzeme", "*.json")): datas.append((f, "lljoye/malzeme"))
datas.append((os.path.join(KOK, "hakem", "set.json"), "lljoye/hakem"))
datas.append((os.path.join(KOK, "hakem", "dogrulama.json"), "lljoye/hakem"))

gizli = ["matplotlib.backends.backend_qtagg", "matplotlib.backends.backend_agg", "scipy.sparse.linalg", "concurrent.futures.process"]
gizli += collect_submodules("scipy.sparse")

a = Analysis([os.path.join(SPECPATH, "baslat_paket.py")], pathex=[], binaries=[], datas=datas, hiddenimports=gizli,
             hookspath=[], runtime_hooks=[], excludes=["tkinter", "PyQt5", "PyQt6", "IPython", "notebook", "pytest"], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="lljoye BLDC Motor Tasarim", debug=False, strip=False, upx=False, console=False,
          icon=os.path.join(KOK, "arayuz", "veri", "lljoye.ico"))
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="lljoye BLDC Motor Tasarim")
