; Inno Setup script: Typing Academy for Windows (per-user install,
; no administrator rights needed). Build on Windows after PyInstaller:
;   iscc /DMyAppVersion=0.4.0 packaging\windows\typing-academy.iss
; Data lives in %LOCALAPPDATA%\TypingAcademy and is NOT touched by
; install, upgrade or uninstall.

#ifndef MyAppVersion
  #define MyAppVersion "0.4.0"
#endif
#define MyAppName "Typing Academy"
#define MyAppExeName "TypingAcademy.exe"
#define MyAppPublisher "Sathi Patra"

[Setup]
AppId={{8F3A6C2E-4B1D-4E7A-9C5F-2D6B8A1E4F70}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\Typing Academy
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\..\dist-windows
OutputBaseFilename=Typing-Academy-{#MyAppVersion}-windows-x64-setup
SetupIconFile=typing-academy.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
LicenseFile=..\..\LICENSE
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
VersionInfoVersion={#MyAppVersion}
VersionInfoProductName={#MyAppName}
VersionInfoDescription=Typing Academy setup
VersionInfoCopyright=Copyright (c) 2026 Sathi Patra. MIT Licence.
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "..\..\dist\TypingAcademy\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent unchecked
