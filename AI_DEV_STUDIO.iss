; Build with Inno Setup 6 on Windows AFTER BUILD_WINDOWS.bat.
[Setup]
AppId={{E18AE8A0-F239-41F7-83B1-2F7DDCE53E01}
AppName=AI Dev Studio
AppVersion=6.2.0
AppPublisher=AI Dev Studio
DefaultDirName={localappdata}\Programs\AI Dev Studio
DefaultGroupName=AI Dev Studio
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
UsePreviousAppDir=yes
OutputDir=installer
OutputBaseFilename=AI_Dev_Studio_V5_Setup
SetupIconFile=studio.ico
UninstallDisplayIcon={app}\AIDevStudio.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: unchecked

[Files]
Source: "dist\AIDevStudio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\AI Dev Studio"; Filename: "{app}\AIDevStudio.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\AI Dev Studio"; Filename: "{app}\AIDevStudio.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\AIDevStudio.exe"; Description: "Launch AI Dev Studio"; Flags: nowait postinstall skipifsilent

; Intentionally no UninstallDelete or directory deletion: user data and Ollama weights remain.
