/**
 * The view's words: DMW's own, English and German, copied with the code by
 * `scripts/sync-from-dmw.mjs`. One i18next instance of the package's own, so a host's i18n is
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
