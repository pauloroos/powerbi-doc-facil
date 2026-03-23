import { useState, useEffect, useCallback } from "react";
import { PbiDesktopHelpContent } from "../components/PbiDesktopHelpContent";
import { Button, Card, Loading, InfoDialog } from "../components/ui";
import { API, apiFetch } from "../api-base";
import { canChooseFile, chooseFile } from "../desktop-api";
import { useI18n } from "../i18n";
import styles from "./Config.module.css";

interface ConfigState {
  cmd: string;
  ssas_dll: string;
  pbi_desktop: string;
  logo_path: string;
  graphviz_bin: string;
}

interface Dep {
  name: string;
  config_key: keyof ConfigState | null;
  path: string;
  found: boolean;
  url: string;
}

export function Config() {
  const { language } = useI18n();
  const copy = {
    "pt-BR": {
      title: "Configurações",
      subtitle: (
        <>
          Caminhos dos executáveis e verificação de dependências. Para usar descrição gerada por IA, configure um
          provedor em Provedores de IA.
          <br />
          Configure o caminho de cada item quando necessário. Abaixo de cada título aparecem o status e o link para
          download ou instalação.
        </>
      ),
      intro:
        "Use os botões de \"Procurar\" ou os links de instalação quando algum item não for encontrado.",
      missingHint: 'Algum item não foi encontrado. Use "Procurar" para selecionar o arquivo ou acesse o link de instalação.',
      browse: "Procurar",
      clear: "Limpar",
      save: "Salvar configuração",
      saved: "Salvo.",
      howToFind: "Como encontrar",
      found: "Encontrado",
      notFound: "Não encontrado",
      download: "Download / Instalação",
      reportLogo: "Logo do relatório",
      reportLogoHelp: "Selecione a imagem que deve ser usada no cabeçalho dos relatórios gerados.",
      imagePlaceholder: "Caminho do arquivo de imagem",
      customLogo: "Logo personalizada configurada",
      noCustomLogo: "Sem logo personalizada",
      logoFallback: "Se este campo ficar vazio, será usado o ícone do aplicativo nos relatórios.",
      pbiHelpTitle: "Como localizar o executável do Power BI Desktop",
      dialogTitles: {
        cmd: "Selecionar dscmd.exe (DAX Studio)",
        ssas_dll: "Selecionar Microsoft.AnalysisServices.dll",
        pbi_desktop: "Selecionar PBIDesktop.exe",
        logo_path: "Selecionar logo do relatório",
        graphviz_bin: "Selecionar pasta bin do Graphviz (dot.exe)",
      } as Record<keyof ConfigState, string>,
    },
    en: {
      title: "Settings",
      subtitle: "Executable paths and dependency check. To use AI-generated descriptions, configure a provider in AI Providers.",
      intro: "Configure each path when needed. Below each title you can find the status and the download or install link.",
      missingHint: 'Some items were not found. Use "Browse" to select the file or open the installation link.',
      browse: "Browse",
      clear: "Clear",
      save: "Save settings",
      saved: "Saved.",
      howToFind: "How to find it",
      found: "Found",
      notFound: "Not found",
      download: "Download / Install",
      reportLogo: "Report logo",
      reportLogoHelp: "Select the image that should be used in the header of generated reports.",
      imagePlaceholder: "Image file path",
      customLogo: "Custom logo configured",
      noCustomLogo: "No custom logo",
      logoFallback: "If this field is empty, the application icon will be used in reports.",
      pbiHelpTitle: "How to locate the Power BI Desktop executable",
      dialogTitles: {
        cmd: "Select dscmd.exe (DAX Studio)",
        ssas_dll: "Select Microsoft.AnalysisServices.dll",
        pbi_desktop: "Select PBIDesktop.exe",
        logo_path: "Select report logo",
        graphviz_bin: "Select Graphviz bin folder (dot.exe)",
      } as Record<keyof ConfigState, string>,
    },
    es: {
      title: "Configuración",
      subtitle: "Rutas de ejecutables y verificación de dependencias. Para usar descripciones generadas por IA, configura un proveedor en Proveedores de IA.",
      intro: "Configura la ruta de cada elemento cuando sea necesario. Debajo de cada título aparecen el estado y el enlace de descarga o instalación.",
      missingHint: 'Algún elemento no fue encontrado. Usa "Buscar" para seleccionar el archivo o accede al enlace de instalación.',
      browse: "Buscar",
      clear: "Limpiar",
      save: "Guardar configuración",
      saved: "Guardado.",
      howToFind: "Cómo encontrarlo",
      found: "Encontrado",
      notFound: "No encontrado",
      download: "Descarga / Instalación",
      reportLogo: "Logo del informe",
      reportLogoHelp: "Selecciona la imagen que debe usarse en el encabezado de los informes generados.",
      imagePlaceholder: "Ruta del archivo de imagen",
      customLogo: "Logo personalizado configurado",
      noCustomLogo: "Sin logo personalizado",
      logoFallback: "Si este campo está vacío, se usará el icono de la aplicación en los informes.",
      pbiHelpTitle: "Cómo localizar el ejecutable de Power BI Desktop",
      dialogTitles: {
        cmd: "Seleccionar dscmd.exe (DAX Studio)",
        ssas_dll: "Seleccionar Microsoft.AnalysisServices.dll",
        pbi_desktop: "Seleccionar PBIDesktop.exe",
        logo_path: "Seleccionar logo del informe",
        graphviz_bin: "Seleccionar carpeta bin de Graphviz (dot.exe)",
      } as Record<keyof ConfigState, string>,
    },
  }[language];

  const [config, setConfig] = useState<ConfigState>({
    cmd: "",
    ssas_dll: "",
    pbi_desktop: "",
    logo_path: "",
    graphviz_bin: "",
  });
  const [deps, setDeps] = useState<Dep[]>([]);
  const [loading, setLoading] = useState(true);
  const [saved, setSaved] = useState(false);
  const [pbiHelpOpen, setPbiHelpOpen] = useState(false);

  const loadDeps = useCallback(() => {
    apiFetch(`${API}/dependencies`).then((r) => r.json()).then((data) => setDeps(data.dependencies || [])).catch(() => setDeps([]));
  }, []);

  useEffect(() => {
    Promise.all([apiFetch(`${API}/config`).then((r) => r.json()), apiFetch(`${API}/dependencies`).then((r) => r.json())])
      .then(([configData, depsData]) => {
        setConfig({
          cmd: configData.cmd ?? "",
          ssas_dll: configData.ssas_dll ?? "",
          pbi_desktop: configData.pbi_desktop ?? "",
          logo_path: configData.logo_path ?? "",
          graphviz_bin: configData.graphviz_bin ?? "",
        });
        setDeps(depsData.dependencies || []);
      })
      .finally(() => setLoading(false));
  }, []);

  const setPath = useCallback((key: keyof ConfigState, value: string) => setConfig((current) => ({ ...current, [key]: value })), []);

  const save = async () => {
    setSaved(false);
    const res = await apiFetch(`${API}/config`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(config) });
    if (res.ok) {
      setSaved(true);
      loadDeps();
      setTimeout(() => setSaved(false), 2000);
    }
  };

  if (loading) return <Loading />;

  const hasFilePicker = canChooseFile();
  const hasMissing = deps.some((item) => !item.found);

  return (
    <div className={styles.configPage}>
      <section className={styles.section}>
        <div className={styles.pageHeader}>
          <div className={styles.titleRow}>
            <h1 className={styles.pageTitle}>{copy.title}</h1>
            <div className={styles.actions}>
              <Button onClick={save}>{copy.save}</Button>
              {saved && <span className={styles.saved}>{copy.saved}</span>}
            </div>
          </div>
          {copy.subtitle != null && <div className={styles.pageSubtitle}>{copy.subtitle}</div>}
          <p className={styles.sectionHelp}>{copy.intro}</p>
          {hasMissing && (
            <p className={styles.missingHint} role="status">
              {copy.missingHint}
            </p>
          )}
        </div>

        <ul className={styles.list} role="list">
          {deps.map((dep) => (
            <li key={dep.name}>
              <Card>
                <div className={styles.depItem}>
                  <div className={styles.depName}>{dep.name}</div>
                  {dep.config_key != null ? (
                    <div className={styles.pathInputRow}>
                      <input
                        id={dep.config_key}
                        type="text"
                        value={config[dep.config_key]}
                        onChange={(e) => setPath(dep.config_key!, e.target.value)}
                        placeholder={dep.path || dep.name}
                        className={styles.pathInput}
                        aria-label={dep.name}
                      />
                      {dep.config_key === "pbi_desktop" && (
                        <Button type="button" variant="secondary" size="small" className={styles.browseBtn} onClick={() => setPbiHelpOpen(true)}>
                          {copy.howToFind}
                        </Button>
                      )}
                      {hasFilePicker && (
                        <Button
                          type="button"
                          variant="secondary"
                          size="small"
                          className={styles.browseBtn}
                          onClick={async () => {
                            const picked = await chooseFile(copy.dialogTitles[dep.config_key!]);
                            if (!picked) return;
                            if (dep.config_key === "graphviz_bin") {
                              // Se o usuário selecionar o dot.exe, salvamos a pasta bin.
                              const normalized = picked.replace(/\\/g, "/");
                              const parts = normalized.split("/");
                              if (parts.length > 1) {
                                parts.pop();
                                const folder = parts.join("/");
                                setPath("graphviz_bin", folder);
                                return;
                              }
                            }
                            setPath(dep.config_key!, picked);
                          }}
                        >
                          {copy.browse}
                        </Button>
                      )}
                    </div>
                  ) : (
                    <div className={styles.pathReadOnly}>{dep.path}</div>
                  )}
                  <div className={styles.depMeta}>
                    <span className={dep.found ? styles.ok : styles.missing}>{dep.found ? copy.found : copy.notFound}</span>
                    <a href={dep.url} target="_blank" rel="noopener noreferrer" className={styles.link}>{copy.download}</a>
                  </div>
                </div>
              </Card>
            </li>
          ))}
        </ul>

        <Card className={styles.logoCard}>
          <div className={styles.depItem}>
            <div className={styles.depName}>{copy.reportLogo}</div>
            <p className={styles.fieldHelp}>{copy.reportLogoHelp}</p>
            <div className={styles.pathInputRow}>
              <input
                id="logo_path"
                type="text"
                value={config.logo_path}
                onChange={(e) => setPath("logo_path", e.target.value)}
                placeholder={copy.imagePlaceholder}
                className={styles.pathInput}
                aria-label={copy.reportLogo}
              />
              {hasFilePicker && (
                <Button type="button" variant="secondary" size="small" className={styles.browseBtn} onClick={async () => {
                  const path = await chooseFile(copy.dialogTitles.logo_path);
                  if (path) setPath("logo_path", path);
                }}>
                  {copy.browse}
                </Button>
              )}
              {config.logo_path && <Button type="button" variant="secondary" size="small" onClick={() => setPath("logo_path", "")}>{copy.clear}</Button>}
            </div>
            <div className={styles.depMeta}>
              <span className={config.logo_path ? styles.ok : styles.pathHint}>{config.logo_path ? copy.customLogo : copy.noCustomLogo}</span>
              <span className={styles.pathHint}>{copy.logoFallback}</span>
            </div>
          </div>
        </Card>

        <InfoDialog open={pbiHelpOpen} title={copy.pbiHelpTitle} onClose={() => setPbiHelpOpen(false)} wide>
          <PbiDesktopHelpContent language={language} />
        </InfoDialog>
      </section>
    </div>
  );
}
