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

test("one patient from registration through tests, pharmacy, a bed, discharge and the bill", async ({ browser }) => {
  test.setTimeout(240_000);
  const headers = { "x-requested-with": "hospital-app" };
  const value = String(70 + (Date.now() % 30));

  // a new patient registers, then arrives as a walk-in, which gives the doctor a visit that can be recorded now
  const name = `Journey ${Date.now()}`;
  const email = `journey.${Date.now()}@demo.example.com`;
  const patientPage = await (await browser.newContext()).newPage();
  const registered = await patientPage.request.post("/api/auth/register", { headers, data: { email, password: "Demo-Pass-2026!", full_name: name, accept_privacy: true } });
  expect(registered.ok()).toBeTruthy();
  const desk = await open(browser, "reception@demo.example.com");
  const [patient] = await (await desk.request.get(`/api/reception/patients?q=${encodeURIComponent(name)}`)).json();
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

  await doctor.getByRole("tab", { name: "Orders" }).click();
  const stay = doctor.getByRole("region", { name: "Admission" });
  await stay.getByRole("button", { name: "Admit" }).click();
  await expect(stay).toContainText("admitted");
  await nurse.goto("/nurse/ward");
  const move = nurse.getByLabel(`Move ${name}`);
  const target = await move.locator("option").nth(1).getAttribute("value");
  await move.selectOption(target!);
  await expect(nurse.getByText(`${name} moved.`)).toBeVisible();

  const lab = await open(browser, "lab@demo.example.com");
  const work = lab.getByRole("region", { name: `Fasting glucose for ${name}` });
  await work.getByRole("button", { name: "Collect sample" }).click();
  await work.getByLabel("Fasting glucose (mg/dL)").fill(value);
  await work.getByRole("button", { name: "Save values" }).click();
  await expect(work.getByRole("button", { name: "Verify and release" })).toBeVisible();

  await patientPage.goto("/patient/care");
  const tests = patientPage.getByRole("region", { name: "Tests" });
  await expect(tests).toContainText("entered");
  await expect(tests.getByText(`${value} mg/dL`)).toHaveCount(0); // not verified yet

  await work.getByRole("button", { name: "Verify and release" }).click();
  await lab.getByRole("dialog").getByRole("button", { name: "Verify" }).click();
  await expect(lab.getByText("Verified and released.")).toBeVisible();

  const pharmacy = await open(browser, "pharmacy@demo.example.com");
  const rx = pharmacy.getByRole("form", { name: `Prescription for ${name}: Paracetamol 500 mg` });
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
  await stay.getByRole("button", { name: "Discharge from bed" }).click();
  await doctor.getByRole("dialog").getByRole("button", { name: "Discharge" }).click();
  await expect(stay).toContainText("discharged");

  const billing = await open(browser, "billing@demo.example.com");
  await billing.getByRole("region", { name: "Visits" }).getByRole("listitem").filter({ hasText: name }).getByRole("button", { name: "Make bill" }).click();
  const bill = billing.getByRole("region", { name: "Bill" });
  await expect(bill).toContainText("Fasting glucose");
  await expect(bill).toContainText("per day");
  await bill.getByRole("button", { name: "Issue bill" }).click();
  await billing.getByRole("dialog").getByRole("button", { name: "Issue" }).click();
  await expect(billing.getByText("Bill issued.")).toBeVisible();

  await patientPage.reload();
  await expect(patientPage.getByRole("region", { name: "Tests" })).toContainText(`${value} mg/dL`);
  await expect(patientPage.getByRole("region", { name: "Discharge summaries" })).toContainText(`Fit to go home (${value}).`);
  await expect(patientPage.getByRole("region", { name: "Medicines given by the pharmacy" })).toContainText("Paracetamol 500 mg");
  await expect(patientPage.getByRole("region", { name: "Bills" })).toContainText("Total");

  await patientPage.goto("/patient/profile");
  const share = patientPage.getByRole("form", { name: "Share with a caregiver" });
  await share.getByLabel("Caregiver's email").fill("caregiver@demo.example.com");
  await share.getByLabel("Bills").check();
  await share.getByRole("button", { name: "Share" }).click();
  await expect(patientPage.getByText("Access granted.")).toBeVisible();
  const carer = await open(browser, "caregiver@demo.example.com");
  await carer.getByRole("region", { name: "People" }).getByRole("listitem").filter({ hasText: name }).getByRole("button", { name: "Open" }).click();
  await expect(carer.getByRole("region", { name: "Bills" })).toContainText("Total");
  await expect(carer.getByRole("region", { name: "Tests and care" })).toHaveCount(0); // not shared
});
