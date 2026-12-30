; Inno Setup script for the AudioEdition Windows installer.
; Built by .github/workflows/build.yml:
;   iscc /DAppVersion=1.0.0 packaging\audioedition.iss
; Expects the PyInstaller output in dist\AudioEdition\.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{28F40E68-7350-4CDC-8E15-C07FA3390B27}
AppName=AudioEdition
AppVersion={#AppVersion}
AppPublisher=Richmond Talking News
AppPublisherURL=https://github.com/cakeinmilk/AudioEdition
AppSupportURL=https://github.com/cakeinmilk/AudioEdition/issues
DefaultDirName={autopf}\AudioEdition
DefaultGroupName=AudioEdition
DisableProgramGroupPage=yes
; Per-user install by default, so no administrator rights are needed.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist
OutputBaseFilename=AudioEdition-{#AppVersion}-Windows-Setup
SetupIconFile=build\audioedition.ico
UninstallDisplayIcon={app}\AudioEdition.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ChangesAssociations=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\AudioEdition\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\AudioEdition"; Filename: "{app}\AudioEdition.exe"
Name: "{autodesktop}\AudioEdition"; Filename: "{app}\AudioEdition.exe"; Tasks: desktopicon

[Registry]
; Double-clicking a saved .audioedition running order opens it in AudioEdition.
; (.kards files from KARDS4 are left to KARDS4; File > Open reads them.)
Root: HKA; Subkey: "Software\Classes\.audioedition"; ValueType: string; ValueName: ""; ValueData: "AudioEdition.RunningOrder"; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\AudioEdition.RunningOrder"; ValueType: string; ValueName: ""; ValueData: "AudioEdition running order"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\AudioEdition.RunningOrder\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\AudioEdition.exe,0"
Root: HKA; Subkey: "Software\Classes\AudioEdition.RunningOrder\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\AudioEdition.exe"" ""%1"""

[Run]
Filename: "{app}\AudioEdition.exe"; Description: "{cm:LaunchProgram,AudioEdition}"; Flags: nowait postinstall skipifsilent
