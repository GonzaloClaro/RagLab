import { createContext, useContext, useState, useCallback, type ReactNode } from 'react';
import es from './locales/es.json';
import en from './locales/en.json';
import pt from './locales/pt.json';

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------
export type Language = 'es' | 'en' | 'pt';

type Translations = Record<string, unknown>;

interface LanguageContextValue {
  lang: Language;
  setLang: (lang: Language) => void;
  t: (key: string, params?: Record<string, string | number>) => string;
  locale: string;
}

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------
const STORAGE_KEY = 'rag-lab-lang';
const DEFAULT_LANG: Language = 'es';

const ALL_TRANSLATIONS: Record<Language, Translations> = { es, en, pt };

const LOCALE_MAP: Record<Language, string> = {
  es: 'es-ES',
  en: 'en-US',
  pt: 'pt-BR',
};

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------
function getStoredLang(): Language {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored && stored in ALL_TRANSLATIONS) return stored as Language;
  } catch {
    // localStorage unavailable (SSR, privacy mode, etc.)
  }
  return DEFAULT_LANG;
}

function resolve(obj: unknown, parts: string[]): string | undefined {
  let current = obj;
  for (const part of parts) {
    if (current && typeof current === 'object' && part in (current as Record<string, unknown>)) {
      current = (current as Record<string, unknown>)[part];
    } else {
      return undefined;
    }
  }
  return typeof current === 'string' ? current : undefined;
}

// ---------------------------------------------------------------------------
// Context
// ---------------------------------------------------------------------------
const LanguageContext = createContext<LanguageContextValue | null>(null);

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Language>(getStoredLang);

  const setLang = useCallback((newLang: Language) => {
    setLangState(newLang);
    try {
      localStorage.setItem(STORAGE_KEY, newLang);
    } catch {
      // ignore
    }
  }, []);

  const t = useCallback(
    (key: string, params?: Record<string, string | number>): string => {
      const parts = key.split('.');
      // Try current language, then fall back to Spanish, then return key
      let value = resolve(ALL_TRANSLATIONS[lang], parts);
      if (value === undefined && lang !== 'es') {
        value = resolve(ALL_TRANSLATIONS.es, parts);
      }
      if (value === undefined) return key;

      // Interpolation: replace {{param}} with values
      if (params) {
        return value.replace(/\{\{(\w+)\}\}/g, (_, name) =>
          String(params[name] ?? `{{${name}}}`),
        );
      }
      return value;
    },
    [lang],
  );

  return (
    <LanguageContext.Provider value={{ lang, setLang, t, locale: LOCALE_MAP[lang] }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useTranslation(): LanguageContextValue {
  const ctx = useContext(LanguageContext);
  if (!ctx) throw new Error('useTranslation must be used within LanguageProvider');
  return ctx;
}
