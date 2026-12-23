import { saveFile, toCsv } from "@/lib/download";
import type { MedicalRecord } from "@/lib/types";

export function download(record: MedicalRecord, format: "csv" | "json") {
  const rows = record.extracted.tests.map((t) => [t.name, t.value, t.unit, t.reference_range, t.page, t.confidence,
    t.review?.status ?? "not checked", t.review?.value ?? ""]);
  const text = format === "json" ? JSON.stringify(record.extracted, null, 2)
    : toCsv([["Test", "Result", "Unit", "Printed range", "Page", "Confidence", "Review", "Corrected value"], ...rows]);
  saveFile(`${record.title.replace(/\.pdf$/i, "")}-values.${format}`, text, format === "json" ? "application/json" : "text/csv");
}
