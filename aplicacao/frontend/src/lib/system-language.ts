import type { Language } from "../i18n";

const SUPPORTED: Language[] = ["pt-BR", "en", "es"];

/** Alinha identificadores de locale (Electron/OS/navegador) a idiomas suportados; desconhecido → inglês. */
export function mapLocaleToAppLanguage(raw: string | null | undefined): Language {
  if (!raw || !String(raw).trim()) return "en";
  const normalized = String(raw).trim().replace(/_/g, "-");
  if ((SUPPORTED as string[]).includes(normalized)) {
    return normalized as Language;
  }
  const lowered = normalized.toLowerCase();
  const aliases: Record<string, Language> = {
    pt: "pt-BR",
    "pt-br": "pt-BR",
    "en-us": "en",
    "en-gb": "en",
    en: "en",
    "es-es": "es",
    "es-mx": "es",
    es: "es",
  };
  if (aliases[lowered]) return aliases[lowered];
  const base = lowered.split("-")[0] || lowered;
  if (base === "pt" || lowered.startsWith("pt")) return "pt-BR";
  if (base === "en" || lowered.startsWith("en")) return "en";
  if (base === "es" || lowered.startsWith("es")) return "es";
  return "en";
}

/** Estado inicial: apenas o idioma derivado do ambiente fica marcado. */
export function defaultDocumentationLanguageFlags(preferred: Language): Record<Language, boolean> {
  return {
    "pt-BR": preferred === "pt-BR",
    en: preferred === "en",
    es: preferred === "es",
  };
}
