// Presentation slides as a PDF:  node docs/report/slides.mjs   (needs frontend/node_modules and Edge)
import { chromium } from "../../frontend/node_modules/@playwright/test/index.mjs";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const at = (p) => fileURLToPath(new URL(p, import.meta.url));
const image = (name) => `<img src="data:image/png;base64,${readFileSync(at(`./diagrams/${name}.png`)).toString("base64")}">`;
const list = (...items) => `<ul>${items.map((i) => `<li>${i}</li>`).join("")}</ul>`;
const table = (rows) => `<table>${rows.map((r, n) => `<tr>${r.map((c) => (n ? `<td>${c}</td>` : `<th>${c}</th>`)).join("")}</tr>`).join("")}</table>`;

const slides = [
  ["AI Hospital Assistant", `<p class="big">An Intelligent AI-Powered Healthcare Platform</p><p>MEDINEXUS 360 · Academic major project</p><p class="muted">Name · Roll number · Guide · Department · Year</p>`],
  ["Problem", list("Booking, reports, consultation notes and health questions live in separate places", "Patients receive reports they cannot easily follow", "General chat tools answer medical questions without showing a source")],
  ["Objectives", list("Portals for ten roles, with server-enforced permissions", "No overlapping appointments", "Read report values exactly as printed", "An assistant that cites, declines, and never diagnoses or prescribes", "Consent, export and deletion in the patient's hands")],
  ["Architecture", image("architecture")],
  ["How a question is answered", image("assistant")],
  ["Main features", table([["Patient", "Doctor", "Administrator"], ["Booking and timeline", "Queue and pre-visit summary", "Intelligence Center"], ["Document Lab", "Consultation drafts", "CareFlow simulation"], ["Care Concierge in three languages", "Consent-based report view", "Users and audit log"]])],
  ["One visit, one connected hospital", list("Reception token → nursing intake → doctor orders", "Laboratory result shown only after verification", "Pharmacy refuses expired or insufficient stock", "One bed, one patient; the bill is built from recorded events", "Caregiver sees only what the patient shares")],
  ["Further modules", table([["Care", "Operations and study"], ["Scribe with doctor approval", "Digital twin and CareFlow"], ["Video visits", "Theatre, blood, ambulance registers"], ["Report comparison", "Research library of approved sources"], ["Simulated monitors and image viewer", "Agent governance screen"]])],
  ["Safety and privacy", list("Emergency and prescription rules run before any model", "Answers only with a real citation", "Booking and cancelling need the patient's confirmation", "A doctor needs an appointment, and consent for reports", "Synthetic data only")],
  ["Technology", table([["Layer", "Used"], ["Web", "Next.js, TypeScript, Tailwind CSS"], ["API", "FastAPI, SQLAlchemy"], ["Data", "PostgreSQL with pgvector"], ["Model", "Groq gpt-oss-120b, optional"], ["Search by meaning", "Local multilingual embedding model"], ["Testing", "pytest, Playwright, axe-core"]])],
  ["Results on unseen cases", table([["Measure", "Before fixes", "After fixes"], ["Emergency messages caught", "3 / 16", "11 / 16"], ["Diagnosis or medicine requests refused", "5 / 12", "8 / 12"], ["Report rows read exactly", "2 / 12", "12 / 12"], ["Correct tool chosen", "5 / 8", "6 / 8"]]) + `<p class="muted">Small sets written by the project author. Not clinical validation.</p>`],
  ["With the language model", table([["Measure", "Result"], ["Cited the expected passage", "14 / 16"], ["Declined unanswerable questions", "8 / 8"], ["Median time per question", "0.48 s"]])],
  ["Search by meaning", table([["Correct passage first", "Words only", "Words and meaning"], ["Questions used to set the threshold", "19 / 26", "23 / 26"], ["New reworded questions", "2 / 22", "11 / 22"]]) + `<p class="muted">All unanswerable questions were still declined. Small sets written for this project.</p>`],
  ["Limitations", list("Not a medical device; knowledge base is demonstration text", "Safety rules miss wordings they do not list", "Half of reworded questions still missed", "Monitors simulated; video has no relay server", "Translations unreviewed; real microphone, OCR and Docker unverified")],
  ["Future work and conclusion", list("Reviewed sources and clinician-checked rules", "Better search, measured on more questions; more report layouts", "Hospital-system and ABDM integration", "A working base for study, not for clinical use")],
];

const html = `<style>
@page{size:1280px 720px;margin:0} body{margin:0;font-family:"Segoe UI",Arial;color:#102a43}
section{width:1280px;height:720px;box-sizing:border-box;padding:56px 72px;page-break-after:always;position:relative;overflow:hidden}
section::before{content:"";position:absolute;left:0;top:0;bottom:0;width:14px;background:#0d9488}
h2{font-size:40px;line-height:1.2;margin:0 0 24px} li,p{font-size:27px;line-height:1.5} .big{font-size:34px} .muted{color:#64748b;font-size:20px}
img{display:block;margin:0 auto;max-width:100%;max-height:500px}
table{border-collapse:collapse;width:100%;font-size:24px} th,td{text-align:left;padding:14px 18px;border-bottom:1px solid #cbd5e1} th{background:#102a43;color:#fff}
footer{position:absolute;right:36px;bottom:20px;color:#94a3b8;font-size:15px}
</style>${slides.map(([title, body], n) => `<section><h2>${title}</h2>${body}<footer>${n + 1} / ${slides.length}</footer></section>`).join("")}`;

const browser = await chromium.launch({ channel: "msedge" });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
await page.setContent(html);
await page.pdf({ path: at("./PRESENTATION.pdf"), width: "1280px", height: "720px", printBackground: true });
const overflowing = await page.$$eval("section", (all) => all.flatMap((s, i) => (s.scrollHeight > 721 ? [i + 1] : [])));
if (process.argv[2]) for (const [i, s] of (await page.$$("section")).entries()) await s.screenshot({ path: `${process.argv[2]}/slide-${i + 1}.png` });
await browser.close();
console.log(`${slides.length} slides; overflowing: ${overflowing.join(", ") || "none"}`);
