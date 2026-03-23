Instalador Windows - Power BI Doc Facil
============================================

1. Gerar o executavel
   Na pasta aplicacao do projeto:
   - Icone (instalador + .exe + janela): somente `aplicacao\assets\icon.png`
     (veja `aplicacao\assets\README-ICONE.txt`). O sync gera `assets\icon.ico`
     e copia para `frontend\build\icon.ico` no `npm run electron:pack`.
   - Imagens do modal "Como encontrar o Power BI Desktop": `pbi-ajuda-01.png` … `04`
     em `aplicacao\frontend\public\`. O sync cria placeholders cinzentos se faltarem;
     substitua pelas capturas reais antes do release.
   - (opcional, recomendado para instalador “tudo incluso”)
     - colocar a versao portatil do DAX Studio em `aplicacao\daxstudio-portable\`
       (com `dscmd.exe` na raiz e `bin\Microsoft.AnalysisServices.dll`);
     - colocar uma instalacao portatil do Graphviz em `aplicacao\graphviz-portable\`
       (com `bin\dot.exe`).
   - create_app.bat   (build do frontend + API em dist\Power-BI-Doc-Facil-API.exe)

2. Compilar o instalador (Inno Setup)
   - Instale Inno Setup: https://jrsoftware.org/isinfo.php
   - Abra installer.iss nesta pasta ou execute: iscc installer.iss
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
