# Arquivos para o repo `pauloroos/powerbi-doc-facil-releases`

## Publicar release 1.1.0

1. Faça upload do instalador gerado em:
   `aplicacao/frontend/dist-electron/Power-BI-Doc-Facil-Setup-1.1.0.exe`
2. Crie a release no GitHub (ex.: tag **`PBI-DOC-FACIL`**) e anexe o `.exe` com nome **`Power-BI-Doc-Facil-Setup-1.1.0.exe`**. A URL de download no manifest deve coincidir com a do asset (ex.: `.../releases/download/PBI-DOC-FACIL/Power-BI-Doc-Facil-Setup-1.1.0.exe`).
3. Copie o conteúde de [`manifest-v1.1.0.json`](manifest-v1.1.0.json) para **`manifest.json`** na branch **`main`** do repo releases.
4. Edite `contributors` com os nomes reais (veja abaixo).
5. Ajuste `updated_at` para a data do deploy (ISO 8601, UTC).

## Manifest e idiomas

O manifest **não** traduz textos automaticamente. O app usa:

| Campo | Comportamento |
|-------|----------------|
| `contributors[].name` | Exibido igual em pt-BR, en e es |
| `contributors[].tier` | Rótulo da seção traduzido na UI (`maintainer`, `supporter`, `coffee`) |
| `app.release_notes` | Uma única string (não usada na UI hoje; reservado para futuro) |

Para nomes em outro idioma, use o nome que deve aparecer para todos ou evolua o schema depois (ex.: `name_pt`, `name_en`).

## Exemplo de contribuidores

```json
"contributors": [
  { "name": "Maria Silva", "tier": "maintainer", "since": "2026-01" },
  { "name": "João Santos", "tier": "supporter" }
]
```

Tiers válidos: `maintainer`, `supporter`, `coffee`.
