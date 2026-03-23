/**
 * API de desktop unificada: Electron (IPC) ou PyWebView.
 * Use este módulo em vez de acessar window.electronAPI ou window.pywebview diretamente.
 */

function isElectron(): boolean {
  return typeof window !== "undefined" && !!window.electronAPI;
}

function isPyWebView(): boolean {
  return typeof window !== "undefined" && !!window.pywebview?.api;
}

/** Retorna true se o seletor de pasta estiver disponível (Electron ou PyWebView). */
export function canChooseFolder(): boolean {
  return isElectron() || (isPyWebView() && typeof window.pywebview!.api.choose_folder === "function");
}

/** Retorna true se o seletor de arquivo estiver disponível. */
export function canChooseFile(): boolean {
  return isElectron() || (isPyWebView() && typeof window.pywebview!.api.choose_file === "function");
}

/** Retorna true se abrir pasta no explorador estiver disponível. */
export function canOpenFolder(): boolean {
  return isElectron() || (isPyWebView() && typeof window.pywebview!.api?.open_folder === "function");
}

/** Abre o diálogo para escolher uma pasta. Retorna o caminho ou "". */
export async function chooseFolder(): Promise<string> {
  if (isElectron()) {
    try {
      const selected = await window.electronAPI?.chooseFolder();
      return selected ?? "";
    } catch (e) {
      console.error(e);
      return "";
    }
  }
  if (isPyWebView()) {
    try {
      const path = await window.pywebview?.api?.choose_folder?.();
      return path ?? "";
    } catch (e) {
      console.error(e);
      return "";
    }
  }
  return "";
}

/** Abre o diálogo para escolher um arquivo. Retorna o caminho ou "". */
export async function chooseFile(title: string = "Selecionar arquivo"): Promise<string> {
  if (isElectron()) {
    try {
      const selected = await window.electronAPI?.chooseFile(title);
      return selected ?? "";
    } catch (e) {
      console.error(e);
      return "";
    }
  }
  if (isPyWebView()) {
    try {
      const path = await window.pywebview?.api?.choose_file?.(title);
      return path ?? "";
    } catch (e) {
      console.error(e);
      return "";
    }
  }
  return "";
}

/** Abre a pasta no explorador de arquivos do sistema. */
export async function openFolder(path: string): Promise<void> {
  const p = path?.trim();
  if (!p) return;
  if (isElectron()) {
    try {
      await window.electronAPI?.openFolder(p);
    } catch (e) {
      console.error(e);
    }
    return;
  }
  if (isPyWebView() && window.pywebview!.api?.open_folder) {
    try {
      window.pywebview!.api.open_folder(p);
    } catch (e) {
      console.error(e);
    }
  }
}

/** Informa ao shell desktop se estamos em modo de processamento (true/false). */
export function setProcessingMode(on: boolean): void {
  if (isElectron()) {
    try {
      window.electronAPI?.setProcessingMode(on);
    } catch (e) {
      console.error(e);
    }
  } else if (isPyWebView()) {
    try {
      window.pywebview?.api?.set_processing_mode?.(on);
    } catch (e) {
      console.error(e);
    }
  }
}

/** Abre uma URL no navegador padrão do sistema (fora do Electron). */
export async function openExternalUrl(url: string): Promise<void> {
  const u = url?.trim();
  if (!u) return;
  if (isElectron() && typeof window.electronAPI?.openExternal === "function") {
    try {
      await window.electronAPI.openExternal(u);
    } catch (e) {
      console.error(e);
    }
    return;
  }
  // Em modo PyWebView, espera-se que exista um método open_url na API Python
  // responsável por abrir a URL no navegador padrão do sistema.
  if (isPyWebView() && typeof (window.pywebview as any)?.api?.open_url === "function") {
    try {
      (window.pywebview as any).api.open_url(u);
    } catch (e) {
      console.error(e);
    }
    return;
  }
  // Fallback: abrir em nova aba (pode abrir dentro do app em alguns ambientes)
  window.open(u, "_blank", "noopener,noreferrer");
}
