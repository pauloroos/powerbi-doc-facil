/// <reference types="vite/client" />

interface PyWebViewApi {
  choose_folder(): Promise<string>;
}

declare global {
  interface Window {
    pywebview?: { api: PyWebViewApi };
  }
}

export {};
