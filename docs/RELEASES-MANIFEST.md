# Manifest público (repo de releases)

O aplicativo desktop lê um arquivo `manifest.json` no repositório público **[pauloroos/powerbi-doc-facil-releases](https://github.com/pauloroos/powerbi-doc-facil-releases)** para:

- avisar sobre **nova versão** (banner de atualização);
- exibir **créditos** de apoiadores e mantenedores na tela de doação.

## URL consumida pelo app

```text
https://raw.githubusercontent.com/pauloroos/powerbi-doc-facil-releases/main/manifest.json
```

Override opcional no build: variável `VITE_PUBLIC_MANIFEST_URL`.

## Contrato JSON

Copie [`manifest.example.json`](../manifest.example.json) para a branch `main` do repo de releases como `manifest.json`.

| Campo | Obrigatório | Descrição |
|-------|-------------|-----------|
| `schema_version` | sim | Use `1` |
| `updated_at` | sim | ISO 8601 (ex.: `2026-05-18T12:00:00Z`) |
| `app.latest_version` | sim | Semver `X.Y.Z` |
| `app.download_url` | sim | URL direta do `.exe` na release |
| `app.release_page_url` | recomendado | Página da release no GitHub |
| `app.release_notes` | opcional | Texto curto |
| `contributors[]` | opcional | Lista de nomes |
| `contributors[].name` | sim | Nome exibido |
| `contributors[].tier` | sim | `maintainer`, `supporter` ou `coffee` |
| `contributors[].since` | opcional | Ex.: `2026-01` |

## Idiomas (tradução)

O manifest **não** faz tradução automática. Os nomes em `contributors[].name` aparecem **iguais** em pt-BR, en e es. Apenas os **rótulos de seção** (Mantenedores, Apoiadores, etc.) vêm do idioma da interface do app. `release_notes` é um único texto (hoje não exibido na UI; reservado para uso futuro).

Para release 1.1.0, use o modelo pronto em [`releases/manifest-v1.1.0.json`](../releases/manifest-v1.1.0.json).

## Checklist ao publicar versão

1. Gerar instalador `Power-BI-Doc-Facil-Setup-{versão}.exe`.
2. Criar **GitHub Release** no repo releases com tag `v{X.Y.Z}` e anexar o instalador.
3. Copiar a URL de download do asset para `manifest.json` → `app.download_url`.
4. Atualizar `app.latest_version`, `release_page_url`, `updated_at` e `release_notes`.
5. Commit/push em `main` do repo releases.
6. Validar: `curl -sL "https://raw.githubusercontent.com/pauloroos/powerbi-doc-facil-releases/main/manifest.json"`.

## Atualizar créditos (sem nova versão)

Edite apenas o array `contributors` em `manifest.json` e faça push em `main`. O app sincroniza no máximo a cada 12 horas (ou na próxima abertura após esse intervalo), usando cache local entre verificações.

## Fallback

Se o manifest estiver ausente ou inválido, o app tenta a API `releases/latest` do mesmo repositório (comportamento legado).
