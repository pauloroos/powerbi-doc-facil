!include LogicLib.nsh
!include FileFunc.nsh
!include nsDialogs.nsh
!insertmacro GetFileName
!insertmacro GetParent

Var InstallBaseDir
Var InstallBaseDirField
Var InstallFinalDirField

Function enforcePowerBiDocFacilInstallDir
  Push $0

  ${GetFileName} "$INSTDIR" $0
  ${If} $0 != "${APP_FILENAME}"
    StrCpy $INSTDIR "$INSTDIR\${APP_FILENAME}"
  ${EndIf}

  Pop $0
FunctionEnd

Function setInstallBaseDirFromInstDir
  Push $0

  ${GetFileName} "$INSTDIR" $0
  ${If} $0 == "${APP_FILENAME}"
    ${GetParent} "$INSTDIR" $InstallBaseDir
  ${Else}
    StrCpy $InstallBaseDir "$INSTDIR"
  ${EndIf}

  Pop $0
FunctionEnd

Function updateInstallFinalDirPreview
  Push $0
  Push $1

  ${NSD_GetText} $InstallBaseDirField $0
  StrCpy $1 "$0"
  ${GetFileName} "$1" $0
  ${If} $0 != "${APP_FILENAME}"
    StrCpy $1 "$1\${APP_FILENAME}"
  ${EndIf}

  ${NSD_SetText} $InstallFinalDirField "$1"

  Pop $1
  Pop $0
FunctionEnd

Function onInstallBaseDirChanged
  Pop $0
  Call updateInstallFinalDirPreview
FunctionEnd

Function chooseInstallBaseDir
  nsDialogs::SelectFolderDialog "Escolha a pasta base para instalar o Power BI Doc Facil" "$InstallBaseDir"
  Pop $0

  ${If} $0 != error
    StrCpy $InstallBaseDir "$0"
    ${NSD_SetText} $InstallBaseDirField "$InstallBaseDir"
    Call updateInstallFinalDirPreview
  ${EndIf}
FunctionEnd

Function installDirectoryPage
  Call setInstallBaseDirFromInstDir

  nsDialogs::Create 1018
  Pop $0
  ${If} $0 == error
    Abort
  ${EndIf}

  ${NSD_CreateLabel} 0 0 100% 24u "Escolha a pasta base onde o Power BI Doc Facil sera instalado."
  Pop $0

  ${NSD_CreateLabel} 0 40u 100% 10u "Pasta base:"
  Pop $0

  ${NSD_CreateText} 0 54u 76% 13u "$InstallBaseDir"
  Pop $InstallBaseDirField
  ${NSD_OnChange} $InstallBaseDirField onInstallBaseDirChanged

  ${NSD_CreateButton} 80% 53u 20% 15u "Procurar..."
  Pop $0
  ${NSD_OnClick} $0 chooseInstallBaseDir

  ${NSD_CreateLabel} 0 88u 100% 10u "Destino final:"
  Pop $0

  ${NSD_CreateText} 0 102u 100% 13u ""
  Pop $InstallFinalDirField
  SendMessage $InstallFinalDirField ${EM_SETREADONLY} 1 0
  Call updateInstallFinalDirPreview

  nsDialogs::Show
FunctionEnd

Function installDirectoryPageLeave
  ${NSD_GetText} $InstallBaseDirField $InstallBaseDir
  StrCpy $INSTDIR "$InstallBaseDir"
  Call enforcePowerBiDocFacilInstallDir
FunctionEnd

!macro customInit
  ; Normaliza instalacoes silenciosas ou por linha de comando.
  Call enforcePowerBiDocFacilInstallDir
!macroend

!macro customPageAfterChangeDir
  ; Substitui a pagina padrao do NSIS, que bloqueia caminhos como E:\.
  ; O usuario escolhe a pasta base; o destino final recebe \Power BI Doc Facil.
  !insertmacro skipPageIfUpdated
  Page custom installDirectoryPage installDirectoryPageLeave
!macroend
