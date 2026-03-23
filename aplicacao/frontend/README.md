# Frontend do aplicativo desktop – PowerBI Doc Fácil

Interface React (Vite) do **aplicativo desktop** que roda localmente. Conecta-se à API local do app em `127.0.0.1` com **porta dinâmica por sessão** e, opcionalmente, ao backend para organizações e portal. É **separado** do frontend web em `stack-web/frontend-web/`.

## Desenvolvimento

```bash
npm install
npm run dev
```

No dev, as requisições para `/api` usam o proxy do Vite apontando para a API local da sessão atual. Para testar a janela desktop com a configuração isolada, prefira `..\run_app.ps1`.

## Modo vitrine / screenshot

Para abrir a Home com dados mockados no frontend:

- `http://localhost:5173/showcase/home`
- `http://localhost:5173/?mock=site`

Para abrir essa mesma tela diretamente no Electron, a partir da raiz do projeto, use:

```powershell
.\rodar-showcase.ps1
```

## Build

```bash
npm run build
```

A saída fica em `dist/`. O aplicativo desktop serve esse `dist` quando você roda `main.py` ou o executável gerado por `create_app.bat`.
