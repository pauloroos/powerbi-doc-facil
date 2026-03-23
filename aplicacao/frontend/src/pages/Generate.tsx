import { useState, useCallback, useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { Page, Button, Select, Textarea, Checkbox, StatusMessage } from "../components/ui";
import { API, apiFetch } from "../api-base";
import { canChooseFolder, canOpenFolder, chooseFolder, openFolder, setProcessingMode } from "../desktop-api";
import { useI18n } from "../i18n";
import styles from "./Generate.module.css";

interface DependencyItem {
  name: string;
  path: string;
  found: boolean;
  url: string;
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
}

export function Generate() {
  const { language } = useI18n();
  const copy = {
    "pt-BR": {
      title: "Gerar Doc",
      subtitle: "Selecione a pasta com arquivos .pbix para gerar a documentação técnica do modelo. É possível gerar metadados e diagrama sem IA; para incluir descrição gerada por IA, configure um provedor em Provedores de IA e marque a opção abaixo.",
      step1: "Selecione a pasta",
      step2: "Escolha IA (opcional)",
      step3: "Documento pronto",
      folderLabel: "Pasta com arquivos PBIX",
      folderPlaceholder: "Caminho da pasta ou use o botão para selecionar",
      chooseFolder: "Escolher pasta",
      folderHelp: 'No aplicativo instalado, use "Escolher pasta" para abrir o seletor do Windows.',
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
      errors: {
        folder: "Selecione uma pasta que contenha arquivos .pbix",
        providerRequired: "Para usar IA é obrigatório configurar um provedor em Provedores de IA.",
        providerSelect: "Selecione um provedor de IA ou desmarque a opção de usar IA.",
        status: "Falha ao obter status",
      },
      configAlertTitle: "Configuração incompleta",
      configAlertBody:
        "Para gerar a documentação, estes componentes precisam estar acessíveis. Ajuste os caminhos em Configurações (ou instale o software indicado).",
      openConfig: "Abrir Configurações",
      runBlockedByDeps: "Corrija a configuração nas dependências antes de gerar.",
    },
    en: {
      title: "Generate Doc",
      subtitle: "Select the folder containing .pbix files to generate the model technical documentation. You can generate metadata and diagram without AI; to include an AI-generated description, configure a provider in AI Providers and enable the option below.",
      step1: "Select folder",
      step2: "Choose AI (optional)",
      step3: "Document ready",
      folderLabel: "Folder with PBIX files",
      folderPlaceholder: "Folder path or use the button to select it",
      chooseFolder: "Choose folder",
      folderHelp: 'In the installed app, use "Choose folder" to open the Windows folder picker.',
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
      errors: {
        folder: "Select a folder containing .pbix files",
        providerRequired: "To use AI you must configure a provider in AI Providers.",
        providerSelect: "Select an AI provider or disable the AI option.",
        status: "Failed to fetch status",
      },
      configAlertTitle: "Incomplete configuration",
      configAlertBody:
        "To generate documentation, the following must be available. Fix the paths in Settings (or install the linked software).",
      openConfig: "Open Settings",
      runBlockedByDeps: "Fix dependency configuration in Settings before generating.",
    },
    es: {
      title: "Generar Doc",
      subtitle: "Selecciona la carpeta con archivos .pbix para generar la documentación técnica del modelo. Es posible generar metadatos y diagrama sin IA; para incluir una descripción generada por IA, configura un proveedor en Proveedores de IA y activa la opción abajo.",
      step1: "Selecciona la carpeta",
      step2: "Elige IA (opcional)",
      step3: "Documento listo",
      folderLabel: "Carpeta con archivos PBIX",
      folderPlaceholder: "Ruta de la carpeta o usa el botón para seleccionarla",
      chooseFolder: "Elegir carpeta",
      folderHelp: 'En la aplicación instalada, usa "Elegir carpeta" para abrir el selector de carpetas de Windows.',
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
      errors: {
        folder: "Selecciona una carpeta que contenga archivos .pbix",
        providerRequired: "Para usar IA es obligatorio configurar un proveedor en Proveedores de IA.",
        providerSelect: "Selecciona un proveedor de IA o desactiva la opción de usar IA.",
        status: "No se pudo obtener el estado",
      },
      configAlertTitle: "Configuración incompleta",
      configAlertBody:
        "Para generar la documentación, estos componentes deben estar accesibles. Ajusta las rutas en Configuración (o instala el software indicado).",
      openConfig: "Abrir Configuración",
      runBlockedByDeps: "Corrige la configuración de dependencias antes de generar.",
    },
  }[language];

  const navigate = useNavigate();
  const [folder, setFolder] = useState("");
  const [useAi, setUseAi] = useState(true);
  const [providers, setProviders] = useState<ProviderItem[]>([]);
  const [selectedProviderId, setSelectedProviderId] = useState<string>("");
  const [extraPrompt, setExtraPrompt] = useState("");
  const [fieldError, setFieldError] = useState<string | null>(null);
  const [status, setStatus] = useState<{ running: boolean; message?: string; error?: string; result_path?: string } | null>(null);
  const pollingRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const [dependencyIssues, setDependencyIssues] = useState<DependencyItem[]>([]);

  const refreshDependencyIssues = useCallback(() => {
    apiFetch(`${API}/dependencies`)
      .then((r) => r.json())
      .then((data) => {
        const list: DependencyItem[] = data.dependencies || [];
        setDependencyIssues(list.filter((d) => !d.found));
      })
      .catch(() => setDependencyIssues([]));
  }, []);

  useEffect(() => {
    refreshDependencyIssues();
  }, [refreshDependencyIssues]);

  useEffect(() => {
    const onVisible = () => {
      if (document.visibilityState === "visible") refreshDependencyIssues();
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => document.removeEventListener("visibilitychange", onVisible);
  }, [refreshDependencyIssues]);

  useEffect(() => {
    apiFetch(`${API}/providers`)
      .then((r) => r.json())
      .then((data) => {
        const list = data.providers || [];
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
    setStatus({ running: true, message: copy.processing });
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
  }, [folder, useAi, providers.length, selectedProviderId, extraPrompt, copy, fetchStatus]);

  const providerOptions = [
    { value: "", label: copy.providerDefault },
    ...providers.map((provider) => ({
      value: provider.id,
      label: `${provider.name}${provider.is_default ? copy.providerSuffix : ""}`,
    })),
  ];

  return (
    <Page title={copy.title} subtitle={copy.subtitle}>
      {dependencyIssues.length > 0 && (
        <div className={styles.configAlert} role="alert" aria-live="polite">
          <div className={styles.configAlertHeader}>
            <span className={styles.configAlertIcon} aria-hidden>
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
                <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
                <line x1="12" y1="9" x2="12" y2="13" />
                <line x1="12" y1="17" x2="12.01" y2="17" />
              </svg>
            </span>
            <div>
              <p className={styles.configAlertTitle}>{copy.configAlertTitle}</p>
              <p className={styles.configAlertIntro}>{copy.configAlertBody}</p>
            </div>
          </div>
          <ul className={styles.configAlertList}>
            {dependencyIssues.map((dep) => (
              <li key={dep.name}>
                <strong>{dep.name}</strong>
                {dep.path ? (
                  <span className={styles.configAlertPath} title={dep.path}>
                    {" "}
                    — {dep.path.length > 80 ? `${dep.path.slice(0, 77)}…` : dep.path}
                  </span>
                ) : null}
              </li>
            ))}
          </ul>
          <div className={styles.configAlertActions}>
            <Button type="button" variant="secondary" onClick={() => navigate("/config")}>
              {copy.openConfig}
            </Button>
          </div>
        </div>
      )}

      <div className={styles.flowStrip} role="presentation">
        <span className={styles.flowStep}><span className={styles.flowStepNum}>1</span>{copy.step1}</span>
        <FlowArrow />
        <span className={styles.flowStep}><span className={styles.flowStepNum}>2</span>{copy.step2}</span>
        <FlowArrow />
        <span className={styles.flowStep}><span className={styles.flowStepNum}>3</span>{copy.step3}</span>
      </div>

      <div className={styles.field}>
        <label htmlFor="folder" className={styles.label}>{copy.folderLabel}</label>
        <div className={styles.folderRow}>
          <input id="folder" type="text" value={folder} onChange={(e) => setFolder(e.target.value)} placeholder={copy.folderPlaceholder} readOnly={canChooseFolder()} aria-describedby="folder-help" className={styles.folderInput} />
          <Button variant="secondary" onClick={onChooseFolder}>{copy.chooseFolder}</Button>
        </div>
        <span id="folder-help" className={styles.help}>{copy.folderHelp}</span>
      </div>

      <Checkbox id="use-ai" label={copy.useAi} help={copy.useAiHelp} checked={useAi} onChange={(e) => setUseAi(e.target.checked)} />

      {useAi && (
        <>
          {providers.length === 0 ? (
            <StatusMessage variant="error" role="alert"><p>{copy.noProviders}</p></StatusMessage>
          ) : (
            <Select id="provider" label={copy.providerLabel} options={providerOptions} value={selectedProviderId} onChange={(e) => setSelectedProviderId(e.target.value)} className={styles.providerSelect} />
          )}
          <Textarea id="extra-prompt" label={copy.extraPromptLabel} placeholder={copy.extraPromptPlaceholder} rows={3} value={extraPrompt} onChange={(e) => setExtraPrompt(e.target.value)} />
        </>
      )}

      <div className={styles.actions}>
        <Button
          onClick={startProcess}
          title={dependencyIssues.length > 0 ? copy.runBlockedByDeps : undefined}
          disabled={
            !!status?.running ||
            dependencyIssues.length > 0 ||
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
            </p>
          )}
        </StatusMessage>
      )}
    </Page>
  );
}
