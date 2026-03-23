import styles from "./Loading.module.css";
import { useI18n } from "../../i18n";

export function Loading() {
  const { language } = useI18n();
  const label = {
    "pt-BR": "Carregando...",
    en: "Loading...",
    es: "Cargando...",
  }[language];

  return (
    <div className={styles.wrapper} role="status" aria-live="polite" aria-label={label}>
      <div className={styles.spinner} />
      <span className={styles.text}>{label}</span>
    </div>
  );
}
