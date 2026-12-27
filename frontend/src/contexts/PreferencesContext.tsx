import { createContext, useContext, useMemo, useState, type ReactNode } from 'react';
import { UI_TEXT, type Locale } from '../utils/format.ts';
import { useTheme } from '../utils/theme.ts';

interface Preferences {
  locale: Locale;
  t: (typeof UI_TEXT)[Locale];
  /** Choisit le texte selon la langue courante. */
  tr: (fr: string, ar: string) => string;
  toggleLocale: () => void;
  isDark: boolean;
  toggleTheme: () => void;
}

const PreferencesContext = createContext<Preferences | null>(null);

/** Langue (français, arabe) et thème, partagés par toute l'interface. */
export function PreferencesProvider({ children }: { children: ReactNode }) {
  const { isDark, toggleTheme } = useTheme();
  const [locale, setLocale] = useState<Locale>('fr');

  const value = useMemo<Preferences>(
    () => ({
      locale,
      t: UI_TEXT[locale],
      tr: (fr, ar) => (locale === 'fr' ? fr : ar),
      toggleLocale: () => setLocale((prev) => (prev === 'fr' ? 'ar' : 'fr')),
      isDark,
      toggleTheme,
    }),
    [locale, isDark, toggleTheme]
  );

  return <PreferencesContext.Provider value={value}>{children}</PreferencesContext.Provider>;
}

export function usePreferences(): Preferences {
  const value = useContext(PreferencesContext);
  if (!value) throw new Error('usePreferences doit être utilisé dans <PreferencesProvider>.');
  return value;
}
