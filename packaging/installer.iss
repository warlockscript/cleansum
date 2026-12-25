; CleanSum Windows installer (Inno Setup 6). Built by: build_release.bat installer
#ifndef AppVersion
  #error Build this through build_release.bat, which passes the version.
#endif
#define AppName "CleanSum"
#define AppExe "CleanSum.exe"

[Setup]
; Never change this GUID: it is how a later setup finds and upgrades this one.
AppId={{079FD2FD-039E-41B5-9E28-7AE76FDCE2D0}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Master Pro Sounds and Lights Services
VersionInfoVersion={#AppVersion}
DefaultDirName={autopf}\CleanSum
DisableProgramGroupPage=yes
OutputDir=..\installer-output
OutputBaseFilename=CleanSum-Setup-{#AppVersion}
Compression=lzma2/max
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
; Installs for the current user, so no administrator prompt is needed.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
LicenseFile=..\LICENSE
WizardStyle=modern
SetupIconFile=cleansum.ico
UninstallDisplayIcon={app}\{#AppExe}
CloseApplications=yes
RestartApplications=no
ChangesAssociations=yes

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"
Name: "assoc"; Description: "Open CleanSum plans (.cleansum) with CleanSum"

[InstallDelete]
; Only this program's own folder, so an upgrade leaves no stale libraries.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\CleanSum\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\CleanSum"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\CleanSum"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
Root: HKA; Subkey: "Software\Classes\.cleansum\OpenWithProgids"; ValueType: string; ValueName: "CleanSum.Plan"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\CleanSum.Plan"; ValueType: string; ValueName: ""; ValueData: "CleanSum plan"; Flags: uninsdeletekey; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\CleanSum.Plan\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\{#AppExe},0"; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\CleanSum.Plan\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExe}"" ""%1"""; Tasks: assoc

[Run]
Filename: "{app}\{#AppExe}"; Description: "Start CleanSum"; Flags: nowait postinstall skipifsilent
