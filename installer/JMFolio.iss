; Windows installer for JMFolio, built with Inno Setup 7 after PyInstaller:
;   ISCC /DAppVersion=1.2.3 /DSourceDir=dist\JMFolio /DOutputDir=. /DOutputName=JMFolio-1.2.3-windows-x64-setup installer\JMFolio.iss
;
; It installs for the current user into a folder the user chooses, with no administrator rights.
; Outside that folder it only creates the shortcuts the user ticks, and the uninstaller removes them.
; It writes nothing to the registry, so JMFolio is not listed under Settings > Apps; uninstalling is
; done by "unins000.exe" in the program folder, or by deleting the folder.
;
; The uninstaller offers to delete the last library this copy opened, with its path shown and the
; box unticked. A silent uninstall only honors /DELETEDATA for the default Data folder.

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
english.DeleteLibraryNote=Checking this box permanently deletes the entire folder below, including all files it contains.%n%1
chinesesimp.DeleteLibraryNote=勾选后将永久删除下方的整个文件夹，包括里面的所有文件。%n%1
english.UninstallButton=Uninstall
chinesesimp.UninstallButton=卸载
english.StillRunning=JMFolio is still running. Close it, then click OK to continue.
chinesesimp.StillRunning=JMFolio 还在运行。请先关闭它，再点「确定」继续。
english.LibraryKept=The library could not be completely removed. Check this folder:%n%n%1
chinesesimp.LibraryKept=书库未能完整删除，请检查这个文件夹：%n%n%1

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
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
; Files JMFolio itself makes in its program folder. Optional library removal is handled in [Code].
Type: files; Name: "{app}\.folio-library"
Type: filesandordirs; Name: "{app}\.update"
Type: filesandordirs; Name: "{app}\components"

[Run]
Filename: "{app}\JMFolio.exe"; Description: "{cm:LaunchProgram,JMFolio}"; Flags: nowait postinstall skipifsilent

[Code]
var
  DeleteData: Boolean;
  LibraryDir: String;

function SqliteOpen(FileName: AnsiString; var Db: NativeInt; Flags: Integer; Vfs: NativeInt): Integer;
  external 'sqlite3_open_v2@{sys}\winsqlite3.dll stdcall delayload uninstallonly';
function SqliteExec(Db: NativeInt; Sql: AnsiString; Callback, Arg, ErrorText: NativeInt): Integer;
  external 'sqlite3_exec@{sys}\winsqlite3.dll stdcall delayload uninstallonly';
function SqliteClose(Db: NativeInt): Integer;
  external 'sqlite3_close@{sys}\winsqlite3.dll stdcall delayload uninstallonly';

function HasLibrary(const Dir: String): Boolean;
var
  Catalog: String;
  Db: NativeInt;
begin
  Result := False;
  Catalog := AddBackslash(Dir) + 'catalog.sqlite';
  if not FileExists(Catalog) then Exit;
  Db := 0;
  try
    try
      { Open read-only. These columns exist in every JMFolio catalog format. }
      if SqliteOpen(Utf8Encode(Catalog), Db, 1, 0) = 0 then
        Result := SqliteExec(Db, 'SELECT b.id, b.meta, b.cover, e.id, e.hash, e.path, e.pages, e.position ' +
          'FROM books b, editions e LIMIT 0', 0, 0, 0) = 0;
    finally
      if Db <> 0 then SqliteClose(Db);
    end;
  except
    Log('Could not identify the library: ' + GetExceptionMessage);
  end;
end;

{ library_store.write_pointer writes UTF-8: a relative path inside the program folder or an
  absolute path elsewhere. Read it before [UninstallDelete] removes the pointer. }
function FindLibrary: String;
var
  AppDir, PointerFile, Dir, Drive: String;
  Lines: TArrayOfString;
begin
  Result := '';
  AppDir := ExpandConstant('{app}');
  PointerFile := AddBackslash(AppDir) + '.folio-library';
  Dir := 'Data';
  if DirExists(PointerFile) then Exit;
  if FileExists(PointerFile) then begin
    if not LoadStringsFromFile(PointerFile, Lines) then Exit;
    if GetArrayLength(Lines) <> 1 then Exit;
    Dir := PathConvertSuperToNormal(PathNormalizeSlashes(Trim(Lines[0])));
  end;
  if (Dir = '') or PathHasInvalidCharacters(Dir, True) then Exit;
  if PathIsRooted(Dir) then begin
    Drive := ExtractFileDrive(Dir);
    if (Drive = '') or (Copy(Dir, Length(Drive) + 1, 1) <> '\') then Exit;
  end;
  Dir := RemoveBackslashUnlessRoot(ExpandFileName(PathCombine(AppDir, Dir)));
  { A drive/share root, a user profile or the program's own parent is not a dedicated library. }
  if (Length(Dir) <= Length(ExtractFileDrive(Dir)) + 1) or
     PathStartsWith(AddBackslash(GetEnv('USERPROFILE')), AddBackslash(Dir), True) or
     PathStartsWith(AddBackslash(AppDir), AddBackslash(Dir), True) then Exit;
  if HasLibrary(Dir) then Result := Dir;
end;

{ /DELETEDATA lets a silent uninstall remove the default Data library. }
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
  Path := WrappedPath(LibraryDir, PathLines);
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
    Note.ShowAccelChar := False;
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
  LibraryDir := FindLibrary;
  if LibraryDir = '' then
    Exit;
  if UninstallSilent then
    DeleteData := PathSame(LibraryDir, ExpandConstant('{app}\Data')) and DeleteDataParameter
  else
    Result := AskAboutLibrary;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Doomed, Remaining: String;
begin
  if (CurUninstallStep <> usPostUninstall) or not DeleteData then
    Exit;
  Remaining := LibraryDir;
  if HasLibrary(LibraryDir) and not InUse(AddBackslash(LibraryDir) + '.jmfolio-lock') then begin
    { Rename only the folder shown to the user. A pre-existing sibling is never removed. }
    Doomed := GenerateUniqueName(ExtractFileDir(LibraryDir), '.deleting');
    if RenameFile(LibraryDir, Doomed) then begin
      if DelTree(Doomed, True, True, True) then begin
        RemoveDir(ExpandConstant('{app}'));
        Exit;
      end;
      if not RenameFile(Doomed, LibraryDir) then Remaining := Doomed;
    end;
  end;
  if not UninstallSilent then
    MsgBox(FmtMessage(CustomMessage('LibraryKept'), [Remaining]), mbInformation, MB_OK);
end;
