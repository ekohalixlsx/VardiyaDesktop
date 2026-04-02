; Vardiya Desktop — Inno Setup Installer Script
; Yerleşik Dil: Türkçe (Turkish)

#define AppName "Vardiya Desktop"
#define AppVersion "1.1.0"
#define AppPublisher "Green Labs Development Technology"
#define AppURL "https://github.com"
#define AppExeName "VardiyaDesktop.exe"

[Setup]
AppId={{B4C3D7E2-1A5F-4E8B-92C6-8A3F5D0E1B9A}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}
AppUpdatesURL={#AppURL}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
AllowNoIcons=yes
LicenseFile=
InfoAfterFile=
OutputDir=installer
OutputBaseFilename=VardiyaDesktop_Setup_v{#AppVersion}
SetupIconFile=icon.ico
Compression=lzma
SolidCompression=yes
WizardStyle=modern
WizardImageFile=icon.png
WizardSmallImageFile=icon.ico
UninstallDisplayIcon={app}\{#AppExeName}
PrivilegesRequired=admin
MinVersion=10.0.19041

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "Masaüstünde kısayol oluştur"; GroupDescription: "Ek görevler:"; Flags: unchecked
Name: "startupicon"; Description: "Başlangıçta otomatik başlat"; GroupDescription: "Ek görevler:"; Flags: unchecked; Check: IsAdminInstallMode

[Files]
Source: "dist\{#AppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "icon.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "icon.png"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\icon.ico"
Name: "{group}\{#AppName}'ı Kaldır"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\icon.ico"; Tasks: desktopicon
Name: "{userstartup}\{#AppName}"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\icon.ico"; Tasks: startupicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Code]
function InitializeSetup(): Boolean;
begin
  Result := True;
end;
