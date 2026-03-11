# Backend Web - PowerBI Doc Builder Pro

API para recursos pagos: organizações, projetos, documentos, versões, campos customizados, fluxos de aprovação, portal de conhecimento e Stripe.

## Executar

```bash
cd backend_web
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Variáveis de ambiente opcionais:
- `SECRET_KEY` - chave para JWT
- `DATABASE_URL` - SQLite por padrão (ex.: `sqlite:///./app.db`)
- `UPLOAD_DIR` - pasta para arquivos enviados
- `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` - Stripe
- `CORS_ORIGINS` - origens permitidas (separadas por vírgula)

## Endpoints principais

- `POST /api/auth/register` - Cadastro
- `POST /api/auth/login` - Login (retorna JWT)
- `GET/PUT /api/organizations` - Organizações
- `GET/POST /api/organizations/{org_id}/projects` - Projetos
- `GET/POST /api/organizations/{org_id}/projects/{project_id}/documents` - Documentos
- `POST /api/organizations/.../documents/{doc_id}/versions/upload` - Upload de versão
- `GET/POST /api/organizations/.../custom-fields` - Campos customizáveis
- `GET/POST /api/organizations/.../approval-flows` - Fluxos de aprovação
- `GET /api/organizations/{org_id}/approval-requests` - Dashboard de aprovações
- `GET /api/portal/{org_slug}/docs` - Portal (listagem de documentos)
- `POST /api/webhooks/stripe` - Webhook Stripe

Auditoria: ações críticas são registradas em `audit_logs` (document.created, document_version.uploaded, approval_flow.created, etc.).
