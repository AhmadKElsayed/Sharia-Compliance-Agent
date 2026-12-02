import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import { readPref, writePref } from "@/lib/storage";
import en from "./en.json";
import ar from "./ar.json";

export type Lang = "en" | "ar";
export const LANG_KEY = "sca.lang";

function initialLang(): Lang {
  const saved = readPref(LANG_KEY);
  if (saved === "en" || saved === "ar") return saved;
  return typeof navigator !== "undefined" && navigator.language?.toLowerCase().startsWith("ar") ? "ar" : "en";
}

function applyDocumentLang(lang: Lang) {
  const root = document.documentElement;
  root.lang = lang;
  root.dir = lang === "ar" ? "rtl" : "ltr";
}

const lang = initialLang();
applyDocumentLang(lang);

void i18n.use(initReactI18next).init({
  resources: { en: { translation: en }, ar: { translation: ar } },
  lng: lang,
  fallbackLng: "en",
  interpolation: { escapeValue: false },
});

i18n.on("languageChanged", (next) => {
  const l: Lang = next === "ar" ? "ar" : "en";
  applyDocumentLang(l);
  writePref(LANG_KEY, l);
});

export default i18n;
