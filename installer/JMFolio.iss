; Windows installer for JMFolio, built with Inno Setup 7 after PyInstaller:
;   ISCC /DAppVersion=1.2.3 /DSourceDir=dist\JMFolio /DOutputDir=. /DOutputName=JMFolio-1.2.3-windows-x64-setup installer\JMFolio.iss
;
; It installs for the current user into a folder the user chooses, with no administrator rights.
; Outside that folder it only creates the shortcuts the user ticks, and the uninstaller removes them.
; It writes nothing to the registry, so JMFolio is not listed under Settings > Apps; uninstalling is
; done by "unins000.exe" in the program folder, or by deleting the folder.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef SourceDir
  #define SourceDir "..\dist\JMFolio"
#endif
#ifndef OutputDir
  #define OutputDir "..\dist"
#endif
#ifndef OutputName
  #define OutputName "JMFolio-" + AppVersion + "-windows-x64-setup"
#endif

[Setup]
AppId={{6C3F2A51-8D3E-4B9A-9E52-0F1B7C2D4E61}
AppName=JMFolio
AppVersion={#AppVersion}
AppVerName=JMFolio {#AppVersion}
AppPublisher=JMFolio
SetupIconFile=..\assets\JMFolio.ico
VersionInfoVersion={#AppVersion}
VersionInfoDescription=JMFolio Setup
DefaultDirName={autopf}\JMFolio
DisableProgramGroupPage=yes
DirExistsWarning=no
UsePreviousAppDir=no
PrivilegesRequired=lowest
CreateUninstallRegKey=no
Uninstallable=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
ShowLanguageDialog=no
LanguageDetectionMethod=uilanguage
Compression=lzma2/max
SolidCompression=yes
OutputDir={#OutputDir}
OutputBaseFilename={#OutputName}
UninstallDisplayIcon={app}\JMFolio.exe

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "chinesesimp"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[CustomMessages]
english.StartMenuIcon=Create a Start menu shortcut
chinesesimp.StartMenuIcon=创建开始菜单快捷方式

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "startmenuicon"; Description: "{cm:StartMenuIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
; An upgrade replaces the program files of the earlier version; the library pointer and any
; other files the user keeps in the folder stay.
Type: filesandordirs; Name: "{app}\_internal"
Type: filesandordirs; Name: "{app}\licenses"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autodesktop}\JMFolio"; Filename: "{app}\JMFolio.exe"; Tasks: desktopicon
Name: "{autoprograms}\JMFolio"; Filename: "{app}\JMFolio.exe"; Tasks: startmenuicon

[UninstallDelete]
; The program, as a whole: an update in the app may have replaced the files this setup installed.
Type: filesandordirs; Name: "{app}\_internal"
Type: filesandordirs; Name: "{app}\licenses"
Type: files; Name: "{app}\JMFolio.exe"
; Files JMFolio itself makes in its program folder. Libraries, wherever they are, stay.
Type: files; Name: "{app}\.folio-library"
Type: filesandordirs; Name: "{app}\.update"
Type: filesandordirs; Name: "{app}\components"

[Run]
Filename: "{app}\JMFolio.exe"; Description: "{cm:LaunchProgram,JMFolio}"; Flags: nowait postinstall skipifsilent
