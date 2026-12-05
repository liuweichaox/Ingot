import i18n from "i18next";
import {initReactI18next} from "react-i18next";
import en from "./en";
import zhCN from "./zh-CN";

const storageKey = "ingot.language";
let language = "zh-CN";
try {
  if (localStorage.getItem(storageKey) === "en") language = "en";
} catch {
  // The workbench can still switch languages with browser storage disabled.
}

i18n.on("languageChanged", (locale: string) => {
  document.documentElement.lang = locale;
  document.title = i18n.t("workbenchTitle");
  try {
    localStorage.setItem(storageKey, locale);
  } catch {
    // Keep the choice for the current page.
  }
});

void i18n.use(initReactI18next).init({
  resources: {en: {translation: en}, "zh-CN": {translation: zhCN}},
  lng: language,
  supportedLngs: ["zh-CN", "en"],
  fallbackLng: "zh-CN",
  load: "currentOnly",
  initAsync: false,
  interpolation: {escapeValue: false},
});
