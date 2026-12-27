; EdgeNotes-Setup.exe  (installer/build.py calls this with /DVersion=... /DSrc=... /DOut=...)
#define AppName "EdgeNotes"

[Setup]
AppId={{7B0E3C52-6C0B-4B7E-9C39-ED6E40735A11}
AppName={#AppName}
AppVersion={#Version}
AppVerName={#AppName} {#Version}
AppPublisher=IsoBaba
AppPublisherURL=https://github.com/IsoBaba/EdgeNotes
AppSupportURL=https://github.com/IsoBaba/EdgeNotes/issues
VersionInfoVersion={#Version}
PrivilegesRequired=lowest
DefaultDirName={autopf}\{#AppName}
DisableProgramGroupPage=yes
DisableDirPage=auto
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir={#Out}
OutputBaseFilename=EdgeNotes-Setup
SetupIconFile=..\edgenotes.ico
UninstallDisplayIcon={app}\EdgeNotes.exe
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
ShowLanguageDialog=auto
CloseApplications=no

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"

[CustomMessages]
en.Startup=Start EdgeNotes with Windows
tr.Startup=EdgeNotes'u Windows ile başlat
en.Running=EdgeNotes is running. Right-click its icon next to the clock, choose Quit, then click Retry.
tr.Running=EdgeNotes şu anda çalışıyor. Saatin yanındaki simgesine sağ tıklayıp Çıkış'ı seçin, sonra Yeniden Dene'ye tıklayın.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Check: IsNewInstall
Name: "startup"; Description: "{cm:Startup}"; Check: IsNewInstall

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#Src}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\EdgeNotes"; Filename: "{app}\EdgeNotes.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\EdgeNotes"; Filename: "{app}\EdgeNotes.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Registry]
; same value the app's own "Start with Windows" setting uses
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "EdgeNotes"; ValueData: """{app}\EdgeNotes.exe"""; Tasks: startup

[Run]
Filename: "{app}\EdgeNotes.exe"; Description: "{cm:LaunchProgram,EdgeNotes}"; Flags: nowait postinstall skipifsilent

[Code]
const
  RunKey = 'Software\Microsoft\Windows\CurrentVersion\Run';

function IsNewInstall: Boolean;
begin
  Result := not RegKeyExists(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{7B0E3C52-6C0B-4B7E-9C39-ED6E40735A11}_is1');
end;

{ The running app keeps its lock file open, so it cannot be deleted. Works for every version. }
function AppRunning: Boolean;
var
  Dir: String;
begin
  Dir := GetEnv('EDGENOTES_CONFIG_DIR');
  if Dir = '' then
    Dir := ExpandConstant('{userappdata}\EdgeNotes');
  Dir := Dir + '\edgenotes.lock';
  Result := FileExists(Dir) and not DeleteFile(Dir);
end;

{ Ask the app to save and quit (1.1.0 and later listen for this message). }
function CloseApp: Boolean;
var
  I: Integer;
begin
  if AppRunning then
    PostBroadcastMessage(RegisterWindowMessage('EdgeNotes.Quit'), 0, 0);
  for I := 1 to 40 do
  begin
    if not AppRunning then
      Break;
    Sleep(250);
  end;
  while AppRunning do
    if SuppressibleMsgBox(CustomMessage('Running'), mbError, MB_RETRYCANCEL, IDCANCEL) <> IDRETRY then
    begin
      Result := False;
      Exit;
    end;
  Sleep(1500);  { the process is still unloading its files }
  Result := True;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  if CloseApp then
    Result := ''
  else
    Result := CustomMessage('Running');
end;

{ Self-update passes /RELAUNCH=1: open the app again even if the update failed. }
procedure DeinitializeSetup;
var
  Code: Integer;
  Dir: String;
begin
  if ExpandConstant('{param:RELAUNCH|0}') = '1' then
  begin
    Dir := ExpandConstant('{param:DIR|}');
    if FileExists(Dir + '\EdgeNotes.exe') then
      Exec(Dir + '\EdgeNotes.exe', '', Dir, SW_SHOWNORMAL, ewNoWait, Code);
  end;
end;

function InitializeUninstall: Boolean;
begin
  Result := CloseApp;
end;

procedure CurUninstallStepChanged(Step: TUninstallStep);
var
  Cmd: String;
begin
  if Step = usUninstall then
    if RegQueryStringValue(HKCU, RunKey, 'EdgeNotes', Cmd) and (Pos(Lowercase(ExpandConstant('{app}\')), Lowercase(Cmd)) > 0) then
      RegDeleteValue(HKCU, RunKey, 'EdgeNotes');
end;
