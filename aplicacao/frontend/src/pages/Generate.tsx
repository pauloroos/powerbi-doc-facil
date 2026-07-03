import { useState, useCallback, useEffect, useRef, useMemo } from "react";
import { useNavigate } from "react-router-dom";
import { Page, Button, Select, Textarea, Checkbox, StatusMessage } from "../components/ui";
import { API, apiFetch } from "../api-base";
import { canChooseFolder, canOpenFolder, chooseFolder, openFolder, setProcessingMode } from "../desktop-api";
import { LANGUAGE_FLAGS, LANGUAGE_LABELS, LANGUAGE_OPTIONS, type Language, useI18n } from "../i18n";
import { defaultDocumentationLanguageFlags, mapLocaleToAppLanguage } from "../lib/system-language";
import { formatDurationSeconds } from "../lib/format-duration";
import styles from "./Generate.module.css";

interface RunSummary {
  runDurationSeconds: number | null;
  datasets: Array<{
    name: string;
    durationSeconds: number | null;
    extractionSeconds: number | null;
    aiSeconds: number | null;
    docSeconds: number | null;
  }>;
}

function FlowArrow() {
  return (
    <svg className={styles.flowArrow} width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden>
      <path d="M5 12h14M12 5l7 7-7 7" />
    </svg>
  );
}

interface ProviderItem {
  id: string;
  name: string;
  provider_type: string;
  is_default: boolean;
  enabled?: boolean;
}

export function Generate() {
  const { language } = useI18n();
  const copy = {
    "pt-BR": {
      title: "Gerar Doc",
      subtitle: "Selecione a pasta com arquivos .pbix ou projetos Power BI (.pbip) para gerar a documentação técnica em Word (.docx) e relatório HTML interativo. É possível gerar metadados e diagrama sem IA; para incluir descrição gerada por IA, configure um provedor em Provedores de IA e marque a opção abaixo.",
      step1: "Selecione a pasta",
      step2: "Idiomas da documentação",
      step3: "Descrição com IA (opcional)",
      step4: "Documentos prontos na pasta (Word e HTML)",
      folderLabel: "Pasta com arquivos PBIX ou projetos PBIP",
      folderPlaceholder: "Caminho da pasta ou use o botão para selecionar",
      chooseFolder: "Escolher pasta",
      aiContextLabel: "Contexto enviado para IA",
      aiContextHelp: "Amostra economiza tokens e já inclui tabelas, colunas, medidas, relacionamentos, fontes e parâmetros. Completo envia todos os metadados extraídos e pode aumentar custo e tempo.",
      aiContextSample: "Amostra (economiza tokens)",
      aiContextFull: "Completo (mais embasamento)",
      useAi: "Incluir descrição gerada por IA (Overview)",
      useAiHelp: "Desmarque para gerar apenas metadados (tabelas, diagrama), sem usar IA. Para usar IA é obrigatório ter pelo menos um provedor configurado em Provedores de IA.",
      providerLabel: "Provedor de IA",
      providerDefault: "Padrão (configuração marcada como padrão)",
      providerSuffix: " (padrão)",
      noProviders: "Nenhum provedor de IA configurado. Configure um em Provedores de IA no menu para poder usar descrição gerada por IA.",
      extraPromptLabel: "Instruções ou comentários adicionais (opcional)",
      extraPromptPlaceholder: "Texto extra a ser enviado junto com o prompt para a IA...",
      processing: "Processando…",
      run: "Gerar relatório",
      generatedAt: "Documentação gerada em:",
      openFolder: "Abrir pasta",
      viewAnalysis: "Ver grafo",
      summaryHeading: "Resumo de tempo",
      summaryConcluded: "Concluído em",
      summaryByDashboard: "Tempo por dashboard",
      summaryNoTimings: "Sem dados de tempo para esta execução.",
      phaseExtraction: "extração",
      phaseAi: "IA",
      phaseDoc: "doc",
      docLanguagesLegend: "Idiomas da documentação",
      docLanguagesHelp:
        "Por padrão, só o idioma alinhado ao sistema fica marcado. Marque outros para gerar um .docx e um .html adicionais por idioma (uma chamada de IA por idioma, se a IA estiver ativa).",
      errors: {
        docLanguagesMin: "Marque pelo menos um idioma de documentação.",
        folder: "Selecione uma pasta que contenha arquivos .pbix ou projetos .pbip",
        providerRequired: "Para usar IA é obrigatório configurar um provedor em Provedores de IA.",
        providerSelect: "Selecione um provedor de IA ou desmarque a opção de usar IA.",
        status: "Falha ao obter status",
      },
    },
    en: {
      title: "Generate Doc",
      subtitle: "Select the folder containing .pbix files or Power BI projects (.pbip) to generate technical documentation in Word (.docx) and an interactive HTML report. You can generate metadata and diagram without AI; to include an AI-generated description, configure a provider in AI Providers and enable the option below.",
      step1: "Select folder",
      step2: "Documentation languages",
      step3: "AI description (optional)",
      step4: "Documents ready in folder (Word and HTML)",
      folderLabel: "Folder with PBIX files or PBIP projects",
      folderPlaceholder: "Folder path or use the button to select it",
      chooseFolder: "Choose folder",
      aiContextLabel: "Context sent to AI",
      aiContextHelp: "Sample saves tokens and includes tables, columns, measures, relationships, sources, and parameters. Full sends all extracted metadata and can increase cost and time.",
      aiContextSample: "Sample (saves tokens)",
      aiContextFull: "Full (more context)",
      useAi: "Include AI-generated description (Overview)",
      useAiHelp: "Disable this to generate metadata only (tables, diagram), without AI. To use AI you must configure at least one provider in AI Providers.",
      providerLabel: "AI provider",
      providerDefault: "Default (provider marked as default)",
      providerSuffix: " (default)",
      noProviders: "No AI provider configured. Configure one in AI Providers from the menu to enable AI-generated descriptions.",
      extraPromptLabel: "Additional instructions or comments (optional)",
      extraPromptPlaceholder: "Extra text to send together with the prompt to the AI...",
      processing: "Processing…",
      run: "Generate report",
      generatedAt: "Documentation generated at:",
      openFolder: "Open folder",
      viewAnalysis: "View graph",
      summaryHeading: "Time summary",
      summaryConcluded: "Completed in",
      summaryByDashboard: "Time per dashboard",
      summaryNoTimings: "No timing data for this run.",
      phaseExtraction: "extraction",
      phaseAi: "AI",
      phaseDoc: "doc",
      docLanguagesLegend: "Documentation languages",
      docLanguagesHelp:
        "Only the locale matched to your system is selected by default. Add more languages to generate an extra .docx and .html each (one AI call per language when AI is enabled).",
      errors: {
        docLanguagesMin: "Select at least one documentation language.",
        folder: "Select a folder containing .pbix files or .pbip projects",
        providerRequired: "To use AI you must configure a provider in AI Providers.",
        providerSelect: "Select an AI provider or disable the AI option.",
        status: "Failed to fetch status",
      },
    },
    es: {
      title: "Generar Doc",
      subtitle: "Selecciona la carpeta con archivos .pbix o proyectos Power BI (.pbip) para generar la documentación técnica en Word (.docx) y un informe HTML interactivo. Es posible generar metadatos y diagrama sin IA; para incluir una descripción generada por IA, configura un proveedor en Proveedores de IA y activa la opción abajo.",
      step1: "Selecciona la carpeta",
      step2: "Idiomas de la documentación",
      step3: "Descripción con IA (opcional)",
      step4: "Documentos listos en la carpeta (Word y HTML)",
      folderLabel: "Carpeta con archivos PBIX o proyectos PBIP",
      folderPlaceholder: "Ruta de la carpeta o usa el botón para seleccionarla",
      chooseFolder: "Elegir carpeta",
      aiContextLabel: "Contexto enviado a la IA",
      aiContextHelp: "Muestra ahorra tokens e incluye tablas, columnas, medidas, relaciones, fuentes y parámetros. Completo envía todos los metadatos extraídos y puede aumentar costo y tiempo.",
      aiContextSample: "Muestra (ahorra tokens)",
      aiContextFull: "Completo (más contexto)",
      useAi: "Incluir descripción generada por IA (Resumen)",
      useAiHelp: "Desactiva esta opción para generar solo metadatos (tablas, diagrama), sin IA. Para usar IA debes configurar al menos un proveedor en Proveedores de IA.",
      providerLabel: "Proveedor de IA",
      providerDefault: "Predeterminado (configuración marcada como predeterminada)",
      providerSuffix: " (predeterminado)",
      noProviders: "No hay ningún proveedor de IA configurado. Configura uno en Proveedores de IA para poder usar descripciones generadas por IA.",
      extraPromptLabel: "Instrucciones o comentarios adicionales (opcional)",
      extraPromptPlaceholder: "Texto adicional para enviar junto con el prompt a la IA...",
      processing: "Procesando…",
      run: "Generar informe",
      generatedAt: "Documentación generada en:",
      openFolder: "Abrir carpeta",
      viewAnalysis: "Ver grafo",
      summaryHeading: "Resumen de tiempo",
      summaryConcluded: "Concluido en",
      summaryByDashboard: "Tiempo por dashboard",
      summaryNoTimings: "Sin datos de tiempo para esta ejecución.",
      phaseExtraction: "extracción",
      phaseAi: "IA",
      phaseDoc: "doc",
      docLanguagesLegend: "Idiomas de la documentación",
      docLanguagesHelp:
        "Por defecto solo queda marcado el idioma alineado al sistema. Marca otros para generar un .docx y un .html adicionales por idioma (una llamada a la IA por idioma si la IA está activa).",
      errors: {
        docLanguagesMin: "Selecciona al menos un idioma para la documentación.",
        folder: "Selecciona una carpeta que contenga archivos .pbix o proyectos .pbip",
        providerRequired: "Para usar IA es obligatorio configurar un proveedor en Proveedores de IA.",
        providerSelect: "Selecciona un proveedor de IA o desactiva la opción de usar IA.",
        status: "No se pudo obtener el estado",
      },
    },
  }[language];

  const navigate = useNavigate();
  const [folder, setFolder] = useState("");
  const [aiContextMode, setAiContextMode] = useState("sample");
  const [useAi, setUseAi] = useState(true);
  const [providers, setProviders] = useState<ProviderItem[]>([]);
  const [selectedProviderId, setSelectedProviderId] = useState<string>("");
  const [extraPrompt, setExtraPrompt] = useState("");
  const [documentationLangChecked, setDocumentationLangChecked] = useState<Record<Language, boolean>>(() =>
    defaultDocumentationLanguageFlags(
      mapLocaleToAppLanguage(typeof navigator !== "undefined" ? navigator.language : "en"),
    ),
  );
  const [fieldError, setFieldError] = useState<string | null>(null);
  const [status, setStatus] = useState<{ running: boolean; message?: string; error?: string; result_path?: string; job_id?: string } | null>(null);
  const [runSummary, setRunSummary] = useState<RunSummary | null>(null);
  const pollingRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    apiFetch(`${API}/providers`)
      .then((r) => r.json())
      .then((data) => {
        const list = (data.providers || []).filter((provider: ProviderItem) => provider.enabled !== false);
        setProviders(list);
        const def = list.find((p: ProviderItem) => p.is_default);
        if (def) setSelectedProviderId(def.id);
        else if (list.length) setSelectedProviderId(list[0].id);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    return () => {
      if (pollingRef.current) {
        clearInterval(pollingRef.current);
      }
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      if (!window.electronAPI?.getAppInfo) return;
      try {
        const info = await window.electronAPI.getAppInfo();
        const preferred = mapLocaleToAppLanguage(info.locale);
        if (!cancelled) setDocumentationLangChecked(defaultDocumentationLanguageFlags(preferred));
      } catch {
        /* noop */
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const toggleDocumentationLang = useCallback((lang: Language, checked: boolean) => {
    setDocumentationLangChecked((prev) => {
      if (!checked && prev[lang]) {
        const n = LANGUAGE_OPTIONS.reduce((acc, l) => acc + (prev[l] ? 1 : 0), 0);
        if (n <= 1) return prev;
      }
      return { ...prev, [lang]: checked };
    });
  }, []);

  const selectedDocumentationLanguages = useMemo(
    () => LANGUAGE_OPTIONS.filter((l) => documentationLangChecked[l]),
    [documentationLangChecked],
  );

  useEffect(() => {
    if (!status?.result_path || status.running) return;
    let cancelled = false;
    apiFetch(`${API}/metrics`)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (cancelled || !data) return;
        const recent = Array.isArray(data.recentRuns) ? data.recentRuns : [];
        const target = status.job_id
          ? recent.find((run: { runId?: string }) => run.runId === status.job_id)
          : recent[0];
        if (!target) return;
        setRunSummary({
          runDurationSeconds: typeof target.runDurationSeconds === "number" ? target.runDurationSeconds : null,
          datasets: Array.isArray(target.datasets)
            ? target.datasets.map((dataset: any) => ({
                name: dataset.name ?? "",
                durationSeconds: typeof dataset.durationSeconds === "number" ? dataset.durationSeconds : null,
                extractionSeconds: typeof dataset.extractionSeconds === "number" ? dataset.extractionSeconds : null,
                aiSeconds: typeof dataset.aiSeconds === "number" ? dataset.aiSeconds : null,
                docSeconds: typeof dataset.docSeconds === "number" ? dataset.docSeconds : null,
              }))
            : [],
        });
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [status?.result_path, status?.running, status?.job_id]);

  const onChooseFolder = useCallback(async () => {
    const path = await chooseFolder();
    if (path) setFolder(path);
  }, []);

  const fetchStatus = useCallback(async () => {
    try {
      const r = await apiFetch(`${API}/process/status`);
      const data = await r.json();
      setStatus(data);
      return data;
    } catch {
      setStatus({ running: false, error: copy.errors.status });
      return null;
    }
  }, [copy.errors.status]);

  const startProcess = useCallback(async () => {
    setFieldError(null);
    if (!folder.trim()) return setFieldError(copy.errors.folder);
    if (useAi && providers.length === 0) return setFieldError(copy.errors.providerRequired);
    if (useAi && !selectedProviderId && providers.length > 0) return setFieldError(copy.errors.providerSelect);
    if (selectedDocumentationLanguages.length === 0) return setFieldError(copy.errors.docLanguagesMin);
    setStatus({ running: true, message: copy.processing });
    setRunSummary(null);
    setProcessingMode(true);
    try {
      const res = await apiFetch(`${API}/process`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          folder: folder.trim(),
          use_ai: useAi,
          provider_config_id: selectedProviderId || null,
          extra_prompt: extraPrompt.trim() || null,
          extraction_engine: "auto",
          ai_context_mode: aiContextMode,
          documentation_languages: selectedDocumentationLanguages,
        }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        setStatus({ running: false, error: err.detail || res.statusText });
        setProcessingMode(false);
        return;
      }
      pollingRef.current = setInterval(async () => {
        const data = await fetchStatus();
        if (data && !data.running && pollingRef.current) {
          clearInterval(pollingRef.current);
          pollingRef.current = null;
          setProcessingMode(false);
        }
      }, 1500);
    } catch (e) {
      setStatus({ running: false, error: String(e) });
      setProcessingMode(false);
    }
  }, [
    folder,
    useAi,
    providers.length,
    selectedProviderId,
    extraPrompt,
    aiContextMode,
    selectedDocumentationLanguages,
    copy,
    fetchStatus,
  ]);

  const providerOptions = [
    { value: "", label: copy.providerDefault },
    ...providers.map((provider) => ({
      value: provider.id,
      label: `${provider.name}${provider.is_default ? copy.providerSuffix : ""}`,
    })),
  ];
  const aiContextOptions = [
    { value: "sample", label: copy.aiContextSample },
    { value: "full", label: copy.aiContextFull },
  ];

  return (
    <Page title={copy.title} subtitle={copy.subtitle}>
      <div className={styles.flowStrip} role="presentation">
        <span className={styles.flowStep}><span className={styles.flowStepNum}>1</span>{copy.step1}</span>
        <FlowArrow />
        <span className={styles.flowStep}><span className={styles.flowStepNum}>2</span>{copy.step2}</span>
        <FlowArrow />
        <span className={styles.flowStep}><span className={styles.flowStepNum}>3</span>{copy.step3}</span>
        <FlowArrow />
        <span className={styles.flowStep}><span className={styles.flowStepNum}>4</span>{copy.step4}</span>
      </div>

      <div className={styles.field}>
        <label htmlFor="folder" className={styles.label}>{copy.folderLabel}</label>
        <div className={styles.folderRow}>
          <input id="folder" type="text" value={folder} onChange={(e) => setFolder(e.target.value)} placeholder={copy.folderPlaceholder} readOnly={canChooseFolder()} className={styles.folderInput} />
          <Button variant="secondary" onClick={onChooseFolder}>{copy.chooseFolder}</Button>
        </div>
      </div>

      <section className={styles.docLangSection} aria-labelledby="doc-langs-heading">
        <h3 id="doc-langs-heading" className={styles.docLangLegend}>
          {copy.docLanguagesLegend}
        </h3>
        <p className={styles.docLangHelp}>{copy.docLanguagesHelp}</p>
        <ul className={styles.docLangList} role="list">
          {LANGUAGE_OPTIONS.map((lang) => (
            <li key={lang} className={styles.docLangListItem}>
              <Checkbox
                id={`doc-lang-${lang}`}
                label={`${LANGUAGE_FLAGS[lang]} ${LANGUAGE_LABELS[lang]}`}
                checked={documentationLangChecked[lang]}
                onChange={(e) => toggleDocumentationLang(lang, e.target.checked)}
              />
            </li>
          ))}
        </ul>
      </section>

      <div className={styles.aiSection}>
        <Checkbox id="use-ai" label={copy.useAi} help={copy.useAiHelp} checked={useAi} onChange={(e) => setUseAi(e.target.checked)} />

        {useAi && (
          <>
            {providers.length === 0 ? (
              <StatusMessage variant="error" role="alert"><p>{copy.noProviders}</p></StatusMessage>
            ) : (
              <div className={styles.aiSelectsRow}>
                <div className={styles.aiSelectCell}>
                  <Select id="provider" label={copy.providerLabel} options={providerOptions} value={selectedProviderId} onChange={(e) => setSelectedProviderId(e.target.value)} />
                </div>
                <div className={styles.aiSelectCell}>
                  <Select id="ai-context-mode" label={copy.aiContextLabel} help={copy.aiContextHelp} options={aiContextOptions} value={aiContextMode} onChange={(e) => setAiContextMode(e.target.value)} />
                </div>
              </div>
            )}
            <Textarea id="extra-prompt" label={copy.extraPromptLabel} placeholder={copy.extraPromptPlaceholder} rows={3} value={extraPrompt} onChange={(e) => setExtraPrompt(e.target.value)} />
          </>
        )}
      </div>

      <div className={styles.actions}>
        <Button
          onClick={startProcess}
          disabled={
            !!status?.running ||
            selectedDocumentationLanguages.length === 0 ||
            (useAi && providers.length === 0) ||
            (useAi && providers.length > 0 && !selectedProviderId)
          }
        >
          {status?.running ? copy.processing : copy.run}
        </Button>
      </div>

      {fieldError && <StatusMessage variant="error" role="alert" aria-live="assertive"><p>{fieldError}</p></StatusMessage>}

      {status && !fieldError && (
        <StatusMessage variant={status.error ? "error" : status.result_path ? "success" : "info"} role="status" aria-live="polite">
          {status.error && <p>{status.error}</p>}
          {status.message && !status.error && !status.result_path && <p>{status.message}</p>}
          {status.result_path && (
            <p>
              {copy.generatedAt} <code>{status.result_path}</code>
              {canOpenFolder() && (
                <>
                  {" "}
                  <button type="button" className={styles.openFolderBtn} onClick={() => status.result_path && openFolder(status.result_path)}>
                    {copy.openFolder}
                  </button>
                </>
              )}
              {" "}
              <button type="button" className={styles.openFolderBtn} onClick={() => navigate("/analysis")}>
                {copy.viewAnalysis}
              </button>
            </p>
          )}
        </StatusMessage>
      )}

      {status?.result_path && !status.running && (
        <section className={styles.timingSummary} aria-live="polite">
          <h3 className={styles.timingSummaryHeading}>{copy.summaryHeading}</h3>
          {runSummary ? (
            <>
              <p className={styles.timingSummaryTotal}>
                {copy.summaryConcluded}{" "}
                <strong>{formatDurationSeconds(runSummary.runDurationSeconds)}</strong>
              </p>
              {runSummary.datasets.length > 0 && (
                <>
                  <p className={styles.timingSummarySection}>{copy.summaryByDashboard}</p>
                  <ul className={styles.timingSummaryList}>
                    {runSummary.datasets.map((dataset) => (
                      <li key={dataset.name} className={styles.timingSummaryItem}>
                        <span className={styles.timingSummaryName}>{dataset.name}</span>
                        <span className={styles.timingSummaryTotalPill}>
                          {formatDurationSeconds(dataset.durationSeconds)}
                        </span>
                        <span className={styles.timingSummaryPhases}>
                          <span className={styles.timingPhase}>
                            {copy.phaseExtraction}: <strong>{formatDurationSeconds(dataset.extractionSeconds)}</strong>
                          </span>
                          <span className={styles.timingPhase}>
                            {copy.phaseAi}: <strong>{formatDurationSeconds(dataset.aiSeconds)}</strong>
                          </span>
                          <span className={styles.timingPhase}>
                            {copy.phaseDoc}: <strong>{formatDurationSeconds(dataset.docSeconds)}</strong>
                          </span>
                        </span>
                      </li>
                    ))}
                  </ul>
                </>
              )}
            </>
          ) : (
            <p className={styles.timingSummaryEmpty}>{copy.summaryNoTimings}</p>
          )}
        </section>
      )}
    </Page>
  );
}
