Instalador Windows - PowerBI Doc Builder Pro
============================================

1. Gerar o executavel
   Na raiz do projeto:
   - create_app.bat   (gera dist\PowerBI-Doc-Builder-Pro.exe)

2. Compilar o instalador (Inno Setup)
   - Instale Inno Setup: https://jrsoftware.org/isinfo.php
   - Abra installer.iss nesta pasta ou execute: iscc installer.iss
   - O instalador sera gerado em ..\output\

3. Dependencias (nao instaladas automaticamente)
   O aplicativo verifica na aba "Dependencias" e exibe links:
   - Power BI Desktop: https://powerbi.microsoft.com/pt-br/desktop/
   - DAX Studio: https://daxstudio.org/
   - Graphviz: https://graphviz.org/download/
