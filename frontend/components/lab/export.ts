import type { MedicalRecord } from "@/lib/types";

// A spreadsheet treats a cell starting with these as a formula, so such cells are quoted out.
const cell = (value: string) => `"${(/^[=+\-@\t\r]/.test(value) ? `'${value}` : value).replace(/"/g, '""')}"`;

export function download(record: MedicalRecord, format: "csv" | "json") {
  const rows = record.extracted.tests.map((t) => [t.name, t.value, t.unit, t.reference_range, String(t.page), t.confidence,
    t.review?.status ?? "not checked", t.review?.value ?? ""]);
  const text = format === "json" ? JSON.stringify(record.extracted, null, 2)
    : [["Test", "Result", "Unit", "Printed range", "Page", "Confidence", "Review", "Corrected value"], ...rows].map((r) => r.map(cell).join(",")).join("\r\n");
  const link = Object.assign(document.createElement("a"), {
    href: URL.createObjectURL(new Blob([text], { type: format === "json" ? "application/json" : "text/csv" })),
    download: `${record.title.replace(/\.pdf$/i, "")}-values.${format}`,
  });
  link.click();
  URL.revokeObjectURL(link.href);
}
