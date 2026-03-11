import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import styles from "./Login.module.css";

const API = "/api";

export function Login() {
  const [webApiUrl, setWebApiUrl] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    fetch(`${API}/web_auth`)
      .then((r) => r.json())
      .then((d) => { if (d.web_api_url) setWebApiUrl(d.web_api_url); })
      .catch(() => {});
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (!webApiUrl.trim()) {
      setError("Informe a URL da API web.");
      return;
    }
    if (!email.trim() || !password) {
      setError("E-mail e senha são obrigatórios.");
      return;
    }
    setLoading(true);
    try {
      const base = webApiUrl.replace(/\/$/, "");
      const res = await fetch(`${base}/api/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim(), password }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        setError(err.detail || "Falha no login.");
        return;
      }
      const data = await res.json();
      await fetch(`${API}/web_auth`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ web_api_url: base, token: data.access_token }),
      });
      navigate("/organization", { replace: true });
    } catch (e) {
      setError("Erro de conexão. Verifique a URL da API.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className={styles.page}>
      <h1 className={styles.title}>Entrar</h1>
      <p className={styles.subtitle}>
        Faça login para acessar sua organização e enviar documentações (recursos pagos).
      </p>
      <form onSubmit={submit} className={styles.form}>
        <div className={styles.field}>
          <label htmlFor="web_api_url">URL da API web</label>
          <input
            id="web_api_url"
            type="url"
            value={webApiUrl}
            onChange={(e) => setWebApiUrl(e.target.value)}
            placeholder="https://sua-api.exemplo.com"
          />
        </div>
        <div className={styles.field}>
          <label htmlFor="email">E-mail</label>
          <input
            id="email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
          />
        </div>
        <div className={styles.field}>
          <label htmlFor="password">Senha</label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
          />
        </div>
        {error && <p className={styles.error}>{error}</p>}
        <button type="submit" disabled={loading} className={styles.btnPrimary}>
          {loading ? "Entrando…" : "Entrar"}
        </button>
      </form>
    </div>
  );
}
