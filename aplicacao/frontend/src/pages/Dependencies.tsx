import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Page, Card, Button, Loading } from "../components/ui";
import styles from "./Dependencies.module.css";
import { API, apiFetch } from "../api-base";
import { useI18n } from "../i18n";

interface Dep {
  name: string;
  path: string;
  found: boolean;
  url: string;
}

export function Dependencies() {
  const navigate = useNavigate();
  const { language } = useI18n();
  const copy = {
    "pt-BR": { title: "Dependências", subtitle: "Verifique se os aplicativos necessários estão instalados e acessíveis. Configure os caminhos na tela Configurações.", missing: "Algum item não encontrado?", openConfig: "Abrir Configurações", found: "Encontrado", notFound: "Não encontrado", download: "Download / Instalação" },
    en: { title: "Dependencies", subtitle: "Check whether the required applications are installed and accessible. Configure the paths in Settings.", missing: "Missing an item?", openConfig: "Open Settings", found: "Found", notFound: "Not found", download: "Download / Install" },
    es: { title: "Dependencias", subtitle: "Verifique si las aplicaciones necesarias están instaladas y accesibles. Configure las rutas en Configuración.", missing: "¿Falta algún elemento?", openConfig: "Abrir Configuración", found: "Encontrado", notFound: "No encontrado", download: "Descarga / Instalación" },
  }[language];

  const [deps, setDeps] = useState<Dep[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch(`${API}/dependencies`).then((r) => r.json()).then((data) => setDeps(data.dependencies || [])).catch(() => setDeps([])).finally(() => setLoading(false));
  }, []);

  if (loading) return <Loading />;

  const hasMissing = deps.some((item) => !item.found);

  return (
    <Page title={copy.title} subtitle={copy.subtitle}>
      {hasMissing && (
        <div className={styles.configCta}>
          <span className={styles.configCtaText}>{copy.missing}</span>
          <Button variant="secondary" size="small" onClick={() => navigate("/config")}>{copy.openConfig}</Button>
        </div>
      )}
      <ul className={styles.list} role="list">
        {deps.map((dep) => (
          <li key={dep.name}>
            <Card>
              <div className={styles.item}>
                <span className={styles.name}>{dep.name}</span>
                <span className={dep.found ? styles.ok : styles.missing}>{dep.found ? copy.found : copy.notFound}</span>
                {dep.path && <code className={styles.path} title={dep.path}>{dep.path.length > 60 ? `${dep.path.slice(0, 57)}...` : dep.path}</code>}
                <a href={dep.url} target="_blank" rel="noopener noreferrer" className={styles.link}>{copy.download}</a>
              </div>
            </Card>
          </li>
        ))}
      </ul>
    </Page>
  );
}
