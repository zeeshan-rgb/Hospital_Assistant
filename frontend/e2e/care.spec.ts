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

test("a test is ordered and verified, a medicine dispensed and a discharge summary signed", async ({ browser }) => {
  test.setTimeout(240_000);
  const headers = { "x-requested-with": "hospital-app" };
  const value = String(70 + (Date.now() % 30));

  // the patient arrives as a walk-in, which gives the doctor a visit that can be recorded now
  const desk = await open(browser, "reception@demo.example.com");
  const [patient] = await (await desk.request.get("/api/reception/patients?q=Demo%20Patient")).json();
  const doctors = await (await desk.request.get("/api/doctors")).json() as { id: number; name: string }[];
  const arrival = await desk.request.post("/api/reception/walk-ins", { headers, data: { patient_id: patient.id, doctor_id: doctors.find((d) => d.name === "Dr. Asha Rao")!.id } });
  expect(arrival.ok()).toBeTruthy();
  const { visit_id } = await arrival.json();
  const nurse = await open(browser, "nurse@demo.example.com");
  for (const step of ["start", "ready"]) expect((await nurse.request.post(`/api/nursing/visits/${visit_id}/${step}`, { headers })).ok()).toBeTruthy();

  const doctor = await open(browser, "asha@demo.example.com");
  const waiting = await (await doctor.request.get("/api/doctor/visits")).json() as { visit_id: number; appointment_id: number }[];
  const appointment = waiting.find((v) => v.visit_id === visit_id)!.appointment_id;
  expect((await doctor.request.post(`/api/doctor/visits/${visit_id}/call`, { headers })).ok()).toBeTruthy();
  await doctor.goto(`/doctor/patients/${patient.id}?visit=${appointment}`);
  await doctor.getByRole("tab", { name: "Orders" }).click();
  const order = doctor.getByRole("form", { name: "Order a test" });
  await order.getByRole("combobox").selectOption("glucose");
  await order.getByRole("button", { name: "Order test" }).click();
  await expect(doctor.getByRole("region", { name: "Tests" })).toContainText("ordered");

  await doctor.getByRole("tab", { name: "Consultation" }).click();
  await doctor.getByLabel(/Clinical notes/).fill("Seen as a walk-in.");
  await doctor.getByLabel("Summary for the patient").fill("Blood test ordered.");
  await doctor.getByLabel("Medication").fill("Paracetamol 500 mg");
  await doctor.getByLabel("Dosage").fill("as written");
  await doctor.getByRole("button", { name: "Approve and save" }).click();
  await doctor.getByRole("dialog").getByRole("button", { name: "Approve and save" }).click();
  await expect(doctor.getByRole("heading", { name: "Consultation saved" })).toBeVisible();

  const lab = await open(browser, "lab@demo.example.com");
  const work = lab.getByRole("region", { name: "Fasting glucose for Demo Patient" }).first();
  await work.getByRole("button", { name: "Collect sample" }).click();
  await work.getByLabel("Fasting glucose (mg/dL)").fill(value);
  await work.getByRole("button", { name: "Save values" }).click();
  await expect(work.getByRole("button", { name: "Verify and release" })).toBeVisible();

  const patientPage = await open(browser, "patient@demo.example.com");
  await patientPage.goto("/patient/care");
  const tests = patientPage.getByRole("region", { name: "Tests" });
  await expect(tests).toContainText("entered");
  await expect(tests.getByText(`${value} mg/dL`)).toHaveCount(0); // not verified yet

  await work.getByRole("button", { name: "Verify and release" }).click();
  await lab.getByRole("dialog").getByRole("button", { name: "Verify" }).click();
  await expect(lab.getByText("Verified and released.")).toBeVisible();

  const pharmacy = await open(browser, "pharmacy@demo.example.com");
  const rx = pharmacy.getByRole("form", { name: "Prescription for Demo Patient: Paracetamol 500 mg" }).last();
  await rx.getByLabel("Quantity").fill("6");
  await rx.getByRole("button", { name: "Dispense" }).click();
  await pharmacy.getByRole("dialog").getByRole("button", { name: "Dispense" }).click();
  await expect(pharmacy.getByText("Dispensed.")).toBeVisible();

  await doctor.getByRole("tab", { name: "Orders" }).click();
  const summary = doctor.getByRole("form", { name: "Sign a discharge summary" });
  await summary.getByLabel("Summary").fill(`Fit to go home (${value}).`);
  await summary.getByRole("button", { name: "Sign discharge summary" }).click();
  await doctor.getByRole("dialog").getByRole("button", { name: "Sign" }).click();
  await expect(doctor.getByRole("region", { name: "Discharge summary" })).toContainText("Signed");

  await patientPage.reload();
  await expect(patientPage.getByRole("region", { name: "Tests" })).toContainText(`${value} mg/dL`);
  await expect(patientPage.getByRole("region", { name: "Discharge summaries" })).toContainText(`Fit to go home (${value}).`);
  await expect(patientPage.getByRole("region", { name: "Medicines given by the pharmacy" })).toContainText("Paracetamol 500 mg");
});
