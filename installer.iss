; Inno Setup Skript fuer WhisperDiktier
; Schlanker Installer: das Sprachmodell wird WAEHREND der Installation
; heruntergeladen (Auswahl durch den Nutzer), nicht fest eingebaut.

#define MyAppName "WhisperDiktier"
; Version und GitHub-Link kommen aus src\version.py (build.bat uebergibt sie).
; Die Werte hier sind nur Rueckfall, falls ISCC direkt aufgerufen wird.
#ifndef MyAppVersion
  #define MyAppVersion "1.2.0"
#endif
#ifndef MyAppURL
  #define MyAppURL "https://github.com/carlgustav19660-dev/WhisperDiktier"
#endif
#define MyAppPublisher "WhisperDiktier"
#define MyAppExeName "WhisperDiktier.exe"
#define MyDownloaderExe "model_downloader.exe"

[Setup]
AppId={{8C3F9A21-4D5E-4B7C-9A12-WHISPERDIKT01}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
VersionInfoVersion={#MyAppVersion}
VersionInfoProductVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
; Vom Nutzer waehlbarer Zielordner (Standard: Programme)
DefaultDirName={autopf}\{#MyAppName}
DisableDirPage=no
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=installer
OutputBaseFilename=WhisperDiktier-Setup-{#MyAppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Laufendes Programm erkennen (Mutex aus output.py) und vor Update/Deinstallation beenden lassen
AppMutex=WhisperDiktier_SingleInstance
CloseApplications=yes
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
Name: "german"; MessagesFile: "compiler:Languages\German.isl"

[Tasks]
Name: "desktopicon"; Description: "Desktop-Verknuepfung erstellen"; GroupDescription: "Zusaetzliche Symbole:"; Flags: unchecked
Name: "autostart"; Description: "WhisperDiktier mit Windows starten (Autostart)"; GroupDescription: "Autostart:"

[Files]
Source: "dist\WhisperDiktier\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{#MyAppName} deinstallieren"; Filename: "{uninstallexe}"
Name: "{group}\{#MyAppName} auf GitHub"; Filename: "{#MyAppURL}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; \
  ValueName: "WhisperDiktier"; ValueData: """{app}\{#MyAppExeName}"""; \
  Flags: uninsdeletevalue; Tasks: autostart

[Run]
; Nach der Installation das gewaehlte Modell herunterladen (eigenes Fenster).
; runasoriginaluser: damit Modell + Konfig im AppData des Nutzers landen,
; auch wenn das Setup mit Adminrechten laeuft.
Filename: "{app}\{#MyDownloaderExe}"; Parameters: "{code:GetSelectedModel}"; \
  StatusMsg: "Sprachmodell wird heruntergeladen ..."; Flags: runasoriginaluser
; Danach die App optional starten.
Filename: "{app}\{#MyAppExeName}"; Description: "{#MyAppName} jetzt starten"; \
  Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Heruntergeladene Modelle und Konfiguration beim Deinstallieren entfernen.
Type: filesandordirs; Name: "{userappdata}\WhisperDiktier"

[Code]
var
  ModelPage: TWizardPage;
  rbTiny, rbBase, rbSmall, rbMedium, rbLarge: TRadioButton;
  lblInfo: TLabel;

procedure InitializeWizard;
begin
  ModelPage := CreateCustomPage(wpSelectTasks,
    'Sprachmodell auswaehlen',
    'Waehle das Whisper-Sprachmodell. Es wird nach der Installation einmalig heruntergeladen; danach arbeitet das Programm offline.');

  rbTiny := TRadioButton.Create(ModelPage);
  rbTiny.Parent := ModelPage.Surface;
  rbTiny.Top := 8;
  rbTiny.Width := ModelPage.SurfaceWidth;
  rbTiny.Caption := 'Tiny  (~75 MB)  - sehr schnell, geringste Genauigkeit';

  rbBase := TRadioButton.Create(ModelPage);
  rbBase.Parent := ModelPage.Surface;
  rbBase.Top := rbTiny.Top + 26;
  rbBase.Width := ModelPage.SurfaceWidth;
  rbBase.Caption := 'Base  (~145 MB)  - schnell';

  rbSmall := TRadioButton.Create(ModelPage);
  rbSmall.Parent := ModelPage.Surface;
  rbSmall.Top := rbBase.Top + 26;
  rbSmall.Width := ModelPage.SurfaceWidth;
  rbSmall.Caption := 'Small  (~480 MB)  - gute Balance (empfohlen)';
  rbSmall.Checked := True;

  rbMedium := TRadioButton.Create(ModelPage);
  rbMedium.Parent := ModelPage.Surface;
  rbMedium.Top := rbSmall.Top + 26;
  rbMedium.Width := ModelPage.SurfaceWidth;
  rbMedium.Caption := 'Medium  (~1.5 GB)  - genauer, langsamer';

  rbLarge := TRadioButton.Create(ModelPage);
  rbLarge.Parent := ModelPage.Surface;
  rbLarge.Top := rbMedium.Top + 26;
  rbLarge.Width := ModelPage.SurfaceWidth;
  rbLarge.Caption := 'Large v3  (~3 GB)  - beste Genauigkeit, am langsamsten';

  lblInfo := TLabel.Create(ModelPage);
  lblInfo.Parent := ModelPage.Surface;
  lblInfo.Top := rbLarge.Top + 40;
  lblInfo.Width := ModelPage.SurfaceWidth;
  lblInfo.AutoSize := False;
  lblInfo.Height := 60;
  lblInfo.WordWrap := True;
  lblInfo.Caption := 'Hinweis: Fuer den Download wird einmalig eine Internetverbindung benoetigt. '
    + 'Du kannst das Modell spaeter jederzeit in den Einstellungen aendern.';
end;

function GetSelectedModel(Param: String): String;
begin
  if rbTiny.Checked then Result := 'tiny'
  else if rbBase.Checked then Result := 'base'
  else if rbMedium.Checked then Result := 'medium'
  else if rbLarge.Checked then Result := 'large-v3'
  else Result := 'small';
end;
