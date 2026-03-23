import styles from "./TitleBar.module.css";
import { LanguageSwitcher } from "./LanguageSwitcher";
import { useI18n } from "../i18n";
import { publicAsset } from "../lib/public-asset";

const brandIconSrc = publicAsset("favicon.svg");

function MinIcon() {
  return (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor" aria-hidden>
      <path d="M19 13H5v-2h14v2z" />
    </svg>
  );
}

function MaxIcon() {
  return (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor" aria-hidden>
      <path d="M4 4h16v16H4V4zm2 4v10h12V8H6z" />
    </svg>
  );
}

function CloseIcon() {
  return (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor" aria-hidden>
      <path d="M13.46 12L19 17.54V19h-1.46L12 13.46 6.46 19H5v-1.46L10.54 12 5 6.46V5h1.46L12 10.54 17.54 5H19v1.46L13.46 12z" />
    </svg>
  );
}

export function TitleBar() {
  const { language } = useI18n();
  const copy = {
    "pt-BR": { appName: "Power BI Doc Fácil", minimize: "Minimizar", maximize: "Maximizar", close: "Fechar" },
    en: { appName: "Power BI Doc Facil", minimize: "Minimize", maximize: "Maximize", close: "Close" },
    es: { appName: "Power BI Doc Facil", minimize: "Minimizar", maximize: "Maximizar", close: "Cerrar" },
  }[language];

  if (typeof window === "undefined" || !window.electronAPI) {
    return null;
  }

  return (
      <header className={styles.titlebar}>
      <div className={styles.dragRegion}>
        <img src={brandIconSrc} alt="" className={styles.logo} />
        <span className={styles.appName}>{copy.appName}</span>
      </div>
      <div className={styles.languageWrap}>
        <LanguageSwitcher />
      </div>
      <div className={styles.controls}>
        <button
          type="button"
          className={styles.controlBtn}
          onClick={() => window.electronAPI?.minimize()}
          title={copy.minimize}
          aria-label={copy.minimize}
        >
          <MinIcon />
        </button>
        <button
          type="button"
          className={styles.controlBtn}
          onClick={() => window.electronAPI?.toggleMaximize()}
          title={copy.maximize}
          aria-label={copy.maximize}
        >
          <MaxIcon />
        </button>
        <button
          type="button"
          className={`${styles.controlBtn} ${styles.controlBtnClose}`}
          onClick={() => window.electronAPI?.close()}
          title={copy.close}
          aria-label={copy.close}
        >
          <CloseIcon />
        </button>
      </div>
    </header>
  );
}
