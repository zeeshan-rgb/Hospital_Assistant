import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import path from "node:path";

test("doctor patient workspace: layout and accessibility", async ({ page }) => {
  const login = await page.request.post("/api/auth/login", { headers: { "x-requested-with": "hospital-app" }, data: { email: "asha@demo.example.com", password: "Demo-Pass-2026!" } });
  expect(login.ok()).toBeTruthy();
  const patients = (await (await page.request.get("/api/doctor/patients")).json()) as { id: number; name: string }[];
  const demo = patients.find((p) => p.name === "Demo Patient");
  test.skip(!demo, "the demo patient has no visit with this doctor");
  await page.goto(`/doctor/patients/${demo!.id}`);
  const problems: string[] = [];
  for (const tab of ["Pre-visit summary", "Consultation", "Reports", "History"]) {
    await page.getByRole("tab", { name: tab }).click();
    await page.waitForLoadState("networkidle");
    for (const width of [1440, 390]) {
      await page.setViewportSize({ width, height: 900 });
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      if (overflow > 1) problems.push(`${tab} overflows by ${overflow}px at ${width}`);
      await page.screenshot({ path: path.resolve(__dirname, `../../docs/screenshots/workspace-${tab.split(" ")[0].toLowerCase()}-${width}.png`) });
    }
    await page.setViewportSize({ width: 1440, height: 900 });
    const scan = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa"]).exclude("iframe").analyze();
    for (const v of scan.violations.filter((v) => v.impact === "serious" || v.impact === "critical"))
      problems.push(`${tab}: ${v.id} ${v.nodes[0].target.join(" ")}`);
  }
  expect(problems).toEqual([]);
});
