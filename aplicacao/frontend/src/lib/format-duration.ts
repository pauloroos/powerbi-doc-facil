/**
 * Formata uma duração em segundos como string compacta localizada.
 *
 * Regras (idênticas para os três idiomas atuais):
 *  - < 1s ou < 0.5s arredondado: "0s"
 *  - < 60s: "Xs" (sem fração quando >=10s; uma casa decimal abaixo)
 *  - < 60min: "Xm Ys" (Y omitido quando zero)
 *  - >= 1h: "Xh Ym" (Y omitido quando zero)
 *  - null/undefined/NaN: "—"
 */
export function formatDurationSeconds(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  if (typeof value !== "number" || !Number.isFinite(value) || value < 0) return "—";

  if (value < 1) {
    if (value < 0.05) return "0s";
    return `${value.toFixed(1)}s`;
  }

  if (value < 60) {
    if (value < 10) return `${value.toFixed(1)}s`;
    return `${Math.round(value)}s`;
  }

  if (value < 3600) {
    const minutes = Math.floor(value / 60);
    const seconds = Math.round(value - minutes * 60);
    if (seconds === 0) return `${minutes}m`;
    if (seconds === 60) return `${minutes + 1}m`;
    return `${minutes}m ${seconds}s`;
  }

  const hours = Math.floor(value / 3600);
  const minutes = Math.round((value - hours * 3600) / 60);
  if (minutes === 0) return `${hours}h`;
  if (minutes === 60) return `${hours + 1}h`;
  return `${hours}h ${minutes}m`;
}
