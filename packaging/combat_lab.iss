#ifndef BuildVersion
  #define BuildVersion "0.11.0-alpha-dawn-dev.20b"
#endif
[Setup]
AppId=ClaususCombatLab
AppName=CLAUSUS Combat Laboratory
AppVersion={#BuildVersion}
AppPublisher=CLAUSUS
AppPublisherURL=https://saveme445.github.io/Game/
DefaultDirName={localappdata}\Programs\Clausus Combat Laboratory
DefaultGroupName=CLAUSUS Combat Laboratory
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\release
OutputBaseFilename=CLAUSUS-CombatLab-Windows-x64-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName=CLAUSUS Combat Laboratory
UninstallDisplayIcon={app}\Clausus.exe
CloseApplications=yes
RestartApplications=no
[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
[Files]
Source: "..\bundle\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\CLAUSUS Combat Laboratory"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\game\packaged_playtest.py"""; WorkingDir: "{app}"; IconFilename: "{app}\Clausus.exe"
Name: "{userdesktop}\CLAUSUS Combat Laboratory"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\game\packaged_playtest.py"""; WorkingDir: "{app}"; IconFilename: "{app}\Clausus.exe"; Tasks: desktopicon
Name: "{group}\CLAUSUS Graphics Settings"; Filename: "{app}\python\python.exe"; Parameters: """{app}\game\packaged_playtest.py"" --configure"; WorkingDir: "{app}"
Name: "{group}\Uninstall CLAUSUS"; Filename: "{uninstallexe}"
[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\game\packaged_playtest.py"""; WorkingDir: "{app}"; Description: "Launch CLAUSUS Combat Laboratory"; Flags: nowait postinstall skipifsilent
