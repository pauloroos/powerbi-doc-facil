import type { InputHTMLAttributes } from "react";
import styles from "./Checkbox.module.css";

interface CheckboxProps extends Omit<InputHTMLAttributes<HTMLInputElement>, "type"> {
  id: string;
  label: string;
  help?: string;
}

export function Checkbox({ id, label, help, className = "", ...props }: CheckboxProps) {
  return (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.checkLabel}>
        <input type="checkbox" id={id} className={styles.input} aria-describedby={help ? `${id}-help` : undefined} {...props} />
        <span className={styles.labelText}>{label}</span>
      </label>
      {help && (
        <span id={`${id}-help`} className={styles.help}>
          {help}
        </span>
      )}
    </div>
  );
}
