// Regenerates the landing page picture from the running app (synthetic data).
import { chromium } from "@playwright/test";

const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL ?? "msedge" });
const page = await browser.newPage({ viewport: { width: 1280, height: 800 }, baseURL: "http://localhost:3000" });
await page.request.post("/api/auth/login", { headers: { "x-requested-with": "hospital-app" }, data: { email: "patient@demo.example.com", password: "Demo-Pass-2026!" } });
await page.goto("/patient", { waitUntil: "networkidle" });
await page.screenshot({ path: "public/patient-home.png" });
await browser.close();
