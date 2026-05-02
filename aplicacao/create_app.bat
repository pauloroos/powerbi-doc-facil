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
echo Preparando frontend desktop...
cd frontend
call npm install
if errorlevel 1 (
    echo Falha no npm install do frontend.
    cd ..
    if "%NO_PAUSE%"=="0" pause
    exit /b 1
)
call npm run assets:sync
if errorlevel 1 (
    echo Falha ao sincronizar assets do frontend.
    cd ..
    if "%NO_PAUSE%"=="0" pause
    exit /b 1
)
call npm run build
if errorlevel 1 (
    echo Falha no build do frontend.
    cd ..
    if "%NO_PAUSE%"=="0" pause
    exit /b 1
)
cd ..

echo Instalando dependencias Python da API...
py -3.11 -m pip install -r requirements.txt
if errorlevel 1 (
    echo Falha ao instalar dependencias Python da API.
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

echo Gerando instalador NSIS e portable com electron-builder...
cd frontend
call npm run electron:pack
if errorlevel 1 (
    echo Falha ao gerar instalador/portable com electron-builder.
    cd ..
    if "%NO_PAUSE%"=="0" pause
    exit /b 1
)
cd ..

echo.
echo API local: dist\Power-BI-Doc-Facil-API.exe
echo Artefatos: frontend\dist-electron\
dir /b "frontend\dist-electron\Power-BI-Doc-Facil-*.exe" 2>nul
echo Graphviz portatil sera incluido quando existir em graphviz-portable.
echo Fluxo padrao de extracao: pbixray ^(leitura direta do .pbix^).
if "%NO_PAUSE%"=="0" pause
