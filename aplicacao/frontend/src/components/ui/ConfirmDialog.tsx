import type { ReactNode } from "react";
import { Button } from "./Button";
import styles from "./ConfirmDialog.module.css";
import { useI18n } from "../../i18n";

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  message?: ReactNode;
  confirmLabel?: string;
  cancelLabel?: string;
  variant?: "danger" | "primary";
  /** Se true, o diálogo usa largura maior (ex.: para preview de template). */
  wide?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
  children?: ReactNode;
}

export function ConfirmDialog({
  open,
  title,
  message,
  confirmLabel,
  cancelLabel,
  variant = "danger",
  onConfirm,
  onCancel,
  wide,
  children,
}: ConfirmDialogProps) {
  const { language } = useI18n();
  const defaults = {
    "pt-BR": { confirm: "Confirmar", cancel: "Cancelar" },
    en: { confirm: "Confirm", cancel: "Cancel" },
    es: { confirm: "Confirmar", cancel: "Cancelar" },
  }[language];

  if (!open) return null;

  const hasMessage = message != null && message !== "";
  const hasContent = hasMessage || children;

  return (
    <div className={styles.overlay} role="dialog" aria-modal="true" aria-labelledby="confirm-dialog-title" aria-describedby={hasContent ? "confirm-dialog-desc" : undefined}>
      <div className={styles.backdrop} onClick={onCancel} aria-hidden="true" />
      <div className={wide ? `${styles.dialog} ${styles.dialogWide}` : styles.dialog}>
        <h2 id="confirm-dialog-title" className={styles.title}>
          {title}
        </h2>
        {hasMessage && (
          <p id="confirm-dialog-desc" className={styles.message}>
            {message}
          </p>
        )}
        {children && (
          <div id={hasMessage ? undefined : "confirm-dialog-desc"} className={styles.content}>
            {children}
          </div>
        )}
        <div className={styles.actions}>
          <Button variant="secondary" onClick={onCancel}>
            {cancelLabel || defaults.cancel}
          </Button>
          <Button variant={variant} onClick={onConfirm}>
            {confirmLabel || defaults.confirm}
          </Button>
        </div>
      </div>
    </div>
  );
}
