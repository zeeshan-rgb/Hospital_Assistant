import { expect, Page, test } from "@playwright/test";
import path from "node:path";

async function signIn(page: Page, email: string) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill("Demo-Pass-2026!"); // synthetic seed account
  await page.getByRole("button", { name: "Sign in" }).click();
}

test("patient, doctor and admin journey", async ({ browser }) => {
  test.setTimeout(240_000);  // three portals, and the model may be a live one
  const patient = await (await browser.newContext()).newPage();
  await signIn(patient, "patient@demo.example.com");
  await expect(patient.getByRole("heading", { name: /, Demo Patient$/ })).toBeVisible();

  await patient.getByRole("link", { name: "Care Concierge" }).click();
  await patient.getByLabel("Your question").fill("What is HbA1c?");
  await patient.getByRole("button", { name: "Send" }).click();
  await expect(patient.getByText(/Sources \(\d\)/).first()).toBeVisible({ timeout: 45_000 }); // may be a live model
  await patient.getByRole("button", { name: "Helpful", exact: true }).first().click();
  await expect(patient.getByRole("button", { name: "Helpful", exact: true }).first()).toHaveAttribute("aria-pressed", "true");
  await patient.getByLabel("Your question").fill("Book an appointment");
  await patient.getByRole("button", { name: "Send" }).click();
  await expect(patient.getByText("Nothing is booked until you confirm it.")).toBeVisible();
  await patient.getByRole("region", { name: "Chat" }).getByRole("button", { name: /\d{4}/ }).first().click();
  await expect(patient.getByRole("dialog")).toContainText("Book this appointment?");
  await patient.getByRole("dialog").getByRole("button", { name: "Go back" }).click();
  await patient.getByLabel("Your question").fill("I have severe chest pain");
  await patient.getByRole("button", { name: "Send" }).click();
  await expect(patient.getByText(/Call 112/).first()).toBeVisible();

  await patient.getByRole("link", { name: "Document Lab" }).click();
  await patient.getByLabel("PDF report").setInputFiles(path.resolve(__dirname, "../../data/synthetic_seed_data/sample_lab_report.pdf"));
  await patient.getByRole("button", { name: "Upload" }).click();
  const value = patient.getByRole("button", { name: /^Haemoglobin/ });
  await value.click();
  await expect(patient.getByTestId("highlight")).toBeVisible();
  await patient.getByRole("button", { name: "Matches the original" }).click();
  await expect(patient.getByText("Checked against the original")).toBeVisible();
  await patient.getByLabel("Search in document").fill("Creatinine");
  await patient.getByRole("button", { name: "Find" }).click();
  await expect(patient.getByText("Match 1 of 1")).toBeVisible();
  const saved = patient.waitForEvent("download");
  await patient.getByRole("button", { name: "CSV" }).click();
  expect((await saved).suggestedFilename()).toBe("sample_lab_report-values.csv");
  await patient.getByRole("button", { name: "Explain the terms" }).click();
  await expect(patient.getByText(/carries oxygen/)).toBeVisible();

  await patient.getByRole("link", { name: "Appointments" }).click();
  await patient.getByLabel("Doctor").selectOption({ label: "Dr. Asha Rao · General Physician" });
  // Earlier runs use up slots, so take the first day from the day after tomorrow that still has one.
  const { id } = (await (await patient.request.get("/api/doctors")).json()).find((d: { name: string }) => d.name === "Dr. Asha Rao");
  let date = "";
  for (let ahead = 2; ahead < 60 && !date; ahead++) {
    const candidate = new Date(Date.now() + ahead * 86_400_000).toISOString().slice(0, 10);
    if ((await (await patient.request.get(`/api/doctors/${id}/slots?day=${candidate}`)).json()).length) date = candidate;
  }
  await patient.getByLabel("Date").fill(date);
  await patient.getByRole("group", { name: "Free times" }).getByRole("button").first().click();
  const confirmButton = patient.getByRole("button", { name: /^Confirm / });
  const booked = (await confirmButton.textContent())!.replace(/^Confirm /, "").trim();
  await confirmButton.click();
  await expect(patient.getByText("Appointment booked.")).toBeVisible();

  await patient.getByRole("link", { name: "Profile & privacy" }).click();
  await patient.getByLabel("Doctor").first().selectOption({ label: "Dr. Asha Rao" });
  await patient.getByRole("button", { name: "Allow access to reports" }).click();
  await expect(patient.getByText("Access granted.")).toBeVisible();

  await patient.getByRole("link", { name: "Visit preparation" }).click();
  await patient.getByLabel("What are you experiencing?").fill("Mild headache in the evenings");
  await patient.getByRole("button", { name: "Prepare my notes" }).click();
  await expect(patient.getByText("Questions to think about")).toBeVisible();
  await patient.getByLabel("Doctor", { exact: true }).selectOption({ label: "Dr. Asha Rao (your care team)" });
  await patient.getByRole("button", { name: "Send summary" }).click();
  await patient.getByRole("dialog").getByRole("button", { name: "Send summary" }).click();
  await expect(patient.getByText("Summary sent.")).toBeVisible();

  await patient.getByRole("link", { name: "Health timeline" }).click();
  await patient.getByRole("button", { name: "Sent summaries" }).click();
  await expect(patient.getByText(/Mild headache in the evenings/).first()).toBeVisible();

  const doctor = await (await browser.newContext()).newPage();
  await signIn(doctor, "asha@demo.example.com");
  await doctor.getByRole("link", { name: "Open" }).first().click();
  await expect(doctor.getByRole("heading", { name: "Demo Patient" })).toBeVisible();
  await expect(doctor.getByRole("cell", { name: "Haemoglobin" }).first()).toBeVisible();
  await doctor.getByRole("tab", { name: "Reports" }).click();
  await expect(doctor.getByAltText("Page 1 of the original report")).toBeVisible();
  await expect(doctor.getByRole("button", { name: "Read again" })).toHaveCount(0);
  await doctor.getByRole("tab", { name: "Pre-visit summary" }).click();
  await expect(doctor.getByText("Compiled from records, not AI-written.")).toBeVisible();
  await doctor.getByRole("tab", { name: "Consultation" }).click();
  await doctor.getByRole("button", { name: "Start from records" }).click();
  // A draft from an earlier run may be on screen; replacing it asks first.
  const replace = doctor.getByRole("button", { name: "Replace" });
  if (await replace.isVisible()) await replace.click();
  await expect(doctor.getByLabel("Clinical notes (only doctors see these)")).toHaveValue(/Assessment:/);
  await doctor.getByRole("button", { name: "Save draft" }).click();
  await expect(doctor.getByText("Draft saved.")).toBeVisible();

  const admin = await (await browser.newContext()).newPage();
  await signIn(admin, "admin@demo.example.com");
  await expect(admin.getByRole("heading", { name: "Intelligence Center" })).toBeVisible();
  await expect(admin.getByRole("heading", { name: "Doctor utilization" })).toBeVisible();
  const report = admin.waitForEvent("download");
  await admin.getByRole("button", { name: "Export CSV" }).click();
  expect((await report).suggestedFilename()).toMatch(/^intelligence-.*\.csv$/);
  await admin.getByRole("link", { name: "CareFlow Lab" }).click();
  await admin.getByRole("button", { name: "Run simulation" }).click();
  await expect(admin.getByRole("rowheader", { name: "Average wait" })).toBeVisible();
  await expect(admin.getByText("Simulation only.")).toBeVisible();
  await admin.getByRole("link", { name: "Audit log" }).click();
  await expect(admin.getByRole("cell", { name: "login.succeeded" }).first()).toBeVisible();

  await patient.setViewportSize({ width: 390, height: 800 });
  await patient.getByRole("button", { name: "Open menu" }).click();
  await patient.getByRole("dialog", { name: "Menu" }).getByRole("link", { name: "Home" }).click();
  await expect(patient.getByRole("heading", { name: /, Demo Patient$/ })).toBeVisible();
  // Leave the demo data as it was found, using the same confirm dialog a person would.
  await patient.getByRole("button", { name: "Open menu" }).click();
  await patient.getByRole("dialog", { name: "Menu" }).getByRole("link", { name: "Document Lab" }).click();
  await patient.getByRole("button", { name: "Delete" }).first().click();
  await patient.getByRole("button", { name: "Delete report" }).click();
  await expect(patient.getByText("Report deleted.")).toBeVisible();
  await patient.getByRole("button", { name: "Open menu" }).click();
  await patient.getByRole("dialog", { name: "Menu" }).getByRole("link", { name: "Appointments" }).click();
  await patient.getByRole("row").filter({ hasText: booked }).getByRole("button", { name: "Cancel" }).click();
  await patient.getByRole("button", { name: "Cancel appointment" }).click();
  await expect(patient.getByText("Appointment cancelled.")).toBeVisible();

  const overflow = await patient.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(1);
});
