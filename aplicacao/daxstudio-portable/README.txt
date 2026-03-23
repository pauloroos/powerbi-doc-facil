Coloque aqui os arquivos da versão portátil do DAX Studio.

Estrutura esperada (exemplo):

- dscmd.exe
- bin\Microsoft.AnalysisServices.dll
- demais binários/dlls necessários

Na hora do build com PyInstaller:
- A pasta `daxstudio-portable` será copiada para dentro do executável.
- Em tempo de execução, o app usará automaticamente este `dscmd.exe` e a DLL em `bin`,
  sem necessidade de configuração manual dos caminhos.
