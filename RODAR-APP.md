# Rodar o aplicativo

Copie e cole **todo o bloco** no terminal, a partir da pasta do projeto.

---

## PowerShell

```powershell
cd e:\DEV\powerbi-doc-facil
.\rodar-local.ps1
```

---

## CMD (Prompt de comando)

```cmd
cd /d e:\DEV\powerbi-doc-facil
rodar-local.bat
```

Os atalhos `rodar-local.ps1` e `rodar-local.bat` ativam a venv, garantem o `npm install` do frontend quando necessário e chamam o `run_app.ps1`, que sobe a API local isolada por sessão.

*Se preferir não usar PowerShell, abra duas janelas CMD: na primeira `cd aplicacao && python run_api.py`; na segunda `cd aplicacao\frontend && npm run dev` e, em outra, `cd aplicacao\frontend && npm run electron:dev`.*

---

**Requisitos:** Node.js, npm e Python (venv) instalados. Não é necessário Rust; o app desktop usa Electron.

---

## Opção 1 — App desktop Electron (recomendado)

Janela frameless com barra de título customizada (estilo Linear/Notion), usando Electron.

- **Uma janela:** na pasta do projeto, execute `.\run_app.ps1` (após o bloco de comandos acima na primeira vez).
- **Duas/Três janelas (modo manual):**
  - Terminal 1 → `cd aplicacao; python run_api.py`
  - Terminal 2 → `cd aplicacao\frontend; npm run dev`
  - Terminal 3 → `cd aplicacao\frontend; npm run electron:dev`

> Build/instalador com Electron (electron-builder) pode ser adicionado depois; hoje o foco é o modo desenvolvimento.

---

## Opção 2 — Só a API (navegador)

Sem Electron: sobe só o servidor. Abra **http://127.0.0.1:8765** no navegador por padrão, ou defina `PBDOC_API_PORT` para usar outra porta.

```powershell
cd e:\DEV\powerbi-doc-facil
.\.venv\Scripts\Activate.ps1
pip install -r aplicacao/requirements.txt
cd aplicacao\frontend; npm install; npm run build; cd ..\..
cd aplicacao; python run_api.py
```

Depois acesse **http://127.0.0.1:8765** (ou a porta definida em `PBDOC_API_PORT`).  
**Alternativa:** `python aplicacao/main.py` — sobe a API e já abre o navegador.

---

## Resumo

| Modo             | Comando / Passos                             |
|-----------------|----------------------------------------------|
| Electron (dev)  | Bloco PowerShell/CMD acima; ou `.\run_app.ps1` |
| Electron (showcase) | `.\rodar-showcase.ps1` para abrir a Home com dados mockados no Electron |
| Só API          | `python aplicacao/run_api.py` e abrir `http://127.0.0.1:<porta>` |

**Requisitos:** Node.js, npm, Python (venv).

---

## Home, dashboard e doação

- A tela **Home** (rota `/`) mostra:
  - Apresentação da ferramenta e botão principal **“Gerar nova documentação”** (leva para `/generate`).
  - Cards com métricas básicas (mockadas por enquanto): total de projetos, com/sem IA, projetos por provedor e por dia.
  - Links rápidos para Configurações, Provedores de IA e Organização.
- A tela **Gerar documentação** agora fica em `/generate` e continua com o fluxo de seleção de pasta, uso de IA e acompanhamento de status.

### Modo vitrine para screenshot

Para abrir o app no **Electron**, já com a Home preenchida com dados mockados para capturar screenshots:

```powershell
cd e:\DEV\powerbi-doc-facil
.\rodar-showcase.ps1
```

Ou no CMD:

```cmd
cd /d e:\DEV\powerbi-doc-facil
rodar-showcase.bat
```

Esse atalho sobe a API local isolada por sessão, inicia o frontend Vite e abre o Electron direto na Home com `mock=site`.

Também existe a rota de vitrine no frontend:

- `http://localhost:5173/showcase/home`
- `http://localhost:5173/?mock=site`

### Configurar link de doação

Na pasta `aplicacao/frontend`, defina no `.env` (ou nas variáveis do build Vite) a URL de doação:

```bash
VITE_DONATION_URL=https://seu-link-de-doacao-aqui
```

Essa URL será usada pelo card de doação na Home; se não for definida, o botão aparece desabilitado com a mensagem para configurar o link.
