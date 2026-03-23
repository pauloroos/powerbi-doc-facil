import { useEffect, useRef, useState } from "react";
import { LANGUAGE_LABELS, LANGUAGE_OPTIONS, type Language, useI18n } from "../i18n";
import styles from "./LanguageSwitcher.module.css";

const labels = {
  "pt-BR": "Idioma da aplicacao",
  en: "Application language",
  es: "Idioma de la aplicacion",
} as const;

function FlagIcon({ language }: { language: Language }) {
  return <span className={`${styles.flag} ${styles[`flag${language.replace("-", "")}`]}`} aria-hidden="true" />;
}

export function LanguageSwitcher() {
  const { language, setLanguage } = useI18n();
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    function handlePointerDown(event: MouseEvent) {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    }

    function handleEscape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
      }
    }

    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleEscape);
    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleEscape);
    };
  }, []);

  return (
    <div className={styles.root} ref={rootRef}>
      <span className={styles.label}>{labels[language]}</span>
      <button
        type="button"
        className={styles.trigger}
        aria-label={labels[language]}
        aria-haspopup="listbox"
        aria-expanded={open}
        onClick={() => setOpen((current) => !current)}
      >
        <FlagIcon language={language} />
        <span className={styles.triggerText}>{LANGUAGE_LABELS[language]}</span>
        <span className={styles.caret} aria-hidden="true">
          ▾
        </span>
      </button>

      {open ? (
        <div className={styles.menu} role="listbox" aria-label={labels[language]}>
          {LANGUAGE_OPTIONS.map((option) => (
            <button
              key={option}
              type="button"
              role="option"
              aria-selected={option === language}
              className={`${styles.option} ${option === language ? styles.optionActive : ""}`}
              onClick={() => {
                setLanguage(option);
                setOpen(false);
              }}
            >
              <FlagIcon language={option} />
              <span>{LANGUAGE_LABELS[option]}</span>
            </button>
          ))}
        </div>
      ) : null}
    </div>
  );
}
