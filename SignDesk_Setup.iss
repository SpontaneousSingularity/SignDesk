# Inno Setup installer definition
#define MyAppName "SignDesk"
#define MyAppVersion "1.2.0"
#define MyAppPublisher "SignDesk"
#define MyAppExeName "MultiSignDesk.exe"

[Setup]
AppId={{9A0E3D26-5B34-4B71-9B24-9AC3F0A3D9C1}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\SignDesk
DefaultGroupName=SignDesk
UninstallDisplayIcon={app}\{#MyAppExeName}
OutputDir=installer
OutputBaseFilename=SignDesk_Setup_1.2.0
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64
DisableProgramGroupPage=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Files]
Source: "dist\MultiSignDesk.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\SignDesk"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\SignDesk"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch SignDesk"; Flags: nowait postinstall skipifsilent
