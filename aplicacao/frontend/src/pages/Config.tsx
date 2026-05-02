import { useEffect, useState } from "react";
import { Button, Card, Loading, StatusMessage } from "../components/ui";
import { API, apiFetch } from "../api-base";
import { canChooseFile, canChooseFolder, chooseFile, chooseFolder } from "../desktop-api";
import { useI18n } from "../i18n";
import styles from "./Config.module.css";

interface ConfigState {
  logo_path: string;
  default_output_dir: string;
}

export function Config() {
  const { language } = useI18n();
  const copy = {
    "pt-BR": {
      title: "Configurações",
      subtitle: "Personalize a documentação gerada e defina onde os resultados serão salvos. O aplicativo lê os arquivos .pbix diretamente; não é preciso configurar o caminho do Power BI Desktop.",
      intro: "As opções abaixo ficam salvas neste computador e são aplicadas nas próximas gerações.",
      browse: "Procurar",
      chooseFolder: "Escolher pasta",
      clear: "Limpar",
      save: "Salvar configuração",
      saved: "Salvo.",
      reportLogo: "Logo do relatório",
      reportLogoHelp: "Selecione uma imagem para o cabeçalho dos relatórios. O app salva uma cópia local para manter a logo disponível mesmo se o arquivo original mudar de lugar.",
      imagePlaceholder: "Nenhuma logo personalizada",
      customLogo: "Logo personalizada configurada",
      noCustomLogo: "Sem logo personalizada",
      logoFallback: "Se não houver logo personalizada, será usado o ícone padrão do aplicativo.",
      logoPreviewAlt: "Prévia da logo do relatório",
      exportFolder: "Local padrão de exportação",
      exportFolderHelp: "Quando informado, cada PBIX será salvo em uma pasta própria com nome do arquivo e data/hora. Se ficar vazio, o app usa a pasta Resultado ao lado do PBIX.",
      exportPlaceholder: "Modo padrão: pasta Resultado no local do PBIX",
      logoUploadError: "Não foi possível salvar a logo.",
      configError: "Não foi possível carregar as configurações.",
      dialogLogo: "Selecionar logo do relatório",
    },
    en: {
      title: "Settings",
      subtitle: "Customize the generated documentation and define where results are saved. The app reads .pbix files directly—you do not need to set a Power BI Desktop install path.",
      intro: "The options below are saved on this computer and applied to future generations.",
      browse: "Browse",
      chooseFolder: "Choose folder",
      clear: "Clear",
      save: "Save settings",
      saved: "Saved.",
      reportLogo: "Report logo",
      reportLogoHelp: "Select an image for the report header. The app stores a local copy so the logo remains available even if the original file moves.",
      imagePlaceholder: "No custom logo",
      customLogo: "Custom logo configured",
      noCustomLogo: "No custom logo",
      logoFallback: "If no custom logo is set, the app default icon will be used.",
      logoPreviewAlt: "Report logo preview",
      exportFolder: "Default export location",
      exportFolderHelp: "When set, each PBIX is saved in its own folder named with the file and date/time. If empty, the app uses the Result folder next to the PBIX.",
      exportPlaceholder: "Default mode: Result folder next to the PBIX",
      logoUploadError: "Could not save the logo.",
      configError: "Could not load settings.",
      dialogLogo: "Select report logo",
    },
    es: {
      title: "Configuración",
      subtitle: "Personaliza la documentación generada y define dónde se guardarán los resultados. La aplicación lee los archivos .pbix directamente; no hace falta configurar la ruta de Power BI Desktop.",
      intro: "Las opciones de abajo quedan guardadas en este computador y se aplican en las próximas generaciones.",
      browse: "Buscar",
      chooseFolder: "Elegir carpeta",
      clear: "Limpiar",
      save: "Guardar configuración",
      saved: "Guardado.",
      reportLogo: "Logo del informe",
      reportLogoHelp: "Selecciona una imagen para el encabezado de los informes. La app guarda una copia local para mantener el logo disponible aunque el archivo original cambie de lugar.",
      imagePlaceholder: "Sin logo personalizado",
      customLogo: "Logo personalizado configurado",
      noCustomLogo: "Sin logo personalizado",
      logoFallback: "Si no hay logo personalizado, se usará el ícono predeterminado de la aplicación.",
      logoPreviewAlt: "Vista previa del logo del informe",
      exportFolder: "Ubicación predeterminada de exportación",
      exportFolderHelp: "Cuando se informa, cada PBIX se guarda en una carpeta propia con nombre del archivo y fecha/hora. Si está vacío, la app usa la carpeta Resultado junto al PBIX.",
      exportPlaceholder: "Modo predeterminado: carpeta Resultado junto al PBIX",
      logoUploadError: "No fue posible guardar el logo.",
      configError: "No fue posible cargar la configuración.",
      dialogLogo: "Seleccionar logo del informe",
    },
  }[language];

  const [config, setConfig] = useState<ConfigState>({ logo_path: "", default_output_dir: "" });
  const [loading, setLoading] = useState(true);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [logoPreview, setLogoPreview] = useState<string>("");
  const [logoVersion, setLogoVersion] = useState(0);

  useEffect(() => {
    let cancelled = false;
    apiFetch(`${API}/config`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(r.statusText))))
      .then((data) => {
        if (cancelled) return;
        setConfig({
          logo_path: data.logo_path ?? "",
          default_output_dir: data.default_output_dir ?? "",
        });
      })
      .catch(() => !cancelled && setError(copy.configError))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [copy.configError]);

  useEffect(() => {
    let objectUrl = "";
    if (!config.logo_path) {
      setLogoPreview("");
      return;
    }
    apiFetch(`${API}/config/logo-preview?version=${logoVersion}`)
      .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(r.statusText))))
      .then((blob) => {
        objectUrl = URL.createObjectURL(blob);
        setLogoPreview(objectUrl);
      })
      .catch(() => setLogoPreview(""));
    return () => {
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [config.logo_path, logoVersion]);

  const setPath = (key: keyof ConfigState, value: string) => {
    setConfig((current) => ({ ...current, [key]: value }));
  };

  const save = async () => {
    setSaved(false);
    setError(null);
    const res = await apiFetch(`${API}/config`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(config),
    });
    if (res.ok) {
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    }
  };

  const uploadLogo = async () => {
    const picked = await chooseFile(copy.dialogLogo);
    if (!picked) return;
    setError(null);
    const res = await apiFetch(`${API}/config/logo`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source_path: picked }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      setError(data.detail || copy.logoUploadError);
      return;
    }
    setConfig((current) => ({ ...current, logo_path: data.logo_path || "" }));
    setLogoVersion((current) => current + 1);
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  const clearLogo = async () => {
    await apiFetch(`${API}/config/logo`, { method: "DELETE" });
    setConfig((current) => ({ ...current, logo_path: "" }));
    setLogoPreview("");
  };

  const pickExportFolder = async () => {
    const path = await chooseFolder();
    if (path) setPath("default_output_dir", path);
  };

  if (loading) return <Loading />;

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
          <p className={styles.pageSubtitle}>{copy.subtitle}</p>
          <p className={styles.sectionHelp}>{copy.intro}</p>
          {error && <StatusMessage variant="error" role="alert"><p>{error}</p></StatusMessage>}
        </div>

        <Card className={styles.logoCard}>
          <div className={styles.depItem}>
            <div className={styles.depName}>{copy.reportLogo}</div>
            <p className={styles.fieldHelp}>{copy.reportLogoHelp}</p>
            <div className={styles.logoLayout}>
              <div className={styles.logoPreviewBox}>
                {logoPreview ? (
                  <img src={logoPreview} alt={copy.logoPreviewAlt} className={styles.logoPreview} />
                ) : (
                  <span>{copy.imagePlaceholder}</span>
                )}
              </div>
              <div className={styles.logoControls}>
                <div className={styles.pathInputRow}>
                  <input value={config.logo_path} readOnly placeholder={copy.imagePlaceholder} className={styles.pathInput} aria-label={copy.reportLogo} />
                  {canChooseFile() && <Button type="button" variant="secondary" size="small" className={styles.browseBtn} onClick={uploadLogo}>{copy.browse}</Button>}
                  {config.logo_path && <Button type="button" variant="secondary" size="small" onClick={clearLogo}>{copy.clear}</Button>}
                </div>
                <div className={styles.depMeta}>
                  <span className={config.logo_path ? styles.ok : styles.pathHint}>{config.logo_path ? copy.customLogo : copy.noCustomLogo}</span>
                  <span className={styles.pathHint}>{copy.logoFallback}</span>
                </div>
              </div>
            </div>
          </div>
        </Card>

        <Card>
          <div className={styles.depItem}>
            <div className={styles.depName}>{copy.exportFolder}</div>
            <p className={styles.fieldHelp}>{copy.exportFolderHelp}</p>
            <div className={styles.pathInputRow}>
              <input
                value={config.default_output_dir}
                onChange={(e) => setPath("default_output_dir", e.target.value)}
                placeholder={copy.exportPlaceholder}
                className={styles.pathInput}
                aria-label={copy.exportFolder}
              />
              {canChooseFolder() && <Button type="button" variant="secondary" size="small" className={styles.browseBtn} onClick={pickExportFolder}>{copy.chooseFolder}</Button>}
              {config.default_output_dir && <Button type="button" variant="secondary" size="small" onClick={() => setPath("default_output_dir", "")}>{copy.clear}</Button>}
            </div>
          </div>
        </Card>
      </section>
    </div>
  );
}
