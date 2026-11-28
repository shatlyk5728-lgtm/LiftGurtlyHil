; Inno Setup installer for LiftGurtlyHil
#define MyAppName "LiftGurtlyHil"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "LiftGurtlyHil"
#define MyAppExeName "LiftGurtlyHil.exe"

[Setup]
AppId={{A1D4B65C-7F2B-4A6A-9E31-5C4F2A9B7D10}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\LiftGurtlyHil
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=installer-output
OutputBaseFilename=LiftGurtlyHil-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName={#MyAppName}
SetupLogging=yes

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Создать ярлык на рабочем столе"; GroupDescription: "Дополнительные значки:"; Flags: unchecked

[Files]
Source: "dist\LiftGurtlyHil.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\LiftGurtlyHil"; Filename: "{app}\LiftGurtlyHil.exe"
Name: "{autodesktop}\LiftGurtlyHil"; Filename: "{app}\LiftGurtlyHil.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\LiftGurtlyHil.exe"; Description: "Запустить LiftGurtlyHil"; Flags: postinstall nowait skipifsilent
