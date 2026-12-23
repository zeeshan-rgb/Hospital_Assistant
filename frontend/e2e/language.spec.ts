import AxeBuilder from "@axe-core/playwright";
import { expect, Page, test } from "@playwright/test";
import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { STRINGS } from "../lib/strings";

const ROOT = path.join(__dirname, "..");
const PATIENT_FILES = ["app/patient", "components/lab", "components/concierge", "components/patient", "components/Shell.tsx",
  "components/Pager.tsx", "components/feedback.tsx"];

function files(entry: string): string[] {
  const full = path.join(ROOT, entry);
  if (entry.endsWith(".tsx")) return [full];
  return readdirSync(full, { withFileTypes: true }).flatMap((f) => (f.isDirectory() ? files(`${entry}/${f.name}`) : f.name.endsWith(".tsx") ? [path.join(full, f.name)] : []));
}

test("every translated phrase has a Hindi and a Telugu version with the same placeholders", () => {
  const known = new Set(STRINGS.map(([en]) => en));
  expect(known.size).toBe(STRINGS.length);
  const used = PATIENT_FILES.flatMap(files).flatMap((file) => [...readFileSync(file, "utf-8").matchAll(/\bt\("((?:[^"\\]|\\.)*)"/g)].map((m) => JSON.parse(`"${m[1].replace(/\\'/g, "'")}"`) as string));
  expect(used.length).toBeGreaterThan(100);
  expect(used.filter((text) => !known.has(text))).toEqual([]);
  const slots = (text: string) => (text.match(/\{\w+\}/g) ?? []).sort().join();
  for (const [en, hi, te] of STRINGS) {
    expect(hi.trim() && te.trim(), en).toBeTruthy();
    expect([slots(hi), slots(te)], en).toEqual([slots(en), slots(en)]);
  }
});

async function signIn(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Email").fill("patient@demo.example.com");
  await page.getByLabel("Password").fill("Demo-Pass-2026!");
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL("**/patient");
}

test("the patient portal can be read in Hindi and Telugu", async ({ page }) => {
  await signIn(page);
  for (const [code, heading] of [["hi", "आपके डॉक्टर"], ["te", "మీ వైద్య బృందం"]] as const) {
    await page.goto("/patient");
    await page.locator("header select").selectOption(code);
    await expect(page.locator("html")).toHaveAttribute("lang", code);
    await expect(page.getByRole("heading", { name: heading, exact: true })).toBeVisible();
    for (const [name, url] of [["home", "/patient"], ["assistant", "/patient/assistant"], ["profile", "/patient/profile"]]) {
      await page.goto(url);
      await expect(page.locator("main h1")).not.toHaveText(/^[A-Za-z ,&]+$/);
      await page.waitForLoadState("networkidle");
      for (const width of [1440, 390]) {
        await page.setViewportSize({ width, height: 900 });
        expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth), `${code} ${url} ${width}`).toBeLessThanOrEqual(0);
        await page.screenshot({ path: `../docs/screenshots/${code}-${name}-${width}.png`, fullPage: true });
      }
      const scan = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa"]).analyze();  // as in visual.spec
      expect(scan.violations.filter((v) => v.impact === "serious" || v.impact === "critical").map((v) => `${code} ${url}: ${v.id}`)).toEqual([]);
      await page.setViewportSize({ width: 1440, height: 900 });
    }
  }
});

// A real microphone cannot be driven here, so the browser's speech service is replaced with a stand-in.
test("voice input fills the box without sending, and explains a blocked microphone", async ({ page }) => {
  await page.addInitScript(() => {
    class Fake {
      lang = ""; onresult: (e: unknown) => void = () => {}; onerror: (e: unknown) => void = () => {}; onend = () => {};
      abort() { this.onend(); }
      start() {
        setTimeout(() => {
          if ((window as unknown as { blocked?: boolean }).blocked) this.onerror({ error: "not-allowed" });
          else this.onresult({ results: [[{ transcript: `heard in ${this.lang}` }]] });
          this.onend();
        }, 50);
      }
    }
    Object.assign(window, { SpeechRecognition: Fake, webkitSpeechRecognition: Fake });
  });
  await signIn(page);
  await page.goto("/patient/assistant");
  await page.getByRole("button", { name: "Speak" }).click();
  await expect(page.getByLabel("Your question")).toHaveValue("heard in en-IN");
  await expect(page.getByRole("button", { name: "Send" })).toBeEnabled();
  await page.evaluate(() => Object.assign(window, { blocked: true }));
  await page.getByRole("button", { name: "Speak" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Microphone access is blocked" })).toBeVisible();
});
