; Windows installer for JMFolio, built with Inno Setup 7 after PyInstaller:
;   ISCC /DAppVersion=1.2.3 /DSourceDir=dist\JMFolio /DOutputDir=. /DOutputName=JMFolio-1.2.3-windows-x64-setup installer\JMFolio.iss
;
; It installs for the current user into a folder the user chooses, with no administrator rights.
; Outside that folder it only creates the shortcuts the user ticks, and the uninstaller removes them.
; It writes nothing to the registry, so JMFolio is not listed under Settings > Apps; uninstalling is
; done by "unins000.exe" in the program folder, or by deleting the folder.
;
; The uninstaller keeps the library. When the library is the Data folder inside the program folder,
; it offers, unticked, to delete it too. Silent uninstalls keep it unless /DELETEDATA is given.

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
; Refresh Explorer's icon cache when setup replaces an older JMFolio.exe at the same path.
ChangesAssociations=yes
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
english.UninstallIntro=JMFolio will be removed from this computer.
chinesesimp.UninstallIntro=将从这台电脑卸载 JMFolio。
english.DeleteLibrary=Also delete the library
chinesesimp.DeleteLibrary=同时删除书库
english.DeleteLibraryNote=The comics, covers, reading progress and settings in this folder are deleted and cannot be recovered:%n%1%nWithout the tick, the library stays where it is.
chinesesimp.DeleteLibraryNote=这个文件夹里的漫画、封面、阅读进度和设置都会删除，无法恢复：%n%1%n不勾选时，书库原样留下。
english.UninstallButton=Uninstall
chinesesimp.UninstallButton=卸载
english.StillRunning=JMFolio is still running. Close it, then click OK to continue.
chinesesimp.StillRunning=JMFolio 还在运行。请先关闭它，再点「确定」继续。
english.LibraryKept=The library was not deleted, because a file in it is in use. It is still in:%n%n%1
chinesesimp.LibraryKept=书库没有删除，因为里面有文件正在使用。它还在：%n%n%1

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

[Code]
var
  DeleteData: Boolean;

{ The library JMFolio offers to keep in its own folder on a first start. }
function DataDir: String;
begin
  Result := ExpandConstant('{app}\Data');
end;

{ Only a library is ever offered for deleting: a Data folder with a catalog in it. Libraries kept in
  other folders are not looked for, and nothing outside the program folder is deleted. }
function HasLibrary: Boolean;
begin
  Result := FileExists(DataDir + '\catalog.sqlite');
end;

{ /DELETEDATA lets a silent uninstall delete the library; it is meant for tests. }
function DeleteDataParameter: Boolean;
var
  I: Integer;
begin
  Result := False;
  for I := 1 to ParamCount do
    if CompareText(ParamStr(I), '/DELETEDATA') = 0 then
      Result := True;
end;

{ A program that is running cannot be opened for writing. }
function InUse(const FileName: String): Boolean;
var
  Stream: TFileStream;
begin
  Result := False;
  if not FileExists(FileName) then
    Exit;
  try
    Stream := TFileStream.Create(FileName, fmOpenReadWrite or fmShareExclusive);
    Stream.Free;
  except
    Result := True;
  end;
end;

{ A path with line breaks after folder names, so that a long one shows whole. A static text breaks
  lines at spaces only, and a path may have none. Lines counts the lines. }
function WrappedPath(const Path: String; var Lines: Integer): String;
var
  I, Width: Integer;
begin
  Result := '';
  Width := 0;
  Lines := 1;
  for I := 1 to Length(Path) do
  begin
    Result := Result + Path[I];
    { Chinese characters are about twice as wide as Latin ones. }
    if Ord(Path[I]) > 255 then
      Width := Width + 2
    else
      Width := Width + 1;
    if (I < Length(Path)) and (((Path[I] = '\') and (Width >= 40)) or (Width >= 56)) then
    begin
      Result := Result + #13#10;
      Width := 0;
      Lines := Lines + 1;
    end;
  end;
end;

{ Says that JMFolio will be uninstalled and offers, unticked, to delete the library with it.
  Returns False when the user cancels. }
function AskAboutLibrary: Boolean;
var
  Form: TSetupForm;
  Intro, Note: TNewStaticText;
  Box: TNewCheckBox;
  UninstallButton, CancelButton: TNewButton;
  W, PathLines: Integer;
  Path: String;
begin
  Path := WrappedPath(DataDir, PathLines);
  { Room for the sentences around the path, which take up to four lines. }
  Form := CreateCustomForm(460, 132 + 15 * (PathLines + 4), False, True);
  try
    Form.Caption := FmtMessage(SetupMessage(msgUninstallAppFullTitle), ['JMFolio']);

    Intro := TNewStaticText.Create(Form);
    Intro.Parent := Form;
    Intro.Left := ScaleX(14);
    Intro.Top := ScaleY(14);
    Intro.Caption := CustomMessage('UninstallIntro');

    Box := TNewCheckBox.Create(Form);
    Box.Parent := Form;
    Box.Left := ScaleX(14);
    Box.Top := ScaleY(46);
    Box.Width := Form.ClientWidth - ScaleX(28);
    Box.Height := ScaleY(20);
    Box.Caption := CustomMessage('DeleteLibrary');
    Box.Checked := False;

    Note := TNewStaticText.Create(Form);
    Note.Parent := Form;
    Note.Left := ScaleX(32);
    Note.Top := ScaleY(70);
    Note.AutoSize := False;
    Note.WordWrap := True;
    Note.Width := Form.ClientWidth - ScaleX(46);
    Note.Height := ScaleY(15 * (PathLines + 4));
    Note.Caption := FmtMessage(CustomMessage('DeleteLibraryNote'), [Path]);

    UninstallButton := TNewButton.Create(Form);
    UninstallButton.Parent := Form;
    UninstallButton.Caption := CustomMessage('UninstallButton');
    UninstallButton.Top := Form.ClientHeight - ScaleY(23 + 12);
    UninstallButton.Height := ScaleY(23);
    UninstallButton.ModalResult := mrOk;
    UninstallButton.Default := True;

    CancelButton := TNewButton.Create(Form);
    CancelButton.Parent := Form;
    CancelButton.Caption := SetupMessage(msgButtonCancel);
    CancelButton.Top := UninstallButton.Top;
    CancelButton.Height := ScaleY(23);
    CancelButton.ModalResult := mrCancel;
    CancelButton.Cancel := True;

    W := Form.CalculateButtonWidth([UninstallButton.Caption, CancelButton.Caption]);
    UninstallButton.Width := W;
    CancelButton.Width := W;
    CancelButton.Left := Form.ClientWidth - W - ScaleX(14);
    UninstallButton.Left := CancelButton.Left - W - ScaleX(6);

    Form.ActiveControl := UninstallButton;
    Result := Form.ShowModal() = mrOk;
    DeleteData := Result and Box.Checked;
  finally
    Form.Free;
  end;
end;

function InitializeUninstall: Boolean;
begin
  Result := True;
  DeleteData := False;
  { A running JMFolio keeps its program files, and the library it has open, from being removed. }
  while InUse(ExpandConstant('{app}\JMFolio.exe')) do
  begin
    if UninstallSilent or (MsgBox(CustomMessage('StillRunning'), mbError, MB_OKCANCEL) = IDCANCEL) then
    begin
      Result := False;
      Exit;
    end;
  end;
  if not HasLibrary then
    Exit;
  if UninstallSilent then
    DeleteData := DeleteDataParameter
  else
    Result := AskAboutLibrary;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Doomed: String;
begin
  if (CurUninstallStep <> usPostUninstall) or not DeleteData then
    Exit;
  { The library goes as a whole or not at all: the folder is renamed first, which fails while a file
    in it is in use, and only then deleted. }
  Doomed := DataDir + '.deleting';
  DelTree(Doomed, True, True, True);
  if RenameFile(DataDir, Doomed) then
  begin
    DelTree(Doomed, True, True, True);
    { Nothing else is left in the program folder then. }
    RemoveDir(ExpandConstant('{app}'));
  end
  else if not UninstallSilent then
    MsgBox(FmtMessage(CustomMessage('LibraryKept'), [DataDir]), mbInformation, MB_OK);
end;
