[Setup]
AppId={{F218C445-8DE7-4F7D-A7C0-8E97F8644F08}
AppName=JARVIS
AppVersion={#Version}
AppPublisher=JARVIS
AppMutex=Local\JARVIS.Desktop.v1
DefaultDirName={localappdata}\Programs\JARVIS
DefaultGroupName=JARVIS
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
WizardStyle=modern
SetupIconFile=..\artifacts\jarvis.ico
UninstallDisplayIcon={app}\JARVIS.exe
OutputDir=..\artifacts
OutputBaseFilename=JARVIS-Setup-{#Version}-x64
Compression=lzma2/fast
SolidCompression=yes
CloseApplications=no

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked

[InstallDelete]
Type: files; Name: "{app}\jarvis\__main__.py"
Type: files; Name: "{app}\frontend\dist\index.html"
Type: files; Name: "{app}\frontend\dist\manifest.webmanifest"
Type: files; Name: "{app}\frontend\dist\sw.js"

[Files]
Source: "{#Payload}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\JARVIS"; Filename: "{app}\JARVIS.exe"
Name: "{autodesktop}\JARVIS"; Filename: "{app}\JARVIS.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\JARVIS.exe"; Description: "JARVIS'i başlat"; Flags: nowait postinstall skipifsilent
