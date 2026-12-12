/**
 * The view's words for the demo, English and German: a snapshot of DMW's, which own them in DMW's locale files
 * (open: the package to own its words, cut B). One i18next instance of the demo's own, so a host's i18n is
 * never touched.
 */
import { createInstance, type i18n as I18n } from "i18next";
import { initReactI18next } from "react-i18next";
import de from "./de.json";
import en from "./en.json";

export type ViewLanguage = "en" | "de";

export function viewTexts(language: ViewLanguage): I18n {
  const instance = createInstance();
  void instance.use(initReactI18next).init({
    resources: { de: { common: de }, en: { common: en } },
    lng: language,
    fallbackLng: "en",
    defaultNS: "common",
    ns: ["common"],
    interpolation: { escapeValue: false },
    initAsync: false,
  });
  return instance;
}
