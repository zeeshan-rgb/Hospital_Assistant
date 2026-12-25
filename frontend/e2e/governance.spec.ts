import { expect, test, type Page } from "@playwright/test";

const headers = { "x-requested-with": "hospital-app" };

async function signIn(page: Page, email: string) {
  const reply = await page.request.post("/api/auth/login", { headers, data: { email, password: "Demo-Pass-2026!" } });
  expect(reply.ok()).toBeTruthy();
}

test("a patient's question shows up in governance as figures, never as text", async ({ browser }) => {
  const patient = await (await browser.newContext()).newPage();
  await signIn(patient, "patient@demo.example.com");
  const session = await (await patient.request.post("/api/assistant/sessions", { headers })).json();
  const words = `show my prescriptions ${Date.now()}`;
  expect((await patient.request.post(`/api/assistant/sessions/${session.id}/messages`, { headers, data: { message: words, language: "en" } })).ok()).toBeTruthy();

  const admin = await (await browser.newContext()).newPage();
  await signIn(admin, "admin@demo.example.com");
  await admin.goto("/admin");
  await admin.getByRole("link", { name: "AI governance" }).first().click();
  const agents = admin.getByRole("region", { name: "Agents", exact: true });
  await expect(agents.getByRole("row").filter({ hasText: "medication" })).toContainText("medicines");
  await expect(admin.getByRole("region", { name: "Stored evaluations" })).toContainText("results.json");
  await expect(admin.getByRole("main")).not.toContainText(words);
});
