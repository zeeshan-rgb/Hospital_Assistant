import { expect, Page, test } from "@playwright/test";

async function open(browser: import("@playwright/test").Browser, email: string): Promise<Page> {
  const page = await (await browser.newContext()).newPage();
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill("Demo-Pass-2026!");
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL((url) => !url.pathname.startsWith("/login"));
  return page;
}

test("a walk-in is registered, queued, seen by the nurse and called by the doctor", async ({ browser }) => {
  test.setTimeout(180_000);
  const stamp = Date.now().toString().slice(-9);
  const name = `Walkin ${stamp}`;

  const desk = await open(browser, "reception@demo.example.com");
  await desk.getByRole("link", { name: "Register and walk-in" }).click();
  const form = desk.getByRole("form", { name: "Register a new patient" });
  await form.getByLabel("Full name").fill(name);
  await form.getByLabel("Phone").fill(`9${stamp}`);
  await form.getByRole("button", { name: "Register" }).click();
  await expect(desk.getByText(/Registered .* as MN-\d{6}/)).toBeVisible();

  // the same phone again is questioned before a second record is made
  await form.getByLabel("Full name").fill(`${name} again`);
  await form.getByLabel("Phone").fill(`9${stamp}`);
  await form.getByRole("button", { name: "Register" }).click();
  await expect(desk.getByRole("heading", { name: "Possibly already registered" })).toBeVisible();
  await desk.getByRole("button", { name: "Use this record" }).click();

  const walkIn = desk.getByRole("form", { name: "Walk-in" });
  await walkIn.getByLabel("Doctor").selectOption({ label: "Dr. Asha Rao · General Medicine" });
  await walkIn.getByRole("button", { name: "Add to the queue" }).click();
  const note = desk.getByText(/^Token GM-\d{3}:/);
  await expect(note).toBeVisible();
  const token = (await note.textContent())!.match(/GM-\d{3}/)![0];

  const nurse = await open(browser, "nurse@demo.example.com");
  const row = nurse.getByRole("region", { name: "Intake queue" }).getByRole("listitem").filter({ hasText: name });
  await row.getByRole("button", { name: "Start intake" }).click();
  const entry = nurse.getByRole("form", { name: "Record observations" });
  await entry.getByLabel("Pulse (/min)").fill("72");
  await entry.getByLabel("Systolic (mmHg)").fill("118");
  await entry.getByRole("button", { name: "Record" }).click();
  await expect(nurse.getByRole("region", { name: "Nursing observations" })).toContainText("Pulse 72 /min");
  await entry.getByRole("button", { name: "Send to waiting room" }).click();
  await expect(row).toHaveCount(0);

  await desk.getByRole("link", { name: "Waiting room" }).click();
  const board = desk.getByRole("region", { name: "General Medicine" });
  await expect(board).toContainText(token);
  await expect(desk.locator("main")).not.toContainText(name); // tokens only

  const doctor = await open(browser, "asha@demo.example.com");
  const arrived = doctor.getByRole("region", { name: "Arrived patients" }).getByRole("listitem").filter({ hasText: name });
  await arrived.getByRole("button", { name: "Call in" }).click();
  await expect(arrived.getByRole("button", { name: "Back to waiting room" })).toBeVisible();
  await arrived.getByRole("link", { name }).click();
  await expect(doctor.getByRole("region", { name: "Nursing observations" })).toContainText("Blood pressure 118/– mmHg");
});
