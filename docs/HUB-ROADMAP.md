# Hub Enterprise (PBI Hub) — roadmap

O app desktop já possui **fundação** para conectar ao serviço web enterprise (login, fila de sincronização local, cliente HTTP). O backend completo (`stack-web`) e deploy na VPS (Coolify) são **fase posterior**.

## Já previsto no desktop

| Peça | Local |
|------|--------|
| Login com URL configurável | `aplicacao/frontend/src/pages/Login.tsx` |
| Token local | `%LOCALAPPDATA%\PowerBI-Doc-Facil\web_auth.json` + `/api/hub/config` |
| Cliente Hub (stub) | `aplicacao/frontend/src/lib/hub/` |
| Fila offline | `/api/hub/sync/queue`, `hub_sync_queue.json` |
| Tela organização | `Organization.tsx` (status de conta) |

## Próximas fases (servidor)

1. **Auth** — `POST /api/v1/auth/login`, refresh, organizações.
2. **Artifacts** — `POST /api/v1/sync/artifacts` (upload `.docx` + metadados da extração).
3. **Worker** — processar fila do desktop quando online.
4. **Portal web** — `stack-web/frontend-web` + deploy (Vercel ou estático).
5. **Coolify** — API + Postgres + Redis na VPS.

## Fluxo alvo

```text
Desktop gera .docx → enfileira job local → usuário logado no Hub →
POST artifact → servidor armazena → portal exibe para o time
```

Manifest público (updates/créditos) **não** passa pelo Hub; continua no repo `powerbi-doc-facil-releases`.
