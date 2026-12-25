import { useT } from "@/lib/i18n";
import type { LabResult } from "@/lib/types";

/** Values beside the range printed on the report. Nothing here says whether a value is normal. */
export function Results({ results, comment }: { results: LabResult[]; comment: string }) {
  const t = useT();
  return (
    <div className="space-y-1">
      <table className="stack">
        <thead><tr><th>{t("Measure")}</th><th>{t("Result")}</th><th>{t("Reference range")}</th></tr></thead>
        <tbody>{results.map((r) => (
          <tr key={r.name}><td>{r.name}</td><td data-label={t("Result")}>{r.value} {r.unit}</td><td data-label={t("Reference range")}>{r.range}</td></tr>
        ))}</tbody>
      </table>
      {comment && <p className="muted">{comment}</p>}
    </div>
  );
}
