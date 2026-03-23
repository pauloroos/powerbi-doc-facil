import type { ReactNode } from "react";
import styles from "./Page.module.css";

interface PageProps {
  title: string;
  subtitle?: ReactNode;
  children: ReactNode;
}

export function Page({ title, subtitle, children }: PageProps) {
  return (
    <div className={styles.page}>
      <h1 className={styles.title}>{title}</h1>
      {subtitle != null && <p className={styles.subtitle}>{subtitle}</p>}
      {children}
    </div>
  );
}
