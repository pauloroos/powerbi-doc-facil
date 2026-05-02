// Electron main process for Power BI Doc Fácil
// Creates a frameless window and wires IPC for window controls and native dialogs.

const path = require("node:path");
const http = require("node:http");
const fs = require("node:fs");
const net = require("node:net");
const crypto = require("node:crypto");
const { spawn, execFileSync } = require("node:child_process");
const { app, BrowserWindow, ipcMain, dialog, shell } = require("electron");

// Sem NODE_ENV em produção empacotada, "!== production" dava isDev=true e abria localhost:5173 (ecrã branco).
const isDev = !app.isPackaged && process.env.NODE_ENV !== "production";
const SESSION_HEADER = "X-PBDOC-Session";

/** @type {BrowserWindow | null} */
let mainWindow = null;
let isProcessing = false;
let apiProcess = null;
let apiRuntime = null;
function resolveWindowIcon() {
  const names = ["favicon.ico", "favicon.png", "favicon.svg"];
  if (isDev) {
    for (const n of names) {
      const p = path.join(__dirname, "..", "public", n);
      if (fs.existsSync(p)) return p;
    }
    return undefined;
  }
  // No Windows, ícones dentro de app.asar por vezes não carregam na janela — preferir app.asar.unpacked (ver package.json).
  const unpackedDist = path.join(process.resourcesPath, "app.asar.unpacked", "dist");
  for (const n of names) {
    const p = path.join(unpackedDist, n);
    if (fs.existsSync(p)) return p;
  }
  const distInApp = path.join(app.getAppPath(), "dist");
  for (const n of names) {
    const p = path.join(distInApp, n);
    if (fs.existsSync(p)) return p;
  }
  return undefined;
}
const startupQuery = (process.env.PBDOC_UI_QUERY || "").trim();

function wait(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function createApiRuntime() {
  const port = Number(process.env.PBDOC_API_PORT || 0);
  const token = process.env.PBDOC_API_TOKEN || "";
  const instanceId = process.env.PBDOC_API_INSTANCE_ID || "";

  if (!port) return null;

  return {
    port,
    token,
    instanceId,
    baseUrl: `http://127.0.0.1:${port}`,
    headers: token ? { [SESSION_HEADER]: token } : {},
  };
}

function getApiRuntime() {
  if (!apiRuntime) {
    apiRuntime = createApiRuntime();
  }
  return apiRuntime;
}

function findFreePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.unref();
    server.on("error", reject);
    server.listen(0, "127.0.0.1", () => {
      const address = server.address();
      const port = address && typeof address === "object" ? address.port : 0;
      server.close((closeError) => {
        if (closeError) {
          reject(closeError);
          return;
        }
        resolve(port);
      });
    });
  });
}

function pingApi() {
  const runtime = getApiRuntime();
  if (!runtime) return Promise.resolve(false);

  return new Promise((resolve) => {
    const req = http.get(
      `${runtime.baseUrl}/api/health`,
      { headers: runtime.headers },
      (res) => {
        let body = "";
        res.setEncoding("utf8");
        res.on("data", (chunk) => {
          body += chunk;
        });
        res.on("end", () => {
          if (!res.statusCode || res.statusCode >= 500) {
            resolve(false);
            return;
          }
          try {
            const data = JSON.parse(body);
            resolve(data?.ok === true && data?.instance_id === runtime.instanceId);
          } catch (_error) {
            resolve(false);
          }
        });
      }
    );
    req.on("error", () => resolve(false));
    req.setTimeout(1000, () => {
      req.destroy();
      resolve(false);
    });
  });
}

async function waitForApiReady(maxAttempts = 40) {
  for (let i = 0; i < maxAttempts; i += 1) {
    if (await pingApi()) return true;
    await wait(300);
  }
  return false;
}

function startBundledApi() {
  if (!app.isPackaged || apiProcess) return true;
  const runtime = getApiRuntime();
  if (!runtime) return false;

  const installDir = path.dirname(app.getPath("exe"));
  const apiExe = path.join(installDir, "Power-BI-Doc-Facil-API.exe");
  if (!fs.existsSync(apiExe)) {
    dialog.showErrorBox(
      "API local não encontrada",
      `O arquivo "${apiExe}" não foi encontrado. Reinstale o aplicativo.`
    );
    return false;
  }

  apiProcess = spawn(apiExe, [], {
    cwd: installDir,
    env: {
      ...process.env,
      PBDOC_API_PORT: String(runtime.port),
      PBDOC_API_TOKEN: runtime.token,
      PBDOC_API_INSTANCE_ID: runtime.instanceId,
    },
    windowsHide: true,
    stdio: "ignore",
  });

  apiProcess.on("exit", () => {
    apiProcess = null;
  });

  return true;
}

function stopBundledApi() {
  if (!apiProcess) return;
  const pid = apiProcess.pid;
  try {
    if (process.platform === "win32" && pid) {
      execFileSync("taskkill", ["/PID", String(pid), "/T", "/F"], {
        windowsHide: true,
        stdio: "ignore",
      });
    } else {
      apiProcess.kill("SIGTERM");
    }
  } catch (_e) {
    try {
      apiProcess.kill("SIGKILL");
    } catch (_e2) {
      // ignore
    }
  }
  apiProcess = null;
}

function createWindow() {
  const appIconPath = resolveWindowIcon();
  mainWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    minWidth: 800,
    minHeight: 600,
    ...(appIconPath ? { icon: appIconPath } : {}),
    frame: false,
    show: false,
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs"),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  mainWindow.once("ready-to-show", () => {
    if (!mainWindow) return;
    mainWindow.maximize();
    mainWindow.show();
  });

  if (isDev) {
    const url = startupQuery
      ? `http://localhost:5173/?${startupQuery}`
      : "http://localhost:5173";
    mainWindow.loadURL(url);
  } else {
    const loadOptions = startupQuery ? { query: { ...Object.fromEntries(new URLSearchParams(startupQuery)) } } : undefined;
    mainWindow.loadFile(path.join(__dirname, "..", "dist", "index.html"), loadOptions);
  }

  mainWindow.on("closed", () => {
    mainWindow = null;
  });
}

app.whenReady().then(async () => {
  if (app.isPackaged) {
    const port = await findFreePort();
    process.env.PBDOC_API_PORT = String(port);
    process.env.PBDOC_API_TOKEN = crypto.randomBytes(24).toString("hex");
    process.env.PBDOC_API_INSTANCE_ID = crypto.randomUUID();
    apiRuntime = createApiRuntime();
  } else {
    apiRuntime = createApiRuntime();
  }

  if (app.isPackaged) {
    const started = startBundledApi();
    if (!started) {
      app.quit();
      return;
    }

    const ready = await waitForApiReady();
    if (!ready) {
      dialog.showErrorBox(
        "Falha ao iniciar a API local",
        "A API local não respondeu a tempo. Tente abrir o aplicativo novamente."
      );
      app.quit();
      return;
    }
  }

  createWindow();

  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow();
    }
  });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") {
    app.quit();
  }
});

app.on("before-quit", () => {
  stopBundledApi();
});

app.on("will-quit", () => {
  stopBundledApi();
});

function getWindow() {
  if (!mainWindow) {
    const wins = BrowserWindow.getAllWindows();
    if (wins.length > 0) return wins[0];
  }
  return mainWindow;
}

// Window controls
ipcMain.handle("window-minimize", () => {
  const win = getWindow();
  if (win) win.minimize();
});

ipcMain.handle("window-toggle-maximize", () => {
  const win = getWindow();
  if (!win) return;
  if (win.isFullScreen()) {
    win.setFullScreen(false);
    return;
  }
  if (win.isMaximized()) {
    win.unmaximize();
    return;
  }
  win.maximize();
});

ipcMain.handle("window-close", () => {
  const win = getWindow();
  if (!win) return;
  if (isProcessing) {
    // Ignora fechar enquanto está processando
    return;
  }
  win.close();
});

// Dialogs
ipcMain.handle("dialog-choose-folder", async () => {
  const win = getWindow();
  const result = await dialog.showOpenDialog(win || undefined, {
    properties: ["openDirectory"],
  });
  if (result.canceled || !result.filePaths.length) return "";
  return result.filePaths[0];
});

ipcMain.handle("dialog-choose-file", async (_event, title) => {
  const win = getWindow();
  const result = await dialog.showOpenDialog(win || undefined, {
    title: title || "Selecionar arquivo",
    properties: ["openFile"],
  });
  if (result.canceled || !result.filePaths.length) return "";
  return result.filePaths[0];
});

// Open folder in system file explorer
ipcMain.handle("shell-open-path", async (_event, targetPath) => {
  if (!targetPath || typeof targetPath !== "string") return;
  try {
    await shell.openPath(targetPath);
  } catch (e) {
    // ignore
  }
});

// Open URL in the system default browser (not inside Electron)
ipcMain.handle("shell-open-external", async (_event, url) => {
  if (!url || typeof url !== "string") return;
  try {
    await shell.openExternal(url);
  } catch (e) {
    // ignore
  }
});

ipcMain.handle("api-get-runtime-config", () => {
  const runtime = getApiRuntime();
  return runtime
    ? { baseUrl: runtime.baseUrl, headers: runtime.headers }
    : { baseUrl: "", headers: {} };
});

ipcMain.handle("app-get-info", () => ({
  name: app.getName(),
  version: app.getVersion(),
  isPackaged: app.isPackaged,
  locale: app.getLocale(),
}));

// Processing mode: mantém janela sempre no topo e impede fechar
ipcMain.handle("window-set-processing-mode", (_event, on) => {
  isProcessing = !!on;
  const win = getWindow();
  if (win) {
    win.setAlwaysOnTop(isProcessing);
  }
});

// Bloquear fechar via Alt+F4 / botão do sistema enquanto processando
app.on("browser-window-created", (_event, window) => {
  window.on("close", (e) => {
    if (isProcessing) {
      e.preventDefault();
      window.minimize();
    }
  });
});

