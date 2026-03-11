import { useState, useEffect, useCallback } from "react";
import { Link } from "react-router-dom";
import styles from "./Organization.module.css";

const API = "/api";

interface WebAuth {
  web_api_url: string;
  has_token: boolean;
  token?: string;
}

interface Org {
  id: string;
  name: string;
  slug: string;
}

interface Project {
  id: string;
  name: string;
  slug: string;
}

interface Document {
  id: string;
  name: string;
  project_id: string;
}

async function fetchWithAuth(baseUrl: string, token: string, path: string, options?: RequestInit) {
  const res = await fetch(`${baseUrl}${path}`, {
    ...options,
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });
  if (res.status === 401) return null;
  return res;
}

export function Organization() {
  const [webAuth, setWebAuth] = useState<WebAuth | null>(null);
  const [orgs, setOrgs] = useState<Org[]>([]);
  const [selectedOrg, setSelectedOrg] = useState<Org | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProject, setSelectedProject] = useState<Project | null>(null);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${API}/web_auth`)
      .then((r) => r.json())
      .then((d) => setWebAuth(d));
  }, []);

  useEffect(() => {
    if (!webAuth?.has_token || !webAuth?.web_api_url || !webAuth?.token) {
      setLoading(false);
      return;
    }
    const base = webAuth.web_api_url.replace(/\/$/, "");
    fetchWithAuth(base, webAuth.token, "/api/organizations")
      .then((res) => (res ? res.json() : []))
      .then((list) => setOrgs(Array.isArray(list) ? list : []))
      .catch(() => setOrgs([]))
      .finally(() => setLoading(false));
  }, [webAuth?.has_token, webAuth?.web_api_url, webAuth?.token]);

  const loadProjects = useCallback(async (orgId: string) => {
    if (!webAuth?.web_api_url || !webAuth?.token) return;
    const base = webAuth.web_api_url.replace(/\/$/, "");
    const res = await fetchWithAuth(base, webAuth.token, `/api/organizations/${orgId}/projects`);
    if (!res) return;
    const list = await res.json();
    setProjects(list);
    setSelectedProject(null);
    setDocuments([]);
  }, [webAuth?.web_api_url, webAuth?.token]);

  const loadDocuments = useCallback(async (orgId: string, projectId: string) => {
    if (!webAuth?.web_api_url || !webAuth?.token) return;
    const base = webAuth.web_api_url.replace(/\/$/, "");
    const res = await fetchWithAuth(base, webAuth.token, `/api/organizations/${orgId}/projects/${projectId}/documents`);
    if (!res) return;
    const list = await res.json();
    setDocuments(list);
  }, [webAuth?.web_api_url, webAuth?.token]);

  if (loading) return <p>Carregando...</p>;

  if (!webAuth?.has_token || !webAuth?.web_api_url) {
    return (
      <div className={styles.page}>
        <h1 className={styles.title}>Minha organização</h1>
        <p className={styles.subtitle}>
          Faça login para acessar suas organizações e documentações.
        </p>
        <Link to="/login" className={styles.btnPrimary}>Entrar</Link>
      </div>
    );
  }

  return (
    <div className={styles.page}>
      <h1 className={styles.title}>Minha organização</h1>
      <p className={styles.subtitle}>
        Selecione uma organização e projeto para ver documentos e enviar novas versões.
      </p>

      <div className={styles.section}>
        <h2>Organizações</h2>
        {orgs.length === 0 ? (
          <p className={styles.muted}>Nenhuma organização. Crie uma na versão web.</p>
        ) : (
          <ul className={styles.list}>
            {orgs.map((org) => (
              <li key={org.id}>
                <button
                  type="button"
                  onClick={() => {
                    setSelectedOrg(org);
                    loadProjects(org.id);
                  }}
                  className={selectedOrg?.id === org.id ? styles.selected : ""}
                >
                  {org.name}
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>

      {selectedOrg && (
        <div className={styles.section}>
          <h2>Projetos</h2>
          {projects.length === 0 ? (
            <p className={styles.muted}>Nenhum projeto.</p>
          ) : (
            <ul className={styles.list}>
              {projects.map((proj) => (
                <li key={proj.id}>
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedProject(proj);
                      loadDocuments(selectedOrg.id, proj.id);
                    }}
                    className={selectedProject?.id === proj.id ? styles.selected : ""}
                  >
                    {proj.name}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {selectedOrg && selectedProject && (
        <div className={styles.section}>
          <h2>Documentos</h2>
          {documents.length === 0 ? (
            <p className={styles.muted}>Nenhum documento neste projeto.</p>
          ) : (
            <ul className={styles.list}>
              {documents.map((doc) => (
                <li key={doc.id}>{doc.name}</li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
