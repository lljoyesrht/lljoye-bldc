# Güncelleme denetimi (26.11): GitHub'daki son sürümü sorar; yeni sürüm varsa kullanıcıya sorar.
# Gönderilen tek şey GitHub API'ye bir HTTPS isteğidir (son sürüm hangisi?); kullanıcıya ait hiçbir bilgi gönderilmez.
# Seçenekler: İndir ve kur (kurulum dosyası indirilip çalıştırılır; Inno kurulumu açık programı kapatır, eski dosyaları siler),
#             Daha sonra (bir sonraki açılışta yine sorar), Bu sürümü atla (yalnız daha yeni bir sürüm çıkınca sorar).
# Ayarlar: %APPDATA%\lljoye\guncelleme.json  {"atla": "4.1", "acilista": true}
import os, json, re, threading, tempfile, urllib.request

import cikti as CK

GITHUB_DEPO = "lljoyesrht/lljoye-bldc"            # "kullanici/depo" (ör. "lljoye/lljoye-bldc"). Boşken denetim yapılmaz.
API = "https://api.github.com/repos/%s/releases/latest"
SAYFA = "https://github.com/%s/releases/latest"


def _ayar_yolu():
    kok = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(kok, "lljoye", "guncelleme.json")


def ayar():
    try:
        with open(_ayar_yolu(), encoding="utf-8") as f: return json.load(f)
    except Exception: return {}


def ayar_kaydet(**k):
    d = ayar(); d.update(k); os.makedirs(os.path.dirname(_ayar_yolu()), exist_ok=True)
    with open(_ayar_yolu(), "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)


def surum_sayi(s):
    """'v4.1.2' -> (4, 1, 2); okunamazsa ()"""
    return tuple(int(x) for x in re.findall(r"\d+", str(s or ""))[:4])


def yeni_mi(uzak, yerel=None):
    a, b = surum_sayi(uzak), surum_sayi(yerel or CK.SURUM)
    n = max(len(a), len(b)); a += (0,) * (n - len(a)); b += (0,) * (n - len(b))
    return bool(a) and a > b


def denetle(zaman=6):
    """son sürüm bilgisi: {surum, notlar, sayfa, kurulum_url, kurulum_ad, boyut}; depo yoksa ya da erişilemezse None"""
    if not GITHUB_DEPO: return None
    r = urllib.request.Request(API % GITHUB_DEPO, headers={"Accept": "application/vnd.github+json", "User-Agent": "lljoye-bldc/%s" % CK.SURUM})
    with urllib.request.urlopen(r, timeout=zaman) as y: d = json.loads(y.read().decode("utf-8"))
    exe = [a for a in d.get("assets") or [] if str(a.get("name", "")).lower().endswith(".exe")]
    exe.sort(key=lambda a: ("kurulum" not in a["name"].lower(), a["name"]))
    return dict(surum=str(d.get("tag_name") or d.get("name") or ""), notlar=str(d.get("body") or ""), sayfa=d.get("html_url") or SAYFA % GITHUB_DEPO,
                kurulum_url=exe[0]["browser_download_url"] if exe else None, kurulum_ad=exe[0]["name"] if exe else None, boyut=exe[0].get("size") if exe else None)


def indir(url, ad, ilerle=None):
    """kurulum dosyasını geçici klasöre indirir; yol döndürür. ilerle(okunan, toplam) çağrılır."""
    yol = os.path.join(tempfile.gettempdir(), ad or "lljoye_BLDC_kurulum.exe")
    r = urllib.request.Request(url, headers={"User-Agent": "lljoye-bldc/%s" % CK.SURUM})
    with urllib.request.urlopen(r, timeout=30) as y, open(yol + ".parca", "wb") as f:
        top = int(y.headers.get("Content-Length") or 0); n = 0
        while True:
            b = y.read(1 << 16)
            if not b: break
            f.write(b); n += len(b)
            if ilerle: ilerle(n, top)
    os.replace(yol + ".parca", yol)
    return yol


# ------------------------------------------------------------------ arayüz
from PySide6.QtCore import QObject, Signal, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QMessageBox, QProgressDialog, QApplication


class Denetleyici(QObject):
    bulundu = Signal(object, bool)          # (bilgi ya da hata yazısı, elle mi istendi)
    indi = Signal(object)                   # (yol ya da hata yazısı)
    ilerledi = Signal(int, int)

    def __init__(self, ana):
        super().__init__(ana); self.ana = ana
        self.bulundu.connect(self._bulundu); self.indi.connect(self._indi); self.pd = None

    def baslat(self, elle=False):
        """elle=False: açılışta (ayar kapalıysa, depo yoksa ya da sınamada hiçbir şey yapmaz)"""
        if not elle and (not ayar().get("acilista", True) or os.environ.get("LLJOYE_GUNCELLEME_YOK") or os.environ.get("QT_QPA_PLATFORM") == "offscreen"): return
        if not GITHUB_DEPO:
            if elle: QMessageBox.information(self.ana, "Güncelleme", "Bu kopyada güncelleme adresi (GitHub deposu) tanımlı değil.")
            return
        def is_():
            try: self.bulundu.emit(denetle(), elle)
            except Exception as e: self.bulundu.emit("%s" % e, elle)
        threading.Thread(target=is_, daemon=True).start()

    def _bulundu(self, b, elle):
        if not isinstance(b, dict):
            if elle: QMessageBox.warning(self.ana, "Güncelleme", "GitHub'a ulaşılamadı (internet bağlantını kontrol et).\n\n%s" % b)
            return
        if not yeni_mi(b["surum"]):
            if elle: QMessageBox.information(self.ana, "Güncelleme", "✔ En güncel sürümü kullanıyorsun (%s)." % CK.SURUM)
            return
        if not elle and ayar().get("atla") == b["surum"]: return
        m = QMessageBox(self.ana); m.setWindowTitle("Yeni sürüm var"); m.setIcon(QMessageBox.Information)
        m.setText("● Yeni sürüm hazır: %s  (kullandığın: %s)" % (b["surum"], CK.SURUM))
        m.setInformativeText("Ne değişti:\n" + (b["notlar"].strip()[:1200] or "(sürüm notu yok)") +
                             ("\n\nİndir ve kur: kurulum dosyası (%s MB) indirilir ve çalıştırılır; program kapanır, eski sürüm kaldırılıp yenisi kurulur. "
                              "Motor Arşivin ve kendi malzemelerin silinmez." % CK.sy((b["boyut"] or 0) / 1e6, 0) if b["kurulum_url"] else "\n\nSürüm sayfası tarayıcıda açılır."))
        kur = m.addButton("İndir ve kur" if b["kurulum_url"] else "Sürüm sayfasını aç", QMessageBox.AcceptRole)
        sonra = m.addButton("Daha sonra", QMessageBox.RejectRole)
        atla = m.addButton("Bu sürümü atla", QMessageBox.DestructiveRole)
        m.setDefaultButton(kur); m.exec(); c = m.clickedButton()
        if c is atla: ayar_kaydet(atla=b["surum"]); return
        if c is not kur: return
        if not b["kurulum_url"]: QDesktopServices.openUrl(QUrl(b["sayfa"])); return
        self._b = b; self.pd = QProgressDialog("Kurulum dosyası indiriliyor…", "Vazgeç", 0, 100, self.ana); self.pd.setWindowTitle("Güncelleme")
        self.pd.setWindowModality(Qt.WindowModal); self.pd.setAutoClose(False); self.pd.show(); self._iptal = False
        self.pd.canceled.connect(lambda: setattr(self, "_iptal", True)); self.ilerledi.connect(self._ilerle)
        def is_():
            try:
                def il(n, t):
                    if self._iptal: raise RuntimeError("vazgeçildi")
                    self.ilerledi.emit(n, t)
                self.indi.emit(indir(b["kurulum_url"], b["kurulum_ad"], il))
            except Exception as e: self.indi.emit(RuntimeError("%s" % e))
        threading.Thread(target=is_, daemon=True).start()

    def _ilerle(self, n, t):
        if self.pd and t: self.pd.setValue(int(100 * n / t))

    def _indi(self, yol):
        if self.pd: self.pd.close()
        if isinstance(yol, Exception):
            if "vazgeçildi" not in str(yol):
                QMessageBox.warning(self.ana, "Güncelleme", "İndirilemedi: %s\n\nSürüm sayfası açılıyor; kurulum dosyasını oradan indirebilirsin." % yol)
                QDesktopServices.openUrl(QUrl(self._b["sayfa"]))
            return
        if getattr(self.ana, "degisik", False):
            r = QMessageBox.question(self.ana, "Güncelleme", "Kaydedilmemiş değişikliklerin var. Kurulum için program kapanacak. Önce kaydetmek ister misin?",
                                     QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel)
            if r == QMessageBox.Cancel: return
            if r == QMessageBox.Yes and hasattr(self.ana, "kaydet"): self.ana.kaydet()
        try: os.startfile(yol)                                   # Windows: kurulum sihirbazı açılır
        except AttributeError:
            QMessageBox.information(self.ana, "Güncelleme", "Kurulum dosyası indirildi:\n%s" % yol); return
        self.ana.degisik = False; QApplication.instance().quit()
