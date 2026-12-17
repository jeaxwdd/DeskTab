; Builds DeskTab-Setup.exe from app\dist\DeskTab. Run build_exe.bat first, then:
;   ISCC.exe /DAppVersion=2.0.0 app\tools\installer.iss
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef AppName
  #define AppName "DeskTab"
#endif

[Setup]
AppId={#AppName}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=jeaxwdd
AppPublisherURL=https://github.com/jeaxwdd/DeskTab
; Per user: no administrator prompt, and DeskTab can write config.json next to its exe.
PrivilegesRequired=lowest
DefaultDirName={autopf}\{#AppName}
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
WizardStyle=modern
ShowLanguageDialog=no
SetupIconFile=..\icon.ico
UninstallDisplayIcon={app}\DeskTab.exe
OutputDir=..\dist
OutputBaseFilename={#AppName}-Setup
Compression=lzma2
SolidCompression=yes
; An update has to replace a running DeskTab.
CloseApplications=force
RestartApplications=no

[Languages]
Name: en; MessagesFile: "compiler:Default.isl"
Name: tr; MessagesFile: "compiler:Languages\Turkish.isl"

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\DeskTab\*"; DestDir: "{app}"; Excludes: "config.json,desktab.log"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\DeskTab.exe"
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\DeskTab.exe"

[Run]
Filename: "{app}\DeskTab.exe"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: files; Name: "{app}\config.json"
Type: files; Name: "{app}\config.json.invalid"
Type: files; Name: "{app}\desktab.log"
