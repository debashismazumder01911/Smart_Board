; Inno Setup 6 Script for Smart Board Pro ICT (Windows x64)
#define MyAppName "Smart Board Pro ICT"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Smart Board Pro ICT"
#define MyAppExeName "SmartBoardProICT.exe"

[Setup]
AppId={{8D4F6A29-91D4-4F92-9A7C-2B6E4F120A10}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\SmartBoardProICT
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
LicenseFile=..\LICENSES\LICENSE.txt
OutputDir=..\output
OutputBaseFilename=SmartBoardProICT_Setup_{#MyAppVersion}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
ChangesAssociations=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "associate_sbict"; Description: "Associate .sbict lesson files with {#MyAppName}"; GroupDescription: "File Associations:"

[Files]
Source: "..\dist\SmartBoardProICT\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\docs\User_Manual_BN.html"; DestDir: "{app}\docs"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Bengali User Manual (বাংলা ম্যানুয়াল)"; Filename: "{app}\docs\User_Manual_BN.html"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
Root: HKA; Subkey: "Software\Classes\.sbict"; ValueType: string; ValueName: ""; ValueData: "SmartBoardProICT.Lesson"; Flags: uninsdeletevalue; Tasks: associate_sbict
Root: HKA; Subkey: "Software\Classes\SmartBoardProICT.Lesson"; ValueType: string; ValueName: ""; ValueData: "Smart Board Pro ICT Lesson"; Flags: uninsdeletekey; Tasks: associate_sbict
Root: HKA; Subkey: "Software\Classes\SmartBoardProICT.Lesson\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\{#MyAppExeName},0"; Tasks: associate_sbict
Root: HKA; Subkey: "Software\Classes\SmartBoardProICT.Lesson\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: associate_sbict

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
