import { createContext, ReactNode, useContext, useEffect, useMemo, useState } from "react";
import { API, apiFetch } from "./api-base";

export type Language = "pt-BR" | "en" | "es";

type I18nContextValue = {
  language: Language;
  setLanguage: (language: Language) => void;
};

const DEFAULT_LANGUAGE: Language = "pt-BR";

const I18nContext = createContext<I18nContextValue | null>(null);

export const LANGUAGE_OPTIONS: Language[] = ["pt-BR", "en", "es"];

export const LANGUAGE_LABELS: Record<Language, string> = {
  "pt-BR": "Português (Brasil)",
  en: "English",
  es: "Español",
};

export const LANGUAGE_FLAGS: Record<Language, string> = {
  "pt-BR": "🇧🇷",
  en: "🇺🇸",
  es: "🇪🇸",
};

export function I18nProvider({ children }: { children: ReactNode }) {
  const [language, setLanguageState] = useState<Language>(DEFAULT_LANGUAGE);

  useEffect(() => {
    let cancelled = false;
    apiFetch(`${API}/settings/ui-language`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then((data) => {
        if (!cancelled && data.language && LANGUAGE_OPTIONS.includes(data.language)) {
          setLanguageState(data.language);
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);

  const value = useMemo<I18nContextValue>(
    () => ({
      language,
      setLanguage: (nextLanguage) => {
        setLanguageState(nextLanguage);
        apiFetch(`${API}/settings/ui-language`, {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ language: nextLanguage }),
        }).catch(() => {});
      },
    }),
    [language]
  );

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n() {
  const context = useContext(I18nContext);
  if (!context) {
    throw new Error("useI18n must be used within I18nProvider");
  }
  return context;
}
