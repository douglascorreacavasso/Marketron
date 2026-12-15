#ifndef PackageVersion
#define PackageVersion "1.2.1"
#endif
#ifndef OutputName
#define OutputName "Instalar_Windows"
#endif
[Setup]
AppId=DouglasCorrea.Marketron.1
AppName=Marketron
AppVersion={#PackageVersion}
AppPublisher=Douglas Correa Cavasso
DefaultDirName={localappdata}\Programs\Marketron
DefaultGroupName=Marketron
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UsePreviousAppDir=yes
CloseApplications=yes
RestartApplications=no
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
SetupIconFile=..\programa\identidade_visual\marketron.ico
UninstallDisplayIcon={app}\Marketron.exe
OutputDir=..\dist\installer
OutputBaseFilename={#OutputName}
[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"
[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked
[Files]
Source: "..\dist\Marketron.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "marketron-install.flag"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{group}\Marketron"; Filename: "{app}\Marketron.exe"; AppUserModelID: "DouglasCorrea.Marketron.1"
Name: "{userdesktop}\Marketron"; Filename: "{app}\Marketron.exe"; AppUserModelID: "DouglasCorrea.Marketron.1"; Tasks: desktopicon
[Run]
Filename: "{app}\Marketron.exe"; Description: "{cm:LaunchProgram,Marketron}"; Flags: nowait postinstall skipifsilent
[Code]
function InitializeSetup(): Boolean;
var Current: String; Existing, Candidate: Int64;
begin
  Result := True;
  if RegQueryStringValue(HKCU64, 'Software\Microsoft\Windows\CurrentVersion\Uninstall\DouglasCorrea.Marketron.1_is1', 'DisplayVersion', Current) then begin
    if (not StrToVersion(Current, Existing)) or (not StrToVersion('{#PackageVersion}', Candidate)) or (ComparePackedVersion(Existing, Candidate) > 0) then begin
      Log('Marketron: downgrade or unknown installed version blocked.');
      if not WizardSilent then MsgBox('Versao superior ou desconhecida. Instalacao bloqueada.', mbInformation, MB_OK);
      Result := False;
    end;
  end;
end;
