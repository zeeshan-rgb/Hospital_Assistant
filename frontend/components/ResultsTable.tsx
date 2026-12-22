import type { MedicalRecord } from "@/lib/types";
import { Badge, Empty } from "./ui";

export function ResultsTable({ record }: { record: MedicalRecord }) {
  const { tests, warnings, report_date } = record.extracted;
  return (
    <div className="space-y-2">
      {report_date && <p className="muted">Report date: {report_date}</p>}
      {warnings.map((w) => <p key={w} className="rounded-lg bg-warning-soft px-3 py-2 text-sm text-warning-ink">{w}</p>)}
      {tests.length === 0 ? <Empty>No values extracted.</Empty> : (
        <div className="overflow-x-auto"><table>
          <thead><tr><th>Test</th><th>Result</th><th>Unit</th><th>Printed range</th><th>Page</th><th>Extraction confidence</th></tr></thead>
          <tbody>{tests.map((t, i) => (
            <tr key={i}><td>{t.name}</td><td>{t.value}</td><td>{t.unit || "not found"}</td><td>{t.reference_range || "not found"}</td><td>{t.page}</td><td><Badge value={t.confidence} /></td></tr>
          ))}</tbody>
        </table></div>
      )}
    </div>
  );
}
