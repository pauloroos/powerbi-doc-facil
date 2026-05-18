import { useState, useEffect } from "react";
import { useNavigate, Link } from "react-router-dom";
import { Page, Input, Button, StatusMessage } from "../components/ui";
import styles from "./Login.module.css";
import { API, apiFetch } from "../api-base";
import { useI18n } from "../i18n";
import { HubClient } from "../lib/hub/client";
import { fetchHubConfig, saveHubConfig } from "../lib/hub/syncQueue";

const DEFAULT_HUB_API_URL = import.meta.env.VITE_HUB_API_URL || "";

export function Login() {
  const { language } = useI18n();
  const copy = {
    "pt-BR": { title: "Entrar", subtitle: "Faça login para acessar sua organização e enviar documentações (recursos na nuvem).", back: "← Voltar ao início", apiUrl: "URL da API web", apiPlaceholder: "https://sua-api.exemplo.com", email: "E-mail", password: "Senha", submit: "Entrar", submitting: "Entrando…", cancel: "Cancelar", errors: { api: "Informe a URL da API web.", credentials: "E-mail e senha são obrigatórios.", login: "Falha no login.", connection: "Erro de conexão. Verifique a URL da API." } },
    en: { title: "Sign in", subtitle: "Sign in to access your organization and upload documentation (cloud features).", back: "← Back to home", apiUrl: "Web API URL", apiPlaceholder: "https://your-api.example.com", email: "Email", password: "Password", submit: "Sign in", submitting: "Signing in…", cancel: "Cancel", errors: { api: "Enter the web API URL.", credentials: "Email and password are required.", login: "Login failed.", connection: "Connection error. Check the API URL." } },
    es: { title: "Iniciar sesión", subtitle: "Inicia sesión para acceder a tu organización y enviar documentaciones (recursos en la nube).", back: "← Volver al inicio", apiUrl: "URL de la API web", apiPlaceholder: "https://tu-api.ejemplo.com", email: "Correo electrónico", password: "Contraseña", submit: "Entrar", submitting: "Entrando…", cancel: "Cancelar", errors: { api: "Informa la URL de la API web.", credentials: "Correo y contraseña son obligatorios.", login: "Error al iniciar sesión.", connection: "Error de conexión. Verifica la URL de la API." } },
  }[language];

  const [webApiUrl, setWebApiUrl] = useState(DEFAULT_HUB_API_URL);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    fetchHubConfig()
      .then((config) => {
        if (config.web_api_url) setWebApiUrl(config.web_api_url);
        else if (DEFAULT_HUB_API_URL) setWebApiUrl(DEFAULT_HUB_API_URL);
      })
      .catch(() => {
        apiFetch(`${API}/web_auth`)
          .then((r) => r.json())
          .then((d) => {
            if (d.web_api_url) setWebApiUrl(d.web_api_url);
          })
          .catch(() => {});
      });
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (!webApiUrl.trim()) return setError(copy.errors.api);
    if (!email.trim() || !password) return setError(copy.errors.credentials);
    setLoading(true);
    try {
      const base = webApiUrl.replace(/\/$/, "");
      const client = new HubClient(base);
      const data = await client.login(email, password);
      await saveHubConfig({ web_api_url: base, token: data.access_token });
      await apiFetch(`${API}/web_auth`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ web_api_url: base, token: data.access_token }),
      });
      navigate("/organization", { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : copy.errors.connection);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Page title={copy.title} subtitle={copy.subtitle}>
      <Link to="/" className={styles.backLink}>{copy.back}</Link>
      <form onSubmit={submit} className={styles.form}>
        <Input id="web_api_url" label={copy.apiUrl} type="url" value={webApiUrl} onChange={(e) => setWebApiUrl(e.target.value)} placeholder={copy.apiPlaceholder} />
        <Input id="email" label={copy.email} type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" />
        <Input id="password" label={copy.password} type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" />
        {error && <StatusMessage variant="error" role="alert" aria-live="assertive"><p>{error}</p></StatusMessage>}
        <div className={styles.formActions}>
          <Button type="submit" disabled={loading}>{loading ? copy.submitting : copy.submit}</Button>
          <Link to="/organization" className={styles.cancelLink}>{copy.cancel}</Link>
        </div>
      </form>
    </Page>
  );
}
