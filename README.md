# PowerBI Doc Fácil

Sistema de geração de documentação técnica para arquivos `.pbix` do Power BI, com aplicativo desktop moderno e (opcional) recursos de gestão de documentação na nuvem.

**Este projeto é um novo sistema.** A base de extração e documentação foi inspirada no projeto público [PowerBI-Doc-Builder](https://github.com/pauloroos/PowerBI-Doc-Builder). O repositório original permanece intacto e independente.

## Estrutura do repositório

| Pasta | Descrição |
|-------|-----------|
| **aplicacao/** | **Aplicativo desktop** (este produto): frontend Electron em `aplicacao/frontend/`, API FastAPI local, core de extração e documentação. Marca e ícones: **somente** `aplicacao/assets/` (veja `aplicacao/assets/README-ICONE.txt`). |
| **stack-web/** | Código do **serviço web** (frontend + backend + material de design) para extrair depois a um repositório novo. Ver `stack-web/README.md`. |

## Funcionalidades

- Geração de documentação Word a partir de arquivos `.pbix` (local e offline)
- Múltiplos provedores de IA (Google, OpenAI, Claude, OpenRouter, LLM local) com prompts personalizados
- Modo "apenas metadados" (extração sem IA)
- Configuração de caminhos (DAX Studio, Analysis Services DLL, Power BI Desktop)
- Verificação de dependências e links para instalação
- Recursos na nuvem (organização, versões, aprovações, portal) via backend em `stack-web/backend/`

## Requisitos para desenvolvimento

- **Python 3.11** (obrigatório: o pacote `pythonnet`, usado na extração do modelo semântico, tem melhor compatibilidade com 3.11 no Windows)
- Power BI Desktop
- DAX Studio instalado ou `aplicacao/daxstudio-portable/` preenchido
- Graphviz instalado ou `aplicacao/graphviz-portable/` preenchido
- Node.js 18+ (para build do frontend)

## Como rodar o aplicativo desktop (dev)

1. Clone este repositório em uma pasta separada. **Não use por cima do PowerBI-Doc-Builder público.**

2. Crie um ambiente virtual com **Python 3.11** e instale as dependências da aplicação:

   **Windows** — com launcher `py`:

   ```bash
   py -3.11 -m venv .venv
   .venv\Scripts\activate
   pip install -r aplicacao/requirements.txt
   ```

   Ou com Python 3.11 no PATH:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r aplicacao/requirements.txt
   ```

   Confirme a versão antes de criar o venv: `python --version`.

3. Build do frontend do aplicativo (dentro de `aplicacao/frontend`):

   ```bash
   cd aplicacao/frontend
   npm install
   npm run build
   cd ../..
   ```

4. Execute o aplicativo (a partir da **raiz do repositório**):

   ```bash
   python aplicacao/main.py
   ```

### Atalhos úteis para desenvolvimento

- `.\rodar-local.ps1`: inicia o app desktop Electron com API local isolada por sessão.
- `.\rodar-showcase.ps1`: inicia o Electron diretamente na Home com dados mockados, ideal para screenshots e material do site.

No modo vitrine, a Home também pode ser aberta no frontend dev por:

- `http://localhost:5173/showcase/home`
- `http://localhost:5173/?mock=site`

## Instalador Windows (usuário final)

Para o usuário final, o objetivo é que **baste instalar o app e apontar para o Power BI Desktop**, sem ter que instalar DAX Studio ou Graphviz separadamente.

1. Ícone e marca do app desktop: coloque **`aplicacao/assets/icon.png`** (veja `aplicacao/assets/README-ICONE.txt`).
2. Coloque os binários portáteis nas pastas abaixo, dentro de `aplicacao/`:
   - `aplicacao/daxstudio-portable/`  
     - Deve conter pelo menos `dscmd.exe` na raiz e `bin/Microsoft.AnalysisServices.dll` na pasta `bin` da versão portátil do DAX Studio.
   - `aplicacao/graphviz-portable/`  
     - Deve conter uma instalação portátil do Graphviz, com `bin/dot.exe`.
3. Faça o build do frontend do app em `aplicacao/frontend` (ou deixe que o script abaixo rode `npm run build`).
4. Gere o pacote de release com **`aplicacao/create_app.bat`** ou **`aplicacao/build_full.bat`** (na pasta `aplicacao/`): sincroniza ícones, build Vite, API com PyInstaller (`aplicacao/dist/Power-BI-Doc-Facil-API.exe`) e **instalador NSIS + executável portátil** via electron-builder em **`aplicacao/frontend/dist-electron/`** — por exemplo `Power-BI-Doc-Facil-Setup-{versão}.exe` e `Power-BI-Doc-Facil-Portable-{versão}.exe` (a versão vem de `aplicacao/frontend/package.json`). Opcional: um instalador alternativo com **Inno Setup** (`aplicacao/installer/installer.iss`, saída em `aplicacao/output/`) após esse build; detalhes em `aplicacao/installer/README.txt`.
5. Na primeira execução do app instalado:
   - o app priorizará o DAX Studio portátil embutido, quando a pasta existir;
   - a DLL `Microsoft.AnalysisServices.dll` será resolvida a partir de `daxstudio-portable/bin`;
   - o Graphviz portátil será usado antes de instalações no sistema;
   - o usuário normalmente só precisa configurar o caminho do **Power BI Desktop** em Configurações.

## Stack web (outro repositório no futuro)

Tudo que não é o app desktop está em **`stack-web/`** (`frontend-web`, `backend`, `interface-design`). Consulte `stack-web/README.md` e os `README.md` dentro de cada pasta.

## Configuração do aplicativo

Na primeira execução a partir do código-fonte, ainda é possível configurar todos os caminhos manualmente em **Configurações**:

- **DAX Studio CLI** (`dscmd.exe`)
- **Analysis Services DLL** (`Microsoft.AnalysisServices.dll`)
- **Power BI Desktop** (`PBIDesktop.exe`)
- **API Key** (Gemini ou outro provedor)

Já na versão empacotada para o usuário final:

- Os caminhos de **DAX Studio CLI** e **Analysis Services DLL** são resolvidos automaticamente a partir da pasta `daxstudio-portable` embutida no instalador, quando existir.
- O Graphviz portátil é detectado a partir da pasta `graphviz-portable` (quando existir).
- O usuário tipicamente precisa apenas configurar o caminho do **Power BI Desktop**.

As configurações da API empacotada ficam em `%LOCALAPPDATA%\PowerBI-Doc-Facil\`.

## Licença e referência

Este projeto mantém referência ao [PowerBI-Doc-Builder](https://github.com/pauloroos/PowerBI-Doc-Builder) (MIT License © Paulo Roos) como inspiração para a extração e documentação do modelo semântico.
