; Instalador do Trilha (Inno Setup 6)
; Compilado automaticamente pelo GitHub Actions:  ISCC /DMyAppVersion=X.Y.Z installer\Trilha.iss
; Espera o app já empacotado em dist\Trilha\ (PyInstaller + deno.exe).

#ifndef MyAppVersion
  #define MyAppVersion "0.0.0"
#endif
#define MyAppName "Trilha"
#define MyAppExe "Trilha.exe"
#define MyRepo "https://github.com/figueiredocn/trilha"

[Setup]
; AppId fixo: é ele que faz a nova versão substituir a anterior (não mude nunca)
AppId={{8F3C2A71-5B9E-4D6A-9C2E-7A1B3D5E9F20}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher=Felipe (figueiredocn)
AppPublisherURL={#MyRepo}
AppSupportURL={#MyRepo}/issues
AppUpdatesURL={#MyRepo}/releases
AppComments=Player leve de música do YouTube para ouvir enquanto joga
VersionInfoVersion={#MyAppVersion}
VersionInfoDescription=Instalador do Trilha

; Pasta de instalação (o usuário pode escolher outra)
DefaultDirName={autopf}\{#MyAppName}
DisableDirPage=no
UsePreviousAppDir=yes
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
AllowNoIcons=yes

; Sem precisar de administrador (instala em AppData\Local\Programs); o usuário pode
; escolher instalar para todos, aí o Windows pede permissão.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog

ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0

; Fecha o Trilha se estiver aberto durante instalação/atualização
AppMutex=TrilhaAppMutex
CloseApplications=yes
RestartApplications=no

OutputDir=..\dist
OutputBaseFilename=Trilha-{#MyAppVersion}-Setup
SetupIconFile=..\assets\trilha.ico
UninstallDisplayIcon={app}\{#MyAppExe}
UninstallDisplayName={#MyAppName}
WizardStyle=modern
WizardImageFile=..\assets\installer\wizard.bmp,..\assets\installer\wizard-2x.bmp
WizardSmallImageFile=..\assets\installer\wizard-small.bmp,..\assets\installer\wizard-small-2x.bmp
Compression=lzma2/max
SolidCompression=yes

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "startup"; Description: "Iniciar o Trilha junto com o Windows (fica na bandeja)"; GroupDescription: "Opções:"; Flags: unchecked

[Files]
; Programa + dependências (Python, Qt, FFmpeg, yt-dlp e o runtime Deno já vão juntos)
Source: "..\dist\Trilha\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\assets\trilha.ico"; DestDir: "{app}"; Flags: ignoreversion

[InstallDelete]
; limpa arquivos de versões antigas antes de copiar a nova
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; IconFilename: "{app}\trilha.ico"
Name: "{group}\Desinstalar o {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; IconFilename: "{app}\trilha.ico"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "{#MyAppName}"; ValueData: """{app}\{#MyAppExe}"" --minimized"; Flags: uninsdeletevalue; Tasks: startup

[Run]
; instalação normal: caixinha "Abrir o Trilha" no final
Filename: "{app}\{#MyAppExe}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent
; atualização automática (modo silencioso): reabre o app sozinho
Filename: "{app}\{#MyAppExe}"; Flags: nowait skipifnotsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
  begin
    if SuppressibleMsgBox('Deseja apagar também suas playlists, histórico e configurações do Trilha?' + #13#10 +
       '(Escolha "Não" se pretende instalar de novo depois.)',
       mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES then
      DelTree(ExpandConstant('{userappdata}\Trilha'), True, True, True);
  end;
end;
