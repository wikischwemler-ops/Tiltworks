; Tiltworks - Installer (Inno Setup 6)
; Installation pro Benutzer, ohne Administratorrechte.
; Bauen: tools\build_installer.ps1

#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#define AppName "Tiltworks"
#define AppExe "Tiltworks.exe"

[Setup]
; Eigene Kennung: Tiltworks ist ein neues Programm, die alte Installation von Kippwerk wird beim Installieren entfernt.
AppId={{327DDC45-A497-4673-A549-A33CA113CD54}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=wikischwemler-ops
AppPublisherURL=https://github.com/wikischwemler-ops/Tiltworks
VersionInfoVersion={#AppVersion}
VersionInfoDescription=Tiltworks Setup
DefaultDirName={localappdata}\Programs\Tiltworks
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
OutputBaseFilename=Tiltworks-Setup-{#AppVersion}
SetupIconFile=tiltworks.ico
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
WelcomeLabel2=Dieser Assistent installiert [name/ver] auf Ihrem Computer.%n%nTiltworks macht Ihr GoBalance-Board zum Balance-Trainer am PC: zwölf Spiele (fünf davon in 3D) in drei Stufen, geführtes Training und Profile für mehrere Spieler, im Vollbild am Monitor oder am Fernseher. Das Board wird beim Start automatisch gefunden.%n%nEine vorhandene Installation von Kippwerk (frühere Name) wird ersetzt; Spieler, Ergebnisse und Einstellungen werden übernommen.%n%nEs werden keine Administratorrechte benötigt.

[CustomMessages]
AutostartTask=Tiltworks beim Anmelden an Windows starten
FensterIcon=Tiltworks (im Fenster)
MausIcon=Tiltworks (ohne Board, mit Maus)

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "autostart"; Description: "{cm:AutostartTask}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\artifacts\publish\Tiltworks\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion

[InstallDelete]
; Alte Programmdateien entfernen, Einstellungen und Ergebnisse (%APPDATA%\Tiltworks) bleiben erhalten.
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

[Code]
const
  KippwerkSchluessel = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{25B3A2D0-70F3-4F0F-95AA-6ACE3FAADE8D}_is1';

{ Bis Version 1.5 hieß das Programm Kippwerk. Dessen Installation wird still entfernt;
  die Daten in %APPDATA%\Kippwerk bleiben liegen, Tiltworks kopiert sie beim ersten Start. }
function KippwerkEntfernen(): String;
var
  Befehl: String;
  Code: Integer;
begin
  Result := '';
  if not RegQueryStringValue(HKCU, KippwerkSchluessel, 'UninstallString', Befehl) then
    exit;
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/IM Kippwerk.exe', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Sleep(1500);
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM Kippwerk.exe', '', SW_HIDE, ewWaitUntilTerminated, Code);
  if not Exec(RemoveQuotes(Befehl), '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART', '', SW_HIDE,
              ewWaitUntilTerminated, Code) then
    Result := 'Die alte Installation von Kippwerk konnte nicht entfernt werden. Bitte Kippwerk über die Windows-Einstellungen deinstallieren und das Setup erneut starten.';
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := KippwerkEntfernen();
end;
