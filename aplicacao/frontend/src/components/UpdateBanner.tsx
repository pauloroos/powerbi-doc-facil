import { useEffect, useState } from "react";
import { openExternalUrl } from "../desktop-api";
import { useI18n } from "../i18n";
import { Button } from "./ui";
import { syncPublicManifest } from "../lib/publicManifest";
import type { ReleaseUpdateInfo } from "../lib/version";
import styles from "./UpdateBanner.module.css";

const DISMISSED_VERSION_KEY = "pbiDocFacil.update.dismissedVersion";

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

      try {
        const { update } = await syncPublicManifest(currentVersion);
        if (cancelled) return;
        if (update && update.version !== dismissedVersion) {
          setUpdateInfo(update);
        } else {
          setUpdateInfo(null);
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
