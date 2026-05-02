; Inno Setup - Power BI Doc Facil
; Requer:
; - app Electron em ..\frontend\dist-electron\win-unpacked\
; - API local em ..\dist\Power-BI-Doc-Facil-API.exe
; Apos create_app.bat ou build_full.bat (win-unpacked + API em dist\), compilar com ISCC
;   iscc /DMyAppVersion=<versao> installer.iss
; (MyAppVersion deve coincidir com frontend\package.json.)

#define MyAppName "Power BI Doc Facil"
#ifndef MyAppVersion
#error MyAppVersion deve ser definido pelo build a partir de frontend\package.json.
#endif
#define MyAppExe "Power BI Doc Facil.exe"
#define MyAppPublisher "Power BI Doc Facil"
#define SourceAppDir "..\frontend\dist-electron\win-unpacked"
#define SourceApiExe "..\dist\Power-BI-Doc-Facil-API.exe"
#define SourceTerms "..\assets\terms-of-use.txt"
#define SourceIcon "..\favicon.ico"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
LicenseFile={#SourceTerms}
OutputDir=..\output
OutputBaseFilename=Power-BI-Doc-Facil-Setup-{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
; Garantir passo "Pasta de destino" (evitar saltar em atualizações / assistente moderno).
DisableDirPage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SetupIconFile={#SourceIcon}
UninstallDisplayIcon={app}\favicon.ico

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na area de trabalho"; GroupDescription: "Atalhos:"
; Opcional e desmarcado por padraio: evita o instalador chamar CreateProcess no .exe ao final (WDAC / Smart App Control podem bloquear e mostrar erro 4551).
Name: "launchapp"; Description: "Abrir o aplicativo ao concluir a instalacao"; GroupDescription: "Ao finalizar:"; Flags: unchecked

[Files]
Source: "{#SourceAppDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#SourceApiExe}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\daxstudio-portable\*"; DestDir: "{app}\daxstudio-portable"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\graphviz-portable\*"; DestDir: "{app}\graphviz-portable"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#SourceTerms}"; DestDir: "{app}"; DestName: "Termos de Uso.txt"; Flags: ignoreversion
Source: "{#SourceIcon}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; IconFilename: "{app}\favicon.ico"
Name: "{group}\Termos de uso"; Filename: "{app}\Termos de Uso.txt"
Name: "{group}\Verificar dependencias (site)"; Filename: "https://powerbi.microsoft.com/pt-br/desktop/"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; IconFilename: "{app}\favicon.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExe}"; Description: "Abrir {#MyAppName}"; Flags: nowait postinstall skipifsilent shellexec; Tasks: launchapp

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    Log('Instalacao concluida. O app prioriza DAX Studio e Graphviz portateis embutidos, quando presentes. O usuario pode verificar dependencias na aba Dependencias do aplicativo.');
end;
