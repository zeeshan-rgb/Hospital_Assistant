import { expect, Page, test } from "@playwright/test";

async function signIn(page: Page, email: string, password: string) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
}

test("reset link, password change, FHIR download and security headers", async ({ browser }) => {
  // a throwaway account, so the demo passwords are never changed
  const email = `e2e-${Date.now()}@demo.example.com`;
  const [first, second, third] = ["e2e-first-password", "e2e-second-password", "e2e-third-password"];
  const patient = await (await browser.newContext()).newPage();
  const violations: string[] = [];
  patient.on("console", (m) => { if (m.text().includes("Content Security Policy")) violations.push(m.text()); });
  const made = await patient.request.post("/api/auth/register", { headers: { "x-requested-with": "hospital-app" }, data: { email, password: first, full_name: "Throwaway Account", role: "patient", accept_privacy: true } });
  expect(made.ok()).toBeTruthy();

  const admin = await (await browser.newContext()).newPage();
  await signIn(admin, "admin@demo.example.com", "Demo-Pass-2026!");
  await admin.waitForURL("**/admin");
  await admin.goto(`/admin/users?q=${encodeURIComponent(email)}`);
  await admin.getByRole("button", { name: "Reset password" }).click();
  await admin.getByRole("dialog").getByRole("button", { name: "Create link" }).click();
  const link = await admin.getByRole("textbox", { name: "Reset link" }).inputValue();

  await patient.goto(link);
  await patient.getByLabel(/New password/).fill(second);
  await patient.getByRole("button", { name: "Set password" }).click();
  await expect(patient.getByText("Password changed. You can sign in with it now.")).toBeVisible();

  await signIn(patient, email, second);
  await patient.waitForURL("**/patient");
  await patient.getByLabel("Account menu").click();
  await patient.getByRole("link", { name: "Change password" }).click();
  await patient.getByLabel("Current password").fill(second);
  await patient.getByLabel(/New password/).fill(third);
  await patient.getByRole("button", { name: "Change password" }).click();
  await expect(patient.getByText("Other devices have been signed out.")).toBeVisible();

  const response = await patient.goto("/patient/profile");
  expect(response!.headers()["content-security-policy"]).toContain("default-src 'self'");
  const download = patient.waitForEvent("download");
  await patient.getByRole("button", { name: "Download in FHIR format" }).click();
  expect((await download).suggestedFilename()).toBe("my-data.fhir.json");
  expect(violations).toEqual([]);

  await patient.request.delete("/api/account", { headers: { "x-requested-with": "hospital-app" } });
});
