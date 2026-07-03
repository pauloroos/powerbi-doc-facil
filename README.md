# PowerBI Doc Fácil

Sistema de geração de documentação técnica para arquivos `.pbix` e projetos Power BI (`.pbip`) do Power BI, com aplicativo desktop moderno e (opcional) recursos de gestão de documentação na nuvem.

**Este projeto é um novo sistema.** A base de extração e documentação foi inspirada no projeto público [PowerBI-Doc-Builder](https://github.com/pauloroos/PowerBI-Doc-Builder). O repositório original permanece intacto e independente.

## Estrutura do repositório

| Pasta | Descrição |
|-------|-----------|
| **aplicacao/** | **Aplicativo desktop** (este produto): frontend Electron em `aplicacao/frontend/`, API FastAPI local, core de extração e documentação. Marca e ícones: **somente** `aplicacao/assets/` (veja `aplicacao/assets/README-ICONE.txt`). |
| **stack-web/** | Código do **serviço web** (frontend + backend + material de design) para extrair depois a um repositório novo. Ver `stack-web/README.md`. |

## Funcionalidades

- Geração de documentação Word a partir de arquivos `.pbix` e projetos `.pbip` (local e offline)
- Múltiplos provedores de IA (Google, OpenAI, Claude, OpenRouter, NVIDIA NIM, LLM local) com prompts personalizados
- Modo "apenas metadados" (extração sem IA)
- Extração padrão do modelo direto do `.pbix` (motor **pbixray**) ou de projetos `.pbip` (TMDL/TMSL + PBIR), sem abrir o Power BI Desktop
- Configurações de logo e pasta de exportação; verificação de **Graphviz** (`dot`) para diagramas
- Recursos na nuvem (organização, versões, aprovações, portal) via backend em `stack-web/backend/`

## Requisitos para desenvolvimento

- **Python 3.11** (recomendado no Windows; dependências da extração seguem o ambiente do `requirements.txt`)
- **Graphviz** (`dot` no PATH) ou pasta `aplicacao/graphviz-portable/` com `bin/dot.exe` (diagramas na documentação)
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

## Atualizações e créditos (repo público de releases)

O app consulta `manifest.json` no repositório **[pauloroos/powerbi-doc-facil-releases](https://github.com/pauloroos/powerbi-doc-facil-releases)** para avisos de nova versão e lista de apoiadores na tela de doação. Veja [`docs/RELEASES-MANIFEST.md`](docs/RELEASES-MANIFEST.md) e [`manifest.example.json`](manifest.example.json).

Variável opcional no build do frontend: `VITE_PUBLIC_MANIFEST_URL` (padrão: URL raw do `manifest.json` em `main`).

## Instalador Windows (usuário final)

Para o usuário final, o fluxo padrão é **instalar o app e gerar documentação a partir dos `.pbix`**, com extração **pbixray** (leitura direta do pacote). Para **diagramas** na Word, o build deve incluir o **Graphviz** portátil ou o usuário precisa de `dot` disponível (PATH ou pasta configurada).

1. Ícone e marca do app desktop: coloque **`aplicacao/assets/icon.png`** (veja `aplicacao/assets/README-ICONE.txt`).
2. **Graphviz portátil** (recomendado no instalador): em `aplicacao/graphviz-portable/`, com `bin/dot.exe` (o `electron-builder` copia essa pasta para o pacote; ver `aplicacao/frontend/package.json`).
3. Faça o build do frontend do app em `aplicacao/frontend` (ou deixe que o script abaixo rode `npm run build`).
4. Gere o pacote de release com **`aplicacao/create_app.bat`** ou **`aplicacao/build_full.bat`** (na pasta `aplicacao/`): sincroniza ícones, build Vite, API com PyInstaller (`aplicacao/dist/Power-BI-Doc-Facil-API.exe`) e **instalador NSIS + executável portátil** via electron-builder em **`aplicacao/frontend/dist-electron/`** — por exemplo `Power-BI-Doc-Facil-Setup-{versão}.exe` e `Power-BI-Doc-Facil-Portable-{versão}.exe` (a versão vem de `aplicacao/frontend/package.json`). Opcional: um instalador alternativo com **Inno Setup** (`aplicacao/installer/installer.iss`, saída em `aplicacao/output/`) após esse build; detalhes em `aplicacao/installer/README.txt`.
5. Na primeira execução do app instalado, o Graphviz portátil (quando existir no pacote) é usado antes de uma instalação do Graphviz no sistema.

## Stack web (outro repositório no futuro)

Tudo que não é o app desktop está em **`stack-web/`** (`frontend-web`, `backend`, `interface-design`). Consulte `stack-web/README.md` e os `README.md` dentro de cada pasta.

## Configuração do aplicativo

Na interface **Configurações** do app: **logo do relatório** e **pasta padrão de exportação** dos resultados. Provedores de IA e chaves ficam em **Provedores de IA**.

A extração usa o motor **pbixray** por padrão. O executável **`dot`** do Graphviz é usado para gerar diagramas (cópia portátil junto ao app, variável de ambiente/PATH ou caminho avançado no arquivo de configuração da API, conforme o ambiente).

As configurações da API empacotada ficam em `%LOCALAPPDATA%\PowerBI-Doc-Facil\`.

## Licença e referência

Este projeto mantém referência ao [PowerBI-Doc-Builder](https://github.com/pauloroos/PowerBI-Doc-Builder) (MIT License © Paulo Roos) como inspiração para a extração e documentação do modelo semântico.
