import { useEffect, useState } from "react";
import { openExternalUrl } from "../desktop-api";
import { useI18n } from "../i18n";
import { Button } from "./ui";
import { getReleaseUpdateInfo, isVersionNewer, type ReleaseUpdateInfo } from "../lib/version";
import styles from "./UpdateBanner.module.css";

const RELEASE_API_URL =
  "https://api.github.com/repos/pauloroos/powerbi-doc-facil-releases/releases/latest";
const CHECK_INTERVAL_MS = 12 * 60 * 60 * 1000;
const LAST_CHECK_KEY = "pbiDocFacil.update.lastCheck";
const CACHED_UPDATE_KEY = "pbiDocFacil.update.latest";
const DISMISSED_VERSION_KEY = "pbiDocFacil.update.dismissedVersion";

function getStoredUpdate(currentVersion: string): ReleaseUpdateInfo | null {
  try {
    const raw = localStorage.getItem(CACHED_UPDATE_KEY);
    if (!raw) return null;
    const info = JSON.parse(raw) as ReleaseUpdateInfo;
    if (!info.version || !info.downloadUrl || !isVersionNewer(info.version, currentVersion)) return null;
    return info;
  } catch (_error) {
    return null;
  }
}

async function getCurrentAppVersion(): Promise<string> {
  try {
    const appInfo = await window.electronAPI?.getAppInfo?.();
    return appInfo?.version || import.meta.env.VITE_APP_VERSION;
  } catch (_error) {
    return import.meta.env.VITE_APP_VERSION;
  }
}

export function UpdateBanner() {
  const { language } = useI18n();
  const [updateInfo, setUpdateInfo] = useState<ReleaseUpdateInfo | null>(null);

  const copy = {
    "pt-BR": {
      title: "Nova versão disponível",
      description: "A versão {version} já está disponível para baixar.",
      download: "Baixar atualização",
      dismiss: "Agora não",
    },
    en: {
      title: "New version available",
      description: "Version {version} is available to download.",
      download: "Download update",
      dismiss: "Not now",
    },
    es: {
      title: "Nueva versión disponible",
      description: "La versión {version} ya está disponible para descargar.",
      download: "Descargar actualización",
      dismiss: "Ahora no",
    },
  }[language];

  useEffect(() => {
    let cancelled = false;

    async function checkForUpdate() {
      const currentVersion = await getCurrentAppVersion();
      const dismissedVersion = localStorage.getItem(DISMISSED_VERSION_KEY);
      const lastCheck = Number(localStorage.getItem(LAST_CHECK_KEY) || 0);
      const cachedUpdate = getStoredUpdate(currentVersion);

      if (Date.now() - lastCheck < CHECK_INTERVAL_MS) {
        if (!cancelled && cachedUpdate && cachedUpdate.version !== dismissedVersion) {
          setUpdateInfo(cachedUpdate);
        }
        return;
      }

      try {
        localStorage.setItem(LAST_CHECK_KEY, String(Date.now()));
        const response = await fetch(RELEASE_API_URL, {
          headers: { Accept: "application/vnd.github+json" },
        });
        if (!response.ok) return;

        const release = await response.json();
        const nextUpdate = getReleaseUpdateInfo(release, currentVersion);
        if (!nextUpdate) {
          localStorage.removeItem(CACHED_UPDATE_KEY);
          if (!cancelled) setUpdateInfo(null);
          return;
        }

        localStorage.setItem(CACHED_UPDATE_KEY, JSON.stringify(nextUpdate));
        if (!cancelled && nextUpdate.version !== dismissedVersion) {
          setUpdateInfo(nextUpdate);
        }
      } catch (_error) {
        // Sem ruído para o usuário: falha de rede só mantém o app como está.
      }
    }

    checkForUpdate();
    return () => {
      cancelled = true;
    };
  }, []);

  const visibleUpdate = updateInfo;
  if (!visibleUpdate) return null;
  const visibleVersion = visibleUpdate.version;
  const visibleDownloadUrl = visibleUpdate.downloadUrl;

  function dismissUpdate() {
    localStorage.setItem(DISMISSED_VERSION_KEY, visibleVersion);
    setUpdateInfo(null);
  }

  return (
    <section className={styles.banner} aria-live="polite">
      <div className={styles.text}>
        <strong>{copy.title}</strong>
        <span>{copy.description.replace("{version}", visibleVersion)}</span>
      </div>
      <div className={styles.actions}>
        <Button size="small" onClick={() => openExternalUrl(visibleDownloadUrl)}>
          {copy.download}
        </Button>
        <Button size="small" variant="secondary" onClick={dismissUpdate}>
          {copy.dismiss}
        </Button>
      </div>
    </section>
  );
}
