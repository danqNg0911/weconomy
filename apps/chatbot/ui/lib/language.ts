export type UiLanguage = "vi" | "en";
export type Translate = (vi: string, en: string) => string;
export const translate: Record<UiLanguage, Translate> = {
  vi: (vi) => vi,
  en: (_vi, en) => en,
};

// The thread runtime can outlive the render that created its adapters.
export const currentUiLanguage = (): UiLanguage =>
  typeof document !== "undefined" && document.documentElement.lang === "en"
    ? "en"
    : "vi";
