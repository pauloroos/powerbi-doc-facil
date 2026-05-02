# Build completo (Electron + API PyInstaller + NSIS/portable via electron-builder). Executar na raiz do repo ou de qualquer pasta:
#   .\aplicacao\build_full.ps1
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
cmd /c "`"$PSScriptRoot\build_full.bat`""
exit $LASTEXITCODE
