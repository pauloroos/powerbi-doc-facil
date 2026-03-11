import { useState, useCallback, useEffect, useRef } from "react";
import styles from "./Home.module.css";

const API = "/api";

interface ProviderItem {
  id: string;
  name: string;
  provider_type: string;
  is_default: boolean;
}

export function Home() {
  const [folder, setFolder] = useState("");
  const [useAi, setUseAi] = useState(true);
  const [providers, setProviders] = useState<ProviderItem[]>([]);
  const [selectedProviderId, setSelectedProviderId] = useState<string>("");
  const [extraPrompt, setExtraPrompt] = useState("");
  const [status, setStatus] = useState<{ running: boolean; message?: string; error?: string; result_path?: string } | null>(null);
  const pollingRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    fetch(`${API}/providers`)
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

  const chooseFolder = useCallback(async () => {
    if (window.pywebview?.api?.choose_folder) {
      try {
        const path = await window.pywebview.api.choose_folder();
        if (path) setFolder(path);
      } catch (e) {
        console.error(e);
      }
    }
  }, []);

  const fetchStatus = useCallback(async () => {
    try {
      const r = await fetch(`${API}/process/status`);
      const data = await r.json();
      setStatus(data);
      return data;
    } catch (e) {
      setStatus({ running: false, error: "Falha ao obter status" });
      return null;
    }
  }, []);

  useEffect(() => {
    return () => {
      if (pollingRef.current) clearInterval(pollingRef.current);
    };
  }, []);

  const startProcess = useCallback(async () => {
    if (!folder.trim()) {
      alert("Selecione uma pasta que contenha arquivos .pbix");
      return;
    }
    setStatus({ running: true, message: "Iniciando..." });
    try {
      const res = await fetch(`${API}/process`, {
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
        return;
      }
      pollingRef.current = setInterval(async () => {
        const data = await fetchStatus();
        if (data && !data.running && pollingRef.current) {
          clearInterval(pollingRef.current);
          pollingRef.current = null;
        }
      }, 1500);
    } catch (e) {
      setStatus({ running: false, error: String(e) });
    }
  }, [folder, useAi, selectedProviderId, extraPrompt, fetchStatus]);

  return (
    <div className={styles.page}>
      <h1 className={styles.title}>Gerar documentação</h1>
      <p className={styles.subtitle}>
        Selecione a pasta que contém os arquivos <strong>.pbix</strong> para gerar a documentação técnica do modelo semântico.
      </p>

      <div className={styles.field}>
        <label htmlFor="folder">Pasta com arquivos PBIX</label>
        <div className={styles.folderRow}>
          <input
            id="folder"
            type="text"
            value={folder}
            onChange={(e) => setFolder(e.target.value)}
            placeholder="Caminho da pasta ou use o botão para selecionar"
            readOnly={!!window.pywebview?.api?.choose_folder}
            aria-describedby="folder-help"
          />
          <button type="button" onClick={chooseFolder} className={styles.btnSecondary}>
            Escolher pasta
          </button>
        </div>
        <span id="folder-help" className={styles.help}>
          No aplicativo instalado, use &quot;Escolher pasta&quot; para abrir o seletor do Windows.
        </span>
      </div>

      <div className={styles.field}>
        <label className={styles.checkLabel}>
          <input
            type="checkbox"
            checked={useAi}
            onChange={(e) => setUseAi(e.target.checked)}
            aria-describedby="ai-help"
          />
          Incluir descrição gerada por IA (Overview)
        </label>
        <span id="ai-help" className={styles.help}>
          Desmarque para gerar apenas metadados (tabelas, diagrama), sem chamada à API de IA.
        </span>
      </div>

      {useAi && (
        <>
          <div className={styles.field}>
            <label htmlFor="provider">Provedor de IA</label>
            <select
              id="provider"
              value={selectedProviderId}
              onChange={(e) => setSelectedProviderId(e.target.value)}
              className={styles.select}
            >
              <option value="">Padrão (configuração marcada como padrão)</option>
              {providers.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} {p.is_default ? "(padrão)" : ""}
                </option>
              ))}
            </select>
          </div>
          <div className={styles.field}>
            <label htmlFor="extra-prompt">Instruções ou comentários adicionais (opcional)</label>
            <textarea
              id="extra-prompt"
              value={extraPrompt}
              onChange={(e) => setExtraPrompt(e.target.value)}
              placeholder="Texto extra a ser enviado junto com o prompt para a IA..."
              rows={3}
              className={styles.textarea}
            />
          </div>
        </>
      )}

      <div className={styles.actions}>
        <button
          type="button"
          onClick={startProcess}
          disabled={status?.running}
          className={styles.btnPrimary}
        >
          {status?.running ? "Processando…" : "Gerar relatório"}
        </button>
      </div>

      {status && (
        <div
          className={styles.status}
          role="status"
          aria-live="polite"
        >
          {status.error && <p className={styles.error}>{status.error}</p>}
          {status.message && !status.error && <p>{status.message}</p>}
          {status.result_path && (
            <p className={styles.success}>
              Documentação gerada em: <code>{status.result_path}</code>
            </p>
          )}
        </div>
      )}
    </div>
  );
}
