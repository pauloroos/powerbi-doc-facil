Icone do app (desktop + instalador + API empacotada)
=====================================================

Coloque AQUI o PNG do produto com nome:

  icon.png

(resolucao recomendada: 256x256 ou maior, fundo transparente se fizer sentido)

O script aplicacao/frontend/scripts/sync_brand_assets.py (rodado pelo create_app / electron:pack)
gera a partir deste arquivo:
  - assets/icon.ico
  - copia para frontend/public (favicon) e frontend/build/icon.ico (electron-builder)

Nao use pastas fora de aplicacao/ para marca do app desktop.
