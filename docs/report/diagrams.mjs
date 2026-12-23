// Draws the report's diagrams as PNG files:  node docs/report/diagrams.mjs   (needs frontend/node_modules)
import { chromium } from "../../frontend/node_modules/@playwright/test/index.mjs";
import { fileURLToPath } from "node:url";

const OUT = fileURLToPath(new URL("./diagrams/", import.meta.url));
const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");

// A node is [id, x, y, width, height, text, kind]. kind: box (default), oval, actor, store, diamond, klass.
function shape([, x, y, w, h, text, kind = "box"]) {
  const lines = text.split("\n");
  const label = (cx, cy, from = 0, anchor = "middle") => lines.slice(from).map((l, i) =>
    `<text x="${cx}" y="${cy + i * 17}" text-anchor="${anchor}">${esc(l)}</text>`).join("");
  const mid = y + h / 2 - ((lines.length - 1) * 17) / 2 + 5;
  const frame = 'fill="#f0fdfa" stroke="#0d9488" stroke-width="1.5"';
  if (kind === "oval") return `<ellipse cx="${x + w / 2}" cy="${y + h / 2}" rx="${w / 2}" ry="${h / 2}" ${frame}/>${label(x + w / 2, mid)}`;
  if (kind === "actor") return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="4" fill="#102a43"/><g fill="#fff" style="fill:#fff">${label(x + w / 2, mid).replace(/<text /g, '<text style="fill:#fff" ')}</g>`;
  if (kind === "store") return `<path d="M${x + w} ${y}H${x}V${y + h}H${x + w}" fill="#f5f3ff" stroke="#7666e8" stroke-width="1.5"/>${label(x + w / 2, mid)}`;
  if (kind === "diamond") return `<path d="M${x + w / 2} ${y}L${x + w} ${y + h / 2}L${x + w / 2} ${y + h}L${x} ${y + h / 2}Z" ${frame}/>${label(x + w / 2, mid)}`;
  if (kind === "klass") return `<rect x="${x}" y="${y}" width="${w}" height="${h}" ${frame}/><line x1="${x}" x2="${x + w}" y1="${y + 26}" y2="${y + 26}" stroke="#0d9488"/>` +
    `<text x="${x + w / 2}" y="${y + 18}" text-anchor="middle" font-weight="bold">${esc(lines[0])}</text>` + label(x + 8, y + 44, 1, "start");
  return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="8" ${frame}/>${label(x + w / 2, mid)}`;
}

// Where the line from a node's centre towards (tx, ty) leaves the node.
function edgePoint([, x, y, w, h, , kind], tx, ty) {
  const cx = x + w / 2, cy = y + h / 2, dx = tx - cx, dy = ty - cy;
  const k = kind === "oval" ? 1 / Math.hypot(dx / (w / 2), dy / (h / 2))
    : kind === "diamond" ? 1 / (Math.abs(dx) / (w / 2) + Math.abs(dy) / (h / 2))
      : Math.min((w / 2) / Math.abs(dx || 1e-9), (h / 2) / Math.abs(dy || 1e-9));
  return [cx + dx * k, cy + dy * k];
}

// An edge is [from, to, text, options]
function drawing(width, height, nodes, edges, extra = "") {
  const by = Object.fromEntries(nodes.map((n) => [n[0], n]));
  const centre = ([, x, y, w, h]) => [x + w / 2, y + h / 2];
  const lines = edges.map(([a, b, text = "", o = {}]) => {
    const [x1, y1] = edgePoint(by[a], ...centre(by[b]));
    const [x2, y2] = edgePoint(by[b], ...centre(by[a]));
    const t = o.at ?? 0.5, tx = x1 + (x2 - x1) * t, ty = y1 + (y2 - y1) * t;
    const tag = text ? `<text x="${tx}" y="${ty - 3}" text-anchor="middle" font-size="12" style="paint-order:stroke;stroke:#fff;stroke-width:5px;fill:#475569">${esc(text)}</text>` : "";
    return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#64748b" stroke-width="1.3" ${o.plain ? "" : 'marker-end="url(#a)"'}/>${tag}`;
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" font-family="Segoe UI, Arial" font-size="13" fill="#0f172a">
<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L10 5L0 10z" fill="#64748b"/></marker></defs>
<rect width="100%" height="100%" fill="#fff"/>${extra}${lines.join("")}${nodes.map(shape).join("")}</svg>`;
}

function sequence(actors, messages) {
  const gap = 210, width = actors.length * gap, height = 90 + messages.length * 40;
  const x = (i) => gap / 2 + i * gap;
  const heads = actors.map((a, i) => `<line x1="${x(i)}" x2="${x(i)}" y1="50" y2="${height - 10}" stroke="#cbd5e1" stroke-dasharray="4 4"/>` +
    shape(["", x(i) - 80, 14, 160, 34, a])).join("");
  const rows = messages.map(([from, to, text, reply], n) => {
    const y = 84 + n * 40;
    return `<line x1="${x(from)}" x2="${x(to)}" y1="${y}" y2="${y}" stroke="#64748b" ${reply ? 'stroke-dasharray="5 3"' : ""} marker-end="url(#a)"/>` +
      `<text x="${(x(from) + x(to)) / 2}" y="${y - 6}" text-anchor="middle" font-size="12">${esc(text)}</text>`;
  }).join("");
  return drawing(width, height, [], [], heads + rows);
}

const flow = {};

flow.architecture = drawing(900, 420, [
  ["user", 20, 180, 150, 60, "Patient, doctor,\nadministrator", "actor"], ["web", 230, 180, 150, 60, "Next.js web app"],
  ["api", 450, 180, 170, 60, "FastAPI\nauthorisation, workflows"], ["ai", 450, 40, 170, 60, "AI layer\nrules, retrieval, tools"],
  ["db", 700, 110, 170, 60, "PostgreSQL\n+ pgvector", "store"], ["files", 700, 260, 170, 60, "PDF storage", "store"],
  ["llm", 700, 20, 170, 50, "Groq API (optional)"],
], [["user", "web", "HTTPS"], ["web", "api", "/api"], ["api", "ai"], ["api", "db"], ["api", "files"], ["ai", "db"], ["ai", "llm"]]);

flow.dfd0 = drawing(900, 400, [
  ["p", 30, 60, 140, 50, "Patient", "actor"], ["d", 30, 280, 140, 50, "Doctor", "actor"], ["a", 730, 60, 140, 50, "Administrator", "actor"],
  ["g", 730, 280, 140, 50, "Language model", "actor"], ["s", 360, 140, 180, 110, "0\nHospital Assistant\nsystem", "oval"],
], [["p", "s", "bookings, reports, questions"], ["d", "s", "consultation, availability"], ["s", "a", "figures, audit log"],
  ["s", "g", "question + passages"]]);

flow.dfd1 = drawing(1180, 560, [
  ["p", 20, 40, 110, 420, "Patient", "actor"], ["d", 1040, 165, 120, 50, "Doctor", "actor"], ["a", 1040, 405, 120, 50, "Administrator", "actor"],
  ["p1", 240, 20, 170, 80, "1.0\nAccounts and\nconsent", "oval"], ["p2", 240, 140, 170, 80, "2.0\nAppointments", "oval"],
  ["p3", 240, 280, 170, 80, "3.0\nReports and\nextraction", "oval"], ["p4", 240, 420, 170, 80, "4.0\nAssistant", "oval"],
  ["p5", 800, 150, 170, 80, "5.0\nConsultation", "oval"], ["p6", 800, 390, 170, 80, "6.0\nAdministration\nand analytics", "oval"],
  ["s1", 510, 37, 190, 46, "D1 users, consents", "store"], ["s2", 480, 157, 190, 46, "D2 appointments", "store"],
  ["s3", 510, 297, 190, 46, "D3 medical records", "store"], ["s4", 510, 437, 190, 46, "D4 knowledge chunks", "store"],
], [["p", "p1"], ["p", "p2", "slot"], ["p", "p3", "PDF"], ["p", "p4", "question"], ["p1", "s1"], ["p2", "s2"], ["p3", "s3"], ["p4", "s4"],
  ["d", "p5", "notes"], ["p5", "s2"], ["p5", "s3", "shared reports"], ["a", "p6"], ["p6", "s2"], ["p6", "s1"]]);

const uc = (id, x, y, t) => [id, x, y, 210, 46, t, "oval"];
flow.usecase = drawing(940, 560, [
  ["p", 30, 20, 110, 406, "Patient", "actor"], ["d", 790, 130, 120, 50, "Doctor", "actor"], ["a", 790, 400, 120, 50, "Administrator", "actor"],
  uc("u1", 260, 20, "Book or cancel appointment"), uc("u2", 260, 80, "Upload and check report"), uc("u3", 260, 140, "Ask the assistant"),
  uc("u4", 260, 200, "View health timeline"), uc("u5", 260, 260, "Prepare for a visit"), uc("u6", 260, 320, "Grant or withdraw consent"),
  uc("u7", 260, 380, "Export or delete data"), uc("v1", 500, 80, "Set availability"), uc("v2", 500, 140, "Review pre-visit summary"),
  uc("v3", 500, 200, "Record consultation"), uc("w1", 500, 360, "Approve doctors"), uc("w2", 500, 420, "View analytics and audit"),
  uc("w3", 500, 480, "Run CareFlow simulation"),
], [...["u1", "u2", "u3", "u4", "u5", "u6", "u7"].map((u) => ["p", u, "", { plain: true }]),
  ...["v1", "v2", "v3"].map((u) => ["d", u, "", { plain: true }]), ...["w1", "w2", "w3"].map((u) => ["a", u, "", { plain: true }])]);

const k = (id, x, y, t) => [id, x, y, 190, 34 + (t.split("\n").length - 1) * 17 + 6, t, "klass"];
flow.classes = drawing(940, 620, [
  k("user", 370, 10, "User\nid, email, role\npassword_hash\ntoken_version"), k("pat", 120, 160, "Patient\nuser_id\ndate_of_birth, phone\npreferred_language"),
  k("doc", 620, 160, "Doctor\nuser_id, department_id\nspecialization\nis_approved"), k("apt", 370, 310, "Appointment\npatient_id, doctor_id\nstarts_at, ends_at\nstatus, reason"),
  k("rec", 20, 320, "MedicalRecord\npatient_id, title\nstatus, extracted"), k("con", 370, 470, "Consultation\nappointment_id\nnotes, patient_summary"),
  k("pre", 640, 480, "Prescription\nconsultation_id\nmedication, dosage"), k("ses", 215, 470, "AISession\npatient_id, title"),
  k("msg", 215, 560, "AIMessage\nsession_id, content"), k("av", 720, 320, "Availability\ndoctor_id, weekday\nstart, end, slot"),
], [["pat", "user", "1..1"], ["doc", "user", "1..1"], ["apt", "pat", "*..1"], ["apt", "doc", "*..1"], ["rec", "pat", "*..1"],
  ["con", "apt", "0..1"], ["pre", "con", "*..1"], ["ses", "pat", "*..1", { at: 0.3 }], ["msg", "ses", "*..1"], ["av", "doc", "*..1"]]);

flow.booking = sequence(["Patient", "Web app", "API", "Database"], [
  [0, 1, "choose doctor and date"], [1, 2, "GET free slots"], [2, 3, "availability, booked times"], [2, 1, "free slots", true],
  [0, 1, "confirm a time"], [1, 2, "POST appointment"], [2, 2, ""], [2, 3, "insert (overlap constraint)"],
  [3, 2, "saved, or constraint violation", true], [2, 1, "201, or 409 choose another", true],
].filter((m) => m[2]));

flow.assistant = drawing(760, 700, [
  ["q", 260, 10, 180, 44, "Question", "oval"], ["e", 250, 80, 200, 80, "Emergency\nwording?", "diamond"], ["er", 540, 95, 190, 50, "Show emergency numbers"],
  ["r", 250, 190, 200, 80, "Diagnosis or\nmedicine request?", "diamond"], ["rr", 540, 205, 190, 50, "Refuse, suggest a doctor"],
  ["t", 250, 300, 200, 80, "About my own\nrecords?", "diamond"], ["tr", 540, 315, 190, 50, "Permission-checked tool"],
  ["s", 260, 410, 180, 46, "Search approved passages"], ["f", 250, 485, 200, 80, "Passage\ncovers it?", "diamond"],
  ["ab", 540, 500, 190, 50, "Decline to answer"], ["g", 260, 595, 180, 56, "Model writes from\nthe passages, or quote"],
  ["c", 540, 598, 190, 50, "Show only with a\nreal citation"],
], [["q", "e"], ["e", "er", "yes"], ["e", "r", "no"], ["r", "rr", "yes"], ["r", "t", "no"], ["t", "tr", "yes"], ["t", "s", "no"],
  ["s", "f"], ["f", "ab", "no"], ["f", "g", "yes"], ["g", "c"]]);

const browser = await chromium.launch({ channel: "msedge" });
const page = await browser.newPage({ deviceScaleFactor: 2 });
for (const [name, svg] of Object.entries(flow)) {
  await page.setContent(`<body style="margin:0">${svg}</body>`);
  await page.locator("svg").screenshot({ path: `${OUT}${name}.png` });
}
await browser.close();
console.log(Object.keys(flow).join(" "));
