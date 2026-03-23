import type { ReactNode } from "react";
import styles from "./StatusMessage.module.css";

type Variant = "success" | "error" | "info";

interface StatusMessageProps {
  variant: Variant;
  children: ReactNode;
  role?: "status" | "alert";
  "aria-live"?: "polite" | "assertive";
  className?: string;
}

const variantClass: Record<Variant, string> = {
  success: styles.success,
  error: styles.error,
  info: styles.info,
};

export function StatusMessage({
  variant,
  children,
  role = "status",
  "aria-live": ariaLive = "polite",
  className = "",
}: StatusMessageProps) {
  const classes = [styles.root, variantClass[variant], className].filter(Boolean).join(" ");
  return (
    <div className={classes} role={role} aria-live={ariaLive}>
      {children}
    </div>
  );
}
