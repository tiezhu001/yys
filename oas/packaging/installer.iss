#ifndef MyAppVersion
  #define MyAppVersion "1.0.0"
#endif

#define MyAppName "OAS"
#define MyAppDisplayName "OAS 阴阳师自动化助手"
#define MyAppPublisher "OAS"
#define MyAppExeName "OAS.exe"

[Setup]
AppId={{7F6A3B91-8D2E-4C11-9E42-0A5100000101}
AppName={#MyAppDisplayName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\{#MyAppName}
DefaultGroupName={#MyAppDisplayName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist
OutputBaseFilename=OAS-Setup-{#MyAppVersion}
SetupIconFile=..\deploy\launcher\logo.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/fast
SolidCompression=no
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut (OAS)"; GroupDescription: "Additional shortcuts:"

[Files]
Source: "..\dist\OAS\config\deploy.yaml"; DestDir: "{app}\config"; Flags: ignoreversion onlyifdoesntexist
Source: "..\dist\OAS\*"; DestDir: "{app}"; Excludes: "config\deploy.yaml"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppDisplayName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppDisplayName}"; Flags: nowait postinstall skipifsilent
