@echo off
setlocal EnableExtensions
cd /d %~dp0

rem Compilacao completa: Electron + API (PyInstaller) + instalador Inno Setup.
rem Requisitos: Node/npm, Python 3.11 + PyInstaller, Inno Setup 6 (ISCC).
rem Opcional: definir INNO_SETUP_ISCC para o caminho completo de ISCC.exe

echo === Power BI Doc Facil - build completo ===
echo.

call "%~dp0create_app.bat" nopause
if errorlevel 1 (
    echo.
    echo Falha no build Electron/API.
    exit /b 1
)

set "ISCC="
if defined INNO_SETUP_ISCC if exist "%INNO_SETUP_ISCC%" set "ISCC=%INNO_SETUP_ISCC%"
if not defined ISCC if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not defined ISCC (
    where iscc >nul 2>&1
    if not errorlevel 1 set "ISCC=iscc"
)

if not defined ISCC (
    echo.
    echo ERRO: Inno Setup nao encontrado ^(ISCC.exe^).
    echo Instale: https://jrsoftware.org/isinfo.php
    echo Ou defina INNO_SETUP_ISCC com o caminho completo para ISCC.exe
    exit /b 1
)

echo.
echo Compilando instalador ^(Inno Setup^)...
if /i "%ISCC%"=="iscc" (
    iscc "%~dp0installer\installer.iss"
) else (
    "%ISCC%" "%~dp0installer\installer.iss"
)
if errorlevel 1 (
    echo.
    echo Falha ao compilar installer.iss
    exit /b 1
)

echo.
echo Concluido.
echo   Setup: output\  ^(ver OutputBaseFilename em installer\installer.iss^)
echo   App:   frontend\dist-electron\win-unpacked\
echo   API:   dist\Power-BI-Doc-Facil-API.exe
echo.
pause
endlocal
