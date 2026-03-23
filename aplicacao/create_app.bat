@echo off
cd /d %~dp0
set "NO_PAUSE=0"
if /i "%~1"=="nopause" set "NO_PAUSE=1"

echo Limpando builds anteriores...
if exist "dist" rmdir /s /q "dist"
if exist "build" rmdir /s /q "build"
if exist "frontend\build" rmdir /s /q "frontend\build"
if exist "frontend\dist-electron" rmdir /s /q "frontend\dist-electron"

echo Icone do app: obrigatorio aplicacao\assets\icon.png ^(veja assets\README-ICONE.txt^)
echo Build do frontend desktop (Electron)...
cd frontend
call npm install
if errorlevel 1 (
    echo Falha no npm install do frontend.
    cd ..
    if "%NO_PAUSE%"=="0" pause
    exit /b 1
)
call npm run electron:pack
if errorlevel 1 (
    echo Falha no build do Electron. Execute antes: cd frontend ^&^& npm install ^&^& npm run electron:pack
    cd ..
    if "%NO_PAUSE%"=="0" pause
    exit /b 1
)
cd ..

if not exist "frontend\dist-electron\win-unpacked\Power BI Doc Facil.exe" (
    echo App Electron nao encontrado apos build.
    if "%NO_PAUSE%"=="0" pause
    exit /b 1
)

echo Gerando API local empacotada...
py -3.11 -m PyInstaller --noconfirm Power-BI-Doc-Facil-API.spec
if errorlevel 1 (
    echo Falha ao gerar a API local com PyInstaller.
    if "%NO_PAUSE%"=="0" pause
    exit /b 1
)

echo.
echo App Electron: frontend\dist-electron\win-unpacked\Power BI Doc Facil.exe
echo API local: dist\Power-BI-Doc-Facil-API.exe
echo As pastas daxstudio-portable e graphviz-portable serao copiadas pelo instalador
echo para a pasta raiz do aplicativo instalado.
if "%NO_PAUSE%"=="0" pause
