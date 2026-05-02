import { NavLink } from "react-router-dom";
import { useEffect, useState } from "react";
import styles from "./Sidebar.module.css";
import { useI18n } from "../i18n";
import brandLogoSrc from "../images/logo.svg?url";

function HomeIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <path d="M3 11L12 3l9 8" />
      <path d="M5 13v8h14v-8" />
    </svg>
  );
}

function DocIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
      <path d="M14 2v6h6" />
      <path d="M16 13H8" />
      <path d="M16 17H8" />
      <path d="M10 9H8" />
    </svg>
  );
}

function SettingsIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <circle cx="12" cy="12" r="3" />
      <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z" />
    </svg>
  );
}

function ProvidersIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z" />
      <path d="M3.27 6.96L12 12.01l8.73-5.05" />
      <path d="M12 22.08V12" />
    </svg>
  );
}

function AnalysisIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <circle cx="6" cy="7" r="3" />
      <circle cx="18" cy="7" r="3" />
      <circle cx="12" cy="18" r="3" />
      <path d="M8.4 9.1 10.6 16" />
      <path d="M15.6 9.1 13.4 16" />
      <path d="M9 7h6" />
    </svg>
  );
}

function OrgIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
      <circle cx="9" cy="7" r="4" />
      <path d="M22 21v-2a4 4 0 0 0-3-3.87" />
      <path d="M16 3.13a4 4 0 0 1 0 7.75" />
    </svg>
  );
}

function HelpIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <circle cx="12" cy="12" r="10" />
      <path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 2-3 4" />
      <line x1="12" y1="17" x2="12.01" y2="17" />
    </svg>
  );
}

function HeartIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z" />
    </svg>
  );
}

interface SidebarProps {
  onOpenDonation: () => void;
}

export function Sidebar({ onOpenDonation }: SidebarProps) {
  const { language } = useI18n();
  const [appVersion, setAppVersion] = useState(import.meta.env.VITE_APP_VERSION);
  const copy = {
    "pt-BR": {
      ariaLabel: "Menu principal",
      home: "Início",
      generate: "Gerar Doc",
      analysis: "Análises",
      config: "Configurações",
      providers: "Provedores de IA",
      organization: "Minha organização",
      help: "Ajuda",
      donateTitle: "Abrir opções de apoio ao projeto",
      donateLabel: "Apoiar Projeto",
      versionLabel: "Versão",
      brandAlt: "Power BI Doc Fácil",
    },
    en: {
      ariaLabel: "Main menu",
      home: "Home",
      generate: "Generate Doc",
      analysis: "Analysis",
      config: "Settings",
      providers: "AI Providers",
      organization: "My organization",
      help: "Help",
      donateTitle: "Open project support options",
      donateLabel: "Support Project",
      versionLabel: "Version",
      brandAlt: "Power BI Doc Facil",
    },
    es: {
      ariaLabel: "Menú principal",
      home: "Inicio",
      generate: "Generar Doc",
      analysis: "Análisis",
      config: "Configuración",
      providers: "Proveedores de IA",
      organization: "Mi organización",
      help: "Ayuda",
      donateTitle: "Abrir opciones de apoyo al proyecto",
      donateLabel: "Apoyar Proyecto",
      versionLabel: "Versión",
      brandAlt: "Power BI Doc Facil",
    },
  }[language];

  const navItems = [
    { to: "/", label: copy.home, icon: HomeIcon },
    { to: "/generate", label: copy.generate, icon: DocIcon },
    { to: "/analysis", label: copy.analysis, icon: AnalysisIcon },
    { to: "/config", label: copy.config, icon: SettingsIcon },
    { to: "/providers", label: copy.providers, icon: ProvidersIcon },
    { to: "/organization", label: copy.organization, icon: OrgIcon },
    { to: "/help", label: copy.help, icon: HelpIcon },
  ];

  useEffect(() => {
    let cancelled = false;
    window.electronAPI?.getAppInfo?.()
      .then((info) => {
        if (!cancelled && info?.version) setAppVersion(info.version);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <aside className={styles.sidebar} aria-label={copy.ariaLabel}>
      <div className={styles.brand}>
        <img src={brandLogoSrc} alt={copy.brandAlt} className={styles.brandLogo} />
      </div>
      <nav className={styles.nav}>
        {navItems.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) => (isActive ? `${styles.link} ${styles.linkActive}` : styles.link)}
            end={to === "/"}
          >
            <span className={styles.linkIcon}><Icon /></span>
            <span className={styles.linkLabel}>{label}</span>
          </NavLink>
        ))}
      </nav>
      <div className={styles.footer}>
        <p className={styles.appVersion} aria-label={`${copy.versionLabel} ${appVersion}`}>
          {copy.versionLabel} {appVersion}
        </p>
        <button
          type="button"
          className={styles.donationBtn}
          onClick={onOpenDonation}
          title={copy.donateTitle}
        >
          <span className={styles.linkIcon}><HeartIcon /></span>
          <span className={styles.linkLabel}>{copy.donateLabel}</span>
        </button>
      </div>
    </aside>
  );
}
