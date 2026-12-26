import AxeBuilder from "@axe-core/playwright";
import { expect, Page, test } from "@playwright/test";
import path from "node:path";

const SHOTS = path.resolve(__dirname, "../../docs/screenshots");
const WIDTHS = [1920, 1440, 768, 390];
const ROLES = {
  public: { email: "", pages: ["/", "/login", "/register"] },
  patient: { email: "patient@demo.example.com", pages: ["/patient", "/patient/assistant", "/patient/appointments", "/patient/records", "/patient/profile", "/patient/timeline", "/patient/prepare", "/patient/care", "/patient/compare"] },
  doctor: { email: "asha@demo.example.com", pages: ["/doctor", "/doctor/patients", "/doctor/schedule", "/doctor/registers", "/doctor/library", "/doctor/imaging"] },
  admin: { email: "admin@demo.example.com", pages: ["/admin", "/admin/careflow", "/admin/careflow/method", "/admin/twin", "/admin/governance", "/admin/users", "/admin/departments", "/admin/audit", "/admin/appointments", "/admin/registers", "/admin/library"] },
  receptionist: { email: "reception@demo.example.com", pages: ["/receptionist", "/receptionist/register", "/receptionist/board", "/receptionist/registers"] },
  nurse: { email: "nurse@demo.example.com", pages: ["/nurse", "/nurse/ward", "/nurse/board", "/nurse/registers"] },
  laboratory: { email: "lab@demo.example.com", pages: ["/lab_technician", "/lab_technician/registers"] },
  pharmacy: { email: "pharmacy@demo.example.com", pages: ["/pharmacist", "/pharmacist/registers"] },
  billing: { email: "billing@demo.example.com", pages: ["/billing_officer", "/billing_officer/registers"] },
  caregiver: { email: "caregiver@demo.example.com", pages: ["/caregiver"] },
  operations: { email: "operations@demo.example.com", pages: ["/admin", "/admin/careflow", "/admin/registers"] },
};

async function signIn(page: Page, email: string) {
  const response = await page.request.post("/api/auth/login", { headers: { "x-requested-with": "hospital-app" }, data: { email, password: "Demo-Pass-2026!" } });
  expect(response.ok()).toBeTruthy();
}

/** No sideways scrolling at any width, and no serious accessibility violation in either theme. */
for (const [role, { email, pages }] of Object.entries(ROLES)) {
  test(`${role} screens: layout and accessibility`, async ({ page }) => {
    test.setTimeout(240_000);
    if (email) await signIn(page, email);
    const problems: string[] = [];
    const all = [...pages];
    if (role === "patient") {  // the lab needs a report id
      const reports = (await (await page.request.get("/api/records")).json()) as { id: number }[];
      if (reports[0]) all.push(`/patient/records/${reports[0].id}`);
    }
    for (const theme of ["light", "dark"]) {
      await page.goto("/login");
      await page.evaluate((t) => localStorage.setItem("mn-theme", t), theme);
      for (const url of all) {
        if (!email || url !== "/login") await page.goto(url);
        await page.waitForLoadState("networkidle");
        const name = `${url.replace(/^\//, "").replace(/\//g, "-") || "landing"}-${theme}`;
        for (const width of WIDTHS) {
          await page.setViewportSize({ width, height: width < 800 ? 844 : 900 });
          const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
          if (overflow > 1) problems.push(`${name} overflows by ${overflow}px at ${width}`);
          if (width === 1440 || (width === 390 && theme === "light")) await page.screenshot({ path: `${SHOTS}/${name}-${width}.png` });
        }
        await page.setViewportSize({ width: 1440, height: 900 });
        const scan = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa"]).analyze();
        for (const v of scan.violations.filter((v) => v.impact === "serious" || v.impact === "critical"))
          problems.push(`${name}: ${v.id} (${v.nodes.length}) ${v.nodes[0].target.join(" ")}`);
      }
    }
    expect(problems).toEqual([]);
  });
}

test("command palette, theme, sidebar and confirm dialog work", async ({ page }) => {
  await signIn(page, "admin@demo.example.com");
  await page.goto("/admin");
  await expect(page.getByRole("heading", { name: "Intelligence Center" })).toBeVisible();
  await page.keyboard.press("Control+k");
  await page.getByRole("combobox", { name: "Search" }).fill("asha");
  await page.getByRole("option", { name: /Asha Rao/ }).click();
  await expect(page).toHaveURL(/\/admin\/users\?q=/);
  await expect(page.getByRole("cell", { name: "asha@demo.example.com" })).toBeVisible();

  await page.getByRole("button", { name: "Deactivate" }).click();
  await page.getByRole("button", { name: "Go back" }).click();
  await expect(page.getByRole("button", { name: "Deactivate" })).toBeVisible();

  await page.getByRole("button", { name: "Switch light or dark theme" }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveClass(/dark/);
  await page.getByRole("button", { name: "Collapse menu" }).click();
  await expect(page.getByRole("button", { name: "Collapse menu" })).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: /Notifications/ }).click();
  await expect(page.getByRole("heading", { name: "Notifications" })).toBeVisible();
});

test("long lists are paged", async ({ page }) => {
  await signIn(page, "admin@demo.example.com");
  await page.goto("/admin/audit");  // every run adds sign-in events, so there is more than one page
  const pages = page.getByRole("navigation", { name: "Pages" });
  await expect(pages.getByText(/^1–25 of \d+$/)).toBeVisible();
  await pages.getByRole("button", { name: "Next" }).click();
  await expect(pages.getByText(/^26–/)).toBeVisible();
});
