# PowerBI Doc Fácil

Sistema de geração de documentação técnica para arquivos `.pbix` do Power BI, com aplicativo desktop moderno e (opcional) recursos de gestão de documentação na nuvem.

**Este projeto é um novo sistema.** A base de extração e documentação foi inspirada no projeto público [PowerBI-Doc-Builder](https://github.com/pauloroos/PowerBI-Doc-Builder). O repositório original permanece intacto e independente.

## Funcionalidades

- Geração de documentação Word a partir de arquivos `.pbix` (local e offline)
- Múltiplos provedores de IA (Google, OpenAI, Claude, OpenRouter, LLM local) com prompts personalizados
- Modo "apenas metadados" (extração sem IA)
- Configuração de caminhos (DAX Studio, Analysis Services DLL, Power BI Desktop)
- Verificação de dependências e links para instalação
- Recursos pagos (organização, versões, aprovações, portal) via backend web

## Requisitos

- Python 3.10+
- Power BI Desktop
- DAX Studio (dscmd.exe)
- Graphviz (no PATH)
- Node.js 18+ (para build do frontend)

## Instalação

1. Clone este repositório (privado) em uma pasta separada. **Não use por cima do PowerBI-Doc-Builder público.**

2. Crie um ambiente virtual e instale as dependências:

```bash
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
```

3. Build do frontend:

```bash
cd frontend
npm install
npm run build
cd ..
```

4. Execute o aplicativo:

```bash
python main.py
```

## Instalador Windows

1. Gere o executável: `create_app.bat` (requer `frontend` buildado).
2. Opcional: use **Inno Setup** para criar um instalador (pasta `installer/`). Veja `installer/README.txt`.
3. Na primeira execução, use a aba **Dependências** no app para verificar Power BI Desktop, DAX Studio e Graphviz; links oficiais são exibidos.

## Estrutura do projeto

```
PowerBI-Doc-Builder-Pro/
├── main.py              # Entrypoint (API + PyWebView)
├── api/
│   └── server.py        # API local FastAPI
├── core/                # Lógica de extração e documentação (adaptada do projeto público)
│   ├── helpers.py
│   ├── pbi_extractor.py
│   ├── diagram_generator.py
│   ├── ai_description.py
│   ├── ai_providers.py  # Múltiplos provedores de IA
│   └── config_providers.py
├── frontend/            # React (Vite) - UI do aplicativo
├── assets/              # Ícones e imagens
├── installer/           # Script Inno Setup para instalador Windows
└── backend_web/        # API web para recursos pagos (organizações, versões, Stripe, aprovações, portal)
```

## Backend web (recursos pagos)

A pasta `backend_web/` contém a API FastAPI para organizações, projetos, documentos, versões, campos customizáveis, fluxos de aprovação, dashboard, portal de conhecimento e webhook Stripe. Veja `backend_web/README.md` para como executar e configurar.

## Configuração

Na primeira execução, configure os caminhos em **Configurações**:

- **DAX Studio CLI** (`dscmd.exe`)
- **Analysis Services DLL** (`Microsoft.AnalysisServices.dll`)
- **Power BI Desktop** (`PBIDesktop.exe`)
- **API Key** (Gemini ou outro provedor)

As configurações são salvas em `config.json` na pasta do aplicativo.

## Licença e referência

Este projeto mantém referência ao [PowerBI-Doc-Builder](https://github.com/pauloroos/PowerBI-Doc-Builder) (MIT License © Paulo Roos) como inspiração para a extração e documentação do modelo semântico.
