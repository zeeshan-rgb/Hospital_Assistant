import { useCallback, useSyncExternalStore } from "react";
import { STRINGS } from "./strings";

export type Lang = "en" | "hi" | "te";
export const LANGUAGES: [Lang, string][] = [["en", "English"], ["hi", "हिन्दी"], ["te", "తెలుగు"]];
export const LOCALE: Record<Lang, string> = { en: "en-IN", hi: "hi-IN", te: "te-IN" };

const TABLE = new Map(STRINGS.map(([en, hi, te]) => [en, { en, hi, te }]));
let active: Lang = "en";
const listeners = new Set<() => void>();

/** The choice is kept on this device. Only the patient portal applies it; other portals stay in English. */
export function setLanguage(lang: Lang, remember = false) {
  if (remember) localStorage.setItem("mn-lang", lang);
  active = lang;
  document.documentElement.lang = lang;
  listeners.forEach((f) => f());
}
export const storedLanguage = () => LANGUAGES.map(([code]) => code).find((code) => code === localStorage.getItem("mn-lang"));

const subscribe = (f: () => void) => { listeners.add(f); return () => { listeners.delete(f); }; };
export const useLang = () => useSyncExternalStore(subscribe, () => active, () => "en" as Lang);

/** English text is the key, so anything without a translation is shown in English rather than as a code. */
export function useT() {
  const lang = useLang();
  return useCallback((text: string, values: Record<string, string | number> = {}) =>
    (TABLE.get(text)?.[lang] ?? text).replace(/\{(\w+)\}/g, (whole, name) => String(values[name] ?? whole)), [lang]);
}
