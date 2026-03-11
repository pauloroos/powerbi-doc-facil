; Inno Setup - PowerBI Doc Builder Pro
; Requer: saida do PyInstaller em ..\dist\PowerBI-Doc-Builder-Pro.exe
; Compilar: iscc installer.iss (ou abrir no Compilador do Inno Setup)

#define MyAppName "PowerBI Doc Builder Pro"
#define MyAppVersion "2.0.0"
#define MyAppExe "PowerBI-Doc-Builder-Pro.exe"
#define MyAppPublisher "PowerBI Doc Builder"
#define SourceExe "..\dist\" + MyAppExe

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
OutputDir=..\output
OutputBaseFilename=PowerBI-Doc-Builder-Pro-Setup-{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na area de trabalho"; GroupDescription: "Atalhos:"

[Files]
Source: "{#SourceExe}"; DestDir: "{app}"; Flags: ignoreversion
; Nota: config.json e providers.json sao criados pelo app na primeira execucao

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"
Name: "{group}\Verificar dependencias (site)"; Filename: "https://powerbi.microsoft.com/pt-br/desktop/"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExe}"; Description: "Abrir {#MyAppName}"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    Log('Instalacao concluida. O usuario pode verificar dependencias (Power BI Desktop, DAX Studio, Graphviz) na aba Dependencias do aplicativo.');
end;
