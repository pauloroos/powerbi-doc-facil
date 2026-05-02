@echo off
setlocal EnableExtensions
cd /d %~dp0

rem Compilacao completa: Electron + API (PyInstaller) + instalador NSIS + portable.
rem Requisitos: Node/npm, Python 3.11 + PyInstaller.

echo === Power BI Doc Facil - build completo ===
echo.

for /f "usebackq delims=" %%V in (`node -p "require('./frontend/package.json').version"`) do set "APP_VERSION=%%V"
if not defined APP_VERSION (
    echo ERRO: nao foi possivel ler a versao em frontend\package.json.
    exit /b 1
)
echo Versao do app: %APP_VERSION%
echo.

call "%~dp0create_app.bat" nopause
if errorlevel 1 (
    echo.
    echo Falha no build Electron/API/instalador.
    exit /b 1
)

echo.
echo Concluido.
echo   Setup/Portable: frontend\dist-electron\
dir /b "%~dp0frontend\dist-electron\Power-BI-Doc-Facil-*.exe" 2>nul
echo   API:            dist\Power-BI-Doc-Facil-API.exe
echo.
pause
endlocal
