# -*- coding: utf-8 -*-
"""Koyu / açık tema. lljoye renkleri (eski programdan): mor #7b2ff7, koyu mor #1b0f2e, altın #ffd76e.
Renk körü kuralı: hiçbir bilgi yalnız renkle verilmez. Durumlar hep simge + yazı ile (✔ İYİ, ▲ UYARI, ✖ HATA),
grafiklerde çizgi tipi + işaret + doğrudan etiket, şekilde seçili ölçü kalın çizgi + ok + yazı kutusu."""

MARKA = dict(mor="#7b2ff7", mor_acik="#9b5cff", koyu_mor="#1b0f2e", altin="#ffd76e", lila="#d9c6ff")

KOYU = dict(
    ad="koyu", zemin="#14111c", panel="#1d1828", panel2="#262033", kenar="#3a3150", yazi="#ece8f4", soluk="#a59cb8",
    vurgu="#b48cff", vurgu_yazi="#14111c", secim="#3d2a63", baslik_zemin=MARKA["koyu_mor"], baslik_yazi="#ffffff",
    demir="#8d8aa0", demir_kenar="#c9c6d8", bakir="#c98a4b", miknatis="#5d6d8c", hava="#14111c", sekil_zemin="#1a1624",
    olcu="#8f86a6", olcu_secili="#ffd76e", izgara="#2c263a",
    iyi="#7fd1a8", uyari="#ffd76e", hata="#ff8a80")

ACIK = dict(
    ad="acik", zemin="#f6f4fa", panel="#ffffff", panel2="#f0ecf7", kenar="#d8d0e6", yazi="#1d1828", soluk="#6b6280",
    vurgu="#6a1fe0", vurgu_yazi="#ffffff", secim="#e6dcfb", baslik_zemin=MARKA["koyu_mor"], baslik_yazi="#ffffff",
    demir="#9aa0ad", demir_kenar="#4a4f5c", bakir="#c98a4b", miknatis="#7c8fb3", hava="#ffffff", sekil_zemin="#ffffff",
    olcu="#7a7290", olcu_secili="#6a1fe0", izgara="#e7e2ef",
    iyi="#1e7a4c", uyari="#8a5a00", hata="#b3261e")

YAZI_AILE = '"Segoe UI", "Inter", "DejaVu Sans", sans-serif'

def qss(t):
    return f"""
* {{ font-family: {YAZI_AILE}; font-size: 10pt; color: {t['yazi']}; }}
QMainWindow, QWidget#govde {{ background: {t['zemin']}; }}
QWidget#baslik {{ background: {t['baslik_zemin']}; }}
QWidget#baslik QLabel {{ color: {t['baslik_yazi']}; }}
QLabel#marka {{ font-size: 15pt; font-weight: 700; color: #ffffff; }}
QLabel#gelistiren {{ color: {MARKA['lila']}; }}
QLabel#slogan {{ color: {MARKA['altin']}; font-style: italic; }}
QWidget#baslik QPushButton {{ background: transparent; color: #ffffff; border: 1px solid #4b3a74; border-radius: 6px; padding: 5px 10px; }}
QWidget#baslik QPushButton:hover {{ background: #2d1d4a; }}
QWidget#baslik QPushButton#hesapla {{ background: {MARKA['mor']}; border: 1px solid {MARKA['mor_acik']}; font-weight: 700; padding: 5px 16px; }}
QWidget#baslik QPushButton#hesapla:hover {{ background: {MARKA['mor_acik']}; }}
QFrame#yan {{ background: {t['panel']}; border-right: 1px solid {t['kenar']}; }}
QTreeWidget {{ background: transparent; border: none; outline: none; }}
QListWidget {{ background: {t['panel2']}; border: 1px solid {t['kenar']}; border-radius: 6px; outline: none; }}
QListWidget::item {{ padding: 3px 4px; color: {t['yazi']}; }}
QListWidget::item:selected {{ background: {t['secim']}; color: {t['yazi']}; font-weight: 700; }}
QTreeWidget::item {{ padding: 4px 2px; border-radius: 5px; }}
QTreeWidget::item:selected {{ background: {t['secim']}; color: {t['yazi']}; font-weight: 700; }}
QLabel#sayfa_baslik {{ font-size: 15pt; font-weight: 700; }}
QLabel#ipucu, QLabel.soluk {{ color: {t['soluk']}; }}
QFrame#kart {{ background: {t['panel']}; border: 1px solid {t['kenar']}; border-radius: 10px; }}
QFrame#bilgi_kart {{ background: {t['panel2']}; border: 1px solid {t['kenar']}; border-radius: 10px; }}
QLabel#kart_baslik {{ font-weight: 700; color: {t['soluk']}; letter-spacing: 1px; }}
QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox {{ background: {t['panel2']}; border: 1px solid {t['kenar']}; border-radius: 5px; padding: 3px 6px; }}
QLineEdit:focus, QComboBox:focus {{ border: 2px solid {t['vurgu']}; }}
QLineEdit[secili="true"] {{ border: 2px solid {t['vurgu']}; font-weight: 700; }}
QComboBox QAbstractItemView {{ background: {t['panel']}; selection-background-color: {t['secim']}; }}
QPushButton {{ background: {t['panel2']}; border: 1px solid {t['kenar']}; border-radius: 6px; padding: 5px 12px; }}
QPushButton:hover {{ border-color: {t['vurgu']}; }}
QPushButton#birincil {{ background: {t['vurgu']}; color: {t['vurgu_yazi']}; border: none; font-weight: 700; }}
QTableWidget {{ background: {t['panel']}; alternate-background-color: {t['panel2']}; border: 1px solid {t['kenar']}; border-radius: 8px; gridline-color: {t['izgara']}; }}
QTableWidget::item:selected {{ background: {t['secim']}; color: {t['yazi']}; }}
QHeaderView::section {{ background: {t['panel2']}; border: none; border-bottom: 1px solid {t['kenar']}; padding: 5px; font-weight: 700; color: {t['soluk']}; }}
QTabWidget::pane {{ border: none; }}
QTabBar::tab {{ background: transparent; padding: 7px 14px; border-bottom: 3px solid transparent; color: {t['soluk']}; }}
QTabBar::tab:selected {{ color: {t['yazi']}; border-bottom: 3px solid {t['vurgu']}; font-weight: 700; }}
QProgressBar {{ background: {t['panel2']}; border: 1px solid {t['kenar']}; border-radius: 5px; height: 10px; text-align: center; }}
QProgressBar::chunk {{ background: {t['vurgu']}; border-radius: 4px; }}
QStatusBar {{ background: {t['panel']}; border-top: 1px solid {t['kenar']}; }}
QCheckBox::indicator {{ width: 16px; height: 16px; }}
QScrollArea {{ border: none; background: transparent; }}
QTextBrowser, QPlainTextEdit {{ background: {t['panel']}; border: 1px solid {t['kenar']}; border-radius: 8px; padding: 6px; }}
QDialog {{ background: {t['zemin']}; }}
QToolTip {{ background: {t['panel2']}; color: {t['yazi']}; border: 1px solid {t['kenar']}; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
"""

# Durum simgeleri: renk körü için simge + yazı birlikte
DURUM = {"İYİ": ("✔", "iyi"), "UYARI": ("▲", "uyari"), "HATA": ("✖", "hata"), "BİLGİ": ("●", "soluk")}
