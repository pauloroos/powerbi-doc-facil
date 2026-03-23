import type { ReactNode } from "react";
import { Button } from "./Button";
import styles from "./ConfirmDialog.module.css";
import { useI18n } from "../../i18n";

interface InfoDialogProps {
  open: boolean;
  title: string;
  onClose: () => void;
  wide?: boolean;
  children: ReactNode;
}

export function InfoDialog({ open, title, onClose, wide, children }: InfoDialogProps) {
  const { language } = useI18n();
  const closeLabel = {
    "pt-BR": "Fechar",
    en: "Close",
    es: "Cerrar",
  }[language];

  if (!open) return null;

  return (
    <div className={styles.overlay} role="dialog" aria-modal="true" aria-labelledby="info-dialog-title">
      <div className={styles.backdrop} onClick={onClose} aria-hidden="true" />
      <div className={wide ? `${styles.dialog} ${styles.dialogWide}` : styles.dialog}>
        <h2 id="info-dialog-title" className={styles.title}>
          {title}
        </h2>
        <div className={styles.content}>{children}</div>
        <div className={styles.actions}>
          <Button variant="secondary" onClick={onClose}>
            {closeLabel}
          </Button>
        </div>
      </div>
    </div>
  );
}

