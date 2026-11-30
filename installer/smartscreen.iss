; Smart-Screen installer (Inno Setup 6.3+ / 7).
; Build:  ISCC.exe /DAppVersion=1.0 /DAppBuild=1 smartscreen.iss      (build.ps1 -Installer does this)
; Needs app\dist\Smart-Screen\ (PyInstaller output) to exist first.

#ifndef AppVersion
  #define AppVersion "1.0"
#endif
#ifndef AppBuild
  #define AppBuild "0"
#endif
#define AppName "Smart-Screen"
#define AppExe "Smart-Screen.exe"

[Setup]
; AppId identifies the install for upgrades/uninstall - NEVER change it.
AppId={{AA5753B8-3267-468A-BC70-7E67CCBF6E80}
AppName={#AppName}
AppVersion={#AppVersion} build {#AppBuild}
AppVerName={#AppName} v{#AppVersion} build {#AppBuild}
AppPublisher=PluS98
AppPublisherURL=https://corenetbase.com/Smart-Screen/
AppSupportURL=https://github.com/Plus98ir/Smart-Screen
AppUpdatesURL=https://github.com/Plus98ir/Smart-Screen/releases
VersionInfoVersion={#AppVersion}.0.{#AppBuild}
VersionInfoCompany=PluS98
VersionInfoProductName={#AppName}
VersionInfoProductVersion={#AppVersion}.0.{#AppBuild}
VersionInfoDescription={#AppName} Setup
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
SetupIconFile=..\assets\smartscreen.ico
UninstallDisplayIcon={app}\{#AppExe}
WizardStyle=modern
LicenseFile=LICENSE.txt
Compression=lzma2/ultra64
SolidCompression=yes
OutputDir=..\dist
OutputBaseFilename=Smart-Screen-Setup-v{#AppVersion}-build{#AppBuild}
; The app is stopped by hand in PrepareToInstall; Restart Manager only closes what is still locked.
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "autostart"; Description: "Start Smart-Screen when I sign in to Windows"; GroupDescription: "Startup:"
Name: "usbmonitor"; Description: "Turn off the old UsbMonitor autostart (both apps cannot use the screen at once)"; GroupDescription: "Startup:"
Name: "pawnio"; Description: "Install the PawnIO driver (needed for CPU temperatures)"; GroupDescription: "Drivers:"; Check: not PawnIOPresent
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: unchecked

[Files]
Source: "..\dist\Smart-Screen\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\external\PawnIO\*"; DestDir: "{app}\PawnIO"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "setup-helper.ps1"; DestDir: "{app}"; Flags: ignoreversion
; Same helper, extracted early (before the files are copied) to stop the running app.
Source: "setup-helper.ps1"; DestDir: "{tmp}"; Flags: dontcopy

[Icons]
Name: "{group}\Smart-Screen"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"
Name: "{group}\Smart-Screen Settings"; Filename: "{app}\{#AppExe}"; Parameters: "--settings"; WorkingDir: "{app}"
Name: "{group}\Stop Smart-Screen"; Filename: "{app}\{#AppExe}"; Parameters: "--stop"; WorkingDir: "{app}"
Name: "{group}\Uninstall Smart-Screen"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Smart-Screen"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
; Start through the scheduled task: runs elevated without a UAC prompt. Also runs in silent mode (manual silent upgrade).
; Automatic updates (/UPDATE=1, started by the app's updater) restart the app in DeinitializeSetup instead.
Filename: "{sys}\schtasks.exe"; Parameters: "/Run /TN ""Smart-Screen"""; Description: "Start Smart-Screen now"; Flags: postinstall runhidden nowait; Check: not IsUpdate

[UninstallDelete]
Type: files; Name: "{app}\setup.log"
Type: dirifempty; Name: "{app}"

[Code]
const
  SettingsKey = 'Smart-Screen';

function PowerShellExe: String;
begin
  Result := ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe');
end;

function PawnIOPresent: Boolean;
begin
  Result := RegKeyExists(HKEY_LOCAL_MACHINE, 'SYSTEM\CurrentControlSet\Services\PawnIO');
end;

function SettingsDir: String;
begin
  Result := ExpandConstant('{localappdata}\' + SettingsKey);
end;

// Runs setup-helper.ps1 hidden and waits; returns its exit code (-1 when PowerShell could not be started).
function RunHelper(const Script, Params: String): Integer;
var
  Code: Integer;
begin
  if Exec(PowerShellExe, '-NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -File "' + Script + '" ' + Params,
          '', SW_HIDE, ewWaitUntilTerminated, Code) then
    Result := Code
  else
    Result := -1;
end;

// Started by the app's updater: Smart-Screen-Setup-....exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LOG="..." /UPDATE=1
function IsUpdate: Boolean;
begin
  Result := ExpandConstant('{param:UPDATE|0}') = '1';
end;

// Before any file is copied: stop a running Smart-Screen (this exe version or the old Python one - same port) and close UsbMonitor.exe.
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Script: String;
begin
  Result := '';
  ExtractTemporaryFile('setup-helper.ps1');
  Script := ExpandConstant('{tmp}\setup-helper.ps1');
  RunHelper(Script, '-Mode Stop -InstallDir "' + ExpandConstant('{app}') + '" -KillUsbMonitor');
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Params: String;
  Code: Integer;
begin
  if CurStep = ssPostInstall then
  begin
    Params := '-Mode Install -InstallDir "' + ExpandConstant('{app}') + '" -ExePath "' + ExpandConstant('{app}\{#AppExe}') +
              '" -PawnIOSetup "' + ExpandConstant('{app}\PawnIO\PawnIO_setup.exe') + '"';
    if WizardIsTaskSelected('autostart') then Params := Params + ' -StartWithWindows';
    if WizardIsTaskSelected('usbmonitor') then Params := Params + ' -DisableUsbMonitor';
    if WizardIsTaskSelected('pawnio') then Params := Params + ' -InstallPawnIO';
    WizardForm.StatusLabel.Caption := 'Configuring Smart-Screen...';
    Code := RunHelper(ExpandConstant('{app}\setup-helper.ps1'), Params);
    if Code <> 0 then
      SuppressibleMsgBox('Smart-Screen was installed, but the final setup step failed (code ' + IntToStr(Code) + '), so autostart may be missing.' + #13#10 +
        'Details: ' + SettingsDir + '\setup.log' + #13#10 + 'You can still start it from the Start menu.', mbError, MB_OK, IDOK);
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
    // stop the app and delete the scheduled task before the files go away
    RunHelper(ExpandConstant('{app}\setup-helper.ps1'), '-Mode Uninstall -InstallDir "' + ExpandConstant('{app}') + '"')
  else if CurUninstallStep = usPostUninstall then
  begin
    // default = keep (also in silent mode)
    if DirExists(SettingsDir) and
       (SuppressibleMsgBox('Also delete your Smart-Screen settings and log?' + #13#10 + SettingsDir + #13#10#13#10 +
          'Choose No to keep them for a later reinstall. (The PawnIO driver is shared with other tools and is left installed.)',
          mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES) then
      DelTree(SettingsDir, True, True, True);
  end;
end;

// Automatic update: start the app again when Setup ends - after a good upgrade AND after a failed one (then the
// old version comes back). setup-helper -Mode Start waits until the old task instance has ended (the updater runs
// this setup inside the task's job object), runs the task and falls back to starting the exe directly.
procedure DeinitializeSetup;
var
  Script, Dir: String;
begin
  if not IsUpdate then Exit;
  try
    Script := ExpandConstant('{tmp}\setup-helper.ps1');
    if not FileExists(Script) then ExtractTemporaryFile('setup-helper.ps1');
    try
      Dir := ExpandConstant('{app}');
    except
      Dir := ExpandConstant('{autopf}\{#AppName}');
    end;
    RunHelper(Script, '-Mode Start -InstallDir "' + Dir + '"');
  except
    Log('Could not restart Smart-Screen after the update: ' + GetExceptionMessage);
  end;
end;
