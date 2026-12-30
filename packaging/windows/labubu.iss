; Build dist\Labubu with PyInstaller first, then run: iscc packaging\windows\labubu.iss
#define Version "1.2.0"
[Setup]
AppId=io.github.masudibnmusa.labubu
AppName=Labubu
AppVersion={#Version}
AppPublisher=Labubu contributors
AppPublisherURL=https://github.com/masudibnmusa/labubu
DefaultDirName={autopf}\Labubu
DisableProgramGroupPage=yes
; Install for the current user only, so no administrator password is needed.
PrivilegesRequired=lowest
MinVersion=10.0.17134
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
LicenseFile=..\..\LICENSE
SetupIconFile=..\..\labubu.ico
UninstallDisplayIcon={app}\Labubu.exe
OutputDir=..\..\dist
OutputBaseFilename=Labubu-Setup-{#Version}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: startup; Description: "Start Labubu when I sign in"; Flags: unchecked

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\..\dist\Labubu\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Labubu"; Filename: "{app}\Labubu.exe"
Name: "{autostartup}\Labubu"; Filename: "{app}\Labubu.exe"; Tasks: startup

[Run]
Filename: "{app}\Labubu.exe"; Description: "Open Labubu"; Flags: nowait postinstall skipifsilent
