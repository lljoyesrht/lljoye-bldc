#ifndef Kaynak
#define Kaynak "dist\lljoye BLDC Motor Tasarim"
#endif
; lljoye BLDC Motor Tasarım – Inno Setup 6 betiği (isteğe bağlı). derle.bat Inno Setup kuruluysa bunu kendisi çalıştırır.
#define Ad "lljoye BLDC Motor Tasarım"
#ifndef Surum
#define Surum "4.1"
#endif
[Setup]
AppId={{6E1A7C2B-4D5F-4A8E-9B3C-2F1D0E7A5C41}
AppName={#Ad}
AppVersion={#Surum}
AppPublisher=Serhat Şakiroğlu (lljoye)
AppPublisherURL=https://www.youtube.com/@lljoye01
DefaultDirName={autopf}\lljoye BLDC Motor Tasarim
DefaultGroupName={#Ad}
OutputDir=cikti
OutputBaseFilename=lljoye_BLDC_kurulum
AppVerName={#Ad} {#Surum}
LicenseFile=..\LICENSE
SetupIconFile=..\arayuz\veri\lljoye.ico
UninstallDisplayIcon={app}\lljoye BLDC Motor Tasarim.exe
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequiredOverridesAllowed=dialog
; yeni sürüm kurulurken açık program kapatılır, eski dosyalar silinir ([InstallDelete]); kullanıcı verileri %APPDATA%\lljoye BLDC içinde, silinmez
CloseApplications=force
[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
[Tasks]
Name: "masaustu"; Description: "Masaüstüne kısayol koy"; GroupDescription: "Kısayollar:"
Name: "femm"; Description: "FEMM 4.2'yi de kur (ücretsiz analiz programı; resmi siteden indirilir, internet gerekir). İstersen kendin de kurabilirsin: femm.info"; GroupDescription: "FEMM (programın 'FEMM: çiz ve tara' sayfası için):"; Check: not FemmKurulu
[InstallDelete]
Type: filesandordirs; Name: "{app}\*"
[Files]
Source: "{#Kaynak}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\{#Ad}"; Filename: "{app}\lljoye BLDC Motor Tasarim.exe"
Name: "{autodesktop}\{#Ad}"; Filename: "{app}\lljoye BLDC Motor Tasarim.exe"; Tasks: masaustu
[Run]
Filename: "{app}\lljoye BLDC Motor Tasarim.exe"; Description: "Programı şimdi aç"; Flags: nowait postinstall skipifsilent

[Code]
{ FEMM 4.2 (21Apr2019, x64) resmi siteden indirilir; SHA-256 denetlenir (Chocolatey femm paketindeki değer). FEMM bu kuruluma gömülmez. }
const
  FEMM_URL = 'https://www.femm.info/doku/lib/exe/fetch.php?media=upload:files:femm42bin_x64_21apr2019.exe';
  FEMM_SHA = '17384e8990b6305ec8ffef1f75b6ef091a266b6e49b30c151cd1daca2e952043';
  FEMM_SAYFA = 'https://www.femm.info/wiki/Download';
var
  IndirSayfa: TDownloadWizardPage;
  FemmHazir: Boolean;

function FemmKurulu: Boolean;
begin
  Result := FileExists('C:\femm42\bin\femm.exe') or FileExists(ExpandConstant('{commonpf64}\femm42\bin\femm.exe')) or FileExists(ExpandConstant('{commonpf32}\femm42\bin\femm.exe'));
end;

procedure InitializeWizard;
begin
  IndirSayfa := CreateDownloadPage('FEMM indiriliyor', 'FEMM 4.2 resmi siteden (femm.info) indiriliyor...', nil);
  FemmHazir := False;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var Kod: Integer;
begin
  Result := True;
  if (CurPageID = wpReady) and WizardIsTaskSelected('femm') then
  begin
    IndirSayfa.Clear;
    IndirSayfa.Add(FEMM_URL, 'femm42_kurulum.exe', FEMM_SHA);
    IndirSayfa.Show;
    try
      try
        IndirSayfa.Download;
        FemmHazir := True;
      except
        if MsgBox('FEMM indirilemedi:' + #13#10 + GetExceptionMessage + #13#10#13#10 +
                  'lljoye programı FEMM olmadan da çalışır (yalnız "FEMM: çiz ve tara" sayfası FEMM ister).' + #13#10 +
                  'FEMM''in indirme sayfası açılsın mı? Oradan kendin kurabilirsin.', mbError, MB_YESNO) = IDYES then
          ShellExec('open', FEMM_SAYFA, '', '', SW_SHOWNORMAL, ewNoWait, Kod);
      end;
    finally
      IndirSayfa.Hide;
    end;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var Kod: Integer;
begin
  if (CurStep = ssPostInstall) and FemmHazir then
    if not ShellExec('', ExpandConstant('{tmp}\femm42_kurulum.exe'), '', '', SW_SHOWNORMAL, ewWaitUntilTerminated, Kod) then
      MsgBox('FEMM kurulumu başlatılamadı (' + SysErrorMessage(Kod) + '). FEMM''i ' + FEMM_SAYFA + ' adresinden kendin kurabilirsin.', mbInformation, MB_OK);
end;
