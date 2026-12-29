import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

import en from "./en.json";
import te from "./te.json";

export type UiLang = "en" | "te";

type Messages = typeof en;

const DICTIONARIES: Record<UiLang, Messages> = { en, te };

const STORAGE_KEY = "uas_ui_lang";

type I18nValue = {
  lang: UiLang;
  setLang: (l: UiLang) => void;
  t: Messages;
};

const I18nContext = createContext<I18nValue>({
  lang: "en",
  setLang: () => {},
  t: en,
});

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<UiLang>("en");

  useEffect(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved === "en" || saved === "te") {
        setLangState(saved);
      }
    } catch {
      // ignore storage errors
    }
  }, []);

  const setLang = (next: UiLang) => {
    setLangState(next);
    try {
      localStorage.setItem(STORAGE_KEY, next);
      document.documentElement.lang = next;
    } catch {
      // ignore storage errors
    }
  };

  return (
    <I18nContext.Provider value={{ lang, setLang, t: DICTIONARIES[lang] }}>
      {children}
    </I18nContext.Provider>
  );
}

export function useI18n() {
  return useContext(I18nContext);
}
