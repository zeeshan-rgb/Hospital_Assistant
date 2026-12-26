import { expect, test, type Browser, type Page } from "@playwright/test";

const headers = { "x-requested-with": "hospital-app" };
test.use({ launchOptions: { args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"] } });

async function open(browser: Browser, email: string): Promise<Page> {
  const context = await browser.newContext({ permissions: ["camera", "microphone"] });
  const page = await context.newPage();
  const reply = await page.request.post("/api/auth/login", { headers, data: { email, password: "Demo-Pass-2026!" } });
  expect(reply.ok()).toBeTruthy();
  return page;
}

async function bookFor(patient: Page) {
  const doctors = await (await patient.request.get("/api/doctors")).json() as { id: number; name: string }[];
  const doctor = doctors.find((d) => d.name === "Dr. Asha Rao")!.id;
  for (let days = 1; days < 80; days++) {
    const day = new Date(Date.now() + days * 86_400_000).toISOString().slice(0, 10);
    const slots = await (await patient.request.get(`/api/doctors/${doctor}/slots?day=${day}`)).json() as { starts_at: string }[];
    for (const slot of slots) {
      const made = await patient.request.post("/api/appointments", { headers, data: { doctor_id: doctor, starts_at: slot.starts_at, reason: "Cough", confirm: true } });
      if (made.ok()) return { ...(await made.json()) as { id: number; patient_id: number }, doctor };
    }
  }
  throw new Error("no free slot");
}

test("certificate, scribe and a video visit between doctor and patient", async ({ browser }) => {
  test.setTimeout(180_000);
  const patient = await open(browser, "patient@demo.example.com");
  const doctor = await open(browser, "asha@demo.example.com");
  const visit = await bookFor(patient);

  const title = `Fitness ${Date.now()}`;
  await doctor.goto("/doctor/registers");
  await doctor.getByLabel("Register", { exact: true }).selectOption("certificate");
  const form = doctor.getByRole("form", { name: "New Medical certificate" });
  await form.getByLabel("Patient").selectOption(String(visit.patient_id));
  await form.getByLabel("Title").fill(title);
  await form.getByLabel("Certificate text").fill("Seen today.");
  await form.getByRole("button", { name: "Add" }).click();
  const entry = doctor.getByRole("listitem").filter({ hasText: title });
  await entry.getByRole("button", { name: "Issue" }).click();
  await doctor.getByRole("dialog").getByRole("button", { name: "Confirm" }).click();
  await expect(entry).toContainText("issued");
  await patient.goto("/patient/care");
  await expect(patient.getByRole("region", { name: "Certificates, plans and bookings" })).toContainText(title);

  await patient.request.post("/api/consents", { headers, data: { doctor_id: visit.doctor, purpose: "scribe" } });
  await doctor.goto(`/doctor/patients/${visit.patient_id}?visit=${visit.id}`);
  await doctor.getByRole("tab", { name: "Consultation" }).click();
  await doctor.getByText("Scribe: from transcript to note").click();
  await doctor.getByRole("button", { name: "Use the made-up sample" }).click();
  await doctor.getByRole("button", { name: "Sort into a note" }).click();
  await doctor.getByRole("button", { name: "Approve into draft" }).click();
  await doctor.getByRole("dialog").getByRole("button", { name: "Use as draft" }).click();
  await expect(doctor.getByLabel(/Clinical notes/)).toHaveValue(/dry cough/);

  await doctor.goto(`/doctor/call/${visit.id}`);
  await patient.goto(`/patient/call/${visit.id}`);
  for (const page of [patient, doctor]) {
    await page.getByLabel(/I agree to use my camera/).check();
    await page.getByRole("button", { name: "Join the visit" }).click();
  }
  for (const page of [patient, doctor]) {
    await expect(page.getByRole("status").filter({ hasText: "Connected" })).toBeVisible({ timeout: 30_000 });
    await expect.poll(() => page.getByLabel("The other person").evaluate((v: HTMLVideoElement) => v.videoWidth), { timeout: 20_000 }).toBeGreaterThan(0);
  }
  await patient.getByRole("button", { name: "Leave" }).click();
  await expect(doctor.getByRole("status").filter({ hasText: "left" })).toBeVisible();
});

test("library source approval and search, the image viewer and departments", async ({ browser }) => {
  const admin = await open(browser, "admin@demo.example.com");
  const word = `handrub${Date.now()}`;
  await admin.goto("/admin/library");
  const add = admin.getByRole("form", { name: "Add a source" });
  await add.getByLabel("Title").fill(`Note ${word}`);
  await add.getByLabel("Publisher").fill("Demo Hospital");
  await add.getByLabel("Licence or permission").fill("written for this test");
  await add.getByLabel("Text").fill(`Staff use ${word} before and after touching a patient, every time.`);
  await add.getByRole("button", { name: "Add source" }).click();
  await admin.getByRole("region", { name: "Sources" }).getByRole("listitem").filter({ hasText: word }).getByRole("button", { name: "Approve" }).click();
  await expect(admin.getByText("Approved.")).toBeVisible();

  const doctor = await open(browser, "asha@demo.example.com");
  await doctor.goto("/doctor/library");
  await doctor.getByLabel("Search the library").fill(word);
  await doctor.getByRole("button", { name: "Search" }).last().click();
  await expect(doctor.getByRole("region", { name: "Results" })).toContainText(`Note ${word}`);

  await doctor.goto("/doctor/imaging");
  await doctor.getByRole("button", { name: "Show the drawn sample" }).click();
  await expect(doctor.getByRole("region", { name: "Image" })).toContainText("SYNTHETIC^NOT A PATIENT");

  const name = `Dept ${Date.now()}`;
  await admin.goto("/admin/departments");
  await admin.getByRole("textbox", { name: "Name", exact: true }).fill(name);
  await admin.getByRole("button", { name: "Add department" }).click();
  await admin.getByRole("button", { name: `Remove ${name}` }).click();
  await admin.getByRole("dialog").getByRole("button", { name: "Remove" }).click();
  await expect(admin.getByRole("button", { name: `Remove ${name}` })).toHaveCount(0);
});

test("reports are compared, and a nurse connects a simulated monitor", async ({ browser }) => {
  const patient = await open(browser, "patient@demo.example.com");
  const report = "../data/synthetic_seed_data/sample_lab_report.pdf";
  const { readFileSync } = await import("node:fs");
  for (const name of ["one.pdf", "two.pdf"]) {
    const up = await patient.request.post("/api/records", { headers, multipart: { file: { name, mimeType: "application/pdf", buffer: readFileSync(report) } } });
    expect(up.ok()).toBeTruthy();
  }
  await patient.goto("/patient/compare");
  await expect(patient.getByRole("region", { name: "Fasting Glucose" })).toContainText("96");

  const doctor = await open(browser, "asha@demo.example.com");
  const visit = await bookFor(patient);
  const beds = await (await doctor.request.get("/api/doctor/beds")).json() as { id: number }[];
  const admitted = await doctor.request.post(`/api/doctor/appointments/${visit.id}/admission`, { headers, data: { bed_id: beds[0].id } });
  const nurse = await open(browser, "nurse@demo.example.com");
  await nurse.goto("/nurse/ward");
  await nurse.getByText(/^Monitors for /).first().click();
  const panel = nurse.getByRole("group", { name: "Monitors" }).first();
  await expect(panel).toContainText("Simulated monitors");
  const connect = panel.getByRole("button", { name: "Connect pulse" });
  if (admitted.ok()) await connect.click();
  await expect(panel).toContainText("Pulse");
});
