import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const rootDir = dirname(fileURLToPath(import.meta.url));
const { version: appVersion } = JSON.parse(readFileSync(join(rootDir, "package.json"), "utf-8")) as { version: string };

const apiPort = process.env.PBDOC_API_PORT || "8765";
const apiToken = process.env.PBDOC_API_TOKEN || "";
const apiTarget = `http://127.0.0.1:${apiPort}`;

export default defineConfig(({ command }) => ({
  plugins: [react()],
  root: ".",
  // file:// no Electron exige URLs relativas; "/" quebraria o carregamento dos scripts no build.
  base: command === "build" ? "./" : "/",
  define: {
    "import.meta.env.VITE_APP_VERSION": JSON.stringify(appVersion),
  },
  build: {
    outDir: "dist",
    emptyOutDir: true,
  },
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: apiTarget,
        changeOrigin: true,
        headers: apiToken ? { "X-PBDOC-Session": apiToken } : undefined,
      },
    },
  },
}));
