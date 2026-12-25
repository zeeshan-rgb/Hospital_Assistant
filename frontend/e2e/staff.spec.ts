import { expect, Page, test } from "@playwright/test";

async function signIn(page: Page, email: string, password = "Demo-Pass-2026!") {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
}

test("each staff role reaches its own workspace and nothing else", async ({ browser }) => {
  test.setTimeout(180_000);
  const open = async (email: string) => {
    const page = await (await browser.newContext()).newPage();
    await signIn(page, email);
    return page;
  };

  const desk = await open("reception@demo.example.com");
  await expect(desk).toHaveURL(/\/receptionist$/);
  await expect(desk.getByRole("heading", { name: "Today" })).toBeVisible();
  await expect(await open("nurse@demo.example.com")).toHaveURL(/\/nurse$/);
  await desk.goto("/admin");
  await expect(desk).toHaveURL(/\/receptionist$/);

  await expect(await open("lab@demo.example.com")).toHaveURL(/\/lab_technician$/);
  await expect(await open("pharmacy@demo.example.com")).toHaveURL(/\/pharmacist$/);
  for (const [email, path, title] of [["billing", "billing_officer", "Billing"], ["caregiver", "caregiver", "Family care"]]) {
    const page = await open(`${email}@demo.example.com`);
    await expect(page).toHaveURL(new RegExp(`/${path}$`));
    await expect(page.getByRole("heading", { name: title })).toBeVisible();
    await expect(page.getByText("Not built yet")).toBeVisible();
  }

  const ops = await open("operations@demo.example.com");
  await expect(ops.getByRole("heading", { name: "Intelligence Center" })).toBeVisible();
  await expect(ops.getByRole("heading", { name: "Care Concierge use" })).toBeVisible();
  await expect(ops.getByRole("heading", { name: "Recent appointments" })).toHaveCount(0); // it names patients
  await ops.getByRole("link", { name: "CareFlow Lab" }).first().click();
  await expect(ops.getByRole("button", { name: "Run simulation" })).toBeVisible();
  await ops.goto("/admin/users");
  await expect(ops).toHaveURL(/\/admin$/);
});

test("the administrator adds a staff member who chooses their own password", async ({ browser }) => {
  const admin = await (await browser.newContext()).newPage();
  await signIn(admin, "admin@demo.example.com");
  await admin.getByRole("link", { name: "Users" }).click();
  const email = `nurse.${Date.now()}@demo.example.com`;
  const form = admin.getByRole("form", { name: "Add a staff account" });
  await form.getByLabel("Full name").fill("Second Nurse");
  await form.getByLabel("Email address").fill(email);
  await form.getByLabel("Job").selectOption("nurse");
  await form.getByRole("button", { name: "Add staff account" }).click();
  const link = await admin.getByLabel("Reset link", { exact: true }).inputValue();

  const nurse = await (await browser.newContext()).newPage();
  await nurse.goto(link);
  await nurse.getByLabel(/New password/).fill("a-long-nurse-password");
  await nurse.getByRole("button", { name: "Set password" }).click();
  await expect(nurse.getByText("Password changed.")).toBeVisible();
  await signIn(nurse, email, "a-long-nurse-password");
  await expect(nurse).toHaveURL(/\/nurse$/);
});
