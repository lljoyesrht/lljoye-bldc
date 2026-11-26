# -*- coding: utf-8 -*-
"""lljoye BLDC Motor Tasarım – paket başlatıcısı (PyInstaller giriş noktası).
Program kaynak dosyaları klasör yapısıyla (lljoye/arayuz, lljoye/yeni, lljoye/malzeme, lljoye/hakem/set.json) paketin içinde durur;
böylece malzeme.py'nin '../malzeme' gibi göreli yolları aynen çalışır. Aşağıdaki importlar yalnız PyInstaller'ın
kütüphaneleri pakete koyması içindir (program kodu bunları dosyalardan yükler)."""
import os, sys, multiprocessing

def _kok():
    if getattr(sys, "frozen", False): return os.path.join(sys._MEIPASS, "lljoye")
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

KOK = _kok()
for d in (os.path.join(KOK, "yeni"), os.path.join(KOK, "arayuz")):
    if d not in sys.path: sys.path.insert(0, d)
# hesap süreçleri (spawn) bu dosyayı yeniden çalıştırır: yol ayarı freeze_support'tan ÖNCE olmalı
if __name__ == "__main__":
    multiprocessing.freeze_support()

sys.dont_write_bytecode = True     # kurulum klasörüne (Program Files) __pycache__ yazmaya çalışma
if os.environ.get("LLJOYE_HIC_TANIMLI_DEGIL_X9"):  # hiç doğru olmaz; PyInstaller bu importları görsün diye (if False derleyicide silinir)
    import base64, concurrent.futures, concurrent.futures.thread, copy, csv, datetime, functools, html, io, json, math, re, shutil, struct, subprocess, time, traceback, webbrowser  # noqa
    import shiboken6  # noqa
    import numpy, scipy.sparse, scipy.sparse.linalg  # noqa
    import matplotlib, matplotlib.figure, matplotlib.patches, matplotlib.pyplot, matplotlib.backends.backend_qtagg, matplotlib.backends.backend_agg  # noqa
    import PySide6.QtCore, PySide6.QtGui, PySide6.QtWidgets  # noqa

if __name__ == "__main__":
    import ana
    ana.calistir()
