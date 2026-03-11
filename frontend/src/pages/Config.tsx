import { useState, useEffect } from "react";
import styles from "./Config.module.css";

const API = "/api";

interface ConfigState {
  cmd: string;
  ssas_dll: string;
  pbi_desktop: string;
  api_key: string;
}

export function Config() {
  const [config, setConfig] = useState<ConfigState>({
    cmd: "",
    ssas_dll: "",
    pbi_desktop: "",
    api_key: "",
  });
  const [loading, setLoading] = useState(true);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    fetch(`${API}/config`)
      .then((r) => r.json())
      .then((data) => setConfig(data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const save = async () => {
    setSaved(false);
    try {
      const res = await fetch(`${API}/config`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      });
      if (res.ok) setSaved(true);
    } catch (e) {
      console.error(e);
    }
  };

  if (loading) return <p>Carregando...</p>;

  return (
    <div className={styles.page}>
      <h1 className={styles.title}>Configurações</h1>
      <p className={styles.subtitle}>
        Caminhos dos executáveis e chave de API para geração de documentação.
      </p>

      <div className={styles.field}>
        <label htmlFor="cmd">DAX Studio CLI (dscmd.exe)</label>
        <input
          id="cmd"
          type="text"
          value={config.cmd}
          onChange={(e) => setConfig((c) => ({ ...c, cmd: e.target.value }))}
          placeholder="C:\Program Files\DAX Studio\dscmd.exe"
        />
      </div>

      <div className={styles.field}>
        <label htmlFor="ssas_dll">Analysis Services DLL</label>
        <input
          id="ssas_dll"
          type="text"
          value={config.ssas_dll}
          onChange={(e) => setConfig((c) => ({ ...c, ssas_dll: e.target.value }))}
          placeholder="C:\Program Files\DAX Studio\bin\Microsoft.AnalysisServices.dll"
        />
      </div>

      <div className={styles.field}>
        <label htmlFor="pbi_desktop">Power BI Desktop (PBIDesktop.exe)</label>
        <input
          id="pbi_desktop"
          type="text"
          value={config.pbi_desktop}
          onChange={(e) => setConfig((c) => ({ ...c, pbi_desktop: e.target.value }))}
          placeholder="Caminho para PBIDesktop.exe"
        />
      </div>

      <div className={styles.field}>
        <label htmlFor="api_key">Chave de API (Gemini ou outro provedor)</label>
        <input
          id="api_key"
          type="password"
          value={config.api_key}
          onChange={(e) => setConfig((c) => ({ ...c, api_key: e.target.value }))}
          placeholder="Sua chave de API"
          autoComplete="off"
        />
        <a
          href="https://aistudio.google.com/app/apikey"
          target="_blank"
          rel="noopener noreferrer"
          className={styles.link}
        >
          Obter chave Gemini
        </a>
      </div>

      <div className={styles.actions}>
        <button type="button" onClick={save} className={styles.btnPrimary}>
          Salvar configuração
        </button>
        {saved && <span className={styles.saved}>Salvo.</span>}
      </div>
    </div>
  );
}
