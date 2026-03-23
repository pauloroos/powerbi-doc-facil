Coloque aqui uma instalação portátil do Graphviz adequada ao Windows (64 bits).

Estrutura esperada (exemplo):

- bin\
  - dot.exe
  - demais executáveis do Graphviz
- share\
  - ...

Quando esta pasta existir no momento do build:
- O PyInstaller incluirá `graphviz-portable` junto com o aplicativo.
- Em tempo de execução, o app adicionará `graphviz-portable\\bin` ao PATH,
  permitindo que a biblioteca python-graphviz encontre `dot.exe` sem exigir
  instalação separada do Graphviz no sistema.
