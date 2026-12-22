"use client";
export const THEME_KEY = "mn-theme";
/** Runs before first paint (see layout) so a dark-mode user never sees a white flash. */
export const themeScript = `try{var t=localStorage.getItem("${THEME_KEY}");if(t==="dark")document.documentElement.classList.add("dark")}catch(e){}`;
export function toggleTheme() {
  const dark = document.documentElement.classList.toggle("dark");
  try { localStorage.setItem(THEME_KEY, dark ? "dark" : "light"); } catch { /* storage blocked */ }
}
