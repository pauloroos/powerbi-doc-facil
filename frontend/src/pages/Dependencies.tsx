import { useState, useEffect } from "react";
import styles from "./Dependencies.module.css";

const API = "/api";

interface Dep {
  name: string;
  path: string;
  found: boolean;
  url: string;
}

export function Dependencies() {
  const [deps, setDeps] = useState<Dep[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${API}/dependencies`)
      .then((r) => r.json())
      .then((data) => setDeps(data.dependencies || []))
      .catch(() => setDeps([]))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p>Carregando...</p>;

  return (
    <div className={styles.page}>
      <h1 className={styles.title}>Dependências</h1>
      <p className={styles.subtitle}>
        Verifique se os aplicativos necessários estão instalados e acessíveis. Configure os caminhos em Configurações.
      </p>

      <ul className={styles.list} role="list">
        {deps.map((d) => (
          <li key={d.name} className={styles.item}>
            <span className={styles.name}>{d.name}</span>
            <span className={d.found ? styles.ok : styles.missing}>
              {d.found ? "Encontrado" : "Não encontrado"}
            </span>
            {d.path && (
              <code className={styles.path} title={d.path}>
                {d.path.length > 60 ? d.path.slice(0, 57) + "..." : d.path}
              </code>
            )}
            <a
              href={d.url}
              target="_blank"
              rel="noopener noreferrer"
              className={styles.link}
            >
              Download / Instalação
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
}
