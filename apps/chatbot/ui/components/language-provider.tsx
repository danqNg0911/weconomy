"use client";

import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

import { translate, type UiLanguage } from "@/lib/language";

const key = "weconomy-ui-language";
const LanguageContext = createContext({
  language: "vi" as UiLanguage,
  setLanguage: (_language: UiLanguage) => {},
  t: translate.vi,
});

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, updateLanguage] = useState<UiLanguage>("vi");
  useEffect(() => {
    try {
      if (localStorage.getItem(key) === "en") updateLanguage("en");
    } catch {
      // Storage can be disabled in private or restricted browser contexts.
    }
  }, []);
  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);
  const setLanguage = (value: UiLanguage) => {
    updateLanguage(value);
    try {
      localStorage.setItem(key, value);
    } catch {
      // Keep the selected language for this session.
    }
  };
  return (
    <LanguageContext.Provider
      value={{ language, setLanguage, t: translate[language] }}
    >
      {children}
    </LanguageContext.Provider>
  );
}

export const useLanguage = () => useContext(LanguageContext);
