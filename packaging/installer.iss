; Inno Setup script for CK3 Character Manager.
; Build the program first (dist\CK3CharacterManager), then compile this file
; with Inno Setup (ISCC.exe). The installer is written to installer_output\.

#define AppName "CK3 Character Manager"
#define AppExe "CK3CharacterManager.exe"
#define AppVersion "2.4.0"
#define AppPublisher "Alfarojo25"

[Setup]
AppId={{6F1C2B7E-3D4A-4E8B-9C1F-0C4B3A2D1E01}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
LicenseFile=..\LICENSE
OutputDir=..\installer_output
OutputBaseFilename=CK3CharacterManager-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequiredOverridesAllowed=dialog

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[CustomMessages]
english.DesktopIcon=Create a desktop shortcut
spanish.DesktopIcon=Crear acceso directo en el escritorio
english.OpenApp=Launch {#AppName}
spanish.OpenApp=Abrir {#AppName}

[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\CK3CharacterManager\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:OpenApp}"; Flags: nowait postinstall skipifsilent
