# lljoye BLDC Motor Tasarım – Windows'ta derleme (adım adım)

Sonuç: program `%LOCALAPPDATA%\Programs\lljoye BLDC Motor Tasarim\` klasörüne kurulur ve **masaüstüne + Başlat menüsüne "lljoye BLDC Motor Tasarim" kısayolu** konur.
Yeni bir sürümü derlediğinde açık program kapatılır, eski sürüm tamamen silinir ve yenisi aynı yere kurulur; kısayol değişmez. Motor Arşivim ve kendi malzemelerin (`%APPDATA%\lljoye BLDC\`) silinmez.
Bu klasörü olduğu gibi başka bir bilgisayara kopyalayabilirsin (Python gerekmez). İstersen tek dosyalık kurulum programı da yapılır (adım 5).

## 1. Python'u kur (bir kez)
1. https://www.python.org/downloads/ adresinden **Python 3.12 (64 bit)** indir.
2. Kurulumun ilk ekranında **"Add python.exe to PATH"** kutusunu işaretle, sonra "Install Now".

## 2. Yedeği aç
`lljoye_yedek_<tarih>.zip` dosyasını sağ tık → "Tümünü ayıkla". İçinde `lljoye` klasörü olmalı (`lljoye\arayuz`, `lljoye\yeni`, `lljoye\derleme` ...).

## 3. Derle
`lljoye\derleme\derle.bat` dosyasına **çift tıkla**. Pencere şunları yapar:
1. `.venv_derle` adında ayrı bir Python ortamı kurar (bilgisayarındaki başka Python işlerine dokunmaz),
2. PySide6, numpy, scipy, matplotlib ve PyInstaller'ı indirir (ilk seferde birkaç dakika, internet gerekir),
3. programı derler (1-3 dakika).
4. programı kurar ve masaüstüne kısayol koyar.
Sonunda "TAMAM. Program kuruldu ve masaustune kisayol kondu" yazar. Pencereyi bir tuşa basarak kapat.

## 4. Dene
Masaüstündeki **lljoye BLDC Motor Tasarim** kısayoluna çift tıkla.
Açılışta varsayılan motor hesaplanır (alttaki durum satırında "✔ Hesap bitti" görünmeli, 3-8 saniye).
Windows SmartScreen "tanınmayan uygulama" derse: "Ek bilgi" → "Yine de çalıştır" (imzasız programlarda olağan).

## 5. (İsteğe bağlı) Tek dosyalık kurulum programı
1. https://jrsoftware.org/isdl.php adresinden **Inno Setup 6** kur.
2. `derle.bat`'ı yeniden çalıştır: Inno Setup'ı bulursa `derleme\cikti\lljoye_BLDC_kurulum.exe` dosyasını da yapar.
   Bu dosya Türkçe kurulum sihirbazıyla programı kurar, başlat menüsüne ve istersen masaüstüne kısayol koyar.

## Bilmen gerekenler
- Paket "onedir" biçiminde: açılış hızlıdır, klasör büyüktür (~400 MB; boyut sınırı yok dedin).
- Hesap ayrı süreçlerde çalışır (arayüz donmaz); görev yöneticisinde aynı adla birkaç süreç görmen normaldir.
- Kullanıcı verileri (Motor Arşivim, kendi malzemelerin) `%APPDATA%\lljoye BLDC\` klasöründedir; programı kaldırmak bunları silmez.
- Pakete girenler: `arayuz\*.py` + `arayuz\veri\`, hesap modülleri (`yeni\` içinden yalnız analizin kullandığı 13 dosya), `malzeme\*.json`, `hakem\set.json`.
  FEMM, eski program ve sınama betikleri pakete girmez.
- Derleme hata verirse: pencerenin son 20 satırının ekran görüntüsünü gönder.

## Linux'ta denendi (13.11.2026)
Aynı .spec Linux'ta PyInstaller 6.22 ile derlendi (52 s, 399 MB); paket ekransız açıldı, ilk hesabı ayrı süreçte bitirdi ("TAMAM ✔ Hesap bitti (3,9 s)") ve düzgün kapandı.
Windows'ta derleme bu ortamda yapılamadı; ilk Windows derlemesini sen yapacaksın.
