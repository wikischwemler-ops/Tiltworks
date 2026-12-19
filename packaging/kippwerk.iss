; Kippwerk - Installer (Inno Setup 6)
; Installation pro Benutzer, ohne Administratorrechte.
; Bauen: tools\build_installer.ps1

#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#define AppName "Kippwerk"
#define AppExe "Kippwerk.exe"

[Setup]
AppId={{25B3A2D0-70F3-4F0F-95AA-6ACE3FAADE8D}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=wikischwemler-ops
AppPublisherURL=https://github.com/wikischwemler-ops/Tiltworks
VersionInfoVersion={#AppVersion}
VersionInfoDescription=Kippwerk Setup
DefaultDirName={localappdata}\Programs\Kippwerk
DefaultGroupName={#AppName}
UsePreviousTasks=yes
; Alle Seiten zeigen, auch beim Update
DisableWelcomePage=no
DisableDirPage=no
DisableProgramGroupPage=no
DisableReadyPage=no
DisableFinishedPage=no
AlwaysShowDirOnReadyPage=yes
AlwaysShowGroupOnReadyPage=yes
UsePreviousAppDir=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\artifacts\installer
OutputBaseFilename=Kippwerk-Setup-{#AppVersion}
SetupIconFile=kippwerk.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
WizardSizePercent=110
WizardImageFile=wizard-large-100.bmp,wizard-large-200.bmp
WizardSmallImageFile=wizard-small-100.bmp,wizard-small-200.bmp
WizardImageStretch=no
CloseApplications=yes
RestartApplications=no
LicenseFile=..\LICENSE
InfoBeforeFile=info.txt

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"

[Messages]
WelcomeLabel2=Dieser Assistent installiert [name/ver] auf Ihrem Computer.%n%nKippwerk macht Ihr GoBalance-Board zum Balance-Trainer am PC: sieben Spiele in drei Stufen, im Vollbild am Monitor oder am Fernseher. Das Board wird beim Start automatisch gefunden.%n%nEs werden keine Administratorrechte benötigt.

[CustomMessages]
AutostartTask=Kippwerk beim Anmelden an Windows starten
FensterIcon=Kippwerk (im Fenster)
MausIcon=Kippwerk (ohne Board, mit Maus)

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "autostart"; Description: "{cm:AutostartTask}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\artifacts\publish\Kippwerk\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion

[InstallDelete]
; Alte Programmdateien entfernen, Einstellungen und Ergebnisse (%APPDATA%\Kippwerk) bleiben erhalten.
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{group}\{cm:FensterIcon}"; Filename: "{app}\{#AppExe}"; Parameters: "--fenster"
Name: "{group}\{cm:MausIcon}"; Filename: "{app}\{#AppExe}"; Parameters: "--maus --fenster"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon
Name: "{userstartup}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: autostart

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
