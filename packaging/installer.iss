; Inno Setup script for CK3 Character Manager.
; Build the program first (dist\CK3CharacterManager), then compile this file
; with Inno Setup 6 (ISCC.exe). The installer is written to installer_output\.

#define AppName "CK3 Character Manager"
#define AppExe "CK3CharacterManager.exe"
#define AppVersion "2.6.0"
#define AppPublisher "Alfarojo25"

[Setup]
AppId={{6F1C2B7E-3D4A-4E8B-9C1F-0C4B3A2D1E01}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
LicenseFile=installer_license.txt
OutputDir=..\installer_output
OutputBaseFilename=CK3CharacterManager-Setup-{#AppVersion}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequiredOverridesAllowed=dialog
UninstallDisplayIcon={app}\{#AppExe}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[CustomMessages]
english.DesktopIcon=Create a desktop shortcut
spanish.DesktopIcon=Crear acceso directo en el escritorio
english.OpenApp=Launch {#AppName}
spanish.OpenApp=Abrir {#AppName}
english.DataTitle=Data folder
spanish.DataTitle=Carpeta de datos
english.DataDesc=Where the databases and settings will be saved
spanish.DataDesc=Donde se guardaran las bases de datos y la configuracion
english.DataSub=Choose a folder. You can change it later in Settings.
spanish.DataSub=Elige una carpeta. Puedes cambiarla despues en Ajustes.

[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\CK3CharacterManager\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:OpenApp}"; Flags: nowait postinstall skipifsilent

[Code]
var
  DataDirPage: TInputDirWizardPage;

procedure InitializeWizard;
begin
  { Page asking where the data (databases, settings, logs) will be stored }
  DataDirPage := CreateInputDirPage(wpSelectDir,
    CustomMessage('DataTitle'), CustomMessage('DataDesc'), CustomMessage('DataSub'),
    True, 'CK3CharacterManager');
  DataDirPage.Add('');
  DataDirPage.Values[0] := ExpandConstant('{userdocs}\CK3CharacterManager');
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  DataDir: String;
begin
  if CurStep = ssPostInstall then
  begin
    DataDir := DataDirPage.Values[0];
    ForceDirectories(DataDir);
    { The program reads this file to know where to keep its data }
    SaveStringToFile(ExpandConstant('{app}\data_location.txt'), DataDir, False);
  end;
end;
