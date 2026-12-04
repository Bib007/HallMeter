#ifndef MyAppVersion
#define MyAppVersion "0.1.0"
#endif
[Setup]
AppId={{FC63FF5E-8552-4B61-A09C-B0C9952EA613}
AppName=HallMeter
AppVersion={#MyAppVersion}
AppPublisher=HallMeter
DefaultDirName={localappdata}\Programs\AudioMeter-Sal
DefaultGroupName=HallMeter
PrivilegesRequired=lowest
OutputDir=release
OutputBaseFilename=HallMeter-Setup
SetupIconFile=assets\logo.ico
UninstallDisplayIcon={app}\AudioMeter-Sal.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableWelcomePage=no
WizardImageFile=assets\wizard.bmp
WizardSmallImageFile=assets\wizard-small.bmp
AppPublisherURL=https://github.com/Bib007/HallMeter
AppSupportURL=https://github.com/Bib007/HallMeter/issues
AppUpdatesURL=https://github.com/Bib007/HallMeter/releases/latest
VersionInfoDescription=HallMeter Setup
VersionInfoProductName=HallMeter
CloseApplications=yes
RestartApplications=no
DisableProgramGroupPage=yes
[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "da"; MessagesFile: "compiler:Languages\Danish.isl"
[CustomMessages]
en.DesktopShortcut=Create a desktop shortcut
da.DesktopShortcut=Opret genvej på skrivebordet
en.AutoStart=Start HallMeter with Windows
da.AutoStart=Start HallMeter med Windows
en.LaunchApp=Start HallMeter
da.LaunchApp=Start HallMeter
[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopShortcut}"; Flags: checkedonce
Name: "autostart"; Description: "{cm:AutoStart}"; Flags: checkedonce
[Files]
; Keep the legacy executable name and install location to preserve existing settings and autostart.
Source: "dist\HallMeter.exe"; DestDir: "{app}"; DestName: "AudioMeter-Sal.exe"; Flags: ignoreversion
[Icons]
Name: "{autoprograms}\HallMeter"; Filename: "{app}\AudioMeter-Sal.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\HallMeter"; Filename: "{app}\AudioMeter-Sal.exe"; WorkingDir: "{app}"; Tasks: desktopicon
[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "AudioMeterSal"; ValueData: """{app}\AudioMeter-Sal.exe"" --autostart"; Flags: uninsdeletevalue; Tasks: autostart
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "AudioMeterSal"; Flags: deletevalue; Tasks: not autostart
[Run]
Filename: "{app}\AudioMeter-Sal.exe"; Description: "{cm:LaunchApp}"; Flags: nowait postinstall skipifsilent
