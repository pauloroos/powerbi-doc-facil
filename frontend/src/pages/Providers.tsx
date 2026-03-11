import { useState, useEffect, useCallback } from "react";
import styles from "./Providers.module.css";

const API = "/api";

export interface ProviderConfig {
  id: string;
  provider_type: string;
  name: string;
  is_default: boolean;
  api_key?: string;
  base_url?: string;
  model_id?: string;
  default_prompt?: string;
}

const PROVIDER_LABELS: Record<string, string> = {
  google: "Google (Gemini)",
  openai: "OpenAI",
  claude: "Claude (Anthropic)",
  openrouter: "OpenRouter",
  local: "LLM local (Ollama/LM Studio)",
};

const INIT: Partial<ProviderConfig> = {
  provider_type: "google",
  name: "",
  is_default: false,
  api_key: "",
  model_id: "",
  base_url: "",
  default_prompt: "",
};

export function Providers() {
  const [list, setList] = useState<ProviderConfig[]>([]);
  const [loading, setLoading] = useState(true);
  const [saved, setSaved] = useState(false);
  const [form, setForm] = useState<Partial<ProviderConfig>>(INIT);
  const [showForm, setShowForm] = useState(false);

  const load = useCallback(async () => {
    try {
      const r = await fetch(`${API}/providers`);
      const data = await r.json();
      setList(data.providers || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const setDefault = async (id: string) => {
    const next = list.map((p) => ({ ...p, is_default: p.id === id }));
    try {
      await fetch(`${API}/providers`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ providers: next }),
      });
      setList(next);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch (e) {
      console.error(e);
    }
  };

  const remove = async (id: string) => {
    if (!confirm("Remover esta configuração?")) return;
    const next = list.filter((p) => p.id !== id);
    try {
      await fetch(`${API}/providers`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ providers: next }),
      });
      setList(next);
    } catch (e) {
      console.error(e);
    }
  };

  const addProvider = async () => {
    if (!form.name?.trim()) {
      alert("Informe um nome para a configuração.");
      return;
    }
    const newItem: ProviderConfig = {
      id: "",
      provider_type: form.provider_type || "google",
      name: form.name.trim(),
      is_default: form.is_default ?? false,
      api_key: form.api_key?.trim() || undefined,
      base_url: form.base_url?.trim() || undefined,
      model_id: form.model_id?.trim() || undefined,
      default_prompt: form.default_prompt?.trim() || undefined,
    };
    const next = [...list, newItem as ProviderConfig];
    try {
      const res = await fetch(`${API}/providers`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ providers: next }),
      });
      const data = await res.json();
      if (data.providers) setList(data.providers);
      setForm(INIT);
      setShowForm(false);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch (e) {
      console.error(e);
    }
  };

  if (loading) return <p>Carregando...</p>;

  return (
    <div className={styles.page}>
      <h1 className={styles.title}>Provedores de IA</h1>
      <p className={styles.subtitle}>
        Configure um ou mais provedores para gerar a descrição do modelo. Você pode marcar um como padrão e escolher qual usar na tela de geração.
      </p>
      {saved && <p className={styles.saved}>Configurações salvas.</p>}

      <ul className={styles.list} role="list">
        {list.map((p) => (
          <li key={p.id} className={styles.item}>
            <div className={styles.itemHead}>
              <span className={styles.name}>{p.name}</span>
              <span className={styles.type}>{PROVIDER_LABELS[p.provider_type] || p.provider_type}</span>
              {p.is_default && <span className={styles.badge}>Padrão</span>}
            </div>
            <div className={styles.itemActions}>
              {!p.is_default && (
                <button type="button" onClick={() => setDefault(p.id)} className={styles.btnSmall}>
                  Definir como padrão
                </button>
              )}
              <button type="button" onClick={() => remove(p.id)} className={styles.btnSmallDanger}>
                Remover
              </button>
            </div>
          </li>
        ))}
      </ul>

      {list.length === 0 && !showForm && (
        <p className={styles.empty}>
          Nenhum provedor configurado. Use a chave de API na aba <strong>Configurações</strong> para o Gemini (comportamento clássico) ou adicione um provedor abaixo.
        </p>
      )}

      {!showForm ? (
        <button type="button" onClick={() => setShowForm(true)} className={styles.btnPrimary}>
          Adicionar provedor
        </button>
      ) : (
        <div className={styles.form}>
          <h2 className={styles.formTitle}>Novo provedor</h2>
          <div className={styles.field}>
            <label htmlFor="p-name">Nome (ex.: Gemini produção)</label>
            <input
              id="p-name"
              value={form.name || ""}
              onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
              placeholder="Nome da configuração"
            />
          </div>
          <div className={styles.field}>
            <label htmlFor="p-type">Provedor</label>
            <select
              id="p-type"
              value={form.provider_type || "google"}
              onChange={(e) => setForm((f) => ({ ...f, provider_type: e.target.value }))}
            >
              {Object.entries(PROVIDER_LABELS).map(([k, v]) => (
                <option key={k} value={k}>{v}</option>
              ))}
            </select>
          </div>
          {form.provider_type === "local" && (
            <div className={styles.field}>
              <label htmlFor="p-baseurl">URL base (LLM local)</label>
              <input
                id="p-baseurl"
                value={form.base_url || ""}
                onChange={(e) => setForm((f) => ({ ...f, base_url: e.target.value }))}
                placeholder="http://localhost:11434/v1"
              />
            </div>
          )}
          {form.provider_type !== "local" && (
            <div className={styles.field}>
              <label htmlFor="p-apikey">Chave de API</label>
              <input
                id="p-apikey"
                type="password"
                value={form.api_key || ""}
                onChange={(e) => setForm((f) => ({ ...f, api_key: e.target.value }))}
                placeholder="API Key"
              />
            </div>
          )}
          <div className={styles.field}>
            <label htmlFor="p-model">Modelo (opcional)</label>
            <input
              id="p-model"
              value={form.model_id || ""}
              onChange={(e) => setForm((f) => ({ ...f, model_id: e.target.value }))}
              placeholder="gemini-1.5-flash, gpt-4o-mini, etc."
            />
          </div>
          <div className={styles.field}>
            <label htmlFor="p-prompt">Prompt padrão (opcional)</label>
            <textarea
              id="p-prompt"
              value={form.default_prompt || ""}
              onChange={(e) => setForm((f) => ({ ...f, default_prompt: e.target.value }))}
              placeholder="Texto base do prompt para esta configuração..."
              rows={3}
            />
          </div>
          <div className={styles.field}>
            <label className={styles.checkLabel}>
              <input
                type="checkbox"
                checked={form.is_default ?? false}
                onChange={(e) => setForm((f) => ({ ...f, is_default: e.target.checked }))}
              />
              Definir como padrão
            </label>
          </div>
          <div className={styles.formActions}>
            <button type="button" onClick={addProvider} className={styles.btnPrimary}>
              Salvar
            </button>
            <button type="button" onClick={() => { setShowForm(false); setForm(INIT); }} className={styles.btnSecondary}>
              Cancelar
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
