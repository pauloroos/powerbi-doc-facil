/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_APP_VERSION: string;
  readonly VITE_PUBLIC_MANIFEST_URL?: string;
  readonly VITE_HUB_API_URL?: string;
  readonly VITE_DONATION_URL?: string;
}

interface PyWebViewApi {
  choose_folder(): Promise<string>;
  choose_file(title?: string, filetypes?: [string, string][]): Promise<string>;
  set_processing_mode?(on: boolean): void;
  open_folder?(path: string): void;
}

interface ElectronAPI {
  minimize(): void;
  toggleMaximize(): void;
  close(): void;
  chooseFolder(): Promise<string>;
  chooseFile(title?: string): Promise<string>;
  openFolder(path: string): Promise<void> | void;
  openExternal(url: string): Promise<void>;
  setProcessingMode(on: boolean): void;
  getAppInfo(): Promise<{
    name: string;
    version: string;
    isPackaged: boolean;
    locale: string;
  }>;
  getApiRuntimeConfig(): {
    baseUrl: string;
    headers: Record<string, string>;
  };
}

declare global {
  interface Window {
    pywebview?: { api: PyWebViewApi };
    electronAPI?: ElectronAPI;
  }
}

export {};
