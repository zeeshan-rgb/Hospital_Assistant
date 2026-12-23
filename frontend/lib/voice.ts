import { Lang, LOCALE } from "./i18n";

/* The Web Speech API has no TypeScript types in the standard library. */
export type Recognition = {
  lang: string; start: () => void; abort: () => void;
  onresult: (e: { results: { 0: { transcript: string } }[] }) => void; onerror: (e: { error: string }) => void; onend: () => void;
};

export function recognizer(): Recognition | null {
  const w = window as unknown as Record<string, (new () => Recognition) | undefined>;
  const Recognizer = w.SpeechRecognition ?? w.webkitSpeechRecognition;
  return Recognizer ? new Recognizer() : null;
}

/** The language of a reply is told by its script, whatever the screen is set to now. */
export const scriptOf = (text: string): Lang => (/[\u0C00-\u0C7F]/.test(text) ? "te" : /[\u0900-\u097F]/.test(text) ? "hi" : "en");

/** Returns false when the device has voices but none for this language, instead of staying silent. */
export function speak(text: string, onEnd: () => void): boolean {
  const lang = scriptOf(text);
  const voices = speechSynthesis.getVoices();  // may be empty while the browser is still loading them
  const voice = voices.find((v) => v.lang.toLowerCase().startsWith(lang));
  if (voices.length && !voice) return false;
  speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = LOCALE[lang];
  if (voice) utterance.voice = voice;
  utterance.onend = utterance.onerror = onEnd;
  speechSynthesis.speak(utterance);
  return true;
}
