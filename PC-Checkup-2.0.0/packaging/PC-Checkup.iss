#ifndef AppVersion
  #define AppVersion "2.0.0"
#endif

#define AppName "PC Checkup"
#define AppExe "PC Checkup.exe"

[Setup]
AppId={{9CDA5A0E-6B0B-4B70-8D58-33B69D5D94C2}
AppName={#AppName}
AppVersion={#AppVersion}
AppComments=Monitor local de solo lectura.
LicenseFile=..\LICENSE
DefaultDirName={localappdata}\Programs\PC Checkup
DefaultGroupName=PC Checkup
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
OutputDir=..\dist-installer
OutputBaseFilename=PC-Checkup-Setup-{#AppVersion}
SetupIconFile=..\assets\pc-checkup.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
Uninstallable=yes
UsePreviousAppDir=yes
DisableWelcomePage=no

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el escritorio"; GroupDescription: "Accesos directos:"; Flags: unchecked

[Files]
Source: "..\dist\PC Checkup\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\PC Checkup"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"
Name: "{autodesktop}\PC Checkup"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Abrir PC Checkup"; Flags: postinstall nowait skipifsilent
