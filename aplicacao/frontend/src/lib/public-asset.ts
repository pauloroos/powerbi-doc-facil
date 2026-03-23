/** Ficheiros em `public/` — respeita `import.meta.env.BASE_URL` (build Electron com `./`). */
export function publicAsset(filename: string): string {
  const name = filename.replace(/^\/+/, "");
  const base = import.meta.env.BASE_URL;
  return `${base}${name}`;
}
