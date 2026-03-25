# Plano: persistência de snapshots para regenerar documentação Word

Documento de referência para implementação futura. Objetivo: após uma análise, persistir **todos os dados que alimentam a geração do Word** (metadados equivalentes aos CSVs, imagens como o diagrama, textos finais quando houver IA) e permitir **regenerar o mesmo documento Word** daquela execução, sem reextrair o `.pbix`.

## 1. Objetivo e escopo

### Objetivo

- Guardar um **snapshot imutável por execução** (`run`) e por **dataset** dentro do run.
- Incluir **binários** necessários (ex.: PNG/SVG do diagrama, outras figuras, cópia da logo se aplicável).
- Expor fluxo explícito: **“Regenerar Word a partir do snapshot `run_id` (e opcionalmente `dataset_id`)”**.

### Escopo incluído

- Equivalência funcional ao documento gerado na análise (textos, tabelas, imagens nas mesmas seções).
- Evolução **local primeiro** (SQLite estendido ou arquivo dedicado) com caminho claro para **PostgreSQL** (e/ou object storage) depois.

### Fora de escopo (explícito)

- Recriar o arquivo **`.pbix`** original a partir só do snapshot de documentação.
- Garantir **byte a byte** o mesmo `.docx` (biblioteca, timestamps internos do Office e ordem XML podem variar). A promessa do produto deve ser **conteúdo equivalente**.

## 2. Princípios de desenho

1. **Fonte da verdade por run**: tudo o que o pipeline de Word leu naquela vez deve estar no snapshot ou referenciado com hash estável.
2. **Transações**: gravar snapshot de um run em uma transação (tudo ou nada).
3. **Integridade**: checksum (SHA-256) por artefato binário e, se possível, por conjunto lógico de linhas exportadas.
4. **IA**: se descrições vieram de modelo externo, persistir o **texto final** usado no documento; não depender de nova chamada à IA para “mesmo documento”.
5. **Versão do gerador**: registrar versão do app / hash do módulo de geração para suporte a migrações (“snapshot v1” vs “v2”).

## 3. Inventário do que persistir

Mapear no código (ex.: `pbi_extractor`, diagramas) a lista fechada de entradas. Pelo fluxo atual, incluir pelo menos:

| Categoria | Conteúdo | Forma sugerida |
|----------|----------|----------------|
| Identificação | `run_id`, timestamps, idioma da documentação, flags (`use_ai`, `provider_config_id` se relevante só para auditoria) | Tabela `documentation_runs` |
| Dataset | Nome/normalização, ordem | Tabela `documentation_datasets` |
| Modelo tabular | Equivalente a colunas, medidas, relacionamentos, calculation groups, parameters, partições se usadas no Word, etc. | Tabelas normalizadas ou JSONB por tipo, versionado por `dataset_snapshot_id` |
| Texto rico | Descrições geradas ou editadas que entram no doc | Texto persistido por alvo (tabela/medida/…) ou blob JSON |
| Diagrama | Imagem(ns) gerada(s) | `BYTEA` ou storage externo + `uri` + `sha256` |
| Outros assets | Logo, capturas adicionais referenciadas no template | Blob ou referência + cópia no snapshot |
| Metadados de export | Caminho legado opcional (`result_path` legado), compat com histórico atual | Colunas opcionais / JSON de proveniência |

Critério: **qualquer dado lido de disco durante `create_documentation` para aquele dataset deve ter homólogo no snapshot.**

## 4. Modelo de dados (alto nível)

### 4.1 Relacional (PostgreSQL ou SQLite)

Esboço conceitual (nomes ajustáveis na implementação):

- `documentation_runs` — um registro por execução de exportação persistida.
- `documentation_dataset_snapshots` — FK `run_id`, nome do dataset, `schema_version`, `content_hash` opcional.
- Tabelas filhas ou `snapshot_entities` com `type` + JSONB para flexibilidade controlada (migração mais simples no início).
- `documentation_assets` — `snapshot_id`, `asset_type` (`diagram`, `logo`, …), `mime_type`, `sha256`, `bytes` OU `storage_uri`.

Índices: `(run_id)`, `(run_id, dataset_name)`, buscas por data/usuário se existir auth futuro.

### 4.2 Object storage (opcional, fase nuvem)

- Objetos grandes (diagramas, packs completos) em bucket; DB guarda apenas metadados e URI.
- Upload após conclusão do run; falha de upload = run marcado com erro ou retry.

## 5. Fluxos

### 5.1 Persistir após análise bem-sucedida

1. Pipeline atual completa extração + gera CSVs + gera diagramas + monta Word (ou **antes** do Word final, serializar estruturas em memória — preferível para não depender de reler CSV do disco).
2. Abrir transação.
3. Inserir `documentation_run` + `dataset_snapshot(s)` + linhas/JSONB + assets (ler arquivo de diagrama do caminho atual e gravar).
4. Commit.
5. Opcional: manter `generation_history` / `result_path` sincronizados com FK `documentation_run_id`.

### 5.2 Regenerar apenas o Word

1. Input: `run_id` (+ `dataset` se multi-dataset com docs separados).
2. Carregar snapshot do DB para estruturas em memória **idênticas às que o gerador espera** (adapter fino para não duplicar lógica de `python-docx`).
3. Executar somente o caminho de montagem do documento (sem DAX, sem Graphviz, se diagrama já está no snapshot — **usar bytes persistidos**).
4. Salvar `.docx` em caminho configurável (temp + “abrir pasta”).

### 5.3 Falhas e idempotência

- Reexecução do mesmo run: decidir política — `INSERT` novo vs `ON CONFLICT` por `run_id` único do lado cliente.
- Rollback se qualquer asset obrigatório faltar.

## 6. Camadas de implementação sugeridas

1. **Domain / adapter**: `DocumentationSnapshot` (load/save) desacoplado de SQLite/Postgres.
2. **Repositório**: implementação SQLite primeiro; interface comum para Postgres depois.
3. **API FastAPI**: endpoints, por exemplo:
   - `POST /documentation-runs` (interno, chamado ao fim do processamento) ou integração direta no fluxo existente.
   - `POST /documentation-runs/{id}/regenerate-word` (ou job assíncrono se arquivo grande).
4. **Electron**: tela ou ação “Regenerar documentação desta execução” listando runs com snapshot disponível.

## 7. Fases (ordem recomendada)

| Fase | Entrega |
|------|---------|
| **A — Mapeamento** | Lista fechada de inputs do gerador Word + diagrama; diagrama de sequência persistência/regeneração. |
| **B — Schema v1** | Migrações SQLite (arquivo novo ou extensão de `doc_facil.db`) com tabelas mínimas + assets. |
| **C — Serialização** | Do estado pós-extração (ou leitura dos CSV atuais) para modelo persistido; testes com fixture de um run real. |
| **D — Regeneração** | Função pura “snapshot → docx”; comparar visualmente e por contagem de seções/tabelas com baseline. |
| **E — Produto** | Wire no fluxo principal + UI; feature flag se necessário. |
| **F — Nuvem** | Postgres + storage; sync ou API remota; manter mesmo contrato do `DocumentationSnapshot`. |

## 8. Critérios de aceite (testáveis)

- Dado um run persistido, regenerar Word **sem** acesso à pasta `Resultado/` original (apenas DB + storage se usado).
- Diagrama exibido no Word é **o mesmo arquivo** persistido (comparar `sha256`).
- Com `use_ai` verdadeiro na origem, regeneração **não** chama provedor externo e mantém textos do snapshot.
- Snapshot gravado em transação única; leitura consistente se interrupção no meio da gravação.
- Documentação do schema (comentários SQL ou OpenAPI) para evolução futura.

## 9. Riscos e mitigação

| Risco | Mitigação |
|-------|-----------|
| Schema dos CSVs muda entre versões do app | `schema_version` + migrações; testes de regressão em export antigo |
| Banco local muito grande | Limitar retenção; compactar JSON; storage externo para blobs |
| Diferenças visuais no Word | Fixture visual/manual; checklist de seções obrigatórias |
| Duplicação de lógica Word | Um único módulo “render from snapshot”; extrair de `pbi_extractor` aos poucos |

## 10. Referências no repositório atual (para a implementação)

- Histórico e SQLite: `aplicacao/core/generation_history.py`
- Geração de documentação: `aplicacao/core/pbi_extractor.py`
- Diagramas: `aplicacao/core/diagram_generator.py` (confirmar formatos de saída e nomes de arquivo)
- API: `aplicacao/api/server.py`

---

*Última atualização: redação inicial do plano (snapshot de documentação + regeneração de Word). Ajustar nomes de tabelas e endpoints ao padrão do projeto na fase de implementação.*
