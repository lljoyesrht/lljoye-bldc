@echo off
setlocal
title lljoye BLDC Motor Tasarim - derleme
cd /d "%~dp0"
set GUNLUK=%~dp0derle_gunluk.txt
rem Windows'ta dosya yolu 260 karakteri gecemez: derleme ortami ve cikti kisa bir klasorde tutulur.
set CALIS=%LOCALAPPDATA%\lljoye_derle
set CIKTI=%CALIS%\dist
if not exist "%CALIS%" mkdir "%CALIS%"
echo lljoye derleme basladi: %DATE% %TIME% > "%GUNLUK%"
echo calisma klasoru: %CALIS% >> "%GUNLUK%"
echo.
echo  lljoye BLDC Motor Tasarim - Windows derlemesi
echo  ============================================
echo  Her adimin ciktisi derle_gunluk.txt dosyasina da yazilir.
echo.

set PY=
where py >nul 2>nul
if not errorlevel 1 set PY=py -3
if defined PY goto pyvar
where python >nul 2>nul
if not errorlevel 1 set PY=python
if defined PY goto pyvar
echo  [HATA] Python bulunamadi.
echo  python.org adresinden Python 3.12 64 bit kur.
echo  Kurulumun ilk ekraninda "Add python.exe to PATH" kutusunu isaretle.
echo HATA: Python bulunamadi >> "%GUNLUK%"
goto son

:pyvar
echo  Python: %PY%
%PY% --version >> "%GUNLUK%" 2>&1
set VPY="%CALIS%\venv\Scripts\python.exe"
if exist %VPY% goto ortamvar
echo  [1/4] Derleme ortami kuruluyor...
%PY% -m venv "%CALIS%\venv" >> "%GUNLUK%" 2>&1
if exist %VPY% goto ortamvar
echo  [HATA] Derleme ortami kurulamadi. derle_gunluk.txt dosyasini gonder.
goto son

:ortamvar
echo  [2/4] Kutuphaneler yukleniyor. Ilk seferde birkac dakika surer, internet gerekir...
%VPY% -m pip install --upgrade pip >> "%GUNLUK%" 2>&1
%VPY% -m pip install "PySide6-Essentials>=6.6" numpy scipy matplotlib pyinstaller >> "%GUNLUK%" 2>&1
if errorlevel 1 goto kuthata
echo  [3/4] Program derleniyor. 1-5 dakika surer...
rem Acik program eski dosyalari kilitler: derlemeden once kapatilir.
taskkill /IM "lljoye BLDC Motor Tasarim.exe" /T /F >> "%GUNLUK%" 2>&1
%VPY% -m PyInstaller --noconfirm --clean --workpath "%CALIS%\build" --distpath "%CIKTI%" lljoye.spec >> "%GUNLUK%" 2>&1
if errorlevel 1 goto derhata
if not exist "%CIKTI%\lljoye BLDC Motor Tasarim\lljoye BLDC Motor Tasarim.exe" goto derhata
echo derleme tamam >> "%GUNLUK%"

rem Kurulum: eski surum kapatilir ve tamamen silinir, yenisi sabit klasore kopyalanir.
rem Kullanici verileri (%APPDATA%\lljoye BLDC) bu klasorde degil, silinmez.
echo  [4/4] Kuruluyor: eski surum kaldirilip yenisi kopyalaniyor...
set KUR=%LOCALAPPDATA%\Programs\lljoye BLDC Motor Tasarim
set EXE=%KUR%\lljoye BLDC Motor Tasarim.exe
echo kurulum klasoru: %KUR% >> "%GUNLUK%"
taskkill /IM "lljoye BLDC Motor Tasarim.exe" /T /F >> "%GUNLUK%" 2>&1
ping -n 3 127.0.0.1 >nul
if exist "%KUR%" rmdir /s /q "%KUR%" >> "%GUNLUK%" 2>&1
if exist "%KUR%" goto silhata
robocopy "%CIKTI%\lljoye BLDC Motor Tasarim" "%KUR%" /E /NFL /NDL /NJH /NJS /NP >> "%GUNLUK%" 2>&1
if errorlevel 8 goto kurhata
if not exist "%EXE%" goto kurhata

rem Masaustu ve Baslat menusu kisayolu (ayni adla varsa uzerine yazilir)
powershell -NoProfile -ExecutionPolicy Bypass -Command "$w=New-Object -ComObject WScript.Shell; foreach($d in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'))){$k=$w.CreateShortcut((Join-Path $d 'lljoye BLDC Motor Tasarim.lnk')); $k.TargetPath=$env:EXE; $k.WorkingDirectory=$env:KUR; $k.IconLocation=$env:EXE+',0'; $k.Save()}" >> "%GUNLUK%" 2>&1
if errorlevel 1 goto kisahata
echo.
echo  TAMAM. Program kuruldu ve masaustune kisayol kondu:
echo    "lljoye BLDC Motor Tasarim"
echo  Program klasoru: %KUR%
echo TAMAM >> "%GUNLUK%"
set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist %ISCC% goto son
echo  [ek] Inno Setup bulundu: baska bilgisayarlar icin kurulum dosyasi yapiliyor...
%ISCC% /DKaynak="%CIKTI%\lljoye BLDC Motor Tasarim" kurulum.iss >> "%GUNLUK%" 2>&1
goto son

:kuthata
echo  [HATA] Kutuphaneler yuklenemedi. derle_gunluk.txt dosyasini gonder.
goto son

:derhata
echo  [HATA] Derleme basarisiz. derle_gunluk.txt dosyasini gonder.
goto son

:silhata
echo  [HATA] Eski surum silinemedi. Program acik olabilir: kapatip derle.bat'i yeniden calistir.
echo HATA: eski surum silinemedi >> "%GUNLUK%"
goto son

:kurhata
echo  [HATA] Program kurulum klasorune kopyalanamadi. derle_gunluk.txt dosyasini gonder.
echo  Derlenen program yine de burada: %CIKTI%\lljoye BLDC Motor Tasarim\
goto son

:kisahata
echo  [UYARI] Program kuruldu ama kisayol konamadi. Elle acmak icin:
echo    %EXE%
goto son

:son
echo.
echo  Bu pencereyi kapatmak icin bir tusa bas.
pause >nul
endlocal
