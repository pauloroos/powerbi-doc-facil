import { useState, useEffect, useCallback } from "react";
import { Page, Card, Button, Input, Textarea, Checkbox, Loading, ConfirmDialog, InfoDialog, StatusMessage } from "../components/ui";
import { API, apiFetch } from "../api-base";
import { openExternalUrl } from "../desktop-api";
import { useI18n } from "../i18n";
import inputStyles from "../components/ui/Input.module.css";
import selectStyles from "../components/ui/Select.module.css";
import styles from "./Providers.module.css";

interface ProviderConfig {
  id: string;
  provider_type: string;
  name: string;
  is_default: boolean;
  api_key?: string;
  base_url?: string;
  model_id?: string;
  default_prompt?: string;
  use_custom_template?: boolean;
  enabled?: boolean;
}

interface ModelOption {
  id: string;
  name: string;
}

const providerUrls: Record<string, string> = {
  google: "https://aistudio.google.com/app/apikey",
  openai: "https://platform.openai.com/api-keys",
  claude: "https://console.anthropic.com/settings/keys",
  openrouter: "https://openrouter.ai/keys",
  nvidia: "https://build.nvidia.com/",
  local: "",
};

const MAX_PROVIDER_NAME = 40;

export function Providers() {
  const { language } = useI18n();
  const copy = {
    "pt-BR": {
      title: "Provedores de IA",
      subtitle: "Para usar descrição gerada por IA na documentação, é obrigatório configurar pelo menos um provedor. Você pode marcar um como padrão.",
      securityBadge: "Privacidade local",
      securityTitle: "Suas chaves ficam somente neste computador",
      securityText: "As chaves e configurações dos provedores de IA são salvas localmente e criptografadas no seu ambiente Windows. Nenhuma chave é coletada, enviada ou armazenada por nós durante esse processo.",
      saved: "Configurações salvas.",
      empty: "Nenhum provedor configurado. Para usar IA na geração da documentação, adicione um provedor abaixo e informe a chave de API.",
      add: "Adicionar provedor",
      edit: "Editar",
      remove: "Remover",
      setDefault: "Definir como padrão",
      defaultBadge: "Padrão",
      disabledBadge: "Desabilitado",
      enable: "Habilitar",
      disable: "Desabilitar",
      editTitle: "Editar provedor",
      newTitle: "Novo provedor",
      name: "Nome (ex.: Gemini produção)",
      namePlaceholder: "Nome da configuração",
      providerType: "Provedor",
      getKey: "Obter chave",
      baseUrl: "URL base (LLM local)",
      apiKey: "Chave de API",
      model: "Modelo",
      modelPlaceholder: "Ex.: gemini-1.5-flash, gpt-4o-mini ou use Buscar modelos",
      modelHelp:
        "Opcional: Buscar modelos ou digite o ID. Se deixar em branco e a API listar modelos, usamos o primeiro da lista automaticamente.",
      fetchModels: "Buscar modelos",
      fetchingModels: "Buscando…",
      modelList: "Escolher modelo da lista",
      modelPickerNoResults: "Nenhum modelo retornado. Tente outro provedor ou verifique a chave.",
      customPrompt: "Usar template de prompt avançado (personalizado)",
      viewDefaultTemplate: "Ver template padrão",
      loadingDefaultTemplate: "Carregando…",
      promptTemplate: "Template de prompt (opcional)",
      promptTemplatePlaceholder: "Personalize o template com os placeholders abaixo.",
      placeholdersTitle: "Placeholders disponíveis:",
      setAsDefault: "Definir como padrão",
      save: "Salvar",
      cancel: "Cancelar",
      removeTitle: "Remover configuração",
      removeMessage: "Remover esta configuração? Esta ação não pode ser desfeita.",
      defaultTemplateTitle: "Template padrão de prompt",
      copyTemplate: "Copiar para meu template",
      defaultTemplateContent: "Conteúdo do template padrão",
      providerLabels: {
        google: "Google (Gemini)",
        openai: "OpenAI",
        claude: "Claude (Anthropic)",
        openrouter: "OpenRouter",
        nvidia: "NVIDIA NIM",
        local: "LLM local (Ollama/LM Studio)",
      },
      placeholders: {
        tables: "amostra de tabelas e colunas do modelo.",
        measures: "amostra de medidas DAX (nome e expressão).",
        relationships: "amostra de relacionamentos entre tabelas.",
        extra: "instruções adicionais digitadas na tela principal (prompt extra).",
      },
      placeholderWarning: "Importante: se você não incluir {tables}, {measures} e {relationships}, a IA pode gerar descrições genéricas sem usar o modelo Power BI.",
      formatNoticeTitle: "Padrão de saída",
      formatNotice: "A descrição gerada pela IA segue um padrão fixo de 5 seções, nesta ordem: Propósito do dashboard, Temas principais, Insights obtidos, Estrutura de Dados e Conclusão / Resumo. Use cabeçalhos no formato '## Título' para que o app os renderize como subtítulos no Word. Mantenha esses 5 cabeçalhos no template caso personalize.",
      errors: {
        load: "Não foi possível conectar à API local. Verifique se o aplicativo foi iniciado corretamente.",
        baseUrl: "Informe a URL base para buscar modelos (LLM local).",
        apiKey: "Informe a chave de API para buscar modelos.",
        listModels: "Falha ao listar modelos",
        providerName: "Informe um nome para a configuração.",
        providerNameLong: `Nome muito longo. Use no máximo ${MAX_PROVIDER_NAME} caracteres.`,
        defaultTemplate: "Falha ao carregar template padrão",
      },
      customTemplateExample: "Você é um analista sênior de Business Intelligence especializado em Power BI.\n\nTabelas e Colunas (amostra):\n{tables}\n\nMedidas (amostra):\n{measures}\n\nRelacionamentos (amostra):\n{relationships}\n\nREGRAS OBRIGATÓRIAS:\n- Responda em português do Brasil.\n- Use SOMENTE markdown simples: '## Título', '* item', '**negrito**'. Sem '# ', sem tabelas, sem código, sem emojis.\n- Use EXATAMENTE os 5 cabeçalhos abaixo, nesta ordem, sem texto antes do primeiro cabeçalho.\n- Baseie-se SOMENTE nos dados acima; não invente tabelas, medidas ou relacionamentos.\n\n## Propósito do dashboard\n<finalidade do modelo, em 1-2 parágrafos>\n\n## Temas principais no dashboard\n<bullets ou parágrafo curto com os temas>\n\n## Insights obtidos\n<perguntas de negócio respondidas e insights esperados>\n\n## Estrutura de Dados\n<tabelas-fato, dimensões, medidas-chave e relacionamentos centrais>\n\n## Conclusão / Resumo\n<fechamento curto reforçando o valor analítico>\n\nInstruções adicionais do usuário (opcionais):\n{extra_instructions}",
    },
    en: {
      title: "AI Providers",
      subtitle: "To use AI-generated descriptions in the documentation, you must configure at least one provider. You can mark one as default.",
      securityBadge: "Local privacy",
      securityTitle: "Your keys stay only on this computer",
      securityText: "AI provider keys and settings are saved locally and encrypted in your Windows environment. No key is collected, sent, or stored by us during this process.",
      saved: "Settings saved.",
      empty: "No provider configured. To use AI during documentation generation, add a provider below and enter the API key.",
      add: "Add provider",
      edit: "Edit",
      remove: "Remove",
      setDefault: "Set as default",
      defaultBadge: "Default",
      disabledBadge: "Disabled",
      enable: "Enable",
      disable: "Disable",
      editTitle: "Edit provider",
      newTitle: "New provider",
      name: "Name (e.g. Gemini production)",
      namePlaceholder: "Configuration name",
      providerType: "Provider",
      getKey: "Get key",
      baseUrl: "Base URL (local LLM)",
      apiKey: "API key",
      model: "Model",
      modelPlaceholder: "Ex.: gemini-1.5-flash, gpt-4o-mini or use Fetch models",
      modelHelp:
        "Optional: fetch models or type the ID. If left blank and /v1/models returns a list, we use the first model automatically.",
      fetchModels: "Fetch models",
      fetchingModels: "Fetching…",
      modelList: "Choose a model from the list",
      modelPickerNoResults: "No models returned. Try another provider or check your key.",
      customPrompt: "Use advanced prompt template (custom)",
      viewDefaultTemplate: "View default template",
      loadingDefaultTemplate: "Loading…",
      promptTemplate: "Prompt template (optional)",
      promptTemplatePlaceholder: "Customize the template with the placeholders below.",
      placeholdersTitle: "Available placeholders:",
      setAsDefault: "Set as default",
      save: "Save",
      cancel: "Cancel",
      removeTitle: "Remove configuration",
      removeMessage: "Remove this configuration? This action cannot be undone.",
      defaultTemplateTitle: "Default prompt template",
      copyTemplate: "Copy to my template",
      defaultTemplateContent: "Default template content",
      providerLabels: {
        google: "Google (Gemini)",
        openai: "OpenAI",
        claude: "Claude (Anthropic)",
        openrouter: "OpenRouter",
        nvidia: "NVIDIA NIM",
        local: "Local LLM (Ollama/LM Studio)",
      },
      placeholders: {
        tables: "sample of model tables and columns.",
        measures: "sample of DAX measures (name and expression).",
        relationships: "sample of table relationships.",
        extra: "additional instructions typed on the main screen (extra prompt).",
      },
      placeholderWarning: "Important: if you do not include {tables}, {measures}, and {relationships}, the AI may generate generic descriptions without using the Power BI model.",
      formatNoticeTitle: "Output format",
      formatNotice: "The AI-generated description follows a fixed 5-section pattern, in this order: Dashboard purpose, Main themes, Insights obtained, Data structure and Conclusion / Summary. Use headings as '## Title' so the app renders them as subtitles in Word. Keep these 5 headings in your template if you customize it.",
      errors: {
        load: "Could not connect to the local API. Make sure the application started correctly.",
        baseUrl: "Enter the base URL to fetch models (local LLM).",
        apiKey: "Enter the API key to fetch models.",
        listModels: "Failed to list models",
        providerName: "Enter a name for the configuration.",
        providerNameLong: `Name is too long. Use at most ${MAX_PROVIDER_NAME} characters.`,
        defaultTemplate: "Failed to load default template",
      },
      customTemplateExample: "You are a senior Business Intelligence analyst specialized in Power BI.\n\nTables and Columns (sample):\n{tables}\n\nMeasures (sample):\n{measures}\n\nRelationships (sample):\n{relationships}\n\nMANDATORY RULES:\n- Reply in English.\n- Use ONLY simple markdown: '## Title', '* item', '**bold**'. No '# ', no tables, no code blocks, no emojis.\n- Use EXACTLY the 5 headings below, in this order, with no text before the first heading.\n- Base your answer ONLY on the data above; do not invent tables, measures or relationships.\n\n## Dashboard purpose\n<model purpose, in 1-2 paragraphs>\n\n## Main themes\n<bullets or short paragraph listing the themes>\n\n## Insights obtained\n<business questions answered and expected insights>\n\n## Data structure\n<fact tables, dimensions, key measures and central relationships>\n\n## Conclusion / Summary\n<short closing reinforcing the analytical value>\n\nAdditional user instructions (optional):\n{extra_instructions}",
    },
    es: {
      title: "Proveedores de IA",
      subtitle: "Para usar descripciones generadas por IA en la documentación, es obligatorio configurar al menos un proveedor. Puedes marcar uno como predeterminado.",
      securityBadge: "Privacidad local",
      securityTitle: "Tus claves permanecen solo en este computador",
      securityText: "Las claves y configuraciones de los proveedores de IA se guardan localmente y cifradas en tu entorno Windows. Ninguna clave es recolectada, enviada ni almacenada por nosotros durante este proceso.",
      saved: "Configuraciones guardadas.",
      empty: "No hay ningún proveedor configurado. Para usar IA en la generación de documentación, agrega un proveedor abajo e informa la clave de API.",
      add: "Agregar proveedor",
      edit: "Editar",
      remove: "Eliminar",
      setDefault: "Definir como predeterminado",
      defaultBadge: "Predeterminado",
      disabledBadge: "Deshabilitado",
      enable: "Habilitar",
      disable: "Deshabilitar",
      editTitle: "Editar proveedor",
      newTitle: "Nuevo proveedor",
      name: "Nombre (ej.: Gemini producción)",
      namePlaceholder: "Nombre de la configuración",
      providerType: "Proveedor",
      getKey: "Obtener clave",
      baseUrl: "URL base (LLM local)",
      apiKey: "Clave de API",
      model: "Modelo",
      modelPlaceholder: "Ej.: gemini-1.5-flash, gpt-4o-mini o usa Buscar modelos",
      modelHelp:
        "Opcional: Buscar modelos o escribe el ID. Si lo dejas en blanco y la API lista modelos, usamos automáticamente el primero.",
      fetchModels: "Buscar modelos",
      fetchingModels: "Buscando…",
      modelList: "Elegir modelo de la lista",
      modelPickerNoResults: "No se devolvieron modelos. Prueba otro proveedor o revisa la clave.",
      customPrompt: "Usar template de prompt avanzado (personalizado)",
      viewDefaultTemplate: "Ver template predeterminado",
      loadingDefaultTemplate: "Cargando…",
      promptTemplate: "Template de prompt (opcional)",
      promptTemplatePlaceholder: "Personaliza el template con los placeholders de abajo.",
      placeholdersTitle: "Placeholders disponibles:",
      setAsDefault: "Definir como predeterminado",
      save: "Guardar",
      cancel: "Cancelar",
      removeTitle: "Eliminar configuración",
      removeMessage: "¿Eliminar esta configuración? Esta acción no se puede deshacer.",
      defaultTemplateTitle: "Template de prompt predeterminado",
      copyTemplate: "Copiar a mi template",
      defaultTemplateContent: "Contenido del template predeterminado",
      providerLabels: {
        google: "Google (Gemini)",
        openai: "OpenAI",
        claude: "Claude (Anthropic)",
        openrouter: "OpenRouter",
        nvidia: "NVIDIA NIM",
        local: "LLM local (Ollama/LM Studio)",
      },
      placeholders: {
        tables: "muestra de tablas y columnas del modelo.",
        measures: "muestra de medidas DAX (nombre y expresión).",
        relationships: "muestra de relaciones entre tablas.",
        extra: "instrucciones adicionales escritas en la pantalla principal (prompt extra).",
      },
      placeholderWarning: "Importante: si no incluyes {tables}, {measures} y {relationships}, la IA puede generar descripciones genéricas sin usar el modelo Power BI.",
      formatNoticeTitle: "Formato de salida",
      formatNotice: "La descripción generada por la IA sigue un patrón fijo de 5 secciones, en este orden: Propósito del dashboard, Temas principales, Insights obtenidos, Estructura de datos y Conclusión / Resumen. Usa títulos en formato '## Título' para que el app los renderice como subtítulos en Word. Mantén esos 5 títulos en el template si lo personalizas.",
      errors: {
        load: "No fue posible conectar con la API local. Verifica si la aplicación se inició correctamente.",
        baseUrl: "Informa la URL base para buscar modelos (LLM local).",
        apiKey: "Informa la clave de API para buscar modelos.",
        listModels: "No se pudieron listar los modelos",
        providerName: "Informa un nombre para la configuración.",
        providerNameLong: `Nombre demasiado largo. Usa como máximo ${MAX_PROVIDER_NAME} caracteres.`,
        defaultTemplate: "No se pudo cargar el template predeterminado",
      },
      customTemplateExample: "Eres un analista senior de Business Intelligence especializado en Power BI.\n\nTablas y Columnas (muestra):\n{tables}\n\nMedidas (muestra):\n{measures}\n\nRelaciones (muestra):\n{relationships}\n\nREGLAS OBLIGATORIAS:\n- Responde en español.\n- Usa SOLO markdown simple: '## Título', '* item', '**negrita**'. Sin '# ', sin tablas, sin código, sin emojis.\n- Usa EXACTAMENTE los 5 títulos a continuación, en este orden, sin texto antes del primer título.\n- Básate SOLO en los datos arriba; no inventes tablas, medidas ni relaciones.\n\n## Propósito del dashboard\n<finalidad del modelo, en 1-2 párrafos>\n\n## Temas principales\n<bullets o párrafo corto con los temas>\n\n## Insights obtenidos\n<preguntas de negocio respondidas e insights esperados>\n\n## Estructura de datos\n<tablas de hechos, dimensiones, medidas clave y relaciones centrales>\n\n## Conclusión / Resumen\n<cierre breve reforzando el valor analítico>\n\nInstrucciones adicionales del usuario (opcionales):\n{extra_instructions}",
    },
  }[language];

  const providerTypeOptions = Object.entries(copy.providerLabels).map(([value, label]) => ({ value, label }));
  const init = {
    provider_type: "google",
    name: "",
    is_default: false,
    enabled: true,
    api_key: "",
    model_id: "",
    base_url: "",
    default_prompt: "",
    use_custom_template: false,
  };

  const [list, setList] = useState<ProviderConfig[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [form, setForm] = useState<Partial<ProviderConfig>>(init);
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [confirmRemoveId, setConfirmRemoveId] = useState<string | null>(null);
  const [models, setModels] = useState<ModelOption[]>([]);
  const [modelsLoading, setModelsLoading] = useState(false);
  const [modelsError, setModelsError] = useState<string | null>(null);
  const [defaultTemplate, setDefaultTemplate] = useState<string | null>(null);
  const [defaultTemplateError, setDefaultTemplateError] = useState<string | null>(null);
  const [defaultTemplateLoading, setDefaultTemplateLoading] = useState(false);
  const [showDefaultTemplate, setShowDefaultTemplate] = useState(false);
  const [showModelPickerModal, setShowModelPickerModal] = useState(false);

  const load = useCallback(async () => {
    setLoadError(null);
    try {
      const r = await apiFetch(`${API}/providers`);
      if (!r.ok) throw new Error(copy.errors.load);
      const data = await r.json();
      setList(data.providers || []);
    } catch (e) {
      setLoadError(e instanceof Error ? e.message : copy.errors.load);
      setList([]);
    } finally {
      setLoading(false);
    }
  }, [copy.errors.load]);

  useEffect(() => { load(); }, [load]);

  const persistProviders = async (providers: ProviderConfig[]) => {
    const res = await apiFetch(`${API}/providers`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ providers }),
    });
    const data = await res.json();
    setList(data.providers || providers);
  };

  const setDefault = async (id: string) => {
    await persistProviders(list.map((provider) => ({ ...provider, is_default: provider.id === id && provider.enabled !== false })));
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  const toggleEnabled = async (id: string) => {
    await persistProviders(list.map((provider) => {
      if (provider.id !== id) return provider;
      const enabled = provider.enabled === false;
      return { ...provider, enabled, is_default: enabled ? provider.is_default : false };
    }));
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  const confirmRemove = async () => {
    if (!confirmRemoveId) return;
    await persistProviders(list.filter((provider) => provider.id !== confirmRemoveId));
    setConfirmRemoveId(null);
  };

  const openEdit = (provider: ProviderConfig) => {
    setForm({ ...provider });
    setEditingId(provider.id);
    setShowForm(true);
    setFormError(null);
    setModels([]);
    setModelsError(null);
    setShowModelPickerModal(false);
  };

  const cancelForm = () => {
    setForm(init);
    setEditingId(null);
    setShowForm(false);
    setFormError(null);
    setModels([]);
    setModelsError(null);
    setShowModelPickerModal(false);
  };

  const pickModel = (modelId: string) => {
    setForm((current) => ({ ...current, model_id: modelId }));
    setModelsError(null);
    setShowModelPickerModal(false);
  };

  const openModelPicker = async () => {
    const providerType = form.provider_type || "google";
    if (providerType === "local" && !form.base_url?.trim()) {
      setModelsError(copy.errors.baseUrl);
      return;
    }
    if (providerType !== "local" && !form.api_key?.trim()) {
      setModelsError(copy.errors.apiKey);
      return;
    }
    setModelsError(null);
    setShowModelPickerModal(true);
    setModelsLoading(true);
    setModels([]);
    try {
      const res = await apiFetch(`${API}/providers/list-models`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          provider_type: providerType,
          api_key: providerType === "local" ? undefined : form.api_key?.trim(),
          base_url: providerType === "local" ? (form.base_url?.trim() || undefined) : undefined,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || copy.errors.listModels);
      setModels(data.models || []);
    } catch (e) {
      setModelsError(e instanceof Error ? e.message : copy.errors.listModels);
      setModels([]);
    } finally {
      setModelsLoading(false);
    }
  };

  const loadDefaultTemplate = useCallback(async () => {
    setDefaultTemplateLoading(true);
    setDefaultTemplateError(null);
    try {
      const res = await apiFetch(`${API}/providers/default-template`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || copy.errors.defaultTemplate);
      setDefaultTemplate(data.template ?? "");
      setShowDefaultTemplate(true);
    } catch (e) {
      setDefaultTemplateError(e instanceof Error ? e.message : copy.errors.defaultTemplate);
    } finally {
      setDefaultTemplateLoading(false);
    }
  }, [copy.errors.defaultTemplate]);

  const saveProvider = async () => {
    setFormError(null);
    const trimmedName = (form.name || "").trim();
    if (!trimmedName) return setFormError(copy.errors.providerName);
    if (trimmedName.length > MAX_PROVIDER_NAME) return setFormError(copy.errors.providerNameLong);
    const ptype = form.provider_type || "google";
    const item: ProviderConfig = {
      id: editingId ?? "",
      provider_type: ptype,
      name: trimmedName,
      is_default: form.is_default ?? false,
      api_key: form.api_key?.trim() || undefined,
      base_url: form.base_url?.trim() || undefined,
      model_id: form.model_id?.trim() || undefined,
      default_prompt: form.default_prompt?.trim() || undefined,
      use_custom_template: form.use_custom_template ?? false,
      enabled: form.enabled ?? true,
    };
    const next = editingId ? list.map((provider) => (provider.id === editingId ? item : provider)) : [...list, item];
    await persistProviders(next);
    cancelForm();
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  if (loading) return <Loading />;

  return (
    <Page title={copy.title} subtitle={copy.subtitle}>
      <Card className={styles.securityCard}>
        <div className={styles.securityBadge}>{copy.securityBadge}</div>
        <h2 className={styles.securityTitle}>{copy.securityTitle}</h2>
        <p className={styles.securityText}>{copy.securityText}</p>
      </Card>

      {loadError && <StatusMessage variant="error" role="alert"><p>{loadError}</p></StatusMessage>}
      {saved && <StatusMessage variant="success"><p>{copy.saved}</p></StatusMessage>}

      <ul className={styles.list} role="list">
        {list.map((provider) => (
          <li key={provider.id}>
            <Card>
              <div className={styles.item}>
                <div className={styles.itemHead}>
                  <span className={styles.name}>{provider.name}</span>
                  <span className={styles.type}>{copy.providerLabels[provider.provider_type as keyof typeof copy.providerLabels] || provider.provider_type}</span>
                  {provider.is_default && <span className={styles.badge}>{copy.defaultBadge}</span>}
                  {provider.enabled === false && <span className={styles.disabledBadge}>{copy.disabledBadge}</span>}
                </div>
                <div className={styles.itemActions}>
                  <Button size="small" variant="secondary" onClick={() => openEdit(provider)}>{copy.edit}</Button>
                  {provider.enabled !== false && !provider.is_default && <Button size="small" variant="secondary" onClick={() => setDefault(provider.id)}>{copy.setDefault}</Button>}
                  <Button size="small" variant="secondary" onClick={() => toggleEnabled(provider.id)}>{provider.enabled === false ? copy.enable : copy.disable}</Button>
                  <Button size="small" variant="danger" onClick={() => setConfirmRemoveId(provider.id)}>{copy.remove}</Button>
                </div>
              </div>
            </Card>
          </li>
        ))}
      </ul>

      {list.length === 0 && !showForm && <p className={styles.empty}>{copy.empty}</p>}

      <Button onClick={() => { setForm(init); setEditingId(null); setShowForm(true); setFormError(null); }}>{copy.add}</Button>

      {showForm && (
        <div className={styles.formOverlay} role="dialog" aria-modal="true" aria-labelledby="provider-form-title">
          <div className={styles.formBackdrop} onClick={cancelForm} aria-hidden="true" />
          <Card className={styles.formDialog}>
          <h2 id="provider-form-title" className={styles.formTitle}>{editingId ? copy.editTitle : copy.newTitle}</h2>
          {formError && <StatusMessage variant="error" role="alert"><p>{formError}</p></StatusMessage>}
          <Input id="provider-name" label={copy.name} value={form.name || ""} onChange={(e) => setForm((current) => ({ ...current, name: e.target.value }))} placeholder={copy.namePlaceholder} maxLength={MAX_PROVIDER_NAME} />
          <div className={styles.inlineFieldBlock}>
            <label htmlFor="provider-type" className={selectStyles.label}>
              {copy.providerType}
            </label>
            <div className={styles.inlineControlRow}>
              <select
                id="provider-type"
                className={selectStyles.select}
                value={form.provider_type || "google"}
                onChange={(e) => setForm((current) => ({ ...current, provider_type: e.target.value }))}
              >
                {providerTypeOptions.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
              {form.provider_type !== "local" && providerUrls[form.provider_type || "google"] ? (
                <Button
                  type="button"
                  variant="secondary"
                  size="small"
                  className={styles.inlineRowBtn}
                  onClick={() => openExternalUrl(providerUrls[form.provider_type || "google"])}
                >
                  {copy.getKey}
                </Button>
              ) : null}
            </div>
          </div>
          {form.provider_type === "local" ? (
            <Input id="provider-base-url" label={copy.baseUrl} value={form.base_url || ""} onChange={(e) => setForm((current) => ({ ...current, base_url: e.target.value }))} placeholder="http://localhost:11434/v1" />
          ) : null}
          {form.provider_type !== "local" ? (
            <Input id="provider-api-key" label={copy.apiKey} type="password" value={form.api_key || ""} onChange={(e) => setForm((current) => ({ ...current, api_key: e.target.value }))} placeholder="API Key" autoComplete="off" />
          ) : null}
          <div className={styles.inlineFieldBlock}>
            <label htmlFor="provider-model" className={inputStyles.label}>
              {copy.model}
            </label>
            <div className={styles.inlineControlRow}>
              <input
                id="provider-model"
                className={inputStyles.input}
                value={form.model_id || ""}
                onChange={(e) => setForm((current) => ({ ...current, model_id: e.target.value }))}
                placeholder={copy.modelPlaceholder}
                aria-describedby="provider-model-help"
              />
              <Button type="button" variant="secondary" size="small" className={styles.inlineRowBtn} onClick={openModelPicker} disabled={modelsLoading}>
                {modelsLoading && !showModelPickerModal ? copy.fetchingModels : copy.fetchModels}
              </Button>
            </div>
            <span id="provider-model-help" className={inputStyles.help}>
              {copy.modelHelp}
            </span>
          </div>
          {modelsError && !showModelPickerModal && (
            <StatusMessage variant="error" role="alert">
              <p>{modelsError}</p>
            </StatusMessage>
          )}

          <Checkbox
            id="provider-custom-prompt"
            label={copy.customPrompt}
            checked={form.use_custom_template ?? false}
            onChange={(e) => setForm((current) => ({
              ...current,
              use_custom_template: e.target.checked,
              default_prompt: e.target.checked && !(current.default_prompt || "").trim() ? copy.customTemplateExample : current.default_prompt,
            }))}
          />

          {(form.use_custom_template ?? false) && (
            <>
              <div className={styles.templateActions}>
                <Button type="button" size="small" variant="secondary" onClick={loadDefaultTemplate} disabled={defaultTemplateLoading}>
                  {defaultTemplateLoading ? copy.loadingDefaultTemplate : copy.viewDefaultTemplate}
                </Button>
                {defaultTemplateError && <span>{defaultTemplateError}</span>}
              </div>
              <Textarea id="provider-template" label={copy.promptTemplate} placeholder={copy.promptTemplatePlaceholder} rows={5} value={form.default_prompt || ""} onChange={(e) => setForm((current) => ({ ...current, default_prompt: e.target.value }))} />
              <div className={styles.placeholdersHelp}>
                <p><strong>{copy.placeholdersTitle}</strong></p>
                <p><code>{`{tables}`}</code> — {copy.placeholders.tables}</p>
                <p><code>{`{measures}`}</code> — {copy.placeholders.measures}</p>
                <p><code>{`{relationships}`}</code> — {copy.placeholders.relationships}</p>
                <p><code>{`{extra_instructions}`}</code> — {copy.placeholders.extra}</p>
                <p><strong>Important:</strong> {copy.placeholderWarning}</p>
                <p><strong>{copy.formatNoticeTitle}:</strong> {copy.formatNotice}</p>
              </div>
            </>
          )}

          <Checkbox id="provider-default" label={copy.setAsDefault} checked={form.is_default ?? false} onChange={(e) => setForm((current) => ({ ...current, is_default: e.target.checked }))} />

          <div className={styles.formActions}>
            <Button onClick={saveProvider}>{copy.save}</Button>
            <Button variant="secondary" onClick={cancelForm}>{copy.cancel}</Button>
          </div>
          </Card>
        </div>
      )}

      <InfoDialog open={showModelPickerModal} title={copy.modelList} wide onClose={() => setShowModelPickerModal(false)}>
        {modelsLoading && <p className={styles.modelPickerStatus}>{copy.fetchingModels}</p>}
        {!modelsLoading && modelsError && (
          <StatusMessage variant="error" role="alert">
            <p>{modelsError}</p>
          </StatusMessage>
        )}
        {!modelsLoading && !modelsError && models.length === 0 && (
          <p className={styles.modelPickerStatus}>{copy.modelPickerNoResults}</p>
        )}
        {!modelsLoading && !modelsError && models.length > 0 && (
          <ul className={styles.modelPickList} aria-label={copy.modelList}>
            {models.map((model) => (
              <li key={model.id}>
                <button type="button" className={styles.modelPickItem} onClick={() => pickModel(model.id)}>
                  <span className={styles.modelPickPrimary}>{model.name || model.id}</span>
                  {model.name && model.id !== model.name ? <span className={styles.modelPickSecondary}>{model.id}</span> : null}
                </button>
              </li>
            ))}
          </ul>
        )}
      </InfoDialog>

      <ConfirmDialog open={confirmRemoveId !== null} title={copy.removeTitle} message={copy.removeMessage} confirmLabel={copy.remove} variant="danger" onConfirm={confirmRemove} onCancel={() => setConfirmRemoveId(null)} />

      <ConfirmDialog
        open={showDefaultTemplate}
        title={copy.defaultTemplateTitle}
        wide
        confirmLabel={copy.copyTemplate}
        onConfirm={() => {
          if (defaultTemplate != null) {
            setForm((current) => ({ ...current, default_prompt: defaultTemplate, use_custom_template: true }));
          }
          setShowDefaultTemplate(false);
        }}
        onCancel={() => setShowDefaultTemplate(false)}
      >
        <Textarea id="default-template" label={copy.defaultTemplateContent} rows={8} value={defaultTemplate ?? ""} readOnly />
      </ConfirmDialog>
    </Page>
  );
}
