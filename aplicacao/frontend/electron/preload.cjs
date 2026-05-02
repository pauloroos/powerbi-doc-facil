// Electron preload script for Power BI Doc Fácil
// Exposes a safe electronAPI to the renderer with window controls and native dialogs.

const { contextBridge, ipcRenderer } = require("electron");

function getApiRuntimeConfig() {
  const port = process.env.PBDOC_API_PORT || "";
  const token = process.env.PBDOC_API_TOKEN || "";
  return {
    baseUrl: port ? `http://127.0.0.1:${port}` : "",
    headers: token ? { "X-PBDOC-Session": token } : {},
  };
}

contextBridge.exposeInMainWorld("electronAPI", {
  minimize: () => ipcRenderer.invoke("window-minimize"),
  toggleMaximize: () => ipcRenderer.invoke("window-toggle-maximize"),
  close: () => ipcRenderer.invoke("window-close"),
  chooseFolder: () => ipcRenderer.invoke("dialog-choose-folder"),
  chooseFile: (title) => ipcRenderer.invoke("dialog-choose-file", title),
  openFolder: (path) => ipcRenderer.invoke("shell-open-path", path),
  openExternal: (url) => ipcRenderer.invoke("shell-open-external", url),
  setProcessingMode: (on) => ipcRenderer.invoke("window-set-processing-mode", !!on),
  getAppInfo: () => ipcRenderer.invoke("app-get-info"),
  getApiRuntimeConfig,
});

