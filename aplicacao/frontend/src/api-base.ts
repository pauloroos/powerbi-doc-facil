/**
 * Base URL e helper de fetch para a API local.
 * - Em dev com Vite (http://localhost:5173): usa path relativo para o proxy (`/api`).
 * - Em Electron (carregando file://): usa a sessao exposta pelo preload.
 * - Em navegador apontando direto para a API local: usa path relativo.
 */

type ApiRuntimeConfig = {
  baseUrl: string;
  headers: Record<string, string>;
};

function getApiRuntimeConfig(): ApiRuntimeConfig {
  if (typeof window === "undefined") {
    return { baseUrl: "", headers: {} };
  }

  const isDevWithVite = window.location.origin === "http://localhost:5173";
  if (isDevWithVite) {
    return { baseUrl: "", headers: {} };
  }

  const runtime = window.electronAPI?.getApiRuntimeConfig?.();
  if (runtime?.baseUrl) {
    return runtime;
  }

  return { baseUrl: "", headers: {} };
}

const runtime = getApiRuntimeConfig();

export const API_BASE_URL = runtime.baseUrl;
export const API = API_BASE_URL ? `${API_BASE_URL}/api` : "/api";
export const API_HEADERS = runtime.headers;
export const DONATION_URL = import.meta.env.VITE_DONATION_URL || "";

export function apiFetch(input: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers || {});
  for (const [key, value] of Object.entries(API_HEADERS)) {
    headers.set(key, value);
  }
  return fetch(input, { ...init, headers });
}
