; Inno Setup script for HTML to APK Wizard
; Compile this with Inno Setup 6 (https://jrsoftware.org/isinfo.php)
; Produces: Output\HTML2APK-Wizard-Setup.exe
;
; Prerequisite: run build_exe.bat first so dist\html2apk-wizard.exe exists.

#define MyAppName "HTML to APK Wizard"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Your Name"
#define MyAppExeName "html2apk-wizard.exe"

[Setup]
AppId={{B7B0B7B0-1234-4A4A-9C9C-HTML2APKWIZARD}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=Output
OutputBaseFilename=HTML2APK-Wizard-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
; No publisher watermark / bundled ads - a clean, plain installer wizard.
PrivilegesRequired=lowest

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional icons:"

[Files]
Source: "..\dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\template\*"; DestDir: "{app}\template"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
