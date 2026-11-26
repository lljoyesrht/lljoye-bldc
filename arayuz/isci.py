# -*- coding: utf-8 -*-
"""Hesabı arayüzden ayrı SÜREÇLERDE çalıştırır (yeni/motor.py analiz(A), 5-15 s). Arayüz hiç donmaz:
ayrı süreç Python kilidini (GIL) paylaşmaz. QTimer ile sonuç beklenir, geçen süre gösterilir.
Hesapci: tek tasarım (son istek kazanır). Toplu: birçok tasarım (devir taraması, sihirbaz), ilerleme sayısıyla."""
import os, sys, time, traceback
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
from PySide6.QtCore import QObject, QTimer, Signal

KOK = os.path.dirname(os.path.abspath(__file__)); YENI = os.path.join(KOK, "..", "yeni")


def _hazirla():
    for d in (YENI, KOK):
        if d not in sys.path: sys.path.insert(0, d)
    try:
        import kullanici_malzeme; kullanici_malzeme.yukle()
    except Exception: pass


def _calis(A):
    _hazirla()
    try:
        import motor
        t = time.time(); s = motor.analiz(dict(A)); s["_sure"] = time.time() - t
        if "hata" in s and "n" not in s: s["hatalar"] = [s["hata"]]
        return s
    except Exception:
        return dict(hatalar=["Hesap sırasında beklenmeyen hata:\n" + traceback.format_exc(limit=3)])


def _havuz(n):
    ctx = mp.get_context("spawn")
    return ProcessPoolExecutor(max_workers=n, mp_context=ctx)


class Hesapci(QObject):
    basladi = Signal()
    ilerledi = Signal(float)          # geçen süre (s)
    bitti = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.havuz = _havuz(1); self.is_ = None; self.t0 = 0.0; self.bekleyen = None
        self.saat = QTimer(self); self.saat.setInterval(100); self.saat.timeout.connect(self._bak)

    def hesapla(self, A):
        """Hesap sürerken yeni istek gelirse, o bitince yalnız sonuncusu hesaplanır."""
        if self.mesgul(): self.bekleyen = dict(A); return
        self.is_ = self.havuz.submit(_calis, dict(A)); self.t0 = time.time(); self.saat.start(); self.basladi.emit()

    def mesgul(self): return self.is_ is not None and not self.is_.done()

    def _bak(self):
        self.ilerledi.emit(time.time() - self.t0)
        if self.is_ is not None and self.is_.done():
            self.saat.stop()
            try: s = self.is_.result()
            except Exception as e: s = dict(hatalar=["Hesap süreci durdu: %s" % e])
            self.is_ = None
            if self.bekleyen is not None: A, self.bekleyen = self.bekleyen, None; self.hesapla(A)
            else: self.bitti.emit(s)

    def kapat(self): self.havuz.shutdown(wait=False, cancel_futures=True)


class Toplu(QObject):
    """liste halinde tasarımları hesaplar. sinyaller: ilerledi(biten, toplam, geçen s), tek_bitti(sıra, sonuç), bitti(list)"""
    ilerledi = Signal(int, int, float)
    tek_bitti = Signal(int, dict)
    bitti = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.n = max(1, min(4, (os.cpu_count() or 2) - 1)); self.havuz = None; self.isler = []; self.sonuc = []; self.t0 = 0
        self.saat = QTimer(self); self.saat.setInterval(200); self.saat.timeout.connect(self._bak); self.iptal_ = False

    def baslat(self, Alar):
        if self.havuz is None: self.havuz = _havuz(self.n)
        self.iptal_ = False; self.t0 = time.time(); self.sonuc = [None] * len(Alar); self.bildirildi = set()
        self.isler = [self.havuz.submit(_calis, dict(A)) for A in Alar]; self.saat.start()

    def ekle(self, Alar):
        """sürmekte olan işe yeni tasarımlar ekler (sihirbazın adım adım araması için). dönüş: ilk yeni sıra"""
        bas = len(self.isler); self.sonuc += [None] * len(Alar)
        self.isler += [self.havuz.submit(_calis, dict(A)) for A in Alar]
        if not self.saat.isActive(): self.saat.start()
        return bas

    def calisiyor(self): return self.saat.isActive()

    def iptal(self):
        self.iptal_ = True
        for f in self.isler: f.cancel()
        self.saat.stop()

    def _bak(self):
        biten = 0
        for i, f in enumerate(self.isler):
            if f.done() and not f.cancelled():
                biten += 1
                if i not in self.bildirildi:
                    try: self.sonuc[i] = f.result()
                    except Exception as e: self.sonuc[i] = dict(hatalar=[str(e)])
                    self.bildirildi.add(i); self.tek_bitti.emit(i, self.sonuc[i])
        self.ilerledi.emit(biten, len(self.isler), time.time() - self.t0)
        if biten == len(self.isler) and not self.iptal_:
            self.saat.stop(); self.bitti.emit(self.sonuc)

    def kapat(self):
        if self.havuz: self.havuz.shutdown(wait=False, cancel_futures=True)


def _tara(A, n, az, cok):
    _hazirla()
    try:
        import motor
        t = time.time(); r = motor.tarama(dict(A), int(n), float(az), float(cok)); r["_sure"] = time.time() - t
        return r
    except Exception:
        return dict(hatalar=["Tarama sırasında beklenmeyen hata:\n" + traceback.format_exc(limit=3)])


def _perf(A, n):
    """performans eğrisi (0 devirden boşta devre): motor.tarama_devir (Fable), ayrı süreçte"""
    _hazirla()
    try:
        import motor
        t = time.time(); r = motor.tarama_devir(dict(A), int(n)); r["_sure"] = time.time() - t
        r["noktalar"] = [{k: float(v) for k, v in x.items()} for x in (r.get("noktalar") or [])]
        if r.get("n0") is not None: r["n0"] = float(r["n0"])
        return r
    except Exception:
        return dict(hatalar=["Performans taraması sırasında beklenmeyen hata:\n" + traceback.format_exc(limit=3)])


def _olcum_kiyas(A, olcum, n_nokta=25):
    """tezgâh ölçümüyle karşılaştırma (Örnek motorlar): her ölçüm noktasında o noktanın batarya gerilimiyle motor.tarama_devir;
    devir ve batarya akımı ölçülen momentte doğrusal ara değerle okunur. Hesap yok, ayar yok: yalnız programın kendi eğrisi."""
    _hazirla()
    try:
        import motor
        t = time.time(); R = []; onb = {}
        for I, V, n, T in zip(olcum["I"], olcum["V"], olcum["n"], olcum["T"]):
            V = float(V)
            if V not in onb:
                B = dict(A); B["V"] = V; r = motor.tarama_devir(B, int(n_nokta))
                if r.get("hatalar"): return dict(hatalar=list(r["hatalar"]))
                N = sorted(r.get("noktalar") or [], key=lambda p: p["T"]); onb[V] = ([p["T"] for p in N], [p["n"] for p in N], [p["Idc"] for p in N])
            Ts, ns, Is = onb[V]
            def ara(y, x=float(T)):
                if x <= Ts[0]: return float(y[0])
                for i in range(1, len(Ts)):
                    if x <= Ts[i]: return float(y[i - 1] + (y[i] - y[i - 1]) * (x - Ts[i - 1]) / (Ts[i] - Ts[i - 1]))
                return None                                   # ölçülen moment programın kilitli rotor momentinin üstünde
            R.append(dict(T=float(T), V=V, n_olc=float(n), n_prog=ara(ns), I_olc=float(I), I_prog=ara(Is)))
        return dict(satirlar=R, _sure=time.time() - t)
    except Exception:
        return dict(hatalar=["Ölçüm karşılaştırması sırasında beklenmeyen hata:\n" + traceback.format_exc(limit=3)])


class TekIs(QObject):
    """tek bir uzun işi (devir taraması, FEMM) ayrı süreçte/iş parçacığında çalıştırır; geçen süre sinyali"""
    ilerledi = Signal(float)
    bitti = Signal(object)

    def __init__(self, parent=None, surec=True):
        super().__init__(parent); self.surec = surec; self.havuz = None; self.is_ = None; self.t0 = 0
        self.saat = QTimer(self); self.saat.setInterval(200); self.saat.timeout.connect(self._bak)

    def baslat(self, fn, *arg):
        if self.havuz is None:
            from concurrent.futures import ThreadPoolExecutor
            self.havuz = _havuz(1) if self.surec else ThreadPoolExecutor(max_workers=1)
        self.is_ = self.havuz.submit(fn, *arg); self.t0 = time.time(); self.saat.start()

    def calisiyor(self):
        """sonuç bitti sinyaliyle teslim edilene kadar True (iş bitip _bak henüz çalışmadıysa da: 4. tur yarış düzeltmesi)"""
        return self.is_ is not None

    def _bak(self):
        self.ilerledi.emit(time.time() - self.t0)
        if self.is_ is not None and self.is_.done():
            self.saat.stop()
            try: r = self.is_.result()
            except Exception as e: r = dict(hatalar=[str(e)])
            self.is_ = None; self.bitti.emit(r)

    def kapat(self):
        if self.havuz: self.havuz.shutdown(wait=False, cancel_futures=True)


def _femm(A, s, kl, n1, n2, exe):
    _hazirla()
    try:
        import femm
        return femm.calistir(dict(A), dict(s), kl, int(n1), int(n2), exe=exe)
    except Exception:
        return dict(hatalar=["FEMM sırasında beklenmeyen hata:\n" + traceback.format_exc(limit=3)], klasor=kl)
