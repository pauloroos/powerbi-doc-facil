@echo off
cd /d %~dp0

if not exist "frontend\dist\index.html" (
    echo Frontend nao encontrado. Execute: cd frontend ^&^& npm run build
    pause
    exit /b 1
)

python -m PyInstaller --noconfirm PowerBI-Doc-Builder-Pro.spec

echo.
echo Executavel: dist\PowerBI-Doc-Builder-Pro.exe
echo Config e providers.json serao criados na pasta onde o exe for executado.
pause
