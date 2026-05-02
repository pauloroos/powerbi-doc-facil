Instalador Windows - Power BI Doc Facil
============================================

1. Build principal (instalador NSIS + portable — electron-builder)
   Na pasta aplicacao do projeto, execute `create_app.bat` ou `build_full.bat`.
   Saida tipica:
   - `frontend\dist-electron\Power-BI-Doc-Facil-Setup-<versao>.exe` (instalador)
   - `frontend\dist-electron\Power-BI-Doc-Facil-Portable-<versao>.exe` (portable)
   - `dist\Power-BI-Doc-Facil-API.exe` (API empacotada, incluida no app)
   Pre-requisitos e assets:
   - Icone (instalador + .exe + janela): somente `aplicacao\assets\icon.png`
     (veja `aplicacao\assets\README-ICONE.txt`). O sync gera `icon.ico` no build.
   - Imagens do modal "Como encontrar o Power BI Desktop": `pbi-ajuda-01.png` … `04`
     em `aplicacao\frontend\public\`. O sync cria placeholders cinzentos se faltarem;
     substitua pelas capturas reais antes do release.
   - (opcional, recomendado para pacote “tudo incluso”)
     - colocar a versao portatil do DAX Studio em `aplicacao\daxstudio-portable\`
       (com `dscmd.exe` na raiz e `bin\Microsoft.AnalysisServices.dll`);
     - colocar uma instalacao portatil do Graphviz em `aplicacao\graphviz-portable\`
       (com `bin\dot.exe`).

2. (Opcional) Instalador alternativo — Inno Setup
   - Exige o passo 1 concluido (`win-unpacked` em `frontend\dist-electron\` e API em `dist\`).
   - Instale Inno Setup: https://jrsoftware.org/isinfo.php
   - Nesta pasta, compile passando a versao (igual a `frontend\package.json`), por exemplo:
     iscc /DMyAppVersion=1.0.0 installer.iss
   - O instalador sera gerado em ..\output\
   - Ao finalizar, a opcao "Abrir o aplicativo" vem DESMARCADA por padraio, para o
     assistente nao executar o .exe automaticamente (politicas WDAC / Controle de
     Aplicativo podem bloquear e mostrar erro CreateProcess 4551). O usuario abre
     pelo atalho do Menu Iniciar ou Area de trabalho quando quiser.
   - Termos de uso: `aplicacao\assets\terms-of-use.txt`

3. Dados do usuario (configuracao e historico)
   - Com a API empacotada (PyInstaller), config.json, providers.json, web_auth.json
     e doc_facil.db ficam em:
     %LOCALAPPDATA%\PowerBI-Doc-Facil\

4. Dependencias
   - Power BI Desktop: ainda precisa estar instalado no Windows do usuario.
   - DAX Studio e Graphviz: pastas portateis em `aplicacao\` quando incluidas no build.
